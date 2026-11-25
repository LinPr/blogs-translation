# 持续剖析的 AI 洞察：Grafana Cloud 中的 Flame graph AI 登场

> 原文标题：AI-powered insights for continuous profiling: introducing Flame graph AI in Grafana Cloud
> 原文链接：https://grafana.com/blog/ai-powered-insights-for-continuous-profiling-introducing-flame-graph-ai-in-grafana-cloud/
> 发布日期：2024-05-16

---


## 核心要点

- 火焰图初学者（即非技术专业人士）：23% 通过。这一组最常选择「我不知道」，在被问及根因和推荐修复时尤其如此——不过也有些非常有趣的猜测！
- 火焰图专家用户：83% 通过。他们表现出高准确度和细致理解，能快速定位问题并正确解读
- 火焰图进阶用户：70% 通过。他们的回答参差不齐；有些完全正确，有些没能在火焰图中深入挖掘到根因
- AI 解读器：100% 通过（基于同一提示词的 10 次迭代）。AI 解读器的表现稳定优于初学者和进阶用户，其解读准确，但相比专家缺少细节与细腻度
- 3. 获得 AI 驱动的建议：基于对周边代码的评估，AI 直接在 Grafana 界面中给出具体的代码优化建议

## 导读

与可观测性领域的许多同行一样，我们认为利用 AI 提升开发者体验有很大潜力。在持续演进并扩展可观测性平台的过程中，我们努力开发这样的功能：不仅能解决复杂问题，还能让人更容易上手 [Grafana Pyroscope](https://grafana.com/docs/pyroscope/latest/?pg=blog&plcmt=body-txt) 这类工具并从中获得价值。（全文分 4 个小节展开。）

---

经过数月专注的开发与打磨，今天我们很高兴宣布 [Flame graph AI](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraph-ai/?pg=blog&plcmt=body-txt)——我们由 AI 驱动的火焰图分析功能。它现已在 [Grafana Cloud Profiles](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/?pg=blog&plcmt=body-txt)（由 Grafana Pyroscope 驱动的托管式持续剖析工具）中可用。Flame graph AI 使用大语言模型（LLM）辅助解读火焰图数据，让你更快识别瓶颈、根因，并获得修复建议。

## 把剖析数据变成可执行决策的挑战

我们经常与客户或社区成员交流，他们理解剖析在降本、更快解决事故、降低延迟方面的高层价值。一旦进入你的工具箱，剖析就是主动与被动地理解成本、问题或代码延迟根因的最有效工具。

然而，很多人在把火焰图与剖析数据转化为能带来这些正向结果的代码改动时，就卡住了。

原因在于：为应用插桩以采集剖析数据通常很简单，但数据入库之后的分析与解读往往很有挑战。火焰图是一种信息密度极高、很有价值的剖析可视化形式，然而即便资深开发者也可能觉得难以理解。在真实场景中，开发者还要同时从其他不同的可观测性信号中获取价值，学习曲线因此更陡。

## 机器人 vs. 人脑：谁更擅长解读火焰图？

意识到这些挑战，Grafana Pyroscope 团队看到了用 AI 简化火焰图解读的机会。

在最近一次 [Grafana Hackathon](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=ai-powered-insights-for-continuous-profiling-introducing-flame-graph-ai-in-grafana-cloud&plcmt=in-text) 中，我们拿 OpenAI 的 LLM 做了一次真实场景测试。我们把同一张火焰图（见下图）发给了背景各异的一群人。

这些人按其在火焰图分析方面的专业程度分类：初学者、进阶者、专家。

接着，我们向 AI 系统和这些用户给出同一个提示词，请他们解读火焰图，并回答三个与识别和处理性能瓶颈相关的具体问题：

```text
interpret this flamegraph for me and answer the following three questions:
- **Performance Bottleneck**: What's slowing things down?
- **Root Cause**: Why is this happening?
- **Recommended Fix**: How can we resolve it?
[ ... specially compressed flamegraph data ]
```

当我们把 AI 系统的回答与用户的回答做对比时，发现 AI 在解读火焰图方面比（大多数）人类更强。以下是其中一些发现的细节：

- **火焰图专家用户**：83% 通过。他们表现出高准确度和细致理解，能快速定位问题并正确解读。
- **火焰图进阶用户**：70% 通过。他们的回答参差不齐；有些完全正确，有些没能在火焰图中深入挖掘到根因。
- **火焰图初学者（即非技术专业人士）**：23% 通过。这一组最常选择「我不知道」，在被问及根因和推荐修复时尤其如此——不过也有些非常有趣的猜测！
- **AI 解读器**：100% 通过（基于同一提示词的 10 次迭代）。AI 解读器的表现稳定优于初学者和进阶用户，其解读准确，但相比专家缺少细节与细腻度。

下图示意这次测试的通过率对比：

```
  通过率
  100% ┤                              ██████
       │                              ██████   ← AI 解读器
   83% ┤        ██████                ██████
       │        ██████                ██████
   70% ┤        ██████      ██████    ██████
       │        ██████      ██████    ██████
   23% ┤  ██████ ██████     ██████    ██████
       │  ██████ ██████     ██████    ██████
    0% ┴──██████─██████─────██████────██████──▶
          初学者   进阶者     专家      AI
          (23%)    (70%)     (83%)    (100%)
```

## Flame graph AI：从概念到核心功能

Hackathon 之后，我们意识到 AI 在辅助火焰图分析上的价值，于是加速了 AI 驱动的火焰图工具的开发，并根据大量用户反馈不断打磨。

Flame graph AI 使用 [Grafana 的 LLM 插件](https://grafana.com/grafana/plugins/grafana-llm-app/?pg=blog&plcmt=body-txt)通过 OpenAI API 提供 LLM 能力。该功能已在 Grafana Cloud 中从实验性升级为正式可用，体现了我们通过创新提升开发者工具易用性与有效性的承诺。

Flame graph AI 就像一位直观的向导，带你穿过火焰图密集的数据，自动突出关键信息并建议优化方向。这不仅让火焰图更易上手，也显著加快了问题解决与排查过程。

### 把 AI 剖析推得更远：与 GitHub 集成获得代码行级洞察

我们最初的 AI 火焰图解读本身已很有价值，但我们把 AI 能力又推进了一步。新的 [GitHub 集成](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/pyroscope-github-integration/?pg=ai-powered-insights-for-continuous-profiling-introducing-flame-graph-ai-in-grafana-cloud&plcmt=in-text)让 AI 系统能直接访问与火焰图中特定节点关联的源代码。这项集成把代码行级性能数据与实际代码结合起来，从而给出更精确的分析、更有针对性的建议，并识别反模式（anti-pattern）。

典型工作流如下：

1. **定位瓶颈**：用 Flame graph AI 指出应用中的性能问题。
2. **借助 AI-GitHub 集成检视**：随后可以通过 GitHub 上相关的源代码，详细检视被定位到的节点。
3. **获得 AI 驱动的建议**：基于对周边代码的评估，AI 直接在 Grafana 界面中给出具体的代码优化建议。

下图示意这条「火焰图 → 源码 → 建议」的闭环：

```
  ①  火焰图                ②  AI 分析                ③  GitHub 集成
  ┌──────────────┐        ┌──────────────┐        ┌──────────────┐
  │ 热点函数栈帧 │───────▶│ 定位瓶颈节点 │───────▶│ 取该节点对应 │
  │ (Pyroscope)  │        │ 推断根因     │        │ 源码行       │
  └──────────────┘        └──────────────┘        └──────┬───────┘
                                                          ▼
                                          ┌───────────────────────────┐
                                          │ ④ AI 结合源码给出优化建议 │
                                          │   并在 Grafana 内展示      │
                                          └───────────────────────────┘
```

GitHub 集成不只是告诉你代码里有什么问题——它直接把你带到源代码，让你能在需要的地方立即做出有影响力的修正。**剖析是唯一能够借助 AI，以如此效率和准确度把洞察转化为行动的工具。**

## 现在就在 Grafana Cloud 中试用 Flame graph AI

亲身感受我们由 AI 驱动的火焰图分析如何改变你的剖析方式。[今天就注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，开始把复杂数据转化为可执行洞察。我们提供慷慨的永久免费额度，以及适配各种用例的方案。想开始使用 Flame graph AI，你也可以参考[我们的技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraph-ai/?pg=blog&plcmt=body-txt/#before-you-begin)。

> 💡 **译注**：火焰图（flame graph）把采样得到的调用栈按「横轴 = 占样本比例（即耗时占比）、纵轴 = 调用深度」堆叠绘制，因此最宽的帧就是最耗 CPU 的路径。它的难点在于：一个宽帧可能只是「被上层调用得多」，未必是真正的可优化点——这正是需要结合源码与调用上下文判断的地方，也是 LLM 能帮上忙的原因。

---

## 总结

**关键结论**

- 火焰图初学者（即非技术专业人士）：23% 通过。这一组最常选择「我不知道」，在被问及根因和推荐修复时尤其如此——不过也有些非常有趣的猜测！
- 火焰图专家用户：83% 通过。他们表现出高准确度和细致理解，能快速定位问题并正确解读
- 火焰图进阶用户：70% 通过。他们的回答参差不齐；有些完全正确，有些没能在火焰图中深入挖掘到根因

**行文脉络**

- 把剖析数据变成可执行决策的挑战
- 机器人 vs. 人脑：谁更擅长解读火焰图？
- Flame graph AI：从概念到核心功能
- 现在就在 Grafana Cloud 中试用 Flame graph AI

*（本段由正文结构与核心要点自动整理。）*
