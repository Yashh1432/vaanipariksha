"""
AES Encryption utilities for securing response data.
"""
import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class EncryptionHandler:
    """Handles AES encryption and decryption of sensitive data."""

    def __init__(self, key=None):
        if key:
            # Derive a Fernet-compatible key from the provided key
            self._fernet = Fernet(self._derive_key(key))
        else:
            # Generate a new key (only used when no application key is supplied)
            self._key = Fernet.generate_key()
            self._fernet = Fernet(self._key)

    @staticmethod
    def _derive_key(password):
        """Derive a Fernet key from a password string."""
        if isinstance(password, str):
            password = password.encode()
        # Fixed salt for deterministic key derivation (sufficient for this demo system)
        salt = b'vaanipariksha_salt_v1'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key

    def encrypt(self, plaintext):
        """
        Encrypt a plaintext string.

        Args:
            plaintext: str to encrypt

        Returns:
            str: base64-encoded ciphertext
        """
        if not plaintext:
            return None
        if isinstance(plaintext, str):
            plaintext = plaintext.encode('utf-8')
        encrypted = self._fernet.encrypt(plaintext)
        return encrypted.decode('utf-8')

    def decrypt(self, ciphertext):
        """
        Decrypt a ciphertext string.

        Args:
            ciphertext: base64-encoded ciphertext

        Returns:
            str: decrypted plaintext
        """
        if not ciphertext:
            return None
        if isinstance(ciphertext, str):
            ciphertext = ciphertext.encode('utf-8')
        decrypted = self._fernet.decrypt(ciphertext)
        return decrypted.decode('utf-8')


_cached_handler = None


def get_encryption_handler():
    """
    Return a process-wide EncryptionHandler, deriving the key from:
    1. Flask app config ENCRYPTION_KEY (when in an app context), or
    2. ENCRYPTION_KEY environment variable as a fallback.
    """
    global _cached_handler
    if _cached_handler is not None:
        return _cached_handler

    key = None
    # Try Flask application config if available
    try:
        from flask import current_app

        if current_app and current_app.config.get('ENCRYPTION_KEY'):
            key = current_app.config['ENCRYPTION_KEY']
    except Exception:
        # Not in an application context; fall back to environment
        key = os.environ.get('ENCRYPTION_KEY')

    if not key:
        key = os.environ.get('ENCRYPTION_KEY', 'vaanipariksha-default-enc-key!!')

    _cached_handler = EncryptionHandler(key=key)
    return _cached_handler

