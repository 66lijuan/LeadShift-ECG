# -*- coding: utf-8 -*-
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx_kit import set_run_font, body, h, bullet, page_break, add_toc
from rpt_common import *


def _rule(doc, color='0072B2', sz='18', before=0, after=10):
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(before); p.paragraph_format.space_after=Pt(after)
    pPr=p._p.get_or_add_pPr(); pbdr=OxmlElement('w:pBdr'); bottom=OxmlElement('w:bottom'); bottom.set(qn('w:val'),'single'); bottom.set(qn('w:sz'),sz); bottom.set(qn('w:space'),'1'); bottom.set(qn('w:color'),color); pbdr.append(bottom); pPr.append(pbdr)
    return p


def cover(doc):
    body(doc,'',indent=False)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(16)
    r=p.add_run('2026—2027 学年秋季学期'); set_run_font(r,cn='宋体',size=12,color=(92,102,112))
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(7); p.paragraph_format.space_after=Pt(10)
    r=p.add_run('机器学习课程项目报告'); set_run_font(r,cn='黑体',size=20,bold=True,color=(30,41,59))
    _rule(doc,'0072B2','22',before=2,after=28)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(8)
    r=p.add_run('LeadShift-ECG'); set_run_font(r,cn='微软雅黑',en='Segoe UI',size=38,bold=True,color=(0,95,154))
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.line_spacing=1.35; p.paragraph_format.space_after=Pt(14)
    r=p.add_run('面向导联缺失的心电图多标签诊断'); set_run_font(r,cn='黑体',size=23,bold=True,color=(15,23,42)); r.add_break(); r=p.add_run('与可靠性验证'); set_run_font(r,cn='黑体',size=23,bold=True,color=(15,23,42))
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(6)
    r=p.add_run('——结构化 LeadDrop、缺失视图一致性与保形风险分析'); set_run_font(r,cn='宋体',size=12.5,color=(71,85,105))
    _rule(doc,'CBD5E1','6',before=16,after=34)
    info=[('课程名称','机器学习'),('项目名称','LeadShift-ECG：导联缺失下的心电图诊断'),('姓　　名','李娟'),('学　　号','20245647'),('班　　级','人工智能（一）2302'),('指导教师','曹　鹏'),('完成日期','2026 年 12 月')]
    t=doc.add_table(rows=len(info),cols=2); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,(k,v) in enumerate(info):
        for j,txt in enumerate((k,v)):
            c=t.cell(i,j); c.text=''; pp=c.paragraphs[0]; pp.paragraph_format.space_before=Pt(4); pp.paragraph_format.space_after=Pt(4)
            pp.alignment=WD_ALIGN_PARAGRAPH.RIGHT if j==0 else WD_ALIGN_PARAGRAPH.LEFT
            rr=pp.add_run(txt); set_run_font(rr,cn='宋体',size=11,bold=(j==0),color=(55,65,81) if j==0 else (15,23,42))
        t.rows[i].cells[0].width=Cm(3.4); t.rows[i].cells[1].width=Cm(10.3)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(20)
    r=p.add_run('代码、实验产物与复现说明：'); set_run_font(r,cn='宋体',size=9.5,color=(100,116,139))
    r=p.add_run(REPO); set_run_font(r,en='Consolas',size=9.5,color=(0,95,154))


