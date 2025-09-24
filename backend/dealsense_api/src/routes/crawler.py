from flask import Blueprint, request, jsonify
from src.crawler.crawler_manager import crawler_manager
from src.auth.jwt_auth import require_auth, optional_auth
from src.auth.rate_limiter import api_rate_limit, strict_rate_limit
from src.models.user import db
from src.models.company import Company
import logging

logger = logging.getLogger(__name__)

crawler_bp = Blueprint("crawler", __name__)


@crawler_bp.route("/crawl/company/<int:company_id>", methods=["POST"])
@require_auth
@api_rate_limit(max_requests=50, window_seconds=3600)  # 50 crawls per hour
def crawl_company(company_id):
    """
    Trigger crawling for a specific company

    Body parameters:
    - crawlers: List of crawler names to use (optional)
    """
    try:
        # Verify company exists
        company = Company.query.get_or_404(company_id)

        # Get crawler names from request
        data = request.get_json() or {}
        crawler_names = data.get("crawlers")

        if crawler_names and not isinstance(crawler_names, list):
            return jsonify({"error": "crawlers must be a list"}), 400

        # Trigger crawling
        results = crawler_manager.crawl_company(company_id, crawler_names)

        # Count total signals found
        total_signals = sum(
            len(crawler_results) for crawler_results in results.values()
        )

        return jsonify(
            {
                "message": f"Crawling completed for {company.name}",
                "company_id": company_id,
                "company_name": company.name,
                "crawlers_used": list(results.keys()),
                "total_signals_found": total_signals,
                "results_by_crawler": {
                    crawler_name: len(crawler_results)
                    for crawler_name, crawler_results in results.items()
                },
            }
        )

    except Exception as e:
        logger.error(f"Error crawling company {company_id}: {str(e)}")
        return jsonify({"error": "Failed to crawl company"}), 500


