"""OAuth integration foundation.

Reserved for Google OAuth / YouTube channel authorization flow.
"""

import os


class OAuthProvider:
    def __init__(self):
        self.client_id = os.getenv("YOUTUBE_CLIENT_ID")
        self.client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")

    def is_configured(self):
        return bool(self.client_id and self.client_secret)
