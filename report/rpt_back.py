# -*- coding: utf-8 -*-
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_kit import body, h, bullet, table, page_break, set_run_font
from rpt_common import *


def engineering(doc):
    h(doc,'5 工程实现与可复现性',1)
    body(doc,'课程要求特别指出：代码不应提交到 BB 平台，而应上传 GitHub 并在报告中附链接，以便对有疑问的实验复查代码。本项目把可复现性作为研究设计的一部分：代码不只包含一个训练脚本，而是覆盖数据下载、逐记录审计、预处理、训练、冻结测试评估、多种子汇总、统计检验、绘图与报告生成的完整流水线。所有报告数字从保存的原始概率与 JSON 计算，人工不能手改结果表。')
    h(doc,'5.1 仓库结构与证据链',2)
    body(doc,'代码与文档已公开于：'+REPO+'。仓库不包含体积较大的原始波形与预处理张量（由脚本下载/重建），但提交全部源代码、配置、环境锁、训练日志、最优检查点、验证/测试逐样本概率、统计表和报告图，避免“只给一个最终分数却无法复查”的不透明。')
    code_block(doc,'leadshift-ecg/\n  README.md                 项目说明、复现步骤、验证纪律\n  requirements.txt         直接依赖；requirements-lock.txt 为实际运行版本\n  LICENSE                   MIT（原创代码）；PTB-XL 为 CC BY 4.0\n  scripts/\n    download_ptbxl.py       官方 S3 镜像断点下载、补齐 ecg_id 21837\n    preprocess_ptbxl.py     WFDB 解析、标签、审计、训练集标准化\n    run_all.ps1             下载→训练12 runs→评估→汇总→作图\n    make_figures.py, make_case_figure.py, summarize_validation.py\n  src/\n    data.py masks.py model.py metrics.py\n    train.py evaluate.py aggregate.py subgroups.py\n  tests/test_core.py       掩码/模型形状/指标/保形单元检查\n  results/\n    final_manifest.json     验证选择与测试前冻结记录\n    metadata_audit.json preprocessing_audit.json\n    tables/                 由真实结果生成的 JSON/CSV\n    runs/<tag>/             每 run 的 config、history、model_best.pt、\n                            val_predictions.npz、test_predictions.npz、*_eval.json\n  figures/                  9 幅 300 dpi 报告图\n  report/                   报告 DOCX/PDF 与生成脚本\n  data/                     .gitignore 排除；由脚本重建',size=7.55)
    body(doc,'证据链可逐步追到最小单位。第一步，download_ptbxl.py 从 PhysioNet 官方 S3 镜像下载并以 24,000 字节校验 .dat、长度校验 .hea，跳过已完成文件；第二步，preprocess_ptbxl.py 写出 audit JSON 与带 ecg_id 顺序的信号/标签/划分数组；第三步，每个 run 的 config.json 保存完整超参与环境，history.json 保存每轮损失、学习率、验证均值与耗时，model_best.pt 仅由验证集四视图指标选择；第四步，evaluate.py 首次读取测试划分，输出形状为 [掩码重复, 样本, 5] 的测试概率；第五步，aggregate.py 只从这些概率重算所有指标、温度、保形与bootstrap；最后 make_figures.py 与 build_report.py 读取同一结果文件生成图与表。')
    body(doc,'为防止误读，证据文件采用明确的维度与单位：test_predictions.npz 的键为七种状态，数组形状为 [R,N,5]，R=1（确定性状态）或5（随机缺25%/50%），N=2,158，最后一维顺序固定为 NORM、MI、STTC、CD、HYP；test_eval.json 的每个均值先对R求平均，再由aggregate对3个种子求均值。最终模型在验证集上选择前未评估任何测试概率；final_manifest.json记录selection_evidence_before_test和test_outcomes_seen_before_manifest=false，可由文件修改时间与Git历史核对。')

    h(doc,'5.2 环境、命令与预期产物',2)
    rows=[['操作系统','Windows 11'],['Python','3.12.5（项目独立 venv）'],['PyTorch','2.6.0+cu126；torch.version.cuda=12.6；CUDA可用'],['GPU','NVIDIA GeForce RTX 4070 Laptop GPU，8 GB 显存'],['科学计算','NumPy 2.3.5；pandas 3.0.1'],['绘图与文档','Matplotlib 3.11.2；seaborn 0.13.2；python-docx 1.2.0'],['可复现性','随机种子42/2024/2025；CuDNN deterministic；固定评测掩码种子20260101']]
    table(doc,['组件','版本/设置'],rows,[3.0,12.8],caption_text='表 5-1　实际运行环境（完整传递依赖见 requirements-lock.txt）',font_size=8.6,first_col_left=True)
    body(doc,'在一个新建的 Python 3.12 虚拟环境中，按以下命令可从零重建。我们使用项目虚拟环境的 python；如果已有兼容的 CUDA PyTorch，可直接运行核心脚本。下载支持断点续传，预处理约需读取 0.54 GB 原始文件并写 0.52 GB float16 张量；在测试机上 128 并发从官方镜像下载约 12.3 分钟（受网络影响），完整预处理约数分钟。')
    code_block(doc,'python -m pip install -r requirements.txt\npython scripts/download_ptbxl.py --workers 128\npython scripts/preprocess_ptbxl.py\npython -m src.train --method leaddrop --mask-mode structured --seed 42 --epochs 22 --tag ld_struct_s42\npython -m src.evaluate --run-dir results/runs/ld_struct_s42 --split test\npython src/aggregate.py\npython scripts/make_figures.py\n# 或运行 scripts/run_all.ps1 自动完成全部 12 个 run、评估、表格与图',size=8.1)
    body(doc,'12 个 run 的完整定义与检查点见表 A-1。训练日志显示 seed=42 的四个方法耗时分别约18.2、23.7、24.3、39.4 s，三个种子平均为18.4、24.0、24.2、39.5 s（均含每两轮的验证与最终验证预测，不含数据准备）；所以整个项目在单张消费级 GPU 上可当天内重跑，不需要大型集群或外部预训练模型。模型权重单个约1.8 MB，原始数据与预处理数组由 .gitignore 排除，代码仓库保持轻量；若网络不可达，任何读者仍可从公开结果概率重建图表，但不能声称重新训练过——因此我们同时提供完整下载命令与数据校验步骤。')
    body(doc,'主要产物及核对点：results/metadata_audit.json（21,799/18,869/411、缺失统计、共现）；results/preprocessing_audit.json（所有头信息、值域、重复、划分、每导联均值/标准差）；results/final_manifest.json（方法选择与种子）；results/tables/auroc_main.csv 等（报告表的机器可读来源）；figures/fig01…fig09（图源）；report/report_numbers.json（正文用数字快照，可由脚本重建）。所有文件与报告正文中的数值将做一致性核验（见附录A）。')

    h(doc,'5.3 数据与模型许可、伦理边界',2)
    body(doc,'PTB-XL v1.0.3 以 CC BY 4.0 发布，要求署名与保留许可；本项目在报告和README中引用原论文与数据DOI，不再分发原始记录。原创代码以MIT License发布。研究使用公开、去标识化的回顾性数据，不涉及重新招募受试者；但报告中的结果与示例波形仍可能包含个体生理信息，因此示例只使用公开数据集的ecg_id，没有尝试重识别、也不应据此做个人临床判断。任何将模型用于真实患者的研究都必须经过伦理审查、外部验证和医疗器械监管评估。我们报告的是算法与统计结果，不是医疗器械声明。')


