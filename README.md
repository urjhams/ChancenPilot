# ChancenPilot

**Can you move to Germany to look for work?** ChancenPilot is a chat that checks this in about a minute. You tell it what you studied, your languages and your work experience. It tells you whether you qualify for the Opportunity Card (Chancenkarte), why, and what to do next, with the sources.

Hackathon prototype for Buildathon Berlin, 2026-12-17. Information, not legal advice. Check with the German mission or the ZAB.

| Start | Pick your university | Get the result | Read the law |
| --- | --- | --- | --- |
| ![Welcome screen](docs/screenshots/1-welcome.png) | ![Two universities match a nickname](docs/screenshots/2-picker.png) | ![Route A result with backup points](docs/screenshots/3-verdict.png) | ![Answer with the original law paragraph](docs/screenshots/4-sources.png) |

## How it works

1. **Claude** reads the message in any language and decides what to look up.
2. **MongoDB Atlas Search** finds the university and the degree in the anabin data, the German database of foreign qualifications. It handles typos and Chinese names.
3. **Plain code** decides the result. The AI never counts the points.
   - **Route A:** the university and the degree are recognized. No points needed.
   - **Route B:** at least 6 points for languages, work experience, age and more.
4. **Law questions** are answered from 63 paragraphs of the official law text. Each paragraph that the answer names can be opened below it.

## Try it

- `我是华工毕业的，会计学士，29岁。德语A2，雅思7分，工作4年。`
- `I graduated from Hanoi Open University, bachelor in information technology, 29, German A2, 4 years of work`
- `Can I work while I am searching?`

## Run it

You need Python 3.12, Node.js, an Anthropic API key and a MongoDB Atlas cluster with the anabin data.

```
cp .env.example .env                                   # fill in MONGODB_URI and ANTHROPIC_API_KEY
python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
.venv/bin/uvicorn main:app --app-dir api --port 8000
```

In a second terminal:

```
echo "NEXT_PUBLIC_API_URL=/backend" > web/.env.local
npm --prefix web install && npm --prefix web run build && npm --prefix web start
```

Open http://localhost:3000. A phone on the same Wi-Fi can open `http://<your computer's IP>:3000`.

**No keys?** Skip the first block and open http://localhost:3000/?mock=1. It replays a fixed sample conversation and does not read what you type.

Tests: `.venv/bin/python -m unittest discover api` and `npm --prefix web test`

## What is where

| Folder | Content |
| --- | --- |
| [`web/`](web/README.md) | Chat UI: Next.js, React, Tailwind |
| [`api/`](api/README.md) | Backend: FastAPI, Claude, the rules for route and points |
| [`legal/`](legal/README.md) | Law text, split into paragraphs |
| `scripts/` | Loads the anabin data into MongoDB |
| [`docs/PRD.md`](docs/PRD.md) | Product plan |

## Limits of the prototype

- Law paragraphs are chosen by section name from a file. Vector Search from the plan is not built yet.
- The proof-of-funds amount (EUR 1,091 a month in 2026) is entered by hand.
- There is no login and no usage limit, and chats are gone after a restart.

## Data

anabin data is not included in this repository. anabin is operated by the ZAB; see https://anabin.kmk.org for the official source.
