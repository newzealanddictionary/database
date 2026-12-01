#!/usr/bin/env python3

"""
Fix malformed self-closing italic tags in NZDC Markdown.

Replaces:

    <i/>
    <i />
    <I/>
    <I />

with:

    </i>

Nothing else is modified.

Dry run:
    python scripts/fix-malformed-i-close.py

Apply:
    python scripts/fix-malformed-i-close.py --write
"""

from pathlib import Path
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


# Matches:
#
# <i/>
# <i />
# <I/>
# <I />
#
BAD_I_CLOSE = re.compile(
    r"<i\s*/>",
    re.IGNORECASE,
)


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Replace malformed <i/> italic "
            "closing tags with </i>."
        )
    )

    parser.add_argument(
        "--write",
        action="store_true",
        help=(
            "Apply changes. "
            "Default is dry run."
        ),
    )

    parser.add_argument(
        "--report",
        default="malformed-i-close-report.csv",
        help="CSV report filename.",
    )

    args = parser.parse_args()


    findings = []

    affected_files = set()

    total_matches = 0


    for path in sorted(
        DOCS.glob("*.md")
    ):

        if path.name in EXCLUDE:
            continue


        original = path.read_text(
            encoding="utf-8-sig"
        )


        lines = original.splitlines(
            keepends=True
        )

        revised_lines = []


        for line_number, line in enumerate(
            lines,
            1
        ):

            matches = list(
                BAD_I_CLOSE.finditer(line)
            )


            if not matches:

                revised_lines.append(
                    line
                )

                continue


            affected_files.add(
                path.name
            )


            for match in matches:

                total_matches += 1

                findings.append(
                    {
                        "file": path.name,
                        "line": line_number,
                        "original_tag": (
                            match.group(0)
                        ),
                        "replacement": "</i>",
                        "context": (
                            line.strip()[:300]
                        ),
                    }
                )


            revised_line = (
                BAD_I_CLOSE.sub(
                    "</i>",
                    line
                )
            )

            revised_lines.append(
                revised_line
            )


        revised = "".join(
            revised_lines
        )


        if (
            args.write
            and revised != original
        ):

            path.write_text(
                revised,
                encoding="utf-8"
            )


    # ---------------------------------------------
    # Report
    # ---------------------------------------------

    fields = [
        "file",
        "line",
        "original_tag",
        "replacement",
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
    # Summary
    # ---------------------------------------------

    print()
    print(
        "=== NZDC MALFORMED </i> AUDIT ==="
    )

    print(
        "Malformed tags found:",
        total_matches
    )

    print(
        "Files affected:",
        len(affected_files)
    )

    print(
        "Report:",
        args.report
    )


    if findings:

        print()
        print(
            "First examples:"
        )

        for item in findings[:20]:

            print()

            print(
                "{}:{} | {} -> {}".format(
                    item["file"],
                    item["line"],
                    item["original_tag"],
                    item["replacement"],
                )
            )

            print(
                " ",
                item["context"]
            )


    if args.write:

        print()
        print(
            "Changes written."
        )

        print(
            "Next: rerun the rendering "
            "integrity audit."
        )

    else:

        print()
        print(
            "DRY RUN ONLY."
        )

        print(
            "No Markdown files changed."
        )


if __name__ == "__main__":
    main()