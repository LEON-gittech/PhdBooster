# douyin-edge Skill

Automated browsing of Douyin (TikTok Chinese version) to detect and like "edge" (suggestive) content based on a customizable policy.

## Commands

- `browse [targetCount:number=20]` — Start automated browsing. Scrolls through videos, skips livestreams, analyzes each video with vision model, and clicks like for videos that match the edge policy. Stops after `targetCount` edge videos have been liked (or after a safety limit of 100 total videos).

## Configuration

- `policyFile` — Path to the edge policy markdown file. Default: `workspace/edge_policy.md`.
- `visionTool` — Path to the backup vision query script. Default: `workspace/tools/ollama_query.py`.
- `kimiTool` — Path to the primary vision query script (Kimi 2.5). Default: `workspace/tools/kimi_query.py`.
- `scrollWaitMs` — Delay after pressing ArrowDown (milliseconds). Default: `2500`.
- `maxVideos` — Maximum videos to process before stopping (safety limit). Default: `100`.

## Requirements

- OpenClaw browser must be running and focused on Douyin recommendation page (`https://www.douyin.com/?recommend=1`).
- At least one vision model available:
  - **Kimi 2.5** (primary): Requires `KIMI_API_KEY` environment variable set.
  - **Ollama** (fallback): Requires local Ollama server running with `qwen35-uncensored` model.

## How It Works

The skill uses an optimized pipeline to minimize CDP round-trips:

1. **Single `evaluate` call** — Extracts all metadata in one shot: live status, author, title, hashtags, like button ref, and like count.
2. **Live stream detection** — If page text contains "直播中" or "进入直播间", skip immediately.
3. **Text pre-filtering** — If combined text contains non-target keywords (gaming, sports, news, etc.), skip without taking a screenshot (~60% of videos filtered here).
4. **Screenshot + vision analysis** — For potential matches, take a screenshot and run `analyze_edge.py` (Kimi primary → Ollama fallback) with the policy file.
5. **Like + verify** — If `is_edge=true`, click the like button ref, then re-evaluate to check if the element ID changed (Douyin swaps the heart icon element from outline to filled on like), confirming success.
6. **Scroll** — Press `ArrowDown`, wait, and continue the loop.

The policy file (`edge_policy.md`) defines what constitutes "edge" content across three dimensions: visual cues, behavioral cues, and textual cues. It can be edited at any time to refine preferences.
