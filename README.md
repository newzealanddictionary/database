# New Zealand Dictionary Centre Database: Developer Guide

This repository implements the New Zealand Dictionary Centre (NZDC) database as a **static, Git-backed dictionary website**. It deliberately avoids a conventional runtime database: Markdown files are the canonical content store, Git provides versioning and editorial history, MkDocs generates the site, Lunr provides client-side search, and GitHub Actions builds and deploys the published site to GitHub Pages.

This guide is aimed at a co-developer comfortable with Python, computational linguistics, corpus processing, regular expressions, Git, and command-line tooling.

---

## 1. Architecture at a glance

```text
Markdown dictionary corpus (docs/*.md)
            |
            v
        MkDocs build
            |
            +----> static HTML/CSS/navigation
            |
            +----> MkDocs search_index.json
                          |
                          v
             scripts/build-search-index.mjs
                          |
                          v
               weighted Lunr index
                          |
                          v
        search-overrides/worker.js + main.js
                          |
                          v
                    static site/
                          |
                          v
              GitHub Actions / Pages
```

There is **no application server and no production database**. Once built, the public site consists entirely of static assets.

### Design principles

- Markdown is the human-readable source of truth.
- Git is the change history and de facto content backend.
- Builds must be reproducible from `main`.
- Generated files should not be edited manually.
- Search is built at deployment time, not reconstructed in each visitor's browser.
- Corpus transformations should be scripted, conservative, auditable, and committed separately from UI changes.

---

## 2. Repository structure

The important source structure is approximately:

```text
.
├── .github/
│   └── workflows/
│       └── deploy.yml
├── custom_theme/
├── docs/
│   ├── index.md
│   ├── extra.css
│   ├── js/
│   │   ├── nzdc-navigation.js
│   │   └── search-label.js
│   └── *.md                  # dictionary content
├── scripts/
│   ├── build-search-index.mjs
│   ├── audit-html-tags.py
│   ├── fix-simple-html-tags.py
│   └── other corpus-maintenance scripts
├── search-overrides/
│   ├── main.js
│   └── worker.js
├── mkdocs.yml
├── package.json
├── package-lock.json
├── requirements.txt
└── README.md / READ.md
```

### Generated directories/files

The following are build products or local dependencies and should normally be ignored by Git:

```text
site/
node_modules/
__pycache__/
*.pyc
mkdocs-build.log
cross-reference-report*.txt
html-tag-audit*.txt
```

Recommended `.gitignore` entries:

```text
site/
node_modules/
__pycache__/
*.pyc
mkdocs-build.log
cross-reference-report*.txt
html-tag-audit*.txt
```

---

## 3. Dictionary content model

Dictionary content lives under `docs/` as Markdown.

At present, content may be organised as alphabetic range files (for example `c-chi.md`, `chi-con.md`, `con-cyp.md`). A future simplification may return to one file per letter (`A.md` through `Z.md`). The search architecture supports either model; cross-reference migration must accompany any filename restructuring.

### Heading conventions

Use:

```markdown
## C: C–chi

### couch grass
```

- `##` identifies the page/range.
- `###` identifies an individual dictionary headword.
- Do not introduce arbitrary `###` headings inside definitions or quotations: MkDocs treats them as dictionary sections and search records.

### Typical entry

```markdown
### couch grass

noun. A definition of the entry.

> **AUTHOR** Historical quotation showing the term in context. *(1922, Source title, 1/209)*
```

Quotation paragraphs should start with `>` so they render as blockquotes and retain semantic separation from definitions.

### Inline markup

Historical source material contains legacy HTML such as:

```html
<i>...</i>
<b>...</b>
```

These tags must balance within an entry. Unclosed `<i>` tags are particularly damaging because browser formatting can bleed into all following entries.

The corpus also contains historical backticks used as quotation punctuation. Markdown may interpret those as inline code. `docs/extra.css` intentionally neutralises inline-code styling inside dictionary prose rather than globally rewriting historical punctuation.

---

## 4. Adding or editing an entry

### Start from the latest `main`

