# 外部 AI 客观核验与无误导提示词审计日志

> **核心纪律**：所有送交外部 AI（秘塔 AI / Perplexity / OpenAlex）的核验提示词，严禁包含自夸前提、倾向性暗示或预设结论；必须主动给出实测与拟合的完整数字（含误差项），并显式要求外部 AI 指出偏差、过度拟合风险及生态外推局限。

---

## 一、Stage 1：原始数据集与理论基准核验（零模型信息注入）

### 1.1 秘塔 AI（学术模式）— Ulrich et al. (2015) DMC 基准
- **提示词全文**：
  > 请客观总结 Ulrich 等人 (2015, Cognitive Psychology) 提出的 Diffusion Model for Conflict Tasks (DMC) 及其经典 Flanker 与 Simon 数据集的核心实证规律：一致试次与不一致试次的反应时分布、错误率、CAF（Conditional Accuracy Function）以及 Delta Plot 随反应时分位数的典型走势分别是什么？
- **非误导性检查**：√ 未提及本仓库、未预设“我们的算子符合 DMC”。
- **秘塔反馈摘要**（16 篇文献）：
  - Simon 自动激活峰值早（约 30 ms）→ 负向 Delta Plot；Flanker 较晚（约 90–120 ms）→ 正向 Delta Plot。
  - 两者在最快 RT 档的不一致试次 CAF 均明显跌落（约 70% 左右），随后迅速回升至与一致试次对齐。
  - 明确提醒后续研究（如 RDMC）指出 DMC 在拟合 Flanker 全时段准确率轨迹上存在局限。

### 1.2 秘塔 AI（学术模式）— Hedge et al. (2018) 跨任务与自我报告相关性核验
- **提示词全文**：
  > 请客观总结 Hedge 等人 (2018, Behavior Research Methods) 跨任务数据集（Flanker、Stroop、Go/No-Go、Stop-Signal）中，被试在一致性冲突与反应抑制任务上的典型反应时(ms)、SSRT（停止信号反应时）范围，以及自我报告问卷特质（如 UPPS 冲动性量表）与实验室毫秒级行为指标之间相关性通常表现如何？
- **非误导性检查**：√ 中立开放问法，未引导“自我报告必然无效”。
- **秘塔反馈摘要**（37 篇文献）：
  - 诚实声明论文本身重在信度（ICC 多数 `< 0.60`）而非汇报均值；典型 SSRT 文献范围 200–350 ms（与我们从 Hedge 原始汇总表提取的 `246.07–261.46 ms` 吻合）。
  - UPPS-P 与 Stop-Signal / Go-No-Go 行为指标相关微弱或零相关（`r = -0.18 ~ 0.26`，与我们从 Study 1/2 原始表实测的 `r = 0.04 / -0.16` 吻合）。

---

## 二、Stage 2：模型拟合结果盲审（给出全量偏差，主动邀约挑刺）

### 2.1 秘塔 AI 触发游客额度墙记录（诚实记录，不做绕过）
- 第 3 次访问 `metaso.cn` 触发“微信扫码，登录后继续搜索”，按本地安全与访问控制边界规则立即停止并如实记录，未做任何登录绕过。

### 2.2 Perplexity AI（15 篇同行评议文献检索）— 盲审反馈
- **提示词全文**：
  > Evaluate objectively without bias against cognitive modeling literature: A superimposed pulse-diffusion model (controlled linear drift with early_ctrl_ratio ramp + Gamma pulse Xa(t) + Gaussian t_nd) achieved on Ulrich 2015 Flanker (5373 trials): Mean RT [402.7, 435.8]ms vs obs [403.8, 435.8]ms, RT quantile RMSE=8.46ms, Incomp CAF sim [0.875,0.938,0.963,0.974,0.980] vs obs [0.775,0.904,0.954,0.958,0.972], Delta [21.3,31.0,40.5,42.7,38.5] vs obs [17.7,19.9,34.4,39.6,48.0]ms; on Ulrich 2015 Simon: RT quantile RMSE=8.49ms, Incomp CAF sim [0.816,0.930,0.960,0.976,0.973] vs obs [0.757,0.911,0.978,0.979,0.989], Delta [32.7,37.3,41.5,33.0,13.7] vs obs [26.1,24.0,26.1,29.2,7.3]ms; on Hedge 2018 Flanker: RT quantile RMSE=10.34ms, CAF sim [0.764,0.818,0.881,0.925,0.945] vs obs [0.699,0.837,0.927,0.960,0.973]. Question: 1) How do these RMSE/CAF numbers compare to published DMC/RDMC fits? 2) Why does fast-bin CAF remain ~0.06-0.10 too high and error rate ~0.03 too low? 3) What are the theoretical pitfalls of extrapolating conflict diffusion to sub-500ms social emotion suppression?
