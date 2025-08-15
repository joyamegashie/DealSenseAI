import unittest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from security.input_validator import InputValidator
from security.encryption import PasswordHasher, TokenGenerator, DataMasking, EncryptionManager
from security.csrf_protection import CSRFProtection

class InputValidationTestCase(unittest.TestCase):
    """Test cases for input validation and sanitization."""
    
    def test_sanitize_string_basic(self):
        """Test basic string sanitization."""
        result = InputValidator.sanitize_string("Hello World")
        self.assertEqual(result, "Hello World")
    
    def test_sanitize_string_with_html(self):
        """Test string sanitization with HTML."""
        malicious_html = "<script>alert('xss')</script>Hello"
        result = InputValidator.sanitize_string(malicious_html)
        self.assertNotIn("<script>", result)
        self.assertIn("Hello", result)
    
    def test_sanitize_string_with_length_limit(self):
        """Test string sanitization with length limit."""
        long_string = "A" * 100
        result = InputValidator.sanitize_string(long_string, max_length=50)
        self.assertEqual(len(result), 50)
    
    def test_validate_email_valid(self):
        """Test email validation with valid emails."""
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "test+tag@example.org"
        ]
        
        for email in valid_emails:
            with self.subTest(email=email):
                self.assertTrue(InputValidator.validate_email(email))
    
    def test_validate_email_invalid(self):
        """Test email validation with invalid emails."""
        invalid_emails = [
            "invalid-email",
            "@example.com",
            "test@",
            "test..test@example.com",
            "test@example",
            ""
        ]
        
        for email in invalid_emails:
            with self.subTest(email=email):
                self.assertFalse(InputValidator.validate_email(email))
    
    def test_validate_url_valid(self):
        """Test URL validation with valid URLs."""
        valid_urls = [
            "https://example.com",
            "http://subdomain.example.com/path",
            "https://example.com:8080/path?query=value"
        ]
        
        for url in valid_urls:
            with self.subTest(url=url):
                self.assertTrue(InputValidator.validate_url(url))
    
    def test_validate_url_invalid(self):
        """Test URL validation with invalid URLs."""
        invalid_urls = [
            "not-a-url",
            "ftp://example.com",  # Wrong scheme
            "javascript:alert('xss')",
            "",
            "http://"
        ]
        
        for url in invalid_urls:
            with self.subTest(url=url):
                self.assertFalse(InputValidator.validate_url(url))
    
    def test_detect_sql_injection(self):
        """Test SQL injection detection."""
        sql_injection_attempts = [
            "'; DROP TABLE users; --",
            "1 OR 1=1",
            "UNION SELECT * FROM passwords",
            "admin'--",
            "1; DELETE FROM companies"
        ]
        
        for attempt in sql_injection_attempts:
            with self.subTest(attempt=attempt):
                self.assertTrue(InputValidator.detect_sql_injection(attempt))
    
    def test_detect_xss(self):
        """Test XSS detection."""
        xss_attempts = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "<img src=x onerror=alert('xss')>",
            "<iframe src='javascript:alert(1)'></iframe>"
        ]
        
        for attempt in xss_attempts:
            with self.subTest(attempt=attempt):
                self.assertTrue(InputValidator.detect_xss(attempt))
    
    def test_validate_integer(self):
        """Test integer validation."""
        # Valid integers
        self.assertEqual(InputValidator.validate_integer("123"), 123)
        self.assertEqual(InputValidator.validate_integer(456), 456)
        self.assertEqual(InputValidator.validate_integer("0"), 0)
        
        # Invalid integers
        self.assertIsNone(InputValidator.validate_integer("abc"))
        self.assertIsNone(InputValidator.validate_integer("12.34"))
        self.assertIsNone(InputValidator.validate_integer(""))
        
        # Range validation
        self.assertEqual(InputValidator.validate_integer("50", min_val=10, max_val=100), 50)
        self.assertIsNone(InputValidator.validate_integer("5", min_val=10, max_val=100))
        self.assertIsNone(InputValidator.validate_integer("150", min_val=10, max_val=100))
    
    def test_validate_company_data(self):
        """Test company data validation."""
        valid_data = {
            'name': 'Test Company',
            'domain': 'test.com',
            'industry': 'Technology',
            'founded_year': 2020,
            'employee_count': 50,
            'overall_score': 0.85
        }
        
        result = InputValidator.validate_company_data(valid_data)
        self.assertEqual(result['name'], 'Test Company')
        self.assertEqual(result['founded_year'], 2020)
        self.assertEqual(result['overall_score'], 0.85)
    
    def test_validate_company_data_invalid(self):
        """Test company data validation with invalid data."""
        invalid_data = {
            'name': '',  # Empty name
            'domain': 'invalid-domain',
            'founded_year': 1500,  # Too old
            'overall_score': 1.5  # Out of range
        }
        
        with self.assertRaises(ValueError):
            InputValidator.validate_company_data(invalid_data)
    
    def test_validate_user_data(self):
        """Test user data validation."""
        valid_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'securepassword123'
        }
        
        result = InputValidator.validate_user_data(valid_data)
        self.assertEqual(result['username'], 'testuser')
        self.assertEqual(result['email'], 'test@example.com')
        self.assertEqual(result['password'], 'securepassword123')
    
    def test_validate_user_data_invalid(self):
        """Test user data validation with invalid data."""
        # Invalid username
        with self.assertRaises(ValueError):
            InputValidator.validate_user_data({'username': 'ab'})  # Too short
        
        # Invalid email
        with self.assertRaises(ValueError):
            InputValidator.validate_user_data({'email': 'invalid-email'})
        
        # Invalid password
        with self.assertRaises(ValueError):
            InputValidator.validate_user_data({'password': '123'})  # Too short


