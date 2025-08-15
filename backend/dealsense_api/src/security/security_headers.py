from flask import Flask, Response
from typing import Optional

class SecurityHeaders:
    """
    Security headers middleware for DealSense AI platform.
    Implements OWASP recommended security headers to protect against common attacks.
    """
    
    def __init__(self, app: Optional[Flask] = None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app: Flask):
        """Initialize security headers for Flask app."""
        
        @app.after_request
        def add_security_headers(response: Response) -> Response:
            """Add security headers to all responses."""
            
            # Content Security Policy (CSP)
            # Prevents XSS attacks by controlling resource loading
            csp_policy = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
                "font-src 'self' https://fonts.gstatic.com; "
                "img-src 'self' data: https:; "
                "connect-src 'self' https://api.github.com; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "form-action 'self'"
            )
            response.headers['Content-Security-Policy'] = csp_policy
            
            # X-Content-Type-Options
            # Prevents MIME type sniffing attacks
            response.headers['X-Content-Type-Options'] = 'nosniff'
            
            # X-Frame-Options
            # Prevents clickjacking attacks
            response.headers['X-Frame-Options'] = 'DENY'
            
            # X-XSS-Protection
            # Enables browser XSS filtering (legacy browsers)
            response.headers['X-XSS-Protection'] = '1; mode=block'
            
            # Strict-Transport-Security (HSTS)
            # Forces HTTPS connections
            if app.config.get('FORCE_HTTPS', False):
                response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains; preload'
            
            # Referrer-Policy
            # Controls referrer information sent with requests
            response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
            
            # Permissions-Policy (formerly Feature-Policy)
            # Controls browser features and APIs
            permissions_policy = (
                "geolocation=(), "
                "microphone=(), "
                "camera=(), "
                "payment=(), "
                "usb=(), "
                "magnetometer=(), "
                "gyroscope=(), "
                "speaker=(), "
                "vibrate=(), "
                "fullscreen=(self), "
                "sync-xhr=()"
            )
            response.headers['Permissions-Policy'] = permissions_policy
            
            # X-Permitted-Cross-Domain-Policies
            # Controls Adobe Flash and PDF cross-domain policies
            response.headers['X-Permitted-Cross-Domain-Policies'] = 'none'
            
            # Cache-Control for sensitive endpoints
            if request.endpoint and any(sensitive in request.endpoint for sensitive in 
                                      ['auth', 'admin', 'user', 'api']):
                response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
            
            # Remove server information
            response.headers.pop('Server', None)
            
            return response
        
        # Configure session security
        app.config.update(
            SESSION_COOKIE_SECURE=app.config.get('FORCE_HTTPS', False),
            SESSION_COOKIE_HTTPONLY=True,
            SESSION_COOKIE_SAMESITE='Lax',
            PERMANENT_SESSION_LIFETIME=3600  # 1 hour
        )


def configure_cors_security(app: Flask):
    """
    Configure CORS with security considerations.
    
    Args:
        app: Flask application instance
    """
    from flask_cors import CORS
    
    # Configure CORS with security in mind
    cors_config = {
        'origins': app.config.get('ALLOWED_ORIGINS', ['http://localhost:3000', 'http://localhost:5173']),
        'methods': ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
        'allow_headers': [
            'Content-Type',
            'Authorization',
            'X-Requested-With',
            'X-CSRF-Token'
        ],
        'expose_headers': ['X-CSRF-Token'],
        'supports_credentials': True,
        'max_age': 86400  # 24 hours
    }
    
    # In production, be more restrictive
    if not app.debug:
        cors_config['origins'] = app.config.get('ALLOWED_ORIGINS', [])
    
    CORS(app, **cors_config)


class RateLimitHeaders:
    """
    Add rate limiting headers to responses.
    """
    
    @staticmethod
    def add_rate_limit_headers(response: Response, limit: int, remaining: int, 
                              reset_time: int) -> Response:
        """
        Add rate limiting headers to response.
        
        Args:
            response: Flask response object
            limit: Rate limit maximum
            remaining: Remaining requests
            reset_time: Unix timestamp when limit resets
            
        Returns:
            Response with rate limit headers
        """
        response.headers['X-RateLimit-Limit'] = str(limit)
        response.headers['X-RateLimit-Remaining'] = str(remaining)
        response.headers['X-RateLimit-Reset'] = str(reset_time)
        
        if remaining == 0:
            response.headers['Retry-After'] = str(reset_time)
        
        return response