def abstract(doc):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(12); p.paragraph_format.page_break_before=True
    r=p.add_run('摘　要'); set_run_font(r,cn='黑体',size=16,bold=True)
    body(doc,'心电图（ECG）是心血管疾病筛查中最常用的无创检查之一，但临床采集并不总是完整的 12 导联：电极脱落、设备限制或随访场景可能造成部分导联缺失。常规深度模型在完整的 12 导联上训练，部署时却要面对未见的缺失模式，其准确率、概率校准与不确定性表达可能同时退化。本项目以公开的 PTB-XL v1.0.3 数据集为对象，研究“单一模型能否在任意可用导联集合下保持可靠的五类超类多标签诊断”，并给出从数据审计、方法设计到统计验证和复现交付的完整闭环。')
    body(doc,'数据层面，本研究核对了 21,799 条记录、18,869 名患者、全部 12×100 Hz×10 s 波形与诊断语句，剔除 411 条无任何可映射超类标签的记录后得到 21,388 条监督样本，按官方患者不相交的 fold 1–8 / fold 9 / fold 10 划分为 17,084 / 2,146 / 2,158 条。审计确认无患者跨折、无完全重复波形、无坏文件，并发现、补齐了官方 RECORDS 清单遗漏但元数据列出的 ecg_id=21837 记录；标准化统计量只在训练集上估计。')
    body(doc,'方法层面，本文以仅 447,045 个参数的紧凑 1-D ResNet 为骨干，输入 12 个导联波形与 12 维导联可用性指示，提出结构化 LeadDrop（LeadShift-ECG）训练：以固定混合分布采样完整、随机独立缺失、仅胸导联、仅肢体导联和单导联五种视图，使一个网络无需为每种缺失模式单独训练。我们同时预注册了结构化缺失与随机缺失的多种测试状态、三个随机种子、同一检查点选择规则，并尝试了完整/缺失视图一致性正则（MVC）。在未接触测试集前，依据七种状态的验证集宏平均 AUROC 选择最终方法。')
    body(doc,'分析与验证层面，测试集上 LeadShift-ECG 在完整 12 导联的宏平均 AUROC 为 0.9207±0.0005，高于仅在完整导联训练的 ERM 基线 0.8991±0.0052；独立随机缺 50% 导联时由 0.7088 提升到 0.8948（+18.60 个百分点），仅保留 II 导联时由 0.5425 提升到 0.8364（+29.39 个百分点）。配对患者整群 bootstrap 的 95% 置信区间在全部七种状态下均位于 0 以上。宏 F1、AUPRC、Brier 分数与期望校准误差（ECE）同向改善；例如在随机缺 50% 下，ECE 由 0.1322 降至 0.0294，温度缩放后为 0.0201。拆分保形预测在 90% 名义水平下得到约 89.6%–90.3% 的经验覆盖率，平均预测集合大小由 ERM 的 1.08–1.54 降至 1.03–1.15；按熵进行选择性预测时，两者的风险差距在缺失导联下明显扩大。')
    body(doc,'消融显示，结构化的分组/单导联掩码普遍优于独立同分布掩码，在仅 II 导联时宏 AUROC 进一步高出 2.92 个百分点；缺失视图一致性正则（λ=0.2）没有带来增益，反而在多数状态下降，因此未纳入最终模型并如实保留为负结果。误差分析表明残余错误集中在 HYP、MI 等少数类及单导联下的 CD，且 0.5 阈值并非临床最优工作点。本研究属于回顾性、模拟缺失的方法学验证，不能替代外部多中心验证或临床决策。所有代码、配置、逐轮日志、检查点、逐样本概率及表格均随项目公开，报告中的每个数值均可追溯至实验产物。')
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(10)
    r=p.add_run('关键词：'); set_run_font(r,cn='黑体',size=10.5,bold=True)
    r=p.add_run('心电图多标签分类；PTB-XL；导联缺失；结构化 LeadDrop；一致性正则；概率校准；保形预测'); set_run_font(r,cn='宋体',size=10.5)
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(8)
    r=p.add_run('项目主页：'); set_run_font(r,cn='黑体',size=10,bold=True)
    r=p.add_run(REPO); set_run_font(r,en='Consolas',size=9.5,color=(0,95,154))


TOC_ENTRIES = [
 ('摘要',0),('1 引言',0),('1.1 研究背景与动机',1),('1.2 问题定义与研究问题',1),('1.3 主要贡献',1),('1.4 报告结构',1),
 ('2 数据层面：获取、审计、清洗与统计',0),('2.1 数据来源与标签构建',1),('2.2 数据质量审计',1),('2.3 预处理与防泄漏',1),('2.4 导联缺失的模拟与评测协议',1),('2.5 数据画像与建模含义',1),('2.6 本章小结',1),
 ('3 方法层面：从 ERM 到结构化 LeadShift-ECG',0),('3.1 问题形式化与模型架构',1),('3.2 基线 ERM 与缺失指示',1),('3.3 结构化 LeadDrop',1),('3.4 缺失视图一致性：一个未采用的尝试',1),('3.5 训练、选型与可复现设置',1),('3.6 评价指标、校准与保形预测',1),('3.7 实验矩阵与统计口径',1),
 ('4 分析与验证层面',0),('4.1 验证集上的方法选择',1),('4.2 主实验结果：准确性与排序质量',1),('4.3 显著性、方差与逐类表现',1),('4.4 消融分析：掩码分布与一致性',1),('4.5 概率校准与选择性预测',1),('4.6 保形预测：覆盖率与集合效率',1),('4.7 误差模式、类间差异与亚组分析',1),('4.8 典型案例：一次纠正与一次残余失败',1),('4.9 讨论：为什么有效、边界在哪里',1),('4.10 本章小结',1),
 ('5 工程实现与可复现性',0),('5.1 仓库结构与证据链',1),('5.2 环境、命令与预期产物',1),('5.3 数据与模型许可、伦理边界',1),
 ('6 结论与展望',0),('参考文献',0),('附录 A　补充实验产物与复现检查清单',0),
]


