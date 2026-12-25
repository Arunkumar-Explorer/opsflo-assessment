import re


def calculate_downtime(hours: float, cost_per_hour: float) -> dict:
    total_cost = float(hours) * float(cost_per_hour)
    return {"total_cost": round(total_cost, 2)}


def estimate_repair_cost(parts_cost: float, labor_cost: float) -> dict:
    total_cost = float(parts_cost) + float(labor_cost)
    return {"total_cost": round(total_cost, 2)}


def generate_summary(report_text: str) -> dict:
    text = re.sub(r"\s+", " ", report_text).strip()
    if not text:
        return {"summary": ""}

    sentences = re.split(r"(?<=[.!?])\s+", text)
    summary = " ".join(sentences[:2]).strip()
    if len(summary) > 280:
        summary = summary[:277].rsplit(" ", 1)[0] + "..."
    return {"summary": summary}
