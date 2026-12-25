"""Video publishing scheduler foundation."""
from datetime import datetime


class UploadScheduler:
    def __init__(self):
        self.queue = []

    def schedule(self, video, publish_time: datetime):
        job = {"video": video, "publish_time": publish_time, "status": "scheduled"}
        self.queue.append(job)
        return job

    def pending(self):
        return self.queue