def conclusion(doc):
    h(doc,'6 结论与展望',1)
    body(doc,'本项目从一个现实中常见却常被基准假设忽略的问题出发：心电图模型能否在导联不完整时依然可信？答案不是简单地“把缺失值补零”或“事后校准”，而是需要在训练分布中承认缺失。我们以PTB-XL v1.0.3的21,799条原始记录为基础，完成了可对账的数据审计与防泄漏划分，提出并验证了仅447,045参数的结构化LeadDrop单网络——LeadShift-ECG。')
    body(doc,'主要结论有三。第一，仅在完整导联训练的ERM在缺失时严重退化：测试宏AUROC由完整导联的0.8991跌至随机缺50%的0.7088、单导联II的0.5425；且这种退化不仅是排序，ECE、Brier、选择性预测与保形集合效率同时恶化。第二，结构化LeadDrop在七种状态上一致改善，完整导联0.9207、随机缺50%0.8948、单导联II0.8364；相对ERM分别高2.16、18.60、29.39个百分点，配对患者整群bootstrap 95%区间全部在0以上。宏F1、AUPRC、校准与集合效率的证据同向，且三个种子的方差远小于ERM。第三，增益来自结构化掩码分布本身：它在整组/单导联上优于IID；一致性正则MVC没有增益而被淘汰；残余错误集中在HYP/MI等少数类和单导联下的CD，提示不能把单导联模型当作12导联替代品。')
    body(doc,'贡献可以概括为：一个针对ECG导联可用性的结构化训练分布；一条从原始记录到冻结测试、校准、保形与患者整群统计的完整可复现证据链；以及如实报告的失败探索。本项目的局限同样明确：缺失是模拟的、只用一个公开回顾性数据源、单一轻量架构、检查点/校准均使用验证折、阈值0.5未做临床代价优化、未做前瞻或外部队列验证。因此我们不声称“解决了临床应用”，只声称在预注册的PTB-XL模拟导联缺失协议下，单一模型可以比ERM更准确、更校准、更高效地表达不确定性；这一结论需要外部数据与真实缺失机制的进一步检验。')
    body(doc,'后续工作可沿三条路线展开：一是数据与外部效度，在多个中心、设备与真实脱联场景中验证，区分随机缺失与信息性缺失；二是方法深化，研究质量感知的软门控、缺失感知的预训练与更平滑的视图一致性，探索不同于简单MSE的正则并避免牺牲判别力；三是决策与公平，建立独立校准折、按类代价的工作点、条件覆盖、保形风险控制[14]与亚组校准，并在前瞻工作流中评估人机协作收益。无论哪条路线，都应继续坚持本次实践的原则：冻结测试、报告方差与区间、公开负结果，让每个数字都能追到数据与代码。')


