from bs4 import BeautifulSoup


def prune_dom_for_llm(html: str, field_name: str, max_length: int = 3000) -> str:
    soup = BeautifulSoup(html, "lxml")

    for tag in soup(["script", "style", "svg", "path", "iframe", "noscript", "header", "footer"]):
        tag.decompose()

    body = soup.body
    if not body:
        return str(soup)[:max_length]

    keywords = {
        "price": ["$", "€", "£", "price", "cost"],
        "name": ["title", "name", "h1"],
        "description": ["description", "desc", "p"],
        "image": ["img", "src", "image"],
    }.get(field_name, [])

    matched_nodes = []
    for node in body.find_all(text=True):
        text = str(node).strip()
        if not text:
            continue
        if any(kw in text.lower() for kw in keywords):
            parent = node.parent
            if parent and parent.name not in ["script", "style"]:
                container = parent.find_parent() or parent
                if container and container not in matched_nodes:
                    matched_nodes.append(container)

    if matched_nodes:
        result = "".join(str(n) for n in matched_nodes[:5])
        return result[:max_length]

    return str(body)[:max_length]
