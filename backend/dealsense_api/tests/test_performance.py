import unittest
import time
import sys
import os
import threading
import concurrent.futures
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from security.input_validator import InputValidator
from security.encryption import EncryptionManager, PasswordHasher
from ai_engine.scoring import CompanyScorer

class PerformanceTestCase(unittest.TestCase):
    """Performance test cases for DealSense AI components."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.encryption_manager = EncryptionManager()
        self.company_scorer = CompanyScorer()
    
    def test_input_validation_performance(self):
        """Test input validation performance with large datasets."""
        # Generate test data
        test_strings = [f"Test string {i} with some content" for i in range(1000)]
        
        # Measure validation time
        start_time = time.time()
        
        for test_string in test_strings:
            InputValidator.sanitize_string(test_string, max_length=100)
            InputValidator.detect_sql_injection(test_string)
            InputValidator.detect_xss(test_string)
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Should complete within reasonable time (2 seconds for 1000 strings)
        self.assertLess(execution_time, 2.0)
        
        # Calculate throughput
        throughput = len(test_strings) / execution_time
        print(f"Input validation throughput: {throughput:.2f} strings/second")
        
        # Should process at least 500 strings per second
        self.assertGreater(throughput, 500)
    
    def test_encryption_performance(self):
        """Test encryption/decryption performance."""
        test_data = "This is a test string for encryption performance testing" * 10
        
        # Test encryption performance
        start_time = time.time()
        encrypted_data = []
        
        for i in range(100):
            encrypted = self.encryption_manager.encrypt_string(f"{test_data}_{i}")
            encrypted_data.append(encrypted)
        
        encryption_time = time.time() - start_time
        
        # Test decryption performance
        start_time = time.time()
        
        for encrypted in encrypted_data:
            decrypted = self.encryption_manager.decrypt_string(encrypted)
        
        decryption_time = time.time() - start_time
        
        # Performance assertions
        self.assertLess(encryption_time, 1.0)  # Should encrypt 100 strings in < 1 second
        self.assertLess(decryption_time, 1.0)  # Should decrypt 100 strings in < 1 second
        
        print(f"Encryption rate: {100/encryption_time:.2f} ops/second")
        print(f"Decryption rate: {100/decryption_time:.2f} ops/second")
    
    def test_password_hashing_performance(self):
        """Test password hashing performance."""
        passwords = [f"password{i}" for i in range(50)]
        
        # Test hashing performance
        start_time = time.time()
        hashed_passwords = []
        
        for password in passwords:
            hashed, salt = PasswordHasher.hash_password(password)
            hashed_passwords.append((hashed, salt))
        
        hashing_time = time.time() - start_time
        
        # Test verification performance
        start_time = time.time()
        
        for i, (hashed, salt) in enumerate(hashed_passwords):
            result = PasswordHasher.verify_password(passwords[i], hashed, salt)
            self.assertTrue(result)
        
        verification_time = time.time() - start_time
        
        # Performance assertions (password hashing should be intentionally slow)
        self.assertLess(hashing_time, 10.0)  # Should complete within 10 seconds
        self.assertLess(verification_time, 10.0)
        
        print(f"Password hashing rate: {len(passwords)/hashing_time:.2f} ops/second")
        print(f"Password verification rate: {len(passwords)/verification_time:.2f} ops/second")
    
    def test_company_scoring_performance(self):
        """Test AI scoring engine performance."""
        # Mock company data
        company_data = {
            'name': 'Test Company',
            'industry': 'Technology',
            'sector': 'Software',
            'founded_year': 2020,
            'employee_count': 100,
            'funding_stage': 'Series A',
            'total_funding': 10000000,
            'valuation': 50000000
        }
        
        # Test scoring performance
        start_time = time.time()
        
        for i in range(100):
            test_company = company_data.copy()
            test_company['name'] = f"Test Company {i}"
            
            scores = self.company_scorer.calculate_scores(test_company)
            
            # Verify scores are calculated
            self.assertIsInstance(scores, dict)
            self.assertIn('overall_score', scores)
        
        scoring_time = time.time() - start_time
        
        # Performance assertions
        self.assertLess(scoring_time, 5.0)  # Should score 100 companies in < 5 seconds
        
        throughput = 100 / scoring_time
        print(f"Company scoring throughput: {throughput:.2f} companies/second")
        
        # Should score at least 20 companies per second
        self.assertGreater(throughput, 20)
    
    def test_concurrent_processing(self):
        """Test concurrent processing performance."""
        def process_company(company_id):
            """Simulate processing a company."""
            # Simulate some work
            time.sleep(0.01)  # 10ms of work
            
            # Validate some data
            InputValidator.sanitize_string(f"Company {company_id}")
            
            # Encrypt some data
            encrypted = self.encryption_manager.encrypt_string(f"secret_data_{company_id}")
            decrypted = self.encryption_manager.decrypt_string(encrypted)
            
            return company_id
        
        company_ids = list(range(50))
        
        # Test sequential processing
        start_time = time.time()
        sequential_results = []
        for company_id in company_ids:
            result = process_company(company_id)
            sequential_results.append(result)
        sequential_time = time.time() - start_time
        
        # Test concurrent processing
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            concurrent_results = list(executor.map(process_company, company_ids))
        concurrent_time = time.time() - start_time
        
        # Verify results are the same
        self.assertEqual(set(sequential_results), set(concurrent_results))
        
        # Concurrent should be faster (allowing for some overhead)
        speedup = sequential_time / concurrent_time
        print(f"Concurrent speedup: {speedup:.2f}x")
        
        # Should achieve at least 2x speedup with 10 workers
        self.assertGreater(speedup, 2.0)
    
    def test_memory_usage_stability(self):
        """Test memory usage stability under load."""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform memory-intensive operations
        for iteration in range(10):
            # Create and process large amounts of data
            large_strings = [f"Large string {i} " * 100 for i in range(1000)]
            
            # Process the strings
            for string in large_strings:
                InputValidator.sanitize_string(string)
                encrypted = self.encryption_manager.encrypt_string(string[:100])
                decrypted = self.encryption_manager.decrypt_string(encrypted)
            
            # Force garbage collection
            gc.collect()
            
            # Check memory usage
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            print(f"Iteration {iteration + 1}: Memory usage: {current_memory:.2f} MB "
                  f"(+{memory_increase:.2f} MB)")
            
            # Memory usage should not grow unbounded
            # Allow for some growth but not excessive
            self.assertLess(memory_increase, 100)  # Less than 100MB increase
    
    def test_database_query_performance(self):
        """Test database query performance simulation."""
        # Simulate database queries with different sizes
        query_sizes = [10, 100, 1000, 5000]
        
        for size in query_sizes:
            # Simulate processing query results
            start_time = time.time()
            
            # Simulate company data processing
            for i in range(size):
                company_data = {
                    'id': i,
                    'name': f'Company {i}',
                    'domain': f'company{i}.com',
                    'industry': 'Technology'
                }
                
                # Validate the data
                validated_name = InputValidator.sanitize_string(company_data['name'])
                validated_domain = InputValidator.validate_domain(company_data['domain'])
                
                # Score the company
                if i % 10 == 0:  # Score every 10th company to simulate real usage
                    scores = self.company_scorer.calculate_scores(company_data)
            
            processing_time = time.time() - start_time
            throughput = size / processing_time
            
            print(f"Processed {size} companies in {processing_time:.3f}s "
                  f"({throughput:.2f} companies/second)")
            
            # Performance requirements based on size
            if size <= 100:
                self.assertLess(processing_time, 1.0)  # Small queries < 1s
            elif size <= 1000:
                self.assertLess(processing_time, 5.0)  # Medium queries < 5s
            else:
                self.assertLess(processing_time, 20.0)  # Large queries < 20s
    
    def test_api_response_time_simulation(self):
        """Test API response time simulation."""
        # Simulate different API endpoints
        endpoints = {
            'get_company': {'complexity': 'low', 'target_time': 0.1},
            'search_companies': {'complexity': 'medium', 'target_time': 0.5},
            'generate_memo': {'complexity': 'high', 'target_time': 2.0},
            'bulk_scoring': {'complexity': 'very_high', 'target_time': 5.0}
        }
        
        for endpoint, config in endpoints.items():
            start_time = time.time()
            
            # Simulate endpoint processing
            if config['complexity'] == 'low':
                # Simple data retrieval
                InputValidator.sanitize_string("test query")
                
            elif config['complexity'] == 'medium':
                # Search with filtering
                for i in range(50):
                    InputValidator.sanitize_string(f"search term {i}")
                    InputValidator.validate_integer(i, min_val=0, max_val=100)
                
            elif config['complexity'] == 'high':
                # Complex processing like memo generation
                for i in range(20):
                    company_data = {'name': f'Company {i}', 'industry': 'Tech'}
                    scores = self.company_scorer.calculate_scores(company_data)
                    encrypted = self.encryption_manager.encrypt_string(f"memo_{i}")
                
            elif config['complexity'] == 'very_high':
                # Bulk operations
                for i in range(100):
                    company_data = {'name': f'Company {i}', 'industry': 'Tech'}
                    scores = self.company_scorer.calculate_scores(company_data)
            
            response_time = time.time() - start_time
            
            print(f"Endpoint '{endpoint}': {response_time:.3f}s "
                  f"(target: {config['target_time']}s)")
            
            # Check if response time meets target
            # Allow 50% margin for test environment variability
            self.assertLess(response_time, config['target_time'] * 1.5)


class LoadTestCase(unittest.TestCase):
    """Load testing for system components."""
    
    def test_sustained_load(self):
        """Test system behavior under sustained load."""
        def worker_task():
            """Simulate a worker processing requests."""
            encryption_manager = EncryptionManager()
            
            for i in range(10):
                # Simulate request processing
                data = f"request_data_{i}_{threading.current_thread().ident}"
                
                # Validate input
                sanitized = InputValidator.sanitize_string(data)
                
                # Process data
                encrypted = encryption_manager.encrypt_string(sanitized)
                decrypted = encryption_manager.decrypt_string(encrypted)
                
                # Small delay to simulate real work
                time.sleep(0.001)
            
            return True
        
        # Run multiple workers concurrently
        num_workers = 20
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = [executor.submit(worker_task) for _ in range(num_workers)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        total_time = time.time() - start_time
        
        # Verify all workers completed successfully
        self.assertEqual(len(results), num_workers)
        self.assertTrue(all(results))
        
        # Calculate throughput
        total_operations = num_workers * 10  # 10 operations per worker
        throughput = total_operations / total_time
        
        print(f"Sustained load test: {total_operations} operations in {total_time:.3f}s "
              f"({throughput:.2f} ops/second)")
        
        # Should handle at least 100 operations per second
        self.assertGreater(throughput, 100)
    
    def test_stress_test(self):
        """Test system behavior under stress conditions."""
        # Gradually increase load and measure performance degradation
        worker_counts = [1, 5, 10, 20, 50]
        results = {}
        
        for worker_count in worker_counts:
            def stress_worker():
                """Intensive worker task."""
                encryption_manager = EncryptionManager()
                
                # More intensive operations
                for i in range(5):
                    large_data = f"large_data_{i}_" + "x" * 1000
                    
                    # Multiple validation steps
                    InputValidator.sanitize_string(large_data[:500])
                    InputValidator.detect_sql_injection(large_data[:100])
                    InputValidator.detect_xss(large_data[:100])
                    
                    # Encryption operations
                    encrypted = encryption_manager.encrypt_string(large_data[:200])
                    decrypted = encryption_manager.decrypt_string(encrypted)
                
                return True
            
            # Run stress test
            start_time = time.time()
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
                futures = [executor.submit(stress_worker) for _ in range(worker_count)]
                stress_results = [future.result() for future in concurrent.futures.as_completed(futures)]
            
            execution_time = time.time() - start_time
            throughput = (worker_count * 5) / execution_time  # 5 operations per worker
            
            results[worker_count] = {
                'time': execution_time,
                'throughput': throughput,
                'success': all(stress_results)
            }
            
            print(f"Stress test with {worker_count} workers: {execution_time:.3f}s, "
                  f"{throughput:.2f} ops/second")
        
        # Verify all tests passed
        for worker_count, result in results.items():
            self.assertTrue(result['success'], f"Stress test failed with {worker_count} workers")
        
        # Performance should degrade gracefully, not catastrophically
        # Check that throughput doesn't drop below 50% of single-worker performance
        single_worker_throughput = results[1]['throughput']
        
        for worker_count in [5, 10, 20]:
            if worker_count in results:
                current_throughput = results[worker_count]['throughput']
                degradation_ratio = current_throughput / single_worker_throughput
                
                print(f"Performance with {worker_count} workers: "
                      f"{degradation_ratio:.2f}x of single worker")
                
                # Should maintain at least 30% of single-worker performance
                self.assertGreater(degradation_ratio, 0.3)


if __name__ == '__main__':
    # Run performance tests with verbose output
    unittest.main(verbosity=2)