```bash
git switch main
git pull origin main
git status
```

Prefer a clean working tree before editing.

### Find the appropriate source file

For a known target/headword:

```bash
grep -Rin "^### couch grass$" docs
```

For exploratory lookup:

```bash
grep -Rin "^### .*couch" docs
```

Edit the alphabetically appropriate Markdown file and insert the entry in lexical order.

### Before committing

Run a local build:

```bash
python -m mkdocs build --clean
```

For rapid content/UI work:

```bash
python -m mkdocs serve
```

For the production search pipeline, use the full sequence described below.

---

## 5. Cross-references: preferred convention

Links should target the **Markdown source file containing the actual headword**, not a guessed generated URL.

Good:

```markdown
(See c-chi.md#couch-grass)
```

Avoid legacy letter routes such as:

```text
../C#couch-grass
../C/#couch-grass
```

and avoid hard-coded deployment URLs such as `/database/...` or `/nzdc-test/...` inside corpus content.

### Finding a target before linking

```bash
grep -Rin "^### couch grass$" docs
```

If the result is:

```text
docs/c-chi.md:1234:### couch grass
```

use:

```markdown
c-chi.md#couch-grass
```

MkDocs will transform the Markdown source path into the appropriate deployed URL.

### Difficult anchors

Headwords containing parentheses, slashes, semicolons, apostrophes, or other punctuation can produce non-obvious MkDocs anchors. Do not guess when a build reports a missing anchor. Either inspect the generated HTML or add an explicit stable HTML anchor immediately before the headword:

```html
<a id="matuku-moana"></a>
```

```markdown
### matuku(-moana)
```

Then reference `#matuku-moana`.

---

## 6. Corpus integrity and repair scripts

Several Python tools under `scripts/` support conservative corpus maintenance.

### HTML-tag audit

```bash
python scripts/audit-html-tags.py > html-tag-audit.txt
```

This detects malformed `<i>`, `<b>`, `<em>`, `<strong>`, `<sup>`, and `<sub>` structures entry by entry.

### Safe single-tag repair

```bash
python scripts/fix-simple-html-tags.py
```

The default is a dry run. It repairs only cases with exactly one unmatched opening tag and no conflicting closing-tag problem.

Apply only after reviewing the dry run:

```bash
python scripts/fix-simple-html-tags.py --write
```

Re-audit afterwards:

```bash
python scripts/audit-html-tags.py > html-tag-audit-after.txt
```

### Principle for corpus-repair automation

A repair script should:

1. default to dry-run;
2. operate at dictionary-entry scope where possible;
3. report proposed edits;
4. modify only uniquely resolvable cases;
5. leave ambiguous historical/editorial structures untouched;
6. produce an audit/report;
7. be committed separately from unrelated changes.

Avoid broad regular-expression replacements across the corpus without a dry-run and quantitative before/after validation.

---

## 7. Search architecture

MkDocs creates its normal search data during the static build. NZDC then converts this into a weighted Lunr index.

### Build script

```text
scripts/build-search-index.mjs
```

The weighted index gives headwords/titles substantially greater weight than body text/citations. English stemming is disabled because dictionary headwords, historical forms, Māori lexical items, abbreviations, and proper nouns should not be indiscriminately conflated by an English stemmer.

### Search runtime

```text
search-overrides/main.js
search-overrides/worker.js
```

`worker.js` loads the serialised Lunr index and performs search in a Web Worker. `main.js` renders results, ranking, snippets, and highlighting.

These are source files. Do not manually edit generated copies under `site/search/`.

### Full local search test

`mkdocs serve` is useful for ordinary page/UI checks but is not sufficient for validating the final weighted search runtime.

Use:

```bash
python -m mkdocs build --clean
npm run build:search
cp search-overrides/main.js site/search/main.js
cp search-overrides/worker.js site/search/worker.js
python -m http.server 8000 --directory site
```

Then open `http://localhost:8000/`.

Representative search tests include:

```text
Sa
SAB
sabre
sabretooth
sack
Māori
Maori
```

