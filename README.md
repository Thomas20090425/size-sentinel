# Size Sentinel

A lightweight CLI that guards against unexpected file/directory growth by comparing current size against a saved baseline.

## Problem
Projects and automation folders often grow silently (logs, generated artifacts, cached exports, media dumps). This can:
- break CI disk limits,
- bloat repos and backups,
- hide accidental output leaks.

## Solution
**Size Sentinel** snapshots selected paths and later checks growth against configurable thresholds (percentage and absolute bytes). It is CI-friendly and returns non-zero on violations.

## Setup
```bash
cd /path/to/size-sentinel
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Or run directly without install:
```bash
PYTHONPATH=. python -m sizesentinel --help
```

## Usage
Create baseline:
```bash
PYTHONPATH=. python -m sizesentinel snapshot \
  --root /path/to/workspace \
  --path logs \
  --path exports \
  --output .size-sentinel.json
```

Check growth:
```bash
PYTHONPATH=. python -m sizesentinel check \
  --baseline .size-sentinel.json \
  --max-growth-pct 15 \
  --max-growth-bytes 10485760
```

Exit codes:
- `0` pass
- `2` growth exceeded
- other non-zero values indicate runtime errors

## Architecture
- `sizesentinel/core.py`: snapshot + comparison logic
- `sizesentinel/__main__.py`: CLI argument parsing and command handlers
- `tests/test_core.py`: behavior tests

Data model (`.size-sentinel.json`):
```json
{
  "root": "/abs/path",
  "snapshot": {
    "logs": 120340,
    "exports": 8812344
  },
  "per_path_limits": {
    "logs": { "max_growth_pct": 10, "max_growth_bytes": 1048576 }
  }
}
```

## Validation
Run tests:
```bash
PYTHONPATH=. python -m unittest discover -s tests -p 'test_*.py'
```

Run CLI smoke test:
```bash
PYTHONPATH=. python -m sizesentinel --help
```

## Limitations
- Current implementation follows symlink behavior from `Path.rglob`/filesystem defaults.
- No ignore-glob support yet.
- Size check only; does not detect file-count growth separately.

## Future Improvements
- `.gitignore`-style exclude patterns
- JSON and Markdown report output modes
- optional "auto-refresh baseline" workflow after approval
- GitHub Action template

## Attribution & License
This project is an original implementation created for Thomas.
No third-party code was copied into this repository.

Licensed under the MIT License (see `LICENSE`).

---
Created (UTC): 2026-03-24
Author/Credits: Thomas20090425
