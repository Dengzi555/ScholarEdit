# ScholarEdit

A configurable skill for revising DOCX files with tracked changes and responding to reviewer comments. [中文说明](README.md)

## Install

Unpack the repository, open a terminal in the directory containing `install.py`, and run one of the following with Python 3.9 or later. The bundled scripts only use the standard library.

```bash
python install.py --host codex
python install.py --host claude
```

The Chinese-language installer prompts for your reviewer name and preferences. It copies only the lowercase `scholaredit/` directory and preserves existing installations. Start a new session after installation. For manual installation, copy that subdirectory into your host's skills directory and ask the assistant to configure preferences in your language on first use.

## Choices

- Enter your own reviewer name. Optionally match one or more instructor aliases or select authors from a document later.
- Reply to completed comments automatically, ask once per document, or leave comments unanswered.
- Revise directly or wait for approval of a proposed plan.
- Choose Word editing only, all academic features, or any combination of polishing, reducing formulaic wording and checking references.
- Use actual edit times or an explicitly requested simulation window for demonstrations.

Preferences are shared across hosts for the same local account in `~/.scholaredit/preferences.json`. Existing users keep their previous settings. To change them, ask the assistant or run `python scholaredit/scripts/preferences.py setup`.

## Use

“Use $scholaredit to address my advisor's comments. Show me the plan before editing. Leave unrelated comments untouched.”

The scripts handle setup, inspection of standard DOCX comments and optional demonstration schedules. The assistant uses its host's document tools to edit Word files, preserve tracked changes, write replies and inspect layout. When threaded replies are unavailable, it should deliver numbered drafts. Reference checks depend on access to sources. Local scripts make no network calls. Check your AI host's data handling before sharing a manuscript.

Run `python -B tests/test_skill.py -v` for isolated offline tests with synthetic XML. These tests do not launch Word or exercise the AI host.
