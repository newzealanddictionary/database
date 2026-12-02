# Editing the New Zealand Dictionary Centre Lexicon

## A practical guide for lexicon editors

This guide is for people who are comfortable editing database records and checking lexical information but are new to **GitHub** and **Markdown**.

You do **not** need to be a programmer to make straightforward corrections to the dictionary.

The important principles are:

1. **Find the correct existing entry before editing.**
2. **Make the smallest necessary change.**
3. **Preserve historical quotations as historical evidence.**
4. **Do not change formatting codes unless you understand what they do.**
5. **Use GitHub's history to make every correction traceable.**
6. **If uncertain, open a GitHub Issue rather than guessing.**

---

# 1. Understanding how the dictionary is stored

The public dictionary website is generated from a collection of Markdown files.

Think of these files as the records in a database.

Instead of:

**Database → table → record → field**

the structure is approximately:

**GitHub repository → `docs` folder → letter/range file → dictionary entry**

For example:

```text
docs/
  a-all.md
  all-ari.md
  ari-axe.md
  b-bla.md
  bla-bri.md
  ...
```

A dictionary entry inside a file looks approximately like:

```text
### amokura

<i>n.</i> Phaethon rubricauda roseotincta ... a white ternlike seabird...

> <b>TREGEAR</b> The most valued kinds [of feathers] were...
```

The `###` line identifies the **headword**.

The following text contains the definition and editorial information.

Lines beginning with `>` are generally **historical quotations/citations**.

---

# 2. The safest way to make a simple correction

For straightforward editorial changes, use the **GitHub website** rather than Git commands.

## Step 1: Find the entry on the public dictionary

Search for the word or phrase in **Search dictionary**.

Check:

- the headword;
- definition;
- variants;
- citations;
- neighbouring entries.

Make sure you have identified the correct entry and sense.

---

## Step 2: Find the source file in GitHub

Open the GitHub repository.

Select:

**`docs`**

The dictionary is divided into alphabetical files.

If you already know the headword is `amokura`, for example, it will be in one of the A files.

If you are unsure which file contains an entry, use GitHub's repository search for:

```text
### amokura
```

The three `#` characters are useful because they distinguish the dictionary headword from occurrences of *amokura* in quotations.

---

# 3. Edit through the GitHub website

Once you find the correct Markdown file:

1. Open the file.
2. Find the relevant `### headword`.
3. Select the **pencil/Edit** control.
4. Make the smallest required correction.
5. Review the change carefully.
6. Commit the change or propose it through a branch/pull request, depending on your permissions.

For example:

Before:

```text
### amokura

<i>n.</i> ... The two red elongated central tail feathers were highly prized by the Maori.
```

Possible editorial correction:

```text
### amokura

<i>n.</i> ... The two red elongated central tail feathers were highly prized by the Māori.
```

Do not change other parts of the entry simply because you notice different editorial conventions while making the correction.

A small change is easier to review and easier to undo.

---

# 4. Historical quotations need special care

Historical quotations normally begin with:

```text
>
```

For example:

```text
> <b>ANDERSON</b> Amokura is the Maori name...
```

Treat the contents of these quotations as **historical evidence**.

Do not automatically modernise:

- spelling;
- punctuation;
- capitalisation;
- `Maori` to `Māori`;
- obsolete terminology;
- grammatical forms.

For example, an editorial definition might properly use:

```text
Māori
```

while a quotation from a historical publication might retain:

```text
Maori
```

because that is what the source originally printed.

When uncertain, preserve the quotation and raise an Issue.

---

# 5. Markdown cheatsheet

Markdown is a simple text-formatting convention.

For routine lexicon editing, only a small number of conventions matter.

## Headwords

```text
### amokura
```

means:

**amokura**

as a dictionary-entry heading.

### Important

Do not add `###` to ordinary prose.

Incorrect:

```text
### The bird was commonly encountered around the coast...
```

That tells the website that the entire sentence is a new dictionary headword.

---

## Dictionary quotations

```text
> Historical quotation goes here.
```

The `>` identifies a block quotation.

Example:

```text
> <b>AUTHOR</b> This is the historical evidence...
```

If quotation text accidentally starts with `###`, the website may render it as a large green headword instead.

---

## Italics

The historical files frequently use HTML markup:

```text
<i>italic text</i>
```

For example:

```text
<i>amokura</i>
```

renders as:

*amokura*

The important rule is:

```text
<i>
```

opens italics and:

```text
</i>
```

closes italics.

They must occur in pairs.

Correct:

```text
<i>amokura</i>
```

