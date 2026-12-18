# -*- coding: utf-8 -*-
"""Shared data access and DOCX helpers for the LeadShift-ECG report."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx_kit import set_run_font, body, h, bullet, caption, figure, table, page_break, formula

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/66lijuan/LeadShift-ECG'
AGG = json.loads((ROOT/'results/tables/aggregate.json').read_text(encoding='utf-8'))
G = AGG['groups']
BOOT = AGG['bootstrap_LeadShift_minus_ERM']
META = json.loads((ROOT/'results/metadata_audit.json').read_text(encoding='utf-8'))
PRE = json.loads((ROOT/'results/preprocessing_audit.json').read_text(encoding='utf-8'))
MAN = json.loads((ROOT/'results/final_manifest.json').read_text(encoding='utf-8'))
CLASSES = ['NORM','MI','STTC','CD','HYP']
REGIMES = ['full','random25','random50','no_limb','no_chest','reduced3','single_II']
REG_CN = ['完整12导联','随机缺25%','随机缺50%','仅胸导联','仅肢体导联','精简3导联','单导联II']
REG_SHORT = ['完整','缺25%','缺50%','仅胸','仅肢体','3导联','单II']
CLASS_CN = {'NORM':'正常','MI':'心肌梗死','STTC':'ST-T改变','CD':'传导障碍','HYP':'肥大'}


def m(g, r, metric):
    return G[g][r][metric]['mean']


def sd(g, r, metric):
    return G[g][r][metric]['std']


def pm(g, r, metric, d=4):
    return f'{m(g,r,metric):.{d}f} ± {sd(g,r,metric):.{d}f}'


def pct(x, d=2):
    return f'{x*100:.{d}f}%'


def eq(doc, text, number=None):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(3); p.paragraph_format.space_after=Pt(3)
    r=p.add_run(text); set_run_font(r,cn='宋体',en='Cambria Math',size=10.5)
    if number:
        r2=p.add_run('        ('+str(number)+')'); set_run_font(r2,en='Cambria Math',size=10.5)
    return p


def code_block(doc, text, size=8.2):
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(.35); p.paragraph_format.right_indent=Cm(.1)
    p.paragraph_format.space_before=Pt(4); p.paragraph_format.space_after=Pt(5); p.paragraph_format.line_spacing=1.0
    pPr=p._p.get_or_add_pPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),'F3F4F6'); pPr.append(shd)
    for k,line in enumerate(text.strip('\n').split('\n')):
        r=p.add_run(line); set_run_font(r,cn='宋体',en='Consolas',size=size,color=(31,41,55))
        if k < len(text.strip('\n').split('\n'))-1: r.add_break()
    return p


def callout(doc, title, text):
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(.25); p.paragraph_format.right_indent=Cm(.25)
    p.paragraph_format.space_before=Pt(5); p.paragraph_format.space_after=Pt(6); p.paragraph_format.line_spacing=1.25
    pPr=p._p.get_or_add_pPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),'EAF3FB'); pPr.append(shd)
    pbdr=OxmlElement('w:pBdr'); left=OxmlElement('w:left'); left.set(qn('w:val'),'single'); left.set(qn('w:sz'),'22'); left.set(qn('w:space'),'6'); left.set(qn('w:color'),'0072B2'); pbdr.append(left); pPr.append(pbdr)
    r=p.add_run(title+'　'); set_run_font(r,cn='黑体',size=10,bold=True,color=(0,78,146))
    r=p.add_run(text); set_run_font(r,cn='宋体',size=10)
    return p


def caption_fig(doc, text, width_cm=15.7):
    """Figure captions below the artwork: readable but not heavy bold."""
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing=1.18; p.paragraph_format.space_before=Pt(3); p.paragraph_format.space_after=Pt(10)
    r=p.add_run(text); set_run_font(r,cn='宋体',size=9.2,bold=False,color=(45,55,65))
    return p


def add_figure(doc, filename, caption_text, width_cm=15.7):
    figure(doc, str(ROOT/'figures'/filename), width_cm=width_cm)
    caption_fig(doc,caption_text)