class APIVersionHeaders:
    """
    Add API versioning headers.
    """
    
    @staticmethod
    def add_version_headers(response: Response, version: str = '1.0') -> Response:
        """
        Add API version headers to response.
        
        Args:
            response: Flask response object
            version: API version string
            
        Returns:
            Response with version headers
        """
        response.headers['API-Version'] = version
        response.headers['X-API-Version'] = version
        return response


def setup_security_middleware(app: Flask):
    """
    Setup all security middleware for the application.
    
    Args:
        app: Flask application instance
    """
    # Initialize security headers
    SecurityHeaders(app)
    
    # Configure CORS with security
    configure_cors_security(app)
    
    # Add custom security configurations
    app.config.setdefault('SECRET_KEY', 'your-secret-key-change-in-production')
    app.config.setdefault('WTF_CSRF_TIME_LIMIT', 3600)  # 1 hour CSRF token lifetime
    app.config.setdefault('PERMANENT_SESSION_LIFETIME', 3600)  # 1 hour session lifetime
    
    # Security logging
    import logging
    security_logger = logging.getLogger('dealsense_security')
    security_logger.info("Security middleware initialized")


# Content Security Policy builder
class CSPBuilder:
    """
    Helper class to build Content Security Policy headers.
    """
    
    def __init__(self):
        self.directives = {}
    
    def default_src(self, *sources):
        """Set default-src directive."""
        self.directives['default-src'] = sources
        return self
    
    def script_src(self, *sources):
        """Set script-src directive."""
        self.directives['script-src'] = sources
        return self
    
    def style_src(self, *sources):
        """Set style-src directive."""
        self.directives['style-src'] = sources
        return self
    
    def img_src(self, *sources):
        """Set img-src directive."""
        self.directives['img-src'] = sources
        return self
    
    def connect_src(self, *sources):
        """Set connect-src directive."""
        self.directives['connect-src'] = sources
        return self
    
    def font_src(self, *sources):
        """Set font-src directive."""
        self.directives['font-src'] = sources
        return self
    
    def frame_ancestors(self, *sources):
        """Set frame-ancestors directive."""
        self.directives['frame-ancestors'] = sources
        return self
    
    def base_uri(self, *sources):
        """Set base-uri directive."""
        self.directives['base-uri'] = sources
        return self
    
    def form_action(self, *sources):
        """Set form-action directive."""
        self.directives['form-action'] = sources
        return self
    
    def build(self) -> str:
        """Build CSP header string."""
        policy_parts = []
        for directive, sources in self.directives.items():
            sources_str = ' '.join(sources)
            policy_parts.append(f"{directive} {sources_str}")
        
        return '; '.join(policy_parts)


# Predefined CSP policies
def get_strict_csp() -> str:
    """Get a strict CSP policy for maximum security."""
    return (CSPBuilder()
            .default_src("'self'")
            .script_src("'self'")
            .style_src("'self'")
            .img_src("'self'", "data:")
            .connect_src("'self'")
            .font_src("'self'")
            .frame_ancestors("'none'")
            .base_uri("'self'")
            .form_action("'self'")
            .build())


def get_development_csp() -> str:
    """Get a relaxed CSP policy for development."""
    return (CSPBuilder()
            .default_src("'self'")
            .script_src("'self'", "'unsafe-inline'", "'unsafe-eval'", "https://cdn.jsdelivr.net")
            .style_src("'self'", "'unsafe-inline'", "https://fonts.googleapis.com", "https://cdn.jsdelivr.net")
            .img_src("'self'", "data:", "https:")
            .connect_src("'self'", "https://api.github.com", "ws:", "wss:")
            .font_src("'self'", "https://fonts.gstatic.com")
            .frame_ancestors("'none'")
            .base_uri("'self'")
            .form_action("'self'")
            .build())

