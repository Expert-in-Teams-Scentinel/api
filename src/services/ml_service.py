import threading
from pathlib import Path
from typing import Any, Dict

from .ml import predict


class MLService:
    """
    Adapter Service for Machine Learning predictions.
    """

    _instance = None
    _models = None
    _feature_names = None
    _order = None
    _weights = None
    _load_lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MLService, cls).__new__(cls)
        return cls._instance

    def _ensure_loaded(self):
        """Lazy load the models."""
        if self._models is None:
            with self._load_lock:
                if self._models is None:
                    # We need to get the relative path to locate the file
                    base_dir = Path(__file__).resolve().parent
                    bundle_path = base_dir / "ml" / "models" / "models_bundle.pkl"

                    if not bundle_path.exists():
                        raise FileNotFoundError(
                            f"Model bundle not found at {bundle_path}"
                        )

                    (
                        self._models,
                        self._feature_names,
                        self._order,
                        self._weights,
                    ) = predict.load_bundle(str(bundle_path))

    def predict_reading(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run predictions on a set of metrics.
        Returns a dictionary with predictions, majority_label, and vote_scores.
        """
        self._ensure_loaded()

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

    def predict_readings(self, metrics_list: list[dict]) -> list[dict]:
        """
        Run predictions on a list of metrics.
        Returns a list of results.
        """
        results = []
        for metrics in metrics_list:
            results.append(self.predict_reading(metrics))
        return results


# We use a singleton to avoid reloading the ML models on every time
ml_service = MLService()
