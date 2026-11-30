#!/usr/bin/env python3
"""Audit NZDC dictionary Markdown for common rendering defects.

This script is READ-ONLY. It never modifies dictionary Markdown.

Run from the repository root:

    python scripts/audit-dictionary-markup.py
    python scripts/audit-dictionary-markup.py --exclude-legacy-links
    python scripts/audit-dictionary-markup.py --summary-only

Create a baseline after the known backlog has been reviewed:

    python scripts/audit-dictionary-markup.py \
        --exclude-legacy-links \
        --write-baseline markup-baseline.json

Check for later regressions:

    python scripts/audit-dictionary-markup.py \
        --exclude-legacy-links \
        --baseline markup-baseline.json \
        --fail-on-regression

Outputs by default:

    dictionary-markup-audit.csv
    dictionary-markup-summary.json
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


# -----------------------------------------------------------------------------
# Patterns and configuration
# -----------------------------------------------------------------------------

ENTRY_HEADING_RE = re.compile(r"^###\s+(.+?)\s*$", re.MULTILINE)
ANY_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)

HTML_TAG_RE = re.compile(
    r"<\s*(/?)\s*(i|b|em|strong|sup|sub)\b[^>]*>",
    re.IGNORECASE,
)

INLINE_CODE_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")

LEGACY_RELATIVE_LINK_RE = re.compile(
    r"\.\./[A-Za-z](?:\.md)?/?#[^\s)\]]+"
)

YEAR_RE = re.compile(r"\b(?:17|18|19|20)\d{2}\b")

SKIP_FILES = {
    "index.md",
    "README.md",
    "READ.md",
    "CONTRIBUTING.md",
    "mkdocs.yml",
}

SEVERITY_ORDER = {
    "HIGH": 0,
    "MEDIUM": 1,
    "LOW": 2,
}

REGRESSION_CATEGORIES = {
    "unclosed-html-tag",
    "orphan-closing-html-tag",
    "crossed-html-tags",
    "suspicious-long-heading",
    "sentence-like-heading",
    "embedded-heading-inside-entry",
}


# -----------------------------------------------------------------------------
# Data models
# -----------------------------------------------------------------------------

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

    # Enhanced diagnostics for malformed HTML.
    opening_tag: str = ""
    opening_offset: int = -1
    opening_column: int = -1
    before_opening: str = ""
    after_opening: str = ""
    citation_line: str = "no"
    contains_year: str = "no"
    opens_on_blockquote: str = "no"
    subsequent_same_tag_opens: int = 0
    subsequent_same_tag_closes: int = 0
    entry_has_html_conflict: str = "no"


@dataclass
class Entry:
    file: Path
    headword: str
    heading_line: int
    start_line: int
    end_line: int
    text: str
    lines: list[str]


@dataclass
class OpenTag:
    tag: str
    absolute_line: int
    source_line: str
    offset: int
    column: int
    matched: bool = False


# -----------------------------------------------------------------------------
# General helpers
# -----------------------------------------------------------------------------

def normalise_sort_key(value: str) -> str:
    plain = re.sub(r"<[^>]+>", "", value)
    plain = unicodedata.normalize("NFKD", plain)
    plain = plain.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def compact_context(value: str, limit: int = 220) -> str:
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


def relative_line_details(entry: Entry, offset: int) -> tuple[int, int, str]:
    """Return absolute line, zero-based column, and complete source line."""
    relative_line_index = line_number(entry.text, offset) - 1
    absolute_line = entry.start_line + relative_line_index

    line_start = entry.text.rfind("\n", 0, offset) + 1
    line_end = entry.text.find("\n", offset)
    if line_end == -1:
        line_end = len(entry.text)

    source_line = entry.text[line_start:line_end]
    column = offset - line_start
    return absolute_line, column, source_line


# -----------------------------------------------------------------------------
# HTML analysis
# -----------------------------------------------------------------------------

def inspect_html(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []
    stack: list[OpenTag] = []
    conflict_detected = False

    for match in HTML_TAG_RE.finditer(entry.text):
        closing = bool(match.group(1))
        tag = match.group(2).lower()
        absolute_line, column, source_line = relative_line_details(entry, match.start())

        if not closing:
            stack.append(
                OpenTag(
                    tag=tag,
                    absolute_line=absolute_line,
                    source_line=source_line,
                    offset=match.start(),
                    column=column,
                )
            )
            continue

        if stack and stack[-1].tag == tag:
            stack.pop()
            continue

        # Search backwards for a matching open tag. A match below the stack top
        # indicates crossed/non-nested HTML.
        matching_index = next(
            (
                index
                for index in range(len(stack) - 1, -1, -1)
                if stack[index].tag == tag
            ),
            None,
        )

        if matching_index is not None:
            conflict_detected = True
            intervening = [item.tag for item in stack[matching_index + 1 :]]

            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="crossed-html-tags",
                    file=entry.file.name,
                    headword=entry.headword,
                    line=absolute_line,
                    message=(
                        f"Closing </{tag}> crosses open tag(s): "
                        + ", ".join(f"<{item}>" for item in intervening)
                    ),
                    context=compact_context(source_line),
                    suggested_action=(
                        "Review tag order within this entry; do not automatically "
                        "delete either tag."
                    ),
                    safe_automatic_fix="no",
                    opening_tag=tag,
                    opening_offset=stack[matching_index].offset,
                    opening_column=stack[matching_index].column,
                    before_opening=compact_context(
                        stack[matching_index].source_line[: stack[matching_index].column]
                    ),
                    after_opening=compact_context(
                        stack[matching_index].source_line[stack[matching_index].column :]
                    ),
                    opens_on_blockquote=(
                        "yes"
                        if stack[matching_index].source_line.lstrip().startswith(">")
                        else "no"
                    ),
                    entry_has_html_conflict="yes",
                )
            )

            # Remove the matched opener but leave intervening tags active so they
            # can still be reported as reaching the entry boundary.
            del stack[matching_index]
        else:
            conflict_detected = True
            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="orphan-closing-html-tag",
                    file=entry.file.name,
                    headword=entry.headword,
                    line=absolute_line,
                    message=(
                        f"Unexpected closing tag </{tag}> with no matching open "
                        "tag in the entry."
                    ),
                    context=compact_context(source_line),
                    suggested_action=(
                        "Check whether an opening tag is missing or the closing "
                        "tag is stray."
                    ),
                    safe_automatic_fix="no",
                    opening_tag=tag,
                    entry_has_html_conflict="yes",
                )
            )

    unclosed_count = len(stack)

    for open_tag in stack:
        source_line = open_tag.source_line
        stripped_line = source_line.lstrip()

        before_opening = source_line[: open_tag.column]
        after_opening = source_line[open_tag.column :]

        opens_on_blockquote = stripped_line.startswith(">")
        contains_year = bool(YEAR_RE.search(source_line))

        # A citation-like line normally begins as a blockquote and contains either
        # a year or a parenthesised comma-delimited source string.
        citation_line = opens_on_blockquote and (
            contains_year
            or bool(re.search(r"\([^)]*,[^)]*", source_line))
            or bool(re.search(r"\*\([^)]*", source_line))
        )

        tag_text_length = len(f"<{open_tag.tag}>")
        text_after_opening = entry.text[open_tag.offset + tag_text_length :]
        same_line_after_opening = source_line[open_tag.column + tag_text_length :]

        subsequent_same_tag_opens = len(
            re.findall(
                rf"<\s*{re.escape(open_tag.tag)}\b[^>]*>",
                text_after_opening,
                flags=re.IGNORECASE,
            )
        )
        subsequent_same_tag_closes = len(
            re.findall(
                rf"<\s*/\s*{re.escape(open_tag.tag)}\s*>",
                text_after_opening,
                flags=re.IGNORECASE,
            )
        )

        same_line_tag_opens = len(
            re.findall(
                rf"<\s*{re.escape(open_tag.tag)}\b[^>]*>",
                same_line_after_opening,
                flags=re.IGNORECASE,
            )
        )
        same_line_tag_closes = len(
            re.findall(
                rf"<\s*/\s*{re.escape(open_tag.tag)}\s*>",
                same_line_after_opening,
                flags=re.IGNORECASE,
            )
        )

        severity = (
            "HIGH"
            if open_tag.tag in {"i", "b", "em", "strong"}
            else "MEDIUM"
        )

        # This is deliberately strict. A candidate must be the only unmatched tag
        # in the entry, open on a citation-like blockquote, have no HTML conflict,
        # and have no later same-type open/close tags after its exact position.
        safe_candidate = (
            unclosed_count == 1
            and not conflict_detected
            and open_tag.tag == "i"
            and opens_on_blockquote
            and citation_line
            and subsequent_same_tag_opens == 0
            and subsequent_same_tag_closes == 0
            and same_line_tag_opens == 0
            and same_line_tag_closes == 0
        )

        findings.append(
            Finding(
                severity=severity,
                category="unclosed-html-tag",
                file=entry.file.name,
                headword=entry.headword,
                line=open_tag.absolute_line,
                message=(
                    f"Unclosed <{open_tag.tag}> reaches the end of the dictionary "
                    "entry."
                ),
                context=compact_context(source_line),
                suggested_action=(
                    f"Inspect the citation line and close <{open_tag.tag}> at the "
                    "end of its intended formatting span. At minimum, close it "
                    "before the next ### entry."
                ),
                safe_automatic_fix="candidate" if safe_candidate else "no",
                opening_tag=open_tag.tag,
                opening_offset=open_tag.offset,
                opening_column=open_tag.column,
                before_opening=compact_context(before_opening),
                after_opening=compact_context(after_opening),
                citation_line="yes" if citation_line else "no",
                contains_year="yes" if contains_year else "no",
                opens_on_blockquote="yes" if opens_on_blockquote else "no",
                subsequent_same_tag_opens=subsequent_same_tag_opens,
                subsequent_same_tag_closes=subsequent_same_tag_closes,
                entry_has_html_conflict="yes" if conflict_detected else "no",
            )
        )

    return findings


# -----------------------------------------------------------------------------
# Heading analysis
# -----------------------------------------------------------------------------

def inspect_heading(
    entry: Entry,
    previous: Entry | None,
    following: Entry | None,
) -> list[Finding]:
    findings: list[Finding] = []
    heading = entry.headword
    words = re.findall(r"\b\S+\b", heading)
    sentence_punctuation = bool(re.search(r"[.!?;:]", heading))

    if len(heading) >= 120 or len(words) >= 12:
        findings.append(
            Finding(
                severity=(
                    "HIGH"
                    if len(heading) >= 160 or len(words) >= 18
                    else "MEDIUM"
                ),
                category="suspicious-long-heading",
                file=entry.file.name,
                headword=heading,
                line=entry.heading_line,
                message=(
                    f"Heading has {len(heading)} characters and {len(words)} words."
                ),
                context=compact_context(heading),
                suggested_action=(
                    "Check whether quotation/prose was accidentally prefixed "
                    "with ###."
                ),
                safe_automatic_fix="no",
            )
        )

    if sentence_punctuation and len(words) >= 8:
        findings.append(
            Finding(
                severity="MEDIUM",
                category="sentence-like-heading",
                file=entry.file.name,
                headword=heading,
                line=entry.heading_line,
                message=(
                    "Heading contains sentence punctuation and at least eight words."
                ),
                context=compact_context(heading),
                suggested_action=(
                    "Check whether this should be blockquote text beginning with > "
                    "rather than a headword."
                ),
                safe_automatic_fix="no",
            )
        )

    current_key = normalise_sort_key(heading)
    previous_key = normalise_sort_key(previous.headword) if previous else ""
    following_key = normalise_sort_key(following.headword) if following else ""

    # This is a low-priority heuristic, not proof of corruption.
    if previous_key and following_key and previous_key <= following_key:
        if current_key < previous_key or current_key > following_key:
            findings.append(
                Finding(
                    severity="LOW",
                    category="alphabetical-outlier-heading",
                    file=entry.file.name,
                    headword=heading,
                    line=entry.heading_line,
                    message=(
                        "Heading sorts outside neighbouring entries: "
                        f"'{previous.headword}' / '{following.headword}'."
                    ),
                    context=compact_context(heading),
                    suggested_action=(
                        "Review alphabetical placement and whether this is genuine "
                        "headword text."
                    ),
                    safe_automatic_fix="no",
                )
            )

    return findings


# -----------------------------------------------------------------------------
# Historical backtick / inline-code analysis
# -----------------------------------------------------------------------------

def inspect_backticks(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []

    for line_index, source_line in enumerate(entry.lines, start=entry.start_line):
        if source_line.lstrip().startswith("```"):
            continue

        backtick_count = source_line.count("`")
        if backtick_count % 2 == 1:
            findings.append(
                Finding(
                    severity="LOW",
                    category="unmatched-backtick-line",
                    file=entry.file.name,
                    headword=entry.headword,
                    line=line_index,
                    message=(
                        f"Line contains an odd number ({backtick_count}) of backticks."
                    ),
                    context=compact_context(source_line),
                    suggested_action=(
                        "Review historical quotation punctuation; do not globally "
                        "replace backticks."
                    ),
                    safe_automatic_fix="no",
                )
            )

        for match in INLINE_CODE_RE.finditer(source_line):
            content = match.group(1)
            if len(content.split()) >= 4 or re.search(r"[,;.!?]", content):
                findings.append(
                    Finding(
                        severity="LOW",
                        category="prose-parsed-as-inline-code",
                        file=entry.file.name,
                        headword=entry.headword,
                        line=line_index,
                        message=(
                            "Backtick-delimited span looks like prose rather than code."
                        ),
                        context=compact_context(content),
                        suggested_action=(
                            "CSS currently neutralises presentation; review only if "
                            "source normalisation is intended."
                        ),
                        safe_automatic_fix="no",
                    )
                )

    return findings


# -----------------------------------------------------------------------------
# Entry-boundary / embedded-heading analysis
# -----------------------------------------------------------------------------

def inspect_entry_boundary(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []

    for match in ANY_HEADING_RE.finditer(entry.text):
        # The entry's own ### heading starts at offset zero.
        if match.start() == 0:
            continue

        level = match.group(1)
        title = match.group(2)

        # Internal h4-h6 headings may be legitimate. Flag only h1-h3 because they
        # can indicate a missing/accidental entry boundary.
        if level not in {"#", "##", "###"}:
            continue

        absolute_line = entry.start_line + line_number(entry.text, match.start()) - 1
        findings.append(
            Finding(
                severity="MEDIUM",
                category="embedded-heading-inside-entry",
                file=entry.file.name,
                headword=entry.headword,
                line=absolute_line,
                message=f"Found embedded {level} heading inside an entry: {title}",
                context=compact_context(title),
                suggested_action=(
                    "Check whether the heading marks a missing entry boundary or "
                    "is accidental prose markup."
                ),
                safe_automatic_fix="no",
            )
        )

    return findings


# -----------------------------------------------------------------------------
# Legacy relative-link analysis
# -----------------------------------------------------------------------------

def inspect_legacy_links(entry: Entry) -> list[Finding]:
    findings: list[Finding] = []

    for line_index, source_line in enumerate(entry.lines, start=entry.start_line):
        for match in LEGACY_RELATIVE_LINK_RE.finditer(source_line):
            findings.append(
                Finding(
                    severity="LOW",
                    category="legacy-relative-link",
                    file=entry.file.name,
                    headword=entry.headword,
                    line=line_index,
                    message=f"Legacy letter-level target remains: {match.group(0)}",
                    context=compact_context(source_line),
                    suggested_action=(
                        "Resolve using scripts/resolve_legacy_links.py or editorial "
                        "review."
                    ),
                    safe_automatic_fix="candidate",
                )
            )

    return findings


# -----------------------------------------------------------------------------
# Per-file audit
# -----------------------------------------------------------------------------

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


# -----------------------------------------------------------------------------
# Reporting
# -----------------------------------------------------------------------------

def summarise(findings: Iterable[Finding]) -> dict:
    findings = list(findings)
    by_severity = Counter(item.severity for item in findings)
    by_category = Counter(item.category for item in findings)
    by_file = Counter(item.file for item in findings)
    safe_candidates = sum(
        item.safe_automatic_fix == "candidate" for item in findings
    )
    affected_entries = len({(item.file, item.headword) for item in findings})

    return {
        "total_findings": len(findings),
        "affected_entries": affected_entries,
        "safe_fix_candidates": safe_candidates,
        "by_severity": dict(
            sorted(
                by_severity.items(),
                key=lambda item: SEVERITY_ORDER.get(item[0], 99),
            )
        ),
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
        "opening_tag",
        "opening_offset",
        "opening_column",
        "before_opening",
        "after_opening",
        "citation_line",
        "contains_year",
        "opens_on_blockquote",
        "subsequent_same_tag_opens",
        "subsequent_same_tag_closes",
        "entry_has_html_conflict",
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
            regressions.append(
                f"{severity} findings increased from {before} to {now}"
            )

    current_categories = current.get("by_category", {})
    baseline_categories = baseline.get("by_category", {})

    for category in REGRESSION_CATEGORIES:
        now = int(current_categories.get(category, 0))
        before = int(baseline_categories.get(category, 0))
        if now > before:
            regressions.append(
                f"{category} increased from {before} to {now}"
            )

    return regressions


# -----------------------------------------------------------------------------
# Command-line entry point
# -----------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit NZDC dictionary Markdown without modifying it."
    )
    parser.add_argument(
        "--docs",
        default="docs",
        help="MkDocs source directory (default: docs)",
    )
    parser.add_argument(
        "--csv",
        default="dictionary-markup-audit.csv",
        help="CSV report path",
    )
    parser.add_argument(
        "--json",
        default="dictionary-markup-summary.json",
        help="JSON summary path",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Print summary without writing CSV/JSON reports",
    )
    parser.add_argument(
        "--baseline",
        help="Compare current findings with a saved JSON baseline",
    )
    parser.add_argument(
        "--write-baseline",
        help="Write current summary to this baseline JSON path",
    )
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Return exit code 1 if HIGH/MEDIUM or key categories increase",
    )
    parser.add_argument(
        "--exclude-legacy-links",
        action="store_true",
        help="Omit legacy-link findings when focusing on rendering integrity",
    )
    parser.add_argument(
        "--rendering-only",
        action="store_true",
        help=(
            "Include only rendering-critical HTML/heading findings; exclude "
            "backticks, inline-code prose, alphabetical outliers, and links"
        ),
    )

    args = parser.parse_args()

    docs = Path(args.docs)
    if not docs.is_dir():
        print(
            f"ERROR: {docs}/ was not found. Run from the repository root.",
            file=sys.stderr,
        )
        return 2

    findings: list[Finding] = []

    for path in sorted(docs.glob("*.md")):
        if path.name in SKIP_FILES:
            continue
        findings.extend(audit_file(path))

    if args.exclude_legacy_links:
        findings = [
            finding
            for finding in findings
            if finding.category != "legacy-relative-link"
        ]

    if args.rendering_only:
        rendering_categories = {
            "unclosed-html-tag",
            "orphan-closing-html-tag",
            "crossed-html-tags",
            "suspicious-long-heading",
            "sentence-like-heading",
            "embedded-heading-inside-entry",
        }
        findings = [
            finding
            for finding in findings
            if finding.category in rendering_categories
        ]

    findings.sort(
        key=lambda finding: (
            SEVERITY_ORDER.get(finding.severity, 99),
            finding.file.lower(),
            finding.line,
            finding.category,
        )
    )

    summary = summarise(findings)
    print_summary(summary)

    if not args.summary_only:
        write_csv(Path(args.csv), findings)
        Path(args.json).write_text(
            json.dumps(summary, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"CSV report: {args.csv}")
        print(f"JSON summary: {args.json}")

    if args.write_baseline:
        Path(args.write_baseline).write_text(
            json.dumps(summary, indent=2) + "\n",
            encoding="utf-8",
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
