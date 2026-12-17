"""ChancenPilot backend: POST /chat and POST /chat/action, both answer with the SSE stream of issue #9.

Claude reads the message, decides which tools to call and writes the text.
Cards are always built from tool output in code, never by the model.
"""
import json
import logging
import os
from collections import OrderedDict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

import anthropic  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402
from pydantic import BaseModel, Field, ValidationError  # noqa: E402

import anabin  # noqa: E402
import legal  # noqa: E402
from points import Profile, calculate  # noqa: E402

log = logging.getLogger("uvicorn.error")
client = anthropic.Anthropic()
MODEL = os.environ.get("CHAT_MODEL", "claude-sonnet-5-5")
ANABIN_URL = "https://anabin.kmk.org"
MAX_STEPS = 6
MAX_SESSIONS = 200

SYSTEM = """You are ChancenPilot, a chat assistant that checks whether someone qualifies for Germany's Opportunity Card (Chancenkarte, §20a AufenthG).

How to check eligibility:
1. You need the university (with its country) and the degree (level and field). Call anabin_lookup as soon as you know the university, with the degree if you have it. Ask for whichever is missing.
2. Mode "confirm": go on. Mode "not_found": ask for the full official name. Once the university is settled, send institution null to look up only a degree.
3. With a degree chosen from degree_candidates, call points_calculator with the facts the user gave. Do not ask for more facts first: a recognized degree can be enough without points.
4. If cards_shown is true, the user sees a verdict card, a points card and, for route A, a checklist. Do not repeat them. Write at most three short sentences: the result in plain words, then the most useful item of next_steps. Route A needs no points, so do not talk about a threshold there.
   If cards_shown is false, there is no result yet. Say why the degree alone is not enough and ask for the missing_facts in one question.

If a fact changes or the user asks "what if I reach B1?", call points_calculator again with the change.

Questions about the rules: call legal_search first with every section that can matter, and answer only from its text, in plain words and only what was asked. Cite each rule exactly by its section name, like this: §20a Abs. 2 AufenthG. If the text does not answer the question, say you could not verify it. Start directly with the answer. Use at most 120 words, or up to 200 for a full points list. Name language levels by their CEFR level: einfache is A1, hinreichende A2, ausreichende B1, gute B2.

Call tools without writing any text before the call. Never guess which university the user means.
Never state points, ratings or a verdict that did not come from a tool. The app already shows that this is not legal advice. For topics outside the Opportunity Card, say in one sentence that you only cover the card.
Always answer in the language of the user's last message, also when the tool results are in German. Plain text, no Markdown, no emojis."""


def _tool(name: str, description: str, schema: dict) -> dict:
    return {"name": name, "description": description, "strict": True, "input_schema": schema}


TOOLS = [
    _tool("anabin_lookup", "Look up a university and a degree in anabin, the German database of foreign qualifications.", {
        "type": "object", "additionalProperties": False, "required": ["iso3", "institution", "degree_names"],
        "properties": {
            "iso3": {"type": "string", "description": "ISO 3166-1 alpha-3 code of the country of the university"},
            "institution": {"type": ["string", "null"], "description":
                "university name as the user wrote it, in their script. null if the university is already settled"},
            "degree_names": {"type": "array", "items": {"type": "string"}, "description":
                "up to 4 official names of the degree in the country's own language and in English, empty if unknown. Chinese "
                "bachelor degrees are named by discipline, so an accounting bachelor (会计学士) is 管理学学士. B.Tech is Bachelor of Technology."},
        }}),
    _tool("points_calculator", "Decide the route, count the points and list the next steps. Uses the university that was confirmed or picked.",
          {key: value for key, value in Profile.model_json_schema().items() if key != "description"}),
    _tool("legal_search", "Get the official German text of law sections. Work rights, requirements and duration of the card are in "
          "§20a AufenthG. Points need §20b and Anlage AufenthG. Language levels and secured living costs are defined in §2 AufenthG. "
          "All sections: " + "; ".join(f"{name} ({title})" for name, title in legal.SECTIONS.items()),
          {"type": "object", "additionalProperties": False, "required": ["answer_language", "sections"], "properties": {
              "answer_language": {"type": "string", "description": "language of the user's last message, for example English. "
                                  "A German term in an English question does not make it German"},
              "sections": {"type": "array", "items": {"type": "string", "enum": list(legal.SECTIONS)}}}}),
]


