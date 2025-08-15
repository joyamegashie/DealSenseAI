import secrets
import hmac
import hashlib
import time
from typing import Optional
from flask import request, session, current_app, jsonify
from functools import wraps
import logging

logger = logging.getLogger(__name__)

class CSRFProtection:
    """
    Cross-Site Request Forgery (CSRF) protection for DealSense AI platform.
    Implements token-based CSRF protection for state-changing operations.
    """
    
    TOKEN_LENGTH = 32
    TOKEN_LIFETIME = 3600  # 1 hour in seconds
    
    @staticmethod
    def generate_csrf_token() -> str:
        """
        Generate a new CSRF token.
        
        Returns:
            Base64-encoded CSRF token
        """
        # Generate random token
        token = secrets.token_urlsafe(CSRFProtection.TOKEN_LENGTH)
        
        # Store in session with timestamp
        session['csrf_token'] = token
        session['csrf_token_time'] = time.time()
        
        logger.debug("Generated new CSRF token")
        return token
    
    @staticmethod
    def get_csrf_token() -> Optional[str]:
        """
        Get the current CSRF token from session.
        
        Returns:
            CSRF token if available and valid, None otherwise
        """
        token = session.get('csrf_token')
        token_time = session.get('csrf_token_time')
        
        if not token or not token_time:
            return None
        
        # Check if token has expired
        if time.time() - token_time > CSRFProtection.TOKEN_LIFETIME:
            logger.debug("CSRF token expired")
            CSRFProtection.clear_csrf_token()
            return None
        
        return token
    
    @staticmethod
    def clear_csrf_token():
        """Clear CSRF token from session."""
        session.pop('csrf_token', None)
        session.pop('csrf_token_time', None)
        logger.debug("Cleared CSRF token from session")
    
    @staticmethod
    def validate_csrf_token(provided_token: str) -> bool:
        """
        Validate provided CSRF token against session token.
        
        Args:
            provided_token: Token provided by client
            
        Returns:
            True if token is valid
        """
        if not provided_token:
            logger.warning("No CSRF token provided")
            return False
        
        session_token = CSRFProtection.get_csrf_token()
        if not session_token:
            logger.warning("No valid CSRF token in session")
            return False
        
        # Use constant-time comparison to prevent timing attacks
        if not hmac.compare_digest(provided_token, session_token):
            logger.warning("CSRF token mismatch")
            return False
        
        logger.debug("CSRF token validated successfully")
        return True
    
    @staticmethod
    def extract_token_from_request() -> Optional[str]:
        """
        Extract CSRF token from request headers or form data.
        
        Returns:
            CSRF token if found, None otherwise
        """
        # Check X-CSRF-Token header first
        token = request.headers.get('X-CSRF-Token')
        
        if not token:
            # Check form data
            token = request.form.get('csrf_token')
        
        if not token and request.is_json:
            # Check JSON body
            json_data = request.get_json(silent=True)
            if json_data:
                token = json_data.get('csrf_token')
        
        return token


def csrf_protect(f):
    """
    Decorator to protect endpoints with CSRF token validation.
    
    Usage:
        @app.route('/api/protected', methods=['POST'])
        @csrf_protect
        def protected_endpoint():
            return jsonify({'message': 'Success'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Skip CSRF protection for GET, HEAD, OPTIONS requests
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return f(*args, **kwargs)
        
        # Skip CSRF protection if explicitly disabled
        if current_app.config.get('CSRF_DISABLED', False):
            logger.debug("CSRF protection disabled by configuration")
            return f(*args, **kwargs)
        
        # Extract token from request
        provided_token = CSRFProtection.extract_token_from_request()
        
        # Validate token
        if not CSRFProtection.validate_csrf_token(provided_token):
            logger.warning(f"CSRF protection failed for {request.endpoint}")
            return jsonify({
                'error': 'CSRF token validation failed',
                'code': 'CSRF_TOKEN_INVALID'
            }), 403
        
        return f(*args, **kwargs)
    
    return decorated_function


def generate_csrf_token_endpoint():
    """
    Endpoint to generate and return a new CSRF token.
    Should be called by frontend to get a token before making protected requests.
    """
    token = CSRFProtection.generate_csrf_token()
    return jsonify({
        'csrf_token': token,
        'expires_in': CSRFProtection.TOKEN_LIFETIME
    })


class CSRFMiddleware:
    """
    CSRF protection middleware for Flask applications.
    Automatically handles CSRF token generation and validation.
    """
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize CSRF protection for Flask app."""
        app.config.setdefault('CSRF_DISABLED', False)
        app.config.setdefault('CSRF_TOKEN_LIFETIME', CSRFProtection.TOKEN_LIFETIME)
        
        # Update token lifetime from config
        CSRFProtection.TOKEN_LIFETIME = app.config['CSRF_TOKEN_LIFETIME']
        
        # Add CSRF token generation endpoint
        app.add_url_rule('/api/csrf-token', 'csrf_token', generate_csrf_token_endpoint, methods=['GET'])
        
        # Add before_request handler to generate token if needed
        @app.before_request
        def ensure_csrf_token():
            if request.endpoint and not request.endpoint.startswith('static'):
                # Generate token if not present (for session-based requests)
                if 'csrf_token' not in session:
                    CSRFProtection.generate_csrf_token()
        
        # Add after_request handler to include token in response headers
        @app.after_request
        def add_csrf_headers(response):
            if request.endpoint and not request.endpoint.startswith('static'):
                token = CSRFProtection.get_csrf_token()
                if token:
                    response.headers['X-CSRF-Token'] = token
            return response
        
        logger.info("CSRF protection initialized")


# Utility functions for template usage
def csrf_token():
    """
    Template function to get CSRF token.
    Can be used in Jinja2 templates.
    """
    return CSRFProtection.get_csrf_token() or CSRFProtection.generate_csrf_token()


def csrf_token_input():
    """
    Generate HTML input field for CSRF token.
    Can be used in Jinja2 templates for forms.
    """
    token = csrf_token()
    return f'<input type="hidden" name="csrf_token" value="{token}">'

