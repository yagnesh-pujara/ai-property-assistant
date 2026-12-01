import json
from contextlib import nullcontext
from dataclasses import dataclass

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent import build_agent, build_tools, extract_citations, run_chat, clean_text

THREAD = {"configurable": {"thread_id": "s1"}}


class ScriptedLLM(GenericFakeChatModel):
    """Returns pre-written messages in order. Free, fast and predictable."""

    def bind_tools(self, tools, **kwargs):
        return self


@dataclass
class FakeHit:
    id: str
    snippet: str


class FakeConn:
    """Stands in for a DB connection: our fake search functions read from it."""


def fake_tools(monkeypatch):
    monkeypatch.setattr(
        "app.agent.search_listings", lambda conn, **filters: [FakeHit("PL-003", "2 BHK")]
    )
    return build_tools(lambda: nullcontext(FakeConn()))


def tool_call(name, args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": "call-1"}])


def test_graph_calls_tool_then_answers(monkeypatch):
    llm = ScriptedLLM(messages=iter([
        tool_call("find_listings", {"max_price": 8_000_000}),
        AIMessage("PL-003 fits your budget."),
    ]))
    agent = build_agent(llm, fake_tools(monkeypatch), InMemorySaver())

    result = run_chat(agent, "s1", "flat under 80L")

    assert result.answer == "PL-003 fits your budget."
    assert result.tools_called == ["find_listings"]
    assert [c.ref for c in result.citations] == ["PL-003"]


def test_memory_keeps_history_but_citations_are_per_turn(monkeypatch):
    llm = ScriptedLLM(messages=iter([
        tool_call("find_listings", {}),
        AIMessage("PL-003."),
        AIMessage("You're welcome!"),
    ]))
    agent = build_agent(llm, fake_tools(monkeypatch), InMemorySaver())

    run_chat(agent, "s1", "any flats?")
    second = run_chat(agent, "s1", "thanks")

    assert second.answer == "You're welcome!"
    assert second.citations == []
    assert second.tools_called == []
    # human, ai(tool call), tool result, ai, human, ai
    assert len(agent.get_state(THREAD).values["messages"]) == 6


def test_extract_citations_dedupes():
    messages = [
        ToolMessage(
            json.dumps([{"id": "PL-001", "snippet": "a"}, {"id": "PL-001", "snippet": "a"}]),
            name="find_listings",
            tool_call_id="1",
        ),
        ToolMessage(
            json.dumps([{"source_file": "faq.md", "text": "Office hours"}]),
            name="find_documents",
            tool_call_id="2",
        ),
    ]
    citations = extract_citations(messages)
    assert [(c.type, c.ref) for c in citations] == [("listing", "PL-001"), ("doc", "faq.md")]


@pytest.mark.integration
def test_booking_tool_returns_error_instead_of_crashing(db_conn):
    book_visit = build_tools(lambda: nullcontext(db_conn))[2]
    output = json.loads(book_visit.invoke({
        "listing_id": "PL-999",
        "buyer_name": "Asha",
        "buyer_phone": "9876543210",
        "preferred_datetime": "2030-01-01T11:00",
    }))
    assert "error" in output


def test_clean_text_fixes_lookalike_characters():
    assert clean_text("PL\u2011002") == "PL-002"          # non-breaking hyphen
    assert clean_text("PL\u2010002") == "PL-002"          # unicode hyphen
    assert clean_text("1\u202fBHK and\u00a02 BHK") == "1 BHK and 2 BHK"  # odd spaces
    assert clean_text("PL-002 \u2013 cheap") == "PL-002 \u2013 cheap"     # en dash kept


def test_run_chat_cleans_the_answer(monkeypatch):
    llm = ScriptedLLM(messages=iter([AIMessage("Try **PL\u2011002**.")]))
    agent = build_agent(llm, fake_tools(monkeypatch), InMemorySaver())
    assert "PL-002" in run_chat(agent, "s1", "cheapest?").answer