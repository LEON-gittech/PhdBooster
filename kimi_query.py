#!/usr/bin/env python3
"""
Kimi Query Tool — OpenAI Compatible API wrapper for Moonshot (Kimi 2.5).

Supports text and vision (image) inputs via the same interface as ollama_query.py.
Uses urllib to call Kimi chat completions.

Usage:
  # Text only
  kimi_query.py --prompt "What is 2+2?"

  # With image file
  kimi_query.py --prompt "Describe this image" --image-file /path/to/img.png

  # JSON output
  kimi_query.py --prompt "Hello" --json
"""

import argparse
import base64
import json
import os
import sys
import urllib.request
import urllib.error

# Ensure UTF-8 encoding for stdout on Windows
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Configuration
DEFAULT_API_BASE = "https://api.moonshot.cn/v1"
DEFAULT_API_KEY = os.getenv("KIMI_API_KEY", "")
DEFAULT_MODEL = "kimi-k2.5"

def encode_image_file(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

def query_kimi(prompt, model=None, image_b64=None, stream=False):
    has_image = image_b64 is not None
    if model is None:
        model = DEFAULT_MODEL

    # Build messages payload (OpenAI format)
    content = prompt
    if has_image:
        content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
        ]
    messages = [{"role": "user", "content": content}]

    payload = {
        "model": model,
        "messages": messages,
        "stream": stream,
    }

    api_base = os.getenv("OPENAI_API_BASE", DEFAULT_API_BASE)
    api_key = os.getenv("OPENAI_API_KEY", DEFAULT_API_KEY)

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{api_base}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            if stream:
                full_text = []
                for line in resp:
                    if line.strip():
                        chunk = json.loads(line)
                        token = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                        full_text.append(token)
                        print(token, end="", flush=True)
                print()
                return "".join(full_text)
            else:
                body = json.loads(resp.read())
                return body.get("choices", [{}])[0].get("message", {}).get("content", "")
    except urllib.error.URLError as e:
        return f"ERROR: Cannot connect to Kimi API at {api_base} — {e}"
    except Exception as e:
        return f"ERROR: {e}"

def main():
    parser = argparse.ArgumentParser(description="Query Kimi (Moonshot) with text and/or image")
    parser.add_argument("--prompt", "-p", required=True, help="Text prompt")
    parser.add_argument("--image", "-i", default=None, help="Base64-encoded image string")
    parser.add_argument("--image-file", "-f", default=None, help="Path to image file (auto-encodes)")
    parser.add_argument("--model", "-m", default=None, help="Model name (default: kimi-k2.5)")
    parser.add_argument("--stream", "-s", action="store_true", help="Stream output token by token")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON object")
    args = parser.parse_args()

    image_b64 = args.image
    if args.image_file:
        image_b64 = encode_image_file(args.image_file)

    result = query_kimi(
        prompt=args.prompt,
        model=args.model,
        image_b64=image_b64,
        stream=args.stream and not args.json,
    )

    if args.json:
        out = {
            "model": args.model or DEFAULT_MODEL,
            "prompt": args.prompt,
            "has_image": image_b64 is not None,
            "response": result,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif not args.stream:
        print(result)

if __name__ == "__main__":
    main()
