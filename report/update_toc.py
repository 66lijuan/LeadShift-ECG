# -*- coding: utf-8 -*-
"""Extract actual PDF page numbers of headings so the manual TOC can show them.
Run after a first PDF render; then rebuild DOCX and render again. Page layout is stable
because the TOC reserves the same width for two-digit page numbers in both passes.
"""
from pathlib import Path
import json, re, sys
from pypdf import PdfReader
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rpt_front import TOC_ENTRIES
ROOT=Path(__file__).resolve().parents[1]
pdf=ROOT/'report'/'LeadShift-ECG_课程项目报告.pdf'
r=PdfReader(pdf)

def norm(s):
    return re.sub(r'\s+','',s or '').replace('\u3000','').replace('\xa0','')

found={}
for i,page in enumerate(r.pages,1):
    txt=page.extract_text() or ''
    # skip contents pages: they contain dot leaders
    if '....' in txt or '……' in txt:
        continue
    lines=[norm(x) for x in txt.splitlines()]
    for title,_ in TOC_ENTRIES:
        nt=norm(title)
        if title not in found and nt in lines:
            found[title]=i
missing=[t for t,_ in TOC_ENTRIES if t not in found]
print('pages',len(r.pages),'found',len(found),'missing',missing)
for t,_ in TOC_ENTRIES: print(found.get(t),t)
if missing: raise SystemExit('missing headings')
(ROOT/'report'/'toc_pages.json').write_text(json.dumps(found,ensure_ascii=False,indent=2),encoding='utf-8')
