"""Chat with the assistant in the terminal (uses the real LLM; costs a few paise per message).

Run with:  python -m app.chat_cli
"""
import uuid

from app.agent import build_agent, build_tools, make_checkpointer, make_llm, run_chat
from app.config import get_settings
from app.db import get_pool


def main() -> None:
    settings = get_settings()
    agent = build_agent(
        make_llm(settings),
        build_tools(get_pool().connection),
        make_checkpointer(settings.database_url),
    )
    session_id = str(uuid.uuid4())
    print("Ask about properties (type 'quit' to stop).\n")
    while (message := input("You: ").strip()).lower() not in {"quit", "exit"}:
        if not message:
            continue
        result = run_chat(agent, session_id, message)
        print(f"\nAssistant: {result.answer}")
        sources = ", ".join(c.ref for c in result.citations) or "none"
        print(f"   [tools: {result.tools_called} | sources: {sources} | "
              f"tokens: {result.input_tokens}+{result.output_tokens}]\n")


if __name__ == "__main__":
    main()