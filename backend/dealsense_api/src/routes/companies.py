from flask import Blueprint, request, jsonify
from sqlalchemy import desc, asc, and_, or_
from src.models.user import db
from src.models.company import Company, CompanySignal, InvestmentMemo
from src.ai_engine.scoring import DealScoringEngine, InvestmentMemoGenerator
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

companies_bp = Blueprint("companies", __name__)

# Initialize AI engines
scoring_engine = DealScoringEngine()
memo_generator = InvestmentMemoGenerator()


@companies_bp.route("/companies", methods=["GET"])
def get_companies():
    """
    Get companies with filtering, sorting, and pagination.

    Query parameters:
    - page: Page number (default: 1)
    - per_page: Items per page (default: 20, max: 100)
    - industry: Filter by industry
    - sector: Filter by sector
    - region: Filter by region
    - funding_stage: Filter by funding stage
    - min_score: Minimum overall score
    - max_score: Maximum overall score
    - sort_by: Sort field (name, overall_score, deal_readiness_score, etc.)
    - sort_order: asc or desc (default: desc)
    - search: Search in company name
    """
    try:
        # Get query parameters
        page = request.args.get("page", 1, type=int)
        per_page = min(request.args.get("per_page", 20, type=int), 100)
        industry = request.args.get("industry")
        sector = request.args.get("sector")
        region = request.args.get("region")
        funding_stage = request.args.get("funding_stage")
        min_score = request.args.get("min_score", type=float)
        max_score = request.args.get("max_score", type=float)
        sort_by = request.args.get("sort_by", "overall_score")
        sort_order = request.args.get("sort_order", "desc")
        search = request.args.get("search")

        # Build query
        query = Company.query

        # Apply filters
        if industry:
            query = query.filter(Company.industry.ilike(f"%{industry}%"))
        if sector:
            query = query.filter(Company.sector.ilike(f"%{sector}%"))
        if region:
            query = query.filter(Company.region.ilike(f"%{region}%"))
        if funding_stage:
            query = query.filter(Company.funding_stage.ilike(f"%{funding_stage}%"))
        if min_score is not None:
            query = query.filter(Company.overall_score >= min_score)
        if max_score is not None:
            query = query.filter(Company.overall_score <= max_score)
        if search:
            query = query.filter(Company.name.ilike(f"%{search}%"))

        # Apply sorting
        if hasattr(Company, sort_by):
            sort_column = getattr(Company, sort_by)
            if sort_order.lower() == "asc":
                query = query.order_by(asc(sort_column))
            else:
                query = query.order_by(desc(sort_column))

        # Execute query with pagination
        companies = query.paginate(page=page, per_page=per_page, error_out=False)

        return jsonify(
            {
                "companies": [company.to_dict() for company in companies.items],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": companies.total,
                    "pages": companies.pages,
                    "has_next": companies.has_next,
                    "has_prev": companies.has_prev,
                },
            }
        )

    except Exception as e:
        logger.error(f"Error fetching companies: {str(e)}")
        return jsonify({"error": "Failed to fetch companies"}), 500


@companies_bp.route("/companies/<int:company_id>", methods=["GET"])
def get_company(company_id):
    """Get detailed information about a specific company."""
    try:
        company = Company.query.get_or_404(company_id)

        # Get related signals and memos
        signals = (
            CompanySignal.query.filter_by(company_id=company_id)
            .order_by(desc(CompanySignal.signal_date))
            .limit(50)
            .all()
        )
        memos = (
            InvestmentMemo.query.filter_by(company_id=company_id)
            .order_by(desc(InvestmentMemo.generated_at))
            .all()
        )

        return jsonify(
            {
                "company": company.to_dict(),
                "signals": [signal.to_dict() for signal in signals],
                "memos": [memo.to_dict() for memo in memos],
            }
        )

    except Exception as e:
        logger.error(f"Error fetching company {company_id}: {str(e)}")
        return jsonify({"error": "Failed to fetch company"}), 500


