"""Q1 demo: one request through the client, under seven faults."""
from mock_api import MockLLMAPI
from llm_client import LLMClient, LLMError

V = {"tools": "- create_task(title: str, due: str)",
     "context": "", "observations": "",
     "request": "Add a task to send the deck by friday"}
CASES = [("clean reply", []), ("JSON in a code fence", ["fenced"]),
         ("truncated JSON", ["bad_json"]),
         ("wrong shape", ["wrong_schema"]),
         ("rate limited once", ["429"]),
         ("four timeouts", ["timeout"] * 4),
         ("bad API key", ["401"])]

for name, faults in CASES:
    waits = []
    client = LLMClient(MockLLMAPI(faults), sleep=waits.append)
    try:
        out = client.generate(V)
        res = f"{out['action']}:{out.get('tool', '')}"
    except LLMError as e:
        res = f"LLMError ({str(e)[:24]})"
    print(f"{name:22} attempts={len(client.log)} "
          f"waits={sum(waits):<4} -> {res}")