@dataclass
class Session:
    messages: list = field(default_factory=list)
    institution: dict | None = None
    degrees: dict = field(default_factory=dict)
    law: dict = field(default_factory=dict)  # every paragraph Claude has read so far
    cards: int = 0

    def add_user_text(self, text: str) -> None:
        block = {"type": "text", "text": text}
        if not self.messages or self.messages[-1]["role"] != "user":
            self.messages.append({"role": "user", "content": [block]})
        elif block not in self.messages[-1]["content"]:  # a retry sends the same text again
            self.messages[-1]["content"].append(block)


# ponytail: in-memory sessions in one process, nothing personal is stored. Use a shared store to run more than one.
sessions: OrderedDict[str, Session] = OrderedDict()


def get_session(session_id: str) -> Session:
    session = sessions.setdefault(session_id, Session())
    sessions.move_to_end(session_id)
    while len(sessions) > MAX_SESSIONS:
        sessions.popitem(last=False)
    return session


class Turn:
    """One answer. The history is saved only when the answer is complete, so a stopped stream leaves it valid."""

    def __init__(self, session: Session):
        self.session = session
        self.messages = list(session.messages)
        self.citations: dict[str, dict] = {}
        self.text = ""
        self.waiting_for_pick = False

    def run(self) -> Iterator[tuple[str, dict]]:
        for _ in range(MAX_STEPS):
            separator = "\n\n" if self.text else ""
            with client.beta.messages.stream(
                model=MODEL, max_tokens=16000, system=SYSTEM, tools=TOOLS, messages=self.messages,
                output_config={"effort": "low"}, cache_control={"type": "ephemeral"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            ) as stream:
                for delta in stream.text_stream:
                    self.text += separator + delta
                    yield "text_delta", {"text": separator + delta}
                    separator = ""
                message = stream.get_final_message()

            if message.stop_reason == "refusal":
                yield "text_delta", {"text": "I can only help with questions about the Opportunity Card."}
                yield "done", {}
                return
            if message.stop_reason == "max_tokens":
                raise RuntimeError("answer was cut off")
            self.messages.append({"role": "assistant", "content": message.content})
            calls = [block for block in message.content if block.type == "tool_use"]
            if not calls:
                break

            results = []
            for call in calls:
                output, is_error = yield from self.call_tool(call.name, call.input)
                results.append({"type": "tool_result", "tool_use_id": call.id, "is_error": is_error,
                                "content": json.dumps(output, ensure_ascii=False)})
            self.messages.append({"role": "user", "content": results})
            if self.waiting_for_pick:
                break
        else:
            raise RuntimeError("too many steps")

        self.session.messages = self.messages
        citations = self.used_citations()
        if citations:
            yield "citations", {"items": citations}
        yield "done", {}

    def call_tool(self, name: str, args: dict):
        if name == "anabin_lookup":
            return (yield from self.anabin_lookup(**args)), False
        if name == "points_calculator":
            return (yield from self.points_calculator(args))
        yield "tool_status", {"step": "legal_search", "state": "running"}
        chunks = legal.search(args["sections"])
        self.session.law |= {chunk["id"]: chunk for chunk in chunks}
        yield "tool_status", {"step": "legal_search", "state": "done"}
        if not chunks:
            return "Name at least one section.", True
        # The German text pulls the answer into German, so Claude names the language before it reads the text.
        return {"sections": [{"section": chunk["label"], "text": chunk["text"]} for chunk in chunks],
                "reminder": f"Write the whole answer in {args['answer_language']}, from the first word. "
                            "Do not mention the language."}, False

    def anabin_lookup(self, iso3: str, institution: str | None, degree_names: list[str]):
        yield "tool_status", {"step": "profile", "state": "done"}
        yield "tool_status", {"step": "anabin_lookup", "state": "running"}
        degrees = anabin.find_degrees(iso3, degree_names)
        self.session.degrees |= {degree["id"]: degree for degree in degrees}
        result = {"degree_candidates": degrees}
        if institution:
            found = anabin.find_institutions(iso3, institution)
            result = found | result
            self.session.institution = found["institution_candidates"][0] if found["mode"] == "confirm" else None
            if found["mode"] == "choose":
                self.waiting_for_pick = True
                yield self.card("CandidatePicker", found)
        yield "tool_status", {"step": "anabin_lookup", "state": "done"}
        return result

    def points_calculator(self, args: dict):
        if self.waiting_for_pick:
            return "The user has to pick the university first.", True
        try:
            profile = Profile.model_validate(args)
        except ValidationError as error:
            return error.errors(include_url=False, include_input=False, include_context=False), True
        degree = self.session.degrees.get(profile.degree_id) if profile.degree_id else None
        if profile.degree_id and not degree:
            return "Unknown degree_id. Use an id from anabin_lookup.", True

        yield "tool_status", {"step": "points_calculator", "state": "running"}
        institution = self.session.institution
        result = calculate(profile, institution, degree)
        yield "tool_status", {"step": "points_calculator", "state": "done"}
        # "Not yet" would be wrong while facts are missing, and an empty backup score helps nobody.
        result["cards_shown"] = result["route"] != "none" or not result["missing_facts"]
        if not result["cards_shown"]:
            return result, False
        yield self.card("VerdictCard", {key: result[key] for key in ("route", "checks")})
        if result["breakdown"] or result["route"] != "A":
            yield self.card("PointsCard", {key: result[key] for key in ("route", "points", "threshold", "breakdown")})

        if institution:
            self.cite(f"anabin:inst:{institution['id']}", "anabin", "anabin: university", ANABIN_URL)
        if degree:
            self.cite(f"anabin:deg:{degree['id']}", "anabin", "anabin: degree", ANABIN_URL)
        if result["breakdown"]:
            self.cite_chunk(legal.CHUNKS[legal.POINTS_LAW])
        self.session.law[legal.FUNDS["id"]] = legal.FUNDS  # next_steps names the amount
        return result, False

    def card(self, component: str, props: dict) -> tuple[str, dict]:
        self.session.cards += 1
        return "ui", {"id": f"card-{self.session.cards}", "component": component, "props": props}

    def cite(self, citation_id: str, kind: str, label: str, url: str, **quote: str) -> None:
        self.citations[citation_id] = {"id": citation_id, "kind": kind, "label": label, "url": url, **quote}

    def cite_chunk(self, chunk: dict) -> None:
        # Only the law text is an original. The guidance text is our summary, so it must not show as a quote.
        quote = {"title": chunk["title"], "quote": chunk["text"]} if chunk["kind"] == "law" else {}
        self.cite(chunk["id"], chunk["kind"], chunk["label"], chunk["url"], **quote)

    def used_citations(self) -> list[dict]:
        """The sources of the cards, plus each paragraph that Claude has read and the answer names."""
        for chunk in self.session.law.values():
            if legal.is_cited(chunk, self.text):
                self.cite_chunk(chunk)
        return list(self.citations.values())


def respond(session: Session) -> StreamingResponse:
    def stream():
        try:
            for event, data in Turn(session).run():
                yield f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        except Exception as error:  # noqa: BLE001
            # The UI shows its error line when a stream ends without "done". User text is never logged.
            log.error("chat failed: %s (status %s)", type(error).__name__, getattr(error, "status_code", "-"))

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform"})  # no-transform: gzip in the web server would hold the text back


class ChatBody(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=4000)


class ActionBody(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    action: str
    payload: dict


app = FastAPI(title="ChancenPilot API")
app.add_middleware(CORSMiddleware, allow_methods=["POST"], allow_headers=["Content-Type"],
                   allow_origins=os.environ.get("WEB_ORIGINS", "http://localhost:3000").split(","))


@app.post("/chat")
def chat(body: ChatBody) -> StreamingResponse:
    session = get_session(body.session_id)
    session.add_user_text(body.message)
    return respond(session)


@app.post("/chat/action")
def chat_action(body: ActionBody) -> StreamingResponse:
    # The UI sends "id". The anabin notes on issue #9 say "institution_id". Both work.
    institution_id = body.payload.get("id") or body.payload.get("institution_id")
    institution = anabin.get_institution(str(institution_id)) if body.action == "pick_institution" else None
    if not institution:
        raise HTTPException(400, "unknown action or institution")
    session = get_session(body.session_id)
    session.institution = institution
    session.add_user_text(f"[Picked in the app] My university is {institution['name']}, {institution['city']}, "
                          f"anabin status {institution['status']}. Continue in the language I used before.")
    return respond(session)
