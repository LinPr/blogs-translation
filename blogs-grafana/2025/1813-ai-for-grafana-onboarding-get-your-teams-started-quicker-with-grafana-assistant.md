# AI 助力 Grafana 上手：用 Grafana Assistant 让团队更快起步

> 原文标题：AI for Grafana onboarding: Get your teams started quicker with Grafana Assistant
> 原文链接：https://grafana.com/blog/ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant/
> 发布日期：2025-08-14

---


## 核心要点

- 在 OLD_OBSERVABILILTY_STACK 里我以前能做 COOL_THING，在 Grafana 里怎么实现？
- 在 Grafana Cloud IRM 里新增一个值班表（on-call schedule）需要做什么？
- Grafana 把一整套强大的可观测性能力放在你指尖，但让整个团队上手这个复杂平台往往并不轻松——这会拖慢采用速度，也让组织无法立刻获得价值
- 所以我们很高兴地告诉你：Grafana Assistant 现已面向所有 Grafana Cloud 用户以 public preview 形式提供
- 比如，如果你问 uptime，而你有 HTTP 服务器向 Grafana 提供日志与 metrics，Grafana Assistant 会智能地判断你在指什么

## 导读

Grafana 把一整套强大的可观测性能力放在你指尖，但让整个团队上手这个复杂平台往往并不轻松——这会拖慢采用速度，也让组织无法立刻获得价值。（全文分 6 个小节展开。）

---

我们希望让这个过程尽量无摩擦，所以我们很高兴地告诉你：[Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt) 现已面向所有 Grafana Cloud 用户以 public preview 形式提供。我们的集成式聊天 agent 可以成为上手该平台的关键工具，帮助新用户回答问题、导航到 Grafana 中正确的位置，甚至代表他们执行操作。

当然，Grafana Assistant 能以无数种方式帮你在 Grafana Cloud 中做得更多，但本文我们将聚焦于它如何帮助你和你的组织快速、成功地完成 Grafana 上手——无论你是在从其他工具迁移，还是刚刚开始可观测性之旅。

继续阅读，了解 Grafana Assistant 如何帮助你从自己的 stack 中获得最大价值。如果你在家里或办公室跟着做，只需点击 Grafana Cloud UI 右上角的 pulsar 图标打开助手，然后输入下面给出的示例 prompt。

## 学习可观测性概念

有时你会遇到不熟悉的概念或技术——尤其是那些多字母缩写。这会拖慢你的节奏，因为你得不断去开你惯用的搜索引擎或外部聊天 agent 来了解详情。

嗯，如果你对可观测性的接触有限，也会遇到同样的情况。但有了 Grafana Assistant，你就能获得那种你习惯去别处搜索的帮助，**而且完全不用离开 Grafana Cloud**——不需要切换上下文！

还有一个额外好处：答案会针对你的可观测性 stack 定制。比如，如果你问 uptime，而你有 HTTP 服务器向 Grafana 提供日志与 metrics，Grafana Assistant 会智能地判断你在指什么。

试试这些示例问题，自己感受一下：

- 什么是聚合指标（aggregated metric）？
- SLO 是什么的缩写？
- 多少条指标才算太多？

