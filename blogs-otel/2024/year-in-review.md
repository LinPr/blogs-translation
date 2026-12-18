# OpenTelemetry.io 2024 年度回顾

> 原文标题：OpenTelemetry.io 2024 review
> 原文链接：<https://opentelemetry.io/blog/2024/year-in-review/>
> 发布日期：2024-12（文中未明确完整日期）

---

## 核心要点

- 唯一下降的是变更文件数，从 1,864 降至 1,624（-13%）
- Commits 增长 33%，从 1,011 增至 1,340
- Contributors 增长 15%，从 92 增至 106
- 3,824 个合并 pull request（3,982 个 commits）
- [opentelemetrybot][] 以 511 个 commits（+27K、-10K）排名第四活跃贡献者。机器人加油！

## 导读

2024 年接近尾声，我们回顾这一年，分享来自 [SIG Communications][Comms meetings] 的一些洞察与成绩——这个团队负责本网站、博客和文档的运营。（全文分 4 个小节展开。）

---

## 2024 关键成就

在我们让 OpenTelemetry 文档对全球社区更易用、更友好、更有影响力的努力中，有几项关键成果尤为突出。

### 多语言文档 <i class="fa-solid fa-language"></i> {#multilingual-documentation}

今年的一大成就是实现了多语言支持——我们上线了[本地化文档](https://opentelemetry.io/blog/2024/docs-localized/)。得益于各本地化团队的努力，超过 120 个页面被从英文翻译为其他语言。可用的翻译包括：

- [中文](https://opentelemetry.io/zh/)
- [法语](https://opentelemetry.io/fr/)
- [日语](https://opentelemetry.io/ja/)
- [葡萄牙语](https://opentelemetry.io/pt/)
- [西班牙语](https://opentelemetry.io/es/)

衷心感谢每一位为这一倡议做出贡献的人。这些翻译让 OpenTelemetry 更易获得，提升了全球受众的用户体验。

### 信息架构（IA）改进 <i class="fa-solid fa-sitemap"></i> {#ia-improvements}

为了**改善阅读体验**、让 OpenTelemetry **文档更直观、更易获得**，今年我们对信息架构（Information Architecture，IA）做了重要更新。这些改动源于更好地组织内容、澄清关键章节用途、为终端用户和开发者提供更有结构、更友好的体验的需要。

> 💡 **译注**：下面这几处改名不是文字游戏。在 OTel 语境里 `Instrumentation` 一词同时指你写代码调用的 API/SDK 和 agent 这类零代码注入工具，同名直接导致读者照着文档配错依赖；拆成 `Language APIs & SDKs` 与 `Zero-code Instrumentation` 两章，是把「你要写代码」还是「你一行都不用改」这个最关键的决策点摆到导航上。文档结构本身就是采用成本的一部分，所以一个章节名也值得走 RFC 讨论。

关键 IA 更新包括：

- 把 `Instrumentation` 章节更名为 [Language APIs & SDKs](https://opentelemetry.io/docs/languages/)，以更好反映其用途、为用户设更清晰的预期。
- 把 `Automatic Instrumentation` 移入新的 [Zero-code Instrumentation](https://opentelemetry.io/docs/zero-code/) 章节，更清晰地区分插桩 API & SDK 与 Java agent 这类用于注入遥测数据的工具。
- 在这些更新之后，Java SIG [提出][proposed]并[重组了他们的文档][java-reorg]，对内容结构和清晰度做了大量改进。这项工作主要体现在以下 PR：
  - [Refactor Java SDK and configuration #4966][#4966]
  - [Refactor Java instrumentation #5276][#5276]
  - [Move performance to Java agent, merge Javadoc into API page #5590][#5590]

  <!-- prettier-ignore -->
  感谢 [Jack Berg][] 和 [Java SIG][] 在改进语言 SIG 文档方面做出的表率！
  {.mt-3}

明年，我们计划重新设计向初学者介绍 OpenTelemetry 的方式，确保更顺滑、更易上下的学习体验。如果你热心于让 OpenTelemetry 更易懂、更易用，欢迎你的贡献——[加入我们][#2427] 共同推进。

[#2427]: https://github.com/open-telemetry/community/pull/2427
[#4966]: https://github.com/open-telemetry/opentelemetry.io/pull/4966
[#5276]: https://github.com/open-telemetry/opentelemetry.io/pull/5276
[#5590]: https://github.com/open-telemetry/opentelemetry.io/pull/5590
[Jack Berg]: https://github.com/jack-berg
[Java SIG]:
  https://docs.google.com/document/d/1D7ZD93LxSWexHeztHohRp5yeoTzsi9Dj1HRm7Tad-hM
[proposed]: https://github.com/open-telemetry/opentelemetry.io/discussions/4853
[java-reorg]:
  https://github.com/open-telemetry/opentelemetry.io/pulls?q=is%3Apr+java+is%3Aclosed+label%3Asig%3Ajava+merged%3A2024-01-01..2024-12-31+author%3Ajack-berg

## 年度数字 <i class="fa-solid fa-chart-pie"></i> {#year-in-numbers}

### 贡献

[2022 年 12 月][December 2022] 起，我们开始对网站做[月度发布][monthly releases]，以便定期总结活动、突出重要贡献。这些发布让我们能跟踪进展并做长期比较。

例如，对比 [2022 年 12 月至 2023 年 11 月][December 2022 to November 2023] 与 [2023 年 12 月至 2024 年 11 月][December 2023 to November 2024] 两段时期，我们观察到贡献呈上升趋势：

- **Commits** 增长 33%，从 1,011 增至 1,340
- **Contributors** 增长 15%，从 92 增至 106
- 唯一下降的是**变更文件数**，从 1,864 降至 1,624（-13%）

自仓库于 2019 年 4 月创建以来，社区取得了惊人的增长：

- 3,824 个合并 pull request（3,982 个 commits）
- 768 位贡献者

感谢每一位贡献者帮助建设和改进 OpenTelemetry 网站。你的每一份努力都有意义！

[December 2022]:
  https://github.com/open-telemetry/opentelemetry.io/releases/tag/2022.12
[December 2022 to November 2023]:
  https://github.com/open-telemetry/opentelemetry.io/compare/2022.12...2023.11
[December 2023 to November 2024]:
  https://github.com/open-telemetry/opentelemetry.io/compare/2023.12...2024.11
[monthly releases]: https://github.com/open-telemetry/opentelemetry.io/releases

### 哪些页面最受欢迎？

根据我们公开的[分析][analytics]数据，今年 [opentelemetry.io](/) 共被浏览 **1200 万**次，访问会话 400 万。相比去年的近 1000 万次浏览、300 万会话，**增长了 16%**。

最受欢迎的页面和文档章节是：

| 页面/章节                  | 浏览量 | 占比 [^1] |
| -------------------------- | ----: | ------: |
| [What is OpenTelemetry?][] |  290K |    2.4% |
| [Collector][]              |  1.3M |   10.5% |
| [Concepts][]               |  1.2M |    9.8% |
| [Demo][]                   |  829K |    6.7% |
| [Ecosystem][]              |  500K |    4.0% |

[analytics]: https://lookerstudio.google.com/s/tSTKxK1ECeU
[Collector]: /docs/collector
[Concepts]: /docs/what-is-opentelemetry/
[Demo]: /docs/demo/
[Ecosystem]: /ecosystem/
[What is OpenTelemetry?]: /docs/what-is-opentelemetry/

[^1]: 占站点总 1200 万浏览量的百分比。

### 趣味小知识 <i class="fa-solid fa-lightbulb"></i> {#trivia}

你知道吗：

- 英文站页面中“OpenTelemetry”出现 7.3K 次，是仅次于“the”和“to”的第三高频词。“collector”一词出现 3.2K 次，排第 11！
- [Collector 落地页][Collector landing page] 自创建以来是被修改最多的文件，共 91 次改动。
- [opentelemetrybot][] 以 511 个 commits（+27K、-10K）排名第四活跃贡献者。机器人加油！
- 今年——也是史上——评论最多的 PR 纪录保持者是：
  - [Generative AI updates blog post (#5575)][#5575]，150 条评论！

  <!-- prettier-ignore -->
  紧随其后的是：
  {.mt-3}
  - [Portuguese translation of Go instrumentation][#5380]，146 条评论

[#5380]: https://github.com/open-telemetry/opentelemetry.io/pull/5380
[#5575]: https://github.com/open-telemetry/opentelemetry.io/pull/5575
[Collector landing page]: /docs/collector/
[opentelemetrybot]: https://github.com/opentelemetrybot

## 棒极了社区 <i class="fa-regular fa-heart"></i> {#amazing-community}

我们共提交了 [1.3K 个 PR][1.3K PRs]，并给出了同样可观的评审数量，确保内容准确、有价值、与文档目标一致、易于阅读理解。

除 PR 外，贡献者创建了近 [500 个 issue][500 issues]，并参与了许多 [讨论][discussions]，报告 bug、提出改进、推动协作。每一项都体现了社区对维持 OpenTelemetry 文档质量的投入。

我们有幸拥有许多承担责任的贡献者，包括：

- 来自其他 SIG 的 **approver 和 maintainer**，共同负责部分文档
- 负责各语言翻译的**本地化团队**
- **OpenTelemetry 社区**，他们的贡献让一切大不同——每一次随手编辑和错别字修正都算数！
- **SIG Communications 团队成员**，为他们的贡献以及统筹这一切！

感谢每一位今年为 OpenTelemetry 文档贡献时间和专长的人！

[500 issues]:
  https://github.com/open-telemetry/opentelemetry.io/issues?q=is%3Aissue+created%3A2024-01-01..2024-12-31
[1.3K PRs]:
  https://github.com/open-telemetry/opentelemetry.io/pulls?q=is%3Apr+is%3Amerged+merged%3A2024-01-01..2024-12-31

## 2025 年加入我们

衷心感谢大家让 2024 成为成功的一年！期待 2025 年继续协作。

无论你是终端用户、贡献者，还是单纯热爱 OpenTelemetry，我们都欢迎你的参与。你可以通过提 [issue][issues]、参与 [讨论][discussions] 或 [提交 PR][submitting PRs] 来[参与][get involved]。

你也可以在这里加入我们：

- 在 [CNCF Slack](https://slack.cncf.io/) 的任意一个 `#otel` 前缀频道。
- 参加 [Comms meetings][Comms meetings]，每两周一次，太平洋时间周一上午 10:00。

让我们携手让 2025 年成为 [opentelemetry.io](/) 又一个精彩之年！

_本文也[发布于 CNCF 博客][appears on the CNCF blog]。_

[appears on the CNCF blog]: <https://www.cncf.io/blog/2024/12/20/opentelemetry-io-2024-review/>
[Comms meetings]:
  https://docs.google.com/document/d/1wW0jLldwXN8Nptq2xmgETGbGn9eWP8fitvD5njM-xZY
[discussions]: https://github.com/open-telemetry/opentelemetry.io/discussions
[get involved]: /docs/contributing/
[issues]: https://github.com/open-telemetry/opentelemetry.io/issues
[submitting PRs]: /docs/contributing/pull-requests/

---

## 总结

**关键结论**

- 唯一下降的是变更文件数，从 1,864 降至 1,624（-13%）
- Commits 增长 33%，从 1,011 增至 1,340
- Contributors 增长 15%，从 92 增至 106

**行文脉络**

- 2024 关键成就
- 年度数字 <i class="fa-solid fa-chart-pie"></i> {#year-in-numbers}
- 棒极了社区 <i class="fa-regular fa-heart"></i> {#amazing-community}
- 2025 年加入我们

*（本段由正文结构与核心要点自动整理。）*
