#!/usr/bin/env python3
"""
GitHub Contribution Graph Pixel-Art Generator (2026 Calendar Aligned).

Maps a 7x53 ASCII matrix strictly onto 2026 calendar dates:
  - 2026-01-01 is Thursday (col=0, row=4)
  - 2026-12-31 is Thursday (col=52, row=4)
  - Out-of-range cells (before 2026-01-01 or after 2026-12-31) are ignored.

Usage:
  python scripts/draw_2026_art.py --preview
  python scripts/draw_2026_art.py --apply
  python scripts/draw_2026_art.py --reset
"""

from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Editable 7x53 Pixel-Art Matrix (Rows: Sun=0..Sat=6, Cols: 0..52)
# Characters: '.' = 0, '1' = 4, '2' = 8, '3' = 12, '4' = 16 commits/day
# Design: Twin Ascension Mountain Peaks + Centered KGX Monogram (cols 2..50)
# ---------------------------------------------------------------------------
ART_GRID = [
    "..221....4.................................4....122..",  # Sun (row 0)
    "..2.....343......4...4...444...4...4......343.....2..",  # Mon (row 1)
    "..3....23432.....4..4...4.......4.4......23432....3..",  # Tue (row 2)
    "..3...1234321....444....4..44....4......1234321...3..",  # Wed (row 3)
    "..3..122343221...4..4...4...4...4.4....122343221..3..",  # Thu (row 4)
    "..2.11223332211..4...4...444...4...4..11223332211.2..",  # Fri (row 5)
    "..2211223332211.......................1122333221122..",  # Sat (row 6)
]

LEVEL_COMMITS = {
    ".": 0,
    "1": 4,
    "2": 8,
    "3": 12,
    "4": 16,
}

AUTHOR_NAME = "Kaveesha Gimsara"
AUTHOR_EMAIL = "kaveeshagimsara84@gmail.com"
TIMEZONE_OFFSET = "+0530"

START_DATE = datetime.date(2026, 1, 1)
END_DATE = datetime.date(2026, 12, 31)
# Sunday=0 .. Saturday=6
START_ROW = (START_DATE.weekday() + 1) % 7  # 4 for Thursday 2026-01-01
NUM_ROWS = 7
NUM_COLS = 53

ACTIVITY_DIR = Path(".activity")
ART_LOG_PATH = ACTIVITY_DIR / "2026-contribution-art.log"
BASE_COMMIT_PATH = ACTIVITY_DIR / "base_commit.txt"

COMMIT_MESSAGES = [
    "chore(activity): refine layout spacing",
    "style(ui): tune visual contrast tokens",
    "docs(notes): update architecture log",
    "chore(sync): calibrate daily build step",
    "refactor(grid): align responsive proportions",
    "build(assets): optimize vector geometry",
]


def validate_grid() -> None:
    if len(ART_GRID) != NUM_ROWS:
        raise ValueError(f"ART_GRID must have {NUM_ROWS} rows, found {len(ART_GRID)}")
    for r, row in enumerate(ART_GRID):
        if len(row) != NUM_COLS:
            raise ValueError(f"Row {r} must have {NUM_COLS} columns, found {len(row)}")
        invalid = set(row) - set(LEVEL_COMMITS)
        if invalid:
            raise ValueError(f"Row {r} contains invalid chars: {sorted(invalid)}")


def cell_to_date(col: int, row: int) -> datetime.date | None:
    """Strictly map (col, row) on the 2026 GitHub grid to its real calendar date."""
    day_offset = col * NUM_ROWS + row - START_ROW
    candidate = START_DATE + datetime.timedelta(days=day_offset)
    if START_DATE <= candidate <= END_DATE:
        return candidate
    return None


def collect_planned_days() -> list[tuple[datetime.date, int, int, int, int]]:
    """Return chronologically sorted (date, col, row, level_num, commits) for active cells."""
    planned = []
    for col in range(NUM_COLS):
        for row in range(NUM_ROWS):
            target_date = cell_to_date(col, row)
            if target_date is None:
                continue
            ch = ART_GRID[row][col]
            commits = LEVEL_COMMITS[ch]
            if commits > 0:
                planned.append((target_date, col, row, int(ch), commits))
    planned.sort(key=lambda item: item[0])
    return planned


def run_git(args: list[str], input_bytes: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        input=input_bytes,
        capture_output=True,
        check=check,
    )


def ensure_repo_root() -> Path:
    res = run_git(["rev-parse", "--show-toplevel"])
    root = Path(res.stdout.decode("utf-8").strip())
    os.chdir(root)
    return root


