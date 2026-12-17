"""Q3 demo: an 11-turn chat, then the context for a follow-up."""
from memory import ConversationMemory

mem = ConversationMemory(budget=90, recent=4, k=2)
mem.remember("timezone", "Asia/Dhaka")
mem.add("user", "Book 30 min with Priya friday")
mem.record("Booked Meeting with Priya on friday at 09:00 (event E1).",
           [{"tool": "create_event", "ok": True, "result": {
               "id": "E1", "title": "Meeting with Priya",
               "day": "friday", "start": "09:00"}}])
chat = [("user", "Add a task to send the deck by thursday"),
        ("user", "Add a task to send the deck by  thursday"),
        ("assistant", "Added 'send the deck', due thursday (task T1)."),
        ("user", "Give me a tip for deep work"),
        ("assistant", "Block your top task first, before email."),
        ("user", "What's the weather in Dhaka?"),
        ("assistant", "Dhaka: 27 C, clear."),
        ("user", "Show my open tasks"),
        ("assistant", "You have 1 open: send the deck.")]
kept = [mem.add(role, text) for role, text in chat]
print(f"stored {len(mem.turns)} turns; skipped {kept.count(False)} "
      f"double send; facts: {list(mem.facts)}")
for budget in (90, 45):
    mem.budget = budget
    ctx = mem.context("Move the meeting with Priya to 16:00")
    print(f"\n-- budget {budget} tokens: {mem.last}")
    print(ctx)
