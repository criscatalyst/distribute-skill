# /distribute — Shortform Batch Launch Skill (Claude Code)

Open-source Claude Code skill. Take a folder of rendered short-form videos (Reels / Shorts, 9:16) and go end-to-end:

transcribe (local Whisper) → extract keyword + resource per video → find/create a resource link → draft comment-to-DM automations (BooSend) → write captions + YouTube titles → schedule across IG, Threads, TikTok, Twitter, YouTube (via Late / getlate.dev).

**One final confirmation** gates the only irreversible step (publishing + automation activation). Everything before is reversible.

## Setup

1. Drop the `distribute/` folder into `~/.claude/skills/`.
2. Copy `config.example.json` → `config.json` and fill in your own Late (getlate.dev) account IDs. `config.json` is gitignored — your IDs never get committed.
3. Set your `LATE_API_KEY` (and any BooSend creds) in your environment.
4. In Claude Code: `/distribute <folder-of-mp4s>`.

## What's NOT included

Personal scheduling state, account IDs, and API keys are intentionally excluded. This is the skill logic + prompts, not my account. Adapt the config to your own stack.

## Stack it plugs into

- [Late](https://getlate.dev) — multi-platform scheduling
- BooSend — comment-to-DM automations (optional)
- Local OpenAI Whisper — transcription

Built by a solo creator to launch a week of content in one command instead of an afternoon of manual uploads.
