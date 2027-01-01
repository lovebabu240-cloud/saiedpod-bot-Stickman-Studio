"""Upload rendered videos to YouTube using OAuth refresh-token credentials."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


class YouTubeUploader:
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

    def __init__(self) -> None:
        self.client_id = (os.getenv("YOUTUBE_CLIENT_ID") or "").strip()
        self.client_secret = (os.getenv("YOUTUBE_CLIENT_SECRET") or "").strip()
        self.refresh_token = (os.getenv("YOUTUBE_REFRESH_TOKEN") or "").strip()

    def validate_credentials(self) -> None:
        missing = [
            name
            for name, value in (
                ("YOUTUBE_CLIENT_ID", self.client_id),
                ("YOUTUBE_CLIENT_SECRET", self.client_secret),
                ("YOUTUBE_REFRESH_TOKEN", self.refresh_token),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing required YouTube secrets: {', '.join(missing)}")

    def _credentials(self) -> Credentials:
        creds = Credentials(
            token=None,
            refresh_token=self.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=self.SCOPES,
        )
        creds.refresh(Request())
        return creds

    @staticmethod
    def _normalize_privacy_status(privacy_status: str | None) -> str:
        status = (privacy_status or "public").strip().lower()
        return status if status in {"private", "unlisted", "public"} else "public"

    def upload(self, video_path: str | Path, title: str, description: str, tags: list[str], privacy_status: str = "public") -> dict[str, Any]:
        self.validate_credentials()
        path = Path(video_path)
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Video file not found: {path}")

        privacy_status = self._normalize_privacy_status(privacy_status)

        youtube = build("youtube", "v3", credentials=self._credentials(), cache_discovery=False)
        request_body = {
            "snippet": {"title": title[:100], "description": description, "tags": tags, "categoryId": "24"},
            "status": {"privacyStatus": privacy_status},
        }
        media = MediaFileUpload(str(path), chunksize=-1, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=request_body, media_body=media)
        response = request.execute()
        return {"status": "uploaded", "video_id": response.get("id"), "privacy_status": privacy_status}
