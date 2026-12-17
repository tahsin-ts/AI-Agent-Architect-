"""Prints the state behind the dry runs for Steps 5.1-5.3.
Every value in those tables comes from this output."""
from corpus import DOCS, AH200, AH200_B
from ingest import Store, load, chunk_page, embed
from questions import QUESTIONS
import rag, workflow

print("== Q1: ingest AH-200 page 14 (scanned)")
page = AH200["pages"][4]
print("   scanned:", page["scanned"], "| text layer empty")
for p, els, src in load(AH200):
    if p is page:
        print("   source:", src, "| elements:", len(els),
              "| kinds:", [e["kind"] for e in els])
        for c in chunk_page(AH200, p, els, src):
            v = embed(c.text)
            print(f"   chunk {c.id} | {c.modality}/{c.source} | "
                  f"{c.text!r} | vec len {len(v)}, "
                  f"norm {sum(x*x for x in v):.3f}")
s = Store()
for d in DOCS:
    print("   ingest:", s.ingest(d))
print("   ingest:", s.ingest(AH200_B))
print("   live chunks:", len(s.live()), "| active:", s.active)

print("== Q2: Q1 'torque for the compressor mounting bolts on the AH-200'")
s = Store()
for d in DOCS:
    s.ingest(d)
q = QUESTIONS[0]
unit, clash = rag.unit_from(q["text"])
print("   unit:", unit, "| clash:", clash)
pool = [c for c in s.live() if c.model == unit]
print("   pool after filter:", len(pool), "of", len(s.live()))
print("   tokens:", rag.tokens(q["text"]))
hits = rag.search(s.live(), q["text"], unit)
for i, c in enumerate(hits, 1):
    print(f"   hit {i}: {c.id} | {c.text[:70]}")
out = rag.read(q, hits)
print("   read:", out)
print("   verify:", rag.verify(out, hits, unit)[1] or "passes")
print("   answer:", {k: v for k, v in rag.answer(s, q).items()
                     if k != "hits"})
q = QUESTIONS[10]
r = rag.answer(s, q)
print("   Q11 read:", rag.read(q, r["hits"]), "| ->", r["why"])

print("== Q3: photo_0412.jpg + voice_1130.wav")
words = workflow.SPEECH["voice_1130.wav"]
print("   words:", words)
print("   unit:", rag.unit_from("", "photo_0412.jpg", "voice_1130.wav"))
raw = workflow.plan(words)
print("   plan:", raw)
print("   check:", workflow.check_plan(raw)[1] or "ok")
r = workflow.run(s, photo="photo_0412.jpg", voice="voice_1130.wav")
for p in r["parts"]:
    print("   part:", p["part"], p["status"], p["answer"], p["cite"])
print("   status:", r["status"])
print(workflow.reply(r))