Broken:

```text
<i>amokura<i>
```

The second tag should normally be:

```text
</i>
```

An unclosed italic tag can make large sections of the dictionary appear italic.

---

## Bold text

Similarly:

```text
<b>TREGEAR</b>
```

renders the source/author name in bold.

The pattern is:

```text
<b>
```

open bold formatting;

```text
</b>
```

close bold formatting.

---

## Links

A Markdown link generally looks like:

```text
target
```

Dictionary links may look like:

```text
[couch grass](c-chi.md#couch-grass)
```

Do not guess the filename or target.

If an existing cross-reference is broken, raise an Issue or find the exact `###` target first.

---

## Asterisks

Markdown can also use:

```text
*italic*
```

and:

```text
**bold**
```

The NZDC corpus contains substantial historical HTML formatting, so avoid changing existing `<i>` and `<b>` notation to Markdown just for consistency.

---

## Backticks

A backtick looks like:

```text
`
```

Historical dictionary material sometimes contains these as punctuation.

Markdown can interpret paired backticks as computer code.

Do **not** globally replace or remove them while editing an individual entry. Historical punctuation needs to be treated cautiously.

---

# 6. HTML formatting cheatsheet

| Source | Meaning |
|---|---|
| `<i>text</i>` | Italic |
| `<b>text</b>` | Bold |
| `<i>` | Begin italics |
| `</i>` | End italics |
| `<b>` | Begin bold |
| `</b>` | End bold |
| `<i/>` | Malformed tag; normally should be `</i>` |
| `<i>word<i>` | Usually broken; second tag may need to be `</i>` |

If formatting appears to continue unexpectedly through multiple entries, suspect a missing or mistyped closing tag.

Do not repair complicated combinations of `<i>` and `<b>` unless the intended formatting is clear.

---

# 7. GitHub cheatsheet

You can think of GitHub as providing three important things:

## Repository

The repository is the complete project.

It contains:

```text
docs/
scripts/
mkdocs.yml
...
```

For lexicon editing, you will normally work only under:

```text
docs/
```

---

## Commit

A **commit** is a saved, named change.

Think of it as recording:

> I changed these records for this particular reason.

A good commit message is specific.

Good:

```text
Correct definition spelling in amokura
```

Good:

```text
Repair italic markup in carpet shark citations
```

Less useful:

```text
updates
```

or:

```text
changes
```

One conceptual change per commit is ideal.

---

## Branch

A branch is a separate working version of the repository.

For a non-technical editor, the useful idea is:

> A branch lets me propose changes without immediately changing the public version.

If GitHub offers:

**Create a new branch for this commit and start a pull request**

that is normally the safest choice for an editor.

---

## Pull request

A **pull request**, usually abbreviated to **PR**, asks:

> Should these proposed changes be incorporated into the main dictionary?

A maintainer can:

- inspect the exact changes;
- comment;
- request corrections;
- approve them;
- merge them.

This is particularly useful for dictionary editing because it creates an editorial review trail.

---

## `main`

`main` is the primary approved version of the repository.

Changes merged into `main` trigger the site's automated build/deployment process.

Unless you have responsibility for direct publication, prefer a branch and pull request over changing `main` directly.

---

# 8. Reading a GitHub diff

GitHub shows changes approximately like this:

```text
- old text
+ new text
```

For example:

```text
- highly prized by the Maori
+ highly prized by the Māori
```

The minus line is what is being removed.

The plus line is what is replacing it.

### Review the diff before submitting

Ask:

- Did I change only what I intended?
- Did punctuation change unexpectedly?
- Did quotation text change?
- Did I accidentally remove `<i>` or `</i>`?
- Did I change another entry while scrolling/editing?

This quick check prevents many errors.

---

# 9. Correcting an ordinary typo

Suppose the text says:

```text
commmon
```

and should say:

```text
common
```

Workflow:

1. Find the public dictionary entry.
2. Locate the corresponding `### headword` in `docs/`.
3. Edit `commmon` to `common`.
4. Do not modify unrelated formatting.
5. Review GitHub's diff.
6. Use a commit message such as:

```text
Correct typo in HEADWORD entry
```

7. Submit the change.

---

# 10. Correcting broken italics

Suppose the source says:

```text
<i>amokura<i>
```

and the page shows unexpected italics after *amokura*.

If the intended formatting is unambiguous, correct it to:

```text
<i>amokura</i>
```

Review the surrounding citation carefully.

Do not assume every repeated `<i>` is an error. Some lines contain several separate italicised scientific names, source titles, or editorial forms.