Exact headwords should outrank quotation-only matches; prefix searches should behave sensibly; short terms should not trigger overly broad fuzzy matching.

---

## 8. UI and theme customisation

### CSS

Primary site overrides live in:

```text
docs/extra.css
```

Current responsibilities include:

- NZDC green/gold/charcoal palette;
- fixed title/search panel and independently scrolling navigation;
- search-field styling;
- book icon replacement;
- nested dictionary navigation;
- blockquote styling;
- accidental inline-code neutralisation;
- search-result styling/highlighting;
- suppression of Previous/Next controls.

Avoid repeatedly adding competing selectors for `.wy-side-nav-search`, `.wy-side-scroll`, `.wy-menu-vertical`, or `.wy-nav-side`. Consolidate these layout rules rather than layering new `sticky`, `fixed`, and pixel-height overrides.

### JavaScript UI helpers

```text
docs/js/search-label.js
docs/js/nzdc-navigation.js
```

`search-label.js` changes the search placeholder/ARIA label to “Search dictionary”.

`nzdc-navigation.js` augments the Read the Docs navigation state so dictionary hierarchy can remain visible while browsing a page TOC.

These files must be tracked by Git. A local file that is omitted from Git will appear to work under local MkDocs but will never reach GitHub Pages.

Check:

```bash
git ls-files docs/js/
```

---

## 9. `mkdocs.yml`

There should be one authoritative configuration at repository root:

```text
mkdocs.yml
```

Do not maintain a second `docs/mkdocs.yml`.

Key settings include:

```yaml
site_name: New Zealand Dictionary Centre Database
site_url: https://matty-plumski.github.io/database/
use_directory_urls: true

theme:
  name: readthedocs
  highlightjs: false
  prev_next_buttons_location: none

plugins:
  - search:
      min_search_length: 2
      indexing: sections
      prebuild_index: false

extra_css:
  - extra.css

extra_javascript:
  - js/search-label.js
  - js/nzdc-navigation.js
```

Update `site_url` if the definitive deployment moves to a custom hostname.

If the content model is changed (for example from three range files per letter back to `A.md`–`Z.md`), update `nav:` and migrate cross-references in the same change set.

---

## 10. GitHub Actions deployment

Deployment is defined in:

```text
.github/workflows/deploy.yml
```

The workflow runs on relevant pushes to `main` and supports manual execution through `workflow_dispatch`.

High-level flow:

```text
checkout
  -> install Python dependencies
  -> install Node dependencies
  -> MkDocs build
  -> report link health
  -> build weighted Lunr index
  -> install search runtime overrides
  -> verify generated site
  -> configure Pages
  -> upload static site artifact
  -> deploy artifact to GitHub Pages
```

### Pages permissions

The workflow requires:

```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```

The deploy job uses the `github-pages` environment.

### Link health is diagnostic, not currently fatal

The historical dictionary still contains unresolved legacy cross-references and malformed anchors. Therefore MkDocs currently builds without `--strict`; the workflow captures and counts link warnings rather than failing the whole deployment.

The build step should report metrics such as:

```text
Unrecognised relative links: N
Missing anchors: N
```

This makes legacy link health measurable while preventing historical editorial imperfections from taking the public site offline.

Once the backlog reaches an acceptable state, restoring `mkdocs build --strict` should be reconsidered.

### Concurrency

The workflow uses a Pages concurrency group with `cancel-in-progress: true`. If a newer Pages request arrives while an older build is queued/running, GitHub may cancel the older request. This is expected behaviour; inspect the newest run before treating cancellation as a failure.

### Manual deployment

With GitHub CLI installed/authenticated:

```bash
gh workflow run deploy.yml --ref main
gh run watch
```

List recent runs:

```bash
gh run list --workflow=deploy.yml --limit 5
```

---

## 11. Fork / GitHub Pages configuration

For this fork/repository, first establish the site on the standard GitHub Pages project URL:

```text
https://matty-plumski.github.io/database/
```

The root `mkdocs.yml` should therefore use:

```yaml
site_url: https://matty-plumski.github.io/database/
```

