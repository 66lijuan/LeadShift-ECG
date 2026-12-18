# LeadShift-ECG

**面向导联缺失的心电图多标签诊断：结构化 LeadDrop 与可靠性验证**

本仓库是机器学习课程项目“LeadShift-ECG”的完整可复现代码与实验证据。项目完全基于公开、去标识化的 **PTB-XL v1.0.3** 数据；所有报告数字均由仓库内脚本生成，可在普通消费级 GPU 上重跑。

> 本研究是课程方法与验证练习，不构成医疗器械、临床诊断或治疗建议。导联缺失为受控模拟，并非真实设备故障记录。

## 研究问题

12 导联心电图在临床中很常见，但设备故障、贴片脱落或基层场景中的减导联采集会造成部分导联缺失。常规深度模型在完整 12 导联上训练，测试时却可能面对从未见过的缺失模式。本项目问三个问题：

1. 标准 12 导联模型在导联缺失时性能下降多少？
2. 单一模型能否通过训练时的导联可用性建模，在完整和不完整导联集合上同时保持准确？
3. 在准确率之外，概率校准与保形预测等可靠性指标是否同样改善？

## 方法一览

- **基线 ERM**：12 导联 1-D ResNet + 导联可用性指示通道，只在完整导联上训练。
- **LeadDrop（IID / structured）**：训练时随机遮挡导联；结构化版本以 25% 完整、35% 独立随机缺失、15% 仅胸导联、15% 仅肢体导联、10% 随机单导联的混合分布采样。
- **LeadShift-ECG（最终方法）**：采用结构化 LeadDrop 的单一共享网络，训练损失为掩码视图上的 BCE。一个模型可接受任意非空导联集合，无需为每种缺失模式单独训练模型。测试集上完整导联宏 AUROC 为 0.9207±0.0005，随机缺 50% 为 0.8948±0.0010，仅 II 导联为 0.8364±0.0018。
- **LeadShift-ECG + MVC（负结果）**：额外加入完整/缺失视图预测一致性正则（λ=0.2）。它在七种测试状态的宏 AUROC 均低于最终方法，已如实保留为消融，不纳入最终模型。
- **可靠性分析**：AUROC/AUPRC、宏 F1、Brier、期望校准误差（ECE）、温度缩放、按导联状态的拆分保形覆盖率与集合大小、选择性风险–覆盖率曲线。
- **验证纪律**：采用 PTB-XL 官方患者不相交的 fold 1–8 / fold 9 / fold 10 划分；测试集只在方法与检查点由验证集冻结后读取。主比较报告 3 个随机种子的均值±标准差，并以患者整群配对 bootstrap 给出 95% 置信区间。

## 数据

数据来源：<https://physionet.org/content/ptb-xl/1.0.3/>（100 Hz 低分辨率 WFDB 记录），许可为 CC BY 4.0。原始数据不纳入 Git；下载脚本自动获取并断点续传。实际下载使用了 PhysioNet 公开的官方 S3 镜像 `https://physionet-open.s3.amazonaws.com/ptb-xl/1.0.3/`。

- 元数据包含 21,799 条记录、18,869 名患者；所有记录均为 12 导联、100 Hz、10 s（1,000 采样点）。
- 原始诊断语句按 PTB-XL 官方规则映射为 5 个诊断大类：NORM、MI、STTC、CD、HYP，允许多标签。
- 411 条记录没有任何可映射到 5 大类的诊断标签，仅从有监督任务中剔除，保留在审计中。监督数据为 21,388 条：train 17,084 / val 2,146 / test 2,158。
- 审计发现 `RECORDS` 清单遗漏了元数据中列出的 `ecg_id=21837` 的低分辨率记录；脚本按元数据补齐并验证为 24,000 字节、12×1,000 点，未丢失该样本。
- 逐条读取、单位换算与哈希检查：无坏文件、无非有限值、无完全重复波形，无患者跨折泄漏。
- 标准化统计（每个导联的均值/标准差）只在训练集有标签记录上计算，并冻结到验证/测试。

## 代码结构

