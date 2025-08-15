import unittest
import json
import tempfile
import os
from unittest.mock import patch, MagicMock
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import app
from models.user import db, User
from models.company import Company, CompanySignal, InvestmentMemo

class DealSenseAPITestCase(unittest.TestCase):
    """Test cases for DealSense AI API endpoints."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.db_fd, app.config['DATABASE'] = tempfile.mkstemp()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['SECRET_KEY'] = 'test-secret-key'
        
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Create all tables
        db.create_all()
        
        # Create test user
        self.test_user = User(
            username='testuser',
            email='test@example.com',
            password_hash='hashed_password',
            salt='test_salt'
        )
        db.session.add(self.test_user)
        db.session.commit()
        
        # Create test company
        self.test_company = Company(
            name='Test Company',
            domain='testcompany.com',
            industry='Technology',
            sector='Software',
            region='North America',
            country='United States',
            founded_year=2020,
            employee_count=50,
            funding_stage='Series A',
            total_funding=5000000,
            valuation=15000000,
            deal_readiness_score=0.85,
            acquisition_likelihood=0.75,
            growth_trajectory_score=0.90,
            exit_timing_score=0.70,
            risk_score=0.25,
            overall_score=0.80
        )
        db.session.add(self.test_company)
        db.session.commit()
    
    def tearDown(self):
        """Clean up after tests."""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        os.close(self.db_fd)
        os.unlink(app.config['DATABASE'])
    
    def login(self, username='testuser', password='password'):
        """Helper method to log in a user."""
        return self.app.post('/api/auth/login', 
                           data=json.dumps({
                               'username': username,
                               'password': password
                           }),
                           content_type='application/json')
    
    def get_auth_headers(self):
        """Get authentication headers for requests."""
        response = self.login()
        if response.status_code == 200:
            data = json.loads(response.data)
            token = data.get('token')
            return {'Authorization': f'Bearer {token}'}
        return {}
    
    # Authentication Tests
    
    def test_user_registration(self):
        """Test user registration endpoint."""
        response = self.app.post('/api/auth/register',
                               data=json.dumps({
                                   'username': 'newuser',
                                   'email': 'newuser@example.com',
                                   'password': 'newpassword123'
                               }),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('user_id', data)
    
    def test_user_registration_duplicate_username(self):
        """Test user registration with duplicate username."""
        response = self.app.post('/api/auth/register',
                               data=json.dumps({
                                   'username': 'testuser',  # Already exists
                                   'email': 'another@example.com',
                                   'password': 'password123'
                               }),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    @patch('src.models.user.PasswordHasher.verify_password')
    def test_user_login_success(self, mock_verify):
        """Test successful user login."""
        mock_verify.return_value = True
        
        response = self.login()
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('token', data)
        self.assertIn('user', data)
    
    @patch('src.models.user.PasswordHasher.verify_password')
    def test_user_login_failure(self, mock_verify):
        """Test failed user login."""
        mock_verify.return_value = False
        
        response = self.login(password='wrongpassword')
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    # Company API Tests
    
    def test_get_companies_list(self):
        """Test getting companies list."""
        response = self.app.get('/api/companies')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('companies', data)
        self.assertIn('total', data)
        self.assertIn('page', data)
        self.assertEqual(len(data['companies']), 1)
    
    def test_get_companies_with_pagination(self):
        """Test companies list with pagination."""
        response = self.app.get('/api/companies?page=1&per_page=5')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('companies', data)
        self.assertEqual(data['page'], 1)
        self.assertEqual(data['per_page'], 5)
    
    def test_get_companies_with_search(self):
        """Test companies list with search."""
        response = self.app.get('/api/companies?search=Test')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('companies', data)
        # Should find our test company
        self.assertGreaterEqual(len(data['companies']), 1)
    
    def test_get_company_by_id(self):
        """Test getting specific company by ID."""
        response = self.app.get(f'/api/companies/{self.test_company.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'Test Company')
        self.assertEqual(data['domain'], 'testcompany.com')
    
    def test_get_nonexistent_company(self):
        """Test getting non-existent company."""
        response = self.app.get('/api/companies/99999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    @patch('src.routes.companies.require_auth')
    def test_create_company(self, mock_auth):
        """Test creating a new company."""
        mock_auth.return_value = lambda f: f  # Mock authentication
        
        company_data = {
            'name': 'New Company',
            'domain': 'newcompany.com',
            'industry': 'FinTech',
            'sector': 'Payments',
            'region': 'Europe',
            'country': 'United Kingdom',
            'founded_year': 2021,
            'employee_count': 25,
            'funding_stage': 'Seed',
            'description': 'A new fintech startup'
        }
        
        response = self.app.post('/api/companies',
                               data=json.dumps(company_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('company_id', data)
    
    def test_create_company_invalid_data(self):
        """Test creating company with invalid data."""
        company_data = {
            'name': '',  # Invalid: empty name
            'domain': 'invalid-domain',  # Invalid domain format
            'founded_year': 1500  # Invalid: too old
        }
        
        response = self.app.post('/api/companies',
                               data=json.dumps(company_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    # Analytics Tests
    
    def test_get_analytics(self):
        """Test getting analytics data."""
        response = self.app.get('/api/analytics')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('total_companies', data)
        self.assertIn('scored_companies', data)
        self.assertIn('high_potential_companies', data)
        self.assertIn('scoring_coverage', data)
    
    def test_get_top_companies(self):
        """Test getting top scoring companies."""
        response = self.app.get('/api/companies/top?limit=5')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('companies', data)
        self.assertLessEqual(len(data['companies']), 5)
    
    # Investment Memo Tests
    
    @patch('src.routes.companies.require_auth')
    def test_generate_investment_memo(self, mock_auth):
        """Test generating investment memo."""
        mock_auth.return_value = lambda f: f  # Mock authentication
        
        response = self.app.post(f'/api/companies/{self.test_company.id}/memo')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('memo', data)
        self.assertIn('company_name', data)
    
    def test_get_investment_memo(self):
        """Test getting existing investment memo."""
        # First create a memo
        memo = InvestmentMemo(
            company_id=self.test_company.id,
            content='Test investment memo content',
            generated_by=self.test_user.id
        )
        db.session.add(memo)
        db.session.commit()
        
        response = self.app.get(f'/api/companies/{self.test_company.id}/memo')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('memo', data)
        self.assertEqual(data['memo']['content'], 'Test investment memo content')
    
    # Security Tests
    
    def test_sql_injection_protection(self):
        """Test SQL injection protection."""
        malicious_input = "'; DROP TABLE companies; --"
        response = self.app.get(f'/api/companies?search={malicious_input}')
        # Should not crash and should return normal response
        self.assertIn(response.status_code, [200, 400])
    
    def test_xss_protection(self):
        """Test XSS protection in input."""
        xss_payload = "<script>alert('xss')</script>"
        company_data = {
            'name': xss_payload,
            'domain': 'test.com',
            'industry': 'Technology'
        }
        
        response = self.app.post('/api/companies',
                               data=json.dumps(company_data),
                               content_type='application/json')
        
        # Should either reject the input or sanitize it
        if response.status_code == 201:
            # If accepted, check that script tags are sanitized
            company_id = json.loads(response.data)['company_id']
            company = Company.query.get(company_id)
            self.assertNotIn('<script>', company.name)
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        # Make multiple rapid requests
        responses = []
        for i in range(10):
            response = self.app.get('/api/companies')
            responses.append(response.status_code)
        
        # Should not get rate limited for normal usage
        self.assertTrue(all(status in [200, 429] for status in responses))
    
    # Input Validation Tests
    
    def test_invalid_pagination_parameters(self):
        """Test invalid pagination parameters."""
        response = self.app.get('/api/companies?page=-1&per_page=1000')
        self.assertEqual(response.status_code, 200)  # Should handle gracefully
        data = json.loads(response.data)
        # Should use default values
        self.assertEqual(data['page'], 1)
        self.assertLessEqual(data['per_page'], 100)
    
    def test_invalid_json_input(self):
        """Test invalid JSON input handling."""
        response = self.app.post('/api/companies',
                               data='invalid json',
                               content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    def test_missing_required_fields(self):
        """Test missing required fields in company creation."""
        company_data = {
            'domain': 'test.com'
            # Missing required 'name' field
        }
        
        response = self.app.post('/api/companies',
                               data=json.dumps(company_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    # Performance Tests
    
    def test_large_dataset_performance(self):
        """Test performance with larger dataset."""
        # Create multiple companies for testing
        companies = []
        for i in range(50):
            company = Company(
                name=f'Company {i}',
                domain=f'company{i}.com',
                industry='Technology',
                overall_score=0.5 + (i % 50) / 100
            )
            companies.append(company)
        
        db.session.add_all(companies)
        db.session.commit()
        
        # Test that queries still perform well
        import time
        start_time = time.time()
        response = self.app.get('/api/companies?per_page=50')
        end_time = time.time()
        
        self.assertEqual(response.status_code, 200)
        # Should complete within reasonable time (2 seconds)
        self.assertLess(end_time - start_time, 2.0)


class SecurityTestCase(unittest.TestCase):
    """Security-focused test cases."""
    
    def setUp(self):
        """Set up test fixtures."""
        app.config['TESTING'] = True
        self.app = app.test_client()
    
    def test_security_headers(self):
        """Test that security headers are present."""
        response = self.app.get('/api/companies')
        
        # Check for important security headers
        headers = response.headers
        self.assertIn('X-Content-Type-Options', headers)
        self.assertIn('X-Frame-Options', headers)
        self.assertIn('X-XSS-Protection', headers)
        
        # Verify header values
        self.assertEqual(headers.get('X-Content-Type-Options'), 'nosniff')
        self.assertEqual(headers.get('X-Frame-Options'), 'DENY')
    
    def test_cors_headers(self):
        """Test CORS headers configuration."""
        response = self.app.options('/api/companies')
        headers = response.headers
        
        self.assertIn('Access-Control-Allow-Origin', headers)
        self.assertIn('Access-Control-Allow-Methods', headers)
        self.assertIn('Access-Control-Allow-Headers', headers)
    
    def test_sensitive_data_not_exposed(self):
        """Test that sensitive data is not exposed in responses."""
        response = self.app.get('/api/users/1')  # Assuming this endpoint exists
        
        if response.status_code == 200:
            data = json.loads(response.data)
            # Should not contain sensitive fields
            self.assertNotIn('password_hash', data)
            self.assertNotIn('salt', data)
            self.assertNotIn('secret_key', data)


if __name__ == '__main__':
    unittest.main()

