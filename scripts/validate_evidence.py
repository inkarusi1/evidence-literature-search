#!/usr/bin/env python3
"""Validate the structure and source linkage of a claim-evidence ledger."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ASSESSMENTS = {"supports", "contradicts", "mixed", "unclear"}
SCOPES = {"full-text", "abstract", "metadata"}
LOCATORS = {"page", "section", "paragraph", "figure", "table", "abstract", "supplement"}


def load_json(path: str) -> Any:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def source_identifiers(payload: Any) -> set[str]:
    identifiers: set[str] = set()
    for record in payload.get("records", []) if isinstance(payload, dict) else []:
        for value in (record.get("record_id"), record.get("doi"), record.get("url")):
            if value:
                identifiers.add(str(value).strip().lower())
        for value in (record.get("source_ids") or {}).values():
            if value:
                identifiers.add(str(value).strip().lower())
    return identifiers


def validate(payload: Any, known_sources: set[str] | None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        return ["root must be an object containing a claims array"], warnings

    for claim_index, item in enumerate(payload["claims"], 1):
        prefix = f"claim {claim_index}"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        claim = str(item.get("claim") or "").strip()
        if not claim:
            errors.append(f"{prefix}: missing claim text")
        assessment = item.get("assessment")
        if assessment not in ASSESSMENTS:
            errors.append(f"{prefix}: assessment must be one of {sorted(ASSESSMENTS)}")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{prefix}: evidence must be a non-empty array")
            continue
        scopes_seen: set[str] = set()
        for evidence_index, entry in enumerate(evidence, 1):
            eprefix = f"{prefix}, evidence {evidence_index}"
            if not isinstance(entry, dict):
                errors.append(f"{eprefix}: must be an object")
                continue
            source_id = str(entry.get("source_id") or "").strip()
            if not source_id:
                errors.append(f"{eprefix}: missing source_id")
            elif known_sources is not None and source_id.lower() not in known_sources:
                errors.append(f"{eprefix}: source_id not found in search results: {source_id}")
            quote = str(entry.get("quote") or "").strip()
            if len(quote) < 20:
                errors.append(f"{eprefix}: quote must contain at least 20 characters")
            if len(quote) > 1500:
                warnings.append(f"{eprefix}: quote is unusually long; keep only the supporting passage")
            scope = entry.get("scope")
            if scope not in SCOPES:
                errors.append(f"{eprefix}: scope must be one of {sorted(SCOPES)}")
            else:
                scopes_seen.add(scope)
            if scope == "metadata":
                errors.append(f"{eprefix}: metadata alone cannot support a substantive claim")
            locator = entry.get("locator")
            if not isinstance(locator, dict):
                errors.append(f"{eprefix}: locator must be an object")
            else:
                if locator.get("type") not in LOCATORS:
                    errors.append(f"{eprefix}: locator type must be one of {sorted(LOCATORS)}")
                if not str(locator.get("value") or "").strip():
                    errors.append(f"{eprefix}: locator value is required")
        if scopes_seen and scopes_seen == {"abstract"}:
            warnings.append(f"{prefix}: supported only by abstract-level evidence")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", help="Claim-evidence JSON file")
    parser.add_argument("--sources", help="Search-results JSON used to validate source IDs")
    args = parser.parse_args()
    try:
        ledger = load_json(args.ledger)
        known = source_identifiers(load_json(args.sources)) if args.sources else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors, warnings = validate(ledger, known)
    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARNING: {message}")
    print(f"validation complete: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
