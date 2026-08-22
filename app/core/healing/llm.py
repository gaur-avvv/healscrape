import os
from typing import Optional
from dataclasses import dataclass

try:
    import openai
    _OPENAI_AVAILABLE = bool(os.environ.get("OPENAI_API_KEY"))
except ImportError:
    _OPENAI_AVAILABLE = False


@dataclass
class LLMRepairSuggestion:
    strategy_type: str
    selector: str
    reasoning: str
    confidence: float


async def llm_suggest_repair(
    field_name: str,
    dom_region: str,
    failed_strategy: str,
    expected_value: Optional[str],
    candidate_elements: list[str],
    model: str = "gpt-4o-mini",
) -> Optional[LLMRepairSuggestion]:
    if not _OPENAI_AVAILABLE:
        return None

    prompt = f"""Given this DOM region, find the best CSS selector for the field '{field_name}'.

Failed strategy: {failed_strategy}
Expected value: {expected_value or 'unknown'}
Candidate elements: {candidate_elements[:5]}

DOM region (truncated):
{dom_region[:1500]}

Respond in JSON:
{{
  "strategy_type": "css" or "xpath",
  "selector": "the best selector",
  "reasoning": "brief explanation",
  "confidence": 0.0-1.0
}}"""

    try:
        client = openai.AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        resp = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=300,
        )
        import json
        content = resp.choices[0].message.content or ""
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
    except Exception:
        return None