def ensure_local_exclude(pattern: str) -> None:
    """Keep base_commit.txt untracked & invisible to git status without editing tracked files."""
    git_dir = Path(run_git(["rev-parse", "--git-dir"]).stdout.decode("utf-8").strip())
    exclude_file = git_dir / "info" / "exclude"
    exclude_file.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude_file.read_text(encoding="utf-8") if exclude_file.exists() else ""
    lines = existing.splitlines()
    if pattern not in lines:
        with exclude_file.open("a", encoding="utf-8") as fh:
            if existing and not existing.endswith("\n"):
                fh.write("\n")
            fh.write(f"{pattern}\n")


def cmd_preview() -> None:
    validate_grid()
    planned = collect_planned_days()

    # Compute first column of each month Jan..Dec
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_first_col: dict[int, int] = {}
    for col in range(NUM_COLS):
        for row in range(NUM_ROWS):
            d = cell_to_date(col, row)
            if d and d.month not in month_first_col:
                month_first_col[d.month] = col

    header_chars = [" "] * NUM_COLS
    for m_num, col in month_first_col.items():
        label = month_names[m_num - 1]
        for idx, ch in enumerate(label):
            if col + idx < NUM_COLS and header_chars[col + idx] == " ":
                header_chars[col + idx] = ch

    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    print("\n=== 2026 GitHub Contribution Grid Preview (kaveeshagimsara) ===")
    print("     " + "".join(header_chars))
    for row in range(NUM_ROWS):
        rendered = []
        for col in range(NUM_COLS):
            d = cell_to_date(col, row)
            if d is None:
                rendered.append(" ")
            else:
                rendered.append(ART_GRID[row][col])
        print(f"{day_labels[row]}  {''.join(rendered)}")

    counts_by_level = {lvl: 0 for lvl in range(1, 5)}
    total_commits = 0
    for _, _, _, lvl, cnt in planned:
        counts_by_level[lvl] += 1
        total_commits += cnt

    print("\n--- Calibration Summary ---")
    print(f"Calendar span : {START_DATE} (row {START_ROW}/Thu) -> {END_DATE} (row {(END_DATE.weekday()+1)%7}/Thu)")
    print(f"Active boxes  : {len(planned)} cells")
    print(f"Total commits : {total_commits} commits")
    print(
        "By level      : "
        + ", ".join(f"L{l}({LEVEL_COMMITS[str(l)]}/day)={counts_by_level[l]}" for l in range(1, 5))
    )
    if planned:
        print(f"Painted dates : {planned[0][0]} -> {planned[-1][0]}")


