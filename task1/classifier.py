from .models import MaintenanceResult


ELECTRICAL_TERMS = (
    "wire", "wiring", "motor", "power", "electrical", "current",
    "voltage", "battery", "cable", "overheating", "burning smell",
    "sparks", "short circuit", "trip",
)
MECHANICAL_TERMS = (
    "belt", "gear", "bearing", "pump", "conveyor", "mechanical",
    "shaft", "valve", "leak", "oil", "vibration", "noise",
    "jam", "broken", "blades",
)
SENSOR_TERMS = (
    "sensor", "temperature", "pressure", "gauge", "reading",
    "display", "calibration", "thermometer",
)

HIGH_TERMS = (
    "stopped", "not working", "down", "failed", "failure",
    "burning", "smoke", "sparks", "overheating", "hazard",
    "danger", "leak", "fire", "electrical shock",
)
MEDIUM_TERMS = (
    "reduced", "slow", "intermittent", "not responding",
    "fluctuat", "vibrat", "noise", "unusual", "inaccurate",
    "damaged", "malfunction",
)


def classify_category(complaint: str) -> str:
    text = complaint.lower()
    matches = []
    if any(term in text for term in ELECTRICAL_TERMS):
        matches.append("Electrical")
    if any(term in text for term in MECHANICAL_TERMS):
        matches.append("Mechanical")
    if any(term in text for term in SENSOR_TERMS):
        matches.append("Sensor")

    if len(matches) == 1:
        return matches[0]
    if "stopped" in text or "overheating" in text:
        if "motor" in text or "wiring" in text or "power" in text:
            return "Electrical"
    return "Unknown" if not matches or len(matches) > 1 else matches[0]


def assign_priority(complaint: str) -> str:
    text = complaint.lower()
    wiring_damage = (
        any(term in text for term in ("wire", "wiring", "cable"))
        and any(term in text for term in ("damaged", "frayed", "cut", "broken", "exposed"))
    )
    if wiring_damage:
        return "High"
    if any(term in text for term in HIGH_TERMS):
        return "High"
    if any(term in text for term in MEDIUM_TERMS):
        return "Medium"
    return "Low"


def process_complaint(complaint: str) -> MaintenanceResult:
    return MaintenanceResult(
        complaint=complaint,
        category=classify_category(complaint),
        priority=assign_priority(complaint),
    )
