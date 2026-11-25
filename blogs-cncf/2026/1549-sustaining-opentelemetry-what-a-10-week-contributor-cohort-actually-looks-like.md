# 维系 OpenTelemetry：一个为期 10 周的贡献者 cohort 到底长什么样

> 原文标题：Sustaining OpenTelemetry: What a 10-week contributor cohort actually looks like
> 原文链接：https://www.cncf.io/blog/2026/07/23/sustaining-opentelemetry-what-a-10-week-contributor-cohort-actually-looks-like/
> 发布日期：2026-07-23
> 原文作者：Alyssa Wright（Bloomberg 开源项目办公室）

---

## 核心要点

- 2026 年 4 月起，CNCF、OpenTelemetry 项目与 Bloomberg 开源项目办公室合办了为期 **10 周**的贡献者带教 cohort，**48 名** Bloomberg 工程师参与，其中多数此前从未给开源项目贡献过代码。
- 10 周产出：提交 **118 个 PR**，其中 **70 个被合并**，覆盖 **11 个仓库**（Collector、Python/Go/Erlang/Rust SDK、opentelemetry.io、OTel Demo、插桩库、Ecosystem Explorer 等），并记录了 **842 小时**志愿服务时间。
- 同一时期 OpenTelemetry 达到 CNCF **毕业（Graduated）**状态，与 Kubernetes 并列。
- 单个贡献者的杠杆可以很大：Florian Bourgey 用 23 个全部合并的 PR 完成 OTel Demo 全项目的遥测属性重命名，10 周内成为该项目**第 2 高产**贡献者。
- 最高频的阻塞不是动机，而是**找活**：最有效的手段是维护一份「大小合适、可认领」的 issue 清单，并由 mentor 实时帮参与者界定范围。
- cohort 后问卷：**94%** 表示对开源的信心高于参与前，**88%** 计划继续贡献。

## 导读

这是一篇项目复盘，回答的是「企业想回馈开源，除了发钱和喊口号，还能怎么做」。作者给出的答案是结构：不是 hackathon、不是 grant、也不是一句「来给我们的项目做贡献」，而是每周固定节奏、真实的上手路径、以及全程在场的导师。文章用具体数字（118 个 PR / 70 个合并 / 11 个仓库 / 842 小时）说明产出，用两位维护者的原话点出「先表达意图再写代码」「review 比提交更重要」这两条经验，最后落到一个可复制的双轨模型：外部维护者出项目专长，企业内部 shepherd 出运营与关怀。对想搭建开源贡献通道的团队，这篇提供的是可照抄的骨架。

---

