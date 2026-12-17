# ChancenPilot web UI

Demo chat for the Opportunity Card check. It runs on a local mock until a backend URL is set.

## Run

```
npm --prefix web install
npm --prefix web run dev      # http://localhost:3000
```

For the demo, use a production build. The build downloads the fonts from Google, so run it while online. After that the mock works without internet.

```
npm --prefix web run build && npm --prefix web start
```

Checks: `npm --prefix web run lint`, `npm --prefix web run build`, `npm --prefix web test`.

## Environment

| Setting | Effect |
| --- | --- |
| `NEXT_PUBLIC_API_URL` not set | Uses the mock in `app/api/mock` |
| `NEXT_PUBLIC_API_URL=/backend` | Uses the real backend on port 8000 of the same computer, also from a phone on the same Wi-Fi (`http://<computer IP>:3000`) |
| `NEXT_PUBLIC_API_URL=https://...` | Uses a backend on another host |
| `?mock=1` in the page URL | Forces the mock, the offline fallback for the demo |

Put the variable in `web/.env.local`, which git ignores. Next.js reads it at build time, so rebuild after a change. It is visible in the browser: never put a key or a database URL in a `NEXT_PUBLIC_` variable.

The backend must:

- serve `POST /chat` and `POST /chat/action` as `text/event-stream` and end each stream with `done`
- allow the web origin through CORS, including the `Content-Type` header (not needed with `/backend`)
- accept the picked university as `{"id": "..."}` in the `pick_institution` payload
- send `values` with each verdict check: `name` and `status` for `institution`; `name`, `rating` and `german_degree_type` for `degree`

The exact event and card types are in `lib/types.ts`.

## Fixtures

`fixtures/*.jsonl` hold fictional sample data, one event per line. `on` says which request replays the line.

- `demo.jsonl`: the first message of a session, then the university pick
- `followup.jsonl`: every later message

Reload the page to start a new session.
