# -*- coding: utf-8 -*-
"""Build the complete course report. Numbers are read from frozen result artifacts."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'report')); sys.path.insert(0, str(ROOT))
from docx_kit import init_document, header_footer, page_break
import rpt_front as F, rpt_data as D, rpt_method as M, rpt_results as R, rpt_back as B


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,default=ROOT/'report'/'LeadShift-ECG_课程项目报告.docx'); ap.add_argument('--toc',type=Path,default=ROOT/'report'/'toc_pages.json'); args=ap.parse_args()
    pm=json.loads(args.toc.read_text(encoding='utf-8')) if args.toc.exists() else {}
    doc=init_document(); header_footer(doc,'LeadShift-ECG　|　机器学习课程项目报告')
    sec=doc.sections[0]; sec.different_first_page_header_footer=True
    doc.core_properties.title='LeadShift-ECG：面向导联缺失的心电图多标签诊断与可靠性验证'
    doc.core_properties.subject='机器学习课程项目报告'
    doc.core_properties.author='李娟（20245647）'
    doc.core_properties.keywords='PTB-XL, ECG, LeadDrop, missing leads, conformal prediction, calibration'
    doc.core_properties.comments='All empirical numbers are generated from frozen artifacts in the public GitHub repository.'
    F.cover(doc); F.abstract(doc); F.toc(doc,pm); F.intro(doc)
    D.chapter(doc); M.chapter(doc); R.chapter(doc); B.engineering(doc); B.conclusion(doc); B.references(doc); B.appendix(doc)
    # Start every chapter/reference/appendix on a new page using a paragraph property
    # rather than inserting a separate page-break paragraph (which can create blank pages).
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1':
            p.paragraph_format.page_break_before = True
    args.out.parent.mkdir(parents=True,exist_ok=True); doc.save(args.out); print('saved',args.out,args.out.stat().st_size)

if __name__=='__main__': main()
