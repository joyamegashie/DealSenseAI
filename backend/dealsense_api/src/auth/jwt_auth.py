import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from src.models.user import User
import logging

logger = logging.getLogger(__name__)

class JWTAuth:
    """JWT Authentication handler for DealSense API"""
    
    @staticmethod
    def generate_token(user_id: int, username: str) -> str:
        """Generate JWT token for user"""
        try:
            payload = {
                'user_id': user_id,
                'username': username,
                'exp': datetime.utcnow() + timedelta(hours=24),  # Token expires in 24 hours
                'iat': datetime.utcnow()
            }
            
            token = jwt.encode(
                payload,
                current_app.config['SECRET_KEY'],
                algorithm='HS256'
            )
            
            return token
            
        except Exception as e:
            logger.error(f"Error generating token: {str(e)}")
            return None
    
    @staticmethod
    def verify_token(token: str) -> dict:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(
                token,
                current_app.config['SECRET_KEY'],
                algorithms=['HS256']
            )
            return payload
            
        except jwt.ExpiredSignatureError:
            return {'error': 'Token has expired'}
        except jwt.InvalidTokenError:
            return {'error': 'Invalid token'}
        except Exception as e:
            logger.error(f"Error verifying token: {str(e)}")
            return {'error': 'Token verification failed'}
    
    @staticmethod
    def get_token_from_header() -> str:
        """Extract token from Authorization header"""
        auth_header = request.headers.get('Authorization')
        if auth_header:
            try:
                # Expected format: "Bearer <token>"
                return auth_header.split(' ')[1]
            except IndexError:
                return None
        return None


def require_auth(f):
    """Decorator to require authentication for API endpoints"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = JWTAuth.get_token_from_header()
        
        if not token:
            return jsonify({'error': 'Authentication token required'}), 401
        
        payload = JWTAuth.verify_token(token)
        
        if 'error' in payload:
            return jsonify(payload), 401
        
        # Add user info to request context
        request.current_user = {
            'user_id': payload['user_id'],
            'username': payload['username']
        }
        
        return f(*args, **kwargs)
    
    return decorated_function


def optional_auth(f):
    """Decorator for optional authentication (user info available if authenticated)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = JWTAuth.get_token_from_header()
        
        if token:
            payload = JWTAuth.verify_token(token)
            if 'error' not in payload:
                request.current_user = {
                    'user_id': payload['user_id'],
                    'username': payload['username']
                }
            else:
                request.current_user = None
        else:
            request.current_user = None
        
        return f(*args, **kwargs)
    
    return decorated_function

