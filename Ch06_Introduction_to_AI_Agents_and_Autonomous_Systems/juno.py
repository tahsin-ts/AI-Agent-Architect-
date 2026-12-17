"""Wires Juno together: tools, registry, LLM client and agent."""
from agent import Agent, Tool, ToolRegistry
from llm_client import LLMClient

def make_registry(ws):
    reg = ToolRegistry()
    for name, params, writes in [
            ("create_task", {"title": str, "due": str}, True),
            ("list_tasks", {"status": str}, False),
            ("find_free_slot", {"day": str, "minutes": int}, False),
            ("create_event", {"title": str, "day": str,
                              "start": str, "minutes": int}, True),
            ("move_event", {"event_id": str, "start": str}, True),
            ("get_weather", {"city": str}, False)]:
        reg.register(Tool(name, getattr(ws, name), params, writes))
    reg.register(Tool("send_email", ws.send_email,
                      {"to": str, "body": str}, True, enabled=False))
    return reg

def make_juno(ws, api, memory=None, max_steps=5):
    llm = LLMClient(api, sleep=lambda s: None)   # no real waits
    return Agent(llm, make_registry(ws), memory, max_steps), llm
