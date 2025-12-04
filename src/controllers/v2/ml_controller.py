from fastapi import APIRouter, Depends, HTTPException, status
from supabase._async.client import AsyncClient

from ...db import get_supabase
from ...repositories.reading_repository import get_reading_by_id_supabase
from ...services.ml_service import ml_service

router = APIRouter(prefix="/readings", tags=["ml"])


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
