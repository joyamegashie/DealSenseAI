import time
from collections import defaultdict, deque
from functools import wraps
from flask import request, jsonify
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    """Simple in-memory rate limiter for API endpoints"""
    
    def __init__(self):
        # Store request timestamps for each IP
        self.requests = defaultdict(deque)
        # Store blocked IPs with unblock time
        self.blocked_ips = {}
    
    def is_allowed(self, ip: str, max_requests: int, window_seconds: int) -> tuple[bool, dict]:
        """
        Check if request is allowed based on rate limits
        
        Args:
            ip: Client IP address
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds
            
        Returns:
            Tuple of (is_allowed, info_dict)
        """
        current_time = time.time()
        
        # Check if IP is currently blocked
        if ip in self.blocked_ips:
            if current_time < self.blocked_ips[ip]:
                remaining_time = int(self.blocked_ips[ip] - current_time)
                return False, {
                    'error': 'Rate limit exceeded',
                    'retry_after': remaining_time,
                    'message': f'Too many requests. Try again in {remaining_time} seconds.'
                }
            else:
                # Unblock IP
                del self.blocked_ips[ip]
        
        # Clean old requests outside the window
        request_times = self.requests[ip]
        while request_times and request_times[0] < current_time - window_seconds:
            request_times.popleft()
        
        # Check if limit is exceeded
        if len(request_times) >= max_requests:
            # Block IP for the remaining window time
            self.blocked_ips[ip] = current_time + window_seconds
            return False, {
                'error': 'Rate limit exceeded',
                'retry_after': window_seconds,
                'message': f'Too many requests. Try again in {window_seconds} seconds.'
            }
        
        # Add current request
        request_times.append(current_time)
        
        return True, {
            'requests_remaining': max_requests - len(request_times),
            'window_seconds': window_seconds
        }
    
    def get_client_ip(self) -> str:
        """Get client IP address from request"""
        # Check for forwarded headers (for reverse proxies)
        forwarded_for = request.headers.get('X-Forwarded-For')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        
        real_ip = request.headers.get('X-Real-IP')
        if real_ip:
            return real_ip
        
        return request.remote_addr or 'unknown'


# Global rate limiter instance
rate_limiter = RateLimiter()


def rate_limit(max_requests: int = 100, window_seconds: int = 3600):
    """
    Decorator to apply rate limiting to API endpoints
    
    Args:
        max_requests: Maximum requests allowed per window (default: 100)
        window_seconds: Time window in seconds (default: 3600 = 1 hour)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = rate_limiter.get_client_ip()
            
            is_allowed, info = rate_limiter.is_allowed(client_ip, max_requests, window_seconds)
            
            if not is_allowed:
                response = jsonify(info)
                response.status_code = 429  # Too Many Requests
                if 'retry_after' in info:
                    response.headers['Retry-After'] = str(info['retry_after'])
                return response
            
            # Add rate limit info to response headers
            response = f(*args, **kwargs)
            
            if hasattr(response, 'headers'):
                response.headers['X-RateLimit-Limit'] = str(max_requests)
                response.headers['X-RateLimit-Remaining'] = str(info.get('requests_remaining', 0))
                response.headers['X-RateLimit-Window'] = str(window_seconds)
            
            return response
        
        return decorated_function
    return decorator


def strict_rate_limit(max_requests: int = 10, window_seconds: int = 60):
    """
    Strict rate limiting decorator for sensitive endpoints
    
    Args:
        max_requests: Maximum requests allowed per window (default: 10)
        window_seconds: Time window in seconds (default: 60)
    """
    return rate_limit(max_requests, window_seconds)


def api_rate_limit(max_requests: int = 1000, window_seconds: int = 3600):
    """
    Standard API rate limiting decorator
    
    Args:
        max_requests: Maximum requests allowed per window (default: 1000)
        window_seconds: Time window in seconds (default: 3600 = 1 hour)
    """
    return rate_limit(max_requests, window_seconds)

