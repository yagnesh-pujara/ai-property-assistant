import re
import uuid

import pytest

from app.agent import build_agent, build_tools, make_llm, run_chat
from app.config import get_settings
from app.db import get_pool

pytestmark = pytest.mark.llm


@pytest.fixture(scope="module")
def agent():
    from langgraph.checkpoint.memory import InMemorySaver

    settings = get_settings()
    if not settings.llm_api_key:
        pytest.skip("LLM_API_KEY not set")
    return build_agent(make_llm(settings), build_tools(get_pool().connection), InMemorySaver())


def test_only_cites_real_results(agent):
    result = run_chat(agent, str(uuid.uuid4()), "Any 2BHK under 80 lakh in Hinjewadi?")
    mentioned = set(re.findall(r"PL-\d{3}", result.answer))
    cited = {c.ref for c in result.citations}
    assert "find_listings" in result.tools_called
    assert mentioned <= cited  # never mentions a listing it didn't retrieve


def test_follow_up_uses_memory(agent):
    session = str(uuid.uuid4())
    first = run_chat(agent, session, "Show me 1BHK flats in Wakad")
    second = run_chat(agent, session, "Which of those is the cheapest?")
    assert first.citations
    assert re.search(r"PL-\d{3}", second.answer)