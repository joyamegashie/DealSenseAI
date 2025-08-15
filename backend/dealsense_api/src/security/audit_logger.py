import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union
from flask import request, g, current_app
from functools import wraps
import os

class AuditLogger:
    """
    Comprehensive audit logging system for DealSense AI platform.
    Tracks security events, user actions, and system activities for compliance.
    """
    
    def __init__(self, log_file: Optional[str] = None):
        """
        Initialize audit logger.
        
        Args:
            log_file: Path to audit log file (if None, uses default)
        """
        self.log_file = log_file or 'audit.log'
        self.logger = self._setup_logger()
    
    def _setup_logger(self) -> logging.Logger:
        """Setup dedicated audit logger."""
        logger = logging.getLogger('dealsense_audit')
        logger.setLevel(logging.INFO)
        
        # Remove existing handlers to avoid duplicates
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
        
        # Create file handler
        handler = logging.FileHandler(self.log_file)
        handler.setLevel(logging.INFO)
        
        # Create formatter for structured logging
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S UTC'
        )
        handler.setFormatter(formatter)
        
        logger.addHandler(handler)
        logger.propagate = False  # Don't propagate to root logger
        
        return logger
    
    def log_event(self, event_type: str, details: Dict[str, Any], 
                  user_id: Optional[int] = None, ip_address: Optional[str] = None,
                  user_agent: Optional[str] = None, severity: str = 'INFO'):
        """
        Log an audit event.
        
        Args:
            event_type: Type of event (e.g., 'LOGIN', 'DATA_ACCESS', 'SECURITY_VIOLATION')
            details: Event-specific details
            user_id: ID of user performing the action
            ip_address: Client IP address
            user_agent: Client user agent
            severity: Event severity (INFO, WARNING, ERROR, CRITICAL)
        """
        # Get request context if available
        if not ip_address and request:
            ip_address = self._get_client_ip()
        
        if not user_agent and request:
            user_agent = request.headers.get('User-Agent', 'Unknown')
        
        # Get user ID from context if not provided
        if not user_id and hasattr(g, 'current_user') and g.current_user:
            user_id = getattr(g.current_user, 'id', None)
        
        # Create audit record
        audit_record = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'event_type': event_type,
            'severity': severity,
            'user_id': user_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'session_id': self._get_session_id(),
            'request_id': self._get_request_id(),
            'endpoint': getattr(request, 'endpoint', None) if request else None,
            'method': getattr(request, 'method', None) if request else None,
            'url': getattr(request, 'url', None) if request else None,
            'details': details
        }
        
        # Log the record
        log_message = json.dumps(audit_record, default=str)
        
        if severity == 'CRITICAL':
            self.logger.critical(log_message)
        elif severity == 'ERROR':
            self.logger.error(log_message)
        elif severity == 'WARNING':
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
    
    def _get_client_ip(self) -> str:
        """Get client IP address from request."""
        # Check for forwarded headers (for reverse proxy setups)
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr or 'Unknown'
    
    def _get_session_id(self) -> Optional[str]:
        """Get session ID if available."""
        try:
            from flask import session
            return session.get('session_id') or session.get('_id')
        except:
            return None
    
    def _get_request_id(self) -> Optional[str]:
        """Get request ID if available."""
        return getattr(g, 'request_id', None) if hasattr(g, 'request_id') else None
    
    # Predefined event types with helper methods
    
    def log_authentication(self, success: bool, username: str, reason: Optional[str] = None):
        """Log authentication attempt."""
        event_type = 'LOGIN_SUCCESS' if success else 'LOGIN_FAILURE'
        severity = 'INFO' if success else 'WARNING'
        
        details = {
            'username': username,
            'success': success
        }
        
        if reason:
            details['reason'] = reason
        
        self.log_event(event_type, details, severity=severity)
    
    def log_authorization_failure(self, resource: str, action: str, reason: str):
        """Log authorization failure."""
        details = {
            'resource': resource,
            'action': action,
            'reason': reason
        }
        
        self.log_event('AUTHORIZATION_FAILURE', details, severity='WARNING')
    
    def log_data_access(self, resource_type: str, resource_id: Union[str, int], 
                       action: str, success: bool = True):
        """Log data access event."""
        event_type = 'DATA_ACCESS'
        severity = 'INFO' if success else 'ERROR'
        
        details = {
            'resource_type': resource_type,
            'resource_id': str(resource_id),
            'action': action,
            'success': success
        }
        
        self.log_event(event_type, details, severity=severity)
    
    def log_security_violation(self, violation_type: str, description: str, 
                              blocked: bool = True):
        """Log security violation."""
        details = {
            'violation_type': violation_type,
            'description': description,
            'blocked': blocked
        }
        
        self.log_event('SECURITY_VIOLATION', details, severity='ERROR')
    
    def log_admin_action(self, action: str, target: Optional[str] = None, 
                        changes: Optional[Dict[str, Any]] = None):
        """Log administrative action."""
        details = {
            'action': action
        }
        
        if target:
            details['target'] = target
        
        if changes:
            details['changes'] = changes
        
        self.log_event('ADMIN_ACTION', details, severity='WARNING')
    
    def log_api_usage(self, endpoint: str, method: str, status_code: int, 
                     response_time: float, rate_limited: bool = False):
        """Log API usage."""
        event_type = 'API_USAGE'
        severity = 'WARNING' if rate_limited else 'INFO'
        
        details = {
            'endpoint': endpoint,
            'method': method,
            'status_code': status_code,
            'response_time_ms': round(response_time * 1000, 2),
            'rate_limited': rate_limited
        }
        
        self.log_event(event_type, details, severity=severity)
    
    def log_system_event(self, event: str, details: Dict[str, Any], 
                        severity: str = 'INFO'):
        """Log system event."""
        self.log_event('SYSTEM_EVENT', {'event': event, **details}, severity=severity)


