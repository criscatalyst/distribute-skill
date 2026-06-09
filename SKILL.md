---
name: distribute
description: Distribute a batch of short-form videos end-to-end — transcribe → extract keywords/resources → find or create resource links → create BooSend comment-to-DM automations (drafts) → generate captions + YouTube titles → prepare Late scheduling at 14:30 IT daily. ONE final confirmation gates the irreversible push (BooSend activation + Late upload). Trigger when Cris says "distribute this batch", "distribute these videos", "/distribute", "lancia questa batch", or after rendering a folder of short-form mp4s ready to launch.
---

# /distribute — Shortform Batch Launch Automation

End-to-end automation: from rendered mp4s → BooSend DM automations + Late scheduled posts on IG, Threads, TikTok, Twitter, YouTube. Replicates the manual process executed for `ai-video-part-2` on 2026-05-26.

**Promise:** ~30 minutes manual work → ~2 minutes review of one final plan.

## When to use

- User says "distribute this batch", "lancia questa batch", "/distribute", "distribute <folder>"
- After rendering a folder of short-form mp4s ready for cross-platform launch
- For Reels/Shorts only (9:16, ≤90s). NOT for long-form, carousels, photos

DO NOT trigger for: single video posts, edits, drafts, anything not a multi-video batch ready to schedule.

## Core philosophy: 1 confirmation, all-or-nothing

The skill operates in 2 sequential phases:

1. **Autonomous phase (no user input):** Steps 1-7 below. Everything reversible (whisper, LLM analysis, web search, Notion page in private workspace, BooSend DRAFTS, Late dry-run). Best-effort decisions; ambiguities flagged in the final report instead of pausing for confirmation.

2. **Final gate (1 confirmation):** Skill presents a structured markdown report. User says "vai" → skill executes irreversible push (BooSend activate + Late upload). User says "modify X" → skill applies + re-presents. User says "abort" → skill cancels BooSend drafts.

**This is the most important rule.** Do NOT ask for intermediate confirmation. Reference: [[one-confirmation-skills]].

## How to invoke

User syntax:
```
/distribute [folder]
/distribute media-ready/<batch-folder>
```

If `[folder]` omitted: use cwd if it contains mp4s, else ask which folder.

## Workflow (Steps 1-7 are all autonomous)

### Step 0 — Scan input
```bash
python3 ~/.claude/skills/distribute/pipeline.py scan <folder>
```
Returns JSON: `batch_slug`, list of videos with `slot`, `file`, `filename`, `size_mb`, `duration_sec`.

Save scan output to `~/.claude/skills/distribute/state/<batch-slug>.json` (creates dir if missing).

### Step 1 — Transcribe (Whisper)
```bash
python3 ~/.claude/skills/distribute/pipeline.py transcribe <folder>
```
Runs whisper turbo, language=en, word_timestamps=True, output_format=all. Skips files that already have `.srt + .json` adjacent.

**Fail-fast:** if any video fails transcription, abort with the file name + whisper stderr.

### Step 2 — Extract keyword/resource/hook per video
For each video's `.json` transcript, call LLM with prompt from:
```
~/.claude/skills/distribute/prompts/keyword-resource-extract.md
```
Output per video: `{keyword, resource_name, resource_type, hook_1liner, confidence, notes}`.

Merge into state JSON. If `confidence: low` for any video, flag in the final report as "⚠️ verify — auto-decided".

### Step 3 — Find or create resource link

For each video:

**Path A (default, ~90%):** WebSearch `<resource_name> <resource_type> official` (or contextual variant). Filter results in this order:
1. Official tool site (e.g. `tasteskill.dev`, `remotion.dev`)
2. GitHub repo (`github.com/<owner>/<repo>`)
3. X/Twitter post by named creator (if creator mentioned in transcript)
4. Anthropic docs / Claude support article (if Anthropic product)

Pick the top match. If 3+ plausible candidates → flag in final report with top-3 list and auto-pick top1.

