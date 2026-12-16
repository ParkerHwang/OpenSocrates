"""Experimental offline Council: compare independent answers without model or tool calls."""

from __future__ import annotations

import json
from typing import TextIO

MAX_INPUT = 128 * 1024
PROVIDERS = frozenset({"codex", "claude", "gemini"})
UNAVAILABLE = frozenset({"timed_out", "not_signed_in", "not_installed", "failed"})
VERDICTS = frozenset({"agree", "disagree", "abstain"})


def _objects(value: object, limit: int) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError
    if any(not isinstance(item, dict) for item in value):
        raise ValueError
    return list(value)


def _string(value: object, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError
    return value


def _claims(value: object) -> dict[str, str]:
    claims: dict[str, str] = {}
    for item in _objects(value, 32):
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
        source_id = _string(item.get("id"), 64)
        if source_id in sources:
            raise ValueError
        sources[source_id] = _string(item.get("text"), 8192)
    return sources


def _citations(value: object, sources: dict[str, str]) -> set[str]:
    matched = set()
    for citation in _objects(value, 12):
        source_id = _string(citation.get("source_id"), 64)
        quote = _string(citation.get("quote"), 2048).strip()
        if quote in sources.get(source_id, ""):
            matched.add(source_id)
    return matched


def _answers(
    value: object, claims: dict[str, str], sources: dict[str, str]
) -> dict[str, dict[str, tuple[str, set[str]]]]:
    answers: dict[str, dict[str, tuple[str, set[str]]]] = {}
    for answer in _objects(value, 3):
        provider = _string(answer.get("provider"), 16)
        if provider not in PROVIDERS or provider in answers:
            raise ValueError
        votes: dict[str, tuple[str, set[str]]] = {}
        for vote in _objects(answer.get("votes"), 32):
            claim = _string(vote.get("claim_id"), 64)
            verdict = _string(vote.get("verdict"), 16)
            if claim not in claims or claim in votes or verdict not in VERDICTS:
                raise ValueError
            votes[claim] = (verdict, _citations(vote.get("citations", []), sources))
        answers[provider] = votes
    return answers


def _claim_report(
    claim_id: str, statement: str, answers: dict[str, dict[str, tuple[str, set[str]]]]
) -> dict[str, object]:
    voting = {provider: votes[claim_id] for provider, votes in answers.items() if claim_id in votes}
    agree = sorted(p for p, (verdict, _) in voting.items() if verdict == "agree")
    dissent = sorted(p for p, (verdict, _) in voting.items() if verdict == "disagree")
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
        "status": status,
        "agree": agree,
        "disagree": dissent,
        "abstain": sorted(p for p, (verdict, _) in voting.items() if verdict == "abstain"),
        "missing": sorted(PROVIDERS - voting.keys()),
        "matched_source_ids": sorted(matched),
    }


def _availability(value: object, responded: set[str]) -> dict[str, str]:
    if not isinstance(value, dict) or any(
        provider not in PROVIDERS - responded
        or not isinstance(state, str)
        or state not in UNAVAILABLE
        for provider, state in value.items()
    ):
        raise ValueError
    return {
        provider: "responded" if provider in responded else value.get(provider, "not_reported")
        for provider in sorted(PROVIDERS)
    }


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def compare(value: object) -> dict[str, object]:
    if not isinstance(value, dict) or value.get("schema_version") != "1":
        raise ValueError
    claims = _claims(value.get("claims"))
    sources = _sources(value.get("sources", []))
    answers = _answers(value.get("answers"), claims, sources)
    return {
        "mode": "offline",
        "available_providers": sorted(answers),
        "provider_status": _availability(value.get("unavailable", {}), set(answers)),
        "missing_providers": sorted(PROVIDERS - answers.keys()),
        "claims": [_claim_report(key, statement, answers) for key, statement in claims.items()],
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
