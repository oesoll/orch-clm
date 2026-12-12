#!/usr/bin/env python3
"""Inspect five Freehand requests offline. Both the replies and A's edit are scripted."""

from contextlib import contextmanager
import clm
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import OpenerDirector

FACT = "Last ferry: 18:40"
ROWS = ("Old ferry: 17:00", "Old ferry: 17:20", "Old ferry: 17:50")
SEED = "\n".join((FACT, *ROWS))
A, B = "ALPHA-214", "BETA-309"
FOLLOW_UP = "When is the last ferry?"


def turn(agent, message, reply):
    """Intercept the serialized Responses request, not Agent.items or transcript.json."""
    requests = []

    def scripted_open(opener, request, **kwargs):
        if request.full_url != "offline://demo/responses" or request.has_header("Authorization"):
            raise AssertionError("Expected an offline Responses request without credentials")
        requests.append(json.loads(request.data))
        output = {"type": "message", "role": "assistant",
                  "content": [{"type": "output_text", "text": reply}]}
        response = BytesIO(json.dumps({"status": "completed", "output": [output]}).encode())
        response.headers = {"Content-Type": "application/json"}
        return response

    with patch.object(OpenerDirector, "open", scripted_open):
        result = agent.submit(message)
    if result != ("replied", reply) or len(requests) != 1:
        raise AssertionError(f"Expected one completed turn, got {result}, {len(requests)} requests")
    return requests[0]


def drop_old_rows(path):
    transcript = json.loads(path.read_text(encoding="utf-8"))
    fact_sheet = transcript["items"][0]["content"][0]
    lines = fact_sheet["text"].splitlines()
    fact_sheet["text"] = "\n".join(line for line in lines if line not in ROWS)
    path.write_text(json.dumps(transcript), encoding="utf-8")


@contextmanager
def working_directory(path):
    original = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(original)


@contextmanager
def offline_session(brief_text):
    """Yield a seed ID and a branch factory inside a disposable Freehand home."""
    with (TemporaryDirectory() as home,
          patch.dict(os.environ, clear=True, HOME=home, USERPROFILE=home,
                     FREEHAND_HOME=str(Path(home) / ".freehand"), LOGNAME="demo"),
          working_directory(home)):
        try:
            session, Agent = clm.runtime()
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc

        def worker(parent_id):
            sid = clm.branch(parent_id)
            agent = Agent(session.find(sid))
            agent.log_to_stderr = False
            agent.start()
            return agent

        # Trust only this throwaway directory. Suppress git discovery and machine-specific
        # context so the request contains exactly the fixture, even inside a checkout.
        with (patch.object(session, "git_root", return_value=None),
              patch.object(session, "context_block", return_value="")):
            session.write_settings(dict(provider="openai-responses", api_base="offline://demo",
                                        auth="none", stream=False, status_line=False))
            session.set_trust(Path.cwd(), True)
            brief = Path("brief.txt")
            brief.write_text(brief_text, encoding="utf-8")
            yield clm.seed(brief), worker


def capture():
    with offline_session(SEED) as (seed, worker):
        a, b = worker(seed), worker(seed)
        requests = {"B first": turn(b, B, "B noted"), "A first": turn(a, A, "A noted")}
        c = worker(b.h.name)
        drop_old_rows(a.h / "transcript.json")  # Freehand reloads it on submit.
        for name, agent in [("A edited", a), ("B unchanged", b), ("C fork of B", c)]:
            requests[name] = turn(agent, FOLLOW_UP, "Done")
        return requests


def report(requests):
    lines = ["Offline Freehand 0.1.5 | request inputs (scripted replies and edit)",
             "Request       Label      Prior reply   Old rows   Kept fact"]
    first = requests["B first"]
    for name, label, prior, sheet in [
        ("B first", B, None, SEED), ("A first", A, None, SEED),
        ("A edited", A, "A noted", FACT), ("B unchanged", B, "B noted", SEED),
        ("C fork of B", B, "B noted", SEED),
    ]:
        body = requests[name]
        if any(body[k] != first[k] for k in ("instructions", "tools", "prompt_cache_key")):
            raise AssertionError(f"{name}: instructions, tools or cache key differ")
        # Freehand also sends a developer note acknowledging a transcript edit.
        dialogue = [(item["role"], part["text"]) for item in body["input"]
                    if item["role"] != "developer" for part in item["content"]]
        expected = [("user", sheet), ("user", label)]
        if prior:
            expected += [("assistant", prior), ("user", FOLLOW_UP)]
        if dialogue != expected:
            raise AssertionError(f"{name}: unexpected dialogue: {dialogue!r}")
        raw = json.dumps(body)
        for marker in (A, B, FACT, *ROWS, "A noted", "B noted"):
            if raw.count(marker) != sum(text.count(marker) for _, text in expected):
                raise AssertionError(f"{name}: unexpected count of {marker!r} in request")
        fact, *rows = dialogue[0][1].splitlines()
        observed_reply = dialogue[2][1] if len(dialogue) > 2 else "-"
        lines.append(f"{name:<14}{dialogue[1][1]:<11}{observed_reply:<14}{len(rows):<11}{fact}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(capture()))