- **Perplexity 指出的四项关键客观缺陷（直接驱动下一轮算子修正）**：
  1. **口径不可直接对比**：文献 `DMCfun` 公开的 `8.9 ms`（Flanker）/ `10.0 ms`（Simon）是 **RT 分位数 + CAF 加权复合 RMSE（`1% CAF 误差 ≈ 15 ms`）**，而我们第一版报的 `8.46 ms` 是纯分位数 RMSE，不可宣称“优于 DMC”。
  2. **参数自由度与可辨识性风险**：额外引入 `early_ctrl_ratio` + `mask_ramp_ms` 增加了自由度，可能与脉冲和 $t_{nd}$ 相互权衡（Trade-off），需对照标准 DMC 做参数精简或 AIC/BIC/参数恢复检验。
  3. **快错（Fast-bin CAF）偏高的精确原因**：缺少足够大的**起点随机变异（`x0_jitter` / starting-point variability）**，且损失函数中 CAF 权重过低（220 vs 标准 1500）；而在 Hedge 2018 上同时漏掉慢错，说明还缺少**试次间漂移率变异（`drift_sd`）**。
  4. **外推到真实社交情绪压制的理论红线**：实验室冲突任务有明确的刺激-反应映射与单阶段边界，而真实社交场景存在情绪效价漂移、序列效应（CSE）与非单一目标映射；此外约 `~300 ms` 的非决策时间（$t_{nd}$）本身就证明在 `< 500 ms` 窗口内不可能存在慢速刻意认知重评，仅能存在**自动/隐性调节**，但不能把冲突任务的脉冲参数机械等同于真实情绪神经环路。

---

## 三、Stage 3：调参修正后二次复核（Perplexity AI）

- **提示词全文**：
  > Objective re-evaluation check after adding x0_jitter (starting-point variability) and drift_sd (trial drift variability) and scoring with Ulrich 1500x CAF weighted RMSE: On Ulrich 2015 Flanker, error_rate improved from [0.0147,0.0542] to [0.0310,0.0840] vs obs [0.0242,0.0875], CAF RMSE dropped 0.0361->0.0179 (incomp CAF [0.806,0.888,0.934,0.969,0.984] vs obs [0.775,0.904,0.954,0.958,0.972]), RT quantile RMSE=15.65ms, DMC weighted RMSE=21.97ms. On Ulrich 2015 Simon, error_rate=[0.0440,0.0752] vs obs [0.0432,0.0774], CAF RMSE=0.0244, Delta RMSE=4.97ms ([29.1,29.8,27.4,20.7,10.0] vs obs [26.1,24.0,26.1,29.2,7.3]), DMC weighted RMSE=29.24ms. Parameter recovery check (2-round coordinate search) recovered t_nd_mean within 1ms (290->289ms) but showed trade-off between amp and tau_ms (true tau=34ms recovered 60ms). Please assess objectively: 1) Does adding x0_jitter and drift_sd mathematically explain the error-rate and CAF fix? 2) Why is weighted RMSE 22-29ms compared to DMCfun ~9-10ms (e.g. uniform vs Beta x0, coordinate search vs Nelder-Mead, N=1400 MC noise)? 3) What remains unverified?
- **非误导性检查**：√ 主动报告 `amp–tau` 恢复失败（34ms 仅恢复成 60ms）与 `21.97–29.24 ms` 加权 RMSE 差距，明确询问未验证项。
- **外部 AI 复核结论**：肯定变异机制方向正确；明确指出 2 轮坐标搜索的脊线收敛瓶颈与噪声地板，给出 7 项后续严格验证清单（已原样收录进 `empirical-validation-report.md`）。
