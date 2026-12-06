# Contributing new entries to the New Zealand Dictionary Centre Database

Thank you for helping improve the New Zealand Dictionary Centre Database.

You do **not** need to know Git, GitHub commands, Python, or MkDocs to suggest a new entry. The preferred pathway for most contributors is to submit a When you are ready to submit or update an entry,
[open a GitHub Issue](https://github.com/newzealanddictionary/database/issues/new) containing the proposed entry and supporting evidence. A maintainer can then review, edit, and add the entry to the dictionary.

## Lexicon editing

For guidance on editing dictionary entries, Markdown, and historical quotations, see
[Lexicon Editing Guide](LEXICON-EDITING-GUIDE.md).

---

## 1. Before suggesting a new entry

### Search the dictionary first

Use **Search dictionary** to check whether the word or phrase already exists.

Try:

- the exact spelling;
- singular and plural forms;
- hyphenated and unhyphenated forms;
- common variant spellings;
- words with and without macrons where relevant.

If an entry already exists but needs another meaning, citation, spelling, or correction, submit an update to that entry rather than proposing a duplicate.

### Useful evidence

A proposed entry is most useful when it includes evidence of how the word or expression is actually used in New Zealand English.

Helpful evidence can include:

- newspapers and magazines;
- books;
- websites and online publications;
- broadcast transcripts;
- government or institutional publications;
- archival material;
- historical sources;
- contemporary examples of use.

Whenever possible, provide enough source information for another person to find the original quotation.

---

# 2. Easiest contribution pathway: open a GitHub Issue

For most contributors, this is the recommended method.

1. Open the repository on GitHub.
2. Select **Issues**.
3. Select **New issue**.
4. Use a title such as:

   `New entry: couch grass`

   or:

   `Update entry: couch grass`

5. Paste the entry template below into the issue.
6. Fill in as much information as you can.
7. Select **Submit new issue**.

You do not need to format the entry perfectly. Accuracy of the lexical information and source evidence is more important than Markdown expertise.

---

# 3. New-entry issue template

Copy this into a GitHub Issue:

```text
HEADWORD

Proposed headword:

Part of speech:

Proposed definition:

Variant spellings or related forms:

Register/domain/region, if relevant:

Cross-references, if relevant:

SOURCE EVIDENCE

Quotation:

Source title/publication:

Author, if known:

Date:

Volume/issue/page, if known:

URL or stable identifier, if available:

Additional notes:

Why this entry is relevant to New Zealand English:
```

If proposing more than one distinct sense of a word, describe each sense separately.

---

# 4. What a dictionary entry looks like

The maintained dictionary files use Markdown. A typical entry looks like this:

```markdown
### couch grass

noun. A perennial creeping grass; a New Zealand usage or sense requiring documentation.

> **AUTHOR** A quotation showing the expression in actual use. *(1922, Source title, 1/209)*
```

The components are explained below.

## `### couch grass` — headword

```markdown
### couch grass
```

Three hash characters identify an individual dictionary entry.

Use the form that should appear as the dictionary headword. Preserve meaningful:

- spaces;
- hyphens;
- apostrophes;
- macrons;
- capitalisation where lexically relevant.

Do not add `###` to ordinary quotation text or notes. In the published site, `###` creates a searchable dictionary heading and an anchor that other entries can link to.

---

## `noun.` — part of speech

Example:

```markdown
noun. A perennial creeping grass...
```

Common values include:

```text
noun.
verb.
adjective.
adverb.
phrase.
abbreviation.
interjection.
```

If uncertain about the grammatical category, state that in the issue rather than guessing.

---

## Definition

Example:

```markdown
noun. A perennial creeping grass used here in a distinct New Zealand sense.
```

Aim for a concise explanation of the meaning represented by the evidence.

A definition should describe the lexical meaning rather than simply repeat the quotation.

If there are two genuinely different meanings, they may need to be treated as separate senses.

---

## `>` — citation/quotation

Example:

```markdown
> **AUTHOR** The quotation showing the word in context. *(1922, Source title, 1/209)*
```

The `>` tells Markdown that this is a block quotation. On the website it is displayed separately from the definition, including a vertical quotation rule.

For a contributor using GitHub Issues, the important thing is to provide the quotation accurately. A maintainer can normalise the final Markdown.

Do not silently modernise historical spelling, punctuation, or wording inside a quotation.

---

## `**AUTHOR**` — citation author

Example:

```markdown
**COWAN**
```

Double asterisks make the author's name bold.

If the source has no identifiable author, omit the author rather than inventing one.

---

## `*(date, source, page)*` — source information

Example:

```markdown
*(1922, NZ Wars, The, 1/209)*
```

Useful fields include:

1. date;
2. publication/source title;
3. volume or issue;
4. page number;
5. edition where relevant.

For online sources, also provide the URL and, where useful, an access date in the GitHub Issue.

---

# 5. A fuller worked example

Contributor information might be submitted as:

```text
Proposed headword: example word
Part of speech: noun
Definition: A hypothetical New Zealand term used for demonstration.
Quotation: The example word was widely used throughout the district.
Source: Example Newspaper
Date: 14 March 1952
Page: 7
Author: unknown
```

A maintainer might encode that as:

```markdown
### example word

noun. A hypothetical New Zealand term used for demonstration.

> The example word was widely used throughout the district. *(Mar 14, 1952, Example Newspaper, 7)*
```

Do not add an author if the source does not identify one.

---

# 6. Multiple citations

More than one quotation can support an entry:

```markdown
### example word

noun. Definition of the expression.

> **AUTHOR** An early example of the expression. *(1952, Example Newspaper, 7)*

> A later example demonstrating continued use. *(Nov 2003, Example Magazine, 42)*
```

Multiple citations are particularly valuable when they demonstrate:

- early use;
- change in meaning;
- persistence over time;
- regional spread;
- different registers or domains.

---

# 7. Cross-references

If an entry should refer readers to another headword, include that information in the issue, for example:

```text
See also: couch grass
```

Maintainers should create the final Markdown link only after locating the target entry in the current repository structure.

Do not guess links from the first letter of a word. The dictionary may be divided into alphabetic range files, and older letter-level links can be broken.

For maintainers, locate the target with:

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

---

# 8. Historical quotations and punctuation

The corpus contains historical material whose punctuation may not follow current conventions.

In particular:

- backticks may have been used as opening quotation marks;
- apostrophes can be lexically or historically significant;
- source spelling may be obsolete;
- source punctuation may appear inconsistent by modern standards.

Preserve quoted evidence faithfully unless there is a documented transcription error.

If something appears wrong, add a note to the issue rather than silently changing the source quotation.

---

# 9. Māori words and macrons

Preserve macrons in headwords and quotations when they are present in the authoritative source or are part of the intended lexical form.

The search system supports normalised searching, so a user may still be able to discover a headword without typing the macron exactly. That is not a reason to remove correct macrons from the dictionary source.

If historical evidence uses an older spelling without macrons, preserve the quotation as evidence and distinguish that from the editorial form of the headword where appropriate.

---

# 10. What not to do

Please avoid:

- inventing a definition unsupported by evidence;
- inventing author/source metadata;
- silently changing the wording of historical quotations;
- adding duplicate entries without checking search first;
- guessing broken cross-reference URLs;
- copying very large amounts of copyrighted source text when a short evidential quotation is sufficient;
- using `###` for notes or ordinary prose;
- manually editing generated files under `site/`.

---

# 11. Alternative contribution pathways

## GitHub web editor

A contributor who is comfortable with Markdown but not Git command-line tools can edit a source file through the GitHub web interface.

Recommended workflow:

1. locate the appropriate file under `docs/`;
2. select the edit/pencil control;
3. add the entry in alphabetical position;
4. use GitHub's **Preview** tab to inspect the Markdown;
5. create a new branch when prompted;
6. open a pull request rather than committing directly to `main`.

A maintainer can then review both the content and generated-site implications.

## Pull request from a fork

More experienced contributors can fork the repository, edit Markdown, and submit a pull request.

This is useful for:

- multiple related entries;
- bulk citation additions;
- systematic lexical corrections;
- corpus transformations accompanied by scripts.

## Email or shared document

Where GitHub is a barrier, contributors can provide the same fields from the issue template by email or a shared document. A maintainer can enter the material into GitHub on their behalf.

The important requirement is traceable lexical evidence, not the technical submission mechanism.

---

# 12. Suggested GitHub Issue labels

Repository maintainers may wish to use labels such as:

```text
new-entry
entry-update
new-citation
correction
cross-reference
needs-source-check
editorial-review
accepted
```

A simple editorial workflow could be:

```text
Issue submitted
    ↓
needs-source-check / editorial-review
    ↓
accepted
    ↓
maintainer creates Markdown change
    ↓
pull request / build check
    ↓
merged to main
    ↓
GitHub Actions deploys dictionary
    ↓
issue closed with link to published entry
```

---

# 13. Recommended Issue form for the repository

For a contributor-friendly repository, maintainers should consider creating a structured GitHub Issue Form at:

```text
.github/ISSUE_TEMPLATE/new-dictionary-entry.yml
```

Recommended fields:

- headword;
- part of speech;
- proposed definition;
- quotation;
- author;
- publication/source;
- date;
- volume/issue/page;
- URL;
- variants;
- related entries/cross-references;
- notes;
- explanation of relevance to New Zealand English.

An Issue Form is preferable to relying only on contributors copying a Markdown template because GitHub can present these as labelled form fields.

---

# 14. What happens after submission

A contributor should expect a maintainer to check:

1. whether the entry already exists;
2. whether the evidence is traceable;
3. whether the proposed definition accurately represents the evidence;
4. spelling and headword form;
5. grammatical category;
6. New Zealand relevance;
7. possible variant/sense relationships;
8. citation metadata;
9. cross-references;
10. Markdown/HTML integrity;
11. site build and search behaviour.

A proposal may therefore be edited before publication. That editorial review is part of maintaining a consistent historical dictionary rather than a rejection of the contribution.

---

# 15. Quick contributor checklist

Before submitting a new-entry issue:

- [ ] I searched the existing dictionary for the headword and obvious variants.
- [ ] I supplied the proposed headword.
- [ ] I supplied a meaning or explained what the evidence appears to mean.
- [ ] I supplied at least one real example of use where possible.
- [ ] I identified the publication/source.
- [ ] I supplied a date where known.
- [ ] I supplied page/issue/URL information where available.
- [ ] I preserved the quotation rather than silently rewriting it.
- [ ] I noted uncertainty rather than guessing missing information.
- [ ] I identified related entries or variant forms where useful.

---

# 16. Quick Markdown reference

```markdown
### headword
```

Creates the dictionary headword heading.

```markdown
noun. Definition text.
```

Provides grammatical category and definition.

```markdown
> Quotation text.
```

Creates a citation/block quotation.

```markdown
**AUTHOR**
```

Bold author name.

```markdown
*Source information*
```

Italic text.

```markdown
[link text](target.md#entry-anchor)
```

Creates a link/cross-reference.

```html
<i>italic legacy text</i>
```

Legacy HTML italics. Both opening and closing tags are required.

```html
<b>bold legacy text</b>
```

Legacy HTML bold. Both opening and closing tags are required.

---

# 17. For maintainers accepting an Issue

A simple maintainer workflow is:

```bash
git switch main
git pull origin main
```

Locate the correct file/headword range:

```bash
grep -Rin "^### PROPOSED HEADWORD$" docs
```

Add and review the entry, then build:

```bash
python -m mkdocs build --clean
```

Inspect the diff:

```bash
git diff --stat
git diff -- docs/FILE.md
```

Commit:

```bash
git add docs/FILE.md
git commit -m "Add dictionary entry for PROPOSED HEADWORD"
git push origin main
```

The repository's GitHub Actions workflow then builds the static site, rebuilds the weighted search index, performs deployment checks, and publishes the updated site to GitHub Pages.

After deployment, verify the entry and search result on the public site, then close the Issue with a link to the published entry.

---

## Questions and incomplete submissions are welcome

A contributor does not need to solve every editorial question before opening an Issue. A useful historical quotation with reliable source information can be valuable even when the best headword, grammatical category, definition, or sense structure is uncertain.

When uncertain, provide the evidence and explain the uncertainty. Maintainers can resolve the final dictionary encoding during editorial review.
