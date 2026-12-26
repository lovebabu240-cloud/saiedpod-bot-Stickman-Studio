"""YouTube upload integration for Stickman Studio."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_URI = "https://oauth2.googleapis.com/token"


@dataclass
class UploadResult:
    video_id: str
    status: str
    title: str
    video_path: str
    reason: str | None = None


class YouTubeUploader:
    def __init__(self) -> None:
        self.client_id = os.getenv("YOUTUBE_CLIENT_ID")
        self.client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")
        self.refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN")

    def is_configured(self) -> bool:
        return all([self.client_id, self.client_secret, self.refresh_token])

    def _credentials(self) -> Credentials:
        if not self.is_configured():
            raise RuntimeError(
                "Missing YouTube OAuth environment variables. Set YOUTUBE_CLIENT_ID, "
                "YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN."
            )

        credentials = Credentials(
            token=None,
            refresh_token=self.refresh_token,
            token_uri=TOKEN_URI,
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=SCOPES,
        )
        credentials.refresh(Request())
        return credentials

    def _service(self):
        return build("youtube", "v3", credentials=self._credentials())

    def _resumable_upload(self, request):
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status is not None:
                print(f"Upload progress: {int(status.progress() * 100)}%")
        return response

    def upload(
        self,
        video_path: str | Path,
        title: str,
        description: str,
        tags: Iterable[str] | None = None,
        privacy_status: str = "private",
    ) -> dict:
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        if not self.is_configured():
            result = UploadResult(
                video_id="",
                status="skipped",
                title=title,
                video_path=str(video_path),
                reason="missing_youtube_oauth_credentials",
            )
            return asdict(result)

        youtube = self._service()
        body = {
            "snippet": {
                "title": title[:100],
                "description": description,
                "tags": list(tags or []),
                "categoryId": "22",
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }
        media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = self._resumable_upload(request)
        video_id = response.get("id", "") if isinstance(response, dict) else ""
        result = UploadResult(video_id=video_id, status="uploaded", title=title, video_path=str(video_path))
        return asdict(result)
