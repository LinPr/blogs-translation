# 深入理解 Prometheus 一致性认证计划：它如何运作，为什么重要

> 原文标题：A look inside how the Prometheus Conformance Program works and why it’s important
> 原文链接：https://grafana.com/blog/a-look-inside-how-the-prometheus-conformance-program-works-and-why-its-important/
> 发布日期：2021-10-22

---

## 核心要点

- Prometheus Conformance Program 由 Prometheus 项目在 CNCF 协助下推出，用来回答一个此前只能靠「业内口碑」判断的问题：某个产品到底和 Prometheus 兼不兼容。
- 最终得分是各相关合规项**相乘**的结果：`Conformance % = Compliance % × Compliance % × …`，只有所有相关测试都达到 100% 才被认定为「Prometheus Compatible」。
- 测试分为四类：Metrics Exposers、Agents/Collectors、Prometheus Storage Backends、Full Prometheus Compatibility；只考核产品实际提供的接口，不提供的维度不参与打分。
- 兼容性认证每 **12 周**或每两个 minor release（取更长的那个）必须重新测一次，测试标准变化时产品可能会暂时失去标识。
- 认证结果列表与 CNCF 授予的统一标识会公开发布，供应商需签署协议承诺「善意测试」，不得作弊。
- 三个易混词被写进协议固定下来：Conformance（计划名）、Compliance（与具体规范的契合程度）、Compatibility（测试结束后给出的分数）。

## 导读

Prometheus 是云原生指标监控的事实标准，但「我们兼容 Prometheus」这句宣传语长期没有可验证的边界：远程写协议、exposition 格式、PromQL 语义、告警规则格式，各家支持到什么程度全靠用户自己踩坑。这篇文章由 Prometheus 团队成员撰写，讲的是一致性认证计划怎么把这件事变成可测试、可公示、可撤销的机制。读完你会清楚四类测试的划分逻辑、为什么总分要相乘而不是相加、12 周重测的节奏在防什么，以及「Prometheus Compatible」这个标识对采购决策意味着什么。

---

*说明：这篇博客是我以 Prometheus 项目成员的身份写的。*

Prometheus 是云原生指标监控的行业标准，安装量达数十万套、用户数以百万计、市场价值以十亿美元计。

作为 Prometheus 团队的一员，我看到这个项目成了自身成功的受害者。大多数人可能都在用 Prometheus，但并非每个人都遵循同一套运维标准。这些年来，我们反复看到：项目与厂商之间其实存在大量非正式的信息，关于谁真正兼容 Prometheus、谁可能并不兼容，但大家都很不愿意公开争执。结果是用户群体陷入混乱——搞不清谁真正在按 Prometheus 的方式做事，谁只是口头声称如此。

