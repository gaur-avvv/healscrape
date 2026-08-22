import os
import json
import logging
from typing import Optional
from dataclasses import dataclass

logger = logging.getLogger("healscrape.llm")

_BACKEND = os.environ.get("LLM_BACKEND", "gemini").lower()

_GEMINI_AVAILABLE = False
_POLLINATION_AVAILABLE = False

if _BACKEND == "gemini":
    try:
        import google.generativeai as genai
        _GEMINI_AVAILABLE = bool(os.environ.get("GEMINI_API_KEY"))
        if _GEMINI_AVAILABLE:
            genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
    except ImportError:
        pass

if _BACKEND == "pollination":
    try:
        import httpx
        _POLLINATION_AVAILABLE = True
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


async def _call_pollination(prompt: str) -> Optional[LLMRepairSuggestion]:
    try:
        import httpx
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            headers = {"Content-Type": "application/json"}
            api_key = os.environ.get("POLLINATION_API_KEY", "")
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            resp = await client.post(
                "https://api.pollination.ai/openai/chat/completions",
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 300,
                },
                headers=headers,
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                start = content.find("{")
                end = content.rfind("}") + 1
                if start >= 0 and end > start:
                    result = json.loads(content[start:end])
                    return LLMRepairSuggestion(
                        strategy_type=result.get("strategy_type", "css"),
                        selector=result.get("selector", ""),
                        reasoning=result.get("reasoning", ""),
                        confidence=result.get("confidence", 0.5),
                    )
            else:
                logger.warning(f"Pollination API returned status {resp.status_code}")
    except Exception as e:
        logger.warning(f"Pollination LLM call failed: {e}")
    return None


async def llm_suggest_repair(
    field_name: str,
    dom_region: str,
    failed_strategy: str,
    expected_value: Optional[str],
    candidate_elements: list[str],
    model: str = "",
) -> Optional[LLMRepairSuggestion]:
    prompt = _build_prompt(field_name, dom_region, failed_strategy, expected_value, candidate_elements)

    if _BACKEND == "gemini" and _GEMINI_AVAILABLE:
        result = await _call_gemini(prompt, model or os.environ.get("GEMINI_MODEL", "gemini-3.6-flash"))
        if result:
            return result

    if _BACKEND == "pollination" and _POLLINATION_AVAILABLE:
        result = await _call_pollination(prompt)
        if result:
            return result

    if _BACKEND == "gemini" and not _GEMINI_AVAILABLE and _POLLINATION_AVAILABLE:
        result = await _call_pollination(prompt)
        if result:
            return result

    return None
