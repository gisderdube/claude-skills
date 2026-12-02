# Claude skills

`dubeio-paperwork` is a [Claude Code](https://claude.com/claude-code) plugin with two skills that take the paperwork from your inbox and scanner to a filed, consistently named PDF archive.

| Skill | What it does |
|---|---|
| `collect-documents` | Finds the PDF documents that arrived in Gmail in a given month, saves the ones on your collect list to a folder, and keeps a ledger so nothing is downloaded twice. |
| `sort-documents` | Reads the first page of every PDF in a folder, proposes a filename in the form `YYYY-MM-DD_<Sender>_<DocumentType>.pdf` and a destination folder, and renames and moves the files after you approve. |

They work independently. Used together, `collect-documents` fills the folder that `sort-documents` empties.

## Requirements

- Claude Code
- `collect-documents`: the claude.ai Gmail connector and a script runtime such as Python 3 or Node.js
- `sort-documents`: macOS or Linux (it marks renamed files with an extended file attribute)

## Install

As a plugin: install `dubeio-paperwork` from the plugin directory.

Without the plugin system, copy the two skill folders:

```
git clone https://github.com/gisderdube/claude-skills
cp -r claude-skills/dubeio-paperwork/skills/sort-documents claude-skills/dubeio-paperwork/skills/collect-documents ~/.claude/skills/
```

Keep the folder names: the slash command is taken from the folder.

## Use

Ask Claude in plain words ("collect last month's documents from Gmail", "sort the PDFs in my scan folder"), or run the slash command: `/dubeio-paperwork:collect-documents` and `/dubeio-paperwork:sort-documents` for the plugin, `/collect-documents` and `/sort-documents` for copied skills.

The first run of each skill asks for your folders, or offers to look for them, and writes the answers to a `config.md`. Installed as a plugin, each skill keeps that file (and the `collect-documents` ledger) in its own subfolder of the plugin's data folder, so it survives updates; copied into `~/.claude/skills/`, it keeps them next to the skill. `collect-documents` also lets you edit the list of document types it collects and the list it skips.

The plugin ships no program files. On its first run, `collect-documents` checks which runtime your machine has (Python 3, Node.js, or another), has Claude write a small script that extracts PDF attachments from a downloaded message, tests it, and stores it next to `config.md`. Every later run uses that script, so you can read it and it behaves the same each time. To change the settings later, ask Claude to reconfigure the skill or edit `config.md` yourself.

## What the skills change

- `collect-documents` never modifies, labels, or deletes an email. It only downloads attachments. The script it writes at setup touches only the output folder and the ledger.
- `sort-documents` shows every proposed name and destination first and changes nothing until you approve. It never overwrites an existing file.

## License

MIT, see [LICENSE](LICENSE).
