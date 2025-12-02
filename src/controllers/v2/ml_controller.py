from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...db import get_db
from ...repositories.reading_repository import get_reading_by_id
from ...services.ml_service import ml_service

router = APIRouter(prefix="/readings", tags=["ml"])


@router.get("/{id}/predict", status_code=status.HTTP_200_OK)
def predict_reading(id: int, db: Session = Depends(get_db)):
    """Predict based on a reading's metrics."""
    reading = get_reading_by_id(db, id)
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")

    try:
        prediction = ml_service.predict_reading(reading.metrics)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

    return prediction
