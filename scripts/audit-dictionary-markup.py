#!/usr/bin/env python3
"""Audit NZDC dictionary Markdown for common rendering defects.

Usage from repository root:

    python scripts/audit-dictionary-markup.py
    python scripts/audit-dictionary-markup.py --csv dictionary-markup-audit.csv
    python scripts/audit-dictionary-markup.py --summary-only
    python scripts/audit-dictionary-markup.py --baseline markup-baseline.json
    python scripts/audit-dictionary-markup.py --write-baseline markup-baseline.json
    python scripts/audit-dictionary-markup.py --baseline markup-baseline.json --fail-on-regression

The script is read-only. It never modifies dictionary Markdown.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

ENTRY_HEADING_RE = re.compile(r"^###\s+(.+?)\s*$", re.MULTILINE)
ANY_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
HTML_TAG_RE = re.compile(
    r"<\s*(/?)\s*(i|b|em|strong|sup|sub)\b[^>]*>",
    re.IGNORECASE,
)
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")
INLINE_CODE_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
LEGACY_RELATIVE_LINK_RE = re.compile(
    r"\.\./[A-Za-z](?:\.md)?/?#[^\s)\]]+"
)

SKIP_FILES = {
    "index.md",
    "README.md",
    "READ.md",
    "CONTRIBUTING.md",
    "mkdocs.yml",
}

SEVERITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


@dataclass(frozen=True)
class Finding:
    severity: str
    category: str
    file: str
    headword: str
    line: int
    message: str
    context: str
    suggested_action: str
    safe_automatic_fix: str


@dataclass
class Entry:
    file: Path
    headword: str
    heading_line: int
    start_line: int
    end_line: int
    text: str
    lines: list[str]


def normalise_sort_key(value: str) -> str:
    plain = re.sub(r"<[^>]+>", "", value)
    plain = unicodedata.normalize("NFKD", plain)
    plain = plain.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def compact_context(value: str, limit: int = 180) -> str:
    value = re.sub(r"\s+", " ", value).strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def split_entries(path: Path) -> tuple[str, list[Entry]]:
    text = path.read_text(encoding="utf-8-sig", errors="strict")
    matches = list(ENTRY_HEADING_RE.finditer(text))
    entries: list[Entry] = []

    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[start:end]
        start_line = line_number(text, start)
        block_lines = block.splitlines()
        entries.append(
            Entry(
                file=path,
                headword=match.group(1).strip(),
                heading_line=start_line,
                start_line=start_line,
                end_line=start_line + max(0, len(block_lines) - 1),
                text=block,
                lines=block_lines,
            )
        )

    return text, entries


def inspect_html(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []
    stack: list[tuple[str, int, str]] = []

    for match in HTML_TAG_RE.finditer(entry.text):
        closing = bool(match.group(1))
        tag = match.group(2).lower()
        relative_line = line_number(entry.text, match.start()) - 1
        absolute_line = entry.start_line + relative_line
        source_line = entry.lines[relative_line] if relative_line < len(entry.lines) else ""

        if not closing:
            stack.append((tag, absolute_line, source_line))
            continue

        if stack and stack[-1][0] == tag:
            stack.pop()
            continue

        # Search backwards for the matching open tag. A match below the stack top
        # indicates crossed/non-nested HTML rather than a purely orphan close.
        matching_index = next(
            (i for i in range(len(stack) - 1, -1, -1) if stack[i][0] == tag),
            None,
        )
        if matching_index is not None:
            intervening = [item[0] for item in stack[matching_index + 1 :]]
            findings.append(
                Finding(
                    "MEDIUM",
                    "crossed-html-tags",
                    entry.file.name,
                    entry.headword,
                    absolute_line,
                    f"Closing </{tag}> crosses open tag(s): " + ", ".join(f"<{x}>" for x in intervening),
                    compact_context(source_line),
                    "Review tag order within this entry; do not auto-delete either tag.",
                    "no",
                )
            )
            del stack[matching_index]
        else:
            findings.append(
                Finding(
                    "MEDIUM",
                    "orphan-closing-html-tag",
                    entry.file.name,
                    entry.headword,
                    absolute_line,
                    f"Unexpected closing tag </{tag}> with no matching open tag in the entry.",
                    compact_context(source_line),
                    "Check whether an opening tag is missing or the closing tag is stray.",
                    "no",
                )
            )

    for tag, absolute_line, source_line in stack:
        same_line_candidate = source_line.lstrip().startswith(">")
        severity = "HIGH" if tag in {"i", "b", "em", "strong"} else "MEDIUM"
        safe = "candidate" if len(stack) == 1 and same_line_candidate else "no"
        suggestion = (
            f"Close <{tag}> near the end of the citation/line where it opens. "
            "At minimum, close it before the next ### entry."
        )
        findings.append(
            Finding(
                severity,
                "unclosed-html-tag",
                entry.file.name,
                entry.headword,
                absolute_line,
                f"Unclosed <{tag}> reaches the end of the dictionary entry.",
                compact_context(source_line),
                suggestion,
                safe,
            )
        )

    return findings


def inspect_heading(entry: Entry, previous: Entry | None, following: Entry | None) -> list[Finding]:
    findings: list[Finding] = []
    heading = entry.headword
    words = re.findall(r"\b\S+\b", heading)
    sentence_punctuation = bool(re.search(r"[.!?;:]", heading))

    if len(heading) >= 120 or len(words) >= 12:
        findings.append(
            Finding(
                "HIGH" if len(heading) >= 160 or len(words) >= 18 else "MEDIUM",
                "suspicious-long-heading",
                entry.file.name,
                heading,
                entry.heading_line,
                f"Heading has {len(heading)} characters and {len(words)} words.",
                compact_context(heading),
                "Check whether quotation/prose was accidentally prefixed with ###.",
                "no",
            )
        )

    if sentence_punctuation and len(words) >= 8:
        findings.append(
            Finding(
                "MEDIUM",
                "sentence-like-heading",
                entry.file.name,
                heading,
                entry.heading_line,
                "Heading contains sentence punctuation and at least eight words.",
                compact_context(heading),
                "Check whether this should be blockquote text beginning with > rather than a headword.",
                "no",
            )
        )

    current_key = normalise_sort_key(heading)
    previous_key = normalise_sort_key(previous.headword) if previous else ""
    following_key = normalise_sort_key(following.headword) if following else ""

    # Flag only strong local inversions: both neighbours are ordered but current
    # lies outside their interval. This is diagnostic, not proof of corruption.
    if previous_key and following_key and previous_key <= following_key:
        if current_key < previous_key or current_key > following_key:
            findings.append(
                Finding(
                    "LOW",
                    "alphabetical-outlier-heading",
                    entry.file.name,
                    heading,
                    entry.heading_line,
                    f"Heading sorts outside neighbouring entries: '{previous.headword}' / '{following.headword}'.",
                    compact_context(heading),
                    "Review alphabetical placement and whether this is genuine headword text.",
                    "no",
                )
            )

    return findings


def inspect_backticks(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []
    for index, source_line in enumerate(entry.lines, start=entry.start_line):
        # Remove fenced-code lines and Markdown links before counting. Dictionary
        # files normally contain no genuine code, but this avoids obvious noise.
        if source_line.lstrip().startswith("```"):
            continue
        backtick_count = source_line.count("`")
        if backtick_count % 2 == 1:
            findings.append(
                Finding(
                    "LOW",
                    "unmatched-backtick-line",
                    entry.file.name,
                    entry.headword,
                    index,
                    f"Line contains an odd number ({backtick_count}) of backticks.",
                    compact_context(source_line),
                    "Review historical quotation punctuation; do not globally replace backticks.",
                    "no",
                )
            )
        for match in INLINE_CODE_RE.finditer(source_line):
            content = match.group(1)
            if len(content.split()) >= 4 or re.search(r"[,;.!?]", content):
                findings.append(
                    Finding(
                        "LOW",
                        "prose-parsed-as-inline-code",
                        entry.file.name,
                        entry.headword,
                        index,
                        "Backtick-delimited span looks like prose rather than code.",
                        compact_context(content),
                        "CSS currently neutralises presentation; review only if source normalisation is intended.",
                        "no",
                    )
                )
    return findings


def inspect_entry_boundary(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []
    # A range/page heading inside an entry usually indicates accidental content
    # structure. HTML entry checks already detect style state at the boundary.
    embedded = [
        (offset, level, title)
        for offset, level, title in (
            (m.start(), m.group(1), m.group(2)) for m in ANY_HEADING_RE.finditer(entry.text)
        )
        if offset != 0 and level in {"#", "##", "###"}
    ]
    for offset, level, title in embedded:
        absolute_line = entry.start_line + line_number(entry.text, offset) - 1
        findings.append(
            Finding(
                "MEDIUM",
                "embedded-heading-inside-entry",
                entry.file.name,
                entry.headword,
                absolute_line,
                f"Found embedded {level} heading inside an entry: {title}",
                compact_context(title),
                "Check whether the heading marks a missing entry boundary or is accidental prose markup.",
                "no",
            )
        )
    return findings


def inspect_legacy_links(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []
    for index, source_line in enumerate(entry.lines, start=entry.start_line):
        for match in LEGACY_RELATIVE_LINK_RE.finditer(source_line):
            findings.append(
                Finding(
                    "LOW",
                    "legacy-relative-link",
                    entry.file.name,
                    entry.headword,
                    index,
                    f"Legacy letter-level target remains: {match.group(0)}",
                    compact_context(source_line),
                    "Resolve using scripts/resolve_legacy_links.py or editorial review.",
                    "candidate",
                )
            )
    return findings


def audit_file(path: Path) -> list[Finding]:
    _, entries = split_entries(path)
    findings: list[Finding] = []

    if not entries:
        return findings

    for index, entry in enumerate(entries):
        previous = entries[index - 1] if index > 0 else None
        following = entries[index + 1] if index + 1 < len(entries) else None
        findings.extend(inspect_html(entry))
        findings.extend(inspect_heading(entry, previous, following))
        findings.extend(inspect_backticks(entry))
        findings.extend(inspect_entry_boundary(entry))
        findings.extend(inspect_legacy_links(entry))

    return findings


def summarise(findings: Iterable[Finding]) -> dict:
    findings = list(findings)
    by_severity = Counter(item.severity for item in findings)
    by_category = Counter(item.category for item in findings)
    by_file = Counter(item.file for item in findings)
    safe_candidates = sum(item.safe_automatic_fix == "candidate" for item in findings)
    affected_entries = len({(item.file, item.headword) for item in findings})

    return {
        "total_findings": len(findings),
        "affected_entries": affected_entries,
        "safe_fix_candidates": safe_candidates,
        "by_severity": dict(sorted(by_severity.items(), key=lambda x: SEVERITY_ORDER.get(x[0], 99))),
        "by_category": dict(sorted(by_category.items())),
        "files_with_findings": len(by_file),
        "top_files": by_file.most_common(20),
    }


def write_csv(path: Path, findings: list[Finding]) -> None:
    fields = [
        "severity",
        "category",
        "file",
        "headword",
        "line",
        "message",
        "context",
        "suggested_action",
        "safe_automatic_fix",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for finding in findings:
            writer.writerow(asdict(finding))


def print_summary(summary: dict) -> None:
    print("=== NZDC DICTIONARY MARKUP HEALTH ===")
    print(f"Total findings: {summary['total_findings']}")
    print(f"Affected entries: {summary['affected_entries']}")
    print(f"Files with findings: {summary['files_with_findings']}")
    print(f"Safe-fix candidates: {summary['safe_fix_candidates']}")
    print("Severity:")
    for severity in ("HIGH", "MEDIUM", "LOW"):
        print(f"  {severity}: {summary['by_severity'].get(severity, 0)}")
    print("Categories:")
    for category, count in summary["by_category"].items():
        print(f"  {category}: {count}")
    print("=====================================")


def compare_baseline(current: dict, baseline: dict) -> list[str]:
    regressions: list[str] = []
    current_severity = current.get("by_severity", {})
    baseline_severity = baseline.get("by_severity", {})
    for severity in ("HIGH", "MEDIUM"):
        now = int(current_severity.get(severity, 0))
        before = int(baseline_severity.get(severity, 0))
        if now > before:
            regressions.append(f"{severity} findings increased from {before} to {now}")

    current_categories = current.get("by_category", {})
    baseline_categories = baseline.get("by_category", {})
    for category, now_value in current_categories.items():
        now = int(now_value)
        before = int(baseline_categories.get(category, 0))
        if now > before and category in {
            "unclosed-html-tag",
            "orphan-closing-html-tag",
            "crossed-html-tags",
            "suspicious-long-heading",
            "embedded-heading-inside-entry",
        }:
            regressions.append(f"{category} increased from {before} to {now}")
    return regressions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", default="docs", help="MkDocs source directory")
    parser.add_argument("--csv", default="dictionary-markup-audit.csv")
    parser.add_argument("--json", default="dictionary-markup-summary.json")
    parser.add_argument("--summary-only", action="store_true")
    parser.add_argument("--baseline", help="Compare against a saved JSON baseline")
    parser.add_argument("--write-baseline", help="Write current summary as baseline JSON")
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument(
        "--exclude-legacy-links",
        action="store_true",
        help="Omit legacy-link findings when focusing only on rendering integrity",
    )
    args = parser.parse_args()

    docs = Path(args.docs)
    if not docs.is_dir():
        print(f"ERROR: {docs}/ was not found. Run from the repository root.", file=sys.stderr)
        return 2

    findings: list[Finding] = []
    for path in sorted(docs.glob("*.md")):
        if path.name in SKIP_FILES:
            continue
        findings.extend(audit_file(path))

    if args.exclude_legacy_links:
        findings = [item for item in findings if item.category != "legacy-relative-link"]

    findings.sort(
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            item.file.lower(),
            item.line,
            item.category,
        )
    )
    summary = summarise(findings)
    print_summary(summary)

    if not args.summary_only:
        write_csv(Path(args.csv), findings)
        Path(args.json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"CSV report: {args.csv}")
        print(f"JSON summary: {args.json}")

    if args.write_baseline:
        Path(args.write_baseline).write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Baseline written: {args.write_baseline}")

    regressions: list[str] = []
    if args.baseline:
        baseline_path = Path(args.baseline)
        if not baseline_path.is_file():
            print(f"ERROR: baseline not found: {baseline_path}", file=sys.stderr)
            return 2
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        regressions = compare_baseline(summary, baseline)
        if regressions:
            print("REGRESSIONS:")
            for regression in regressions:
                print(f"  - {regression}")
        else:
            print("No markup-health regressions against baseline.")

    if args.fail_on_regression and regressions:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
