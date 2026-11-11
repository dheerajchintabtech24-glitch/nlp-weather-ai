"""Extract text from a downloaded paper PDF and print the sentences that match each pattern (with page numbers).
Usage: pdf_grep.py PDF PATTERN [PATTERN ...]"""
import re
import sys

import fitz

sys.stdout.reconfigure(encoding="utf-8")
doc = fitz.open(sys.argv[1])
print(f"pages={doc.page_count} title-page: {' '.join(doc[0].get_text().split())[:160]}")
for pat in sys.argv[2:]:
    print(f"\n== /{pat}/")
    n = 0
    for pno, page in enumerate(doc, 1):
        text = " ".join(page.get_text().split())
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if re.search(pat, sent, re.I):
                print(f"  p{pno}: {sent[:420]}")
                n += 1
                if n >= 6:
                    break
        if n >= 6:
            break
