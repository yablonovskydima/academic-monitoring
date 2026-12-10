from bff_service.schemas.students import AttentionLevel

URGENT_RANKS = {0, 1, 2, 3}


def attention_rank(item: dict) -> int:
    levels = {risk["risk_type"]: risk["level"] for risk in item.get("risks", [])}

    if levels.get("exam_admission_denial") == "high":
        return 0
    if levels.get("expulsion") == "high":
        return 1
    if levels.get("academic_debt") == "high":
        return 2
    if item["index_category"] == "low":
        return 3
    if "moderate" in levels.values() or item["index_category"] == "medium":
        return 4
    return 5


def attention_level(rank: int) -> AttentionLevel:
    if rank in URGENT_RANKS:
        return AttentionLevel.urgent
    if rank == 4:
        return AttentionLevel.watch
    return AttentionLevel.ok
