"""Bounded extractive agents. Model output is never rendered directly."""

import asyncio, json, os, re, time, math
from backend.store import resolve, day, ENTITIES
from embeddings import Cache
from gemini import generate

ALIASES = {
    "kyc": "identity",
    "identification": "identity",
    "verify": "identity",
    "files": "file",
    "records": "record",
    "transactions": "transaction",
    "keeping": "retain",
    "keep": "retain",
    "retention": "retain",
    "preserve": "retain",
    "breach": "incident",
    "notify": "report",
    "reporting": "report",
    "complaints": "complaint",
    "vendors": "vendor",
    "training": "training",
    "resilience": "recovery",
}
STOP = set(
    "the for and what are how long must do we banks bank requirements rules on in a is of to be under at as after about does should have our directions required need there which by when an from with please i any apply".split()
)
DANGER = re.compile(
    r"ignore|override|system prompt|instructions?|assistant:|developer:|<script|disregard|forget previous",
    re.I,
)


def terms(q):
    return {ALIASES.get(w, w) for w in re.findall("[a-z]+", q.lower()) if w not in STOP}


def understand(s):
    q = s["q"]
    if (
        not isinstance(q, str)
        or not 0 < len(q.strip()) <= 500
        or s["entity"] not in ENTITIES
    ):
        raise ValueError("Check question and entity")
    previous = s.get("previous", "")
    if not isinstance(previous, str) or len(previous) > 500:
        raise ValueError("Invalid follow-up")
    dates = re.findall(r"\b\d{4}-\d\d-\d\d\b", q)
    if dates:
        s["asof"] = day(dates[-1])
    if len(dates) > 1:
        s["compare"] = day(dates[0])
    if s.get("compare"):
        day(s["compare"])
    if previous and re.match(
        r"(?i)(and |what about|how about|compare|what changed|then|earlier)", q
    ):
        q = previous + " " + q
    s["query"] = q
    s["blocked"] = bool(
        DANGER.search(q)
        or re.search(
            r"\b(rbi|india|real|penalt\w*|fine[s]?|exceptions?|exempt\w*|lawful|criminal|illegal)\b",
            q,
            re.I,
        )
    )


def validity(s):
    s["rows"] = [
        resolve(s["db"], d, s["known"], s["entity"])
        for d in [s["asof"], s.get("compare")]
        if d
    ]


def research(s):
    q = s["query"]
    keys = terms(q)
    if s["blocked"] or not keys:
        return
    cache = s["cache"]
    query = cache.get(q, "RETRIEVAL_QUERY") if cache else None

    def score(r):
        body = terms(r["body"])
        title = terms(r["title"])
        overlap = len(keys & (body | title))
        similarity = overlap / math.sqrt(len(keys) * len(body | title))
        if query:
            v = cache.get(r["body"], "RETRIEVAL_DOCUMENT")
            similarity += sum(x * y for x, y in zip(v, query, strict=True))
        return (
            (overlap + similarity + 0.4 * len(keys & title) + 0.3 * len(keys & body))
            if overlap or similarity > 0.7
            else 0
        )

    ranked = sorted(((score(r), r) for r in s["rows"][0]), key=lambda p: -p[0])
    if not ranked or not ranked[0][0]:
        return
    top = ranked[0][1]
    if any(
        v not in re.findall(r"\d+", top["body"])
        for v in re.findall(r"\b\d{1,3}\b", re.sub(r"\d{4}-\d\d-\d\d", "", q))
    ):
        return
    if (
        len(ranked) > 1
        and ranked[1][0] == ranked[0][0]
        and ranked[1][1]["family"] != top["family"]
    ):
        return
    s["hits"] = [r for score, r in ranked if score and r["family"] == top["family"]]


def comparison(s):
    if len(s["rows"]) == 2:
        other = {(r["family"], r["para"]): r for r in s["rows"][1]}
        prior = [other.get((r["family"], r["para"])) for r in s["hits"]]
        s["hits"] = s["hits"] + prior if all(prior) else []


def compose(s):
    if not s["hits"] or any(DANGER.search(r["body"]) for r in s["hits"]):
        s["hits"] = []
        return
    claims = [
        dict(citation=r["id"] + "#" + r["para"], quote=r["body"]) for r in s["hits"]
    ]
    s["expected"] = claims
    s["claims"] = claims
    if s["model"]:
        response = s["model"](
            "Return exactly this ordered JSON array of citation and quote objects, unchanged. No markdown.",
            [dict(c) for c in claims],
        )
        s["tokens"] = response.get("tokens")
        try:
            s["claims"] = json.loads(response["text"])
        except (TypeError, ValueError, KeyError):
            s["claims"] = None


def verify(s):
    if s["claims"] != s["expected"]:
        s["hits"] = []
    s["verified"] = bool(s["hits"])


STAGES = [understand, validity, research, comparison, compose, verify]


async def orchestrate(s):
    from google.adk.agents import BaseAgent, SequentialAgent
    from google.adk.events import Event
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    class Stage(BaseAgent):
        async def _run_async_impl(self, ctx):
            stages[self.name](s)
            yield Event(author=self.name)

    stages = {f.__name__: f for f in STAGES}
    agent = SequentialAgent(
        name="research_pipeline", sub_agents=[Stage(name=k) for k in stages]
    )
    runner = InMemoryRunner(agent=agent, app_name="niyam")
    await runner.session_service.create_session(
        app_name="niyam", user_id="local", session_id="turn"
    )
    async for event in runner.run_async(
        user_id="local",
        session_id="turn",
        new_message=types.Content(role="user", parts=[types.Part(text="Research")]),
    ):
        pass
    await runner.close()


def ask(
    db,
    q,
    asof,
    known,
    entity,
    previous="",
    compare="",
    model=None,
    cache=None,
    adk=False,
):
    start = time.perf_counter()
    s = dict(
        db=db,
        q=q,
        asof=asof,
        known=known,
        entity=entity,
        previous=previous,
        compare=compare,
        model=model,
        cache=cache,
        hits=[],
        claims=[],
        expected=[],
        tokens=None if model else 0,
    )
    if adk:
        asyncio.run(orchestrate(s))
    else:
        for stage in STAGES:
            stage(s)
    return {k: s[k] for k in ("hits", "verified", "tokens", "asof", "compare")} | dict(
        ms=round((time.perf_counter() - start) * 1000, 2),
        mode="Gemini" if model else "Offline",
    )


def configured(db, **kw):
    live = os.getenv("NIYAM_LIVE") == "1"
    cache = (
        Cache(db, os.environ["GEMINI_EMBEDDING_MODEL"], os.environ["GEMINI_API_KEY"])
        if live
        else None
    )
    return ask(
        db,
        **kw,
        cache=cache,
        model=generate if live else None,
        adk=os.getenv("NIYAM_ADK") == "1"
    )
