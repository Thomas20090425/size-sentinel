from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List


@dataclass
class CheckResult:
    path: str
    baseline_bytes: int
    current_bytes: int
    growth_bytes: int
    growth_pct: float
    max_growth_pct: float
    max_growth_bytes: int
    exceeded: bool


def format_bytes(num: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    n = float(num)
    for unit in units:
        if n < 1024 or unit == units[-1]:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{num} B"


def directory_size_bytes(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            total += p.stat().st_size
    return total


def snapshot(paths: Iterable[Path], root: Path) -> Dict[str, int]:
    data: Dict[str, int] = {}
    for path in paths:
        abs_path = (root / path).resolve() if not path.is_absolute() else path.resolve()
        if not abs_path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")
        size = directory_size_bytes(abs_path) if abs_path.is_dir() else abs_path.stat().st_size
        data[str(path)] = size
    return data


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


def run_check(
    baseline: Dict[str, int],
    current: Dict[str, int],
    default_max_growth_pct: float,
    default_max_growth_bytes: int,
    per_path_limits: Dict[str, Dict[str, float | int]] | None = None,
) -> List[CheckResult]:
    per_path_limits = per_path_limits or {}
    results: List[CheckResult] = []

    for path, base in baseline.items():
        now = current.get(path)
        if now is None:
            continue

        growth = now - base
        growth_pct = 0.0 if base == 0 else (growth / base) * 100

        limits = per_path_limits.get(path, {})
        max_pct = float(limits.get("max_growth_pct", default_max_growth_pct))
        max_bytes = int(limits.get("max_growth_bytes", default_max_growth_bytes))

        exceeded = growth > 0 and (growth_pct > max_pct or growth > max_bytes)

        results.append(
            CheckResult(
                path=path,
                baseline_bytes=base,
                current_bytes=now,
                growth_bytes=growth,
                growth_pct=growth_pct,
                max_growth_pct=max_pct,
                max_growth_bytes=max_bytes,
                exceeded=exceeded,
            )
        )

    return sorted(results, key=lambda r: r.path)
