import re
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import openai

logger = logging.getLogger(__name__)


@dataclass
class SentimentResult:
    """Result of sentiment analysis"""

    score: float  # -1 (negative) to 1 (positive)
    confidence: float  # 0 to 1
    label: str  # 'positive', 'negative', 'neutral'
    reasoning: Optional[str] = None


class SentimentAnalyzer:
    """Sentiment analysis for company signals and news"""

    def __init__(self):
        self.client = openai.OpenAI()

        # Predefined word lists for basic sentiment analysis
        self.positive_words = {
            "growth",
            "expansion",
            "success",
            "profit",
            "revenue",
            "increase",
            "partnership",
            "collaboration",
            "innovation",
            "breakthrough",
            "achievement",
            "award",
            "recognition",
            "milestone",
            "launch",
            "release",
            "funding",
            "investment",
            "acquisition",
            "merger",
            "excellent",
            "outstanding",
            "strong",
            "robust",
            "healthy",
            "positive",
            "optimistic",
            "confident",
        }

        self.negative_words = {
            "loss",
            "decline",
            "decrease",
            "bankruptcy",
            "lawsuit",
            "scandal",
            "controversy",
            "crisis",
            "problem",
            "issue",
            "challenge",
            "difficulty",
            "failure",
            "setback",
            "layoff",
            "restructuring",
            "downsizing",
            "closure",
            "shutdown",
            "investigation",
            "fraud",
            "breach",
            "hack",
            "weak",
            "poor",
            "disappointing",
            "concerning",
            "negative",
            "pessimistic",
        }

        # Financial context words that modify sentiment
        self.financial_positive = {
            "profit",
            "revenue",
            "earnings",
            "growth",
            "margin",
            "return",
            "investment",
            "funding",
            "valuation",
            "ipo",
            "acquisition",
        }

        self.financial_negative = {
            "loss",
            "debt",
            "bankruptcy",
            "default",
            "writedown",
            "impairment",
            "restructuring",
            "liquidation",
            "insolvency",
        }

    def analyze_sentiment(
        self, text: str, title: str = "", use_ai: bool = True
    ) -> SentimentResult:
        """
        Analyze sentiment of text content

        Args:
            text: Main text content to analyze
            title: Optional title for additional context
            use_ai: Whether to use AI for analysis (fallback to rule-based)

        Returns:
            SentimentResult with score, confidence, and label
        """
        if use_ai:
            try:
                return self._ai_sentiment_analysis(text, title)
            except Exception as e:
                logger.warning(
                    f"AI sentiment analysis failed, falling back to rule-based: {str(e)}"
                )

        return self._rule_based_sentiment_analysis(text, title)

    def _ai_sentiment_analysis(self, text: str, title: str = "") -> SentimentResult:
        """Use OpenAI for sentiment analysis"""
        combined_text = f"{title} {text}".strip()

        # Limit text length for API
        if len(combined_text) > 2000:
            combined_text = combined_text[:2000]

        prompt = f"""
        Analyze the sentiment of the following business/financial text about a company.
        
        Text: "{combined_text}"
        
        Provide:
        1. Sentiment score from -1 (very negative) to 1 (very positive)
        2. Confidence level from 0 to 1
        3. Label: positive, negative, or neutral
        4. Brief reasoning (1-2 sentences)
        
        Focus on business implications, financial impact, and company prospects.
        
        Respond in JSON format:
        {{"score": 0.0, "confidence": 0.0, "label": "neutral", "reasoning": "explanation"}}
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.3,
            )

            result_text = response.choices[0].message.content.strip()

            # Parse JSON response
            import json

            result_data = json.loads(result_text)

            return SentimentResult(
                score=float(result_data.get("score", 0.0)),
                confidence=float(result_data.get("confidence", 0.5)),
                label=result_data.get("label", "neutral"),
                reasoning=result_data.get("reasoning", ""),
            )

        except Exception as e:
            logger.error(f"Error in AI sentiment analysis: {str(e)}")
            raise

    def _rule_based_sentiment_analysis(
        self, text: str, title: str = ""
    ) -> SentimentResult:
        """Rule-based sentiment analysis as fallback"""
        combined_text = f"{title} {text}".lower()
        words = re.findall(r"\b\w+\b", combined_text)

        if not words:
            return SentimentResult(score=0.0, confidence=0.0, label="neutral")

        # Count positive and negative words
        positive_count = sum(1 for word in words if word in self.positive_words)
        negative_count = sum(1 for word in words if word in self.negative_words)

        # Weight financial terms more heavily
        financial_positive_count = sum(
            1 for word in words if word in self.financial_positive
        )
        financial_negative_count = sum(
            1 for word in words if word in self.financial_negative
        )

        # Calculate weighted scores
        total_positive = positive_count + (financial_positive_count * 1.5)
        total_negative = negative_count + (financial_negative_count * 1.5)

        # Calculate sentiment score
        total_sentiment_words = total_positive + total_negative

        if total_sentiment_words == 0:
            score = 0.0
            confidence = 0.3
            label = "neutral"
        else:
            # Normalize score to -1 to 1 range
            raw_score = (total_positive - total_negative) / total_sentiment_words
            score = max(-1.0, min(1.0, raw_score))

            # Confidence based on number of sentiment indicators
            confidence = min(0.9, 0.3 + (total_sentiment_words / len(words)) * 2)

            # Determine label
            if score > 0.1:
                label = "positive"
            elif score < -0.1:
                label = "negative"
            else:
                label = "neutral"

        return SentimentResult(
            score=round(score, 3),
            confidence=round(confidence, 3),
            label=label,
            reasoning=f"Rule-based analysis: {int(total_positive)} positive, {int(total_negative)} negative indicators",
        )

    def analyze_batch(self, texts: List[Tuple[str, str]]) -> List[SentimentResult]:
        """
        Analyze sentiment for multiple texts

        Args:
            texts: List of (text, title) tuples

        Returns:
            List of SentimentResult objects
        """
        results = []

        for text, title in texts:
            try:
                result = self.analyze_sentiment(text, title)
                results.append(result)
            except Exception as e:
                logger.error(f"Error analyzing sentiment for text: {str(e)}")
                # Add default neutral result
                results.append(
                    SentimentResult(
                        score=0.0,
                        confidence=0.0,
                        label="neutral",
                        reasoning="Analysis failed",
                    )
                )

        return results

    def get_sentiment_summary(self, results: List[SentimentResult]) -> Dict[str, any]:
        """
        Get summary statistics for a batch of sentiment results

        Args:
            results: List of SentimentResult objects

        Returns:
            Dictionary with summary statistics
        """
        if not results:
            return {
                "average_score": 0.0,
                "average_confidence": 0.0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "total_count": 0,
            }

        scores = [r.score for r in results]
        confidences = [r.confidence for r in results]
        labels = [r.label for r in results]

        return {
            "average_score": round(sum(scores) / len(scores), 3),
            "average_confidence": round(sum(confidences) / len(confidences), 3),
            "positive_count": labels.count("positive"),
            "negative_count": labels.count("negative"),
            "neutral_count": labels.count("neutral"),
            "total_count": len(results),
            "sentiment_distribution": {
                "positive": round(labels.count("positive") / len(labels) * 100, 1),
                "negative": round(labels.count("negative") / len(labels) * 100, 1),
                "neutral": round(labels.count("neutral") / len(labels) * 100, 1),
            },
        }
