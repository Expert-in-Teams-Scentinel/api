from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from ..models.incidents import Incident


def create_incident(
    db: Session, sensor_id: int, ts: datetime, metrics: Dict[str, Any]
) -> Incident:
    """Create a single incident."""
    # Ensure ts is string if model expects string
    ts_str = ts.isoformat() if isinstance(ts, datetime) else str(ts)
    incident = Incident(sensor_id=sensor_id, ts=ts_str, metrics=metrics)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def bulk_create_incidents(db: Session, incidents_data: List[Dict[str, Any]]) -> int:
    """Bulk create multiple incidents. Returns count of inserted incidents."""
    incidents = []
    for data in incidents_data:
        ts = data["ts"]
        ts_str = ts.isoformat() if isinstance(ts, datetime) else str(ts)
        incidents.append(
            Incident(
                sensor_id=data["sensor_id"],
                ts=ts_str,
                metrics=data["metrics"],
            )
        )

    if not incidents:
        return 0

    db.add_all(incidents)
    db.commit()
    return len(incidents)
