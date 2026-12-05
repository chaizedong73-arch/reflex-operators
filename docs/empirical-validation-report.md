# 实证数据集校准与外部 AI 客观核验报告

> **仓库**：`reflex-operators`｜**代码**：[dynamics.py](file:///C:/Users/chaizedong/repos/reflex-operators/src/reflex_ops/dynamics.py)、[operators.py](file:///C:/Users/chaizedong/repos/reflex-operators/src/reflex_ops/operators.py)  
> **脚本**：[analyze_datasets.py](file:///C:/Users/chaizedong/repos/reflex-operators/scripts/analyze_datasets.py)、[fit_and_eval.py](file:///C:/Users/chaizedong/repos/reflex-operators/scripts/fit_and_eval.py)、[ablation_and_recovery.py](file:///C:/Users/chaizedong/repos/reflex-operators/scripts/ablation_and_recovery.py)

---

## 一、提取的公开权威实证数据集

| 数据集 | 来源与文献 | 样本规模 | 提取的核心实证规律 |
|---|---|---|---|
| `ulrich2015_flanker.csv` | [igmmgi/pydmc](https://github.com/igmmgi/pydmc) · Ulrich et al. (2015), *Cognitive Psychology* | 16 被试，5,373 试次 | 一致/不一致均值 RT `[403.78, 435.81] ms`；错误率 `[0.0242, 0.0875]`；不一致 CAF `[0.7753, 0.9036, 0.9541, 0.9584, 0.9723]`；**正向 Delta Plot** `[+17.71, +19.88, +34.41, +39.64, +47.96] ms` |
| `ulrich2015_simon.csv` | [igmmgi/pydmc](https://github.com/igmmgi/pydmc) · Ulrich et al. (2015), *Cognitive Psychology* | 16 被试，5,374 试次 | 一致/不一致均值 RT `[401.74, 422.34] ms`；错误率 `[0.0432, 0.0774]`；不一致 CAF `[0.7569, 0.9111, 0.9779, 0.9792, 0.9890]`；**负向尾端 Delta Plot** `[+26.08, +24.00, +26.10, +29.16, +7.29] ms` |
| `hedge2018_study1.csv` & `Study2` | [PerceptionAndCognitionLab/ctx-reliability](https://github.com/PerceptionAndCognitionLab/ctx-reliability) · Hedge et al. (2018), *BRM* | Study 1: 47 人<br>Study 2: 60 人 | Stop-Signal 抑制潜伏期 **SSRT 均值 `261.46 ms` / `246.07 ms`**；Go/No-Go 抑制失败率约 `19~21%`；**UPPS 自我报告冲动性与行为指标相关性极弱**（`r = 0.0411` / `-0.1626`），而 **SSRT 与 No-Go 正确率呈明显负相关**（Study 1 `r = -0.5762`） |
| `Study1-Flanker` & `Study1-Gonogo` | Hedge et al. (2018) 原始逐试次切片 | 各取前 10 被试（4,792 / 6,000 试次） | Flanker 均值 RT `[450.88, 484.88] ms`，CAF `[0.6994, 0.8372, 0.9268, 0.9603, 0.9729]`；Go/No-Go 中**抑制失败的冲动滑脱试次均值 RT `425.43 ms` < 成功 Go 试次 `463.71 ms`**（证实失控滑脱发生在抑制完成前） |

---

## 二、外部 AI 两轮客观核验与算子迭代闭环

> 所有提示词记录见 [external_audit_prompts.md](file:///C:/Users/chaizedong/repos/reflex-operators/docs/external_audit_prompts.md)（严格零预设、主动给出完整误差指标）。

### 轮次 1：Stage 1 理论与数据集核验（秘塔 AI 学术模式）
- 秘塔 AI（16 源 + 37 源）独立确认了 Simon（~30ms 峰值、负向 Delta）与 Flanker（~90–120ms 峰值、正向 Delta）的时间差机制、CAF 最快分位跌至 ~70% 的规律，以及 Hedge (2018) 跨任务中 UPPS 自陈量表与行为指标微弱/零相关的信度悖论。
- 同时秘塔主动提示了原版 DMC 在 Flanker 全时段准确率曲线拟合上的已知局限。

### 轮次 2：初次拟合（`task-229`）→ 外部盲审挑刺（Perplexity AI，15 篇文献）
- **秘塔状态说明**：第 3 次访问 `metaso.cn` 触发“微信扫码，登录后继续搜索”登录墙，按安全边界停止、不做绕过；后续客观盲审由已授权通道 **Perplexity AI** 承接。
- **初版拟合暴露的问题**（Perplexity 客观指出）：
  1. 初版仅报告纯 RT 分位数 RMSE（`8.46 ms` / `8.49 ms`），不能与 `DMCfun` 文献的 **RT 分位数 + 1500×CAF 加权复合 RMSE（`8.9 / 10.0 ms`）** 直接混比。
  2. 不一致试次错误率偏低约 `0.03`、最快档 CAF 偏高 `0.06~0.10`，根因是缺少**起点随机变异（`x0_jitter`）**、缺少**试次间漂移变异（`drift_sd`）**，且拟合目标对 CAF 权重不足。
  3. 外推到真实社交情绪压制时，必须承认实验室刺激-反应映射单一，且参数（脉冲、爬坡、`t_nd`）存在可辨识性权衡（Trade-off）。

### 轮次 3：根据盲审反馈重构算子后的真实对比（`task-302` & `task-322`）

我们在 `dynamics.py` 与 `fit_and_eval.py` 中：
- 引入 `x0_jitter`（起点变异）与 `drift_sd`（试次漂移变异）；
- 补齐与 `DMCfun` 同口径的 **`dmc_weighted_rmse_ms`**（`1% CAF = 15 ms`）；
- 将抑制启动时间锚定在 Hedge (2018) 实测 SSRT（`255 ms`），把抑制爬坡整合进 `AutoMaskSuppressionOperator`。

**调参前后实测对比表（基于 `fitted_model_benchmarks.json`）：**

| 数据集 | 指标 | 实测真值 | 调参前（`task-229`） | 调参后（`task-302`） | 变化说明 |
|---|---|---|---|---|---|
| **Ulrich 2015 Flanker** | 错误率 `[一致, 不一致]` | `[0.0242, 0.0875]` | `[0.0147, 0.0542]` | **`[0.0310, 0.0840]`** | √ 基本消除 `-0.03` 错试率低估 |
| | 不一致 5 档 CAF | `[0.775, 0.904, 0.954, 0.958, 0.972]` | `[0.875, 0.938, 0.963, 0.974, 0.980]` | **`[0.806, 0.888, 0.934, 0.969, 0.984]`** | √ `CAF RMSE` `0.0361 -> 0.0179` |
| | `dmc_weighted_rmse_ms` | 文献 DMCfun ~8.9 | — | **`21.97 ms`** | ! 仍高于文献 ~9ms（见下文局限） |
| **Ulrich 2015 Simon** | 错误率 `[一致, 不一致]` | `[0.0432, 0.0774]` | `[0.0232, 0.0690]` | **`[0.0440, 0.0752]`** | √ 误差控制在 `0.002` 内 |
| | Delta Plot (ms) | `[26.1, 24.0, 26.1, 29.2, 7.3]` | `[32.7, 37.3, 41.5, 33.0, 13.7]` | **`[29.1, 29.8, 27.4, 20.7, 10.0]`** | √ `Delta RMSE` `10.12 -> 4.97 ms` |
| | `CAF RMSE` / 加权 RMSE | 文献 DMCfun ~10.0 | `0.0262` / — | **`0.0244` / `29.24 ms`** | √ CAF 改善；加权 RMSE 待精调 |
| **Hedge 2018 Flanker** | 错误率 `[一致, 不一致]` | `[0.0505, 0.1207]` | `[0.0455, 0.1335]` | **`[0.0510, 0.1227]`** | √ 跨数据集泛化贴合极紧 |
| | RT 分位数 RMSE | — | `10.34 ms` | `11.65 ms` | ≈ 分位数稳定在 ~10–11ms |

---

## 三、消融实验、参数可辨识性与未解决边界（不粉饰）

1. **抑制爬坡消融（`ablation_and_recovery.py`）**：
   - 将 `early_ctrl_ratio` 固定回 `1.0`（移除早期抑制爬坡）后，Flanker 加权 RMSE 从 `21.97 ms` 恶化至 `47.57 ms`（`CAF RMSE` `0.0179 -> 0.0441`），Simon 从 `29.24 ms` 恶化至 `39.51 ms`（`CAF RMSE` `0.0244 -> 0.0354`），说明抑制爬坡对捕捉快错-慢纠曲线确有贡献（注：全模型参数是在含爬坡空间联合搜索得到的）。
2. **参数恢复检验（诚实暴露可辨识性缺陷）**：
   - 在合成真值恢复测试中，非决策时间 `t_nd_mean` 恢复精度极高（真值 `290 ms -> 恢复 289 ms`），`drift_c` 与 `boundary` 偏差约 `6%~8%`；
   - 但 **`amp` 与 `tau_ms` 在当前 2 轮坐标搜索下存在明显共线性权衡**（Simon 合成真值 `tau=34 ms, amp=18` 仅恢复到 `tau=60 ms, amp=15.5`）。
3. **当前与学术顶配 `DMCfun` 的真实差距**：
   - 同口径加权 RMSE（`21.97 / 29.24 ms`）仍高于 `DMCfun` 文献报告的 `8.9 / 10.0 ms`，主因是：本库采用零依赖纯 Python 坐标搜索（`N=1400` 蒙特卡洛噪声）与均匀 `x0_jitter`，而 `DMCfun` 使用 Beta 分布起点变异与高样本 Nelder-Mead / DEoptim 优化。
4. **外推到社交互动时的硬边界**：
   - Flanker/Simon 属于双选刺激-反应冲突任务；将“自动压制碰撞”映射到真实社交情绪面具（如 5 米恐女预期违背）时，脉冲振幅、社交暴露度与微泄露映射仍属于**启发式心理动力学耦合**，尚缺带毫秒级社交微表情/皮肤电（SCR）同步标注的公开开放数据集做直接回归标定。

---

## 四、Stage 3 修正后外部 AI 复核结论（Perplexity 客观盲审）

> 提示词记录见 `external_audit_prompts.md` §三（完全中立，无任何引导）。

外部 AI 对调参后结果的独立评价要点如下：
1. **数学归因成立**：引入 `x0_jitter` 与 `drift_sd` 从理论上正确解释了为何错误率在不大幅改变均值 RT 的前提下从 `[0.0147, 0.0542]` 精准跃升至 `[0.0310, 0.0840]`（贴近实测 `[0.0242, 0.0875]`），并把 Flanker `CAF RMSE` 压低至 `0.0179`。
2. **与 `DMCfun` 加权 RMSE 差距的主因定位**：`21.97–29.24 ms` vs `DMCfun` `~9–10 ms` 的差距主要来自**2 轮坐标搜索无法沿 `amp–tau` 弯曲脊线收敛**（而非底层动力学方程失效），以及 `N=1400` 蒙特卡洛噪声和均匀分布 vs Beta 分布起点。
3. **尚未验证的待办清单（诚实摊开）**：
   - 需对 `x0_jitter` 与 `drift_sd` 做 2×2 因子消融（当前仅做了 `early_ctrl_ratio` 消融）；
   - 需将优化器升级为 Nelder-Mead / Differential Evolution（`N >= 20,000`）以解决 `amp–tau` 恢复权衡；
   - 需做试次折半（Split-half）样本外交叉验证与多随机种子噪声下界评估。
