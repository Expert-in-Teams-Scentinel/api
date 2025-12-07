from pathlib import Path
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories import reading_repository
from .ml import predict, train_model


class MLService:
    """
    Adapter Service for Machine Learning predictions.
    """

    _instance = None
    _models = None
    _feature_names = None
    _order = None
    _weights = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MLService, cls).__new__(cls)
        return cls._instance

    def _ensure_loaded(self):
        """Lazy load the models."""
        if self._models is None:
            # We need to get the relative path to locate the file
            base_dir = Path(__file__).resolve().parent
            bundle_path = base_dir / "ml" / "models" / "models_bundle.pkl"

            if not bundle_path.exists():
                # If bundle doesn't exist, we can't load.
                # But we shouldn't crash if we are about to train.
                # For now, let's just return or log.
                # But predict_reading relies on it.
                # We'll let it fail in predict_reading if not found.
                return

            (
                self._models,
                self._feature_names,
                self._order,
                self._weights,
            ) = predict.load_bundle(str(bundle_path))

    def reload_models(self):
        """Force reload of models from disk."""
        self._models = None
        self._ensure_loaded()

    async def train_model(self, db: AsyncSession):
        """
        Train the model using data from the database.
        """
        # 1. Fetch data
        readings = await reading_repository.get_training_readings(db)

        # 2. Convert to list of dicts (adapter)
        data = []
        for r in readings:
            # Ensure metrics is a dict
            metrics = dict(r.metrics) if r.metrics else {}
            # We wrap it in a structure that process_data expects: {"metrics": ...}
            # process_data expects a list of dicts where each dict has a "metrics" key
            # and inside "metrics" there is an "action" key.
            # Our readings have metrics which contain "action".
            # So we construct: {"metrics": metrics}
            data.append({"metrics": metrics})

        # 3. Process and Train
        X, y = train_model.process_data(data)

        base_dir = Path(__file__).resolve().parent
        out_dir = base_dir / "ml" / "models"

        # Run training
        train_model.train_models(X, y, out_dir)

        # 4. Reload
        self.reload_models()

        return {"sample_count": len(X), "models_path": str(out_dir)}

    def predict_reading(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run predictions on a set of metrics.
        Returns a dictionary with predictions, majority_label, and vote_scores.
        """
        self._ensure_loaded()

        if (
            self._models is None
            or self._feature_names is None
            or self._order is None
            or self._weights is None
        ):
            raise RuntimeError("Models failed to load")

        preds, majority_label, vote_scores = predict.predict_all_for_metrics(
            self._models,
            self._feature_names,
            self._order,
            self._weights,
            metrics,
        )

        return {
            "individual_predictions": preds,
            "predicted_label": majority_label,
            "vote_scores": vote_scores,
        }

    def predict_bulk(self, metrics_list: list[Dict[str, Any]]) -> list[Dict[str, Any]]:
        """
        Run predictions on a list of metrics.
        """
        return [self.predict_reading(metrics) for metrics in metrics_list]


# We use a singleton to avoid reloading the ML models on every time
ml_service = MLService()