In repository settings:

```text
Settings -> Pages -> Build and deployment -> Source -> GitHub Actions
```

Forks may initially have inherited workflows disabled. Enable them only after reviewing `.github/workflows/deploy.yml`.

After a stable baseline deployment, a custom domain can be configured through GitHub Pages and DNS. A dedicated hostname such as `database.newzealandictionary.io` is operationally simpler than attempting to route only `/database/` from a hostname already serving another site, because DNS operates at hostname level rather than URL-path level.

Before deployment after a fork/rename, search for obsolete hard-coded project paths:

```bash
grep -RIn "nzdc-test" \
  mkdocs.yml docs scripts search-overrides .github \
  --exclude-dir=node_modules
```

---

## 12. Local development environment

### Python

Dependencies are pinned in:

```text
requirements.txt
```

Install:

```bash
python -m pip install -r requirements.txt
```

### Node

Install exactly from the lockfile:

```bash
npm ci
```

Use `npm install` when intentionally updating dependencies and regenerating `package-lock.json`.

### Quick MkDocs preview

```bash
python -m mkdocs serve
```

On Windows, the very large corpus can occasionally trigger live-reload temporary-file locking (`WinError 32`). If that happens, stop the server and use a static build:

```bash
python -m mkdocs build --clean
python -m http.server 8000 --directory site
```

This is also the preferred approach when validating the final generated HTML without live-reload effects.

---

## 13. Routine content-update workflow

For a normal dictionary change:

```bash
git switch main
git pull origin main
git status
```

Edit the appropriate `docs/*.md` file.

Validate:

```bash
python -m mkdocs build --clean
```

Inspect changes:

```bash
git diff --stat
git diff -- docs/FILE.md
```

Commit narrowly:

```bash
git add docs/FILE.md
git commit -m "Add/update dictionary entry for HEADWORD"
git push origin main
```

Then inspect the newest GitHub Actions run and verify the deployed entry/search result.

---

## 14. Developer workflow for structural/corpus changes

For transformations affecting many entries:

1. Start from a clean `main` or dedicated feature branch.
2. Commit a checkpoint before transformation.
3. Write a reproducible Python script under `scripts/`.
4. Make dry-run the default.
5. Record counts before modification.
6. Apply with an explicit `--write` flag.
7. Re-run the audit after modification.
8. Compare entry/citation/headword counts.
9. Inspect representative diffs manually.
10. Build the complete site.
11. Test search and navigation.
12. Commit the transformation script with the transformed corpus.
13. Keep the transformation commit separate from unrelated CSS/theme work.

For corpus linguistics work, treat headings, definitions, editorial annotations, citation metadata, quotations, HTML markup, and cross-reference references as distinct structural layers even though they currently coexist in Markdown.

---

## 15. Known technical debt / considerations

### Legacy cross-references

A substantial number of historical references used the old letter-level convention such as:

```text
../C#couch-grass
```

Many have been repaired, but a residual set remains because some historical targets are ambiguous, compound, editorial, or absent. Do not resolve these using fuzzy matching without human review.

### Split files versus one file per letter

The repository currently uses alphabetic subfiles. Search performance is now good enough that re-merging to `A.md`–`Z.md` is plausible and may simplify long-term maintenance and cross-references.

If this is undertaken:

- merge the **current cleaned files**, not old exports;
- preserve all `###` entries verbatim;
- remove only range-level `##` headings;
- rewrite split-file references deterministically to `LETTER.md#anchor`;
- verify entry and citation counts before/after;
- stress-test S, B, C and M for page size/performance;
- simplify `mkdocs.yml` navigation in the same migration.

### Historical HTML

Legacy `<i>`/`<b>` markup is imperfect. The first safe repair pass corrected 174 simple unmatched tags. Complex multiple-unclosed/orphan-close cases remain and should not be mass-fixed by appending arbitrary closing tags.

### Backticks and inline code

Historical quotation conventions can look like Markdown code delimiters. Presentation is currently corrected in CSS. Do not perform a corpus-wide backtick replacement without an explicit linguistic/editorial analysis.

