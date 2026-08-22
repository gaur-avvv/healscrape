import os
import json
import logging
from typing import Optional
from app.core.social.models import SentimentResult

logger = logging.getLogger("healscrape.social.sentiment")


class SentimentAnalyzer:
    def __init__(self):
        self._backend = os.environ.get("LLM_BACKEND", "gemini").lower()
        self._gemini_available = False

        if self._backend == "gemini":
            try:
                import google.generativeai as genai
                if os.environ.get("GEMINI_API_KEY"):
                    genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
                    self._gemini_available = True
            except ImportError:
                pass

    async def analyze(self, text: str) -> Optional[SentimentResult]:
        if not text or not text.strip():
            return None

        if self._gemini_available:
            return await self._analyze_gemini(text)

        return self._analyze_local(text)

    async def _analyze_gemini(self, text: str) -> Optional[SentimentResult]:
        try:
            import google.generativeai as genai
            model = genai.GenerativeModel(os.environ.get("GEMINI_MODEL", "gemini-3.6-flash"))

            prompt = f"""Analyze the sentiment of this social media post. Return JSON only.

Post: {text[:500]}

Response format:
{{"label": "positive/negative/neutral/mixed", "score": 0.0-1.0, "explanation": "brief reason"}}"""

            resp = await model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,
                    max_output_tokens=200,
                ),
            )

            content = resp.text or ""
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(content[start:end])
                return SentimentResult(
                    label=data.get("label", "neutral"),
                    score=data.get("score", 0.5),
                    explanation=data.get("explanation", ""),
                )
        except Exception as e:
            logger.warning(f"Gemini sentiment failed: {e}")

        return self._analyze_local(text)

    def _analyze_local(self, text: str) -> SentimentResult:
        positive_words = {
            "love", "great", "amazing", "excellent", "best", "good", "happy",
            "awesome", "wonderful", "fantastic", "perfect", "beautiful", "nice",
            "thanks", "thank", "glad", "excited", "congratulations", "win",
            "winning", "success", "successful", "recommend", "impressed",
        }
        negative_words = {
            "hate", "bad", "terrible", "awful", "worst", "sad", "angry",
            "disappointed", "disappointing", "fail", "failure", "wrong",
            "problem", "issues", "bug", "broken", "crash", "error", "poor",
            "waste", "useless", "annoying", "frustrated", "concerned", "concern",
        }

        words = set(text.lower().split())
        pos_count = len(words & positive_words)
        neg_count = len(words & negative_words)
        total = pos_count + neg_count

        if total == 0:
            return SentimentResult(label="neutral", score=0.5, explanation="No strong sentiment indicators")

        pos_ratio = pos_count / total
        if pos_ratio > 0.6:
            return SentimentResult(label="positive", score=pos_ratio, explanation=f"Found {pos_count} positive indicators")
        elif pos_ratio < 0.4:
            return SentimentResult(label="negative", score=1 - pos_ratio, explanation=f"Found {neg_count} negative indicators")
        else:
            return SentimentResult(label="mixed", score=0.5, explanation="Mixed sentiment indicators")
