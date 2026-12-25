from dataclasses import asdict, dataclass


CATEGORIES = ("Electrical", "Mechanical", "Sensor", "Unknown")
PRIORITIES = ("Low", "Medium", "High")


@dataclass(frozen=True)
class MaintenanceResult:
    complaint: str
    category: str
    priority: str

    def __post_init__(self) -> None:
        complaint = self.complaint.strip()
        if not complaint:
            raise ValueError("complaint must not be empty")
        if len(complaint) > 5000:
            raise ValueError("complaint must be at most 5000 characters")
        if self.category not in CATEGORIES:
            raise ValueError(f"category must be one of {CATEGORIES}")
        if self.priority not in PRIORITIES:
            raise ValueError(f"priority must be one of {PRIORITIES}")
        object.__setattr__(self, "complaint", complaint)

    def to_dict(self) -> dict:
        return asdict(self)