def references(doc):
    h(doc,'参考文献',1)
    refs=[
     '[1] Wagner, P., Strodthoff, N., Bousseljot, R.-D., Kreiseler, D., Lunze, F. I., Samek, W., & Schaeffter, T. (2020). PTB-XL, a large publicly available electrocardiography dataset. Scientific Data, 7, 130. https://doi.org/10.1038/s41597-020-0495-6',
     '[2] PhysioNet. PTB-XL, a large publicly available electrocardiography dataset, version 1.0.3 [Data set]. https://physionet.org/content/ptb-xl/1.0.3/ (accessed 2026-12).',
     '[3] Strodthoff, N., Wagner, P., Schaeffter, T., & Samek, W. (2021). Deep learning for ECG analysis: Benchmarks and insights from PTB-XL. IEEE Journal of Biomedical and Health Informatics, 25(5), 1519–1528. https://doi.org/10.1109/JBHI.2020.3022989',
     '[4] Hannun, A. Y., Rajpurkar, P., Haghpanahi, M., et al. (2019). Cardiologist-level arrhythmia detection and classification in ambulatory electrocardiograms using a deep neural network. Nature Medicine, 25, 65–69. https://doi.org/10.1038/s41591-018-0268-3',
     '[5] Ribeiro, A. H., Paixão, G. M. M., Gomes, P. R., et al. (2020). Automatic diagnosis of the 12-lead ECG using a deep neural network. Nature Communications, 11, 1760. https://doi.org/10.1038/s41467-020-15432-4',
     '[6] Hong, S., Zhou, Y., Shang, J., Xiao, C., & Sun, J. (2020). Opportunities and challenges of deep learning methods for electrocardiogram data: A systematic review. Computers in Biology and Medicine, 122, 103801. https://doi.org/10.1016/j.compbiomed.2020.103801',
     '[7] He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition. In Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (pp. 770–778).',
     '[8] Ioffe, S., & Szegedy, C. (2015). Batch normalization: Accelerating deep network training by reducing internal covariate shift. In Proceedings of the 32nd International Conference on Machine Learning (PMLR 37, pp. 448–456).',
     '[9] Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., & Salakhutdinov, R. (2014). Dropout: A simple way to prevent neural networks from overfitting. Journal of Machine Learning Research, 15, 1929–1958.',
     '[10] Neverova, N., Wolf, C., Taylor, G., & Nebout, F. (2016). ModDrop: Adaptive multi-modal gesture recognition. IEEE Transactions on Pattern Analysis and Machine Intelligence, 38(8), 1692–1706. https://doi.org/10.1109/TPAMI.2015.2461544',
     '[11] Loshchilov, I., & Hutter, F. (2019). Decoupled weight decay regularization. In International Conference on Learning Representations (ICLR).',
     '[12] Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. In Proceedings of the 34th International Conference on Machine Learning (PMLR 70, pp. 1321–1330).',
     '[13] Angelopoulos, A. N., & Bates, S. (2023). Conformal prediction: A gentle introduction. Foundations and Trends in Machine Learning, 16(4), 494–591. https://doi.org/10.1561/2200000101',
     '[14] Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L., & Schuster, T. (2024). Conformal risk control. In International Conference on Learning Representations (ICLR). arXiv:2208.02814.',
     '[15] Romano, Y., Sesia, M., & Candès, E. J. (2020). Classification with valid and adaptive coverage. In Advances in Neural Information Processing Systems (NeurIPS 33).',
     '[16] Hendrycks, D., & Gimpel, K. (2017). A baseline for detecting misclassified and out-of-distribution examples in neural networks. In International Conference on Learning Representations (ICLR). arXiv:1610.02136.',
    ]
    for x in refs:
        p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(.72); p.paragraph_format.first_line_indent=Cm(-.72); p.paragraph_format.line_spacing=1.12; p.paragraph_format.space_after=Pt(3)
        r=p.add_run(x); set_run_font(r,cn='宋体',size=9.2)
    body(doc,'数据与代码引用：PTB-XL v1.0.3 许可证为 CC BY 4.0，原始数据版权归原作者/PhysioNet；本项目原创代码与报告采用 MIT License。除上述文献外，报告中的所有经验数字来自本项目实际运行的实验结果，未引用未经核实的外部结果或生成式内容中的虚构数值。',indent=False,size=9.2,line=1.15,before=7)


