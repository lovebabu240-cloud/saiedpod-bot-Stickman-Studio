"""YouTube publishing adapter foundation."""


class YouTubePublisher:
    def prepare_upload(self, video_path, metadata):
        return {
            "video": video_path,
            "metadata": metadata,
            "status": "ready"
        }