**Path B (~10% — trigger only if Path A returns nothing canonical OR transcript explicitly says "I made a guide" / "comment X for my guide"):**

Create Notion guide:
- Call `mcp__claude_ai_Notion__notion-create-pages` with:
  - `parent: {"type": "page_id", "page_id": "31b6ee984e8c81c5a5c3fce71df0a535"}` ("🎯 Funnel & Lead Magnets")
  - Content built from template [[notion-guide-format]] adapted to N skills/workflows
  - Title pattern hook-first: "<Bold Claim> — Install Guide" or similar
  - Icon: pick relevant emoji
- Render cover:
  ```bash
  python3 ~/.claude/skills/distribute/cover-render.py \
    --wordmark-main "<Topic>" --wordmark-accent "<Word2>" \
    --subtitle "<8-12 words buyer-aligned>" \
    --logo-pair logo_claude_plus_laptop \
    --output ~/Desktop/<slug>-cover.png
  ```
- Note in final report: "Notion page created, cover saved to ~/Desktop/. Upload manually and paste public link before final confirm."
- For now, store `resource_url` as the internal `notion.so/<id>` link. Cris will replace with public `notion.site/...` URL before push.

### Step 4 — Generate caption + YouTube title
For each video, LLM call with prompt from:
```
~/.claude/skills/distribute/prompts/caption-yt-title.md
```
(Bible reference: `prompts/yt-title-rules.md` for the 6 YT title patterns + ICP rules.)

Output: `caption_main`, `caption_twitter` (with @yourhandle swap), `yt_title`.

### Step 5 — Build BooSend DRAFTS (one per video)
Standard from [[boosend-dm-standard]]:
- **Bypass `create_automation`** (avoids basic-agent intake loop). Call `mcp__claude_ai_BooSend__confirm_create_automation` directly with hand-built graph:
  ```json
  {
    "nodes": [
      {"id": "trigger-1", "type": "trigger", "position": {"x": 100, "y": 150},
       "data": {"triggerConditions": [{"id": "tc-1", "type": "comment",
                 "commentKeywords": ["<keyword>"], "mediaTarget": "all",
                 "replyToCommentEnabled": true, "replyMode": "static",
                 "replyCommentContent": "hey, did you get the link?"}]}},
      {"id": "msg-1", "type": "instagram", "position": {"x": 450, "y": 150},
       "data": {"messageType": "text", "content": "<DM text>",
                "buttons": [
                  {"id": "btn-1", "title": "Get the <resource_type>", "actionType": "url", "url": "<resource_url>"},
                  {"id": "btn-2", "title": "Automate your Biz", "actionType": "url",
                   "url": "https://your-offer-link.example/"}
                ]}}
    ],
    "edges": [{"id": "e1", "source": "trigger-1", "target": "msg-1", "sourceHandle": null}]
  }
  ```
- `activate: false` (always DRAFT initially)
- `instagram_account: "yourhandle"`
- `name`: `<Batch Name> - V<slot> <Resource Name>` (Batch Name derives from `batch_slug` with title case)

DM `content` (different from social caption — shorter, conversational):
```
Here's the <resource_name> — <hook condensed to ~12 words>.

<one-line punchy payoff> 👇
```

Store `automation_id` in state JSON.

### Step 6 — Collision check
- Read all `~/Claude Code workspace/Criscatalyst/.claude-memory/wiki/content/*-keywords.md`
- Call `mcp__claude_ai_BooSend__list_automation_triggers` to fetch live keyword list
- For each new keyword: mark `unique: true/false` (false if appears elsewhere)
- Save to state JSON

### Step 7 — Build Late dry-run config
```bash
python3 ~/.claude/skills/distribute/pipeline.py build-late-config --state <state.json>
```
Generates `~/.claude/skills/distribute/state/<batch-slug>-late-config.json` with schedule starting at next 14:30 IT (today if before, else tomorrow), +1 day per video, DST-aware UTC conversion.

