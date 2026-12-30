"""medeval: 医疗大模型评测与标注质控工具箱。

零第三方依赖，纯 Python 标准库。覆盖：
  - 检索评测（Recall@k / Precision@k / Hit@k / MRR / NDCG@k）
  - GSB 成对对比（胜率 + Wilson 区间 + 符号检验）
  - 标注一致性（Cohen κ / Fleiss κ / Krippendorff α）
  - 维度评分量表与裁判校准
  - Badcase 医学归因与批次质控
"""
from . import agreement, badcase, gsb, guideline_sets, html_report, io, qc, report, retrieval, rubric, stats, xlsx

__version__ = "0.3.0"
__all__ = ["agreement", "badcase", "gsb", "io", "qc", "report",
           "retrieval", "rubric", "stats", "xlsx", "html_report", "guideline_sets", "__version__"]