@companies_bp.route("/companies", methods=["POST"])
def create_company():
    """Create a new company."""
    try:
        data = request.get_json()

        if not data or not data.get("name"):
            return jsonify({"error": "Company name is required"}), 400

        # Check if company already exists
        existing_company = Company.query.filter_by(name=data["name"]).first()
        if existing_company:
            return jsonify({"error": "Company already exists"}), 409

        # Create new company
        company = Company(
            name=data["name"],
            domain=data.get("domain"),
            industry=data.get("industry"),
            sector=data.get("sector"),
            region=data.get("region"),
            country=data.get("country"),
            founded_year=data.get("founded_year"),
            employee_count=data.get("employee_count"),
            funding_stage=data.get("funding_stage"),
            total_funding=data.get("total_funding"),
            valuation=data.get("valuation"),
        )

        db.session.add(company)
        db.session.commit()

        return jsonify(company.to_dict()), 201

    except Exception as e:
        logger.error(f"Error creating company: {str(e)}")
        db.session.rollback()
        return jsonify({"error": "Failed to create company"}), 500


@companies_bp.route("/companies/<int:company_id>/score", methods=["POST"])
def score_company(company_id):
    """Generate AI scores for a company."""
    try:
        company = Company.query.get_or_404(company_id)

        # Get company signals
        signals = CompanySignal.query.filter_by(company_id=company_id).all()

        # Generate scores
        company_data = company.to_dict()
        signal_data = [signal.to_dict() for signal in signals]

        scores = scoring_engine.score_company(company_data, signal_data)

        # Update company with new scores
        company.deal_readiness_score = scores["deal_readiness_score"]
        company.acquisition_likelihood = scores["acquisition_likelihood"]
        company.growth_trajectory_score = scores["growth_trajectory_score"]
        company.exit_timing_score = scores["exit_timing_score"]
        company.risk_score = scores["risk_score"]
        company.overall_score = scores["overall_score"]
        company.updated_at = datetime.utcnow()

        db.session.commit()

        return jsonify(
            {
                "company_id": company_id,
                "scores": scores,
                "updated_at": company.updated_at.isoformat(),
            }
        )

    except Exception as e:
        logger.error(f"Error scoring company {company_id}: {str(e)}")
        db.session.rollback()
        return jsonify({"error": "Failed to score company"}), 500


@companies_bp.route("/companies/<int:company_id>/memo", methods=["POST"])
def generate_investment_memo(company_id):
    """Generate an investment memo for a company."""
    try:
        company = Company.query.get_or_404(company_id)

        # Get company signals and scores
        signals = CompanySignal.query.filter_by(company_id=company_id).all()

        # Ensure company has scores
        if company.overall_score is None:
            return (
                jsonify({"error": "Company must be scored before generating memo"}),
                400,
            )

        # Prepare data for memo generation
        company_data = company.to_dict()
        signal_data = [signal.to_dict() for signal in signals]
        scores = {
            "deal_readiness_score": company.deal_readiness_score,
            "acquisition_likelihood": company.acquisition_likelihood,
            "growth_trajectory_score": company.growth_trajectory_score,
            "exit_timing_score": company.exit_timing_score,
            "risk_score": company.risk_score,
            "overall_score": company.overall_score,
        }

        # Generate memo
        memo_data = memo_generator.generate_memo(company_data, signal_data, scores)

        # Save memo to database
        memo = InvestmentMemo(
            company_id=company_id,
            title=memo_data["title"],
            executive_summary=memo_data["executive_summary"],
            investment_thesis=memo_data["investment_thesis"],
            market_analysis=memo_data["market_analysis"],
            competitive_landscape=memo_data["competitive_landscape"],
            financial_highlights=memo_data["financial_highlights"],
            risks_and_mitigants=memo_data["risks_and_mitigants"],
            valuation_analysis=memo_data["valuation_analysis"],
            recommendation=memo_data["recommendation"],
            confidence_level=memo_data["confidence_level"],
        )

        db.session.add(memo)
        db.session.commit()

        return jsonify(memo.to_dict()), 201

    except Exception as e:
        logger.error(f"Error generating memo for company {company_id}: {str(e)}")
        db.session.rollback()
        return jsonify({"error": "Failed to generate investment memo"}), 500


