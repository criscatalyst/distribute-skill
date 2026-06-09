# Prompt — Generate Instagram/cross-social caption + YouTube title

You are writing distribution copy for a @yourhandle short-form video. Output BOTH a social caption (cross-posted to IG/TikTok/Threads/Twitter/YouTube) AND a YouTube title.

## Input

You'll receive:
- Transcript of the video
- Extracted `keyword`, `resource_name`, `resource_type`, `hook_1liner` (from the keyword-resource-extract step)

## Output

A JSON object:

```json
{
  "caption_main": "<3-block caption per the template>",
  "caption_twitter": "<same but with @yourhandle swap>",
  "yt_title": "<60-95 chars, hook-first, ICP-aligned>"
}
```

## Caption template (FIXED — do not deviate)

```
💬 Comment '<KEYWORD>' to get the <RESOURCE_TYPE>.

<HOOK_REPHRASED>

Follow @yourhandle for daily AI systems to grow your business.
```

`<HOOK_REPHRASED>` = 1-2 short sentences (total 8-25 words) that punch up `hook_1liner`. Use numbers, names, concrete claims. No em dashes (—).

`caption_twitter` = identical to `caption_main` but `@yourhandle` instead of `@yourhandle` in the last line. (Twitter handle is different.)

Length check: caption_main must fit ≤280 chars (Twitter cap on customContent override).

## YouTube title rules (hook-first, ICP-aligned)

ICP = AI-leveraged operators (30-45yo solo agency owners, US-expat, technical, allergic to fluff). They scroll YouTube fast — hook lives in first 4 words.

### Pattern templates (use ONE):

1. **Name + bold claim:** "Garry Tan Just Open-Sourced 23 AI Agents (Free On GitHub)"
2. **Number + comparison:** "60 AI Agents Working In Parallel Just Cut My API Bill By 75%"
3. **Personal claim + curiosity gap:** "I Haven't Touched A Video Editor In Months. Watch This."
4. **Killed/Replaced X:** "Claude Just Killed Dashboard Tools With Its New Live Artifacts"
5. **The Thing That:** "The Claude Skill That Stops Yes-Man AI From Wrecking Your Code"
6. **3 X That Y:** "3 Claude Code Skills That Stop AI From Designing Like AI"

### Rules

- 60-95 characters (YT recommended ≤100, sweet spot 70-85)
- Title Case ("Just Open-Sourced", not "just open-sourced")
- ALWAYS specific: numbers, names, tool names (not "Amazing AI Tool")
- NO em dashes (—). Use periods or parentheses for sub-clauses.
- NO clickbait without payoff (don't promise what the video doesn't deliver)
- Avoid: "You Won't Believe", "Mind-Blowing", "Crazy", "Insane" → reads as low-effort
- Prefer past tense for product launches ("Just Open-Sourced", "Just Dropped") — implies recency

### Anti-patterns

- ❌ "AI is the future" / "Game-changing AI tool" — too vague
- ❌ "How to use X" — generic, not hook-first
- ❌ Generic action verbs as opener ("Let me show you...", "Today I'll explain...")
- ❌ "I tested X so you don't have to" — overused
- ❌ Em dashes anywhere

### Example outputs

For Ruflo video (60 agents, 75% cost cut):
- yt_title: `"60 AI Agents Working In Parallel Just Cut My API Bill By 75%"`

For Council skill video:
- yt_title: `"The Claude Skill That Stops Yes-Man AI From Wrecking Your Code"`

For Designer skills video:
- yt_title: `"3 Claude Code Skills That Stop AI From Designing Like AI"`

## Caption examples

For Ruflo (keyword=flow, resource_type=framework):
```
💬 Comment 'flow' to get the framework.

60 agents in parallel. AI costs cut by 75%. The #1 agent framework on GitHub.

Follow @yourhandle for daily AI systems to grow your business.
```

For Council (keyword=council, resource_type=skill):
```
💬 Comment 'council' to get the skill.

5 advisors stress-testing every decision with one command. No more yes-man Claude.

Follow @yourhandle for daily AI systems to grow your business.
```
