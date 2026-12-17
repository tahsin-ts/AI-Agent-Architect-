"""Q1. LLM integration with validated structured output."""
import json, re, time
from mock_api import APIError, APITimeout

SYSTEM = ("You are Juno, a productivity assistant. Tools:\n{tools}\n"
          "Reply with ONE JSON object only: "
          '{{"action":"tool","tool":...,"args":{{...}}}} or '
          '{{"action":"final","reply":"..."}}')
USER = "Context:\n{context}\nObservations:\n{observations}\n" \
       "Request: {request}"
ACTION_SCHEMA = {"action": {"tool": {"tool": str, "args": dict},
                            "final": {"reply": str}}}

class LLMError(Exception):
    pass

class SchemaError(ValueError):
    pass

def build_messages(v):
    for key in ("tools", "context", "observations", "request"):
        if key not in v:
            raise KeyError(f"prompt variable missing: {key}")
    if not v["request"].strip():
        raise ValueError("empty request")
    return [{"role": "system", "content": SYSTEM.format(**v)},
            {"role": "user", "content": USER.format(**v)}]

def extract_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    start = text.find("{")
    if start < 0:
        raise SchemaError("no JSON object in reply")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    return obj

def validate(obj, schema=ACTION_SCHEMA):
    if not isinstance(obj, dict):
        raise SchemaError("reply is not an object")
    kind = obj.get("action")
    if kind not in schema["action"]:
        raise SchemaError(f"action must be one of "
                          f"{sorted(schema['action'])}")
    for field, typ in schema["action"][kind].items():
        if not isinstance(obj.get(field), typ):
            raise SchemaError(f"'{field}' must be {typ.__name__}")
    return obj

class LLMClient:
    RETRYABLE = {429, 500, 502, 503}

    def __init__(self, api, retries=3, backoff=0.5, sleep=None):
        self.api, self.retries, self.backoff = api, retries, backoff
        self.sleep = sleep or time.sleep
        self.log = []                 # one row per API attempt

    def generate(self, variables):
        msgs = build_messages(variables)
        for attempt in range(self.retries + 1):
            try:
                raw = self.api.complete(msgs)
            except APITimeout as e:
                err = str(e)
            except APIError as e:
                err = str(e)
                if e.status not in self.RETRYABLE:
                    self.log.append({"attempt": attempt, "ok": False,
                                     "error": err})
                    raise LLMError(err) from e
            else:
                self.log.append({"attempt": attempt, "ok": True,
                                 **{k: raw[k] for k in
                                    ("tokens_in", "tokens_out",
                                     "latency")}})
                try:
                    return validate(extract_json(raw["text"]))
                except (ValueError, SchemaError) as e:
                    err = f"bad output: {e}"
                    msgs = msgs[:2] + [
                        {"role": "assistant", "content": raw["text"]},
                        {"role": "user", "content":
                         f"Your reply was not valid ({e}). "
                         "Reply with the JSON object only."}]
                    self.log[-1]["ok"] = False
                    continue
            self.log.append({"attempt": attempt, "ok": False,
                             "error": err})
            if attempt < self.retries:
                self.sleep(self.backoff * 2 ** attempt)
        raise LLMError(f"gave up after {self.retries + 1} "
                       f"attempts: {err}")
