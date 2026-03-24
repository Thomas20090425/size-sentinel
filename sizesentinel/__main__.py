from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from .core import format_bytes, load_json, run_check, save_json, snapshot


def _parse_paths(path_file: Path | None, paths: List[str]) -> List[Path]:
    merged: List[Path] = [Path(p) for p in paths]
    if path_file:
        merged.extend(
            Path(line.strip())
            for line in path_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        )
    if not merged:
        raise ValueError("Provide at least one path via --path or --path-file")
    return merged


def cmd_snapshot(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    paths = _parse_paths(Path(args.path_file) if args.path_file else None, args.path)
    data = snapshot(paths, root)
    payload = {"root": str(root), "snapshot": data}
    save_json(Path(args.output), payload)
    print(f"Wrote baseline snapshot with {len(data)} paths to {args.output}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    baseline_doc = load_json(Path(args.baseline))
    root = Path(args.root or baseline_doc["root"]).resolve()
    baseline = baseline_doc["snapshot"]
    per_path_limits = baseline_doc.get("per_path_limits", {})

    current = snapshot((Path(p) for p in baseline.keys()), root)
    results = run_check(
        baseline=baseline,
        current=current,
        default_max_growth_pct=args.max_growth_pct,
        default_max_growth_bytes=args.max_growth_bytes,
        per_path_limits=per_path_limits,
    )

    failed = False
    for r in results:
        trend = "+" if r.growth_bytes >= 0 else ""
        line = (
            f"{r.path}: baseline={format_bytes(r.baseline_bytes)}, "
            f"current={format_bytes(r.current_bytes)}, "
            f"growth={trend}{format_bytes(r.growth_bytes)} ({trend}{r.growth_pct:.2f}%)"
        )
        if r.exceeded:
            failed = True
            line += f"  [EXCEEDED: >{r.max_growth_pct:.1f}% or >{format_bytes(r.max_growth_bytes)}]"
        print(line)

    if failed:
        print("\nSize Sentinel check FAILED")
        return 2
    print("\nSize Sentinel check PASSED")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sizesentinel",
        description="Track directory/file growth against a baseline for CI and local hygiene.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="Capture a baseline snapshot JSON")
    p_snap.add_argument("--root", default=".", help="Root directory used to resolve relative paths")
    p_snap.add_argument("--path", action="append", default=[], help="Path to include (repeatable)")
    p_snap.add_argument("--path-file", help="Text file with one path per line")
    p_snap.add_argument("--output", default=".size-sentinel.json", help="Output baseline JSON path")
    p_snap.set_defaults(func=cmd_snapshot)

    p_check = sub.add_parser("check", help="Compare current size against a baseline")
    p_check.add_argument("--baseline", default=".size-sentinel.json", help="Baseline JSON path")
    p_check.add_argument("--root", help="Override root path (default comes from baseline)")
    p_check.add_argument("--max-growth-pct", type=float, default=20.0, help="Default max growth percentage")
    p_check.add_argument("--max-growth-bytes", type=int, default=5 * 1024 * 1024, help="Default max growth bytes")
    p_check.set_defaults(func=cmd_check)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