# Global audit logger instance
_audit_logger = None

def get_audit_logger() -> AuditLogger:
    """Get global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        log_file = os.environ.get('AUDIT_LOG_FILE', 'logs/audit.log')
        # Ensure log directory exists
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        _audit_logger = AuditLogger(log_file)
    return _audit_logger


def audit_log(event_type: str, include_request_data: bool = False, 
              include_response_data: bool = False):
    """
    Decorator to automatically audit log function calls.
    
    Args:
        event_type: Type of event to log
        include_request_data: Whether to include request data in log
        include_response_data: Whether to include response data in log
    
    Usage:
        @audit_log('USER_CREATION', include_request_data=True)
        def create_user(user_data):
            # Function implementation
            pass
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            start_time = time.time()
            audit_logger = get_audit_logger()
            
            # Prepare details
            details = {
                'function': f.__name__,
                'module': f.__module__
            }
            
            # Include request data if requested
            if include_request_data and request:
                if request.is_json:
                    details['request_data'] = request.get_json(silent=True)
                elif request.form:
                    details['request_data'] = dict(request.form)
            
            try:
                # Execute function
                result = f(*args, **kwargs)
                
                # Calculate execution time
                execution_time = time.time() - start_time
                details['execution_time_ms'] = round(execution_time * 1000, 2)
                details['success'] = True
                
                # Include response data if requested
                if include_response_data and result:
                    # Only include serializable data
                    try:
                        json.dumps(result)
                        details['response_data'] = result
                    except (TypeError, ValueError):
                        details['response_type'] = str(type(result))
                
                # Log successful execution
                audit_logger.log_event(event_type, details, severity='INFO')
                
                return result
                
            except Exception as e:
                # Calculate execution time
                execution_time = time.time() - start_time
                details['execution_time_ms'] = round(execution_time * 1000, 2)
                details['success'] = False
                details['error'] = str(e)
                details['error_type'] = type(e).__name__
                
                # Log failed execution
                audit_logger.log_event(event_type, details, severity='ERROR')
                
                # Re-raise the exception
                raise
        
        return decorated_function
    return decorator


class AuditMiddleware:
    """
    Flask middleware for automatic audit logging of requests.
    """
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize audit middleware for Flask app."""
        audit_logger = get_audit_logger()
        
        @app.before_request
        def before_request():
            g.request_start_time = time.time()
            g.request_id = os.urandom(16).hex()
        
        @app.after_request
        def after_request(response):
            # Calculate response time
            response_time = time.time() - getattr(g, 'request_start_time', time.time())
            
            # Log API usage
            audit_logger.log_api_usage(
                endpoint=request.endpoint or 'unknown',
                method=request.method,
                status_code=response.status_code,
                response_time=response_time,
                rate_limited=response.status_code == 429
            )
            
            return response
        
        # Log application startup
        audit_logger.log_system_event('APPLICATION_START', {
            'app_name': app.name,
            'debug_mode': app.debug
        })
        
        logging.info("Audit middleware initialized")

