#!/usr/bin/env python3
"""
Ollama Query Tool — wraps Ollama HTTP API for text and vision requests.

Usage:
  # Text only
  ollama_query.py --prompt "What is 2+2?"

  # With image (base64 string)
  ollama_query.py --prompt "Describe this image" --image "iVBORw0KGgo..."

  # With image file (auto-encodes to base64)
  ollama_query.py --prompt "Describe this image" --image-file /path/to/img.png

  # Specify model
  ollama_query.py --prompt "Hello" --model qwen3vl-8b-uncensored

  # JSON output
  ollama_query.py --prompt "Hello" --json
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

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEFAULT_TEXT_MODEL = "qwen35-uncensored"
DEFAULT_VISION_MODEL = "qwen35-uncensored"  # 统一使用 qwen35-uncensored


def query_ollama(prompt, model=None, image_b64=None, stream=False):
    has_image = image_b64 is not None
    if model is None:
        model = DEFAULT_VISION_MODEL if has_image else DEFAULT_TEXT_MODEL

    message = {"role": "user", "content": prompt}
    if has_image:
        message["images"] = [image_b64]

    payload = {
        "model": model,
        "messages": [message],
        "stream": stream,
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            if stream:
                full_text = []
                for line in resp:
                    chunk = json.loads(line)
                    token = chunk.get("message", {}).get("content", "")
                    full_text.append(token)
                    print(token, end="", flush=True)
                print()
                return "".join(full_text)
            else:
                body = json.loads(resp.read())
                return body.get("message", {}).get("content", "")
    except urllib.error.URLError as e:
        return f"ERROR: Cannot connect to Ollama at {OLLAMA_URL} — {e}"
    except Exception as e:
        return f"ERROR: {e}"


def encode_image_file(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def main():
    parser = argparse.ArgumentParser(description="Query Ollama with text and/or image")
    parser.add_argument("--prompt", "-p", required=True, help="Text prompt")
    parser.add_argument("--image", "-i", default=None, help="Base64-encoded image string")
    parser.add_argument("--image-file", "-f", default=None, help="Path to image file (auto-encodes)")
    parser.add_argument("--model", "-m", default=None, help="Model name (auto-selects based on input)")
    parser.add_argument("--stream", "-s", action="store_true", help="Stream output token by token")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON object")
    args = parser.parse_args()

    image_b64 = args.image
    if args.image_file:
        image_b64 = encode_image_file(args.image_file)

    result = query_ollama(
        prompt=args.prompt,
        model=args.model,
        image_b64=image_b64,
        stream=args.stream and not args.json,
    )

    if args.json:
        out = {
            "model": args.model or (DEFAULT_VISION_MODEL if image_b64 else DEFAULT_TEXT_MODEL),
            "prompt": args.prompt,
            "has_image": image_b64 is not None,
            "response": result,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif not args.stream:
        print(result)


if __name__ == "__main__":
    main()
