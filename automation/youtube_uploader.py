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

    @staticmethod
    def _youtube_service(creds: Credentials):
        return build("youtube", "v3", credentials=creds, cache_discovery=False)

    def verify_upload(self, video_id: str, expected_privacy_status: str | None = None, expected_channel_id: str | None = None) -> dict[str, Any]:
        if not video_id:
            raise ValueError("Missing YouTube video ID for verification")

        service = self._youtube_service(self._credentials())
        response = service.videos().list(part="snippet,status", id=video_id).execute()
        items = response.get("items") or []
        if not items:
            raise RuntimeError(f"Uploaded video {video_id} could not be found during verification")

        item = items[0]
        privacy_status = ((item.get("status") or {}).get("privacyStatus") or "").lower()
        channel_id = ((item.get("snippet") or {}).get("channelId") or "").strip()
        status_checks: list[str] = []

        expected_privacy = self._normalize_privacy_status(expected_privacy_status)
        if expected_privacy and privacy_status != expected_privacy:
            status_checks.append(f"privacy_mismatch:{privacy_status}!={expected_privacy}")

        if expected_channel_id and channel_id and channel_id != expected_channel_id.strip():
            status_checks.append(f"channel_mismatch:{channel_id}!={expected_channel_id.strip()}")

        return {
            "video_id": video_id,
            "privacy_status": privacy_status,
            "channel_id": channel_id,
            "verified": not status_checks,
            "checks": status_checks,
        }

    def upload(
        self,
        video_path: str | Path,
        title: str,
        description: str,
        tags: list[str],
        privacy_status: str = "public",
        expected_channel_id: str | None = None,
    ) -> dict[str, Any]:
        self.validate_credentials()
        path = Path(video_path)
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Video file not found: {path}")

        privacy_status = self._normalize_privacy_status(privacy_status)

        youtube = self._youtube_service(self._credentials())
        request_body = {
            "snippet": {"title": title[:100], "description": description, "tags": tags, "categoryId": "24"},
            "status": {"privacyStatus": privacy_status},
        }
        media = MediaFileUpload(str(path), chunksize=-1, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=request_body, media_body=media)
        response = request.execute()

        video_id = response.get("id") or ""
        verification = self.verify_upload(video_id, expected_privacy_status=privacy_status, expected_channel_id=expected_channel_id)
        return {
            "status": "uploaded",
            "video_id": video_id,
            "privacy_status": privacy_status,
            "verification": verification,
        }
