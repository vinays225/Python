from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import AgentConfig, IncidentType

INCIDENT_TYPES = ["Application", "Infrastructure", "Security", "Performance", "Availability"]
AGENTS = ["log", "heap", "thread", "metrics", "advisor", "triage", "threat_intel"]


def seed_reference_data(db: Session) -> None:
    for name in INCIDENT_TYPES:
        if not db.scalar(select(IncidentType).where(IncidentType.name == name)):
            db.add(IncidentType(name=name))
    for name in AGENTS:
        if not db.scalar(select(AgentConfig).where(AgentConfig.name == name)):
            db.add(AgentConfig(name=name, instructions=f"Analyze forensic {name} evidence."))
    db.commit()

