"""VarDial 2018 ILI section (approaches + results) and the paper link Lucene's HindiStemmer javadoc gives."""
import re
import sys

import fitz
import requests

sys.stdout.reconfigure(encoding="utf-8")
d = fitz.open(sys.argv[1])
txt = " ".join(" ".join(d[i].get_text().split()) for i in range(12, min(15, d.page_count)))
i = txt.find("9 Indo-Aryan Language Identi")
print("ILI SECTION:\n", txt[i:i + 4200])

h = requests.get("https://lucene.apache.org/core/8_1_0/analyzers-common/org/apache/lucene/analysis/hi/HindiStemmer.html", timeout=40).text
print("\nLUCENE LINKS:", re.findall(r'href="(https?://[^"]*)"', h)[:40])