@companies_bp.route("/companies/<int:company_id>/signals", methods=["GET"])
def get_company_signals(company_id):
    """Get signals for a specific company."""
    try:
        # Verify company exists
        company = Company.query.get_or_404(company_id)

        # Get query parameters
        signal_type = request.args.get("signal_type")
        limit = min(request.args.get("limit", 100, type=int), 500)

        # Build query
        query = CompanySignal.query.filter_by(company_id=company_id)

        if signal_type:
            query = query.filter(CompanySignal.signal_type == signal_type)

        signals = query.order_by(desc(CompanySignal.signal_date)).limit(limit).all()

        return jsonify(
            {
                "company_id": company_id,
                "signals": [signal.to_dict() for signal in signals],
                "count": len(signals),
            }
        )

    except Exception as e:
        logger.error(f"Error fetching signals for company {company_id}: {str(e)}")
        return jsonify({"error": "Failed to fetch company signals"}), 500


@companies_bp.route("/companies/<int:company_id>/signals", methods=["POST"])
def add_company_signal(company_id):
    """Add a new signal for a company."""
    try:
        # Verify company exists
        company = Company.query.get_or_404(company_id)

        data = request.get_json()

        if not data or not data.get("signal_type"):
            return jsonify({"error": "Signal type is required"}), 400

        # Create new signal
        signal = CompanySignal(
            company_id=company_id,
            signal_type=data["signal_type"],
            source=data.get("source", ""),
            title=data.get("title"),
            content=data.get("content"),
            sentiment_score=data.get("sentiment_score"),
            importance_score=data.get("importance_score"),
            signal_date=(
                datetime.fromisoformat(data["signal_date"])
                if data.get("signal_date")
                else datetime.utcnow()
            ),
        )

        db.session.add(signal)
        db.session.commit()

        return jsonify(signal.to_dict()), 201

    except Exception as e:
        logger.error(f"Error adding signal for company {company_id}: {str(e)}")
        db.session.rollback()
        return jsonify({"error": "Failed to add company signal"}), 500


@companies_bp.route("/analytics/dashboard", methods=["GET"])
def get_dashboard_analytics():
    """Get analytics data for the dashboard."""
    try:
        # Get basic counts
        total_companies = Company.query.count()
        scored_companies = Company.query.filter(
            Company.overall_score.isnot(None)
        ).count()
        high_potential_companies = Company.query.filter(
            Company.overall_score >= 0.7
        ).count()

        # Get industry distribution
        industry_stats = (
            db.session.query(
                Company.industry,
                db.func.count(Company.id).label("count"),
                db.func.avg(Company.overall_score).label("avg_score"),
            )
            .filter(Company.industry.isnot(None))
            .group_by(Company.industry)
            .all()
        )

        # Get funding stage distribution
        funding_stage_stats = (
            db.session.query(
                Company.funding_stage,
                db.func.count(Company.id).label("count"),
                db.func.avg(Company.overall_score).label("avg_score"),
            )
            .filter(Company.funding_stage.isnot(None))
            .group_by(Company.funding_stage)
            .all()
        )

        # Get top companies by score
        top_companies = (
            Company.query.filter(Company.overall_score.isnot(None))
            .order_by(desc(Company.overall_score))
            .limit(10)
            .all()
        )

        return jsonify(
            {
                "summary": {
                    "total_companies": total_companies,
                    "scored_companies": scored_companies,
                    "high_potential_companies": high_potential_companies,
                    "scoring_coverage": (
                        round(scored_companies / total_companies * 100, 1)
                        if total_companies > 0
                        else 0
                    ),
                },
                "industry_distribution": [
                    {
                        "industry": stat.industry,
                        "count": stat.count,
                        "avg_score": round(float(stat.avg_score or 0), 3),
                    }
                    for stat in industry_stats
                ],
                "funding_stage_distribution": [
                    {
                        "funding_stage": stat.funding_stage,
                        "count": stat.count,
                        "avg_score": round(float(stat.avg_score or 0), 3),
                    }
                    for stat in funding_stage_stats
                ],
                "top_companies": [company.to_dict() for company in top_companies],
            }
        )

    except Exception as e:
        logger.error(f"Error fetching dashboard analytics: {str(e)}")
        return jsonify({"error": "Failed to fetch analytics"}), 500
