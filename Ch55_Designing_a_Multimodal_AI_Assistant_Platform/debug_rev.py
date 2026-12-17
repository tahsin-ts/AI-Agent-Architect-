# 5.6 Debugging: after bulletin SB-2026-07 the assistant still
# says 5 uF. Old loader (A) replaced pages in place; v2 (C) stages
# the whole revision and swaps it in one commit.
from corpus import DOCS, AH200_B
from ingest import Store, load, chunk_page, embed
from questions import QUESTIONS
import rag

def load_in_place(store, doc, crash_after=None):
    """Old loader: delete a page's old chunks, write new ones."""
    log = []
    for i, (page, els, src) in enumerate(load(doc)):
        if crash_after is not None and i == crash_after:
            log.append(f"ERROR worker killed (deploy) at page "
                       f"{page['page']}")
            return log
        store.chunks = {k: c for k, c in store.chunks.items()
                        if not (c.doc == doc["id"]
                                and c.page == page["page"])}
        for c in chunk_page(doc, page, els, src):
            c.vec = embed(c.text)
            store.chunks[c.id] = c
        log.append(f"INFO  {doc['id']} rev {doc['rev']} page "
                   f"{page['page']} written")
    store.active[doc["id"]] = doc["rev"]
    log.append(f"INFO  {doc['id']} active rev {doc['rev']}")
    return log

class Loose(Store):                 # old reader: no rev filter
    def live(self, tenant="*"):
        return [c for c in self.chunks.values()
                if c.tenant in ("*", tenant)]

def revs_live(store, doc):
    by = {}
    for c in store.live():
        if c.doc == doc:
            by.setdefault(c.rev, set()).add(c.page)
    return {r: sorted(p) for r, p in sorted(by.items())}

CAP = dict(QUESTIONS[9], text="fan motor capacitor for the AH-200",
           voice=None)

if __name__ == "__main__":
    print("-- Design A: replace pages in place, crash after 3 of 5")
    a = Loose()
    for d in DOCS:
        a.ingest(d)
    for line in load_in_place(a, AH200_B, crash_after=3):
        print("  ", line)
    print("   live revisions by page:", revs_live(a, "AH-200-SM"))
    r = rag.answer(a, CAP)
    print(f"   capacitor answer: {r['answer']} <- {r['cite']}")
    print("-- Design C: stage all chunks, swap in one step")
    c = Store()
    for d in DOCS:
        c.ingest(d)
    print("   before swap:", revs_live(c, "AH-200-SM"),
          "->", rag.answer(c, CAP)["answer"])
    c.ingest(AH200_B)
    print("   after swap: ", revs_live(c, "AH-200-SM"),
          "->", rag.answer(c, CAP)["answer"],
          "<-", rag.answer(c, CAP)["cite"])