@crawler_bp.route("/crawl/batch", methods=["POST"])
@require_auth
@strict_rate_limit(max_requests=5, window_seconds=3600)  # 5 batch crawls per hour
def crawl_batch():
    """
    Trigger crawling for multiple companies

    Body parameters:
    - company_ids: List of company IDs to crawl
    - crawlers: List of crawler names to use (optional)
    - limit: Maximum number of companies to crawl (optional, max 50)
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body required"}), 400

        company_ids = data.get("company_ids", [])
        crawler_names = data.get("crawlers")
        limit = data.get("limit")

        # Validate inputs
        if not isinstance(company_ids, list):
            return jsonify({"error": "company_ids must be a list"}), 400

        if not company_ids:
            return jsonify({"error": "company_ids cannot be empty"}), 400

        if len(company_ids) > 50:
            return jsonify({"error": "Maximum 50 companies per batch"}), 400

        if crawler_names and not isinstance(crawler_names, list):
            return jsonify({"error": "crawlers must be a list"}), 400

        if limit and (not isinstance(limit, int) or limit < 1 or limit > 50):
            return jsonify({"error": "limit must be an integer between 1 and 50"}), 400

        # Apply limit if specified
        if limit:
            company_ids = company_ids[:limit]

        # Verify all companies exist
        existing_companies = Company.query.filter(Company.id.in_(company_ids)).all()
        existing_ids = {company.id for company in existing_companies}
        missing_ids = set(company_ids) - existing_ids

        if missing_ids:
            return jsonify({"error": f"Companies not found: {list(missing_ids)}"}), 404

        # Trigger batch crawling
        results = crawler_manager.crawl_multiple_companies(company_ids, crawler_names)

        # Calculate summary
        successful_companies = sum(
            1 for company_results in results.values() if company_results
        )
        total_signals = sum(
            sum(len(crawler_results) for crawler_results in company_results.values())
            for company_results in results.values()
        )

        return jsonify(
            {
                "message": "Batch crawling completed",
                "companies_requested": len(company_ids),
                "companies_processed": len(results),
                "successful_companies": successful_companies,
                "total_signals_found": total_signals,
                "crawlers_used": crawler_names or list(crawler_manager.crawlers.keys()),
                "results": {
                    str(company_id): {
                        "signals_found": sum(
                            len(crawler_results)
                            for crawler_results in company_results.values()
                        ),
                        "crawlers": list(company_results.keys()),
                    }
                    for company_id, company_results in results.items()
                },
            }
        )

    except Exception as e:
        logger.error(f"Error in batch crawling: {str(e)}")
        return jsonify({"error": "Failed to perform batch crawling"}), 500


@crawler_bp.route("/crawl/all", methods=["POST"])
@require_auth
@strict_rate_limit(max_requests=2, window_seconds=3600)  # 2 full crawls per hour
def crawl_all():
    """
    Trigger crawling for all companies in the database

    Body parameters:
    - crawlers: List of crawler names to use (optional)
    - limit: Maximum number of companies to crawl (optional, max 100)
    """
    try:
        data = request.get_json() or {}

        crawler_names = data.get("crawlers")
        limit = data.get("limit")

        # Validate inputs
        if crawler_names and not isinstance(crawler_names, list):
            return jsonify({"error": "crawlers must be a list"}), 400

        if limit and (not isinstance(limit, int) or limit < 1 or limit > 100):
            return jsonify({"error": "limit must be an integer between 1 and 100"}), 400

        # Trigger crawling for all companies
        summary = crawler_manager.crawl_all_companies(limit, crawler_names)

        if "error" in summary:
            return jsonify(summary), 500

        return jsonify({"message": "Full crawl completed", **summary})

    except Exception as e:
        logger.error(f"Error in crawl all: {str(e)}")
        return jsonify({"error": "Failed to crawl all companies"}), 500


@crawler_bp.route("/crawlers/status", methods=["GET"])
@optional_auth
@api_rate_limit()
def get_crawler_status():
    """Get status and information about available crawlers"""
    try:
        status = crawler_manager.get_crawler_status()

        return jsonify(
            {
                "crawlers": status,
                "total_crawlers": len(status),
                "available_signal_types": list(
                    set(crawler_info["signal_type"] for crawler_info in status.values())
                ),
            }
        )

    except Exception as e:
        logger.error(f"Error getting crawler status: {str(e)}")
        return jsonify({"error": "Failed to get crawler status"}), 500


@crawler_bp.route("/crawlers/test", methods=["POST"])
@require_auth
@strict_rate_limit(max_requests=10, window_seconds=3600)  # 10 tests per hour
def test_crawler():
    """
    Test a specific crawler with sample data

    Body parameters:
    - crawler_name: Name of the crawler to test
    - company_name: Company name for testing
    - domain: Company domain for testing (optional)
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body required"}), 400

        crawler_name = data.get("crawler_name")
        company_name = data.get("company_name")
        domain = data.get("domain")

        if not crawler_name or not company_name:
            return jsonify({"error": "crawler_name and company_name are required"}), 400

        # Check if crawler exists
        if crawler_name not in crawler_manager.crawlers:
            available_crawlers = list(crawler_manager.crawlers.keys())
            return (
                jsonify(
                    {
                        "error": f"Crawler {crawler_name} not found",
                        "available_crawlers": available_crawlers,
                    }
                ),
                404,
            )

        # Get the crawler
        crawler = crawler_manager.crawlers[crawler_name]

        # Test the crawler
        results = crawler.crawl(company_name, domain)

        return jsonify(
            {
                "message": f"Crawler {crawler_name} test completed",
                "crawler_name": crawler_name,
                "signal_type": crawler.get_signal_type(),
                "test_company": company_name,
                "test_domain": domain,
                "results_count": len(results),
                "sample_results": [
                    {
                        "title": result.title,
                        "source": result.source,
                        "signal_type": result.signal_type,
                        "importance_score": result.importance_score,
                        "signal_date": (
                            result.signal_date.isoformat()
                            if result.signal_date
                            else None
                        ),
                    }
                    for result in results[:3]  # Show first 3 results
                ],
            }
        )

    except Exception as e:
        logger.error(f"Error testing crawler: {str(e)}")
        return jsonify({"error": "Failed to test crawler"}), 500
