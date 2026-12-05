# reflex-operators

**Sub-500ms Pre-Conscious Human Reaction Operator Pipeline (`0 ~ 500 ms` 潜意识条件反射算子库)**

一套零外部依赖的纯 Python 可组合算子 Demo，用于建模人类在 **0 ~ 500 毫秒** 内完成触发、碰撞、压制与微泄露的真实反应机制——彻底消除传统叙事与 Agent 仿真中常见的**“科班元认知腔（先冷静评估自身资源再决定演戏）”**。

---

## 为什么需要这套算子？

传统角色/Agent 反应模拟常常写成慢速理性流水账：
> 看见刺激 → 意识到自己有情绪 → 盘点自身实力与利害 → 决定戴上面具装作冷静

真实人体恰恰相反——**几乎所有因素都在 `<= 0.5s` 内以“预编译条件反射”的形式同步结算，且当事人自己往往意识不到**：

```text
t = 0ms   [泛化刺激 + 预期违背]  ──►  Op1: GeneralizedStimulusOp (0~90ms)
                                          │ (内化实力直接抬高触发阈值；疲劳/余怒拉低阈值)
                                          ▼
t = 135ms [躯体本能与注意窄化]   ──►  Op2: SomaticIgnitionOp (60~180ms)
                                          │ (心率/呼吸/视野先于意识改变)
                                          ▼
t = 210ms [前序底噪 × 反射涌浪]  ──►  Op3: EmotionReflexCollisionOp (120~280ms)
                                          │ (情绪 = 上一秒余波 × 条件反射直连电流)
                                          ▼
t = 320ms [外在底牌滞后回稳]     ──►  Op4: CapabilityThresholdOp (220~390ms)
                                          │ (未肌肉化的新资源/底牌救不了前 200ms 惊跳，只做滞后回稳)
                                          ▼
t = 410ms [自动社交压制与碰撞]   ──►  Op5: AutoMaskSuppressionOp (260~470ms)
                                          │ (面具本身也是条件反射；强涌浪×强压制 => 溢出微泄露)
                                          ▼
t = 490ms [意识边界残余投影]     ──►  Op6: ConsciousResidueProjector (450~500ms)
                                          │ (只向意识露出模糊直觉/余味，禁止事后诸葛亮复盘)
```

---

## 核心算子设计

| 算子 | 时间窗 | 解决的真实机制 |
|---|---|---|
| `GeneralizedStimulusOperator` | `0 ~ 90ms` | 支持**泛化线索加权匹配**与**预期违背（Prediction Error）**放大；平时靠“可预期安全脚本”稳住的人，一旦出现预期外微扰立刻点火 |
| `SomaticIgnitionOperator` | `60 ~ 180ms` | 先于皮层思考触发心率跃升、呼吸顿挫与注意窄化（Weapon Focus） |
| `EmotionReflexCollisionOperator` | `120 ~ 280ms` | 区分**前序情绪惯性**与**条件反射直连情绪电流**的叠加碰撞 |
| `CapabilityThresholdOperator` | `220 ~ 390ms` | 将能力拆为 **`embodied_skill`（0ms 生效的肌肉本能）** 与 **`external_leverage`（滞后至 ~320ms 才介入的身外资源/底牌）** |
| `AutoMaskSuppressionOperator` | `260 ~ 470ms` | 社交面具作为自动化压制反射运行：强涌浪与强压制对撞会按平 `surface_disturbance`，同时挤出 `micro_leakages`；若 `window_ms < 240ms`，压制直接截断，惊跳原样外露 |
| `ConsciousResidueProjector` | `450 ~ 500ms` | 输出低觉察度的表层余味，并可通过 `trace_to_prompt_directives()` 转为下游 LLM 的反元认知约束 |

---

## 快速运行

环境要求：Python 3.10+（纯标准库，零第三方依赖）。

```bash
# 运行 3 组对照场景（含 5米恐女男生预期违背、150ms 极限截断、能力分层对比、情绪惯性碰撞）
python demo.py

# 输出结构化毫秒级 JSON Trace
python demo.py --json

# 同时输出可直接喂给下游叙事/对话模型的非元认知约束指令
python demo.py --directives

# 运行单元测试
python -m unittest discover -s tests -v
```

---

## 内置纯白对照场景

1. **场景 1（预期违背与自动压制溢出）**：平时在 5 米安全距离内侃侃而谈的轻度恐女男生，当女生突然打破脚本前倾发问时——`0~210ms` 警惕心直冲、`410ms` 自动社交面具将其按平至表面几乎无异样，但对撞溢出「语速快半拍 / 指节无意识收紧」，当事人仅觉得“莫名咯噔一下”。若将时间窗压缩至 `150ms`（突然拉住袖口），压制反射来不及启动，惊跳直接外露。
2. **场景 2（能力与资源的两段式时间差）**：面对完全相同的上位者冷脸施压，“无底牌普通人”、“身弱但刚握有隐秘底牌的人”、“实力肌肉化的老手”呈现三条完全不同的毫秒曲线——新底牌挡不住前 `140ms` 的生理发紧，只在 `320ms` 产生滞后回稳。
3. **场景 3（情绪惯性 × 泛化刺激）**：刚受完窝囊气的通勤者与心情平和者遭遇完全相同的模糊擦肩碰撞，前序烦躁余波拉低条件反射阈值，导致同一刺激诱发截然不同的内部怒意涌浪。

---

## 目录结构

```text
reflex-operators/
├─ pyproject.toml
├─ README.md
├─ demo.py                          # CLI 演示入口
├─ src/reflex_ops/
│  ├─ __init__.py
│  ├─ models.py                     # 躯体/情绪/双轨能力/条件反射弧/面具/Trace 模型
│  ├─ operators.py                  # 6 个可组合 <=500ms 反应算子
│  ├─ pipeline.py                   # ReflexPipeline 编排器
│  ├─ prompt_adapter.py             # Trace -> 下游非元认知 Prompt 约束适配器
│  └─ scenarios.py                  # 纯白心理对照基准场景
└─ tests/
   └─ test_operators.py             # 单元测试
```

---

## License

MIT
