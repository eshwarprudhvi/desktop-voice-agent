# System MCP Server — voice-controlled Windows assistant

A voice assistant that controls your Windows PC through an MCP server.

```
Microphone → echo cancellation → VAD → Groq Whisper (STT)
          → Groq LLM agent → MCP client → MCP server (tools) → Piper TTS
```

## Layout

```
server/                 MCP server (the "hands")
  main.py               tool registration
  config.py             approved apps, folders, hotkeys
  tools/                one module per tool group
assistant/              voice agent (the "brain")
  agent.py              LLM + tool-calling loop
  permissions.py        which tools run automatically / need approval
  audio/                mic stream, echo cancel, VAD, recording, barge-in
  speech/               speech-to-text worker and text-to-speech
scripts/                dev helpers (list mics, test TTS, simple client)
models/                 Piper voice model (not committed)
```

## Setup

1. `uv sync`
2. Create `.env`:
   ```
   GROQ_API_KEY=...
   GROQ_MODEL=openai/gpt-oss-120b
   ```
3. Put the Piper voice in `models/` (`en_US-lessac-medium.onnx` + `.json`).

## Run

```powershell
uv run python -m assistant          # voice assistant (starts the server itself)
uv run python -m server             # MCP server alone (stdio)
uv run python -m scripts.tts_test   # test speech output
uv run python -m scripts.audio_test # list microphones
```

Microphone device index is `DEVICE_ID` in `assistant/audio/capture.py`.
Tuning for noise and interruptions: `assistant/audio/vad.py`,
`assistant/audio/microphone_listener.py`, `assistant/speech/stt_worker.py`.