class EncryptionTestCase(unittest.TestCase):
    """Test cases for encryption functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.encryption_manager = EncryptionManager()
    
    def test_encrypt_decrypt_string(self):
        """Test string encryption and decryption."""
        plaintext = "This is a secret message"
        
        # Encrypt
        encrypted = self.encryption_manager.encrypt_string(plaintext)
        self.assertNotEqual(encrypted, plaintext)
        self.assertIsInstance(encrypted, str)
        
        # Decrypt
        decrypted = self.encryption_manager.decrypt_string(encrypted)
        self.assertEqual(decrypted, plaintext)
    
    def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "securepassword123"
        
        # Hash password
        hashed_password, salt = PasswordHasher.hash_password(password)
        self.assertNotEqual(hashed_password, password)
        self.assertIsInstance(hashed_password, str)
        self.assertIsInstance(salt, str)
        
        # Verify correct password
        self.assertTrue(PasswordHasher.verify_password(password, hashed_password, salt))
        
        # Verify incorrect password
        self.assertFalse(PasswordHasher.verify_password("wrongpassword", hashed_password, salt))
    
    def test_token_generation(self):
        """Test secure token generation."""
        # API key
        api_key = TokenGenerator.generate_api_key()
        self.assertIsInstance(api_key, str)
        self.assertGreater(len(api_key), 20)
        
        # Session token
        session_token = TokenGenerator.generate_session_token()
        self.assertIsInstance(session_token, str)
        self.assertGreater(len(session_token), 20)
        
        # Reset token
        reset_token = TokenGenerator.generate_reset_token()
        self.assertIsInstance(reset_token, str)
        self.assertGreater(len(reset_token), 20)
        
        # Tokens should be unique
        self.assertNotEqual(api_key, session_token)
        self.assertNotEqual(session_token, reset_token)
    
    def test_data_masking(self):
        """Test data masking functionality."""
        # Email masking
        email = "test@example.com"
        masked_email = DataMasking.mask_email(email)
        self.assertNotEqual(masked_email, email)
        self.assertIn("@example.com", masked_email)
        self.assertIn("*", masked_email)
        
        # Phone masking
        phone = "1234567890"
        masked_phone = DataMasking.mask_phone(phone)
        self.assertNotEqual(masked_phone, phone)
        self.assertIn("*", masked_phone)
        
        # Credit card masking
        card = "1234567890123456"
        masked_card = DataMasking.mask_credit_card(card)
        self.assertNotEqual(masked_card, card)
        self.assertTrue(masked_card.startswith("1234"))
        self.assertTrue(masked_card.endswith("3456"))
        self.assertIn("*", masked_card)
        
        # API key masking
        api_key = "abcdefghijklmnopqrstuvwxyz"
        masked_key = DataMasking.mask_api_key(api_key)
        self.assertNotEqual(masked_key, api_key)
        self.assertTrue(masked_key.startswith("abcd"))
        self.assertTrue(masked_key.endswith("wxyz"))
        self.assertIn("*", masked_key)


class CSRFProtectionTestCase(unittest.TestCase):
    """Test cases for CSRF protection."""
    
    def test_generate_csrf_token(self):
        """Test CSRF token generation."""
        # Mock session
        import flask
        with flask.Flask(__name__).test_request_context():
            flask.session.permanent = True
            
            token = CSRFProtection.generate_csrf_token()
            self.assertIsInstance(token, str)
            self.assertGreater(len(token), 20)
            
            # Token should be stored in session
            self.assertEqual(flask.session.get('csrf_token'), token)
            self.assertIsNotNone(flask.session.get('csrf_token_time'))
    
    def test_validate_csrf_token(self):
        """Test CSRF token validation."""
        import flask
        with flask.Flask(__name__).test_request_context():
            flask.session.permanent = True
            
            # Generate token
            token = CSRFProtection.generate_csrf_token()
            
            # Valid token should pass
            self.assertTrue(CSRFProtection.validate_csrf_token(token))
            
            # Invalid token should fail
            self.assertFalse(CSRFProtection.validate_csrf_token("invalid_token"))
            
            # Empty token should fail
            self.assertFalse(CSRFProtection.validate_csrf_token(""))
            self.assertFalse(CSRFProtection.validate_csrf_token(None))


class SecurityIntegrationTestCase(unittest.TestCase):
    """Integration tests for security components."""
    
    def test_input_validation_with_encryption(self):
        """Test input validation combined with encryption."""
        # Validate and sanitize input
        user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'securepassword123'
        }
        
        validated_data = InputValidator.validate_user_data(user_data)
        
        # Hash the password
        hashed_password, salt = PasswordHasher.hash_password(validated_data['password'])
        
        # Encrypt sensitive data
        encryption_manager = EncryptionManager()
        encrypted_email = encryption_manager.encrypt_string(validated_data['email'])
        
        # Verify everything works together
        self.assertEqual(validated_data['username'], 'testuser')
        self.assertNotEqual(hashed_password, 'securepassword123')
        self.assertNotEqual(encrypted_email, 'test@example.com')
        
        # Verify we can decrypt and verify
        decrypted_email = encryption_manager.decrypt_string(encrypted_email)
        self.assertEqual(decrypted_email, 'test@example.com')
        
        self.assertTrue(PasswordHasher.verify_password('securepassword123', hashed_password, salt))
    
    def test_comprehensive_data_protection(self):
        """Test comprehensive data protection workflow."""
        # Simulate processing sensitive company data
        company_data = {
            'name': '<script>alert("xss")</script>TechCorp',
            'email': 'contact@techcorp.com',
            'api_key': 'sk_live_abcdefghijklmnopqrstuvwxyz123456',
            'revenue': '1000000'
        }
        
        # Step 1: Input validation and sanitization
        sanitized_name = InputValidator.sanitize_string(company_data['name'])
        self.assertNotIn('<script>', sanitized_name)
        self.assertIn('TechCorp', sanitized_name)
        
        # Step 2: Email validation
        self.assertTrue(InputValidator.validate_email(company_data['email']))
        
        # Step 3: Encrypt sensitive data
        encryption_manager = EncryptionManager()
        encrypted_email = encryption_manager.encrypt_string(company_data['email'])
        encrypted_api_key = encryption_manager.encrypt_string(company_data['api_key'])
        
        # Step 4: Mask data for logging
        masked_email = DataMasking.mask_email(company_data['email'])
        masked_api_key = DataMasking.mask_api_key(company_data['api_key'])
        
        # Verify protection measures
        self.assertNotEqual(encrypted_email, company_data['email'])
        self.assertNotEqual(encrypted_api_key, company_data['api_key'])
        self.assertIn('*', masked_email)
        self.assertIn('*', masked_api_key)
        
        # Verify we can still access the original data when needed
        decrypted_email = encryption_manager.decrypt_string(encrypted_email)
        decrypted_api_key = encryption_manager.decrypt_string(encrypted_api_key)
        self.assertEqual(decrypted_email, company_data['email'])
        self.assertEqual(decrypted_api_key, company_data['api_key'])


if __name__ == '__main__':
    unittest.main()

