"""YouTube API client abstraction."""


class YouTubeClient:
    def __init__(self, credentials=None):
        self.credentials = credentials

    def upload_video(self, video_path, title, description=""):
        return {
            "status": "queued",
            "video": video_path,
            "title": title,
            "description": description,
        }

    def get_channel_info(self):
        return {"status": "connected"}
