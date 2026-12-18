"""Policy document parsing and the public knowledge-base search entry point."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

POLICY_PATH = Path("data/policies/customer_service_policy.md")


@dataclass(frozen=True)
class PolicySection:
    """One ``##`` section parsed from the policy Markdown file."""

    title: str
    content: str
    source: str


def load_policy_sections(path: Path = POLICY_PATH) -> list[PolicySection]:
    """Parse a Markdown policy file into independently retrievable sections."""
    return parse_policy_sections(path, path.read_text(encoding="utf-8"))


def parse_policy_sections(path: Path, content: str) -> list[PolicySection]:
    sections: list[PolicySection] = []
    title = ""
    lines: list[str] = []
    for line in content.splitlines():
        if line.startswith("## "):
            if title:
                sections.append(
                    PolicySection(
                        title=title,
                        content="\n".join(lines).strip(),
                        source=path.as_posix(),
                    )
                )
            title = line.removeprefix("## ").strip()
            lines = []
        elif title:
            lines.append(line)
    if title:
        sections.append(
            PolicySection(
                title=title,
                content="\n".join(lines).strip(),
                source=path.as_posix(),
            )
        )
    return sections


def search_policy(query: str) -> dict[str, Any]:
    """Search the persistent vector knowledge base and return the best cited hit."""
    # Local import prevents loading Chroma/FastEmbed when only parsing documents.
    from customer_support.rag import get_policy_knowledge_base

    lexical = os.getenv("LOCAL_LEXICAL_ONLY") == "1"
    hits = get_policy_knowledge_base().search(
        query, top_k=2, method="lexical" if lexical else "hybrid"
    )
    if lexical:
        hits = [hit for hit in hits if (hit.get("lexical_score") or 0) >= 0.30]
    if not hits:
        return {
            "title": "未检索到相关政策",
            "content": "当前知识库没有足够相关的内容，建议转人工客服处理。",
            "source": POLICY_PATH.as_posix(),
            "score": 0.0,
            "references": [],
        }
    best = hits[0]
    return {
        "title": best["title"],
        "content": best["content"],
        "source": best["source"],
        "score": best["score"],
        "references": hits,
    }
