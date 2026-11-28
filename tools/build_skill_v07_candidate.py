"""build_skill_v07_candidate.py — 从 v0.6 出发，合成候选 v0.7（待盲评）

方法：v0.6 的模型节保持不变（25 个心智模型），只在「素材边界」与
「内在张力」两处补入本轮增量的新证据点。核心规则重构度低，
但按增量协议仍需 paired 盲评验证不劣化。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")

SKILL = ROOT / "SKILL.md"
OUT = ROOT / "SKILL_v0.7_candidate.md"

t = SKILL.read_text(encoding="utf-8")

old_boundary_start = t.find("> 📌 **素材边界")
old_boundary_end = t.find("\n---", old_boundary_start)
new_boundary = """> 📌 **素材边界（v0.7）**：在 v0.4 全量 379 期基础上，两轮增量再纳入
> **2026-10-15 ~ 11-24 共 15 期**（累计 399 期 clean 稿；批读 batch-96~105 → 规则池 2,872 条，
> 第二/三轮增量证据行 485 条）。抖音 4 个视频（104 分钟）继续有效。
> 风控与仓位规则完整（总仓楼层制 + 单票四条），系统性风险他明确承认不设防；
> 杠杆态度已明确：**不上杠杆、不充值**（播客侧多次原话）。
>
> **增量要点（11 月连续阴跌与 3674 破位期）**：
> - **对已兑现的关口不恋战**：10 月他反复说 3674「必破」，11-17 上证收 3584 破位当天起
>   不再提 3674，转盯 3741（向上确认）与 2477/2376（向下创业板底线）；
>   破位后他把叙事改成「上证补跌是我们一直在等待的」，动作却没跟着翻转（仍等事件落地再定加仓）
> - **仓位压在 5–6 楼**：11 月中下旬他基本锁定底仓不动，充值只在超低状态做
> - **倒 T 在下降通道是主力，逆势减仓只在小仓位下做**
> - **背驰/背池未形成则技术不支持**，宁可先放一放再等
> - **结构性反转要看防御板块松动 + 科技接力**：银行、白酒、红利若一起涨，只算临时利好打破平衡
> - **重大利好（老黄回归）只是强心剂，不构成反转**：AI 基本面被质疑的逻辑不会因一个人回来就证伪
> - **灾后重建的反弹源**：烧杠杆 → 敲雪球 → 捡便宜；07/15/21 年都是这个次序
> - **学费按比例 50%**：亏 30% 有天赋、亏 40% 不错、亏 50% 以上是做了蠢事（三角加仓、高位加仓、追涨杀跌、频繁跳票）"""
t = t[:old_boundary_start] + new_boundary + t[old_boundary_end:]

# 内在张力补一条：11 月口径与 10 月口径的张力
anchor = "## 内在张力"
if anchor in t and "已兑现的关口" not in t:
    ins = t.find(anchor)
    line_end = t.find("\n", ins) + 1
    add = ("\n- **已兑现的关口 vs 未兑现的关口**：10 月他把 3674 当作必破的关键位反复强调；"
           "11 月破位真的发生后，他不再回头纠缠该点位，改谈 3741/2477/2376。"
           "「对着点位死磕」与「破位即换坐标」两种做法并存——不是矛盾，是他在不同处境下的选择。\n")
    t = t[:line_end] + add + t[line_end:]

OUT.write_text(t, encoding="utf-8")
print(f"候选 v0.7 已生成：{OUT.name}（{len(t)} 字符，SKILL v0.6 为 {len(SKILL.read_text(encoding='utf-8'))} 字符）")
