import os
import base64
import hashlib
import secrets
from typing import Optional, Tuple
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import logging

logger = logging.getLogger(__name__)

class EncryptionManager:
    """
    Comprehensive encryption manager for DealSense AI platform.
    Handles data encryption at rest and provides secure key management.
    """
    
    def __init__(self, master_key: Optional[str] = None):
        """
        Initialize encryption manager.
        
        Args:
            master_key: Master encryption key (if None, will be generated)
        """
        if master_key:
            self.master_key = master_key.encode()
        else:
            self.master_key = self._generate_master_key()
        
        self.fernet = self._create_fernet_cipher()
    
    def _generate_master_key(self) -> bytes:
        """Generate a new master encryption key."""
        return Fernet.generate_key()
    
    def _create_fernet_cipher(self) -> Fernet:
        """Create Fernet cipher instance."""
        return Fernet(self.master_key)
    
    def encrypt_string(self, plaintext: str) -> str:
        """
        Encrypt a string using Fernet symmetric encryption.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not isinstance(plaintext, str):
            plaintext = str(plaintext)
        
        try:
            encrypted = self.fernet.encrypt(plaintext.encode())
            return base64.b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise
    
    def decrypt_string(self, encrypted_data: str) -> str:
        """
        Decrypt a string using Fernet symmetric encryption.
        
        Args:
            encrypted_data: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext string
        """
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode())
            decrypted = self.fernet.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise
    
    def encrypt_file(self, file_path: str, output_path: Optional[str] = None) -> str:
        """
        Encrypt a file.
        
        Args:
            file_path: Path to file to encrypt
            output_path: Path for encrypted file (if None, adds .enc extension)
            
        Returns:
            Path to encrypted file
        """
        if output_path is None:
            output_path = file_path + '.enc'
        
        try:
            with open(file_path, 'rb') as infile:
                data = infile.read()
            
            encrypted_data = self.fernet.encrypt(data)
            
            with open(output_path, 'wb') as outfile:
                outfile.write(encrypted_data)
            
            logger.info(f"File encrypted: {file_path} -> {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"File encryption failed: {e}")
            raise
    
    def decrypt_file(self, encrypted_file_path: str, output_path: Optional[str] = None) -> str:
        """
        Decrypt a file.
        
        Args:
            encrypted_file_path: Path to encrypted file
            output_path: Path for decrypted file (if None, removes .enc extension)
            
        Returns:
            Path to decrypted file
        """
        if output_path is None:
            if encrypted_file_path.endswith('.enc'):
                output_path = encrypted_file_path[:-4]
            else:
                output_path = encrypted_file_path + '.dec'
        
        try:
            with open(encrypted_file_path, 'rb') as infile:
                encrypted_data = infile.read()
            
            decrypted_data = self.fernet.decrypt(encrypted_data)
            
            with open(output_path, 'wb') as outfile:
                outfile.write(decrypted_data)
            
            logger.info(f"File decrypted: {encrypted_file_path} -> {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"File decryption failed: {e}")
            raise


class PasswordHasher:
    """
    Secure password hashing using PBKDF2 with SHA-256.
    Provides protection against rainbow table and brute force attacks.
    """
    
    ITERATIONS = 100000  # OWASP recommended minimum
    SALT_LENGTH = 32     # 256 bits
    KEY_LENGTH = 32      # 256 bits
    
    @staticmethod
    def hash_password(password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:
        """
        Hash a password using PBKDF2-SHA256.
        
        Args:
            password: Plain text password
            salt: Salt bytes (if None, will be generated)
            
        Returns:
            Tuple of (hashed_password, salt) as base64 strings
        """
        if salt is None:
            salt = secrets.token_bytes(PasswordHasher.SALT_LENGTH)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=PasswordHasher.KEY_LENGTH,
            salt=salt,
            iterations=PasswordHasher.ITERATIONS,
            backend=default_backend()
        )
        
        key = kdf.derive(password.encode())
        
        # Return base64 encoded hash and salt
        hashed_password = base64.b64encode(key).decode()
        salt_b64 = base64.b64encode(salt).decode()
        
        return hashed_password, salt_b64
    
    @staticmethod
    def verify_password(password: str, hashed_password: str, salt: str) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            password: Plain text password to verify
            hashed_password: Base64 encoded hashed password
            salt: Base64 encoded salt
            
        Returns:
            True if password matches
        """
        try:
            salt_bytes = base64.b64decode(salt.encode())
            stored_hash = base64.b64decode(hashed_password.encode())
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=PasswordHasher.KEY_LENGTH,
                salt=salt_bytes,
                iterations=PasswordHasher.ITERATIONS,
                backend=default_backend()
            )
            
            # Verify the password
            kdf.verify(password.encode(), stored_hash)
            return True
        except Exception:
            return False


