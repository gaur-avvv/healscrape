import logging
from bs4 import BeautifulSoup

logger = logging.getLogger("healscrape.sandbox")


def verify_healed_selector_in_sandbox(html_context: str, proposed_selector: str) -> bool:
    try:
        sandbox_soup = BeautifulSoup(html_context, "html.parser")
        target_node = sandbox_soup.select_one(proposed_selector)

        if target_node is None:
            logger.error(f"[X] Sandbox Verification Failed: Proposed selector '{proposed_selector}' found 0 nodes.")
            return False

        extracted_text = target_node.text.strip()
        if not extracted_text:
            logger.warning(f"[!] Sandbox Verification Warning: Selector matched a node, but text content is blank.")
            return False

        logger.info(f"[✓] Sandbox Verification Passed: Selector '{proposed_selector}' extracted sample: '{extracted_text[:80]}'")
        return True
    except Exception as sandbox_error:
        logger.error(f"[X] Sandbox Syntax Error in proposed selector: {str(sandbox_error)}")
        return False


def verify_selector_against_live_page(html_context: str, selector: str, expected_type: str) -> dict:
    soup = BeautifulSoup(html_context, "html.parser")
    nodes = soup.select(selector)

    if not nodes:
        return {"valid": False, "error": f"Selector '{selector}' matched 0 elements", "match_count": 0}

    results = []
    for node in nodes[:5]:
        text = node.text.strip()
        results.append({
            "text": text[:100],
            "tag": node.name,
            "classes": node.get("class", []),
            "attrs": {k: v for k, v in node.attrs.items() if k != "class"},
        })

    return {
        "valid": True,
        "match_count": len(nodes),
        "expected_type": expected_type,
        "samples": results,
    }
