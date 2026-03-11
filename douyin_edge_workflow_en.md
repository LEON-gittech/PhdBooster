# Douyin Edge Browsing Workflow

**Date**: 2026-03-10
**Author**: OpenClaw Assistant
**Goal**: Automatically browse the Douyin recommendation feed, detect "edge" (suggestive) content based on a configurable policy, and auto-like matching videos.

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Detailed Like Implementation](#detailed-like-implementation)
5. [Vision Models: Kimi & Ollama](#vision-models-kimi--ollama)
6. [Configuration](#configuration)
7. [Usage](#usage)
8. [Future Improvements](#future-improvements)
9. [Appendix: File Structure](#appendix-file-structure)

---

## Overview

**Input**: Douyin recommendation page (`https://www.douyin.com/?recommend=1`)
**Output**: Like videos that match the edge policy (target count: 20)
**Constraints**: Skip livestreams; avoid unnecessary screenshot calls; verify like success.

---

## Architecture

```mermaid
graph TD
    A[Open Browser] --> B[Loop]
    B --> C[Single Evaluate — Extract Metadata]
    C --> D{Livestream?}
    D -->|Yes| E[Skip]
    D -->|No| F[Text Pre-filter]
    F -->|Non-edge| E
    F -->|Potential edge| G[Screenshot]
    G --> H[Vision Analysis]
    H --> I{Is Edge?}
    I -->|Yes| J[Like + Verify]
    I -->|No| E
    E --> K[Press ArrowDown]
    K --> B
    J --> K
    B --> L{Liked Count >= Target}
    L -->|Yes| M[Done]
    L -->|No| B
```

---

## Core Components

### 1. `openclaw` Browser Tool

OpenClaw provides a `browser` subcommand that controls Chrome via CDP (Chrome DevTools Protocol).

**Common commands**:
- `openclaw browser open <url>` — Open a new tab
- `openclaw browser evaluate --fn "<js>"` — Execute JavaScript and return result
- `openclaw browser screenshot --json` — Take screenshot, return file path
- `openclaw browser press ArrowDown` — Scroll down
- `openclaw browser click <ref>` — Click element by ref

### 2. `analyze_edge.py`

Python wrapper script that:
- Loads `edge_policy.md` (preference rules)
- Calls the vision model (Kimi primary, Ollama fallback)
- Parses output JSON with fields: `description`, `page_type`, `is_edge`, `reason`

**Prompt sent to the vision model**:
```
Analyze this Douyin screenshot based on the following preference policy:
[policy text]

Return JSON:
{
  "description": "...",
  "page_type": "video"|"live",
  "is_edge": boolean,
  "reason": "..."
}
```

### 3. Vision Model Tools

#### Kimi 2.5 (Moonshot) — Primary

OpenAI-compatible API at `https://api.moonshot.cn/v1`, model `kimi-k2.5`.

Script: `kimi_query.py`
- Uses `urllib` to POST to `/v1/chat/completions`
- Supports base64 image input
- API key via `KIMI_API_KEY` environment variable

#### Ollama qwen35-uncensored — Fallback

Local Ollama service at `http://localhost:11434`.

Script: `ollama_query.py`
- Pure urllib implementation, no external dependencies
- Forced UTF-8 output on Windows

**Fallback logic** (in `analyze_edge.py`):
```python
data = call(kimi_tool, model="kimi-k2.5")
if data is None or 'is_edge' not in data:
    data = call(ollama_tool, model="qwen35-uncensored")
```

### 4. `douyin_browse_optimized.py`

Main loop script (invoked by the skill). Optimized to minimize CDP round-trips.

**Processing steps per video**:

1. **Single evaluate** — Extract all at once:
   - `isLive` (scan body text for "直播中" / "进入直播间")
   - `author`, `title`, `hashtags` (DOM parsing)
   - `likeButtonRef`, `likeCountRef`, `likeCountText` (DOM structure-based positioning)

2. **Livestream check** — If `isLive` is `true`, skip immediately.

3. **Text pre-filtering** — If combined text contains non-edge keywords (gaming, sports, news, etc.), skip without taking a screenshot.

4. **Screenshot** — Save PNG to disk.

5. **Vision analysis** — Run `analyze_edge.py` on the screenshot.

6. **If edge content detected**:
   - Click `likeButtonRef`
   - Re-evaluate to get the like button's element ID
   - Compare element ID change → confirm like success, increment count

7. **Scroll** — Press `ArrowDown`, wait, continue loop.

**Termination**: Liked count reaches `target_count`, or total videos processed reaches `max_videos`.

---

## Detailed Like Implementation

The like operation has three steps: **locate the like button**, **click**, and **verify**.

### Step 1: Locate the Like Button (via `evaluate`)

A single `evaluate` call returns metadata including like button info. JavaScript logic:

```js
(() => {
  const bodyText = document.body.innerText;
  const isLive = bodyText.includes('直播中') || bodyText.includes('进入直播间');

  // Author: first @username link
  const authorLinks = Array.from(document.querySelectorAll('a'))
    .filter(a => a.href.includes('/user/') && a.textContent.trim().startsWith('@'));
  const author = authorLinks.length > 0 ? authorLinks[0].textContent.trim() : '';

  // Title: find cursor=pointer link with length > 5
  const titleLink = Array.from(document.querySelectorAll('link[cursor=pointer]')).find(l => {
    const txt = l.textContent.trim();
    return txt.length > 5 && !txt.includes('直播中') && !txt.includes('进入直播间');
  });
  const title = titleLink ? titleLink.textContent.trim() : '';

  // Hashtags: links starting with #
  const hashtags = Array.from(document.querySelectorAll('a'))
    .map(a => a.textContent.trim())
    .filter(t => t.startsWith('#'))
    .slice(0, 10);

  // Like button: locate first img followed by a numeric text element
  const all = document.querySelectorAll('*');
  let lastImg = null;
  let likeButtonRef = null, likeCountRef = null, likeCountText = null;
  for (let el of all) {
    if (el.tagName === 'IMG') {
      lastImg = el; continue;
    }
    const txt = (el.textContent || '').trim();
    if (lastImg && /\d+\.?\d*\s*万?/.test(txt)) {
      likeButtonRef = lastImg.getAttribute('ref') || null;
      likeCountRef = el.getAttribute('ref') || null;
      likeCountText = txt;
      break;
    }
  }

  return { isLive, author, title, hashtags, likeButtonRef, likeCountRef, likeCountText };
})()
```

**Return value**:
```js
{
  isLive: boolean,
  author: string,
  title: string,
  hashtags: string[],
  likeButtonRef: string|null,
  likeCountRef: string|null,
  likeCountText: string|null
}
```

---

### Step 2: Click Like

Using the obtained `likeButtonRef`:

```bash
openclaw browser click <likeButtonRef>
```

Simulates a user click on the heart icon. Brief 1-second sleep to wait for UI update.

---

### Step 3: Verify Success

Re-run the same `evaluate` to get the current like button's element ID. If the element ID has changed (Douyin swaps the heart icon element from outline ❤ to filled ❤ on like, resulting in a different element ID), the like is confirmed successful and `liked_count += 1`. If the element ID is unchanged, it's treated as a failure (possibly already liked or click didn't register) — no retry.

---

## Vision Models: Kimi & Ollama

### Kimi (via `kimi_query.py`)

- **Provider**: Moonshot AI
- **Endpoint**: `https://api.moonshot.cn/v1/chat/completions`
- **Auth**: Bearer token (via `KIMI_API_KEY` env var)
- **Model**: `kimi-k2.5` (supports text + image)
- **Pros**: Fast, high quality, excellent policy comprehension
- **Cons**: Requires internet, rate-limited, token-based billing

### Ollama (via `ollama_query.py`)

- **Provider**: Local Ollama
- **Endpoint**: `http://localhost:11434/api/chat`
- **Auth**: None
- **Model**: `qwen35-uncensored` (supports vision)
- **Pros**: Free, offline, no content filtering
- **Cons**: Requires GPU; slow on CPU; lower quality than Kimi

**Fallback strategy**: Use Kimi first; on failure (timeout, error, JSON parse failure) auto-retry with Ollama. Maximizes availability.

---

## Configuration

### Files

- `edge_policy.md` — Defines what "edge" means (suggestive clothing, provocative poses, etc.). Used in the vision model prompt.
- `openclaw.json` — Main OpenClaw config. Ensure `browser` tool is enabled and gateway is running.

### Parameters (douyin-edge skill)

| Option | Default | Description |
|--------|---------|-------------|
| `targetCount` | 20 | Number of edge videos to like |
| `maxVideos` | 100 | Max videos to process before stopping (safety limit) |
| `scrollWaitMs` | 2500 | Wait time after pressing ArrowDown (ms) |
| `policyFile` | `workspace/edge_policy.md` | Path to the policy Markdown file |
| `visionTool` | `workspace/tools/ollama_query.py` | Fallback vision tool |
| `kimiTool` | `workspace/tools/kimi_query.py` | Primary vision tool |

---

## Usage

### 1. Ensure OpenClaw is Running

```bash
openclaw status
openclaw gateway start   # if not running
```

### 2. Open Douyin Recommendation Page

```bash
openclaw browser open https://www.douyin.com/?recommend=1
```

### 3. Run the Skill

```bash
openclaw skill douyin-edge browse --target-count 20
```

---

## Future Improvements

1. **Playwright direct connection** — Bypass OpenClaw gateway to reduce latency (requires custom client).
2. **Incremental evaluation** — Only query changed parts of the DOM.
3. **Parallel vision** — Queue multiple screenshots for concurrent analysis (does Kimi support batching?).
4. **Adaptive scroll waiting** — Detect new video element appearance (poll for new ref) instead of fixed delay.

---

## Appendix: File Structure

```
workspace/
├── edge_policy.md                # Preference policy
├── douyin_browse_optimized.py   # Main loop (optimized)
├── analyze_edge.py              # Vision wrapper (Kimi→Ollama)
├── tools/
│   ├── kimi_query.py            # Kimi API client
│   └── ollama_query.py          # Ollama API client
└── skills/
    └── douyin-edge/
        ├── SKILL.md
        └── index.ts

openclaw.json                     # OpenClaw config
```
