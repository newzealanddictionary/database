#!/usr/bin/env python3
"""Detect and optionally repair likely mistyped duplicate <i> openings.

DRY RUN (no Markdown changes):
    python scripts/fix-duplicate-html-openings.py

WRITE MODE REQUIRES EXPLICIT APPROVAL FILE:
    python scripts/fix-duplicate-html-openings.py --write

Default approval file:
    duplicate-html-approved.csv

Approval CSV schema:
    file,line
    all-ari.md,880
    b-bla.md,3065

Only a candidate that is BOTH classified READY by this script AND present in the
approval CSV can be written. Unapproved READY candidates are reported as
UNAPPROVED. REVIEW and SKIP candidates can never be written.
"""

from __future__ import annotations
import argparse
import csv
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

PATTERN = re.compile(r"<i>(?P<text>[^<\n]{2,160})<i>", re.IGNORECASE)
OPEN_I = re.compile(r"<\s*i\b[^>]*>", re.IGNORECASE)
CLOSE_I = re.compile(r"<\s*/\s*i\s*>", re.IGNORECASE)
HEADING = re.compile(r"^###\s+(.+?)\s*$")

@dataclass
class Candidate:
    file: str
    line: int
    headword: str
    between_tags: str
    status: str
    approved: str
    reason: str
    original_line: str
    proposed_line: str


def imbalance(text: str) -> int:
    return len(OPEN_I.findall(text)) - len(CLOSE_I.findall(text))


def current_headword(lines: list[str], index: int) -> str:
    for i in range(index, -1, -1):
        m = HEADING.match(lines[i])
        if m:
            return m.group(1).strip()
    return ""


def classify(line: str, match: re.Match) -> tuple[str, str, str]:
    between = match.group("text")
    if len(between.strip()) < 2:
        return "SKIP", "too little text between tags", line
    if "<" in between or ">" in between:
        return "SKIP", "HTML occurs between duplicate openings", line
    if len(between.split()) > 18:
        return "SKIP", "span is too long/prose-like for automatic repair", line

    # Replace exactly the second <i> matched by PATTERN with </i>.
    second_open_start = match.end() - len("<i>")
    proposed = line[:second_open_start] + "</i>" + line[match.end():]

    before_balance = abs(imbalance(line))
    after_balance = abs(imbalance(proposed))
    if after_balance >= before_balance:
        return "SKIP", "replacement does not improve line-level italic balance", proposed

    opens = len(OPEN_I.findall(line))
    closes = len(CLOSE_I.findall(line))
    if opens + closes > 10:
        return "REVIEW", "many other italic tags occur on this line", proposed

    if imbalance(line) > 0:
        return "READY", "second <i> likely mistyped closing </i>; replacement improves balance", proposed

    return "REVIEW", "duplicate opening detected but whole-line balance is not positively open", proposed


