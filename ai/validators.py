"""Validation helpers for AI production pipeline."""


class AIValidator:
    def validate_script(self, script: str):
        errors = []

        if not script or not script.strip():
            errors.append("empty_script")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }

    def validate_provider_response(self, response: dict):
        required = ["status"]
        missing = [key for key in required if key not in response]

        return {
            "valid": not missing,
            "missing": missing,
        }