When the desired formatting is uncertain, create an Issue instead.

---

# 11. Correcting an accidental heading

A visible problem might be a sentence rendered as a large green heading.

Source:

```text
### By that time much of the fish was bruised...
```

If context confirms that this is continuation of a citation, the structure might need to be:

```text
> By that time much of the fish was bruised...
```

This does more than change appearance.

A `###` heading also affects:

- navigation;
- search;
- anchors;
- the boundary between dictionary entries.

For that reason, inspect the surrounding lines before correcting an accidental heading.

---

# 12. When to use a GitHub Issue instead

Create an Issue rather than editing directly if:

- the correct definition is uncertain;
- a historical quotation conflicts with another source;
- a headword may need changing;
- two entries may be duplicates;
- a cross-reference target is unclear;
- several `<i>`/`</i>` tags are badly mixed;
- the correction could affect multiple entries;
- source attribution is uncertain;
- you believe historical evidence itself is incorrect.

A useful Issue title is:

```text
Possible formatting problem: amokura
```

or:

```text
Possible correction: couch grass definition
```

Include:

- headword;
- what appears wrong;
- proposed correction, if known;
- source/evidence;
- screenshot if useful.

---

# 13. What happens after a change is accepted?

Once a correction reaches `main`, GitHub automatically runs the site's build workflow.

The workflow:

1. checks out the dictionary;
2. performs dictionary-integrity checks;
3. builds the website with MkDocs;
4. builds the search index;
5. verifies key site files;
6. deploys the resulting static website through GitHub Pages.

You do not need to perform those technical steps manually when editing through the standard contribution process.

---

# 14. Key rules for lexicon editors

## Do

- Search first.
- Edit the correct existing entry.
- Preserve historical evidence.
- Make small, focused corrections.
- Review the diff.
- Explain the correction in the commit/PR.
- Raise an Issue when uncertain.
- Preserve existing source formatting unless it is clearly broken.

## Don't

- Modernise historical quotations silently.
- Delete strange-looking punctuation just because it looks old.
- Guess cross-reference targets.
- Replace HTML tags across many entries manually.
- Use `###` unless creating a genuine headword.
- Change generated `site/` files.
- Edit scripts, `mkdocs.yml`, or workflow files for ordinary lexicon corrections.
- Make unrelated corrections in the same commit simply because you noticed them.

---

# 15. Quick Git/GitHub cheatsheet

| Term | Plain-language meaning |
|---|---|
| Repository | The whole dictionary project |
| `docs/` | The editable dictionary/site source |
| `main` | Approved current version |
| Branch | Separate working/proposed version |
| Commit | Saved change with a description |
| Pull request / PR | Request to review and accept a branch |
| Diff | Before/after display of exactly what changed |
| Merge | Accept a PR into `main` |
| Issue | Discussion/report rather than direct edit |
| GitHub Actions | Automated checks/build/deployment |
| GitHub Pages | Service publishing the finished website |

---

# 16. Quick Markdown cheatsheet

| You see/type | Meaning |
|---|---|
| `### word` | Dictionary headword |
| `> text` | Historical quotation/blockquote |
| `<i>text</i>` | Italic text |
| `<b>text</b>` | Bold text |
| `*text*` | Markdown italics |
| `**text**` | Markdown bold |
| `target` | Link |
| `` ` `` | Backtick; potentially meaningful historical/Markdown punctuation |
| `#`, `##`, `###` | Heading levels; use cautiously |

---

# 17. Quick pre-submission checklist

Before submitting a correction:

- [ ] I found the correct headword.
- [ ] I checked that the entry isn't duplicated elsewhere.
- [ ] I changed only what was necessary.
- [ ] I preserved historical quotations unless correcting an established transcription error.
- [ ] Opening and closing `<i>`/`<b>` tags still make sense.
- [ ] I did not accidentally create/remove a `###` heading.
- [ ] I reviewed GitHub's diff.
- [ ] My commit/PR description explains what changed.
- [ ] Anything uncertain has been left unchanged or raised as an Issue.

---

# 18. The safest default

If you are confident about the data but unsure about GitHub or Markdown:

**Open an Issue.**

If you are confident about both the correction and the Markdown structure:

**Edit the file through GitHub and submit a pull request.**

If the change affects many entries, formatting conventions, scripts, navigation, search, or automated processes:

**Ask a maintainer to handle it as a structured batch change.**

The goal is not to avoid mistakes entirely. Git and GitHub make corrections reviewable and reversible. The goal is to keep each editorial decision small, explicit, evidence-based, and traceable.