def load_approvals(path: Path) -> set[tuple[str, int]]:
    if not path.is_file():
        raise SystemExit(
            f"Approval file not found: {path}\n"
            "Create duplicate-html-approved.csv at repository root with columns: file,line"
        )

    approved: set[tuple[str, int]] = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "file" not in reader.fieldnames or "line" not in reader.fieldnames:
            raise SystemExit("Approval CSV must contain headers: file,line")
        for row in reader:
            filename = (row.get("file") or "").strip()
            raw_line = (row.get("line") or "").strip()
            if not filename and not raw_line:
                continue
            try:
                line_no = int(raw_line)
            except ValueError as exc:
                raise SystemExit(f"Invalid line number in approval CSV: {raw_line!r}") from exc
            approved.add((filename, line_no))
    return approved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default="docs")
    ap.add_argument("--report", default="duplicate-html-openings.csv")
    ap.add_argument("--approved", default="duplicate-html-approved.csv")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    docs = Path(args.docs)
    if not docs.is_dir():
        print("ERROR: docs directory not found; run from repository root.", file=sys.stderr)
        return 2

    # Require approval file even in dry run so report can show approval state.
    approvals = load_approvals(Path(args.approved))

    rows: list[Candidate] = []
    changes: dict[Path, dict[int, str]] = {}
    detected_keys: set[tuple[str, int]] = set()

    for path in sorted(docs.glob("*.md")):
        lines = path.read_text(encoding="utf-8-sig", errors="strict").splitlines()
        for idx, line in enumerate(lines):
            matches = list(PATTERN.finditer(line))
            if not matches:
                continue

            key = (path.name, idx + 1)
            detected_keys.add(key)
            is_approved = key in approvals

            if len(matches) > 1:
                for m in matches:
                    rows.append(Candidate(
                        path.name, idx + 1, current_headword(lines, idx),
                        m.group("text"), "REVIEW", "yes" if is_approved else "no",
                        "multiple duplicate-opening patterns occur on this line",
                        line, ""
                    ))
                continue

            m = matches[0]
            status, reason, proposed = classify(line, m)
            report_status = status
            if status == "READY" and not is_approved:
                report_status = "UNAPPROVED"
                reason = "READY candidate, but not present in approval CSV"

            rows.append(Candidate(
                path.name, idx + 1, current_headword(lines, idx),
                m.group("text"), report_status, "yes" if is_approved else "no",
                reason, line, proposed
            ))

            if status == "READY" and is_approved:
                changes.setdefault(path, {})[idx] = proposed

    # Detect stale/mistyped approvals that no longer correspond to a candidate line.
    stale_approvals = sorted(approvals - detected_keys)

    with Path(args.report).open("w", encoding="utf-8", newline="") as f:
        fields = [
            "file", "line", "headword", "between_tags", "status", "approved",
            "reason", "original_line", "proposed_line"
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow(asdict(row))

    approved_ready = sum(r.status == "READY" and r.approved == "yes" for r in rows)
    unapproved = sum(r.status == "UNAPPROVED" for r in rows)
    review = sum(r.status == "REVIEW" for r in rows)
    skipped = sum(r.status == "SKIP" for r in rows)

    print("=== DUPLICATE <i> OPENING AUDIT ===")
    print(f"Candidates found: {len(rows)}")
    print(f"Approved READY repairs: {approved_ready}")
    print(f"READY but unapproved: {unapproved}")
    print(f"REVIEW: {review}")
    print(f"SKIP: {skipped}")
    print(f"Approval rows loaded: {len(approvals)}")
    print(f"Stale/unmatched approvals: {len(stale_approvals)}")
    print(f"Report: {args.report}")

    if stale_approvals:
        print("\nWARNING: approval rows not matched to a current duplicate-opening candidate:")
        for filename, line_no in stale_approvals[:30]:
            print(f"  {filename}:{line_no}")
        if len(stale_approvals) > 30:
            print(f"  ... plus {len(stale_approvals) - 30} more")

    print("\nApproved READY examples:")
    shown = 0
    for row in rows:
        if row.status == "READY" and row.approved == "yes":
            print()
            print(f"READY {row.file}:{row.line} | {row.headword}")
            print(f"  BETWEEN: {row.between_tags}")
            print(f"  BEFORE: {row.original_line[:300]}")
            print(f"  AFTER : {row.proposed_line[:300]}")
            shown += 1
            if shown >= 12:
                break

    if not args.write:
        print("\nDRY RUN ONLY. No Markdown files changed.")
        print("Only approved READY rows would be changed by --write.")
        return 0

    if stale_approvals:
        print(
            "\nREFUSING WRITE: approval CSV contains stale/unmatched rows. "
            "Review line numbers/candidates first.",
            file=sys.stderr,
        )
        return 2

    if approved_ready == 0:
        print("No approved READY repairs to write.")
        return 0

    changed = 0
    for path, replacements in changes.items():
        lines = path.read_text(encoding="utf-8-sig", errors="strict").splitlines(keepends=True)
        for idx, proposed_no_newline in replacements.items():
            old = lines[idx]
            newline = "\r\n" if old.endswith("\r\n") else "\n" if old.endswith("\n") else ""
            current_no_newline = old[:-len(newline)] if newline else old

            # Re-evaluate immediately before write to ensure source still matches a READY pattern.
            matches = list(PATTERN.finditer(current_no_newline))
            if len(matches) != 1:
                print(f"REFUSING WRITE: {path.name}:{idx+1} no longer has exactly one candidate", file=sys.stderr)
                return 2
            status, reason, fresh_proposed = classify(current_no_newline, matches[0])
            if status != "READY":
                print(f"REFUSING WRITE: {path.name}:{idx+1} no longer READY: {reason}", file=sys.stderr)
                return 2
            if fresh_proposed != proposed_no_newline:
                print(f"REFUSING WRITE: {path.name}:{idx+1} proposed edit changed since scan", file=sys.stderr)
                return 2

            lines[idx] = fresh_proposed + newline
            changed += 1
            print(f"UPDATE {path.name}:{idx+1}")

        path.write_text("".join(lines), encoding="utf-8")

    print(f"\nRepairs written: {changed}")
    print("Next: rerun audit-dictionary-markup.py --rendering-only and inspect git diff before committing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
