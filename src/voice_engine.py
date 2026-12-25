"""Voice generation abstraction."""

class VoiceEngine:
    def create_voice_track(self, text: str):
        return {"text": text, "status": "ready"}
