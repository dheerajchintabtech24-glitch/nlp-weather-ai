"""Diff two typed_compare.py dumps field by field. Usage: typed_diff.py OLD NEW"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
old, new = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])


def strip_trace_free(r):
    return r  # every kept field is compared; the trace is not in the dump


turns = diffs = 0
for kind in ("singles", "chains"):
    a_items, b_items = old[kind], new[kind]
    assert len(a_items) == len(b_items), kind
    for a, b in zip(a_items, b_items):
        pairs = [(a, b)] if kind == "singles" else list(zip(a, b))
        for (ta, ra), (tb, rb) in pairs:
            assert ta == tb
            turns += 1
            if ra != rb:
                diffs += 1
                keys = [k for k in ra if ra.get(k) != rb.get(k)]
                print(f"DIFF {kind}: {ta}\n  fields: {keys}")
                for k in keys[:3]:
                    print(f"  old {k}: {json.dumps(ra.get(k), ensure_ascii=False)[:300]}\n  new {k}: {json.dumps(rb.get(k), ensure_ascii=False)[:300]}")
print(f"{turns} typed turns compared; {diffs} differ")
