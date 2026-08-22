import os
import json
import logging
from typing import Optional
from dataclasses import dataclass

logger = logging.getLogger("healscrape.llm")

_GEMINI_AVAILABLE = False

try:
    import google.generativeai as genai
    _GEMINI_AVAILABLE = bool(os.environ.get("GEMINI_API_KEY"))
    if _GEMINI_AVAILABLE:
        genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
except ImportError:
    pass


@dataclass
class LLMRepairSuggestion:
    strategy_type: str
    selector: str
    reasoning: str
    confidence: float


def _build_prompt(field_name: str, dom_region: str, failed_strategy: str, expected_value: Optional[str], candidate_elements: list[str]) -> str:
    return f"""Given this DOM region, find the best CSS selector for the field '{field_name}'.

Failed strategy: {failed_strategy}
Expected value: {expected_value or 'unknown'}
Candidate elements: {candidate_elements[:5]}

DOM region (truncated):
{dom_region[:1500]}

Respond in JSON:
{{
  "strategy_type": "css or xpath",
  "selector": "the best selector",
  "reasoning": "brief explanation",
  "confidence": 0.0-1.0
}}"""


async def _call_gemini(prompt: str, model: str = "gemini-1.5-flash") -> Optional[LLMRepairSuggestion]:
    try:
        import google.generativeai as genai
        model_obj = genai.GenerativeModel(model)
        resp = await model_obj.generate_content_async(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=500,
            ),
        )
        content = resp.text or ""
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(content[start:end])
            return LLMRepairSuggestion(
                strategy_type=data.get("strategy_type", "css"),
                selector=data.get("selector", ""),
                reasoning=data.get("reasoning", ""),
                confidence=data.get("confidence", 0.5),
            )
        if start >= 0:
            raw = content[start:]
            raw += "}" * (raw.count("{") - raw.count("}"))
            data = json.loads(raw)
            return LLMRepairSuggestion(
                strategy_type=data.get("strategy_type", "css"),
                selector=data.get("selector", ""),
                reasoning=data.get("reasoning", ""),
                confidence=data.get("confidence", 0.5),
            )
    except Exception as e:
        logger.warning(f"Gemini LLM call failed: {e}")
    return None


async def llm_suggest_repair(
    field_name: str,
    dom_region: str,
    failed_strategy: str,
    expected_value: Optional[str],
    candidate_elements: list[str],
    model: str = "",
) -> Optional[LLMRepairSuggestion]:
    if not _GEMINI_AVAILABLE:
        return None
    prompt = _build_prompt(field_name, dom_region, failed_strategy, expected_value, candidate_elements)
    return await _call_gemini(prompt, model or os.environ.get("GEMINI_MODEL", "gemini-3.6-flash"))


def compute_token_savings(raw_html_size: int, pruned_size: int) -> dict:
    raw_tokens = raw_html_size // 4
    pruned_tokens = pruned_size // 4
    saved = max(0, raw_tokens - pruned_tokens)
    pct = (saved / raw_tokens * 100) if raw_tokens > 0 else 0
    return {
        "raw_tokens": raw_tokens,
        "pruned_tokens": pruned_tokens,
        "tokens_saved": saved,
        "savings_pct": round(pct, 1),
    }
