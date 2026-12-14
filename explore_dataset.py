"""Explore the NCERT Biology dataset used by RAG Under Pressure (Task 02).

Checks, for every chapter in data/manifest.json:
  * the PDF exists and its real page count matches physical_page_count
  * the PDF bytes match the published SHA-256 checksum
and, for the page registry in data/pages.jsonl:
  * every physical page 1..N of every chapter appears exactly once
  * no two lines share a page_id
  * every line points to a document_id that exists in the manifest

It prints a terminal summary and exits with status 1 if any problem is found.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf


def load_manifest(path: Path) -> tuple[str, list[dict]]:
    with path.open(encoding="utf-8") as handle:
        manifest = json.load(handle)
    return manifest["corpus_version"], manifest["documents"]


def load_registry(path: Path) -> list[dict]:
    entries = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if line.strip():
                entry = json.loads(line)
                entry["_line"] = line_number
                entries.append(entry)
    return entries


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_pdfs(documents: list[dict], dataset_root: Path, problems: list[str]) -> dict:
    """Open every PDF and compare its page count (and checksum) with the manifest."""
    totals = defaultdict(lambda: {"expected_pdfs": 0, "opened": 0, "pages": 0})
    for doc in documents:
        stats = totals[doc["class"]]
        stats["expected_pdfs"] += 1
        # relative_path already starts with NCERT_RAG_DATA/, so join it to the folder
        # that *contains* NCERT_RAG_DATA, not to NCERT_RAG_DATA itself.
        pdf_path = dataset_root / doc["relative_path"]
        label = f"{doc['document_id']} ({doc['chapter_title']})"
        if not pdf_path.is_file():
            problems.append(f"Missing PDF: {label} -> expected at {pdf_path}")
            continue
        try:
            with pymupdf.open(pdf_path) as pdf:
                actual = pdf.page_count
        except Exception as error:  # a damaged file should be reported, not crash the run
            problems.append(f"Cannot open PDF: {label}: {error}")
            continue
        stats["opened"] += 1
        stats["pages"] += actual
        if actual != doc["physical_page_count"]:
            problems.append(
                f"Page count mismatch: {label} has {actual} pages, "
                f"manifest expects {doc['physical_page_count']}"
            )
        if doc.get("sha256") and sha256_of(pdf_path) != doc["sha256"]:
            problems.append(f"Checksum mismatch: {label} is not the published file")
    return totals


def check_registry(documents: list[dict], registry: list[dict], problems: list[str]) -> int:
    """Check that every page position appears once and every Page ID is unique."""
    expected_pages = {doc["document_id"]: doc["physical_page_count"] for doc in documents}

    id_counts = Counter(entry["page_id"] for entry in registry)
    for page_id, count in sorted(id_counts.items()):
        if count > 1:
            problems.append(f"Duplicate Page ID: {page_id} appears {count} times")

    positions = defaultdict(Counter)
    for entry in registry:
        doc_id = entry["document_id"]
        if doc_id not in expected_pages:
            problems.append(
                f"Unknown document_id {doc_id} on line {entry['_line']} of pages.jsonl"
            )
            continue
        positions[doc_id][entry["physical_page_number"]] += 1

    for doc_id, page_count in expected_pages.items():
        seen = positions.get(doc_id, Counter())
        for page in range(1, page_count + 1):
            if seen[page] == 0:
                problems.append(f"Missing page position: {doc_id} page {page}")
            elif seen[page] > 1:
                problems.append(
                    f"Duplicate page position: {doc_id} page {page} listed {seen[page]} times"
                )
        for page in sorted(seen):
            if not 1 <= page <= page_count:
                problems.append(
                    f"Out-of-range page position: {doc_id} page {page} "
                    f"(PDF has {page_count} pages)"
                )
    return len(id_counts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the NCERT Biology dataset.")
    parser.add_argument(
        "--metadata",
        type=Path,
        required=True,
        help="folder holding manifest.json and pages.jsonl (the data/ folder of RAG Under Pressure)",
    )
    parser.add_argument(
        "--dataset-root",
        type=Path,
        required=True,
        help="folder that contains the NCERT_RAG_DATA directory",
    )
    args = parser.parse_args()

    corpus_version, documents = load_manifest(args.metadata / "manifest.json")
    registry = load_registry(args.metadata / "pages.jsonl")
    problems: list[str] = []

    totals = check_pdfs(documents, args.dataset_root, problems)
    unique_ids = check_registry(documents, registry, problems)

    print(f"Dataset version: {corpus_version}")
    print(f"{'Collection':<12}{'PDFs opened':>14}{'Pages counted':>16}")
    all_opened = all_pages = 0
    for class_number in sorted(totals):
        stats = totals[class_number]
        print(
            f"{'Class ' + str(class_number):<12}"
            f"{str(stats['opened']) + '/' + str(stats['expected_pdfs']):>14}"
            f"{stats['pages']:>16}"
        )
        all_opened += stats["opened"]
        all_pages += stats["pages"]
    print(f"{'Total':<12}{str(all_opened) + '/' + str(len(documents)):>14}{all_pages:>16}")
    print(f"Registry lines: {len(registry)}  Unique Page IDs: {unique_ids}")

    if problems:
        print(f"\n{len(problems)} problem(s) found:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("\nNo missing PDFs, page-count differences, missing pages or duplicates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