为了帮最终用户更好地判断哪些工具与 Prometheus 兼容，Prometheus 项目[在 CNCF 的协助下](https://grafana.com/blog/2021/07/28/grafana-labs-joins-the-cncf-governing-board-as-a-platinum-member-of-the-open-source-foundation/?pg=a-look-inside-how-the-prometheus-conformance-program-works-and-why-its-important&plcmt=in-text)开发了 [Prometheus Conformance Program](https://github.com/cncf/prometheus-conformance)——一套判定某个产品与 Prometheus 互操作性的测试，开发者可以自己在产品上跑，也可以由 Prometheus 维护者协助执行。今后，Prometheus 项目会持续发布并维护[一份兼容产品与服务的清单](https://prometheus.io/blog/2021/10/14/prometheus-conformance-results/)，CNCF 也会授出一个统一的标识，供项目与厂商展示自己的兼容状态。

作为 Prometheus 维护者，我们的意图是帮用户有把握地选择对 Prometheus 友好的方案，同时引导社区在创新和更新产品时采纳 Prometheus 的协议。以下是我在 [KubeCon + CloudNativeCon North America 2021](https://grafana.com/blog/2021/10/11/kubecon--cloudnativecon-na-2021-preview-attend-our-sessions-on-prometheus-jaeger-and-more/?pg=a-look-inside-how-the-prometheus-conformance-program-works-and-why-its-important&plcmt=in-text) 上关于该计划的演讲摘要。

## Prometheus Conformance Program 如何运作

任何人都可以运行 Prometheus 的[一致性测试](https://github.com/prometheus/compliance)。

最终得分由所有与你相关的合规得分**相乘**得出。只有当所有相关合规测试都达到 100%，软件才会被认定为「Prometheus Compatible」。

> Conformance % = Compliance % multiplied with each other

下图示意一次认证的完整流程：

{{< figure src="/images/posts/grafana/773-a-look-inside-how-the-prometheus-conformance-program-works-and-why-its-important/01-conformance-flow.svg"
    caption="认证流程：先确定产品属于哪一（几）个类别，再跑该类别的全部合规测试，各项得分相乘得到总分，100% 才可签署协议并获得兼容标识。" >}}

目前，软件和服务被归入以下[类别](https://docs.google.com/document/d/1VGMme9RgpclqF4CF2woNmgFqq0J7nqHn-l72uNmAxhA/edit#heading=h.cq2dxdkk21gv)：

- Metrics Exposers
- Agents/Collectors
- Prometheus Storage Backends
- Full Prometheus Compatibility

你的兼容性得分只基于你的产品所提供的 Prometheus 接口。举例来说，如果你的产品不提供存储或查询能力，那么要求你也通过告警生成的测试就是不公平的。

CNCF 借助商标法授权使用 Prometheus Conformance Program 标识，参与者可以展示该标识，说明自己已经过测试并获准通过。相关方需签署一份合同，确保其进行了善意的测试（即没有作弊），并同意使用条款。

这份协议还专门写清了 Prometheus Conformance Program 中三个常用术语的定义，以便形成统一的术语理解。（这也能防止未来有人对术语做出「聪明」的解释。）

- **Conformance**：计划本身的名称
- **Compliance**：衡量软件或服务与具体 Prometheus 规范及接口契合程度的指标
- **Compatibility**：测试结束时给出的分数

作为最终用户，有一个短语含义不容争辩：「Prometheus Compatible」。这是用户今后在选型时可以直接寻找的一项区别标识。

> 💡 **译注**：为什么总分要设计成「相乘」而不是「加权平均」？因为可观测性组件之间的兼容性是**串联**关系，不是并联。一个远程存储后端如果 exposition 格式对了但 remote write 协议实现有偏差，用户的数据就会静默丢点；加权平均会让这类致命项被其他高分项掩盖。相乘的数学性质是：任何一项为 0，总分为 0；每一项都必须接近完美，总分才可能接近 1。这也是「100% 才算 Compatible」这条规则的自然结果——它把「基本兼容」这种模糊地带直接排除了。

## 为什么 Prometheus Conformance Program 很重要

Prometheus Compatible 状态的初始续期节奏相当激进：兼容性必须每 12 周重新测试一次，或者在经历两个 minor release 之后重测，以两者中时间更长者为准。因此，随着测试组件或要求的变化，有些项目甚至可能失去兼容标识——这意味着它们必须重新实现、补充实现或修复某些东西，才能保住或重新拿回这个区别标识。

不过，这个短周期是有意为之的。它的目的是激励足够多的人互相监督、共同推动整个 Prometheus 生态向前。

更不用说，对个人、对企业、对管理者而言，提升自身的 Prometheus 兼容性、并让所合作的供应商对其兼容状态保持诚实，都存在直接的经济激励。因为 Prometheus 已被公认为行业标准，开发者在投资新技术时不希望遇到意外，而企业在规模扩张时，也希望确信自己的监控方案能承接不断增长的负载。

通过推行一套公平、透明的通用测试模型，Prometheus 团队希望演化出更全面的测试套件，覆盖更多潜在故障与不兼容情形，同时强化 Prometheus 社区的运维标准。

## 我们能帮上什么忙

如果你需要帮忙说服你的管理者支持这个计划，[来找 Prometheus 维护者聊聊](https://prometheus.io/community/)！我们完全能给出充分的理由说明你为什么要做这件事。我们也能帮你搞定测试套件、帮你写设计文档，什么都能帮。我们把 Prometheus Conformance Program 的结构设计得尽可能公开。

来看看[我们的设计文档](https://prometheus.io/docs/introduction/design-doc/)——你可以在里面贡献任何内容，所有人都可以给反馈，不管你是厂商、Prometheus 团队成员，还是完全来自外部。我们希望由社区来塑造这项工作，打造一套公平、透明、一致的测试方法，确保 Prometheus 监控领域里不同项目与厂商之间的互操作性。

---

## 总结

- 这个计划解决的是「兼容性声明无法验证」的市场失灵：把口碑判断变成可重复执行、结果公开的测试。
- 总分相乘意味着没有「部分兼容」的中间态：只要有一项相关测试没到 100%，就拿不到标识。这对用户是明确信号，对厂商是硬约束。
- 只考核产品实际提供的接口，是这套方案能被广泛采纳的关键——存储后端不会被要求通过告警生成的测试。
- 12 周 / 两个 minor release 的重测周期是这套机制的灵魂：认证不是一次性荣誉，而是持续义务，标准收紧时标识可以被收回。
- 术语被写进合同是为了防「文字游戏」：Conformance 是计划，Compliance 是过程契合度，Compatibility 是结果分数，三者不能混用。
- 适用边界要说清楚：这套测试验证的是与 Prometheus 接口的互操作性，不衡量性能、稳定性或运维成熟度——拿到标识不等于「这个产品更好」。
