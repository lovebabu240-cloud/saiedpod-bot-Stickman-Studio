"""Asset library manager for Stickman Studio."""

ASSET_TYPES = ["characters", "backgrounds", "sounds", "effects"]


def list_asset_categories():
    return ASSET_TYPES


def create_asset_reference(name, asset_type):
    return {
        "name": name,
        "type": asset_type,
        "status": "ready"
    }
