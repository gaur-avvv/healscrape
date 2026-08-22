from dataclasses import dataclass


@dataclass
class ElementFingerprint:
    tag_name: str
    parent_tag: str
    sibling_index: int
    text_length: int
    has_currency: bool
    has_number: bool
    class_count: int


def compute_element_fingerprint(element) -> ElementFingerprint:
    parent = element.parent if hasattr(element, 'parent') else None
    parent_tag = parent.name if parent and hasattr(parent, 'name') else ''
    siblings = list(parent.children) if parent else []
    sibling_idx = siblings.index(element) if element in siblings else 0
    text = element.get_text() if hasattr(element, 'get_text') else str(element)
    classes = element.get('class', []) if hasattr(element, 'get') else []

    return ElementFingerprint(
        tag_name=element.name if hasattr(element, 'name') else '',
        parent_tag=parent_tag,
        sibling_index=sibling_idx,
        text_length=len(text),
        has_currency=bool(any(c in text for c in ['$', '€', '£', '¥'])),
        has_number=any(c.isdigit() for c in text),
        class_count=len(classes),
    )


def compute_similarity(a: ElementFingerprint, b: ElementFingerprint) -> float:
    score = 0.0
    if a.tag_name == b.tag_name:
        score += 0.3
    if a.parent_tag == b.parent_tag:
        score += 0.2
    if abs(a.sibling_index - b.sibling_index) <= 2:
        score += 0.2
    if a.has_currency == b.has_currency:
        score += 0.15
    if abs(a.text_length - b.text_length) <= 10:
        score += 0.15
    return score
