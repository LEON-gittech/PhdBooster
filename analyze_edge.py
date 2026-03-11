#!/usr/bin/env python3
import subprocess
import json
import re
import sys
import os

image_path = sys.argv[1] if len(sys.argv) > 1 else None
text_only = "--text-only" in sys.argv
policy_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "edge_policy.md")

# Load policy
try:
    with open(policy_path, "r", encoding="utf-8") as f:
        policy_text = f.read()
except:
    policy_text = "No policy provided."

if text_only:
    # Text-only mode: expect additional arguments: --author, --title, --hashtags
    parser = __import__('argparse').ArgumentParser()
    parser.add_argument("--author", default="")
    parser.add_argument("--title", default="")
    parser.add_argument("--hashtags", default="")
    args = parser.parse_args()
    
    text_context = f"Author: {args.author}\nTitle: {args.title}\nHashtags: {args.hashtags}"
    prompt = f"""Based on the following text metadata from a Douyin video, estimate whether this content is likely to match the edge streamer policy (revealing, seductive). Be conservative: if unsure, return true to allow further visual check.

Policy:
{policy_text}

Text info:
{text_context}

Output JSON with:
- maybe_edge: boolean (true if possibly edge, false if definitely not edge)
- reason: brief justification"""
else:
    # Vision mode
    if not image_path:
        print(json.dumps({"error": "no image provided"}))
        sys.exit(1)
    prompt = f"""Analyze this Douyin screenshot with reference to the following preference policy:

{policy_text}

Provide a JSON object with:
- description: brief visual description.
- page_type: "video" or "live".
- is_edge: boolean (lenient; default true if unsure).
- reason: concise justification referencing policy.

Output ONLY JSON."""

# Kimi then Ollama fallback (tools are in parent directory's tools folder)
kimi_tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "kimi_query.py")
ollama_tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "ollama_query.py")

def extract_json_from_text(text):
    """Remove markdown code block wrappers and extract pure JSON string."""
    text = text.strip()
    # Remove leading ```json or ```
    if text.startswith('```'):
        # Find closing ```
        end = text.find('```', 3)
        if end != -1:
            content = text[3:end].strip()
            # If content starts with 'json', strip it
            if content.startswith('json'):
                content = content[4:].strip()
            return content
        else:
            # No closing, strip first line only
            lines = text.splitlines()
            if lines and lines[0].startswith('```'):
                text = '\n'.join(lines[1:])
    # Also strip trailing ``` if present
    if text.endswith('```'):
        text = text[:-3].strip()
    return text

def call_vision(tool_path, model=None):
    cmd = ["uv", "run", "python", tool_path, "--prompt", prompt, "--json"]
    if model:
        cmd.extend(["--model", model])
    # 在 vision mode 下传递图片路径
    if image_path and not text_only:
        cmd.extend(["--image-file", image_path])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, encoding='utf-8', errors='replace')
    output = result.stdout.strip()
    try:
        outer = json.loads(output)
        inner = outer.get("response", "")
    except json.JSONDecodeError:
        inner = output
    # Clean and parse inner JSON
    inner = extract_json_from_text(inner)
    try:
        data = json.loads(inner)
    except json.JSONDecodeError:
        # Fallback: find first JSON object
        match = re.search(r'\{.*\}', inner, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group())
            except:
                data = None
        else:
            data = None
    return data

data = call_vision(kimi_tool, model="kimi-k2.5")
if data is None or ('is_edge' not in data and 'maybe_edge' not in data):
    data = call_vision(ollama_tool, model="qwen35-uncensored")

if data is None:
    if text_only:
        print(json.dumps({"maybe_edge": True, "reason": "parse error, allow"}))
    else:
        print(json.dumps({"description": "", "page_type": "unknown", "is_edge": False, "reason": "parse error"}))
else:
    print(json.dumps(data))
