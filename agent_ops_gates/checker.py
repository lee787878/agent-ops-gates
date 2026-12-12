"""Small, deterministic checks that run before human review.

The checker deliberately avoids model calls. A rule either matches the text or
it does not, which makes the result repeatable in local scripts and CI.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class Finding:
    """One rule violation found in a line of text."""

    rule: str
    line: int
    column: int
    match: str
    message: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


DEFAULT_INTERNAL_TERMS = (
    "本地库",
    "批件",
    "SRC",
    "口径不同",
    "本地文案",
    "文风审校官",
    "拷问官",
    "选题总编",
    "待核对",
    "单源待核",
)

DEFAULT_ENGAGEMENT_PATTERNS = (
    r"点赞",
    r"转发",
    r"收藏",
    r"关注我",
    r"评论区(?:告诉我|留言|说说)",
    r"\blike\s+(?:and\s+)?(?:share|repost|comment)\b",
    r"\bplease\s+(?:like|share|repost|comment|follow)\b",
    r"\bfollow\s+me\b",
)

MARKDOWN_LIST_RE = re.compile(r"^\s*(?P<marker>[-*])\s+\S")
DRAFT_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9])(?:0[1-9]|[1-9]\d)\s*(?:号稿|稿件|稿)(?![A-Za-z0-9])")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF]",
    flags=re.UNICODE,
)


def _term_pattern(terms: Iterable[str]) -> re.Pattern[str] | None:
    cleaned = [re.escape(term.strip()) for term in terms if term.strip()]
    if not cleaned:
        return None
    # Longest first so a specific phrase wins over a shorter substring.
    cleaned.sort(key=len, reverse=True)
    return re.compile("|".join(cleaned), flags=re.IGNORECASE)


def check_text(
    text: str,
    *,
    internal_terms: Iterable[str] = DEFAULT_INTERNAL_TERMS,
    engagement_patterns: Iterable[str] = DEFAULT_ENGAGEMENT_PATTERNS,
    disabled_rules: Iterable[str] = (),
    check_emoji: bool = False,
) -> list[Finding]:
    """Return all findings in *text* in line and column order.

    Rules:
    - ``markdown-list-marker``: a line starts with ``- `` or ``* ``.
    - ``internal-term``: workflow-only language leaked into reader-facing copy.
    - ``draft-number``: an internal draft number such as ``01稿`` appears.
    - ``engagement-cta``: copy explicitly solicits likes, shares, or follows.
    - ``emoji``: optional, enabled only when ``check_emoji`` is true.
    """

    disabled = set(disabled_rules)
    internal_re = _term_pattern(internal_terms)
    engagement_re = (
        re.compile("|".join(engagement_patterns), flags=re.IGNORECASE)
        if engagement_patterns
        else None
    )

    findings: list[Finding] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if "markdown-list-marker" not in disabled:
            match = MARKDOWN_LIST_RE.search(line)
            if match:
                findings.append(
                    Finding(
                        rule="markdown-list-marker",
                        line=line_number,
                        column=match.start("marker") + 1,
                        match=match.group("marker"),
                        message="Line starts with a Markdown list marker.",
                    )
                )

        if internal_re is not None and "internal-term" not in disabled:
            for match in internal_re.finditer(line):
                findings.append(
                    Finding(
                        rule="internal-term",
                        line=line_number,
                        column=match.start() + 1,
                        match=match.group(0),
                        message="Internal workflow language appears in reader-facing copy.",
                    )
                )

        if "draft-number" not in disabled:
            for match in DRAFT_NUMBER_RE.finditer(line):
                findings.append(
                    Finding(
                        rule="draft-number",
                        line=line_number,
                        column=match.start() + 1,
                        match=match.group(0),
                        message="Internal draft numbering appears in reader-facing copy.",
                    )
                )

        if engagement_re is not None and "engagement-cta" not in disabled:
            for match in engagement_re.finditer(line):
                findings.append(
                    Finding(
                        rule="engagement-cta",
                        line=line_number,
                        column=match.start() + 1,
                        match=match.group(0),
                        message="Copy explicitly solicits engagement.",
                    )
                )

        if check_emoji and "emoji" not in disabled:
            for match in EMOJI_RE.finditer(line):
                findings.append(
                    Finding(
                        rule="emoji",
                        line=line_number,
                        column=match.start() + 1,
                        match=match.group(0),
                        message="Emoji appears in copy configured to exclude emoji.",
                    )
                )

    return sorted(findings, key=lambda item: (item.line, item.column, item.rule))