def toc(doc, page_map):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(12); p.paragraph_format.page_break_before=True
    r=p.add_run('目　录'); set_run_font(r,cn='黑体',size=16,bold=True)
    for title,level in TOC_ENTRIES:
        p=doc.add_paragraph(); pf=p.paragraph_format; pf.space_before=Pt(1.2 if level else 4); pf.space_after=Pt(1.2); pf.line_spacing=1.05
        pf.left_indent=Cm(.0 if level==0 else .72); pf.tab_stops.add_tab_stop(Cm(15.6),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
        r=p.add_run(title); set_run_font(r,cn='宋体' if level else '黑体',size=10.5 if level else 11,bold=(level==0))
        page=page_map.get(title,'00') if page_map else '00'
        r=p.add_run('\t'+str(page)); set_run_font(r,en='Times New Roman',size=10.5)


def intro(doc):
    h(doc,'1 引言',1)
    h(doc,'1.1 研究背景与动机',2)
    body(doc,'心血管疾病是全球主要死亡原因之一，12 导联心电图（ECG）因其无创、廉价、可重复，成为心律失常、心肌缺血与传导异常等筛查和随访的核心检查。过去十年，深度神经网络在自动心电图分析上已达到或接近心内科医生的部分任务表现[4-6]； PTB-XL 等大规模公开数据集进一步推动了可比较的算法研究[1,3]。然而，这些进展大多隐含一个在真实临床中并不成立的前提：每次检查都有完整、同步、质量可靠的 12 个导联。')
    body(doc,'在急诊转运、基层随访、可穿戴设备或普通病房中，电极脱落、接触不良、设备仅支持有限导联、肢体导联受运动干扰等情况并不罕见。传统做法是丢弃不完整记录或人工补采；若直接把缺失导联填零并送入以完整导联训练的模型，网络可能因训练时未见过的输入分布与通道统计而输出过度自信的错误预测。临床更需要的是：一个模型在完整和不完整导联集合下都能给出有用排序；在无法确定时校准概率、给出保形预测集合或建议补采，而不是静默失败。')
    body(doc,'本项目不研究新的心脏电生理机制，也不尝试直接部署到病床；它是一门机器学习课程中的方法学项目。我们选择心电图作为数据模态，是因为波形既有明确的通道缺失结构，又能构造多标签、患者不相交、可复现的实验；选择PTB-XL是因为其公开、规模适中、元数据与标签可审计，适合在一张消费级GPU上完成多随机种子的严谨验证。')
    h(doc,'1.2 问题定义与研究问题',2)
    body(doc,'给定一条10秒、12导联的波形 X∈R^{12×1000} 与可用性掩码 m∈{0,1}^{12}，模型输出五个诊断超类（NORM、MI、STTC、CD、HYP）各自的阳性概率。任务允许多标签；评价不依赖单一固定阈值，而以逐类AUROC的宏平均为主要终点，同时考察AUPRC、固定阈值宏F1、Brier、ECE、选择性风险与保形集合。围绕此任务，本文提出四个研究问题：')
    bullet(doc,'RQ1（诊断差距）：在严格控制患者独立、模型架构与训练种子的条件下，标准完整导联ERM在导联缺失时准确率与校准究竟退化多少？')
    bullet(doc,'RQ2（方法有效性）：一种只在训练阶段进行结构化导联丢弃的单一网络，能否在完整与缺失导联上同时提高宏AUROC与宏F1，并改善概率质量？')
    bullet(doc,'RQ3（机制归因）：性能增益是否依赖于特定的掩码分布（结构化 vs IID）或额外的视图一致性正则？哪些类别/导联模式是残余弱点？')
    bullet(doc,'RQ4（可靠性）：在相同名义覆盖率下，方法改进是否转化为更小的保形预测集合、更正确的选择性预测与更均衡的年龄/性别亚组风险？')
    h(doc,'1.3 主要贡献',2)
    body(doc,'第一，可审计的数据与验证协议。我们对PTB-XL v1.0.3全部21,799条记录逐条校验，报告了官方RECORDS遗漏ecg_id=21837的细节，并将411条无超类标签记录只从有监督任务剔除；官方fold的患者不相交与无重复波形经独立验证。测试集在所有选定方法/检查点由验证集冻结之前从未被评估。')
    body(doc,'第二，面向ECG的结构化LeadDrop方法。我们不是首次提出输入通道丢弃（ModDrop[10]与domain randomization已有类似思想），而是把它具体化为符合12导联解剖分组的混合掩码分布，并在同一轻量1-D ResNet上系统验证。最终模型有447,045参数，单次前向即可处理任意非空导联集合，不增加测试时计算。')
    body(doc,'第三，从排序到不确定性的完整证据。我们同时报告三种子均值±标准差、逐类AUROC/AUPRC、宏F1、Brier、ECE与温度缩放、风险–覆盖率、保形覆盖率与集合效率、人口学亚组探索、类级错误构成和配对患者整群bootstrap；并尝试视图一致性正则（MVC），把验证未支持的负结果如实保留而非包装为创新。')
    h(doc,'1.4 报告结构',2)
    body(doc,'第2章为数据层面：来源、标签、审计、预处理与导联缺失模拟。第3章为方法层面：网络、LeadDrop训练目标、MVC探索、训练设置及指标/统计口径。第4章为分析与验证：验证选型、测试主结果、显著性与方差、消融、校准、选择性预测、保形、亚组与案例、局限讨论。第5章为工程与可复现性，第6章总结与展望；附录给出全部run清单与核对清单。')
