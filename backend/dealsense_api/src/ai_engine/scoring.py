import numpy as np
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import openai
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DealScoringEngine:
    """
    AI-powered scoring engine for evaluating private companies on deal readiness,
    acquisition likelihood, growth trajectory, and exit timing.
    """

    def __init__(self):
        self.weights = {
            "deal_readiness": 0.25,
            "acquisition_likelihood": 0.25,
            "growth_trajectory": 0.25,
            "exit_timing": 0.15,
            "risk_adjustment": 0.10,
        }

    def score_company(
        self, company_data: Dict, signals: List[Dict]
    ) -> Dict[str, float]:
        """
        Main scoring function that evaluates a company across multiple dimensions.

        Args:
            company_data: Dictionary containing company information
            signals: List of company signals (news, hiring, funding, etc.)

        Returns:
            Dictionary with individual scores and overall score
        """
        try:
            # Calculate individual scores
            deal_readiness = self._calculate_deal_readiness_score(company_data, signals)
            acquisition_likelihood = self._calculate_acquisition_likelihood(
                company_data, signals
            )
            growth_trajectory = self._calculate_growth_trajectory(company_data, signals)
            exit_timing = self._calculate_exit_timing_score(company_data, signals)
            risk_score = self._calculate_risk_score(company_data, signals)

            # Calculate overall weighted score
            overall_score = (
                deal_readiness * self.weights["deal_readiness"]
                + acquisition_likelihood * self.weights["acquisition_likelihood"]
                + growth_trajectory * self.weights["growth_trajectory"]
                + exit_timing * self.weights["exit_timing"]
                - risk_score * self.weights["risk_adjustment"]
            )

            # Ensure score is between 0 and 1
            overall_score = max(0, min(1, overall_score))

            return {
                "deal_readiness_score": round(deal_readiness, 3),
                "acquisition_likelihood": round(acquisition_likelihood, 3),
                "growth_trajectory_score": round(growth_trajectory, 3),
                "exit_timing_score": round(exit_timing, 3),
                "risk_score": round(risk_score, 3),
                "overall_score": round(overall_score, 3),
            }

        except Exception as e:
            logger.error(f"Error scoring company: {str(e)}")
            return self._default_scores()

    def _calculate_deal_readiness_score(
        self, company_data: Dict, signals: List[Dict]
    ) -> float:
        """Calculate how ready a company is for a deal (acquisition, funding, etc.)"""
        score = 0.5  # Base score

        # Funding stage indicators
        funding_stage = company_data.get("funding_stage", "").lower()
        if funding_stage in ["series c", "series d", "late stage"]:
            score += 0.2
        elif funding_stage in ["series b"]:
            score += 0.1
        elif funding_stage in ["pre-ipo", "growth"]:
            score += 0.3

        # Recent funding activity
        last_funding = company_data.get("last_funding_date")
        if last_funding:
            try:
                funding_date = datetime.fromisoformat(
                    last_funding.replace("Z", "+00:00")
                )
                days_since_funding = (
                    datetime.now() - funding_date.replace(tzinfo=None)
                ).days
                if 180 <= days_since_funding <= 730:  # 6 months to 2 years
                    score += 0.15
            except:
                pass

        # Signal analysis
        hiring_signals = [s for s in signals if s.get("signal_type") == "hiring"]
        if len(hiring_signals) > 5:  # Active hiring
            score += 0.1

        # Executive changes (potential indicator)
        exec_signals = [
            s
            for s in signals
            if "ceo" in s.get("title", "").lower()
            or "cfo" in s.get("title", "").lower()
        ]
        if exec_signals:
            score += 0.05

        return min(1.0, score)

    def _calculate_acquisition_likelihood(
        self, company_data: Dict, signals: List[Dict]
    ) -> float:
        """Calculate likelihood of being acquired"""
        score = 0.4  # Base score

        # Industry factors
        industry = company_data.get("industry", "").lower()
        high_acquisition_industries = [
            "fintech",
            "healthtech",
            "saas",
            "cybersecurity",
            "ai",
            "machine learning",
        ]
        if any(ind in industry for ind in high_acquisition_industries):
            score += 0.2

        # Company size (employee count)
        employee_count = company_data.get("employee_count", 0)
        if 50 <= employee_count <= 500:  # Sweet spot for acquisitions
            score += 0.15
        elif 500 < employee_count <= 1000:
            score += 0.1

        # Valuation range
        valuation = company_data.get("valuation", 0)
        if valuation and 10_000_000 <= valuation <= 1_000_000_000:  # $10M to $1B
            score += 0.1

        # Strategic signals
        partnership_signals = [
            s
            for s in signals
            if "partnership" in s.get("title", "").lower()
            or "collaboration" in s.get("title", "").lower()
        ]
        if partnership_signals:
            score += 0.05

        # Patent activity
        patent_signals = [s for s in signals if s.get("signal_type") == "patent"]
        if len(patent_signals) > 2:
            score += 0.1

        return min(1.0, score)

    def _calculate_growth_trajectory(
        self, company_data: Dict, signals: List[Dict]
    ) -> float:
        """Calculate growth trajectory score"""
        score = 0.3  # Base score

        # Funding growth
        total_funding = company_data.get("total_funding", 0)
        if total_funding > 50_000_000:  # $50M+
            score += 0.2
        elif total_funding > 10_000_000:  # $10M+
            score += 0.1

        # Employee growth signals
        hiring_signals = [s for s in signals if s.get("signal_type") == "hiring"]
        recent_hiring = len([s for s in hiring_signals if self._is_recent_signal(s)])
        if recent_hiring > 10:
            score += 0.2
        elif recent_hiring > 5:
            score += 0.1

        # Positive news sentiment
        news_signals = [s for s in signals if s.get("signal_type") == "news"]
        positive_news = [s for s in news_signals if s.get("sentiment_score", 0) > 0.3]
        if len(positive_news) > len(news_signals) * 0.6:  # 60%+ positive
            score += 0.15

        # Product launches or expansions
        product_signals = [
            s
            for s in signals
            if "launch" in s.get("title", "").lower()
            or "expansion" in s.get("title", "").lower()
        ]
        if product_signals:
            score += 0.1

        # Revenue indicators (if available in signals)
        revenue_signals = [
            s
            for s in signals
            if "revenue" in s.get("content", "").lower()
            or "sales" in s.get("content", "").lower()
        ]
        if revenue_signals:
            score += 0.05

        return min(1.0, score)

    def _calculate_exit_timing_score(
        self, company_data: Dict, signals: List[Dict]
    ) -> float:
        """Calculate optimal exit timing score"""
        score = 0.4  # Base score

        # Company age
        founded_year = company_data.get("founded_year")
        if founded_year:
            company_age = datetime.now().year - founded_year
            if 5 <= company_age <= 12:  # Optimal exit window
                score += 0.2
            elif 3 <= company_age <= 15:
                score += 0.1

        # Market timing signals
        market_signals = [
            s for s in signals if "market" in s.get("content", "").lower()
        ]
        positive_market_signals = [
            s for s in market_signals if s.get("sentiment_score", 0) > 0.2
        ]
        if positive_market_signals:
            score += 0.1

        # Competitive pressure
        competition_signals = [
            s
            for s in signals
            if "competitor" in s.get("content", "").lower()
            or "competition" in s.get("content", "").lower()
        ]
        if len(competition_signals) > 3:
            score += 0.15  # High competition can drive exits

        # IPO readiness indicators
        ipo_signals = [
            s
            for s in signals
            if "ipo" in s.get("title", "").lower()
            or "public" in s.get("title", "").lower()
        ]
        if ipo_signals:
            score += 0.15

        return min(1.0, score)

    def _calculate_risk_score(self, company_data: Dict, signals: List[Dict]) -> float:
        """Calculate risk score (higher = more risky)"""
        risk_score = 0.2  # Base risk

        # Negative news sentiment
        news_signals = [s for s in signals if s.get("signal_type") == "news"]
        negative_news = [s for s in news_signals if s.get("sentiment_score", 0) < -0.2]
        if len(negative_news) > len(news_signals) * 0.3:  # 30%+ negative
            risk_score += 0.3

        # Leadership changes
        leadership_signals = [
            s
            for s in signals
            if any(
                title in s.get("title", "").lower()
                for title in ["ceo", "cto", "cfo", "founder"]
            )
        ]
        if len(leadership_signals) > 2:
            risk_score += 0.2

        # Funding gaps
        last_funding = company_data.get("last_funding_date")
        if last_funding:
            try:
                funding_date = datetime.fromisoformat(
                    last_funding.replace("Z", "+00:00")
                )
                days_since_funding = (
                    datetime.now() - funding_date.replace(tzinfo=None)
                ).days
                if days_since_funding > 1095:  # 3+ years
                    risk_score += 0.2
            except:
                pass

        # Industry risk factors
        industry = company_data.get("industry", "").lower()
        high_risk_industries = ["crypto", "cannabis", "gambling"]
        if any(ind in industry for ind in high_risk_industries):
            risk_score += 0.1

        return min(1.0, risk_score)

    def _is_recent_signal(self, signal: Dict, days: int = 90) -> bool:
        """Check if a signal is recent (within specified days)"""
        signal_date = signal.get("signal_date")
        if not signal_date:
            return False

        try:
            date = datetime.fromisoformat(signal_date.replace("Z", "+00:00"))
            return (datetime.now() - date.replace(tzinfo=None)).days <= days
        except:
            return False

    def _default_scores(self) -> Dict[str, float]:
        """Return default scores in case of error"""
        return {
            "deal_readiness_score": 0.5,
            "acquisition_likelihood": 0.5,
            "growth_trajectory_score": 0.5,
            "exit_timing_score": 0.5,
            "risk_score": 0.5,
            "overall_score": 0.5,
        }