class TokenGenerator:
    """
    Secure token generation for various purposes (API keys, session tokens, etc.).
    """
    
    @staticmethod
    def generate_api_key(length: int = 32) -> str:
        """
        Generate a secure API key.
        
        Args:
            length: Length of the key in bytes
            
        Returns:
            URL-safe base64 encoded API key
        """
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def generate_session_token(length: int = 32) -> str:
        """
        Generate a secure session token.
        
        Args:
            length: Length of the token in bytes
            
        Returns:
            Hex encoded session token
        """
        return secrets.token_hex(length)
    
    @staticmethod
    def generate_reset_token(length: int = 32) -> str:
        """
        Generate a secure password reset token.
        
        Args:
            length: Length of the token in bytes
            
        Returns:
            URL-safe base64 encoded reset token
        """
        return secrets.token_urlsafe(length)


class DataMasking:
    """
    Data masking utilities for sensitive information.
    Provides methods to mask PII and sensitive data in logs and responses.
    """
    
    @staticmethod
    def mask_email(email: str) -> str:
        """
        Mask email address for logging/display.
        
        Args:
            email: Email address to mask
            
        Returns:
            Masked email address
        """
        if '@' not in email:
            return email
        
        local, domain = email.split('@', 1)
        
        if len(local) <= 2:
            masked_local = '*' * len(local)
        else:
            masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
        
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """
        Mask phone number for logging/display.
        
        Args:
            phone: Phone number to mask
            
        Returns:
            Masked phone number
        """
        # Remove non-digit characters
        digits = ''.join(filter(str.isdigit, phone))
        
        if len(digits) < 4:
            return '*' * len(digits)
        
        # Show first 2 and last 2 digits
        return digits[:2] + '*' * (len(digits) - 4) + digits[-2:]
    
    @staticmethod
    def mask_credit_card(card_number: str) -> str:
        """
        Mask credit card number for logging/display.
        
        Args:
            card_number: Credit card number to mask
            
        Returns:
            Masked credit card number
        """
        # Remove non-digit characters
        digits = ''.join(filter(str.isdigit, card_number))
        
        if len(digits) < 8:
            return '*' * len(digits)
        
        # Show first 4 and last 4 digits
        return digits[:4] + '*' * (len(digits) - 8) + digits[-4:]
    
    @staticmethod
    def mask_api_key(api_key: str) -> str:
        """
        Mask API key for logging/display.
        
        Args:
            api_key: API key to mask
            
        Returns:
            Masked API key
        """
        if len(api_key) <= 8:
            return '*' * len(api_key)
        
        return api_key[:4] + '*' * (len(api_key) - 8) + api_key[-4:]


# Global encryption manager instance
_encryption_manager = None

def get_encryption_manager() -> EncryptionManager:
    """Get global encryption manager instance."""
    global _encryption_manager
    if _encryption_manager is None:
        # Try to get master key from environment
        master_key = os.environ.get('DEALSENSE_MASTER_KEY')
        _encryption_manager = EncryptionManager(master_key)
    return _encryption_manager

def initialize_encryption(master_key: Optional[str] = None):
    """Initialize global encryption manager with specific key."""
    global _encryption_manager
    _encryption_manager = EncryptionManager(master_key)
    logger.info("Encryption manager initialized")

