"""Extract PDF attachments from a Gmail RAW message dump into a folder.

Usage: save_pdf_attachments.py <raw-dump> <output-dir> [filename-substring ...]

When substrings are given, only PDF parts whose filename contains one of them
(case-insensitive) are saved.

<raw-dump> is either the JSON a get_message(RAW) call returns ({"raw": ...})
or a text file holding only the base64url string from its `raw` field.
Existing files are never overwritten; a numeric suffix is appended instead.
Prints one line per saved file: <path>\t<size in bytes>.
Every saved file is appended to the ledger next to this script
(collected.tsv: message id, save date, filename), which is the dedup marker.
A message id already in the ledger is skipped unless --force is given.
"""
import base64
import datetime
import email
import json
import pathlib
import re
import sys
from email import policy


LEDGER = pathlib.Path(__file__).resolve().parent.parent / "collected.tsv"


def load_raw(path: pathlib.Path) -> tuple[str, bytes]:
    text = path.read_text().strip()
    message_id = ""
    if text.startswith("{"):
        data = json.loads(text)
        text, message_id = data["raw"], data.get("id", "")
    text = re.sub(r"\s+", "", text)
    return message_id, base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def collected_ids() -> set[str]:
    if not LEDGER.exists():
        return set()
    return {line.split("\t")[0] for line in LEDGER.read_text().splitlines() if line.strip()}


def unique_target(folder: pathlib.Path, filename: str) -> pathlib.Path:
    safe = re.sub(r"[^\w.\-]+", "_", filename) or "attachment.pdf"
    if not safe.lower().endswith(".pdf"):
        safe += ".pdf"
    target = folder / safe
    counter = 2
    while target.exists():
        target = folder / f"{pathlib.Path(safe).stem}_{counter}.pdf"
        counter += 1
    return target


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv
    source, out_dir = pathlib.Path(args[0]), pathlib.Path(args[1])
    wanted = [w.lower() for w in args[2:]]
    out_dir.mkdir(parents=True, exist_ok=True)
    message_id, raw = load_raw(source)
    if message_id and message_id in collected_ids() and not force:
        print(f"ALREADY COLLECTED: {message_id}", file=sys.stderr)
        sys.exit(2)
    message = email.message_from_bytes(raw, policy=policy.default)
    saved = 0
    for part in message.walk():
        filename = part.get_filename() or ""
        is_pdf = part.get_content_type() == "application/pdf" or filename.lower().endswith(".pdf")
        if not is_pdf:
            continue
        if wanted and not any(w in filename.lower() for w in wanted):
            continue
        payload = part.get_payload(decode=True)
        if not payload or not payload.startswith(b"%PDF"):
            print(f"SKIPPED (not a PDF payload): {filename}", file=sys.stderr)
            continue
        target = unique_target(out_dir, filename)
        target.write_bytes(payload)
        print(f"{target}\t{len(payload)}")
        with LEDGER.open("a") as ledger:
            ledger.write(f"{message_id}\t{datetime.date.today().isoformat()}\t{target.name}\n")
        saved += 1
    if saved == 0:
        print("NO PDF ATTACHMENT FOUND", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
