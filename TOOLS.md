# OpenClaw Tools Reference

## Local LLM Tool (Ollama)

### Overview
Use the local Ollama instance for text generation and vision tasks. This tool allows the agent to call local models (qwen35-uncensored for text, qwen3vl-8b-uncensored for vision) without consuming remote API quota.

### When to Use
- **Text generation**: Summarization, translation, code generation, reasoning
- **Vision tasks**: Image description, OCR, visual question answering
- **Cost-sensitive operations**: When you want to avoid using remote API tokens
- **Privacy-sensitive data**: Processing data locally without sending to external APIs

### Tool: `ollama_query`

#### Text-only Queries
```bash
# Basic text query
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Explain quantum computing in simple terms"

# With JSON output for structured parsing
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Generate 5 taglines for a coffee shop" --json
```

#### Vision Queries (with images)
```bash
# Describe an image file
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Describe this image in detail" --image-file /path/to/image.png

# Extract text from image (OCR)
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Extract all text visible in this image" --image-file screenshot.png

# Visual question answering
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "What colors are used in this logo?" --image-file logo.png --json
```

#### Advanced Usage
```bash
# Specify a specific model (overrides auto-selection)
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Hello" --model qwen35-uncensored

# Stream output (real-time token generation)
exec python C:\Users\zzwcs\.openclaw\tools\ollama_query.py --prompt "Write a short poem" --stream
```

### Auto-Model Selection
The tool automatically selects the appropriate model based on input:
- **Text only** → `qwen35-uncensored` (text model)
- **With image** → `qwen3vl-8b-uncensored` (vision model)

### Available Models
| Model | Type | Best For |
|-------|------|----------|
| qwen35-uncensored | Text | General text generation, reasoning, code |
| qwen3vl-8b-uncensored | Vision + Text | Image understanding, OCR, visual QA |

### Output Formats

#### Plain Text (default)
```
Quantum computing is a type of computation that harnesses quantum mechanics...
```

#### JSON (--json flag)
```json
{
  "model": "qwen35-uncensored",
  "prompt": "Explain quantum computing",
  "has_image": false,
  "response": "Quantum computing is..."
}
```

### Error Handling
The tool returns error messages as strings starting with "ERROR:":
- Connection errors: `ERROR: Cannot connect to Ollama at...`
- Timeout errors: `ERROR: <timeout details>`
- General errors: `ERROR: <exception message>`

### Integration Examples

#### Asking the agent to use local LLM
```
User: "Summarize this long text using the local model to save API costs"
→ Agent will exec ollama_query.py --prompt "Summarize: [text]"

User: "What's in this screenshot?"
→ Agent will exec ollama_query.py --prompt "Describe this image" --image-file screenshot.png

User: "Translate this Japanese text to English"
→ Agent will exec ollama_query.py --prompt "Translate to English: [Japanese text]"
```

### Configuration
- **Ollama Host**: `http://100.108.88.120:11434`
- **Script Path**: `C:\Users\zzwcs\.openclaw\tools\ollama_query.py`
- **Timeout**: 300 seconds

### Notes
- The Ollama server must be running at the configured host
- Image files are automatically base64-encoded by the script
- For large images, consider resizing before sending to improve performance
- The tool uses pure Python stdlib (urllib) - no external dependencies
