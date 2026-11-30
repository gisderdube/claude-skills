---
name: rename-scans
description: Read every PDF in a scan input folder, derive a document date and a short descriptive name from the first page, propose filenames in the form YYYY-MM-DD_<name>.pdf and a destination folder, then rename and optionally move the files the user selects. Activate on the slash trigger "/rename-scans" or when the user asks to rename, sort, file, or move scanned PDFs.
---

# Rename Scans

## Config

The user's settings live in `config.md` in the same folder as this file. If that file does not exist, run **First-run setup** before anything else. If the user asks to reconfigure, run the setup again and overwrite it.

`config.md` holds:

- **Input folder**: where new scans arrive.
- **Roots**: one or more named destination roots (for example `private` and `business`), each an absolute path.
- **Destinations**: a table of category → folder, in priority order, ending with a catch-all row.
- **Notes**: any user-specific rules (exceptions, sender short forms, preferred language).

Fixed settings:

- Filename pattern: `YYYY-MM-DD_<name>.pdf`
- Processed marker: extended attribute `user.rename-scans` (value: ISO date of the rename). It means "the name is final", not "the file has been moved".
  - macOS: `xattr -p user.rename-scans <file>` / `xattr -w user.rename-scans <value> <file>`
  - Linux: `getfattr -n user.rename-scans <file>` / `setfattr -n user.rename-scans -v <value> <file>`

## First-run setup

1. Tell the user that the skill needs an input folder and at least one destination root, and offer two ways to provide them:
   - **Paste**: the user pastes the absolute paths.
   - **Scan**: you look for candidates and suggest them.
2. If the user chooses the scan, look at folder names and file counts only; do not open any documents. Search the home directory to a depth of about three levels, including mounted cloud storage, and skip hidden folders, application data, and code repositories.
   - Input folder candidates: folders named like `Scan`, `Scans`, `Inbox`, or folders holding many PDFs with scanner-generated names.
   - Destination root candidates: document folders that already contain a structure, such as year subfolders or topic subfolders.
   - Present the candidates as a short numbered list and let the user pick or correct them.
3. List the folder tree of each chosen destination root (folders only, about three levels deep) and propose a destinations table that fits the structure already there. Use the placeholders `<year>` and `<YYYY-MM>` where the existing folders are organised by date. Order the rows from most specific to most general and end with a catch-all row. If a root has no structure yet, propose a simple one: `<root>/<year>/`.
4. Ask whether there are special rules, for example documents that belong to a category despite appearances, or a dedicated folder per vehicle, property, or person.
5. Show the complete config and get the user's approval. Then write `config.md` and continue with the procedure.

Example of a destinations table (the real one is in `config.md`):

| Category | Destination |
|---|---|
| Business incoming invoice or receipt | `<business>/Accounting/<year>/Incoming/<YYYY-MM>/` |
| Business outgoing invoice | `<business>/Accounting/<year>/Outgoing/<YYYY-MM>/` |
| Any other business document | `<business>/Documents/<year>/` |
| Medical, including health insurance | `<private>/Medical/<year>/` |
| Any other private document | `<private>/Documents/<year>/` |

## Procedure

`<year>` and `<YYYY-MM>` come from the document date. Pick the first matching row of the destinations table.

1. List the PDFs in the input folder (top level only, ignore hidden files). For each, note the file modification date as the fallback date and whether the processed marker is set.
2. For each PDF without the marker, read the first page. Only read page 2 if page 1 is a cover sheet or gives no sender and no date. Files with the marker keep their current name but still get a destination, so read them too unless the name already makes the category obvious.
3. Derive for each document:
   - **Date**: the document date printed on the page (letter date, invoice date). Not the "scanned on" or print date. If no date is legible, use the file modification date and mark the row as a fallback.
   - **Name**: `<Sender>_<DocumentType>`, optionally `_<Subject>` when the type alone is ambiguous (e.g. several notices from the same office). Keep it short, max ~5 words total.
   - **Destination**: from the destinations table. Check that the destination root exists; if it does not (an unmounted cloud drive or external disk), flag every row that points there and do not move those files.
4. Present one numbered table: #, current filename (truncated to ~50 chars), proposed filename, destination (relative to its root), note column for fallback dates, uncertain readings, or new folders. Do not rename or move yet.
5. Ask the user to confirm. Accept answers like "go", "go, don't move 3 and 7", "rename only", "move only 1-4", or edited rows. Rename applies to every row unless the user says otherwise. Move applies only to the rows the user has not excluded.
6. Rename with `mv`. Never overwrite: if the target exists, append `_2`, `_3`, etc. and flag the row as a possible duplicate. Immediately after each successful `mv`, set the marker with today's date. Also set the marker on files whose proposed name equals the current name.
7. Move the selected rows: `mkdir -p` the destination, then `mv`. Never overwrite; on collision keep the file in the input folder and flag it. Quote every path.
8. Print the final list: old name → new name → destination (or "stays in the input folder"), with any flags.

## Naming rules

- Date is ISO `YYYY-MM-DD`. A date earlier than 2000 or later than today is a reading error; use the fallback and flag it. If only month and year are printed ("November 2025"), use the first of that month and flag it.
- Keep the document's own language for the name.
- Sender: the organisation, not the address or the recipient. Drop legal suffixes (Inc., Ltd., GmbH) unless needed to distinguish. Use the common short form.
- Within a part, join words with hyphens. Separate parts with underscores. Example: `2026-07-24_City-Utilities_Invoice-Water.pdf`.
- ASCII only: transliterate other characters (é→e, ä→ae, ß→ss). No spaces, slashes, quotes, or other punctuation.
- Ignore the current filename of unmarked files entirely. Scanner-generated names carry no meaning and may contain wrong dates.
