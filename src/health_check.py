"""Basic production health checks."""

from datetime import datetime


def health_status():
    return {
        "status": "ok",
        "service": "stickman-studio",
        "timestamp": datetime.utcnow().isoformat()
    }
