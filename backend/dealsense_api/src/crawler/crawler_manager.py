import logging
from typing import Dict, List, Optional, Type
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from src.crawler.base_crawler import BaseCrawler, CrawlResult, NewsAPICrawler, GenericWebCrawler, JobPostingCrawler
from src.crawler.sentiment_analyzer import SentimentAnalyzer
from src.models.user import db
from src.models.company import Company, CompanySignal

logger = logging.getLogger(__name__)

class CrawlerManager:
    """
    Manages multiple crawlers and coordinates data collection for companies
    """
    
    def __init__(self, max_workers: int = 5):
        self.crawlers: Dict[str, BaseCrawler] = {}
        self.sentiment_analyzer = SentimentAnalyzer()
        self.max_workers = max_workers
        self._lock = threading.Lock()
        
        # Initialize default crawlers
        self._initialize_crawlers()
    
    def _initialize_crawlers(self):
        """Initialize default crawlers"""
        try:
            # News crawler (would need actual API key in production)
            self.crawlers['news'] = NewsAPICrawler(api_key="demo_key")
            
            # Generic web crawler
            self.crawlers['web'] = GenericWebCrawler()
            
            # Job posting crawler
            self.crawlers['hiring'] = JobPostingCrawler()
            
            logger.info(f"Initialized {len(self.crawlers)} crawlers")
            
        except Exception as e:
            logger.error(f"Error initializing crawlers: {str(e)}")
    
    def register_crawler(self, name: str, crawler: BaseCrawler):
        """Register a new crawler"""
        with self._lock:
            self.crawlers[name] = crawler
            logger.info(f"Registered crawler: {name}")
    
    def crawl_company(self, company_id: int, crawler_names: Optional[List[str]] = None) -> Dict[str, List[CrawlResult]]:
        """
        Crawl data for a specific company using specified crawlers
        
        Args:
            company_id: ID of the company to crawl
            crawler_names: List of crawler names to use (None = all crawlers)
            
        Returns:
            Dictionary mapping crawler names to their results
        """
        try:
            # Get company from database
            company = Company.query.get(company_id)
            if not company:
                logger.error(f"Company with ID {company_id} not found")
                return {}
            
            # Determine which crawlers to use
            if crawler_names is None:
                crawler_names = list(self.crawlers.keys())
            
            # Filter to available crawlers
            available_crawlers = {name: crawler for name, crawler in self.crawlers.items() 
                                if name in crawler_names}
            
            if not available_crawlers:
                logger.warning(f"No available crawlers for company {company.name}")
                return {}
            
            logger.info(f"Crawling company {company.name} with {len(available_crawlers)} crawlers")
            
            # Run crawlers in parallel
            results = {}
            with ThreadPoolExecutor(max_workers=min(self.max_workers, len(available_crawlers))) as executor:
                # Submit crawler tasks
                future_to_crawler = {
                    executor.submit(crawler.crawl, company.name, company.domain): name
                    for name, crawler in available_crawlers.items()
                }
                
                # Collect results
                for future in as_completed(future_to_crawler):
                    crawler_name = future_to_crawler[future]
                    try:
                        crawler_results = future.result(timeout=60)  # 60 second timeout
                        results[crawler_name] = crawler_results
                        logger.info(f"Crawler {crawler_name} returned {len(crawler_results)} results for {company.name}")
                    except Exception as e:
                        logger.error(f"Crawler {crawler_name} failed for {company.name}: {str(e)}")
                        results[crawler_name] = []
            
            # Process results with sentiment analysis
            self._process_crawl_results(company_id, results)
            
            return results
            
        except Exception as e:
            logger.error(f"Error crawling company {company_id}: {str(e)}")
            return {}
    
    def _process_crawl_results(self, company_id: int, results: Dict[str, List[CrawlResult]]):
        """Process crawl results and save to database"""
        try:
            all_results = []
            for crawler_name, crawler_results in results.items():
                all_results.extend(crawler_results)
            
            if not all_results:
                logger.info(f"No results to process for company {company_id}")
                return
            
            # Analyze sentiment for all results
            texts_for_sentiment = [(result.content, result.title) for result in all_results]
            sentiment_results = self.sentiment_analyzer.analyze_batch(texts_for_sentiment)
            
            # Save results to database
            signals_to_add = []
            for result, sentiment in zip(all_results, sentiment_results):
                # Check if signal already exists (avoid duplicates)
                existing_signal = CompanySignal.query.filter_by(
                    company_id=company_id,
                    source=result.url,
                    title=result.title
                ).first()
                
                if existing_signal:
                    logger.debug(f"Signal already exists: {result.title}")
                    continue
                
                # Create new signal
                signal = CompanySignal(
                    company_id=company_id,
                    signal_type=result.signal_type,
                    source=result.url or result.source,
                    title=result.title,
                    content=result.content,
                    sentiment_score=sentiment.score,
                    importance_score=result.importance_score,
                    signal_date=result.signal_date or datetime.utcnow()
                )
                
                signals_to_add.append(signal)
            
            # Bulk insert signals
            if signals_to_add:
                db.session.bulk_save_objects(signals_to_add)
                
                # Update company's last crawled timestamp
                company = Company.query.get(company_id)
                if company:
                    company.last_crawled = datetime.utcnow()
                
                db.session.commit()
                logger.info(f"Saved {len(signals_to_add)} new signals for company {company_id}")
            else:
                logger.info(f"No new signals to save for company {company_id}")
                
        except Exception as e:
            logger.error(f"Error processing crawl results for company {company_id}: {str(e)}")
            db.session.rollback()
    
    def crawl_multiple_companies(self, company_ids: List[int], crawler_names: Optional[List[str]] = None) -> Dict[int, Dict[str, List[CrawlResult]]]:
        """
        Crawl data for multiple companies
        
        Args:
            company_ids: List of company IDs to crawl
            crawler_names: List of crawler names to use (None = all crawlers)
            
        Returns:
            Dictionary mapping company IDs to their crawl results
        """
        results = {}
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit crawl tasks for each company
            future_to_company = {
                executor.submit(self.crawl_company, company_id, crawler_names): company_id
                for company_id in company_ids
            }
            
            # Collect results
            for future in as_completed(future_to_company):
                company_id = future_to_company[future]
                try:
                    company_results = future.result(timeout=300)  # 5 minute timeout per company
                    results[company_id] = company_results
                except Exception as e:
                    logger.error(f"Error crawling company {company_id}: {str(e)}")
                    results[company_id] = {}
        
        return results
    
    def get_crawler_status(self) -> Dict[str, Dict[str, any]]:
        """Get status information for all registered crawlers"""
        status = {}
        
        for name, crawler in self.crawlers.items():
            status[name] = {
                'signal_type': crawler.get_signal_type(),
                'class_name': crawler.__class__.__name__,
                'delay': getattr(crawler, 'delay', 'N/A'),
                'timeout': getattr(crawler, 'timeout', 'N/A')
            }
        
        return status
    
    def crawl_all_companies(self, limit: Optional[int] = None, crawler_names: Optional[List[str]] = None) -> Dict[str, any]:
        """
        Crawl all companies in the database
        
        Args:
            limit: Maximum number of companies to crawl (None = all)
            crawler_names: List of crawler names to use (None = all crawlers)
            
        Returns:
            Summary of crawling results
        """
        try:
            # Get companies to crawl
            query = Company.query
            if limit:
                query = query.limit(limit)
            
            companies = query.all()
            company_ids = [company.id for company in companies]
            
            if not company_ids:
                return {'message': 'No companies found to crawl', 'companies_crawled': 0}
            
            logger.info(f"Starting crawl for {len(company_ids)} companies")
            
            # Crawl all companies
            start_time = datetime.utcnow()
            results = self.crawl_multiple_companies(company_ids, crawler_names)
            end_time = datetime.utcnow()
            
            # Calculate summary statistics
            total_signals = 0
            successful_companies = 0
            
            for company_id, company_results in results.items():
                if company_results:
                    successful_companies += 1
                    for crawler_results in company_results.values():
                        total_signals += len(crawler_results)
            
            summary = {
                'companies_crawled': len(company_ids),
                'successful_companies': successful_companies,
                'total_signals_found': total_signals,
                'crawl_duration_seconds': (end_time - start_time).total_seconds(),
                'crawlers_used': crawler_names or list(self.crawlers.keys()),
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }
            
            logger.info(f"Crawl completed: {summary}")
            return summary
            
        except Exception as e:
            logger.error(f"Error in crawl_all_companies: {str(e)}")
            return {'error': str(e), 'companies_crawled': 0}


# Global crawler manager instance
crawler_manager = CrawlerManager()

