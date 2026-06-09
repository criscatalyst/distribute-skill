"""distribute skill — orchestrator for shortform batch → BooSend + Late automation.

This is the Python orchestrator. Claude main loop handles MCP/WebSearch calls;
this script handles deterministic Python work (scan, whisper, late prep).

Sub-commands:
  scan <folder>              → list mp4 files + durations, output JSON
  transcribe <folder>        → run whisper on mp4s that don't have transcripts yet
  build-late-config <state>  → from state JSON, build late-batch-schedule config
  apply-late <config>        → calls scripts/late-batch-schedule.py --apply

State JSON path: <skill-dir>/state/<batch-slug>.json
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

WORKSPACE = Path(os.environ.get("DISTRIBUTE_WORKSPACE", Path.home() / "workspace"))
SKILL_DIR = Path(__file__).resolve().parent
STATE_DIR = SKILL_DIR / "state"
LATE_SCRIPT = WORKSPACE / "scripts/late-batch-schedule.py"

# Fill these with YOUR own Late (getlate.dev) account + profile IDs.
# Get them from GET https://getlate.dev/api/v1/accounts (the _id and profileId._id fields).
# Or override via a local config.json (gitignored) — see config.example.json.
LATE_ACCOUNTS = {
    "instagram": {"accountId": "YOUR_INSTAGRAM_ACCOUNT_ID", "profileId": "YOUR_PROFILE_ID"},
    "threads":   {"accountId": "YOUR_THREADS_ACCOUNT_ID",   "profileId": "YOUR_PROFILE_ID"},
    "tiktok":    {"accountId": "YOUR_TIKTOK_ACCOUNT_ID",    "profileId": "YOUR_PROFILE_ID"},
    "twitter":   {"accountId": "YOUR_TWITTER_ACCOUNT_ID",   "profileId": "YOUR_PROFILE_ID"},
    "youtube":   {"accountId": "YOUR_YOUTUBE_ACCOUNT_ID",   "profileId": "YOUR_PROFILE_ID"},
}
# Optional: load real IDs from a gitignored config.json so you never commit them.
_cfg = Path(__file__).parent / "config.json"
if _cfg.exists():
    try:
        _data = json.loads(_cfg.read_text())
        LATE_ACCOUNTS.update(_data.get("late_accounts", {}))
    except Exception:
        pass
FOLLOW_LINE = "Follow @yourhandle for daily content."
FOLLOW_LINE_TWITTER = "Follow @yourhandle for daily content."


def slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return s or "batch"


def ffprobe_duration(mp4: Path) -> float:
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(mp4)],
            capture_output=True, text=True, timeout=15,
        )
        return float(out.stdout.strip()) if out.returncode == 0 else 0.0
    except Exception:
        return 0.0


def cmd_scan(args):
    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        sys.exit(f"❌ Not a folder: {folder}")
    mp4s = sorted(folder.glob("*.mp4"))
    if not mp4s:
        sys.exit(f"❌ No mp4 files in {folder}")

    videos = []
    for i, mp4 in enumerate(mp4s, 1):
        size_mb = mp4.stat().st_size // (1024 * 1024)
        dur = ffprobe_duration(mp4)
        videos.append({
            "slot": i,
            "file": str(mp4),
            "filename": mp4.name,
            "size_mb": size_mb,
            "duration_sec": round(dur, 1),
        })
    print(json.dumps({"folder": str(folder), "batch_slug": slug(folder.name), "videos": videos}, indent=2))


def cmd_transcribe(args):
    folder = Path(args.folder).expanduser().resolve()
    mp4s = sorted(folder.glob("*.mp4"))
    if not mp4s:
        sys.exit(f"❌ No mp4 files in {folder}")

    whisper_bin = "/opt/homebrew/bin/whisper"
    if not Path(whisper_bin).exists():
        sys.exit("❌ whisper CLI not found. Install: pip3 install openai-whisper")

    results = []
    for mp4 in mp4s:
        srt = mp4.with_suffix(".srt")
        jsn = mp4.with_suffix(".json")
        if srt.exists() and jsn.exists():
            results.append({"file": mp4.name, "status": "exists", "srt": str(srt), "json": str(jsn)})
            continue
        print(f"[transcribe] {mp4.name} ...", file=sys.stderr)
        cmd = [
            whisper_bin, str(mp4),
            "--model", "turbo",
            "--output_format", "all",
            "--output_dir", str(folder),
            "--word_timestamps", "True",
            "--language", "en",
            "--verbose", "False",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if proc.returncode != 0:
            sys.exit(f"❌ whisper failed on {mp4.name}: {proc.stderr[:300]}")
        results.append({"file": mp4.name, "status": "transcribed", "srt": str(srt), "json": str(jsn)})

    print(json.dumps({"transcripts": results}, indent=2))


def next_14_30_it() -> datetime:
    """Return next 14:30 Europe/Rome as a tz-aware UTC datetime.
    14:30 IT during DST (mar-oct) = 12:30 UTC. Outside DST (oct-mar) = 13:30 UTC.
    Heuristic DST: last Sun of March → last Sun of October."""
    now = datetime.now(timezone.utc)
    year = now.year

    def last_sunday(y, m):
        d = datetime(y, m, 28, tzinfo=timezone.utc)
        while d.weekday() != 6:
            d -= timedelta(days=1)
        return d

    dst_start = last_sunday(year, 3).replace(hour=1)  # 01:00 UTC = 02:00 CET → 03:00 CEST
    dst_end = last_sunday(year, 10).replace(hour=1)   # 01:00 UTC = 03:00 CEST → 02:00 CET
    in_dst = dst_start <= now < dst_end
    target_utc_hour = 12 if in_dst else 13
    target_utc_min = 30

    candidate = now.replace(hour=target_utc_hour, minute=target_utc_min, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate


def cmd_build_late_config(args):
    state = json.loads(Path(args.state).expanduser().read_text())
    batch_slug = state["batch_slug"]
    log_path = f"media-ready/{batch_slug}/late-schedule-log.json"

    start = next_14_30_it()
    videos_cfg = []
    for i, v in enumerate(state["videos"]):
        scheduled = start + timedelta(days=i)
        videos_cfg.append({
            "slot": v["slot"],
            "file": v["file"],
            "keyword": v["keyword"],
            "resource_type": v["resource_type"],
            "hook": v["hook"],
            "yt_title": v["yt_title"],
            "scheduled_for_utc": scheduled.strftime("%Y-%m-%dT%H:%M:%S"),
        })

    cfg = {
        "log_path": log_path,
        "follow_line": FOLLOW_LINE,
        "follow_line_twitter": FOLLOW_LINE_TWITTER,
        "accounts": LATE_ACCOUNTS,
        "videos": videos_cfg,
    }
    out = STATE_DIR / f"{batch_slug}-late-config.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, indent=2))
    print(json.dumps({"config_path": str(out), "first_post_utc": videos_cfg[0]["scheduled_for_utc"]}, indent=2))


def cmd_apply_late(args):
    """Invoke late-batch-schedule.py --apply with the prepared config."""
    config = Path(args.config).expanduser().resolve()
    if not config.exists():
        sys.exit(f"❌ Config not found: {config}")
    cmd = ["python3", str(LATE_SCRIPT), "--config", str(config), "--apply"]
    subprocess.run(cmd, check=True)


def cmd_dry_late(args):
    """Invoke late-batch-schedule.py --dry with the prepared config."""
    config = Path(args.config).expanduser().resolve()
    cmd = ["python3", str(LATE_SCRIPT), "--config", str(config), "--dry"]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan")
    s.add_argument("folder")

    s = sub.add_parser("transcribe")
    s.add_argument("folder")

    s = sub.add_parser("build-late-config")
    s.add_argument("--state", required=True)

    s = sub.add_parser("apply-late")
    s.add_argument("--config", required=True)

    s = sub.add_parser("dry-late")
    s.add_argument("--config", required=True)

    args = ap.parse_args()
    {"scan": cmd_scan, "transcribe": cmd_transcribe,
     "build-late-config": cmd_build_late_config,
     "apply-late": cmd_apply_late, "dry-late": cmd_dry_late}[args.cmd](args)


if __name__ == "__main__":
    main()