def day_timestamps(target_date: datetime.date, count: int) -> list[tuple[int, str]]:
    """Generate realistic sorted (unix_epoch, iso_str) timestamps between 09:15:00 and 23:45:00."""
    tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    start_sec = 9 * 3600 + 15 * 60
    end_sec = 23 * 3600 + 45 * 60
    span = end_sec - start_sec
    step = span // max(count, 1)
    stamps = []
    for i in range(count):
        # Deterministic organic jitter inside each slot
        jitter = ((target_date.toordinal() * 31 + i * 97) % max(min(step // 2, 600), 1))
        sec = min(start_sec + i * step + jitter, end_sec)
        hh, rem = divmod(sec, 3600)
        mm, ss = divmod(rem, 60)
        dt = datetime.datetime(target_date.year, target_date.month, target_date.day, hh, mm, ss, tzinfo=tz)
        epoch = int(dt.timestamp())
        iso_str = f"{target_date.isoformat()} {hh:02d}:{mm:02d}:{ss:02d} {TIMEZONE_OFFSET}"
        stamps.append((epoch, iso_str))
    return stamps


def cmd_apply() -> None:
    validate_grid()
    ensure_repo_root()

    branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.decode("utf-8").strip()
    if branch != "main":
        raise RuntimeError(f"Expected to run on branch 'main', currently on '{branch}'")

    status = run_git(["status", "--porcelain"]).stdout.decode("utf-8").strip()
    if status:
        raise RuntimeError(
            "Working tree is not clean. Commit or stash pending changes before running --apply.\n"
            f"{status}"
        )

    if BASE_COMMIT_PATH.exists():
        saved_sha = BASE_COMMIT_PATH.read_text(encoding="utf-8").strip()
        raise RuntimeError(
            f"Art commits already appear active (base commit saved: {saved_sha}). "
            "Run --reset first before re-applying."
        )

    base_sha = run_git(["rev-parse", "HEAD"]).stdout.decode("utf-8").strip()
    ACTIVITY_DIR.mkdir(parents=True, exist_ok=True)
    BASE_COMMIT_PATH.write_text(base_sha + "\n", encoding="utf-8")
    ensure_local_exclude(".activity/base_commit.txt")

    planned = collect_planned_days()
    total_commits = sum(item[4] for item in planned)
    print(f"Saved base commit {base_sha[:7]} -> {BASE_COMMIT_PATH}")
    print(f"Generating {total_commits} commits across {len(planned)} active days via git fast-import...")

    stream_chunks: list[bytes] = []
    log_lines: list[str] = [
        "# 2026 Contribution Art Activity Log (generated by scripts/draw_2026_art.py)",
        f"# Base commit: {base_sha}",
    ]

    commit_seq = 0
    for target_date, col, row, lvl, count in planned:
        stamps = day_timestamps(target_date, count)
        for idx, (epoch, iso_ts) in enumerate(stamps):
            commit_seq += 1
            msg = COMMIT_MESSAGES[(commit_seq + col + row) % len(COMMIT_MESSAGES)]
            full_msg = f"{msg} [{target_date.isoformat()} #{idx + 1}]"
            log_lines.append(f"{iso_ts} | col={col:02d} row={row} L{lvl} | {full_msg}")
            blob_bytes = ("\n".join(log_lines) + "\n").encode("utf-8")
            msg_bytes = full_msg.encode("utf-8")

            header_lines = [f"commit refs/heads/main", f"mark :{commit_seq}"]
            header_lines.append(f"author {AUTHOR_NAME} <{AUTHOR_EMAIL}> {epoch} {TIMEZONE_OFFSET}")
            header_lines.append(f"committer {AUTHOR_NAME} <{AUTHOR_EMAIL}> {epoch} {TIMEZONE_OFFSET}")
            header_lines.append(f"data {len(msg_bytes)}")
            stream_chunks.append(("\n".join(header_lines) + "\n").encode("utf-8"))
            stream_chunks.append(msg_bytes + b"\n")
            if commit_seq == 1:
                stream_chunks.append(f"from {base_sha}\n".encode("utf-8"))
            else:
                stream_chunks.append(f"from :{commit_seq - 1}\n".encode("utf-8"))
            stream_chunks.append(f"M 100644 inline {ART_LOG_PATH.as_posix()}\n".encode("utf-8"))
            stream_chunks.append(f"data {len(blob_bytes)}\n".encode("utf-8"))
            stream_chunks.append(blob_bytes + b"\n")

    stream_chunks.append(b"done\n")
    res = run_git(["fast-import", "--done"], input_bytes=b"".join(stream_chunks), check=False)
    if res.returncode != 0:
        BASE_COMMIT_PATH.unlink(missing_ok=True)
        raise RuntimeError(f"git fast-import failed:\n{res.stderr.decode('utf-8', errors='replace')}")

    # Sync working tree index & HEAD cleanly to the newly updated refs/heads/main
    run_git(["reset", "--hard", "HEAD"])

    changed = run_git(["diff", "--name-only", base_sha, "HEAD"]).stdout.decode("utf-8").strip().splitlines()
    if changed != [ART_LOG_PATH.as_posix()]:
        raise RuntimeError(f"Unexpected files modified compared to base commit: {changed}")

    new_head = run_git(["rev-parse", "--short", "HEAD"]).stdout.decode("utf-8").strip()
    print(f"Success: created {commit_seq} commits on main (HEAD={new_head}).")
    print(f"Only file touched since base commit: {changed[0]}")


def cmd_reset() -> None:
    ensure_repo_root()

    branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.decode("utf-8").strip()
    if branch != "main":
        raise RuntimeError(f"Expected to run on branch 'main', currently on '{branch}'")

    if not BASE_COMMIT_PATH.exists():
        raise RuntimeError(f"No saved base commit found at {BASE_COMMIT_PATH}; nothing to reset.")

    base_sha = BASE_COMMIT_PATH.read_text(encoding="utf-8").strip()
    run_git(["rev-parse", "--verify", f"{base_sha}^{{commit}}"])

    status = run_git(["status", "--porcelain"]).stdout.decode("utf-8").strip()
    if status:
        raise RuntimeError(
            "Working tree has uncommitted changes; aborting reset to protect your work.\n"
            f"{status}"
        )

    run_git(["reset", "--keep", base_sha])
    BASE_COMMIT_PATH.unlink(missing_ok=True)
    if ACTIVITY_DIR.exists() and not any(ACTIVITY_DIR.iterdir()):
        ACTIVITY_DIR.rmdir()

    print(f"Reset main cleanly back to base commit {base_sha[:7]}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="2026 GitHub Contribution Graph Pixel-Art Generator")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--preview", action="store_true", help="Print 2026 calendar-aligned ASCII preview")
    group.add_argument("--apply", action="store_true", help="Generate backdated 2026 art commits on main")
    group.add_argument("--reset", action="store_true", help="Reset main back to saved base_commit.txt")

    args = parser.parse_args()
    try:
        if args.preview:
            cmd_preview()
        elif args.apply:
            cmd_apply()
        elif args.reset:
            cmd_reset()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
