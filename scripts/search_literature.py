#!/usr/bin/env python3
"""Search scholarly metadata APIs and emit normalized, deduplicated JSON."""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable


SOURCES = ("openalex", "crossref", "semantic-scholar")


def request_json(url: str, headers: dict[str, str], retries: int = 3) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in {429, 500, 502, 503, 504} or attempt == retries - 1:
                break
            retry_after = exc.headers.get("Retry-After", "")
            delay = float(retry_after) if retry_after.isdigit() else 2**attempt
            time.sleep(min(delay, 10))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt == retries - 1:
                break
            time.sleep(2**attempt)
    raise RuntimeError(f"request failed for {url}: {last_error}")


def normalize_doi(value: Any) -> str:
    doi = str(value or "").strip().lower()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi)
    return doi.rstrip(".,;:)]}") if doi.startswith("10.") else ""


def normalize_title(value: Any) -> str:
    title = unicodedata.normalize("NFKD", str(value or ""))
    title = "".join(char for char in title if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def invert_abstract(index: Any) -> str:
    if not isinstance(index, dict):
        return ""
    positions: list[tuple[int, str]] = []
    for word, offsets in index.items():
        if isinstance(offsets, list):
            positions.extend((int(offset), str(word)) for offset in offsets)
    return " ".join(word for _, word in sorted(positions))


def author_names(items: Any) -> list[str]:
    names: list[str] = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        if "author" in item:
            name = item.get("author", {}).get("display_name", "")
        elif "name" in item:
            name = item.get("name", "")
        else:
            name = " ".join(filter(None, [item.get("given"), item.get("family")]))
        if name:
            names.append(str(name))
    return names


def base_record(source: str, source_id: str, rank: int, **values: Any) -> dict[str, Any]:
    doi = normalize_doi(values.get("doi"))
    return {
        "record_id": doi or f"{source}:{source_id}",
        "title": str(values.get("title") or "").strip(),
        "authors": values.get("authors") or [],
        "year": values.get("year"),
        "publication_date": values.get("publication_date") or "",
        "venue": str(values.get("venue") or "").strip(),
        "doi": doi,
        "url": str(values.get("url") or "").strip(),
        "open_access_url": str(values.get("open_access_url") or "").strip(),
        "abstract": str(values.get("abstract") or "").strip(),
        "citation_count": values.get("citation_count"),
        "publication_types": values.get("publication_types") or [],
        "sources": [source],
        "source_ids": {source: str(source_id)},
        "source_ranks": {source: rank},
    }


def search_openalex(query: str, limit: int, start: int | None, end: int | None, mailto: str) -> list[dict[str, Any]]:
    filters = []
    if start:
        filters.append(f"from_publication_date:{start}-01-01")
    if end:
        filters.append(f"to_publication_date:{end}-12-31")
    params = {"search": query, "per-page": min(limit, 200)}
    if filters:
        params["filter"] = ",".join(filters)
    if mailto:
        params["mailto"] = mailto
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    data = request_json(url, {"User-Agent": f"evidence-literature-search/1.0 ({mailto or 'no-email'})"})
    records = []
    for rank, work in enumerate(data.get("results", []), 1):
        primary = work.get("primary_location") or {}
        source = primary.get("source") or {}
        open_access = work.get("best_oa_location") or {}
        records.append(base_record(
            "openalex", work.get("id", ""), rank,
            title=work.get("title"), authors=author_names(work.get("authorships")),
            year=work.get("publication_year"), publication_date=work.get("publication_date"),
            venue=source.get("display_name"), doi=work.get("doi"), url=work.get("id"),
            open_access_url=open_access.get("pdf_url") or open_access.get("landing_page_url"),
            abstract=invert_abstract(work.get("abstract_inverted_index")),
            citation_count=work.get("cited_by_count"), publication_types=[work.get("type")] if work.get("type") else [],
        ))
    return records


def search_crossref(query: str, limit: int, start: int | None, end: int | None, mailto: str) -> list[dict[str, Any]]:
    params = {"query.bibliographic": query, "rows": min(limit, 1000), "select": "DOI,title,author,published,published-print,published-online,container-title,URL,type,abstract,is-referenced-by-count"}
    filters = []
    if start:
        filters.append(f"from-pub-date:{start}-01-01")
    if end:
        filters.append(f"until-pub-date:{end}-12-31")
    if filters:
        params["filter"] = ",".join(filters)
    if mailto:
        params["mailto"] = mailto
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    data = request_json(url, {"User-Agent": f"evidence-literature-search/1.0 (mailto:{mailto or 'unspecified'})"})
    records = []
    for rank, work in enumerate(data.get("message", {}).get("items", []), 1):
        dates = (work.get("published-print") or work.get("published-online") or work.get("published") or {}).get("date-parts", [[]])
        parts = dates[0] if dates else []
        date = "-".join(f"{part:02d}" if index else str(part) for index, part in enumerate(parts))
        title = (work.get("title") or [""])[0]
        venue = (work.get("container-title") or [""])[0]
        abstract = re.sub(r"<[^>]+>", " ", work.get("abstract") or "")
        records.append(base_record(
            "crossref", work.get("DOI", ""), rank,
            title=title, authors=author_names(work.get("author")), year=parts[0] if parts else None,
            publication_date=date, venue=venue, doi=work.get("DOI"), url=work.get("URL"),
            abstract=re.sub(r"\s+", " ", abstract).strip(), citation_count=work.get("is-referenced-by-count"),
            publication_types=[work.get("type")] if work.get("type") else [],
        ))
    return records


def search_semantic_scholar(query: str, limit: int, start: int | None, end: int | None, _mailto: str) -> list[dict[str, Any]]:
    fields = "paperId,title,abstract,year,authors,venue,externalIds,url,citationCount,publicationTypes,publicationDate,openAccessPdf"
    params: dict[str, Any] = {"query": query, "limit": min(limit, 100), "fields": fields}
    if start or end:
        params["year"] = f"{start or ''}-{end or ''}"
    url = "https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "evidence-literature-search/1.0"}
    if os.environ.get("S2_API_KEY"):
        headers["x-api-key"] = os.environ["S2_API_KEY"]
    data = request_json(url, headers)
    records = []
    for rank, paper in enumerate(data.get("data", []), 1):
        ids = paper.get("externalIds") or {}
        oa = paper.get("openAccessPdf") or {}
        records.append(base_record(
            "semantic-scholar", paper.get("paperId", ""), rank,
            title=paper.get("title"), authors=author_names(paper.get("authors")), year=paper.get("year"),
            publication_date=paper.get("publicationDate"), venue=paper.get("venue"), doi=ids.get("DOI"),
            url=paper.get("url"), open_access_url=oa.get("url"), abstract=paper.get("abstract"),
            citation_count=paper.get("citationCount"), publication_types=paper.get("publicationTypes"),
        ))
    return records


def merge_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    by_key: dict[str, int] = {}
    for record in records:
        title_key = normalize_title(record["title"])
        key = f"doi:{record['doi']}" if record["doi"] else f"title:{title_key}|year:{record.get('year') or ''}"
        if not title_key and not record["doi"]:
            key = record["record_id"]
        if key not in by_key:
            by_key[key] = len(merged)
            merged.append(record)
            continue
        current = merged[by_key[key]]
        current["sources"] = sorted(set(current["sources"] + record["sources"]))
        current["source_ids"].update(record["source_ids"])
        current["source_ranks"].update(record["source_ranks"])
        for field in ("title", "publication_date", "venue", "doi", "url", "open_access_url"):
            if not current.get(field) and record.get(field):
                current[field] = record[field]
        if len(record.get("authors", [])) > len(current.get("authors", [])):
            current["authors"] = record["authors"]
        if len(record.get("abstract", "")) > len(current.get("abstract", "")):
            current["abstract"] = record["abstract"]
        counts = [value for value in (current.get("citation_count"), record.get("citation_count")) if isinstance(value, int)]
        current["citation_count"] = max(counts) if counts else None
        current["publication_types"] = sorted(set(current.get("publication_types", []) + record.get("publication_types", [])))
        current["record_id"] = current.get("doi") or current["record_id"]
    return sorted(merged, key=lambda item: (-(item.get("year") or 0), item.get("title", "").lower()))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--sources", default=",".join(SOURCES), help="Comma-separated: openalex,crossref,semantic-scholar")
    parser.add_argument("--limit", type=int, default=20, help="Maximum records requested per source")
    parser.add_argument("--from-year", type=int)
    parser.add_argument("--to-year", type=int)
    parser.add_argument("--mailto", default=os.environ.get("SCHOLARLY_API_EMAIL", ""))
    parser.add_argument("--output", "-o", help="Output JSON path; defaults to stdout")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected = [item.strip() for item in args.sources.split(",") if item.strip()]
    if not selected:
        print("--sources must include at least one source", file=sys.stderr)
        return 2
    unknown = sorted(set(selected) - set(SOURCES))
    if unknown:
        print(f"unknown sources: {', '.join(unknown)}", file=sys.stderr)
        return 2
    if args.limit < 1:
        print("--limit must be positive", file=sys.stderr)
        return 2
    if args.from_year and args.to_year and args.from_year > args.to_year:
        print("--from-year cannot exceed --to-year", file=sys.stderr)
        return 2

    functions: dict[str, Callable[..., list[dict[str, Any]]]] = {
        "openalex": search_openalex,
        "crossref": search_crossref,
        "semantic-scholar": search_semantic_scholar,
    }
    source_results: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(selected) or 1) as pool:
        futures = {pool.submit(functions[source], args.query, args.limit, args.from_year, args.to_year, args.mailto): source for source in selected}
        for future in concurrent.futures.as_completed(futures):
            source = futures[future]
            try:
                source_results[source] = future.result()
            except Exception as exc:  # Keep partial results auditable.
                errors[source] = str(exc)

    combined = [record for source in selected for record in source_results.get(source, [])]
    records = merge_records(combined)
    payload = {
        "schema_version": "1.0",
        "run": {
            "query": args.query,
            "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "sources_requested": selected,
            "limit_per_source": args.limit,
            "from_year": args.from_year,
            "to_year": args.to_year,
            "source_counts": {source: len(source_results.get(source, [])) for source in selected},
            "source_errors": errors,
            "deduplication": "normalized DOI, otherwise normalized title plus publication year",
        },
        "records": records,
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered)
    else:
        sys.stdout.write(rendered)
    print(f"retrieved {len(combined)} records; retained {len(records)} after deduplication", file=sys.stderr)
    if errors:
        print("partial source failures: " + ", ".join(sorted(errors)), file=sys.stderr)
    return 2 if not records and len(errors) == len(selected) else 0


if __name__ == "__main__":
    raise SystemExit(main())
