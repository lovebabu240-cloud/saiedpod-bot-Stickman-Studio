"""AI output quality evaluation utilities."""


class QualityChecker:
    """Checks generated AI assets before production use."""

    def __init__(self, min_length: int = 20):
        self.min_length = min_length

    def check_text(self, text: str):
        text = text or ""
        issues = []

        if len(text.strip()) < self.min_length:
            issues.append("content_too_short")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "score": max(0, 100 - (len(issues) * 25)),
        }

    def validate_scene(self, scene: dict):
        required = ["title", "description"]
        missing = [key for key in required if not scene.get(key)]
        return {
            "passed": not missing,
            "missing": missing,
        }
