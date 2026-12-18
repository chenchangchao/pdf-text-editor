---
name: pdf-text-editor
description: Replace or delete selectable, single-line horizontal text in a PDF. Use for email updates, typo fixes and batch label changes on selected pages, including Chinese text.
metadata:
  author: chenchangchao
---

# PDF text editor

Run locally with Python 3.10+ and PyMuPDF 1.24.3+. With clear paths and rules, run one command using the absolute path to this skill. Choose a new output filename.

```sh
sh "<skill-dir>/run.sh" "resume.pdf" "updated.pdf" --replace '{"old@example.com":"new@example.com"}' --pages 1 1 --once
```

The launcher uses the skill's virtual environment, uv or python3. Without a shell, install dependencies with `python -m pip install -r "<skill-dir>/requirements.txt"` if needed and use `python "<skill-dir>/src/pdf_editor.py"` with the same arguments.

- Match case-sensitive literals. An empty replacement deletes text. Pages are one-based and inclusive. Omit `--pages` for all pages.
- Use `--once` for exactly one hit per rule or `--verify` for bulk edits. Both check character counts and replacement positions before publishing.
- Report only the output path and counts when they match expectations. Inspect the affected area on failure, ambiguity or request. Text can shrink to fit. Scanned images require separate editing.
