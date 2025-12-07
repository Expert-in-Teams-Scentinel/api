from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from supabase._async.client import AsyncClient

from ...db import get_async_db, get_supabase
from ...repositories.reading_repository import get_reading_by_id_supabase
from ...schemas.reading_schema import BulkPredictRequest
from ...services.ml_service import ml_service

router = APIRouter(prefix="/readings", tags=["ml"])


@router.post("/train", status_code=status.HTTP_200_OK)
async def train_model(db: AsyncSession = Depends(get_async_db)):
    """Trigger model training using labeled data from Postgres."""
    try:
        result = await ml_service.train_model(db)
        return {"message": "Training completed successfully", "details": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.get("/{id}/predict", status_code=status.HTTP_200_OK)
async def predict_reading(id: int, supabase: AsyncClient = Depends(get_supabase)):
    """Predict based on a reading's metrics from Supabase."""
    reading = await get_reading_by_id_supabase(supabase, id)
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")

    try:
        prediction = ml_service.predict_reading(reading["metrics"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

    return prediction


@router.post("/predict/bulk", status_code=status.HTTP_200_OK)
async def predict_bulk(request: BulkPredictRequest):
    """Bulk predict based on a list of metrics."""
    try:
        metrics_list = [r.metrics for r in request.readings]
        predictions = ml_service.predict_bulk(metrics_list)
        return predictions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bulk prediction failed: {str(e)}")
