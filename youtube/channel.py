"""YouTube channel connection management."""
from dataclasses import dataclass


@dataclass
class ChannelConnection:
    channel_id: str
    owner_id: str
    access_token: str
    refresh_token: str


class ChannelManager:
    def __init__(self):
        self.channels = {}

    def connect(self, connection: ChannelConnection):
        self.channels[connection.owner_id] = connection
        return {"status": "connected", "channel_id": connection.channel_id}

    def get(self, owner_id: str):
        return self.channels.get(owner_id)
