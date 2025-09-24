import requests
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin, urlparse
from datetime import datetime, timedelta
import json
import re
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CrawlResult:
    """Data class for crawl results"""

    title: str
    content: str
    url: str
    source: str
    signal_type: str
    signal_date: Optional[datetime] = None
    sentiment_score: Optional[float] = None
    importance_score: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseCrawler(ABC):
    """Base class for all web crawlers"""

    def __init__(self, delay: float = 1.0, timeout: int = 30):
        self.delay = delay  # Delay between requests in seconds
        self.timeout = timeout  # Request timeout in seconds
        self.session = requests.Session()

        # Set user agent to avoid blocking
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        )

        # Rate limiting
        self.last_request_time = 0

    def _rate_limit(self):
        """Implement rate limiting between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time

        if time_since_last < self.delay:
            sleep_time = self.delay - time_since_last
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def _make_request(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Make HTTP request with rate limiting and error handling"""
        self._rate_limit()

        try:
            response = self.session.get(url, timeout=self.timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {str(e)}")
            return None

    def _extract_date(self, text: str) -> Optional[datetime]:
        """Extract date from text using common patterns"""
        if not text:
            return None

        # Common date patterns
        patterns = [
            r"(\d{4}-\d{2}-\d{2})",  # YYYY-MM-DD
            r"(\d{2}/\d{2}/\d{4})",  # MM/DD/YYYY
            r"(\d{1,2}/\d{1,2}/\d{2,4})",  # M/D/YY or MM/DD/YYYY
            r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}",  # Month DD, YYYY
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    date_str = match.group(0)
                    # Try to parse the date
                    for fmt in [
                        "%Y-%m-%d",
                        "%m/%d/%Y",
                        "%m/%d/%y",
                        "%B %d, %Y",
                        "%b %d, %Y",
                    ]:
                        try:
                            return datetime.strptime(date_str, fmt)
                        except ValueError:
                            continue
                except Exception:
                    continue

        return None

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""

        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)

        # Remove special characters but keep basic punctuation
        text = re.sub(r"[^\w\s\.\,\!\?\-\:\;]", "", text)

        return text.strip()

    def _calculate_importance_score(self, result: CrawlResult) -> float:
        """Calculate importance score based on content analysis"""
        score = 0.5  # Base score

        # Keywords that indicate high importance
        high_importance_keywords = [
            "acquisition",
            "merger",
            "funding",
            "investment",
            "ipo",
            "exit",
            "ceo",
            "cto",
            "cfo",
            "founder",
            "leadership",
            "executive",
            "partnership",
            "collaboration",
            "expansion",
            "growth",
            "revenue",
            "profit",
            "loss",
            "bankruptcy",
            "restructuring",
        ]

        # Keywords that indicate medium importance
        medium_importance_keywords = [
            "product",
            "launch",
            "release",
            "update",
            "feature",
            "hiring",
            "employee",
            "team",
            "office",
            "location",
            "customer",
            "client",
            "contract",
            "deal",
            "agreement",
        ]

        content_lower = result.content.lower()
        title_lower = result.title.lower()

        # Check for high importance keywords
        high_matches = sum(
            1
            for keyword in high_importance_keywords
            if keyword in content_lower or keyword in title_lower
        )
        score += min(0.3, high_matches * 0.1)

        # Check for medium importance keywords
        medium_matches = sum(
            1
            for keyword in medium_importance_keywords
            if keyword in content_lower or keyword in title_lower
        )
        score += min(0.2, medium_matches * 0.05)

        # Length factor (longer content might be more important)
        if len(result.content) > 1000:
            score += 0.1
        elif len(result.content) > 500:
            score += 0.05

        return min(1.0, score)

    @abstractmethod
    def crawl(
        self, company_name: str, domain: str = None, **kwargs
    ) -> List[CrawlResult]:
        """
        Abstract method to crawl data for a specific company

        Args:
            company_name: Name of the company to crawl
            domain: Company domain (optional)
            **kwargs: Additional crawler-specific parameters

        Returns:
            List of CrawlResult objects
        """
        pass

    @abstractmethod
    def get_signal_type(self) -> str:
        """Return the type of signals this crawler collects"""
        pass


