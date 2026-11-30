# Claude skills

Two [Claude Code](https://claude.com/claude-code) skills that take the paperwork from your inbox and scanner to a filed, consistently named PDF archive.

| Skill | What it does |
|---|---|
| `collect-documents` | Finds the PDF documents that arrived in Gmail in a given month, saves the ones on your collect list to a folder, and keeps a ledger so nothing is downloaded twice. |
| `rename-scans` | Reads the first page of every PDF in a folder, proposes a filename in the form `YYYY-MM-DD_<Sender>_<DocumentType>.pdf` and a destination folder, and renames and moves the files after you approve. |

They work independently. Used together, `collect-documents` fills the folder that `rename-scans` empties.

## Requirements

- Claude Code
- `collect-documents`: the claude.ai Gmail connector and `python3`
- `rename-scans`: macOS or Linux (it marks renamed files with an extended file attribute)

## Install

```
git clone https://github.com/gisderdube/claude-skills
cp -r claude-skills/rename-scans claude-skills/collect-documents ~/.claude/skills/
```

Keep the folder names: the slash command is taken from the folder.

## Use

Run `/collect-documents` or `/rename-scans` in Claude Code.

The first run of each skill asks for your folders, or offers to look for them, and writes the answers to a `config.md` next to the skill. `collect-documents` also lets you edit the list of document types it collects and the list it skips. To change the settings later, ask Claude to reconfigure the skill or edit `config.md` yourself.

## What the skills change

- `collect-documents` never modifies, labels, or deletes an email. It only downloads attachments.
- `rename-scans` shows every proposed name and destination first and changes nothing until you approve. It never overwrites an existing file.

## License

MIT, see [LICENSE](LICENSE).
