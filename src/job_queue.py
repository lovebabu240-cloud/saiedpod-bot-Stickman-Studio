"""Rendering job queue foundation."""

class RenderQueue:
    def __init__(self):
        self.jobs = []

    def add_job(self, job):
        self.jobs.append(job)

    def pending_jobs(self):
        return self.jobs