Run dry-run to verify payload shape:
```bash
python3 ~/.claude/skills/distribute/pipeline.py dry-late --config <config.json>
```

### Step 8 — PRESENT FINAL PLAN TO USER (the only checkpoint)

Print a structured markdown report (NOT inside a code block — readable):

```
# Distribute Plan — <Batch Name>

## Schedule (Europe/Rome 14:30 daily)
| # | Date IT | File | Keyword | Status |
|---|---------|------|---------|--------|
| 1 | 2026-XX-XX 14:30 | ruflo.mp4 | flow | ✅ unique → will activate |
| 2 | 2026-XX-XX 14:30 | ... | skills | ⚠️ collision (existing: V5 SB Plugin) → stays draft |

## Resources
| # | Resource | Link | Type |
|---|----------|------|------|
| 1 | Ruflo framework | github.com/ruvnet/ruflo | repo |

## Captions
[verbatim per video]

## YouTube Titles
[per video]

## BooSend Drafts Created
| # | Auto ID | Keyword | Will Activate? |
|---|---------|---------|----------------|
| 1 | abc123  | flow    | ✅ yes |

## Notion Pages (if Path B fired)
- V3: notion.so/<id> — cover at ~/Desktop/<slug>-cover.png
- ⚠️ Upload cover manually + paste public URL before "vai"

## ⚠️ Items flagged for review
- V2: ambiguous URL — auto-picked <link>, alternatives: [link2, link3]

---

Reply "vai" to commit, "modify X" to edit, "abort" to cancel.
```

Wait for user input.

### Step 9 — Commit (only after "vai")

1. **Activate BooSend automations with `unique: true`:**
   - For each, call `mcp__claude_ai_BooSend__confirm_create_automation` again with same graph but `activate: true` AND `automation_id: <existing id>` to update in place
2. **Late apply:**
   ```bash
   python3 ~/.claude/skills/distribute/pipeline.py apply-late --config <config.json>
   ```
3. **Save log** to `media-ready/<batch>/late-schedule-log.json` (handled by pipeline.py)
4. **Update wiki keyword history:**
   - Write `~/Claude Code workspace/Criscatalyst/.claude-memory/wiki/content/<batch-slug>-keywords.md`
   - Append entry to `MEMORY.md` index under Content Strategy section
5. **Output final summary to user:**
   - All Late post_ids, BooSend automation IDs + status, links to dashboards

### Step 10 — Modify / Abort handling

- **"modify caption V2 to: ..."** → update state, re-display only the changed sections, wait again
- **"change keyword V3 to: ..."** → re-run collision check + update BooSend draft, wait again
- **"abort"** → for each BooSend draft created in this run, delete via BooSend MCP (or mark abandoned in state file). Stop. Do not apply Late.

## Files

- `~/.claude/skills/distribute/SKILL.md` — this file
- `~/.claude/skills/distribute/pipeline.py` — Python orchestrator (scan, transcribe, late prep)
- `~/.claude/skills/distribute/cover-render.py` — Notion cover renderer (Path B)
- `~/.claude/skills/distribute/prompts/keyword-resource-extract.md` — Step 2 prompt
- `~/.claude/skills/distribute/prompts/caption-yt-title.md` — Step 4 prompt
- `~/.claude/skills/distribute/prompts/yt-title-rules.md` — YT title bible
- `~/.claude/skills/distribute/state/<batch-slug>.json` — per-batch state (created at runtime)
- `~/Claude Code workspace/Criscatalyst/scripts/late-batch-schedule.py` — generic Late upload+schedule (invoked by pipeline.py)

## Reference wiki

- [[boosend-dm-standard]] — BooSend DM pattern (2-button rule, draft default, MCP intake bypass)
- [[notion-guide-format]] — Path B Notion guide template
- [[notion-guide-cover]] — cover image pattern + assets
- [[one-confirmation-skills]] — the 1-confirmation UX rule this skill follows
- [[ai-video-part-2-keywords]] — first batch's keyword history (reference shape for new `<batch-slug>-keywords.md`)

