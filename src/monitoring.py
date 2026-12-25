"""Production monitoring foundation for Stickman Studio."""

from datetime import datetime


def health_snapshot():
    return {
        "service": "stickman-studio",
        "status": "ready",
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    print(health_snapshot())
