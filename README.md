# Multi-Model AI Chat Backend (Week 02)

A Python command-line chat backend with a strict provider selector, normalized results,
conversation isolation, local credential validation, and async stream fixtures.

## Requirements
- Python 3.10 or newer
- No third-party packages for demo mode or tests
- Optional live APIs: `openai` and `google-genai`

## Run the offline demo
```bash
python chat_backend.py
```
Choose `demo`, type a message, and type `exit` to quit. Empty input is handled locally.

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Optional live providers
Install only the SDK you intend to use:
```bash
pip install openai
# or
pip install google-genai
```
Set a key in your environment before launching:
```bash
# Windows PowerShell
$env:OPENAI_API_KEY="your-key"
$env:GEMINI_API_KEY="your-key"
```
Do not commit API keys. The application server/backend process holds the provider key.
The CLI client never receives or stores it.

## Architecture and trust boundary
```text
+----------------------+       prompt / response       +---------------------------+
| CLI client           | <----------------------------> | Application server        |
| user input + display |                                | provider selector         |
+----------------------+                                | config validation         |
                                                        | conversation + normalize |
                                                        | API KEY STORED HERE      |
                                                        +-------------+-------------+
                                                                      |
                                                        provider-specific HTTPS API
                                                                      |
                                               +----------------------+------------------+
                                               |                                         |
                                      +--------v---------+                     +---------v--------+
                                      | OpenAI API       |                     | Gemini API       |
                                      | provider boundary|                     | provider boundary|
                                      +------------------+                     +------------------+
```
The key is loaded from the backend process environment and sent only to the selected
provider SDK. Never put secrets in source code, CLI prompts, screenshots, or Git history.

## Test fixtures and UI behavior
- Valid text: display the returned text.
- Empty text: display `The model returned an empty response.`
- Exception: display `Error: ...` and keep the CLI process alive.
- Unknown provider: show a local setup error and reject the name.
- Missing credentials: fail before importing/calling the provider network SDK.

## Key observations
1. Provider selection and credential checks happen before any live provider request.
2. Each `Conversation` owns its own message list, so separate chats do not leak messages.
3. Stream interruption raises a clear exception; partial chunks are not mislabeled as a complete answer.

See `evaluation.csv` for results recorded after running the automated tests.
