# ChancenPilot API

Small demo backend: FastAPI, Claude, and the anabin data in MongoDB Atlas.

## Run

```
python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
.venv/bin/uvicorn main:app --app-dir api --port 8000
```

Then set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `web/.env.local` and start the web UI.

Tests: `.venv/bin/python -m unittest discover api`

## Environment (root `.env`, git-ignored)

| Name | Use |
| --- | --- |
| `MONGODB_URI` | Atlas cluster with the `anabin` database |
| `ANTHROPIC_API_KEY` | Claude |
| `CHAT_MODEL` | Optional, default `claude-sonnet-5-5` |
| `WEB_ORIGINS` | Optional, comma-separated, default `http://localhost:3000` |

## Files

- `main.py`: endpoints, the agent loop and its three tools
- `points.py`: route, points, missing facts and next steps, plain rules without the LLM
- `anabin.py`: stand-in for the anabin workstream. `SHORT_NAMES` holds nicknames such as 华工
- `legal.py`: returns the law sections Claude asks for, from `legal/data/processed/legal_chunks.jsonl`. Also holds the 2026 funds amount, because the corpus has no guidance pages yet

Sessions live in memory and are gone after a restart.
