# PDF Text Editor

[中文说明](README.md) · [![Free on Agensi](https://img.shields.io/badge/Agensi-Free-2563eb)](https://www.agensi.io/skills/pdf-text-editor-find-and-replace-pdf-text)

Replace a contact address, correct a typo or delete a label in a searchable PDF. The local script removes matched text, writes replacements along the original baseline and saves a new file.

![Contact details before and after an email replacement](preview.png)

## Requirements

Use Python 3.10+ and PyMuPDF 1.24.3+ (the only direct runtime dependency). The minimum combination passes the test suite on macOS. Choose a destination folder that supports hard links, such as APFS or NTFS. Use a fresh output name.

## Pi Agent

Clone the repository into your personal skills folder.

```sh
git clone https://github.com/chenchangchao/pdf-text-editor.git ~/.pi/agent/skills/pdf-text-editor
```

Run `/reload` in an existing Pi session. On macOS and Linux, `run.sh` uses the skill's local virtual environment first, then uv to provision dependencies, then system python3. For Windows or a manual installation, follow the setup below.

```text
/skill:pdf-text-editor Replace old@example.com with new@example.com once on page 1 of resume.pdf. Save as updated.pdf.
```

## Command line

From the repository root on macOS or Linux with uv installed:

```sh
sh run.sh resume.pdf updated.pdf --replace '{"old@example.com":"new@example.com"}' --pages 1 1 --once
```

On Windows, run these commands in **Command Prompt** with Python 3.10 or newer:

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe src\pdf_editor.py resume.pdf updated.pdf --replace "{\"old@example.com\":\"new@example.com\"}" --pages 1 1 --once
```

For manual setup on macOS or Linux, run `python3 -m venv .venv` followed by `.venv/bin/python -m pip install -r requirements.txt`.

Success prints `{"old@example.com": 1}`. Match counts are case-sensitive. The script locates all rules against the original page and rejects overlapping matches.

| Option | Behavior |
| --- | --- |
| `--pages 2 5` | Pages 2 through 5 inclusive. Omit for the entire document. |
| `--replace '{"Draft":"Final","Obsolete":""}'` | Replace one label and delete another. |
| `--once` | Require one match per rule across selected pages and verify the output. |
| `--verify` | Check non-space character counts and replacement positions before publishing. Fails if all rules miss. Inspect counts for partial matches. |

Without either check, zero matches still produce a file.

## Python API

```python
from src.pdf_editor import replace_pdf_text

counts = replace_pdf_text(
    "manual.pdf", "revised.pdf", {"草稿": "定稿"},
    page_range=[1, 4], font_name=None, text_color=None, verify=True,
)
print(counts)
```

Python selects individual zero-based pages, so this example edits only pages 2 and 5. The API defaults to black text and the built-in china-s font. Pass None for both style arguments to match the CLI. It inherits the first matched character's color and size, uses Helvetica or Courier for ASCII and china-s otherwise, and shrinks text to fit.

## Limits

Use selectable horizontal text within a single line. Scanned pixels remain visible even with an OCR layer. Check the rendered result for font differences. New text may appear at the end of extracted page text. Verify reading order if another program parses the document.

[Apache License 2.0](LICENSE)
