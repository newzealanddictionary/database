#!/usr/bin/env python3

"""
Dry-run audit for proposed NZDC dictionary normalisations.

NO FILES ARE MODIFIED.

Tests:

    Maori -> Māori
    maori -> māori

but NOT on Markdown blockquote lines beginning with >.

Also identifies:

    <i/>  -> </i>
    <i /> -> </i>

The HTML correction is considered valid everywhere,
including quotations.

Backticks are deliberately ignored.

Run from repository root:

    python scripts/normalise-dictionary-test.py

Optional detailed CSV:

    python scripts/normalise-dictionary-test.py \
        --report dictionary-normalisation-review.csv
"""

from pathlib import Path
from collections import Counter
import argparse
import csv
import re


DOCS = Path("docs")

EXCLUDE = {
    "index.md",
    "README.md",
    "READ.md",
    "CONTRIBUTING.md",
}


MAORI_UPPER = re.compile(
    r"\bMaori\b"
)

MAORI_LOWER = re.compile(
    r"\bmaori\b"
)

BAD_I_CLOSE = re.compile(
    r"<i\s*/>",
    re.IGNORECASE,
)


def is_blockquote(line):

    return line.lstrip().startswith(">")


def compact(text, limit=240):

    text = text.strip()

    if len(text) <= limit:
        return text

    return (
        text[:limit - 1]
        + "…"
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--report",
        default=(
            "dictionary-normalisation-review.csv"
        ),
        help=(
            "CSV report documenting proposed "
            "normalisations."
        ),
    )

    args = parser.parse_args()


    totals = Counter()

    findings = []


    for path in sorted(
        DOCS.glob("*.md")
    ):

        if path.name in EXCLUDE:
            continue


        lines = path.read_text(
            encoding="utf-8-sig"
        ).splitlines()


        for line_number, line in enumerate(
            lines,
            1
        ):

            quoted = is_blockquote(
                line
            )


            # -----------------------------------------
            # Maori
            # -----------------------------------------

            for match in MAORI_UPPER.finditer(
                line
            ):

                if quoted:

                    action = "PRESERVE"

                    replacement = "Maori"

                    reason = (
                        "Historical Markdown "
                        "blockquote."
                    )

                    totals[
                        "Maori preserved"
                    ] += 1

                else:

                    action = "CHANGE"

                    replacement = "Māori"

                    reason = (
                        "Editorial/non-quotation "
                        "text."
                    )

                    totals[
                        "Maori -> Māori"
                    ] += 1


                findings.append(
                    {
                        "file": path.name,
                        "line": line_number,
                        "type": "Maori",
                        "action": action,
                        "original": "Maori",
                        "replacement": replacement,
                        "reason": reason,
                        "context": compact(line),
                    }
                )


            # -----------------------------------------
            # maori
            # -----------------------------------------

            for match in MAORI_LOWER.finditer(
                line
            ):

                if quoted:

                    action = "PRESERVE"

                    replacement = "maori"

                    reason = (
                        "Historical Markdown "
                        "blockquote."
                    )

                    totals[
                        "maori preserved"
                    ] += 1

                else:

                    action = "CHANGE"

                    replacement = "māori"

                    reason = (
                        "Editorial/non-quotation "
                        "text."
                    )

                    totals[
                        "maori -> māori"
                    ] += 1


                findings.append(
                    {
                        "file": path.name,
                        "line": line_number,
                        "type": "maori",
                        "action": action,
                        "original": "maori",
                        "replacement": replacement,
                        "reason": reason,
                        "context": compact(line),
                    }
                )


            # -----------------------------------------
            # malformed italic closing tag
            # -----------------------------------------

            for match in BAD_I_CLOSE.finditer(
                line
            ):

                findings.append(
                    {
                        "file": path.name,
                        "line": line_number,
                        "type": "italic-close",
                        "action": "CHANGE",
                        "original": match.group(0),
                        "replacement": "</i>",
                        "reason": (
                            "Malformed HTML closing "
                            "tag."
                        ),
                        "context": compact(line),
                    }
                )

                totals[
                    "malformed italic close"
                ] += 1


    # ---------------------------------------------
    # CSV report
    # ---------------------------------------------

    fields = [
        "file",
        "line",
        "type",
        "action",
        "original",
        "replacement",
        "reason",
        "context",
    ]


    with open(
        args.report,
        "w",
        encoding="utf-8",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()

        writer.writerows(
            findings
        )


    # ---------------------------------------------
    # Console summary
    # ---------------------------------------------

    print()
    print(
        "=== NZDC NORMALISATION DRY RUN ==="
    )

    print()

    print(
        "Editorial/non-quotation changes:"
    )

    print(
        "  Maori -> Māori:",
        totals[
            "Maori -> Māori"
        ]
    )

    print(
        "  maori -> māori:",
        totals[
            "maori -> māori"
        ]
    )


    print()

    print(
        "Historical quotation spellings "
        "preserved:"
    )

    print(
        "  Maori:",
        totals[
            "Maori preserved"
        ]
    )

    print(
        "  maori:",
        totals[
            "maori preserved"
        ]
    )


    print()

    print(
        "HTML repairs proposed:"
    )

    print(
        "  <i/> / <i /> -> </i>:",
        totals[
            "malformed italic close"
        ]
    )


    print()

    print(
        "Total report rows:",
        len(findings)
    )

    print(
        "Report:",
        args.report
    )


    print()
    print(
        "Backticks were NOT inspected "
        "or modified."
    )

    print()

    print(
        "DRY RUN ONLY."
    )

    print(
        "No Markdown files were changed."
    )


if __name__ == "__main__":
    main()