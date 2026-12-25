"""Publishing workflow foundation."""


class Publisher:
    def prepare_upload(self, video_file, metadata):
        return {
            "video": video_file,
            "metadata": metadata,
            "status": "ready"
        }
