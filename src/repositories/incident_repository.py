from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from ..models.incidents import Incident


def create_incident(
    db: Session,
    triggered_at: datetime,
    status: str,
    room_id: str,
) -> Incident:
    """Create a single incident with uuid, triggered_at, status, and room_id."""
    # Ensure triggered_at is string if model expects string
    triggered_at_str = (
        triggered_at if isinstance(triggered_at, str) else triggered_at.isoformat()
    )
    incident = Incident(
        triggered_at=triggered_at_str,
        status=status,
        room_id=room_id,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def create_incident_supabase(
    db: Session, sensor_id: int, ts: datetime, metrics: Dict[str, Any]
) -> Incident:
    """Create a single incident."""
    # Ensure ts is string if model expects string
    ts_str = ts if isinstance(ts, str) else ts.isoformat()
    incident = Incident(sensor_id=sensor_id, ts=ts_str, metrics=metrics)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def bulk_create_incidents(db: Session, incidents_data: List[Dict[str, Any]]) -> int:
    """Bulk create multiple incidents. Returns count of inserted incidents."""
    incidents = []
    for data in incidents_data:
        triggered_at = data["triggered_at"]
        triggered_at_str = (
            triggered_at
            if isinstance(triggered_at, str)
            else triggered_at.isoformat()
        )
        incidents.append(
            Incident(
                triggered_at=triggered_at_str,
                status=data["status"],
                room_id=data["room_id"],
            )
        )

    if not incidents:
        return 0

    db.add_all(incidents)
    db.commit()
    return len(incidents)