class InvestmentMemoGenerator:
    """
    AI-powered investment memo generator using OpenAI GPT models.
    """

    def __init__(self):
        self.client = openai.OpenAI()

    def generate_memo(
        self, company_data: Dict, signals: List[Dict], scores: Dict[str, float]
    ) -> Dict[str, str]:
        """
        Generate a comprehensive investment memo for a company.

        Args:
            company_data: Company information
            signals: List of company signals
            scores: AI-generated scores

        Returns:
            Dictionary containing memo sections
        """
        try:
            # Prepare context for AI
            context = self._prepare_context(company_data, signals, scores)

            # Generate memo sections
            memo = {}
            memo["title"] = (
                f"Investment Analysis: {company_data.get('name', 'Unknown Company')}"
            )
            memo["executive_summary"] = self._generate_executive_summary(context)
            memo["investment_thesis"] = self._generate_investment_thesis(context)
            memo["market_analysis"] = self._generate_market_analysis(context)
            memo["competitive_landscape"] = self._generate_competitive_analysis(context)
            memo["financial_highlights"] = self._generate_financial_highlights(context)
            memo["risks_and_mitigants"] = self._generate_risk_analysis(context)
            memo["valuation_analysis"] = self._generate_valuation_analysis(context)
            memo["recommendation"] = self._generate_recommendation(context, scores)
            memo["confidence_level"] = self._calculate_confidence_level(scores)

            return memo

        except Exception as e:
            logger.error(f"Error generating investment memo: {str(e)}")
            return self._default_memo(company_data)

    def _prepare_context(
        self, company_data: Dict, signals: List[Dict], scores: Dict[str, float]
    ) -> str:
        """Prepare context string for AI model"""
        context = f"""
        Company: {company_data.get('name', 'N/A')}
        Industry: {company_data.get('industry', 'N/A')}
        Founded: {company_data.get('founded_year', 'N/A')}
        Employees: {company_data.get('employee_count', 'N/A')}
        Funding Stage: {company_data.get('funding_stage', 'N/A')}
        Total Funding: ${company_data.get('total_funding', 0):,.0f}
        Valuation: ${company_data.get('valuation', 0):,.0f}
        
        AI Scores:
        - Deal Readiness: {scores.get('deal_readiness_score', 0):.2f}
        - Acquisition Likelihood: {scores.get('acquisition_likelihood', 0):.2f}
        - Growth Trajectory: {scores.get('growth_trajectory_score', 0):.2f}
        - Exit Timing: {scores.get('exit_timing_score', 0):.2f}
        - Risk Score: {scores.get('risk_score', 0):.2f}
        - Overall Score: {scores.get('overall_score', 0):.2f}
        
        Recent Signals:
        """

        # Add recent signals
        recent_signals = sorted(
            signals, key=lambda x: x.get("signal_date", ""), reverse=True
        )[:10]
        for signal in recent_signals:
            context += (
                f"- [{signal.get('signal_type', 'N/A')}] {signal.get('title', 'N/A')}\n"
            )

        return context

    def _generate_executive_summary(self, context: str) -> str:
        """Generate executive summary using AI"""
        prompt = f"""
        Based on the following company information, generate a concise executive summary for an investment memo:
        
        {context}
        
        The summary should be 2-3 paragraphs highlighting key investment highlights, company positioning, and overall assessment.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Executive summary generation unavailable. Please review company data manually."

    def _generate_investment_thesis(self, context: str) -> str:
        """Generate investment thesis using AI"""
        prompt = f"""
        Based on the following company information, generate an investment thesis:
        
        {context}
        
        Focus on why this company represents a compelling investment opportunity, key value drivers, and strategic rationale.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Investment thesis generation unavailable. Please review company fundamentals manually."

    def _generate_market_analysis(self, context: str) -> str:
        """Generate market analysis using AI"""
        prompt = f"""
        Based on the following company information, provide a market analysis:
        
        {context}
        
        Include market size, growth trends, and the company's position within the market.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=350,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Market analysis generation unavailable. Please conduct market research manually."

    def _generate_competitive_analysis(self, context: str) -> str:
        """Generate competitive landscape analysis using AI"""
        prompt = f"""
        Based on the following company information, analyze the competitive landscape:
        
        {context}
        
        Discuss key competitors, competitive advantages, and market positioning.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=350,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Competitive analysis generation unavailable. Please research competitors manually."

    def _generate_financial_highlights(self, context: str) -> str:
        """Generate financial highlights using AI"""
        prompt = f"""
        Based on the following company information, summarize key financial highlights:
        
        {context}
        
        Focus on funding history, valuation trends, and financial performance indicators.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Financial highlights generation unavailable. Please review financial data manually."

    def _generate_risk_analysis(self, context: str) -> str:
        """Generate risk analysis using AI"""
        prompt = f"""
        Based on the following company information, identify key risks and potential mitigants:
        
        {context}
        
        Include market risks, execution risks, competitive risks, and suggested mitigation strategies.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Risk analysis generation unavailable. Please conduct risk assessment manually."

    def _generate_valuation_analysis(self, context: str) -> str:
        """Generate valuation analysis using AI"""
        prompt = f"""
        Based on the following company information, provide a valuation analysis:
        
        {context}
        
        Discuss valuation methodology, comparables, and fair value assessment.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=350,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except:
            return "Valuation analysis generation unavailable. Please conduct valuation assessment manually."

    def _generate_recommendation(self, context: str, scores: Dict[str, float]) -> str:
        """Generate investment recommendation"""
        overall_score = scores.get("overall_score", 0.5)

        if overall_score >= 0.75:
            return "BUY"
        elif overall_score >= 0.6:
            return "HOLD"
        else:
            return "PASS"

    def _calculate_confidence_level(self, scores: Dict[str, float]) -> float:
        """Calculate confidence level based on score consistency"""
        score_values = [v for k, v in scores.items() if k != "overall_score"]
        if not score_values:
            return 0.5

        # Calculate variance - lower variance = higher confidence
        mean_score = np.mean(score_values)
        variance = np.var(score_values)

        # Convert variance to confidence (inverse relationship)
        confidence = max(0.3, min(0.95, 1 - variance))
        return round(confidence, 3)

    def _default_memo(self, company_data: Dict) -> Dict[str, str]:
        """Return default memo in case of error"""
        company_name = company_data.get("name", "Unknown Company")
        return {
            "title": f"Investment Analysis: {company_name}",
            "executive_summary": f"Investment memo for {company_name} is currently being processed. Please check back later for detailed analysis.",
            "investment_thesis": "Investment thesis generation is in progress.",
            "market_analysis": "Market analysis is being compiled.",
            "competitive_landscape": "Competitive analysis is being prepared.",
            "financial_highlights": "Financial highlights are being reviewed.",
            "risks_and_mitigants": "Risk assessment is being conducted.",
            "valuation_analysis": "Valuation analysis is being performed.",
            "recommendation": "HOLD",
            "confidence_level": 0.5,
        }