## Late API account IDs

Hardcoded in `pipeline.py`. Source of truth: `your project config`.

## Gotchas / Failure modes

1. **Public reply-to-comment via API non funziona affidabilmente** → anche con i field names corretti (`replyToCommentEnabled: true, replyMode: "static", replyCommentContent: "..."`), `update_automation_node` ritorna success ma la UI BooSend mantiene la textarea vuota e la reply non firea. Soluzione: NON tentare di setarlo via API. Includi i campi nel graph per future compatibility, ma nel plan finale (Step 8) flagga sempre: "👋 Manual step: dopo 'vai', aggiungi reply text 'hey, did you get the link?' nell'UI BooSend per V1-VN (5 sec/automation)". Vedi [[boosend-dm-standard]] gotcha.
2. **Whisper hangs/crashes** → fail-fast in Step 1. Tell user which file + stderr last 300 chars.
2. **WebSearch returns nothing canonical** → trigger Path B (Notion guide creation).
3. **Notion MCP rejected by auto-mode classifier** → the auto-mode classifier may deny `notion-create-pages` calls. If this happens, surface the rejection in the final report instead of failing silently; the user can then authorize manually.
4. **BooSend MCP basic-agent intake loop** → AVOID by calling `confirm_create_automation` directly (never `create_automation`). Documented in [[boosend-dm-standard]].
5. **BooSend MCP Cloudflare 502** → retry after 75s, same payload (idempotent).
6. **Late upload fails (file too large >500MB)** → unlikely for short-form (<300MB typical), but fail with file size + Late response body.
7. **YT Shorts ≥60s** → 60-70s usually OK; >75s may bounce. Note in final report if any video exceeds 70s.
8. **DST boundary** → `pipeline.py` handles it (Europe/Rome → UTC). Italy = UTC+2 DST (Mar-Oct), UTC+1 standard.
9. **Cris answers "vai" before uploading the Notion cover** → if any Path B resource still has `notion.so/<id>` instead of public `notion.site/...`, abort with reminder "upload cover + paste public URL first".
10. **State JSON corrupted between runs** → state files are per-batch. Delete and re-run if needed (BooSend drafts left dangling can be deleted from dashboard).

## Anti-patterns

- ❌ DO NOT ask for confirmation between Step 0 and Step 8. The whole point is autonomous mode.
- ❌ DO NOT use `mcp__claude_ai_BooSend__create_automation` (forces intake loop). Always `confirm_create_automation`.
- ❌ DO NOT activate BooSend automations before user says "vai".
- ❌ DO NOT call Late `--apply` before user says "vai".
- ❌ DO NOT post immediately (no `publishNow: true`). Always `scheduledFor` future time.
- ❌ DO NOT skip the keyword collision check. If two batches use the same keyword, the second triggers ambiguity in DM routing.
- ❌ DO NOT modify `scripts/schedule-ai-video-part-2.py` — it's archived as historical reference. Use `late-batch-schedule.py` (generic, config-driven).

## Cleanup if user aborts mid-flow

If user says "abort" after Step 5 (BooSend drafts created):
1. For each `automation_id` in state JSON, attempt deletion (BooSend MCP — `delete_automation` not yet wrapped here; fall back to listing them in the abort summary so user can delete manually from dashboard)
2. If Path B fired (Notion page created): tell user the Notion page exists and they can delete it
3. Cover images in `~/Desktop/` — leave them, user can delete
4. Delete state JSON only after user confirms cleanup is done

## Scope limits (non-goals)

- ❌ NOT for long-form video (>3 min). Shorts/Reels only.
- ❌ NOT for carousels, photos, Stories.
- ❌ Does not edit/re-render videos. Assumes mp4s are final.
- ❌ Does not post immediately. Schedule = always future.
- ❌ Does not handle Direct API IG/Threads/X (uses Late for everything).
- ❌ Does not write hooks or rework video content. Captions only.
- ❌ Does not create complex DM agent flows. Static DM + 2 buttons only.
