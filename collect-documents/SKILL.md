---
name: collect-documents
description: Collect the PDF documents that arrived by email in a given month (invoices, contracts, official letters, statements, and whatever else the user's collect list names) and save them to a folder, then record the source message in a ledger so it is never collected twice. Activate on the slash trigger "/collect-documents", optionally followed by a month like "2026-09", or when the user asks to pull, download, or gather documents, invoices, or PDF attachments from Gmail.
---

# Collect Documents

This skill only downloads. Sorting and filing is a separate step, for example with the `rename-scans` skill.

Requires the Gmail connector and `python3`. If the Gmail connector is not available in the session, stop and say so.

## Config

`<skill folder>` is the folder this file is in. The user's settings live in `<skill folder>/config.md`. If that file does not exist, run **First-run setup** before anything else. If the user asks to reconfigure or to change a list, update the file.

`config.md` holds:

- **Output folder**: absolute path where the PDFs are saved.
- **Collect list**: document types and senders whose PDFs are saved.
- **Skip list**: document types and senders whose PDFs are never saved.

Fixed settings:

- Ledger: `<skill folder>/collected.tsv` (message id, save date, filename). The script appends to it and refuses a message id already listed. The mailbox itself is never marked.
- Extraction script: `<skill folder>/scripts/save_pdf_attachments.py`
- Raw dumps folder: a `collect-documents/` folder inside the session's temporary or scratchpad directory.
- Month: always confirmed by the user before anything else happens (see step 0).

## First-run setup

1. Ask the user where the PDFs should be saved. Offer two ways:
   - **Paste**: the user pastes the absolute path.
   - **Scan**: you suggest candidates. If a `rename-scans` skill is installed next to this one and has a `config.md`, propose its input folder first. Otherwise look at folder names only, to a depth of about three levels below the home directory, for folders named like `Scan`, `Scans`, `Inbox`, or `Documents`, and present a short numbered list.
2. Show the default lists below and ask the user to edit or approve them. Entries can be added, removed, or moved between the lists, and an entry can be a document type ("payslips") or a sender ("everything from example.com").
3. Show the complete config and get the user's approval. Then write `config.md` and continue with the procedure.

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
   python3 -I <extraction script> <dump> <output folder> [filename-substring ...]
   ```

   The script saves every PDF part, or only those whose filename contains one of the substrings. Use the substrings when a message carries both wanted and unwanted PDFs, e.g. `ORDER` to keep an order confirmation and skip the terms and conditions attached to it. The script never overwrites, appends each saved file to the ledger, and prints path and size per file. Exit 1 means no PDF came out, exit 2 means the message was already collected; report either.
5. Print two tables:
   - Saved: date, sender, subject, saved filename(s).
   - Not collected: date, sender, subject, reason (on the skip list, naming the entry / not on a list / extraction failed). Include the `viewUrl` so the user can check a message by hand.
6. Ask about the "not on a list" rows as described above and update `config.md` with the answers.
7. If a `rename-scans` skill is installed, suggest running it next.

## Rules

- Never delete, archive, label, or otherwise modify a message.
- Keep the attachment's original filename; renaming belongs to the filing step.
- Do not read PDF contents in this skill. Deciding business vs private is not this skill's job.
- One message can carry several PDFs; save every one that the lists allow.