### Generated search/runtime files

Never edit `site/search/main.js`, `site/search/worker.js`, or `site/search/search_index.json` as source. They are generated/copied during deployment.

### Case sensitivity

GitHub Actions runs on Linux. `N-new.md` and `n-new.md` are different paths even if Windows behaves more forgivingly. Treat source filenames and `mkdocs.yml` references as case-sensitive.

---

## 16. Troubleshooting checklist

### Local works, deployed site differs

Check whether the changed source is tracked and pushed:

```bash
git status
git ls-files PATH
git fetch origin
git diff origin/main -- PATH
```

This has previously caught UI assets that existed locally but were never added to Git.

### Deployed CSS seems stale

Build locally and confirm the generated artifact contains the expected marker:

```bash
python -m mkdocs build --clean
grep -n "EXPECTED CSS COMMENT" site/extra.css
```

After deployment, open `/extra.css` on the published site and verify the same rule exists.

### Search UI differs between local and Pages

Remember that `mkdocs serve` does not exercise the complete weighted search runtime. Use the full production search build sequence in section 7.

### Workflow was cancelled

Check whether a newer Pages run exists. With `cancel-in-progress: true`, the newer run intentionally supersedes the older one.

### Link errors

Build and capture diagnostics:

```bash
python -m mkdocs build --clean 2>&1 | tee mkdocs-build.log
```

Count:

```bash
grep -c "unrecognized relative link" mkdocs-build.log || true
grep -Ec "there is no such anchor|does not contain an anchor" mkdocs-build.log || true
```

### Malformed page-wide italics

Run:

```bash
python scripts/audit-html-tags.py > html-tag-audit.txt
```

Do not globally repair all mismatches. Use conservative entry-scoped transformations.

---

## 17. Deployment checklist

Before a structural release:

- [ ] `main` is current and working tree is understood.
- [ ] `mkdocs.yml` uses the intended `site_url`.
- [ ] All source UI assets are tracked by Git.
- [ ] `python -m mkdocs build --clean` completes.
- [ ] Weighted Lunr index builds successfully.
- [ ] Search runtime overrides copy successfully.
- [ ] Navigation works at representative A, S and Z pages.
- [ ] Exact/prefix search returns sensible ranking.
- [ ] CSS has been tested in the generated static site.
- [ ] Link-health counts are recorded.
- [ ] Corpus transformation counts reconcile.
- [ ] Changes are committed to `main` (or merged there).
- [ ] GitHub Actions `build` succeeds.
- [ ] GitHub Actions `deploy` succeeds.
- [ ] Public Pages URL is checked with a hard refresh/cache-busting query.

---

## 18. Core commands reference

```bash
# Update local checkout
git switch main
git pull origin main

# Quick content preview
python -m mkdocs serve

# Production static build
python -m mkdocs build --clean

# Production search build
npm run build:search
cp search-overrides/main.js site/search/main.js
cp search-overrides/worker.js site/search/worker.js

# Serve generated site
python -m http.server 8000 --directory site

# HTML integrity audit
python scripts/audit-html-tags.py > html-tag-audit.txt

# Search for a dictionary headword
grep -Rin "^### HEADWORD$" docs

# Inspect changes
git status
git diff --stat
git diff

# Manual GitHub Actions deployment
gh workflow run deploy.yml --ref main
gh run watch
```

---

## 19. Maintenance philosophy

The unusual strength of this architecture is that the dictionary corpus remains transparent: a developer can inspect it with `grep`, Python, Git diffs, corpus-processing scripts, or standard Unix text tooling. Preserve that property.

When extending the system, prefer:

- static generation over runtime services;
- explicit structured transformations over manual bulk editing;
- deterministic identifiers over inferred routes;
- small validated scripts over opaque frameworks;
- measurable corpus invariants over visual spot checks alone;
- graceful deployment in the presence of known historical-data imperfections;
- Git history as the auditable record of editorial and technical change.

This keeps the NZDC site maintainable as both a public dictionary interface and a computationally tractable linguistic corpus.
