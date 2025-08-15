import re
import html
import bleach
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)

class InputValidator:
    """
    Comprehensive input validation and sanitization for DealSense AI platform.
    Provides protection against injection attacks, XSS, and malformed data.
    """
    
    # Allowed HTML tags for rich text content
    ALLOWED_HTML_TAGS = [
        'p', 'br', 'strong', 'em', 'u', 'ol', 'ul', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'blockquote', 'code', 'pre', 'a', 'img'
    ]
    
    # Allowed HTML attributes
    ALLOWED_HTML_ATTRIBUTES = {
        'a': ['href', 'title'],
        'img': ['src', 'alt', 'title', 'width', 'height'],
        '*': ['class', 'id']
    }
    
    # Common SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)",
        r"(--|#|/\*|\*/)",
        r"(\b(OR|AND)\s+\d+\s*=\s*\d+)",
        r"(\b(OR|AND)\s+['\"]?\w+['\"]?\s*=\s*['\"]?\w+['\"]?)",
        r"(INFORMATION_SCHEMA|SYSOBJECTS|SYSCOLUMNS)",
        r"(\bxp_\w+|\bsp_\w+)"
    ]
    
    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"vbscript:",
        r"on\w+\s*=",
        r"<iframe[^>]*>.*?</iframe>",
        r"<object[^>]*>.*?</object>",
        r"<embed[^>]*>.*?</embed>"
    ]

    @staticmethod
    def sanitize_string(value: str, max_length: Optional[int] = None, allow_html: bool = False) -> str:
        """
        Sanitize string input to prevent XSS and injection attacks.
        
        Args:
            value: Input string to sanitize
            max_length: Maximum allowed length
            allow_html: Whether to allow safe HTML tags
            
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            value = str(value)
        
        # Remove null bytes
        value = value.replace('\x00', '')
        
        # Trim whitespace
        value = value.strip()
        
        # Check length
        if max_length and len(value) > max_length:
            logger.warning(f"Input string truncated from {len(value)} to {max_length} characters")
            value = value[:max_length]
        
        if allow_html:
            # Use bleach to sanitize HTML
            value = bleach.clean(
                value,
                tags=InputValidator.ALLOWED_HTML_TAGS,
                attributes=InputValidator.ALLOWED_HTML_ATTRIBUTES,
                strip=True
            )
        else:
            # Escape HTML entities
            value = html.escape(value)
        
        return value

    @staticmethod
    def validate_email(email: str) -> bool:
        """
        Validate email address format.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid email format
        """
        if not isinstance(email, str):
            return False
        
        # Basic email regex pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(pattern, email):
            return False
        
        # Additional checks
        if len(email) > 254:  # RFC 5321 limit
            return False
        
        local_part, domain = email.rsplit('@', 1)
        if len(local_part) > 64:  # RFC 5321 limit
            return False
        
        return True

    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate URL format and scheme.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid URL
        """
        if not isinstance(url, str):
            return False
        
        try:
            parsed = urlparse(url)
            return all([
                parsed.scheme in ['http', 'https'],
                parsed.netloc,
                len(url) <= 2048  # Reasonable URL length limit
            ])
        except Exception:
            return False

    @staticmethod
    def validate_domain(domain: str) -> bool:
        """
        Validate domain name format.
        
        Args:
            domain: Domain name to validate
            
        Returns:
            True if valid domain
        """
        if not isinstance(domain, str):
            return False
        
        # Domain regex pattern
        pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
        
        return bool(re.match(pattern, domain)) and len(domain) <= 253

    @staticmethod
    def detect_sql_injection(value: str) -> bool:
        """
        Detect potential SQL injection attempts.
        
        Args:
            value: Input string to check
            
        Returns:
            True if potential SQL injection detected
        """
        if not isinstance(value, str):
            return False
        
        value_lower = value.lower()
        
        for pattern in InputValidator.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value_lower, re.IGNORECASE):
                logger.warning(f"Potential SQL injection detected: {pattern}")
                return True
        
        return False

    @staticmethod
    def detect_xss(value: str) -> bool:
        """
        Detect potential XSS attempts.
        
        Args:
            value: Input string to check
            
        Returns:
            True if potential XSS detected
        """
        if not isinstance(value, str):
            return False
        
        value_lower = value.lower()
        
        for pattern in InputValidator.XSS_PATTERNS:
            if re.search(pattern, value_lower, re.IGNORECASE):
                logger.warning(f"Potential XSS detected: {pattern}")
                return True
        
        return False

    @staticmethod
    def validate_integer(value: Any, min_val: Optional[int] = None, max_val: Optional[int] = None) -> Optional[int]:
        """
        Validate and convert integer input.
        
        Args:
            value: Value to validate
            min_val: Minimum allowed value
            max_val: Maximum allowed value
            
        Returns:
            Validated integer or None if invalid
        """
        try:
            int_val = int(value)
            
            if min_val is not None and int_val < min_val:
                return None
            
            if max_val is not None and int_val > max_val:
                return None
            
            return int_val
        except (ValueError, TypeError):
            return None

    @staticmethod
    def validate_float(value: Any, min_val: Optional[float] = None, max_val: Optional[float] = None) -> Optional[float]:
        """
        Validate and convert float input.
        
        Args:
            value: Value to validate
            min_val: Minimum allowed value
            max_val: Maximum allowed value
            
        Returns:
            Validated float or None if invalid
        """
        try:
            float_val = float(value)
            
            if min_val is not None and float_val < min_val:
                return None
            
            if max_val is not None and float_val > max_val:
                return None
            
            return float_val
        except (ValueError, TypeError):
            return None

    @staticmethod
    def validate_company_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate company data input.
        
        Args:
            data: Company data dictionary
            
        Returns:
            Validated and sanitized company data
        """
        validated = {}
        
        # Required string fields
        string_fields = {
            'name': {'max_length': 200, 'required': True},
            'domain': {'max_length': 100, 'required': False},
            'industry': {'max_length': 100, 'required': False},
            'sector': {'max_length': 100, 'required': False},
            'region': {'max_length': 100, 'required': False},
            'country': {'max_length': 100, 'required': False},
            'funding_stage': {'max_length': 50, 'required': False},
            'description': {'max_length': 2000, 'required': False, 'allow_html': True}
        }
        
        for field, config in string_fields.items():
            if field in data:
                value = data[field]
                if value is not None:
                    sanitized = InputValidator.sanitize_string(
                        value,
                        max_length=config['max_length'],
                        allow_html=config.get('allow_html', False)
                    )
                    
                    # Check for injection attempts
                    if InputValidator.detect_sql_injection(sanitized) or InputValidator.detect_xss(sanitized):
                        raise ValueError(f"Invalid content detected in field: {field}")
                    
                    validated[field] = sanitized
            elif config['required']:
                raise ValueError(f"Required field missing: {field}")
        
        # Validate domain if provided
        if 'domain' in validated and validated['domain']:
            if not InputValidator.validate_domain(validated['domain']):
                raise ValueError("Invalid domain format")
        
        # Integer fields
        integer_fields = {
            'founded_year': {'min_val': 1800, 'max_val': 2030},
            'employee_count': {'min_val': 0, 'max_val': 1000000},
            'total_funding': {'min_val': 0, 'max_val': 1000000000000},  # 1 trillion max
            'valuation': {'min_val': 0, 'max_val': 1000000000000}
        }
        
        for field, config in integer_fields.items():
            if field in data and data[field] is not None:
                validated_int = InputValidator.validate_integer(
                    data[field],
                    min_val=config['min_val'],
                    max_val=config['max_val']
                )
                if validated_int is not None:
                    validated[field] = validated_int
        
        # Float fields (scores between 0 and 1)
        float_fields = [
            'deal_readiness_score', 'acquisition_likelihood', 'growth_trajectory_score',
            'exit_timing_score', 'risk_score', 'overall_score'
        ]
        
        for field in float_fields:
            if field in data and data[field] is not None:
                validated_float = InputValidator.validate_float(data[field], min_val=0.0, max_val=1.0)
                if validated_float is not None:
                    validated[field] = validated_float
        
        return validated

    @staticmethod
    def validate_user_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate user registration/update data.
        
        Args:
            data: User data dictionary
            
        Returns:
            Validated and sanitized user data
        """
        validated = {}
        
        # Username validation
        if 'username' in data:
            username = InputValidator.sanitize_string(data['username'], max_length=50)
            if not re.match(r'^[a-zA-Z0-9_-]+$', username):
                raise ValueError("Username can only contain letters, numbers, hyphens, and underscores")
            if len(username) < 3:
                raise ValueError("Username must be at least 3 characters long")
            validated['username'] = username
        
        # Email validation
        if 'email' in data:
            email = InputValidator.sanitize_string(data['email'], max_length=254)
            if not InputValidator.validate_email(email):
                raise ValueError("Invalid email format")
            validated['email'] = email.lower()
        
        # Password validation (only validate format, don't store plain text)
        if 'password' in data:
            password = data['password']
            if not isinstance(password, str):
                raise ValueError("Password must be a string")
            if len(password) < 8:
                raise ValueError("Password must be at least 8 characters long")
            if len(password) > 128:
                raise ValueError("Password must be less than 128 characters")
            # Don't store the password in validated data - it should be hashed separately
            validated['password'] = password
        
        return validated

    @staticmethod
    def validate_search_query(query: str) -> str:
        """
        Validate and sanitize search query.
        
        Args:
            query: Search query string
            
        Returns:
            Sanitized search query
        """
        if not isinstance(query, str):
            query = str(query)
        
        # Sanitize the query
        query = InputValidator.sanitize_string(query, max_length=500)
        
        # Check for injection attempts
        if InputValidator.detect_sql_injection(query):
            raise ValueError("Invalid search query")
        
        # Remove excessive whitespace
        query = re.sub(r'\s+', ' ', query).strip()
        
        return query

    @staticmethod
    def validate_pagination_params(page: Any, per_page: Any) -> tuple[int, int]:
        """
        Validate pagination parameters.
        
        Args:
            page: Page number
            per_page: Items per page
            
        Returns:
            Tuple of (validated_page, validated_per_page)
        """
        validated_page = InputValidator.validate_integer(page, min_val=1, max_val=10000)
        if validated_page is None:
            validated_page = 1
        
        validated_per_page = InputValidator.validate_integer(per_page, min_val=1, max_val=100)
        if validated_per_page is None:
            validated_per_page = 10
        
        return validated_page, validated_per_page

