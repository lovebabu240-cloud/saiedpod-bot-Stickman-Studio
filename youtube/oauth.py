"""Google OAuth foundation for YouTube integrations."""
import os


class GoogleOAuthConfig:
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")


def build_oauth_config():
    return {
        "client_id": GoogleOAuthConfig.client_id,
        "client_secret": GoogleOAuthConfig.client_secret,
        "redirect_uri": GoogleOAuthConfig.redirect_uri,
        "scopes": ["https://www.googleapis.com/auth/youtube.upload"],
    }