class NewsAPICrawler(BaseCrawler):
    """Crawler for news articles using NewsAPI"""

    def __init__(self, api_key: str = None, delay: float = 1.0):
        super().__init__(delay=delay)
        self.api_key = api_key or "demo_key"  # Use demo key if none provided
        self.base_url = "https://newsapi.org/v2/"

    def get_signal_type(self) -> str:
        return "news"

    def crawl(
        self, company_name: str, domain: str = None, **kwargs
    ) -> List[CrawlResult]:
        """Crawl news articles for a company"""
        results = []

        # Search query
        query = f'"{company_name}"'
        if domain:
            query += f' OR "{domain}"'

        # Parameters for NewsAPI
        params = {
            "q": query,
            "apiKey": self.api_key,
            "sortBy": "publishedAt",
            "language": "en",
            "pageSize": 20,
            "from": (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"),
        }

        url = urljoin(self.base_url, "everything")
        response = self._make_request(url, params=params)

        if not response:
            return results

        try:
            data = response.json()
            articles = data.get("articles", [])

            for article in articles:
                if not article.get("title") or not article.get("description"):
                    continue

                # Parse publication date
                published_at = article.get("publishedAt")
                signal_date = None
                if published_at:
                    try:
                        signal_date = datetime.fromisoformat(
                            published_at.replace("Z", "+00:00")
                        )
                    except:
                        pass

                result = CrawlResult(
                    title=article.get("title", ""),
                    content=article.get("description", "")
                    + " "
                    + (article.get("content", "") or ""),
                    url=article.get("url", ""),
                    source=article.get("source", {}).get("name", "Unknown"),
                    signal_type=self.get_signal_type(),
                    signal_date=signal_date,
                    metadata={
                        "author": article.get("author"),
                        "urlToImage": article.get("urlToImage"),
                    },
                )

                # Calculate importance score
                result.importance_score = self._calculate_importance_score(result)

                results.append(result)

        except Exception as e:
            logger.error(f"Error parsing NewsAPI response: {str(e)}")

        return results


class GenericWebCrawler(BaseCrawler):
    """Generic web crawler for company websites and press releases"""

    def get_signal_type(self) -> str:
        return "press_release"

    def crawl(
        self, company_name: str, domain: str = None, **kwargs
    ) -> List[CrawlResult]:
        """Crawl company website for press releases and news"""
        results = []

        if not domain:
            logger.warning(f"No domain provided for {company_name}")
            return results

        # Common press release URLs
        press_urls = [
            f"https://{domain}/news",
            f"https://{domain}/press",
            f"https://{domain}/press-releases",
            f"https://{domain}/newsroom",
            f"https://{domain}/media",
            f"https://{domain}/blog",
        ]

        for url in press_urls:
            try:
                response = self._make_request(url)
                if response and response.status_code == 200:
                    # Simple extraction - in production, would use proper HTML parsing
                    content = response.text

                    # Extract title from HTML
                    title_match = re.search(
                        r"<title[^>]*>([^<]+)</title>", content, re.IGNORECASE
                    )
                    title = (
                        title_match.group(1)
                        if title_match
                        else f"Press Release - {company_name}"
                    )

                    # Extract some text content (simplified)
                    text_content = re.sub(r"<[^>]+>", " ", content)
                    text_content = self._clean_text(text_content)

                    if len(text_content) > 100:  # Only include if substantial content
                        result = CrawlResult(
                            title=title,
                            content=text_content[:2000],  # Limit content length
                            url=url,
                            source=domain,
                            signal_type=self.get_signal_type(),
                            signal_date=datetime.now(),  # Use current date as fallback
                            metadata={"crawl_method": "generic_web"},
                        )

                        result.importance_score = self._calculate_importance_score(
                            result
                        )
                        results.append(result)

            except Exception as e:
                logger.error(f"Error crawling {url}: {str(e)}")
                continue

        return results


class JobPostingCrawler(BaseCrawler):
    """Crawler for job postings to detect hiring signals"""

    def get_signal_type(self) -> str:
        return "hiring"

    def crawl(
        self, company_name: str, domain: str = None, **kwargs
    ) -> List[CrawlResult]:
        """Crawl job postings for hiring signals"""
        results = []

        # In a production system, this would integrate with job boards like:
        # - LinkedIn Jobs API
        # - Indeed API
        # - Glassdoor API
        # - Company careers pages

        # For demo purposes, create mock hiring signals
        mock_positions = [
            "Senior Software Engineer",
            "Product Manager",
            "Sales Director",
            "Marketing Manager",
            "Data Scientist",
            "DevOps Engineer",
        ]

        for position in mock_positions:
            result = CrawlResult(
                title=f"{company_name} is hiring: {position}",
                content=f"New job posting for {position} position at {company_name}. This indicates active hiring and potential growth.",
                url=(
                    f"https://careers.{domain}/jobs/{position.lower().replace(' ', '-')}"
                    if domain
                    else ""
                ),
                source="Job Board",
                signal_type=self.get_signal_type(),
                signal_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                metadata={
                    "position": position,
                    "department": self._classify_department(position),
                },
            )

            result.importance_score = self._calculate_hiring_importance(position)
            results.append(result)

        return results[:3]  # Return only a few for demo

    def _classify_department(self, position: str) -> str:
        """Classify job position by department"""
        position_lower = position.lower()

        if any(
            keyword in position_lower
            for keyword in ["engineer", "developer", "technical", "devops"]
        ):
            return "Engineering"
        elif any(keyword in position_lower for keyword in ["product", "manager"]):
            return "Product"
        elif any(
            keyword in position_lower for keyword in ["sales", "business development"]
        ):
            return "Sales"
        elif any(keyword in position_lower for keyword in ["marketing", "growth"]):
            return "Marketing"
        elif any(
            keyword in position_lower for keyword in ["data", "analyst", "scientist"]
        ):
            return "Data & Analytics"
        else:
            return "Other"

    def _calculate_hiring_importance(self, position: str) -> float:
        """Calculate importance score for hiring signals"""
        position_lower = position.lower()

        # Executive positions are high importance
        if any(
            keyword in position_lower
            for keyword in ["ceo", "cto", "cfo", "vp", "director"]
        ):
            return 0.9

        # Senior technical positions
        if any(
            keyword in position_lower
            for keyword in ["senior", "lead", "principal", "architect"]
        ):
            return 0.7

        # Regular positions
        return 0.5


# Import random for mock data
import random