![某人向 Assistant 询问基础可观测性概念的短视频](https://a-us.storyblok.com/f/1022730/1080x1080/de44947ac6/observability-concepts.gif)

## 对比不同平台的概念

也许你已经精通可观测性，但对 Grafana 不太熟悉。从其他平台迁移过来时，有些概念可能不完全对得上。也有可能 Grafana 处理某些问题的方式与你之前的工具不同。

但别担心——Grafana Assistant 通常足够清楚这些概念并能做比较、解释差异，还能按需提供更多细节。需要时也不妨追问（文末会讲更多）。

试试这些示例问题，按需替换其中的大写文本：

- 在另一个可观测性 stack 里我用了 `OBSERVABILITY_FEATURE`，在 Grafana 里对应的是什么？
- Grafana 把 `OBSERVABILITY_FEATURE` 叫什么？
- 在 `OLD_OBSERVABILILTY_STACK` 里我以前能做 `COOL_THING`，在 Grafana 里怎么实现？

![某人让 Assistant 比较不同厂商术语的短视频](https://a-us.storyblok.com/f/1022730/1080x1080/5fa5beefdf/compare-vendors.gif)

## 获取关于你 stack 的上下文感知答案

掌握了基础概念之后，就该弄清你在 Grafana Cloud 里究竟能做什么了。但也许你还没准备好学所有东西。

许多新用户只是想先到处点点、熟悉一下环境。这种做法的问题在于**你不知道自己不知道什么**——当可选项那么多时，这会格外令人沮丧（也令人不堪重负）。

Grafana Assistant 就停在你 Grafana Cloud 工作内容旁的侧边栏里。更重要的是，**它能看到页面上的上下文**，所以回答都是针对你的 stack 的，往往还会用到你实际遥测信号中的真实例子。

试试这些示例问题：

- 我在这个页面上应该做什么？
- 能解释一下我在这里看到的数据吗？
- 哪里可以了解更多？

![某人让 Assistant 帮忙取日志的短视频](https://a-us.storyblok.com/f/1022730/1080x1080/542d1b9114/context-aware-tips.gif)

## 跟着定制化的交互式教程走

随着上手过程推进，你可能会好奇某个 UI 具体怎么用，或者如何用这些工具解决某个具体问题。Grafana Assistant 可以提供一份按你的请求定制、一步步的指南，**跳过无关步骤，只聚焦你最需要的部分**。

在你做改动的同时，可以保持对话继续。要么继续深挖更多细节，要么顺手让它帮你处理相关的事情。助手会适应你最高效的工作方式。

试试这些示例问题：

- 我怎么为这条指标添加告警？
- 在 Grafana Cloud IRM 里新增一个值班表（on-call schedule）需要做什么？
- 声明一次测试事件需要走哪些步骤？

![某人向 Assistant 询问如何在 Grafana Cloud IRM 中配置值班表的短视频](https://a-us.storyblok.com/f/1022730/1080x1080/188589f9c5/interactive-tutorials.gif)

> 注意：如果你还没开始用 Grafana Assistant，它也能帮你完成这件事。第一次打开聊天 agent 时，它会引导你走一遍 Grafana Assistant 的专用教程。

## 询问最佳实践

到这里，你已经准备好优化自己的用法了，但不太确定具体该改什么。好在 Grafana Assistant 里装满了关于这个平台的知识，正好能帮你做到这一点。

其中一部分信息是通过我们发给 LLM 的 prompt 与工具内置的。另一部分知识来自对 Grafana 文档与博客文章的访问——**这些在 AI 的评估中享有特殊权重**，会帮你导向最优解。由于文档是实时拉取的，你可以确信总能拿到我们产品的最新信息。

试试这些示例问题：

- 要确保 Kafka 正常运行，我应该监控哪些东西？
- CPU 使用率到什么水平该告警？
- 我应该给 stack 里所有东西都加插桩，还是只给重要的加？

![某人向 Assistant 询问监控 Kafka 最佳实践的短视频](https://a-us.storyblok.com/f/1022730/1080x1080/bafc3ae041/best-practices.gif)

### 记住：这是一场对话

Grafana Assistant 总会尝试回答你的问题，但它掌握的上下文越多越好。

它犯错时就纠正它，它显得困惑时就多给些上下文，也别害怕把它引向你想要的那类答案。就此而言，这就像与同事合作：你提供的上下文越多，整体协作效果就越好。

**额外提示：** 保持礼貌。看起来当语言在情感上偏正面时，AI 会产出更好的结果。至于为什么会这样，我们就留给读者当作练习了。

## 你和 Grafana Assistant 都会不断变好

可观测性是多样的：不同公司有不同的 stack，解决不同的问题。在 Grafana Labs，我们服务各种行业的大中小企业，这也意味着可观测性问题差异巨大。

不过，我们不想做一个只迎合狭窄场景的助手特性。相反，我们希望 Grafana Assistant 能帮助任何人——不管其可观测性成熟度如何——把事情运行得顺畅一点点。

启用 Grafana Assistant 很简单：点击 UI 右上角的 Grafana Assistant 图标，或点击左侧主导航中对应的菜单项。

使用 Grafana Assistant 的过程中，你也会逐渐体会到与 LLM 交互的细微之处。**prompt 与上下文对 LLM 来说就是一切**，所以有些做法效果更好。当你用助手解决真实问题时，你与它的交互方式也会演进。所以，如果最初几次尝试没得到你想要的结果，别气馁。

我们正在大力投入持续开发 Grafana Assistant，所以你应该能按周看到行为上的改进。你的反馈能帮我们做到这一点，所以请使用点赞/点踩图标，如果可能的话，留一条有意义的评论说明发生了什么、以及你期待的是什么。

那就从今天开始用 Grafana Assistant，升级你的可观测性体验吧！如果你想了解更多关于 Grafana Assistant 以及我们整套 AI 工具的信息，请报名参加伦敦的 [ObservabilityCON 2025](https://grafana.com/events/observabilitycon/?pg=ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant&plcmt=in-text)，或你附近的一场 [ObservabilityCON on the Road](https://grafana.com/events/observabilitycon-on-the-road/?pg=ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant&plcmt=in-text)，获取更多 AI 驱动的可观测性发布。

想了解更多 Grafana Cloud AI 的信息（包括关于 Assistant 及其他 AI 能力的常见问题），请查看我们的 [AI observability](https://grafana.com/products/cloud/ai-observability?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 页面。

---

下图把本文提到的五类上手场景与 Assistant 依赖的能力对应起来：

```
  新用户的上手路径                       Assistant 用到的能力
  ─────────────────                     ────────────────────────────

  ① 不懂概念（SLO? 聚合指标?）  ───────▶ 通用知识 + 指向文档
     例：What is an aggregated metric?

  ② 从别家迁来，术语对不上      ───────▶ 跨平台概念映射
     例：我原来的 OBSERVABILITY_FEATURE
          在 Grafana 叫什么?

  ③ 打开一个页面，不知道干啥    ───────▶ ★ 读取当前页面上下文
     例：What am I supposed to do           + 你的真实遥测数据
          on this page?

  ④ 想按自己情况一步步做        ───────▶ 生成定制化交互教程
     例：怎么在 IRM 里加值班表?             （跳过无关步骤）

  ⑤ 想知道怎么做才对            ───────▶ 内置最佳实践
     例：CPU 到多少该告警?                  + 实时拉取官方文档/博客
                                            （文档享有更高权重）

              ┌────────────────────────────────┐
              │  Grafana Assistant（侧边栏）    │
              │  入口：右上角 pulsar 图标       │
              │  或左侧主导航菜单项             │
              └────────────────────────────────┘
```

> 💡 **译注**：**第 ③ 项"Assistant 能看见你在哪个页面"是这一代产品与普通聊天窗口的关键差别**。你在 ChatGPT 里问"What am I supposed to do on this page?"，它只能反问你是什么页面；而集成在 Grafana 里的 Assistant 拿到了当前 dashboard、当前查询、当前时间范围，甚至当前用户有权看到的真实遥测数据。这带来的实际差异是：**答案从"Grafana 上一般怎么用"变成"你这个面板上的这条曲线在说什么"**。代价是隐私与权限边界变复杂了——助手能看的东西必须与你本人能看的东西严格一致，这也是为什么这类产品通常只读、且要在自己的租户内做推理。

> 💡 **译注**：**"文档与博客在 AI 的评估中享有特殊权重"（carry special weight in the AI's estimations）这句话值得留意**。它说的是 RAG（检索增强生成）里的一层排序设计：从多个来源检索到内容后，官方文档和博客的片段会被优先放进上下文，官方博客与文档的优先级高于社区论坛、旧版本文档等来源。这解决了 LLM 回答产品问题时最常见的失败模式——**用两年前的写法教你今天的配置**。而"文档实时拉取"这一点意味着当版本发布改了 UI 路径时，助手能跟上，不需要重训模型。这也提示了一个对使用者有用的推论：**问 Grafana 相关问题时，如果答案里没带文档链接，可信度就要打折**。

> 💡 **译注**：**"保持礼貌，AI 在语言情感偏正面时结果更好"——这个"额外提示"听起来像玩笑，但它有具体成因**。在训练数据里，"请帮我…可以吗"这类礼貌请求往往出现在更详细、更有上下文的高质量问答中，而粗鲁的短句更多出现在低质量或对抗性对话里。所以礼貌实际上是在**隐式地引导模型走向那个分布**。对工程实践的含义是：与其纠结语气，不如把同样的精力花在**给出结构化上下文**上——贴上报错原文、说明你已试过什么、指出相关的时间范围和 service 名。这比"请"和"谢谢"有用得多。

> 💡 **译注**：**注意本文标题里的"onboarding"与"public preview"这两个定位**。它不是在讲"AI 能替你排障"，而是在讲**降低新用户的学习成本**——这是一个组织层面的问题，而不是技术问题。文章开头说得很直白："让整个团队上手这个复杂平台往往并不轻松——这会拖慢采用速度，也让组织无法立刻获得价值。"对采购决策者来说，这句话的意思是：**工具的年度许可成本只是总成本的一部分，剩下的大部分是"多少人花多少周才用得起来"**。如果 AI 助手能把这段曲线压平，它省下的钱可能比它自己的成本高得多。这也是为什么这一批文章里 Grafana 把 Assistant、Investigation、MCP 一起推——它们都在攻同一个问题：**可观测性平台的能力已经过剩，瓶颈在"人会不会用"**。

> 💡 **译注**：**最后关于反馈机制的那段（点赞/点踩 + 留评论）不是客套话，而是产品当前阶段的真实状态**。"我们正在大力投入，你应该能按周看到改进"——这句话同时承认了两件事：一是功能还在早期（会出错），二是他们在用它收集训练/评测数据。对使用者来说有个实用建议：**当你遇到 Assistant 答错时，留一条具体的评论（比如"我问的是 X，你答成了 Y，我的环境是 Z"），这类反馈的边际价值远高于点赞**，因为它能直接构成一个回归测试用例。而对于在公开 preview 阶段就想用它做生产决策的团队，建议仍是那句：**读数据可以放心，下判断要复核，动配置要双人确认**。

---

## 总结

**关键结论**

- 在 OLD_OBSERVABILILTY_STACK 里我以前能做 COOL_THING，在 Grafana 里怎么实现？
- 在 Grafana Cloud IRM 里新增一个值班表（on-call schedule）需要做什么？
- Grafana 把一整套强大的可观测性能力放在你指尖，但让整个团队上手这个复杂平台往往并不轻松——这会拖慢采用速度，也让组织无法立刻获得价值

**行文脉络**

- 学习可观测性概念
- 对比不同平台的概念
- 获取关于你 stack 的上下文感知答案
- 跟着定制化的交互式教程走
- 询问最佳实践
- 你和 Grafana Assistant 都会不断变好

*（本段由正文结构与核心要点自动整理。）*
