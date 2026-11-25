# OpenTelemetry.io 2024 年度回顾

> 原文标题：OpenTelemetry.io 2024 review
> 原文链接：https://www.cncf.io/blog/2024/12/20/opentelemetry-io-2024-review/
> 发布日期：2024-12-20
> 原文作者：Severin Neumann（Cisco）、Patrice Chalin（CNCF）、Tiffany Hrabusa（Grafana Labs）

---

## 核心要点

- 2024 年站点访问量达到 **1200 万**次、**400 万**会话，比 2023 年的近 1000 万次与 300 万会话增长 **16%**。
- 文档本地化落地：**120 多页**内容被翻译成中文、法文、日文、葡萄牙文、西班牙文 5 种语言。
- 提交量同比上升：**Commits** 从 1,011 增至 1,340（**+33%**），贡献者从 92 增至 106（**+15%**）；唯一下降的指标是变更文件数，从 1,864 降到 1,624（**-13%**）。
- 仓库自 2019 年 4 月创建以来累计 **3,824** 个合并 PR（3,982 commits）、**768** 位贡献者；2024 单年合并 **1.3K** 个 PR、新建近 **500** 个 issue。
- 信息架构（IA）做了三处关键改名：`Instrumentation` → **Language APIs & SDKs**，`Automatic Instrumentation` → **Zero-code Instrumentation**，Java SIG 随之重构了自己的文档。
- 流量最高的板块是 [Collector](https://opentelemetry.io/docs/collector)（**130 万**次浏览，占全站 **10.5%**），其次是 Concepts（120 万，9.8%）与 Demo（82.9 万，6.7%）。

## 导读

这是 SIG Communications 团队交出的年度账单：一年里 opentelemetry.io 被看了 1200 万次，贡献者与提交量都在涨，本地化文档从零铺到五种语言。比数字更值得注意的是信息架构的调整——`Instrumentation` 被拆成「Language APIs & SDKs」与「Zero-code Instrumentation」两块，因为读者长期分不清「我用的是 SDK 还是 Java agent」。文章最后给出了 2025 年的方向：重新设计面向初学者的入门路径。

---

2024 年接近尾声，我们回顾这一年，分享来自 [SIG Communications](https://docs.google.com/document/d/1wW0jLldwXN8Nptq2xmgETGbGn9eWP8fitvD5njM-xZY) 的一些洞察与成果——这个团队负责管理本站、博客与文档。

## 2024 年的关键成果

在让 OpenTelemetry 文档更易获取、更好用、对全球社区更有价值这件事上，有几项关键成果格外突出。

### 多语言文档

今年的一项重大成果是多语言支持的上线：[本地化文档](https://opentelemetry.io/blog/2024/docs-localized/)发布。得益于各本地化团队的努力，超过 120 页内容从英文翻译成了其他语言。目前已提供的翻译包括：

- [中文](https://opentelemetry.io/zh/)
- [法文](https://opentelemetry.io/fr/)
- [日文](https://opentelemetry.io/ja/)
- [葡萄牙文](https://opentelemetry.io/pt/)
- [西班牙文](https://opentelemetry.io/es/)

非常感谢所有为这项计划做出贡献的人。这些翻译让 OpenTelemetry 更易获取，也改善了全球读者的使用体验。

### 信息架构（IA）改进

为了**改善阅读体验**、让 OpenTelemetry **文档更直观、更易获取**，我们今年对信息架构（IA）做了重要更新。这些改动的动因是：需要更好地组织内容、澄清关键章节的用途，并为最终用户与开发者提供更结构化、更友好的体验。

关键的 IA 更新包括：

- 把 `Instrumentation` 章节改名为 [Language APIs & SDKs](https://opentelemetry.io/docs/languages/)，以更准确地反映其用途，并给用户更清晰的预期。
- 把 `Automatic Instrumentation` 移入新的 [Zero-code Instrumentation](https://opentelemetry.io/docs/zero-code/) 章节，从而更清楚地区分「插桩 API 与 SDK」和「用于注入遥测的工具（例如 Java agent）」。
- 在这些更新之后，Java SIG [提议](https://github.com/open-telemetry/opentelemetry.io/discussions/4853)并[重组了他们的文档](https://github.com/open-telemetry/opentelemetry.io/pulls?q=is%3Apr+java+is%3Aclosed+label%3Asig%3Ajava+merged%3A2024-01-01..2024-12-31+author%3Ajack-berg)，在内容结构与清晰度上带来了实质性改进。这项工作的主体体现在这些 PR 里：
  - [Refactor Java SDK and configuration #4966](https://github.com/open-telemetry/opentelemetry.io/pull/4966)
  - [Refactor Java instrumentation #5276](https://github.com/open-telemetry/opentelemetry.io/pull/5276)
  - [Move performance to Java agent, merge Javadoc into API page #5590](https://github.com/open-telemetry/opentelemetry.io/pull/5590)

感谢 [Jack Berg](https://github.com/jack-berg) 与 [Java SIG](https://docs.google.com/document/d/1D7ZD93LxSWexHeztHohRp5yeoTzsi9Dj1HRm7Tad-hM) 在改进语言 SIG 文档方面做出的表率。

> 💡 **译注**：为什么把 `Instrumentation` 拆成两块值得单独写进年终总结？因为 OTel 长期存在一个高频误解：用户以为「装上 Java agent 就等于用了 OTel 的 SDK」，或者反过来以为「在手写 SDK 就不能用 agent」。实际上前者是零代码注入、由 agent 在字节码层自动生成 span；后者是编程式插桩、用语言 SDK 的 API 显式创建 span。两者产出的是同一种 OTLP 数据，可以共存，但排障路径完全不同。章节改名不是文字游戏，而是把「你到底在调哪一层」这个问题在目录结构上先回答掉。

明年，我们计划重新设计 OpenTelemetry 面向初学者的介绍方式，确保学习曲线更平滑、更易上手。如果你热衷于让 OpenTelemetry 更易懂、更好用，我们非常欢迎你的贡献——[加入我们](https://github.com/open-telemetry/community/pull/2427)一起做这件事。

## 用数字看这一年

### 贡献

2022 年 12 月，我们开始对网站做[月度发布](https://github.com/open-telemetry/opentelemetry.io/releases)，以便定期总结活动、突出重要贡献。这些发布让我们能跟踪长期进展并做跨年对比。

举例来说，对比 [2022 年 12 月到 2023 年 11 月](https://github.com/open-telemetry/opentelemetry.io/compare/2022.12...2023.11) 与 [2023 年 12 月到 2024 年 11 月](https://github.com/open-telemetry/opentelemetry.io/compare/2023.12...2024.11) 这两个区间，我们看到贡献呈上升趋势：

- **Commits** 增长 33%，从 1,011 增至 1,340
- **贡献者**增长 15%，从 92 增至 106
- 唯一下降的指标是**变更文件数**，从 1,864 降到 1,624（13%）

自 2019 年 4 月仓库创建以来，社区经历了显著增长，累计：

- 3,824 个合并的 pull request（3,982 个 commit）
- 来自 768 位贡献者

感谢每一位帮助构建与改进 OpenTelemetry 网站的贡献者。你们的努力带来了真实的改变！

### 哪些页面最受欢迎？

根据我们公开的[分析数据](https://lookerstudio.google.com/s/tSTKxK1ECeU)，[opentelemetry.io](https://opentelemetry.io/) 今年被浏览了 **1200 万**次、覆盖 400 万次会话。相比去年近 1000 万次浏览与 300 多万次会话，这是 **16% 的增长**。

文档中最受欢迎的页面与章节是：

| 页面/章节 | 浏览量 | 占比 [1](https://opentelemetry.io/blog/2024/year-in-review/#fn:1) |
| --- | --- | --- |
| [What is OpenTelemetry?](https://opentelemetry.io/docs/what-is-opentelemetry/) | 290K | 2.4% |
| [Collector](https://opentelemetry.io/docs/collector) | 1.3M | 10.5% |
| [Concepts](https://opentelemetry.io/docs/what-is-opentelemetry/) | 1.2M | 9.8% |
| [Demo](https://opentelemetry.io/docs/demo/) | 829K | 6.7% |
| [Ecosystem](https://opentelemetry.io/ecosystem/) | 500K | 4.0% |

### 趣味冷知识

你知道吗：

- 「OpenTelemetry」在英文站点的页面里出现了 7.3K 次，是继「the」和「to」之后第三高频的词。而「collector」被用了 3.2K 次，排在第 11 位！
- [Collector 落地页](https://opentelemetry.io/docs/collector/)自创建以来是被更新最频繁的文件，共改动 91 次。
- 以 511 个 commit（新增 27K 行、删除 10K 行）计，[opentelemetrybot](https://github.com/opentelemetrybot) 是第四活跃的贡献者。机器人加油！
- 今年评论数最多的 PR——也是有史以来最多的——由以下这个保持：
  - [Generative AI updates blog post (#5575)](https://github.com/open-telemetry/opentelemetry.io/pull/5575)，150 条评论！紧随其后的是：
  - [Go 插桩文档的葡萄牙文翻译](https://github.com/open-telemetry/opentelemetry.io/pull/5380)，146 条评论

## 了不起的社区

凭借 [1.3K 个 PR](https://github.com/open-telemetry/opentelemetry.io/pulls?q=is%3Apr+is%3Amerged+merged%3A2024-01-01..2024-12-31)，我们同样贡献了数量可观的评审，以确保内容准确、有价值、符合文档目标，并且易读易懂。

除了 PR 之外，贡献者们还创建了近 [500 个 issue](https://github.com/open-telemetry/opentelemetry.io/issues?q=is%3Aissue+created%3A2024-01-01..2024-12-31)，并参与了大量[讨论](https://github.com/open-telemetry/opentelemetry.io/discussions)，报告缺陷、提出改进建议、推动协作。每一份努力都体现了社区对维护 OpenTelemetry 文档质量的投入。

我们很幸运有许多贡献者承担起责任，包括：

- 来自其他 SIG 的 **Approver 与 maintainer**，他们共同拥有部分文档
- **本地化团队**，负责监督各语言的翻译
- **OpenTelemetry 社区**，你们的贡献带来了一切改变——每一次顺手修改和错字修正都算数！
- **SIG Communications 团队成员**，感谢你们的贡献，也感谢你们把这一切组织起来！

感谢今年为 OpenTelemetry 文档投入时间与专业知识的每一位！

## 2025 年，一起加入

衷心感谢每一个人，让 2024 成为成功的一年！我们期待在 2025 年继续协作。

无论你是最终用户、贡献者，还是单纯对 OpenTelemetry 充满热情，我们都欢迎你的参与。你可以通过提交 [issue](https://github.com/open-telemetry/opentelemetry.io/issues)、参与[讨论](https://github.com/open-telemetry/opentelemetry.io/discussions)、或[提交 PR](https://opentelemetry.io/docs/contributing/pull-requests/) 来[参与进来](https://opentelemetry.io/docs/contributing/)。

你也可以在这些地方加入我们：

- 在 [CNCF Slack](https://slack.cncf.io/) 中任一以 `#otel` 为前缀的频道。
- 在每隔一周的周一太平洋时间上午 10:00 举行的 [Comms 会议](https://docs.google.com/document/d/1wW0jLldwXN8Nptq2xmgETGbGn9eWP8fitvD5njM-xZY)。

一起，我们可以让 2025 年成为 [opentelemetry.io](https://opentelemetry.io/) 又一个精彩的年份！

---

1. 占全站 1200 万浏览量的百分比。[↩︎](https://opentelemetry.io/blog/2024/year-in-review/#fnref:1)

---

## 总结

- **增长是真的，但结构值得读**：访问量 +16%、commits +33%、贡献者 +15%，唯独变更文件数 -13%——说明改动更集中、单项改动更大，而不是零散的小修小补。
- **本地化是今年最大的一次「用户面」扩张**：120 多页、5 种语言，直接把中文/日文/西文用户从「读英文原文」变成「读母语文档」。
- **IA 调整解决的是长期误解**：把「插桩 API 与 SDK」和「Zero-code Instrumentation（Java agent 等）」分开，读者才不会把手写 SDK 与 agent 注入混为一谈。
- **流量分布反映真实用法**：Collector 一页独占 10.5% 的浏览，远高于「What is OpenTelemetry?」的 2.4%，说明访客大多已经过了概念阶段、直接来查部署与配置。
- **对贡献者的启示**：文档站是高杠杆工作面——一个页面的措辞改动会被 1200 万次访问量放大；若想低门槛入门，错字修正与本地化翻译都是立刻可上手的入口。
