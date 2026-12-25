"""Encrypted secret storage abstraction."""
import os
from cryptography.fernet import Fernet


class SecretVault:
    def __init__(self, key=None):
        self.key = key or os.getenv("SECRET_KEY") or Fernet.generate_key()
        self.cipher = Fernet(self.key)

    def encrypt(self, value: str) -> str:
        return self.cipher.encrypt(value.encode()).decode()

    def decrypt(self, value: str) -> str:
        return self.cipher.decrypt(value.encode()).decode()