```text
leadshift-ecg/
├── README.md
├── requirements.txt / requirements-lock.txt
├── LICENSE
├── scripts/
│   ├── download_ptbxl.py       # 官方 S3 镜像断点下载 + 补齐 21837
│   └── preprocess_ptbxl.py     # WFDB 解析、标签构造、审计、memmap 张量
├── src/
│   ├── data.py                 # 仅按需加载划分；防止训练脚本读取测试集
│   ├── masks.py                # 训练 LeadDrop 分布与冻结的评测缺失掩码
│   ├── model.py                # 导联可用性感知 1-D ResNet
│   ├── metrics.py              # 指标、ECE、温度缩放、保形预测、风险–覆盖率
│   ├── train.py                # 训练与验证检查点选择（不加载测试）
│   ├── evaluate.py             # 测试指标、校准与保形分析
│   ├── aggregate.py            # 多种子汇总、配对 bootstrap 与报告表
│   └── subgroups.py            # 年龄/性别探索性亚组与阈值化错误统计
├── tests/test_core.py
├── results/
│   ├── metadata_audit.json
│   ├── preprocessing_audit.json
│   ├── runs/<tag>/             # 配置、history、best checkpoint、验证/测试概率
│   ├── tables/                 # 由真实结果导出的 CSV/JSON
│   └── final_manifest.json     # 最终方法、种子与冻结后的测试设置
├── report/
│   ├── LeadShift-ECG_课程项目报告.docx
│   └── LeadShift-ECG_课程项目报告.pdf
└── figures/                    # 报告图（PNG 300 dpi）
```

## 环境与安装

实验使用 Windows 11、Python 3.12、PyTorch 2.6.0+cu126、NVIDIA RTX 4070 Laptop GPU 8 GB。包版本见 `requirements-lock.txt`。建议新建虚拟环境：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 一键复现流程

以下命令均在仓库根目录的 PowerShell 中执行（使用已激活的项目虚拟环境）。原始波形与预处理数组体积较大，不提交 Git；每个 run 的最优权重约 1.8 MB，连同配置、日志、逐样本概率与指标一并保存，便于复核。

```powershell
# 1) 下载 PTB-XL v1.0.3 元数据与 100 Hz 波形（约 0.55 GB；支持自动跳过已下载记录）
python scripts/download_ptbxl.py --workers 128

# 2) 校验、标签映射、训练集统计量、写入 data/processed（约 1.05 GB float16 峰值；磁盘约 0.52 GB）
python scripts/preprocess_ptbxl.py

# 3) 训练（示例：ERM 基线与最终方法结构化 LeadDrop，seed=42；完整命令见 run_all.ps1）
python -m src.train --method erm --seed 42 --epochs 22 --tag erm_s42
python -m src.train --method leaddrop --mask-mode structured --seed 42 --epochs 22 --tag ld_struct_s42
# 负结果消融（MVC，λ=0.2）：--method leadshift --mask-mode structured --consistency-weight 0.2

# 4) 冻结后在独立测试集上评估（每个 run 一次）
python -m src.evaluate --run-dir results/runs/erm_s42 --split test
python -m src.evaluate --run-dir results/runs/ld_struct_s42 --split test

# 5) 多种子汇总、统计检验、亚组与图
python src/aggregate.py
python src/subgroups.py
# 或者从仓库根目录直接执行完整的 12-run 流程：powershell -File scripts/run_all.ps1
```

具体超参数、全部实验标签和运行后产生的证据文件见 `results/final_manifest.json` 与报告正文。`src/train.py` 不加载测试划分；`src/evaluate.py` 对所有模型使用同一组逐样本缺失掩码（固定种子），因此对比是配对且可重复的。

## 验证与可追溯性

- `results/runs/<tag>/config.json`：命令行与完整运行环境；
- `history.json`：逐轮训练损失、学习率、验证指标与耗时；
- `model_best.pt`：仅按验证集预注册复合指标的检查点；
- `val_predictions.npz` / `test_predictions.npz`：7 种导联可用性状态下、5 组掩码重复的原始概率（形状 `[重复, 样本, 5]`）；
- `test_eval.json`：每个状态的 AUROC、AUPRC、F1、Brier、ECE、温度、保形覆盖率和集合大小；
- `results/tables/`：报告表格的机器可读来源与多种子配对 bootstrap 区间；
- `report/LeadShift-ECG_课程项目报告.pdf`：31 页最终报告；同名 DOCX 为可编辑源文件，`report/build_report.py` 从上述冻结结果重新生成正文/表格/图片。

所有报告中的数值均来自上述文件；负结果与未采用的消融同样保留。

## 引用

若使用本仓库代码，请引用 PTB-XL 数据集及本项目的课程报告说明（见 `CITATION.cff`）。核心数据集文献：

> Wagner, P., Strodthoff, N., Bousseljot, R.-D., Kreiseler, D., Lunze, F. I., Samek, W., & Schaeffter, T. (2020). PTB-XL, a large publicly available electrocardiography dataset. *Scientific Data*, 7, 130.

## License

本项目原创代码与文档采用 MIT License；PTB-XL 数据遵循 CC BY 4.0，原始数据不随仓库再分发。
