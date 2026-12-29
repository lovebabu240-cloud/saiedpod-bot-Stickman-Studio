"""YouTube upload integration for Stickman Studio."""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_URI = "https://oauth2.googleapis.com/token"
ALLOWED_PRIVACY_STATUSES = {"private", "unlisted", "public"}


@dataclass
class UploadResult:
    video_id: str
    status: str
    title: str
    video_path: str
    reason: str | None = None


class YouTubeUploader:
    """YouTube OAuth client with an explicit preflight before production work."""

    def __init__(self) -> None:
        self.client_id = self._clean_secret("YOUTUBE_CLIENT_ID")
        self.client_secret = self._clean_secret("YOUTUBE_CLIENT_SECRET")
        self.refresh_token = self._clean_secret("YOUTUBE_REFRESH_TOKEN")
        self._cached_credentials: Credentials | None = None

    @staticmethod
    def _clean_secret(name: str) -> str | None:
        value = os.getenv(name)
        if value is None:
            return None
        cleaned = value.strip().strip('"').strip("'").strip()
        return cleaned or None

    def is_configured(self) -> bool:
        return all([self.client_id, self.client_secret, self.refresh_token])

    @staticmethod
    def _status_code(exc: Exception) -> int | None:
        response = getattr(exc, "resp", None)
        status = getattr(response, "status", None)
        try:
            return int(status)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _is_transient_error(cls, exc: Exception) -> bool:
        status = cls._status_code(exc)
        if status in {429, 500, 502, 503, 504}:
            return True

        message = str(exc).lower()
        transient_markers = (
            "rate limit",
            "quota exceeded",
            "backend error",
            "internal error",
            "timeout",
            "timed out",
            "temporarily unavailable",
            "connection reset",
        )
        return any(marker in message for marker in transient_markers)

    def _credentials(self) -> Credentials:
        if not self.is_configured():
            raise RuntimeError(
                "Missing YouTube OAuth environment variables. Set YOUTUBE_CLIENT_ID, "
                "YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN."
            )
        if self._cached_credentials is not None and self._cached_credentials.valid:
            return self._cached_credentials

        credentials = Credentials(
            token=None,
            refresh_token=self.refresh_token,
            token_uri=TOKEN_URI,
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=SCOPES,
        )
        try:
            credentials.refresh(Request())
        except RefreshError as exc:
            details = str(exc).lower()
            if "invalid_client" in details or "oauth client was not found" in details:
                raise RuntimeError(
                    "YouTube OAuth rejected the configured client (invalid_client). "
                    "In GitHub Settings > Secrets and variables > Actions, replace "
                    "YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET with the matching "
                    "active OAuth 2.0 client from Google Cloud Console. "
                    "YOUTUBE_REFRESH_TOKEN must have been generated for that exact "
                    "client. If the OAuth client was deleted or recreated, generate a "
                    "new refresh token with the new client and update all three secrets."
                ) from None
            raise RuntimeError(
                "YouTube OAuth refresh failed. Check that the refresh token is valid, "
                "has the YouTube upload scope, and belongs to the configured OAuth client."
            ) from exc

        self._cached_credentials = credentials
        return credentials

    def validate_credentials(self) -> None:
        """Refresh credentials now so OAuth failures happen before rendering."""
        self._credentials()

    def _service(self):
        return build("youtube", "v3", credentials=self._credentials())

    def _resumable_upload(self, request, *, max_attempts: int = 5, base_delay: float = 1.5):
        response = None
        attempt = 0
        delay = base_delay
        while response is None:
            try:
                status, response = request.next_chunk()
            except (HttpError, OSError, TimeoutError, ConnectionError) as exc:
                attempt += 1
                if attempt >= max_attempts or not self._is_transient_error(exc):
                    raise
                time.sleep(delay)
                delay = min(delay * 2.0, 15.0)
                continue

            if status is not None:
                print(f"Upload progress: {int(status.progress() * 100)}%")
        return response

    def _normalize_tags(self, tags: Iterable[str] | None) -> list[str]:
        cleaned: list[str] = []
        for tag in tags or []:
            value = str(tag).strip()
            if value and value not in cleaned:
                cleaned.append(value)
            if len(cleaned) >= 10:
                break
        return cleaned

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
            return asdict(UploadResult(
                video_id="",
                status="skipped",
                title=title,
                video_path=str(video_path),
                reason="missing_youtube_oauth_credentials",
            ))

        privacy_status = (privacy_status or "private").strip().lower()
        if privacy_status not in ALLOWED_PRIVACY_STATUSES:
            raise ValueError(
                f"Invalid privacy_status={privacy_status!r}. Use one of: private, unlisted, public."
            )

        normalized_tags = self._normalize_tags(tags)
        youtube = self._service()
        body = {
            "snippet": {
                "title": title[:100],
                "description": description[:5000],
                "tags": normalized_tags,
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
        return asdict(UploadResult(
            video_id=video_id,
            status="uploaded",
            title=title,
            video_path=str(video_path),
        ))
