"""Quality scoring foundation for Shorts content."""


def score_video_plan(plan):
    checks = {
        "hook": bool(plan.get("hook")),
        "story": bool(plan.get("story")),
        "ending": bool(plan.get("ending")),
    }
    score = sum(checks.values()) / len(checks) * 100
    return {"score": round(score, 2), "checks": checks}