def appendix(doc):
    h(doc,'附录 A　补充实验产物与复现检查清单',1)
    h(doc,'A.1　全部 12 个训练 run 的清单',2)
    rows=[]
    specs=[('erm','ERM','erm'),('ld_iid','LeadDrop-IID','ld_iid'),('ld_struct','LeadShift-ECG','ld_struct'),('leadshift','LeadShift+MVC','leadshift')]
    for pref,disp,key in specs:
        for seed in [42,2024,2025]:
            tag=f'{pref}_s{seed}'; s=json.loads((ROOT/'results/runs'/tag/'summary.json').read_text()); rows.append([tag,disp,str(seed),str(s['best_epoch']),f"{s['seconds']:.1f}",f"{s['best_val_mean4']:.4f}"])
    table(doc,['run tag','方法','种子','最佳epoch','耗时(s)','最佳四视图验证均值'],rows,[3.0,3.1,1.2,1.45,1.5,3.4],caption_text='表 A-1　12 个已执行 run 的元数据。每个 run 的模型约1.8 MB；seed=42/2024/2025均由 config.json 记录并可重新加载。',font_size=8.0)
    body(doc,'注意 best_epoch 的差异是结果的一部分：ERM 的三个最佳检查点出现在第1、4、1轮，说明其验证四视图复合指标在训练早期最高；LeadShift-ECG的三个检查点在第22、22、18轮，表明在掩码视图训练下性能随训练稳定累积。保存的 model_best.pt 严格对应上表；model_last.pt（若本地存在）不用于任何报告的上报结果。')
    h(doc,'A.2　复现检查清单',2)
    for x in [
      '数据版本为 PTB-XL v1.0.3 的100 Hz低分辨率记录；下载后21,799条有 .dat/.hea、形状12×1,000；已补齐 ecg_id=21837。',
      '监督样本21,388条；train/val/test=17,084/2,146/2,158；无患者跨折、无完全重复波形；标准化只用训练折。',
      'final_manifest.json在首次测试评估前生成；ERM与LeadShift主比较各3个种子；MVC和IID只用于消融且同样训练3个种子。',
      'test_predictions.npz形状为[1或5,2158,5]；全部报告表可由 src/aggregate.py 与 src/subgroups.py 从原始概率重算。',
      '所有9幅图的PNG保留300 dpi，原始生成脚本为scripts/make_figures.py与scripts/make_case_figure.py。',
      '运行 python tests/test_core.py 应输出 all tests passed；运行 python src/aggregate.py 应重现表4-2的关键数值（至少前3位小数）。',
      '负结果保留：MVC、IID均不如最终方案；报告未把验证未支持的模块计入最终贡献。',
    ]:
        bullet(doc,x,size=9.5)
    body(doc,'GitHub仓库地址：'+REPO+'。本报告的PDF为该DOCX的排版渲染版本，内容相同；若二者出现排版差异，以DOCX源文件与结果JSON为准。',indent=False,size=9.2,before=6)
