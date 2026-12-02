---
name: collect-documents
description: Collect the PDF documents that arrived by email in a given month (invoices, contracts, official letters, statements, and whatever else the user's collect list names) and save them to a folder, then record the source message in a ledger so it is never collected twice. Activate on the slash trigger "/collect-documents", optionally followed by a month like "2026-09", or when the user asks to pull, download, or gather documents, invoices, or PDF attachments from Gmail.
---

# Collect Documents

This skill only downloads. Sorting and filing is a separate step, for example with the `sort-documents` skill.

Requires the Gmail connector and a script runtime such as Python 3 or Node.js. If the Gmail connector is not available in the session, stop and say so.

## Config

`<skill folder>` is the folder this file is in. `<data folder>` is where this skill keeps the files it writes. It is `${CLAUDE_PLUGIN_DATA}/collect-documents`: a subfolder of the plugin's persistent data folder, which survives plugin updates and is shared with the plugin's other skills. If that does not start with an absolute path, the skill was copied into a skills folder instead of installed as a plugin, and `<data folder>` is `<skill folder>`. Never write these files into the skill folder of a plugin install: that folder is replaced on every update.

The user's settings live in `<data folder>/config.md`. If that file does not exist, run **First-run setup** before anything else. If it exists but names no save script, the script file is gone, or its contract version is not the current one, run **Save script → Writing it** before anything else. If the user asks to reconfigure or to change a list, update the file.

`config.md` holds:

- **Output folder**: absolute path where the PDFs are saved.
- **Collect list**: document types and senders whose PDFs are saved.
- **Skip list**: document types and senders whose PDFs are never saved.
- **Save script**: the run command of the script that setup wrote, and the contract version it was written for.

Fixed settings:

- Ledger: `<data folder>/collected.tsv` (message id, save date, filename). The script appends to it and refuses a message id already listed. The mailbox itself is never marked.
- Raw dumps folder: a `collect-documents/` folder inside the session's temporary or scratchpad directory.
- Month: always confirmed by the user before anything else happens (see step 0).

## First-run setup

1. Ask the user where the PDFs should be saved. Offer two ways:
   - **Paste**: the user pastes the absolute path.
   - **Scan**: you suggest candidates. If a `sort-documents` skill has a `config.md`, propose its input folder first. Look for it in the `sort-documents` folder next to `<data folder>`. Otherwise look at folder names only, to a depth of about three levels below the home directory, for folders named like `Scan`, `Scans`, `Inbox`, or `Documents`, and present a short numbered list.
2. Show the default lists below and ask the user to edit or approve them. Entries can be added, removed, or moved between the lists, and an entry can be a document type ("payslips") or a sender ("everything from example.com").
3. Show the complete config and get the user's approval. Then write `config.md`.
4. Write the save script as described under **Save script**, then continue with the procedure.

Default collect list:

- Invoices, credit notes, proformas, and payment confirmations
- Receipts, when no invoice exists for the same charge
- Contracts, agreements, and their amendments
- Letters and notices from authorities, tax offices, courts, and insurers
- Insurance policies and statements
- Bank, account, and salary statements
- Order confirmations

Default skip list:

- Newsletters, marketing material, brochures, and catalogues
- Terms and conditions, cancellation policies, and privacy notices
- Manuals, guides, and product sheets
- Tickets, boarding passes, and shipping labels
- Invoices with a zero amount
- Receipts that duplicate an invoice for the same charge
- PDFs the user sent themselves
- Documents the user forwarded that were already collected in an earlier month

## Save script

The directory this skill is published in does not ship program files, so the script that extracts the PDFs is written on the user's machine during setup, in whatever language is available there. It must meet this contract exactly; the ledger and the saved files have to look the same whichever language wrote them.

Current contract version: 1.

### Writing it

1. Check which runtimes exist: `command -v python3 node ruby perl php deno bun`. Take the first that is present, in that order. Plain shell is not enough: the message is nested MIME with encoded parts and encoded filenames. If none is present, stop and tell the user that a runtime such as Python 3 or Node.js is needed.
2. Write the script to `<data folder>/save_pdf_attachments.<extension>`, using only the language's standard library. Do not install packages and do not write any other file.
3. Run the self-test below. Fix the script until every check passes; do not use a script that fails one.
4. Record the run command and the contract version in `config.md`, and tell the user where the script is so they can read it. Use the interpreter's isolation flag where it has one (`python3 -I <script>`).

### Contract

```
<run command> --ledger <ledger file> [--force] <raw dump> <output folder> [filename-substring ...]
```

- `--ledger` is required and may appear anywhere among the arguments. Without it, print the usage to stderr and exit 64. It is an argument rather than a path the script works out, so the ledger can never land in a folder that an update replaces.
- `<raw dump>` is either the JSON a `get_message` RAW call returns (an object with `raw` and usually `id`) or a text file holding only the `raw` string. Remove all whitespace from the string, restore the missing `=` padding, and decode it as base64url; the result is the RFC 822 message. The message id is the JSON `id`, or empty for a text file.
- Create the output folder and the ledger's folder when they are missing.
- When the message id is not empty, is in the first column of the ledger, and `--force` is absent: print `ALREADY COLLECTED: <id>` to stderr and exit 2 without writing anything.
- Walk every MIME part, including nested ones. A part is a PDF when its content type is `application/pdf` or its filename ends in `.pdf`, ignoring case. Decode RFC 2047 and RFC 2231 filenames.
- When substrings are given, keep only the parts whose filename contains one of them, ignoring case.
- Decode the part's transfer encoding. When the result is empty or does not start with `%PDF`, print `SKIPPED (not a PDF payload): <filename>` to stderr and go on.
- Saved name: the attachment filename with every run of characters other than letters, digits, `_`, `.`, and `-` replaced by one `_`; `attachment.pdf` when that leaves nothing; `.pdf` appended when the name does not end in it.
- Never overwrite. When the name is taken, use `<stem>_2.pdf`, then `<stem>_3.pdf`, and so on.
- For every saved file, print `<path><TAB><size in bytes>` to stdout and append `<message id><TAB><today as YYYY-MM-DD><TAB><saved filename>` plus a newline to the ledger.
- When no PDF was saved, print `NO PDF ATTACHMENT FOUND` to stderr and exit 1. Otherwise exit 0.
- No network access, and no writes outside the output folder and the ledger.

### Self-test

Use a temporary folder with its own ledger and output folder, never the real ones, and delete it afterwards. Build a multipart message with a text body and one attachment named `Test Invoice.pdf` whose content starts with `%PDF-`, and wrap it as `{"id": "selftest", "raw": "<base64url of the message>"}`. Then check, in this order:

1. A run saves `Test_Invoice.pdf` with the attachment's exact bytes, prints its path and size, adds one ledger row starting with `selftest`, and exits 0.
2. The same run again exits 2 and changes nothing.
3. The same run with `--force` saves `Test_Invoice_2.pdf` and exits 0.
4. A run with `--force` and the substring `nomatch` exits 1.
5. A run without `--ledger` exits 64.

## Deciding what to collect

- A sender entry beats a document-type entry. Otherwise, when a PDF matches both lists, the skip list wins.
- When it is unclear whether a PDF matches a collect entry, collect it; the filing step sees the page itself later.
- A PDF that matches neither list is not collected. Report it with the reason "not on a list" and, after the run, ask the user whether its type or sender should go on the collect list or the skip list, then update `config.md`.

## Procedure

0. Ask for the month with `AskUserQuestion` before any Gmail call, even when an argument was given. Offer the last completed calendar month as the first option marked "(Recommended)", the two months before it as further options, and let the user type any other `YYYY-MM` via "Other". If a `YYYY-MM` argument was passed, put it first instead and mark it "(Recommended)". Validate the answer as `YYYY-MM` with a month that is already over; otherwise ask again. Do not proceed on a default without a selection.
1. Resolve the month to a Gmail date range: `after:YYYY/MM/01 before:<first day of next month, YYYY/MM/01>`.
2. Search with `search_threads`, `view: THREAD_VIEW_SUMMARY`, `pageSize: 50`, and follow `nextPageToken` until exhausted:

   ```
   has:attachment filename:pdf after:… before:…
   ```

   A thread whose summary (sender, subject, snippet) clearly matches a skip entry can be dropped here without fetching it. Keep it for the "Not collected" table.
3. Read the ledger once (`cut -f1 <ledger> | sort -u`). For every remaining thread, call `get_thread` with `messageFormat: PLAIN_TEXT`. A long thread spills to a file under `tool-results/`; list its messages with jq instead of reading it:

   ```
   jq -r '.messages[] | select(.attachments != null) | "\(.id) | \(.date) | \(.sender) | \(.subject) | \([.attachments[].filename // "-"]|join("; "))"' <file>
   ```

   For every message in the thread:
   - Skip when its id is in the ledger.
   - Skip when its date is outside the month (threads are matched by any message, so old messages ride along).
   - Skip when `attachments` holds no `application/pdf` entry.
   - Decide per PDF from subject, sender, body, and attachment filename whether it is collected, following "Deciding what to collect".
   - Invoice and receipt for the same charge: many billers send an `Invoice-…` PDF and a separate `Receipt-…` PDF. With the default lists, take the invoice and skip the receipt. If both PDFs sit in one message, pass `Invoice` as filename substring to the script.
4. Download each qualifying message with `get_message`, `messageFormat: RAW`. Two outcomes:
   - **Result spilled to disk** (the tool reports "exceeds maximum allowed tokens" and a path under `tool-results/`): pass that path to the script directly. This is the normal case.
   - **Result inline**: write the `raw` string unchanged to `<raw dumps folder>/<messageId>.txt` with a quoted heredoc and pass that file. Copy the string exactly; a single wrong character corrupts the PDF.

   ```
   <save script run command> --ledger <ledger> <dump> <output folder> [filename-substring ...]
   ```

   The script saves every PDF part, or only those whose filename contains one of the substrings. Use the substrings when a message carries both wanted and unwanted PDFs, e.g. `ORDER` to keep an order confirmation and skip the terms and conditions attached to it. The script never overwrites, appends each saved file to the ledger, and prints path and size per file. Exit 1 means no PDF came out, exit 2 means the message was already collected; report either. Do not extract a PDF by any other means when the script fails; fix the script against the contract and rerun its self-test.
5. Print two tables:
   - Saved: date, sender, subject, saved filename(s).
   - Not collected: date, sender, subject, reason (on the skip list, naming the entry / not on a list / extraction failed). Include the `viewUrl` so the user can check a message by hand.
6. Ask about the "not on a list" rows as described above and update `config.md` with the answers.
7. If a `sort-documents` skill is installed, suggest running it next.

## Rules

- Never delete, archive, label, or otherwise modify a message.
- Keep the attachment's original filename; renaming belongs to the filing step.
- Do not read PDF contents in this skill. Deciding business vs private is not this skill's job.
- One message can carry several PDFs; save every one that the lists allow.
