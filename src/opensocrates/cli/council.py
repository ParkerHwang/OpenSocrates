"""Experimental offline Council: compare independent answers without model or tool calls."""

from __future__ import annotations

import json
import unicodedata
from typing import TextIO

MAX_INPUT = 128 * 1024
PROVIDERS = frozenset({"codex", "claude", "gemini"})
UNAVAILABLE = frozenset(
    {
        "timed_out",
        "not_signed_in",
        "not_installed",
        "failed",
        "not_authorized",
        "not_run",
        "missing_credentials",
        "rate_limited",
    }
)
VERDICTS = frozenset({"agree", "disagree", "abstain"})


def _objects(value: object, limit: int) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError
    if any(not isinstance(item, dict) for item in value):
        raise ValueError
    return list(value)


def _keys(value: dict[str, object], allowed: set[str]) -> None:
    if value.keys() - allowed:
        raise ValueError


def _string(value: object, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError
    return value


def _claims(value: object) -> dict[str, str]:
    claims: dict[str, str] = {}
    for item in _objects(value, 32):
        _keys(item, {"id", "text"})
        claim_id = _string(item.get("id"), 64)
        if claim_id in claims:
            raise ValueError
        claims[claim_id] = _string(item.get("text"), 1024)
    if not claims:
        raise ValueError
    return claims


def _sources(value: object) -> dict[str, str]:
    sources: dict[str, str] = {}
    for item in _objects(value, 32):
        _keys(item, {"id", "text"})
        source_id = _string(item.get("id"), 64)
        if source_id in sources:
            raise ValueError
        sources[source_id] = _string(item.get("text"), 8192)
    return sources


MIN_QUOTE_CHARS = 8
Vote = tuple[str, set[str], dict[str, int]]


def _citation_state(source_id: str, quote: str, sources: dict[str, str]) -> str:
    if source_id not in sources:
        return "unknown_source"
    if len("".join(quote.split())) < MIN_QUOTE_CHARS:
        return "quote_too_short"
    if quote not in unicodedata.normalize("NFC", sources[source_id]):
        return "quote_not_found"
    return "matched"


def _citations(value: object, sources: dict[str, str]) -> tuple[set[str], dict[str, int]]:
    matched: set[str] = set()
    issues: dict[str, int] = {}
    for citation in _objects(value, 12):
        _keys(citation, {"source_id", "quote"})
        source_id = _string(citation.get("source_id"), 64)
        quote = unicodedata.normalize("NFC", _string(citation.get("quote"), 2048).strip())
        state = _citation_state(source_id, quote, sources)
        if state == "matched":
            matched.add(source_id)
        else:
            issues[state] = issues.get(state, 0) + 1
    return matched, issues


def _answers(
    value: object,
    claims: dict[str, str],
    sources: dict[str, str],
    providers: frozenset[str] = PROVIDERS,
) -> dict[str, dict[str, Vote]]:
    answers: dict[str, dict[str, Vote]] = {}
    for answer in _objects(value, 3):
        _keys(answer, {"provider", "votes"})
        provider = _string(answer.get("provider"), 16)
        if provider not in providers or provider in answers:
            raise ValueError
        votes: dict[str, Vote] = {}
        for vote in _objects(answer.get("votes"), 32):
            _keys(vote, {"claim_id", "verdict", "citations"})
            claim = _string(vote.get("claim_id"), 64)
            verdict = _string(vote.get("verdict"), 16)
            if claim not in claims or claim in votes or verdict not in VERDICTS:
                raise ValueError
            matched, issues = _citations(vote.get("citations", []), sources)
            votes[claim] = (verdict, matched, issues)
        answers[provider] = votes
    return answers


def _claim_report(
    claim_id: str, statement: str, answers: dict[str, dict[str, Vote]], panel: frozenset[str]
) -> dict[str, object]:
    voting = {provider: votes[claim_id] for provider, votes in answers.items() if claim_id in votes}
    agree = sorted(p for p, (verdict, _, _) in voting.items() if verdict == "agree")
    dissent = sorted(p for p, (verdict, _, _) in voting.items() if verdict == "disagree")
    matched = set().union(*(voting[p][1] for p in agree))
    if len(agree) + len(dissent) < 2:
        status = "insufficient_quorum"
    elif not agree:
        status = "shared_rejection"
    elif dissent:
        status = "split"
    elif not matched:
        status = "agreement_without_matched_quotes"
    else:
        status = "agreement_with_matched_quotes_support_unverified"
    return {
        "claim_id": claim_id,
        "claim": statement,
        "configured_providers": len(panel),
        "substantive_vote_count": len(agree) + len(dissent),
        "quorum_met": len(agree) + len(dissent) >= 2,
        "status": status,
        "vote_scope": "all_providers"
        if len(agree) + len(dissent) == len(panel)
        else "responding_voters",
        "agree": agree,
        "disagree": dissent,
        "abstain": sorted(p for p, (verdict, _, _) in voting.items() if verdict == "abstain"),
        "missing": sorted(panel - voting.keys()),
        "matched_source_ids": sorted(matched),
        "citation_issues": {provider: vote[2] for provider, vote in voting.items() if vote[2]},
    }


def _availability(
    value: object, responded: set[str], panel: frozenset[str], providers: frozenset[str]
) -> dict[str, str]:
    if not isinstance(value, dict) or any(
        provider not in panel - responded or not isinstance(state, str) or state not in UNAVAILABLE
        for provider, state in value.items()
    ):
        raise ValueError
    states: dict[str, str] = {provider: "not_selected" for provider in providers - panel}
    states.update(
        {
            provider: "responded" if provider in responded else value.get(provider, "not_reported")
            for provider in sorted(panel)
        }
    )
    return states


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def compare(
    value: object, *, panel: frozenset[str] = PROVIDERS, providers: frozenset[str] = PROVIDERS
) -> dict[str, object]:
    if not isinstance(value, dict) or value.get("schema_version") != "1":
        raise ValueError
    _keys(value, {"schema_version", "claims", "sources", "answers", "unavailable"})
    claims = _claims(value.get("claims"))
    sources = _sources(value.get("sources", []))
    answers = _answers(value.get("answers"), claims, sources, panel)
    return {
        "mode": "offline",
        "available_providers": sorted(answers),
        "provider_status": _availability(
            value.get("unavailable", {}), set(answers), panel, providers
        ),
        "missing_providers": sorted(panel - answers.keys()),
        "claims": [
            _claim_report(key, statement, answers, panel) for key, statement in claims.items()
        ],
    }


def run_council(stdin: TextIO, stdout: TextIO) -> int:
    try:
        read = stdin.read(MAX_INPUT + 1)
        if len(read.encode("utf-8")) > MAX_INPUT:
            raise ValueError
        result = compare(json.loads(read, object_pairs_hook=_unique_object))
    except (ValueError, RecursionError):
        stdout.write('{"status":"rejected","error_code":"invalid_council_input"}\n')
        return 2
    stdout.write(json.dumps(result, ensure_ascii=True, sort_keys=True) + "\n")
    return 0
