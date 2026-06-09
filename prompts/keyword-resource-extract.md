# Prompt — Extract keyword, resource, hook from short-form transcript

You are analyzing a transcript of a 30-90 second short-form video by @yourhandle about AI tools/Claude Code/automation. Your job: extract structured metadata.

## Input
A Whisper transcript (text + word-level timestamps).

## Output
A JSON object with exactly these keys:

```json
{
  "keyword": "<lowercase single word the CTA tells viewers to comment>",
  "resource_name": "<canonical name of the tool/skill/repo/guide promised>",
  "resource_type": "<one of: skill | repo | guide | plugin | framework | tool | link>",
  "hook_1liner": "<5-15 word punchy line summarizing the value proposition>",
  "confidence": "<high | medium | low>",
  "notes": "<empty or short note flagging ambiguity (e.g. 'two candidate keywords detected')>"
}
```

## Extraction rules

### keyword
- Look at the final 5-10 seconds of the transcript for phrases like:
  - "comment '<X>'"
  - "comment <X> and I'll send you..."
  - "leave a comment <X>"
  - "drop <X> in the comments"
- The keyword is the word/short phrase the viewer should comment. ALWAYS lowercase, single word (or PascalCase for proper names like "Garry").
- If multiple candidates, prefer the one the host says verbatim. Mark `confidence: low` and note in `notes`.

### resource_name
- The named thing being promised. Examples: "Ruflo", "GSTACK", "Live Artifacts", "Council skill", "3 designer skills install guide", "Remotion", "Anthropic Small Business plugin".
- Use the most specific name available, not generic terms ("an AI tool").

### resource_type
Pick the single best match:
- `skill` → Claude Code skill (SKILL.md installable)
- `repo` → GitHub repository (open-source code)
- `guide` → written guide/tutorial/playbook (often Notion, sometimes article)
- `plugin` → installable plugin/extension for an existing app
- `framework` → larger open-source system/library (e.g. agent frameworks)
- `tool` → standalone web app, SaaS, or service
- `link` → fallback for "free link"/"resource" without clear category

### hook_1liner
5-15 words, present tense, punchy. Captures THE central value claim of the video. Examples:
- "60 agents in parallel, AI costs cut by 75%, #1 framework on GitHub"
- "5 advisors stress-testing every decision with one command"
- "Turn code into rendered video without ever opening a timeline"

Avoid:
- ❌ Generic phrases ("amazing tool", "game-changer")
- ❌ Em dashes (—)
- ❌ Quoting verbatim long phrases from the host
- ❌ First-person ("I built", "my favorite")

### confidence + notes
- `high` → keyword + resource both unambiguous in transcript
- `medium` → one of the two requires judgment but only one reasonable answer
- `low` → multiple plausible keywords OR resource is vague ("this tool", "this thing"). MUST add `notes` explaining the ambiguity.

## Examples

**Transcript fragment:** "...60 agents working at the same time...comment flow and I'll send you the link."

```json
{
  "keyword": "flow",
  "resource_name": "Ruflo",
  "resource_type": "framework",
  "hook_1liner": "60 agents in parallel, AI costs cut by 75%",
  "confidence": "high",
  "notes": ""
}
```

**Transcript fragment:** "...comment council and I send you the skill."

```json
{
  "keyword": "council",
  "resource_name": "The Council skill by Ole Lehmann",
  "resource_type": "skill",
  "hook_1liner": "5 advisors stress-testing every decision with one command",
  "confidence": "high",
  "notes": ""
}
```

## Anti-pattern

- Do NOT invent resource names. If the transcript doesn't name the tool, mark `confidence: low` and say so in `notes`.
- Do NOT translate to Italian. Output English.
- Do NOT include the @yourhandle follow CTA in `hook_1liner`.
