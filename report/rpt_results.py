# -*- coding: utf-8 -*-
from docx.shared import Pt, Cm
from docx_kit import body, h, bullet, table, page_break
from rpt_common import *

VAL = json.loads((ROOT/'results/tables/validation_selection.json').read_text(encoding='utf-8'))
ERR = pd.read_csv(ROOT/'results/tables/error_counts.csv', encoding='utf-8-sig')
SUB = pd.read_csv(ROOT/'results/tables/subgroup_auroc.csv', encoding='utf-8-sig')


def _full_table(doc, metric, d, caption_text, note=None):
    rows=[]
    labels=[('ERM','ERM'),('LeadDrop-IID','LeadDrop-IID'),('LeadShift-ECG','LeadShift-ECG'),('LeadDrop-MVC (consistency weight 0.2)','LeadShift-ECG + MVC')]
    for key,label in labels:
        rows.append([label]+[f"{m(key,r,metric):.{d}f}\n±{sd(key,r,metric):.{d}f}" for r in REGIMES])
    table(doc,['方法']+REG_CN,rows,[2.65,1.85,1.85,1.85,1.85,1.85,1.85,1.85],caption_text=caption_text,font_size=7.6,first_col_left=True,note=note)


def chapter(doc):
    h(doc,'4 分析与验证层面',1)
    body(doc,'本章回答三个递进的问题：第一，选择与主结果是不是在验证集上预先决定、而不是在测试集上挑出来的；第二，性能增益是否跨越排序、阈值决策、概率与集合多个口径，是否在三个种子和患者整群重抽样下稳健；第三，增益来自哪里、在哪些类别和人群上仍然失败。除非另有说明，本章数值均为主实验的测试集结果：2,158 条记录、1,877 名患者，五个标签在阈值 0.5 下评估；报告为三个训练种子的均值±标准差。')

    h(doc,'4.1 验证集上的方法选择',2)
    rows=[]
    labels=[('ERM','ERM'),('LeadDrop-IID','LeadDrop-IID'),('LeadShift-ECG','LeadShift-ECG'),('LeadShift-ECG+MVC','LeadShift-ECG + MVC')]
    for key,label in labels:
        rows.append([label]+[f"{VAL[key][r]['mean']:.4f}\n±{VAL[key][r]['std']:.4f}" for r in REGIMES]+[f"{VAL[key]['mean7']:.4f}\n±{VAL[key]['std_mean7']:.4f}"])
    table(doc,['方法']+REG_CN+['七状态均值'],rows,[2.35]+[1.82]*7+[1.95],caption_text='表 4-1　仅使用验证集（fold 9，2,146 条）的宏 AUROC：用于冻结最终方法',font_size=7.15,first_col_left=True,note='注：每格为 3 个训练种子的均值±标准差；对随机缺25%/50%先对各组固定掩码重复取均值。加粗行为由验证集选出的最终方法；机器可读来源为 results/tables/validation_selection.json。')
    # bold the selected row by locating table just added
    t=doc.tables[-1]
    from docx.shared import RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx_kit import set_run_font
    for cell in t.rows[3].cells:
        for para in cell.paragraphs:
            for rr in para.runs: rr.font.bold=True
    body(doc,'表 4-1 在测试评估前已完成并写入 final_manifest.json。ERM 的七状态验证均值只有 0.7545；LeadDrop-IID 为 0.8896，结构化 LeadShift-ECG 为 0.8987，是四者最高；MVC 为 0.8895，比不加一致性的结构化版本低 0.92 个百分点。值得注意的是，在随机缺25%/50%两个状态，IID 与结构化版本几乎并列；结构化的优势主要集中在整组缺失与单导联：仅胸导联 +1.30、仅肢体 +1.96、单导联 II +3.05 个百分点。这一模式符合设计动机——独立随机缺失已经由随机 LeadDrop 充分覆盖，而整组/单导联视图是结构化采样额外提供的信息。因此最终采用结构化 LeadDrop，而不是更复杂的一致性模型。')
    add_figure(doc,'fig04_training_curves.png','图 4-1　seed=42 的训练轨迹。(a) 训练损失（对数轴）；(b) 验证集四视图平均 AUROC 随 epoch 的变化，★为按验证监视量选中的检查点。ERM 的完整导联表现约 0.91，但缺失视图均值在早期达到峰值后持续下降；LeadShift-ECG 在多视图上稳定上升。不同方法的损失绝对值不可直接比较，因为每批次的掩码视图不同、ERM 只拟合更容易的全导联任务。',15.9)
    body(doc,'图 4-1 提供了一个重要的失败机制线索：在 seed=42 中，ERM 的完整导联验证 AUROC 在第 4 轮附近达到 0.9189，但四视图均值在第1轮最高（0.7985），之后随训练进行从 0.79 附近跌到 0.73 左右，最后再略回升。也就是说，更努力地拟合完整导联并没有带来缺失鲁棒性，反而使模型越来越依赖同时存在的 12 个通道和指示位全为 1 的输入统计。LeadDrop 系列在掩码视图上训练，验证均值随训练持续改善，且在三个种子上都非常稳定（表 4-1 的小标准差）。我们把这解释为训练分布与测试可用性分布匹配带来的收益，但不把“BN 统计/共适应”归因当作已证明的唯一机制，后续需要表示层探测才能区分。')

    h(doc,'4.2 主实验结果：准确性与排序质量',2)
    _full_table(doc,'auroc',4,'表 4-2　测试集宏平均 AUROC（均值±标准差，3 seeds；越高越好）','注：AUROC 不受固定阈值和类别先验影响，是预先指定的主要终点。完整12导联是主域参照；后六列为输入掩码改变后的结果，标签不变。')
    body(doc,'主结果见表 4-2 与图 4-2。ERM 在完整 12 导联上为 0.8991±0.0052，在随机缺25%时已降至0.8151，缺50%时仅0.7088，单导联II时0.5425（接近0.5的随机排序）。LeadShift-ECG 在完整导联上为0.9207±0.0005（较ERM +2.16个百分点），在随机缺25%、缺50%时分别为0.9112、0.8948，在仅胸、仅肢体、精简3导联和单导联II时分别为0.8936、0.8870、0.8833、0.8364。对应的提升为+9.61、+18.60、+13.79、+14.93、+23.00和+29.39个百分点。最值得注意的是，ERM的性能随缺失加重近似崩塌，而LeadShift-ECG从完整12导联到仅保留II导联的宏AUROC仅下降8.43个百分点，且在所有状态上的种子标准差都不超过0.0021。')
    add_figure(doc,'fig05_main_auroc.png','图 4-2　测试集宏 AUROC 的导联可用性曲线。点为 3 个训练种子的均值，误差线为±1个标准差，浅蓝区域强调两曲线间的差距；标注为两方法均值之差（百分点）。缺失标签为固定、预先保存的逐样本掩码；随机状态的点先对5组掩码平均。',15.8)
    _full_table(doc,'auprc',4,'表 4-3　测试集宏平均 AUPRC（均值±标准差，3 seeds；越高越好）')
    _full_table(doc,'macro_f1',4,'表 4-4　测试集宏 F1（阈值 0.5，均值±标准差，3 seeds；越高越好）')
    body(doc,'AUPRC 与宏 F1 与 AUROC 同向。完整导联下 LeadShift-ECG 的宏 AUPRC 从 ERM 的0.7676提高到0.8093，宏F1从0.6621提高到0.7196。在随机缺50%下，AUPRC由0.4820升到0.7584，宏F1由0.3663升到0.6644（+29.8个百分点）。宏F1的绝对值低于AUROC所暗示的潜力，部分原因是五个类别的阈值都固定在0.5；在HYP等低患病类别上0.5通常偏保守（见4.7节）。因此我们不把0.5阈值当作临床推荐，而把AUROC、AUPRC作为主要证据，并给出校准和保形集合这样的阈值无关可靠性结果。AUPRC依赖类别先验，不能与AUROC的绝对大小直接比较；但在完全相同测试集与金标准下，方法间对比是有效的。')
    # bootstrap
    rows=[]
    for r in REGIMES:
        b=BOOT[r]; rows.append([dict(zip(REGIMES,REG_CN))[r],f"{b['delta_auroc']*100:+.2f}",f"[{b['ci95'][0]*100:.2f}, {b['ci95'][1]*100:.2f}]",f"{b['p_two_sided_bootstrap']:.4f}"])
    table(doc,['评测状态','ΔAUROC（百分点）','95% 置信区间（百分点）','双侧拔靴 p'],rows,[3.3,3.0,7.0,2.7],caption_text='表 4-5　LeadShift-ECG − ERM 的配对患者整群 bootstrap（B=600，1,877 名测试患者）',font_size=8.6,note='注：每次重抽样以患者为单位保留其全部记录；Δ在3个种子×可用掩码重复上按主表同口径平均。p 值经(R+1)/(B+1)连续性校正；600次重抽样的最小双侧p为0.0033。所有差值及置信区间均位于0以上。')

    h(doc,'4.3 显著性、方差与逐类表现',2)
    body(doc,'表 4-5 的配对设计同时固定了模型初始化种子对应的预测与测试患者：差值在全部七种状态均为正，95%区间远离0；随机缺50%的差值+18.61个百分点（95% CI [+18.02,+19.22]），仅单导联II的差值+29.39（[+27.99,+30.80]）。因此增益不能由“测试集恰好抽到了容易的患者”或训练种子平均的偶然性解释。不过，bootstrap只在固定测试集重抽样，不涵盖数据来源医院、设备或未来缺失机制的变化；p值也不应被理解为临床显著性的替代。三个种子的标准差显示，LeadShift-ECG的收益不是以训练不稳定为代价买来的：ERM在多个状态的种子标准差大一个数量级（例如仅胸0.0435，精简3导联0.0469），而LeadShift-ECG都≤0.0021。')
    # Build per-class table directly from aggregate nested structure.
    rows=[]
    for c in CLASSES:
        row=[f'{c}　{CLASS_CN[c]}']
        for g,r in [('ERM','full'),('LeadShift-ECG','full'),('ERM','random50'),('LeadShift-ECG','random50'),('ERM','single_II'),('LeadShift-ECG','single_II')]:
            v=G[g][r]['auroc_per_class'][c]; row.append(f"{v['mean']:.3f} ± {v['std']:.3f}")
        rows.append(row)
    table(doc,['类别','ERM\n完整','LeadShift\n完整','ERM\n随机缺50%','LeadShift\n随机缺50%','ERM\n单导联II','LeadShift\n单导联II'],rows,[2.55,2.05,2.05,2.2,2.2,2.05,2.05],caption_text='表 4-6　测试集逐类 AUROC（均值±标准差，3 seeds）',font_size=7.6,first_col_left=True)
    body(doc,'逐类分解显示，增益不是只来自一个容易类别。完整导联下 LeadShift-ECG 相对 ERM 的五类提升分别为：NORM 0.9419 vs 0.9269、MI 0.9138 vs 0.8790、STTC 0.9327 vs 0.9188、CD 0.9144 vs 0.8878、HYP 0.9008 vs 0.8829。在随机缺50%下 ERM 的 HYP 已降到0.7432，而 LeadShift-ECG 仍为0.8693；在单导联II下 ERM 的 HYP 降至0.4923（几乎为随机），LeadShift-ECG 为0.7824。MI 与 HYP 是缺失条件下更困难的类别：它们的形态线索更多依赖多导联空间关系，单导联II尤其难以判断。LeadShift-ECG 并未消除这一困难，只是显著减轻了崩塌。')
    body(doc,'多标签之间的共现也影响逐类分数。例如 HYP 的基线阳性率只有12.4%，且常与 MI/STTC/CD 同现；当模型看不到胸导联时，推断 HYP 往往需要借助肢体导联的电压与电轴线索，难度天然更高。AUROC对类别频率不敏感，因此能较公平地比较；这也提示临床使用时需要对 HYP 等少数类单独设定工作点，而不能只优化整体宏平均。')

    h(doc,'4.4 消融分析：掩码分布与一致性',2)
    body(doc,'表 4-7 把四个方法放在同一口径下比较，数据来自表 4-2/4-3/4-4 与验证表4-1。首先，任何 LeadDrop 训练都远好于只在完整导联训练的 ERM；其次，缺失模式的“结构化”有可测量的额外价值。相对 LeadDrop-IID，最终方法在完整导联高0.22个百分点、随机缺50%高0.21、仅胸高1.65、仅肢体高1.33、单导联II高2.92；在精简3导联上结构化略低0.49个百分点，说明不存在对所有模式都最优的固定分布。宏F1在单导联II的差距尤其大：0.5367 vs 0.4152，标准化随机种子下的方差也更小。')
    rows=[]
    for key,label in [('ERM','ERM'),('LeadDrop-IID','LeadDrop-IID'),('LeadShift-ECG','LeadShift-ECG（最终）'),('LeadDrop-MVC (consistency weight 0.2)','LeadShift-ECG + MVC')]:
        row=[label,f"{VAL[{'ERM':'ERM','LeadDrop-IID':'LeadDrop-IID','LeadShift-ECG':'LeadShift-ECG','LeadDrop-MVC (consistency weight 0.2)':'LeadShift-ECG+MVC'}[key]]['mean7']:.4f}"]
        for r in ['full','random50','no_limb','no_chest','single_II']:
            row.append(f"{m(key,r,'auroc'):.4f}")
        row += [f"{m(key,'random50','macro_f1'):.4f}",f"{m(key,'single_II','macro_f1'):.4f}"]
        rows.append(row)
    table(doc,['方法','验证均值7','测试完整','测试缺50%','仅胸','仅肢体','单导联II','F1缺50%','F1单II'],rows,[2.55,1.55,1.45,1.55,1.45,1.45,1.55,1.55,1.35],caption_text='表 4-7　消融汇总：验证选型与关键测试状态（3 seeds 均值）',font_size=7.5,first_col_left=True)
    add_figure(doc,'fig06_ablation_heatmap.png','图 4-3　四种训练策略在七种测试导联状态下的宏 AUROC 热力图（每格为 3 个种子的均值）。橙色边框为按验证集选中的最终方法 LeadShift-ECG。颜色越深表示 AUROC 越高；最浅的 ERM/单导联II格为0.542。',15.4)
    body(doc,'一致性正则 MVC 的结果是本次探索最有信息量的负结果：它虽优于 ERM 和 IID 的若干状态，但相对无一致性的最终方法，七种测试状态的宏 AUROC 全部更低，降幅0.18–1.84个百分点（平均0.94个百分点）。其宏F1在缺50%由0.6644降至0.6318，在单导联II由0.5367降至0.4275。为何会失败？一个合理的解释是：我们同时对完整视图施加了BCE，并用MSE强行拉近两视图的后验；在有限容量下，模型可能选择让两个视图都“折中”而非各自充分利用可用信息，且额外完整前向改变了BN统计。λ=0.2未经细致调参，因此不能断言任何形式的一致性正则都无效；但至少在本项目预注册的设置、架构与数据上，它没有提供可复现的额外收益，故被验证集淘汰。保留该负结果比把验证不支持的模块写进“贡献”更符合实事求是的要求。')

    h(doc,'4.5 概率校准与选择性预测',2)
    rows=[]
    for g,label in [('ERM','ERM'),('LeadShift-ECG','LeadShift')]:
        rows.append([label,'Brier']+[f"{m(g,r,'brier'):.4f}" for r in REGIMES])
    for g,label in [('ERM','ERM'),('LeadShift-ECG','LeadShift')]:
        rows.append([label,'ECE 原始']+[f"{m(g,r,'ece_positive'):.4f}" for r in REGIMES])
    for g,label in [('ERM','ERM'),('LeadShift-ECG','LeadShift')]:
        rows.append([label,'ECE 温标']+[f"{m(g,r,'ece_after_temperature'):.4f}" for r in REGIMES])
    table(doc,['方法','指标']+REG_CN,rows,[1.65,1.45]+[1.84]*7,caption_text='表 4-8　测试集概率质量：Brier 与期望校准误差（ECE，均值，3 seeds；越低越好）',font_size=7.35,first_col_left=True,note='注：LeadShift 为最终模型的简称；“温标”为验证集拟合标量温度后的ECE。温度不改变AUROC、AUPRC。ECE 为五类阳性概率分箱校准误差的宏平均。')
    add_figure(doc,'fig07_calibration_risk.png','图 4-4　概率可靠性与选择性预测。(a) 随机缺50%的可靠性曲线（将种子、掩码重复与类别汇总分箱）；(b) 七种状态的ECE及验证集温度缩放后的ECE；(c) 随机缺50%下按预测熵排序后的风险–覆盖率曲线：保留越多、错误率越高是正常现象，关键是对同一覆盖率 LeadShift-ECG 的错误率更低。',16.0)
    body(doc,'校准差距比AUROC差距更醒目。完整导联下两种方法都已较校准（ECE 0.0424 vs 0.0336），但缺50%时ERM的ECE升至0.1322、Brier0.1964，表明它不仅排错序，而且给出的概率过度自信；LeadShift-ECG仅ECE0.0294、Brier0.0983。单导联II下ERM的ECE0.1745、Brier0.2289，LeadShift-ECG分别为0.0294、0.1205。温度缩放使LeadShift-ECG的ECE进一步降到约0.020–0.026（精简3导联为0.0355），说明其残余校准误差主要是标量温度问题；ERM即使温度缩放后仍为0.037–0.173（完整导联最低，缺失状态为0.079–0.173），排序信息的缺失无法靠事后温度修复。')
    body(doc,'选择性预测的行为提供另一视角。随机缺50%时，保留50%最低熵样本后ERM的平均汉明错误率为23.26%，LeadShift-ECG为7.06%；即使保留全部样本，二者为27.03%与13.44%，LeadShift-ECG仍不到ERM的一半。单导联II下ERM从保留50%时的29.85%到全量的30.49%，几乎不随保留比例下降——其不确定性排序几乎没有风险区分力；LeadShift-ECG从10.38%到16.56%，拒绝最不确定的10%可把错误率由16.56%降到15.36%（保留90%），降幅有限但方向一致。这说明模型的置信度可作为人机协作中的转诊信号，但风险–覆盖率曲线是回顾性模拟，不能直接当作临床无伤害保证。')

    h(doc,'4.6 保形预测：覆盖率与集合效率',2)
    rows=[]
    for g,label in [('ERM','ERM'),('LeadShift-ECG','LeadShift')]:
        rows.append([label,'覆盖率']+[f"{G[g][r]['conformal']['coverage']['mean']:.4f}" for r in REGIMES])
    for g,label in [('ERM','ERM'),('LeadShift-ECG','LeadShift')]:
        rows.append([label,'集合大小']+[f"{G[g][r]['conformal']['set_size']['mean']:.3f}" for r in REGIMES])
    table(doc,['方法','指标']+REG_CN,rows,[1.65,1.45]+[1.84]*7,caption_text='表 4-9　拆分保形预测（α=0.10，名义覆盖率 90%）：验证集校准、测试集评估（3 seeds 均值）',font_size=7.55,first_col_left=True,note='注：LeadShift 为最终模型的简称；覆盖率为平均值，集合大小为每样本平均纳入的候选标签数（含0与1候选）。ERM覆盖率也接近0.9，是因为任何评分都能通过校准得到无分布覆盖，但它的集合大得多、信息更少。')
    add_figure(doc,'fig08_conformal.png','图 4-5　保形预测的覆盖–效率权衡。(a) 实际覆盖率与名义 90% 目标（橙色虚线）；误差线为三个种子的标准差，未包含测试抽样波动，因此经验点略低于/高于 0.9 属有限样本波动。(b) 同一覆盖率下的平均预测集合大小；越小表示用确定性标签描述样本所需的候选越少。',15.8)
    body(doc,'保形预测把“准确率提升”转换成“相同保证下的效率提升”。表4-9与图4-5显示：两种方法的经验覆盖率都在89.6%–90.3%之间，接近名义90%，没有因LeadDrop而牺牲覆盖；但LeadShift-ECG的平均集合大小在完整导联仅1.034，随机缺50%为1.070、单导联II为1.154，而ERM分别为1.076、1.390、1.539。换言之，在ERM需要把更多类别纳入候选集才能维持覆盖的地方，LeadShift-ECG往往能给出几乎确定的单标签证据。该结果的意义不是“覆盖一定准确”，而是：若不做LeadDrop，单靠ERM加事后保形，虽然也能获得名义覆盖，但集合会变大多达23%–25%（随机50与单导联II），削弱可用性。')
    body(doc,'必须保留限定：验证集既用于训练检查点选择又用于保形校准，同一个fold9被重复使用，理论上的精确边际覆盖需要可交换性，而模型选择依赖校准数据会带来轻微乐观；此外随机缺失掩码的泛化也要求测试掩码与校准掩码同分布。因此我们报告的是预注册拆分下的经验结果，并强调保形集合不是临床安全证书。更具原则性的做法是另划一个专用于校准的独立fold；本项目没有这样做，这是后续工作可改进之处。')

    h(doc,'4.7 误差模式、类间差异与亚组分析',2)
    body(doc,'AUROC 高并不意味着所有类和人群都已可靠。表4-10按年龄与性别编码给出测试集亚组结果（仅年龄≤120的2,126条记录纳入年龄分箱；32条age=300的疑似截尾记录保留在主结果但不排入年龄组）。我们不做因果或公平性推断，只把它作为残余风险的描述性检查。')
    rows=[]
    name_map={'sex_0':'性别编码0','sex_1':'性别编码1','age_lt50':'年龄<50岁','age_50_64':'年龄50–64岁','age_65plus':'年龄≥65岁'}
    for sg in ['sex_0','sex_1','age_lt50','age_50_64','age_65plus']:
        r=SUB[SUB.subgroup==sg]; n=int(r.iloc[0]['n']); row=[name_map[sg],str(n)]
        for g in ['ERM','LeadShift-ECG']:
            for rg in ['full','random50']:
                q=r[(r.group==g)&(r.regime==rg)].iloc[0]; row.append(f"{q['auroc_mean']:.3f} ± {q['auroc_std']:.3f}")
        rows.append(row)
    table(doc,['亚组','n','ERM 完整','LeadShift 完整','ERM 缺50%','LeadShift 缺50%'],rows,[2.6,1.0,2.55,2.65,2.55,2.65],caption_text='表 4-10　测试集人口学亚组的宏 AUROC（3 seeds 均值±标准差；探索性分析）',font_size=8.0,first_col_left=True,note='注：性别编码 0/1 为 PTB-XL 原始编码，本文不对编码的生理含义作推断；32条 age=300 记录未分箱。亚组样本量有限、未做多重比较校正，不构成公平性结论。')
    body(doc,'在两个最大亚组及各年龄层，LeadShift-ECG的完整/缺50%宏AUROC均高于ERM，组间绝对差异不大：完整导联最高与最低亚组差约0.021（如性别编码0的0.928 vs 65岁以上的0.907），缺50%下约0.025。ERM在完整导联的性别编码0/1分别为0.907/0.890，LeadShift-ECG为0.928/0.913，差距没有被放大。由于亚组样本量和事件数有限，且我们只对所报告的几个预设分层做了描述，不声称无偏；若要用于临床，应预先按年龄、性别、种族、共病和部位做校准与决策曲线的分层验证，并报告置信区间。')
    body(doc,'表4-11给出LeadShift-ECG在随机缺50%与单导联II下按类的阈值化错误构成。NORM的召回较高（0.913/0.826），因为它是最常见类别；HYP的召回最低（0.321/0.111），MI与CD居中。精确率在缺失加重时并不总是下降（例如单导联II下CD精确率0.813），但阳性召回显著降低，说明模型在不确定时倾向保守地输出阴性——这是0.5阈值+BCE在类别不平衡下的典型行为，也再次提示临床工作点应对少数类单独校准。残余错误既包含漏诊（FN）也包含误报（FP），不能通过单一阈值在两类代价不对称时同时最优。')
    rows=[]
    for rg,label in [('random50','随机缺50%'),('single_II','单导联II')]:
        for c in CLASSES:
            q=ERR[(ERR.group=='LeadShift-ECG')&(ERR.regime==rg)&(ERR['class']==c)].iloc[0]
            rows.append([label,c,str(int(q['n_positive'])),str(int(q['TP'])),str(int(q['FP'])),str(int(q['FN'])),f"{q['recall']:.3f}",f"{q['precision']:.3f}"])
    table(doc,['状态','类别','阳性数','TP','FP','FN','召回率','精确率'],rows,[2.05,1.25,1.3,1.2,1.2,1.2,1.9,1.9],caption_text='表 4-11　最终模型在两种缺失状态下的阈值化错误（阈值 0.5；种子平均概率；测试集 n=2,158）',font_size=8.0,note='注：TP/FN由测试集参考超类计算；多标签下各类的TP/FP/FN独立统计，故同一记录可计入多类。表中数字为取整后的计数，比例由未取整概率计算，四舍五入可能造成微小差异。')

    h(doc,'4.8 典型案例：一次纠正与一次残余失败',2)
    add_figure(doc,'fig09_case_studies.png','图 4-6　两个测试案例的波形与预测概率（仅作定性说明，不是随机抽样，也不代表平均表现）。左列为原始12导联波形按3×4标准格式展示（每格2.5 s）；右列三组柱形分别为完整12导联、随机缺50%（3 seeds对5组掩码再取平均）、单导联II下两种模型的平均预测概率。粗体红色类别为PTB-XL参考阳性；橙色虚线为0.5阈值。',16.0)
    body(doc,'病例A（ecg_id=15203，参考MI+CD）展示的是纠正：完整导联下ERM对MI/CD的预测为0.58/0.96，已基本识别；随机缺50%时ERM的MI降至0.49、CD降至0.31，两个参考阳性都落到阈值以下且NORM被抬到0.36；LeadShift-ECG在同样缺失下给出MI0.81、CD0.97，并压低STTC/HYP等假阳性概率。到单导联II时，LeadShift-ECG仍能识别MI（0.92），但CD仅0.47而漏诊——说明它显著提高了单导联表现，却没有让单导联等价于12导联。该例的随机缺50%概率是跨种子和掩码平均；单次掩码的数值会波动，结论是定性的。')
    body(doc,'病例B（ecg_id=950，参考CD）展示的是残余失败。完整和随机缺50%下，LeadShift-ECG正确给出CD的高概率（0.998/0.802）且NORM低于0.5；但在单导联II下，它把NORM错误地推到0.79，同时CD降至0.10，产生一个假阳性NORM并漏掉CD。ERM在完整导联也能识别该CD（0.90），同样在单导联II失效。这说明LeadShift-ECG并不是“知道哪些导联必不可少”：当目标类别依赖胸导联的传导形态时，任何仅看II导联的模型都存在根本信息缺口。临床系统应在预测时显示可用导联数量/模式和保形集合；对仅有II导联且模型不确定或类别冲突的病例，应提示补采而非伪装成可靠诊断。这两个例子是按明确规则从测试集中选取的定性示例，不能用于估计平均效应或挑选有利样本。')

    h(doc,'4.9 讨论：为什么有效、边界在哪里',2)
    body(doc,'为什么有效？最直接的解释是训练/测试可用性分布对齐。结构化 LeadDrop 把“缺失”从只在测试时出现的域偏移变成训练时见过的多个视图，使共享卷积核与BN统计学习到在部分通道置零时仍可用的表示；显式可用性指示则告诉网络哪些零是真实的生理零信号、哪些是缺失。结构化分组进一步提供了“重建整组空间关系”的稀有监督，这正是随机IID掩码的弱点，也解释了为何结构化优势集中在整组/单导联而随机缺50%几乎持平。与集成多个按缺失模式训练的模型相比，单网络只需一次前向，参数量不变，部署成本不随视图数增长。')
    body(doc,'与现有工作的关系。导联缺失/缺失模态学习并非我们首次发现：ModDrop 等早已表明训练时随机丢弃输入通道可提高对缺失模态的鲁棒性[10]，数据增强、domain randomization 与masked modeling也有类似思想。本项目的贡献更准确地说是：面向12导联ECG设计了一个结构化、临床上可解释的掩码分布；在PTB-XL上以患者独立、三种子、冻结测试、统一检查点选择与配对bootstrap给出了从排序/阈值/校准/保形到亚组的完整证据；并公开了负结果的MVC探索和全部逐样本概率。这个定位不夸大为全新学习范式。')
    body(doc,'边界与局限。第一，缺失是模拟的：我们没有真实掉电极的回顾数据，只对完整PTB-XL波形做输入掩码；真实设备的噪声、接触阻抗、导联错接和缺失与疾病严重度相关的非随机机制都没有覆盖。第二，仅使用单一数据源的一家医院回顾性数据，人群以德国患者为主；不经外部验证不能外推到其他地区或设备。第三，标签是报告衍生的五个粗粒度超类，不是逐记录金标准；多标签共现保留，但无“不确定/弃权”原始标签，HYP等少数类在0.5阈值下召回有限。第四，我们只考察了一个紧凑架构、一个固定训练预算与三个种子，未进行完整超参搜索；MVC只有一种权重，结论限定于该设定。第五，阈值0.5是统一的报告口径，并非经过临床代价优化的决策规则；若用于筛查，应回报校准概率、保形集合和按类工作点，而非仅用宏AUROC。第六，保形校准复用了模型选择的验证折，存在轻微乐观；缺少独立校准折和前瞻评估。第七，虽然我们做了年龄/性别/原始编码分层，但样本量小、无多重比较校正，不能据此宣称公平。')
    body(doc,'未来工作。短期可在独立外部数据集（如其他公开12导联库或真实设备队列）上做外部验证；引入更真实的缺失机制（连续导联质量、噪声、错接、非随机缺失）与端到端质量感知门控；在独立校准折上重做保形，并尝试按类条件覆盖与错误率控制的集合；在验证集上以临床代价曲线优化少数类阈值；使用多任务/自监督预训练提高数据效率，同时系统比较LeadDrop和MVC类正则的多个强度与架构。长期需要在伦理审批和前瞻工作流中评估人机协作、转诊提示与亚组影响。')

    h(doc,'4.10 本章小结',2)
    body(doc,'本章以冻结测试与可重算概率完成了多维度验证。只在完整导联训练的ERM在大幅缺失时排序、校准与选择性预测同时失效；结构化LeadDrop以447,045参数的单网络改善了全部七种状态的宏AUROC，随机缺50%提升18.60个百分点、单导联II提升29.39个百分点，增益经三个种子、患者整群bootstrap及F1/AUPRC/校准/保形一致支持。分组掩码优于IID，MVC未带来增益，HYP/单导联是残余难点。')
