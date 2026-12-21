# ScholarEdit

ScholarEdit is a skill for Codex and Claude Code that revises Word documents with tracked changes and responds to reviewer comments. [中文说明](README.md)

## Quick start

**Copy the skill folder to load it. No installer is required.** The helper scripts use only the Python 3.9+ standard library.

1. [Download the ZIP](https://github.com/Dengzi555/ScholarEdit/archive/refs/heads/main.zip), extract it and open `ScholarEdit-main`.
2. Copy the entire lowercase **`scholaredit` folder** into the directory for your tool. Create the destination directory if needed.
3. Start a new session, attach a `.docx` file or give its path, and try the corresponding prompt.

| Tool | Destination | Example prompt |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/` | `$scholaredit Review my advisor's comments and show me a plan before editing.` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/scholaredit Review my advisor's comments and show me a plan before editing.` |

On Windows, paste `%USERPROFILE%\.agents\skills` or `%USERPROFILE%\.claude\skills` into File Explorer. On macOS and Linux, `~` means your home directory.

If the skill does not appear, check the folder structure. For Codex, look for `~/.agents/skills/scholaredit/SKILL.md` alongside `agents/`, `scripts/` and `references/`.

## First use

If you have no saved preferences, the assistant asks for your choices in chat. You can also ask it to configure ScholarEdit before sharing a document.

- Enter your own reviewer name. Optionally match one or more instructor aliases or select authors from a document later.
- Reply to completed comments automatically, ask once per document, or leave comments unanswered.
- Revise directly or wait for approval of a proposed plan.
- Choose Word editing only, all academic features, or any combination of polishing, reducing formulaic wording and checking references.
- Use actual edit times or an explicitly requested simulation window for demonstrations.

Preferences are shared across hosts for the same local account in `~/.scholaredit/preferences.json`. Existing users keep their previous settings. Ask the assistant to change your preferences at any time.

## Use

“Use $scholaredit to address my advisor's comments. Show me the plan before editing. Leave unrelated comments untouched.”

## Optional terminal setup

Skip this step if you already copied the skill. To copy the files and configure preferences in a Chinese-language terminal wizard, open the extracted directory containing `install.py` and run the following command.

```bash
python install.py
```

Choose Codex or Claude Code when prompted, or specify `--host codex` or `--host claude`. The installer defaults to `~/.codex/skills/` or `~/.claude/skills/` and respects `CODEX_HOME` and `CLAUDE_CONFIG_DIR`. It preserves existing installations in the target directory. Start a new session when done. To update preferences from the repository root, run `python scholaredit/scripts/preferences.py setup`.

## Capabilities and limitations

The scripts handle setup, inspection of standard DOCX comments and optional demonstration schedules. The assistant uses its host's document tools to edit Word files, preserve tracked changes, write replies and inspect layout. When threaded replies are unavailable, it should deliver numbered drafts. Reference checks depend on access to sources. Local scripts make no network calls. Check your AI host's data handling before sharing a manuscript.

Demonstration schedules include seconds. Some versions of Word read revision times at minute precision and can truncate seconds when saving. After the last Word save, [check the DOCX](scholaredit/references/review.md#演示时间精确到秒) against the plan. The optional helper restores seconds only for the selected simulated insertions and deletions.

Run `python -B tests/test_skill.py -v` for isolated offline tests with synthetic XML. These tests do not launch Word or exercise the AI host.
