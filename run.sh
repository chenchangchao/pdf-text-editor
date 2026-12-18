#!/bin/sh
set -eu

skill_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
script="$skill_dir/src/pdf_editor.py"
if [ -x "$skill_dir/.venv/bin/python" ]; then
    exec "$skill_dir/.venv/bin/python" "$script" "$@"
fi
if command -v uv >/dev/null 2>&1; then
    RUST_LOG=error exec uv run --quiet --no-project --python ">=3.10" --with-requirements "$skill_dir/requirements.txt" python "$script" "$@"
fi
exec python3 "$script" "$@"