*本文是此前那篇[《维系 OpenTelemetry：从依赖管理走向 stewardship》](https://www.cncf.io/blog/2026/03/31/sustaining-opentelemetry-moving-from-dependency-management-to-stewardship/)的后续。*

2026 年 4 月，[Cloud Native Computing Foundation（CNCF）](https://www.cncf.io/)、[OpenTelemetry](https://opentelemetry.io/)（OTel）项目与 Bloomberg 开源项目办公室一起，办了一期为期 10 周的带教 cohort。我们把它称为一条「结构化的贡献者流水线」。当时我们并不确定能学到什么。

现在 cohort 已经结束，我们拿到了结果——值得分享。

### 实际发生了什么

**48 名** Bloomberg 工程师参与了这项计划。多数人此前从未给开源项目贡献过，也有些人带着很深的 OTel 经验进来。以下是 cohort 在 10 周里为项目带来的贡献：

- 向 [OpenTelemetry 项目](https://github.com/open-telemetry)提交了 **118 个 pull request（PR）**。
- 其中 **70 个被合并**——被全球维护者社区接受进了主干代码库。
- 贡献横跨 **11 个仓库**：[Collector](https://github.com/open-telemetry/opentelemetry-collector)、[Python SDK](https://github.com/open-telemetry/opentelemetry-python)、[Go SDK](https://github.com/open-telemetry/opentelemetry-go)、[Erlang SDK](https://github.com/open-telemetry/opentelemetry-erlang)、[Rust SDK](https://github.com/open-telemetry/opentelemetry-rust)、[opentelemetry.io](https://github.com/open-telemetry/opentelemetry.io)、[OTel Demo](https://github.com/open-telemetry/opentelemetry-demo)、各插桩库、[Ecosystem Explorer](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer) 等。
- 参与者共登记了 **842 个志愿小时**。

在同一时间段里，OpenTelemetry 项目也达成了自己的里程碑：[**在 CNCF 内正式毕业**](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)，与 Kubernetes 并列成为世界上最受信任的开源项目之一。

### 这些贡献具体长什么样

这些工作是有分量的。Bloomberg 的工程师花时间去找出并处理真正关键的维护工作——那种确实要紧的活。

Bloomberg 量子研究团队（隶属于公司 CTO 办公室）的 **Florian Bourgey** 系统性地推进了 [OTel Demo 仓库](https://github.com/open-telemetry/opentelemetry-demo)里的一次重命名工程，提交了 23 个 PR——全部被合并——统一了整个项目的遥测属性命名（见 [issue #3267](https://github.com/open-telemetry/opentelemetry-demo/issues/3267)）。到 10 周结束时，他已经是 OTel Demo 的第 2 高产贡献者。这正是那种高杠杆、高重复劳动的活儿，而开源项目维护者极少有余力去做。

Bloomberg 公共云可观测性工程团队的工程师 **Thomas Baldwin、Mikiyas Bokan 和 Larry Zebaze**，把他们工作中的真实问题带进了开源社区：OTel Collector 的静态密钥存储要求在凭据轮换时做完整重启。他们看到了解决这个问题并把方案回贡上游的机会，于是提交了[一个社区 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/48277)，并为 Collector 构建了一个多云凭据轮换扩展——覆盖 [AWS](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/48474)、[GCP](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/48477) 与 [Azure](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/48484)。他们的工作仍在项目维护者的 review 中，但会以有意义的方式延续到 cohort 之后，惠及更广的 OTel 用户群。

> 💡 **译注**：为什么「凭据轮换要重启 Collector」是个值得上游解决的问题？Collector 作为遥测管道的中间站，一旦重启就意味着这段时间内的数据和 pipeline 状态全部丢失，而云上凭据（IAM role、service account key）恰恰是短周期轮换的。把它做进 Collector 的 extension，等于把「运维侧的重启窗口」换成「进程内的热更新」，收益对所有部署 Collector 的团队都成立——这也是为什么作者强调这类工作「会活过 cohort」。

其他人则为 [Python 插桩](https://github.com/open-telemetry/opentelemetry-python-contrib/pull/4551)修 bug、改进 [opentelemetry.io](https://github.com/open-telemetry/opentelemetry.io/pull/9738) 的文档、补 [JavaScript](https://github.com/open-telemetry/opentelemetry-js/pull/6770) 与 [Python（FastAPI）](https://github.com/open-telemetry/opentelemetry-python/pull/5244) 的参考应用、做 [C++ 代码健康度修复](https://github.com/open-telemetry/opentelemetry-cpp/pull/4041)、[Go SDK 改进](https://github.com/open-telemetry/opentelemetry-go/pull/8273)，以及[能帮后续贡献者在多仓库 Python 环境里干活的工具](https://github.com/open-telemetry/opentelemetry-python-contrib/pull/4669)。

并非所有贡献都是代码。有几位参与者把志愿时间花在读规范文档、给 issue 分类、review 自己没写的 PR，以及提出那些把其他贡献者引到正确答案上的问题。

这些工作同样重要。

### 导师们观察到了什么

**OpenTelemetry 社区为这期 cohort 付出了非凡的慷慨**——来自全球的 7 位维护者每周都拿出自己的时间，回答问题、review 代码、把卡住的贡献者推过障碍。每周都有一场不同的深潜，帮志愿者理解 OTel 项目：语义约定与 [Weaver](https://github.com/open-telemetry/weaver)、OTel Demo、GenAI 可观测性、Collector 架构、从贡献者到维护者的路径等等。

[OpenTelemetry 治理委员会](https://github.com/open-telemetry/community/blob/main/community-members.md)成员 [Juraci Paixão Kröhling](https://github.com/jpkrohling)在最后一次 session 上回望这段经历：*“这是我在 CNCF 见过最成功的带教项目之一。”*

来自 Grafana Labs、主持我们 GenAI 可观测性 session 的 [Liudmila Molkova](https://github.com/lmolkova)，给了一条在整个 cohort 里反复被引用的建议：*“找一件能用到你实际工作里、同时也能帮到你本职的事情——否则它不可持续。”* 她还重新定义了贡献者该怎么看自己的影响力：*“Review 比提交更重要。如果你持续给出评论，我很乐意把你提为 Approver。”*

主持 OTel Collector 贡献深潜的 [Kemal Akkoyun](https://github.com/manohar-koukuntla)，给了贡献者一套让工作落地的实操框架：*“写代码之前先表达意图——开 issue、把问题讲清楚、先达成共识，再花时间做 PR。”* 对刚起步的人：*“从小处开始。一个聚焦、范围清晰、问题描述明确的 PR 比一个大 PR 推进得更快。小 PR 给你一次多巴胺，也帮你理解流程。”*

参加语义约定 session 的 [Martin Thwaites](https://github.com/martinjt)提醒参与者，贡献有很多形态：*“分享你的经验，而不只是观点——实践反馈是对这些标准最有价值的贡献。在会议上潜水也算贡献。”*

[Pierre Tessier](https://github.com/CodeBlanch) 紧密跟踪了 cohort 的每一个 PR，并庆祝每一位贡献者的成长——包括指出 Florian Bourgey 从第一个 PR 到成为 OTel Demo 第二大人力贡献者，只花了几周。

[Severin Neumann](https://github.com/svrnm) 用一句话为整个系列收尾，说给参与者和导师双方：*“能关的就关掉，能合的就合并——其余的，让对话继续。”*

这个观察是有分量的。CNCF 在数百个项目上运行各类计划。我们认为这期之所以奏效，在于它的结构：不是 hackathon，不是 grant，也不是一句「来给我们的项目做贡献」的行动号召——而是每周一次的节奏、一条真实的上手路径，以及愿意全程 10 周在场的资深引路人。

### 让它运转起来的内部团队

支撑 cohort 每周节奏的，是 Bloomberg 内部一个小型组织团队：他们设计结构、跟踪每一位参与者、一周接一周地把势头维持住。工程师 **Devpriya Dave** 担任团队负责人与导师——她主持分组讨论、与维护者协调，并在此过程中自己也为 opentelemetry.io 做了上游贡献。公司遥测基础设施工程团队的 **Yoga Ramalingam** 与 **Stephen Black** 把深厚的遥测基础设施经验带进每一场 session，帮参与者熟悉开发环境，并把 cohort 的所学接回 Bloomberg 自己对 OpenTelemetry 的使用。**Alyssa Wright** 设计了系列模型、负责参与者运营，并管理与 CNCF 及 OTel 维护者社区的伙伴关系。

他们一起创造了条件，让 48 位工程师得以成功——也让 7 位外部维护者感到自己的投入被支撑，从而愿意每周深入参与。

我们的开源可持续模型，缺了这一层就根本跑不起来。外部 mentor 提供项目专长；内部 shepherd 提供运营基础设施、对参与者的照顾，以及公司工程文化与它所依赖的开源社区之间的桥梁。在 Bloomberg，这套基础设施还包括开源项目办公室与公司慈善团队之间的紧密协作——建立在既有的志愿服务与公益捐赠体系之上，让开源贡献更容易被支持、被追踪、被认可。

正是这种协作，让 Bloomberg Sustaining Open Source 系列不只是一个贡献者 cohort。它把上游贡献的具体工作，接到了一个更广义的开源 stewardship 模型上：基金会伙伴关系、维护者带教、员工志愿服务，以及把开源贡献视为有意义的服务来认可的公益项目。

Bloomberg 是一家 open source first 的公司——向上游贡献不是额外负担，而是我们的构建方式。我们的做法只是给更多 Bloomberg 工程师一条有支撑的路径去做这件事。

### 我们学到了什么

有几件事超出了这次合作的预期：

**瓶颈是「找活」，不是动机。** 参与者反复告诉我们，他们想贡献，但不知道从哪里开始。我们做的最有效的一件事，是维护一份经过筛选的、大小合适且可认领的 issue 清单，并让 mentor 实时帮参与者界定范围、认领任务。

**维护工作是真正令人满足的。** 登记时间最多、提交 PR 最多的贡献者，做的常常是不起眼但有意义的活：重命名属性、迁移 feature gate、修 CI 工作流、改进文档。当贡献者理解了*为什么*这些工作重要，他们会热情地投入。

**跨公司协作会复利。** cohort 里有来自 Bloomberg 不同团队、此前从未合作过的工程师。其中几组形成了延续到 cohort 之后的工作组。有一个团队的分组讨论，后来变成了一个数月的工程项目。

**在 cohort 后的问卷中，94% 的受访者表示自己对开源的信心比开始前更强，88% 表示计划继续给开源做贡献。** 显然，这条流水线不会随 cohort 结束而停止。

### 这个模型对其他组织的启示

这个模型之所以有效，是因为它建立在伙伴关系之上：内部 shepherd 愿意为员工投入，开源项目维护者愿意为他们开门。两侧之间的信任，是让整个结构立得住的东西。

对公司而言，这很重要。开源的可持续性需要的不是依赖管理、赞助，或一句让员工「去贡献」的号召，而是一套可操作的运作模型。组织需要可重复的方式，把贡献者的兴趣与维护者的需求对接起来，并让这些工作可见、被支撑、能长期持续。

Sustaining Open Source 系列是这套模型的一种表达。它给员工一条结构化的上游贡献路径，给维护者一份对「他们常缺人手的工作」的集中支援，也给公司一条可重复的回馈方式，去支撑它们和其他人共同依赖的关键数字基础设施。

Bloomberg 开发了这套模型，目前已经办了四期——先是与 [pandas](https://pandas.pydata.org/)（与 NumFOCUS 和 NVIDIA 合作），现在是与 OpenTelemetry（与 CNCF 合作）。这个模式在不同项目类型、语言和贡献者画像上都成立。

如果你的组织正在探索「可持续的开源 stewardship 在实践中是什么样」——而不只是理论——我们欢迎这场对话。结果是真实的，模型是可重复的，而对我们所有人都最重要的那些开源项目，会因此更健康。

*我们将在今年 10 月于布拉格举行的 Open Source Summit Europe 上分享完整结果与经验。想交流或探讨合作，请联系 [Bloomberg 开源项目办公室](https://www.bloomberg.com/company/values/tech-at-bloomberg/open-source/)。*

---

*Bloomberg 开源项目办公室与各开源基金会及项目维护者社区合作，运营 Sustaining Open Source 系列。*

---

## 总结

- **产出可量化**：48 人、10 周、118 个 PR、70 个合并、11 个仓库、842 小时——这套数字比「我们办了带教」有说服力得多，也是这类项目能继续拿到预算的前提。
- **瓶颈在找活**：作者把最大发现放在「issue discovery 而非 motivation」上。对维护者来说，这是一条可操作的建议：把「good first issue」整理成带范围说明的清单，比写一篇「欢迎贡献」的公告有效。
- **维护工作值得做**：重命名属性、迁移 feature gate、修 CI 这类活不性感，但正是维护者没有带宽做的部分；让贡献者理解「为什么重要」是转化的关键。
- **双轨结构**：外部维护者提供项目专长，企业内部 shepherd 提供运营、关怀与文化翻译。缺任何一侧，cohort 都容易变成一次性活动。
- **持续性有数据支撑**：94% 信心提升、88% 计划继续贡献，说明带教的目标应是「留下继续贡献的人」，而不是「凑够 PR 数」。
- 一句话：开源可持续性是一个运营问题，答案是可重复的流程，而不是一次性的热情。
