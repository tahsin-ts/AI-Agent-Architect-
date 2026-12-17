"""Q4. Writes Juno's sessions, messages, runs and tool calls."""
import hashlib, json, sqlite3
from memory import tokens

class Store:
    def __init__(self, path, schema="schema.sql"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys = ON")
        if not self.db.execute("SELECT name FROM sqlite_master "
                               "WHERE name='users'").fetchone():
            with open(schema) as f:
                self.db.executescript(f.read())

    def _id(self, sql, args):
        return self.db.execute(sql, args).lastrowid

    def model(self, provider, name, usd_in, usd_out):
        self.db.execute("INSERT OR IGNORE INTO models (provider, name,"
                        " usd_in_mtok, usd_out_mtok) VALUES (?,?,?,?)",
                        (provider, name, usd_in, usd_out))
        return self.db.execute("SELECT model_id FROM models WHERE "
                               "provider=? AND name=?",
                               (provider, name)).fetchone()[0]

    def prompt(self, name, version, template):
        sha = hashlib.sha1(template.encode()).hexdigest()[:12]
        self.db.execute("INSERT OR IGNORE INTO prompts (name, version,"
                        " sha1) VALUES (?,?,?)", (name, version, sha))
        return self.db.execute("SELECT prompt_id FROM prompts WHERE "
                               "name=? AND version=?",
                               (name, version)).fetchone()[0]

    def session(self, email, channel="app"):
        self.db.execute("INSERT OR IGNORE INTO users (email) "
                        "VALUES (?)", (email,))
        uid = self.db.execute("SELECT user_id FROM users WHERE "
                              "email=?", (email,)).fetchone()[0]
        return self._id("INSERT INTO sessions (user_id, channel) "
                        "VALUES (?,?)", (uid, channel))

    def message(self, sid, role, text):
        seq = self.db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM "
                              "messages WHERE session_id=?",
                              (sid,)).fetchone()[0]
        return self._id("INSERT INTO messages (session_id, seq, role,"
                        " content, tokens) VALUES (?,?,?,?,?)",
                        (sid, seq, role, text, tokens(text)))

    def run(self, sid, request, result, log, model_id, prompt_id):
        with self.db:                 # one transaction per run
            rq = self.message(sid, "user", request)
            rp = self.message(sid, "assistant", result["reply"])
            ok = [r for r in log if "tokens_in" in r]
            rid = self._id(
                "INSERT INTO agent_runs (session_id, request_id, "
                "reply_id, model_id, prompt_id, status, steps, "
                "api_calls, tokens_in, tokens_out, latency_s) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (sid, rq, rp, model_id, prompt_id, result["status"],
                 result["steps"], len(log),
                 sum(r["tokens_in"] for r in ok),
                 sum(r["tokens_out"] for r in ok),
                 round(sum(r["latency"] for r in ok), 2)))
            for step, c in enumerate(result["calls"], 1):
                self.db.execute(
                    "INSERT INTO tool_calls (run_id, step, tool, "
                    "args_json, ok, error, result_json) VALUES "
                    "(?,?,?,?,?,?,?)",
                    (rid, step, c["tool"], json.dumps(c.get("args")),
                     int(c["ok"]), c.get("error"),
                     json.dumps(c.get("result"))))
        return rid
