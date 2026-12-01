#!/usr/bin/env python3
"""Load and validate prompt profiles for the official GEO reproduction."""

import hashlib
import re
import string
from pathlib import Path


METHOD_NAMES = [
    "identity",
    "fluent_gpt",
    "unique_words_gpt",
    "authoritative_mine",
    "more_quotes_mine",
    "citing_credible_mine",
    "simple_language_mine",
    "technical_terms_mine",
    "stats_optimization_gpt",
    "seo_optimize_mine2",
]
EVIDENCE_METHODS = {
    "more_quotes_mine",
    "citing_credible_mine",
    "stats_optimization_gpt",
}
OPTIONAL_METHODS = {"query_relevance_control"}
QUERY_STOPWORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "can",
    "does",
    "for",
    "from",
    "have",
    "how",
    "into",
    "its",
    "the",
    "their",
    "this",
    "was",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _sections(markdown):
    headings = list(
        re.finditer(
            r"^## (通用 System Prompt|\d+\. `[^`]+`)\s*$",
            markdown,
            flags=re.MULTILINE,
        )
    )
    result = {}
    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(markdown)
        result[match.group(1)] = markdown[match.end():end]
    return result


def _current_prompt(section, label):
    marker = "### 现 GEO 优化 Prompt"
    if marker not in section:
        raise ValueError(f"Missing current-prompt marker for {label}")
    current = section.split(marker, 1)[1]
    match = re.search(
        r"^(`{3,})text[ \t]*\n(.*?)^\1[ \t]*$",
        current,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match:
        raise ValueError(f"Missing fenced current prompt for {label}")
    return match.group(2)


def _fields(template):
    return {
        field_name
        for _, field_name, _, _ in string.Formatter().parse(template)
        if field_name is not None
    }


def load_refined_prompt_profile(path):
    path = Path(path)
    markdown = path.read_text(encoding="utf-8")
    sections = _sections(markdown)
    system_prompt = _current_prompt(sections["通用 System Prompt"], "system prompt")
    prompts = {}
    for index, method in enumerate(METHOD_NAMES, start=1):
        if method == "identity":
            continue
        heading = f"{index}. `{method}`"
        prompts[method] = _current_prompt(sections[heading], method)

    for method in OPTIONAL_METHODS:
        matching = [
            key
            for key in sections
            if re.fullmatch(rf"\d+\. `{re.escape(method)}`", key)
        ]
        if matching:
            prompts[method] = _current_prompt(sections[matching[0]], method)

    required = set(METHOD_NAMES) - {"identity"}
    if not required.issubset(prompts) or not set(prompts).issubset(
        required | OPTIONAL_METHODS
    ):
        raise ValueError("Refined prompt profile does not define all LLM methods")
    for method, template in prompts.items():
        expected = {"summary", "verified_evidence"} if method in EVIDENCE_METHODS else {"summary"}
        actual = _fields(template)
        allowed = expected | {"query"}
        if method in OPTIONAL_METHODS:
            allowed.add("verified_evidence")
        if not expected.issubset(actual) or not actual.issubset(allowed):
            raise ValueError(
                f"Unexpected placeholders for {method}: required {expected}, "
                f"optional query, got {actual}"
            )
    if "{summary}" in system_prompt or "{verified_evidence}" in system_prompt:
        raise ValueError("System prompt must not contain unresolved placeholders")
    return {
        "path": str(path),
        "file_sha256": sha256_text(markdown),
        "system_prompt": system_prompt,
        "system_prompt_sha256": sha256_text(system_prompt),
        "user_prompts": prompts,
        "user_prompt_sha256": {
            method: sha256_text(template) for method, template in prompts.items()
        },
    }


def render_refined_user_prompt(
    profile, method, summary, verified_evidence, query=""
):
    return profile["user_prompts"][method].format(
        summary=summary,
        verified_evidence=verified_evidence,
        query=query,
    )


def build_target_verified_evidence(source):
    return (
        f"Source URL: {source.get('url', '')}\n\n"
        f"Raw source text:\n{source.get('raw_text', '')}"
    )


def _query_terms(query):
    return {
        token
        for token in re.findall(r"[a-z0-9]+", (query or "").casefold())
        if len(token) > 2 and token not in QUERY_STOPWORDS
    }


def _candidate_sentences(source, query, require_number=False, limit=8):
    texts = [source.get("raw_text", ""), source.get("cleaned_text", "")]
    terms = _query_terms(query)
    candidates = []
    seen = set()
    order = 0
    for text in texts:
        for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", text or ""):
            sentence = sentence.strip(" \t-*#")
            normalized = re.sub(r"\s+", " ", sentence).strip()
            words = re.findall(r"\b\w+\b", normalized)
            if not 8 <= len(words) <= 40:
                continue
            if require_number and not re.search(r"\d", normalized):
                continue
            key = normalized.casefold()
            if key in seen:
                continue
            seen.add(key)
            sentence_terms = set(re.findall(r"[a-z0-9]+", key))
            overlap = len(terms & sentence_terms)
            candidates.append((overlap, order, normalized))
            order += 1
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return [sentence for _, _, sentence in candidates[:limit]]


def build_structured_target_evidence(source, query):
    cleaned = source.get("cleaned_text", "") or ""
    title = next((line.strip(" #*") for line in cleaned.splitlines() if line.strip()), "")
    quote_candidates = _candidate_sentences(source, query)
    numeric_candidates = _candidate_sentences(
        source, query, require_number=True
    )

    def numbered(items):
        return "\n".join(f"{index}. {item}" for index, item in enumerate(items, 1)) or "None"

    return (
        f"Source URL: {source.get('url', '')}\n"
        f"Source page title: {title}\n\n"
        "Query-ranked verbatim quote candidates (copy characters exactly):\n"
        f"{numbered(quote_candidates)}\n\n"
        "Query-ranked quantitative evidence candidates (copy values and scope exactly):\n"
        f"{numbered(numeric_candidates)}\n\n"
        f"Full raw source text:\n{source.get('raw_text', '')}"
    )
