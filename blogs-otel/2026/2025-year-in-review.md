# OpenTelemetry.io 2025 年度回顾

> 原文标题：OpenTelemetry.io 2025 review
> 原文链接：https://opentelemetry.io/blog/2026/2025-year-in-review/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry.io 在 2025 年取得重大进展，本地化成为核心支柱，推出三种新语言（孟加拉语、乌克兰语、罗马尼亚语），总计支持 8 种语言
- 全年贡献者交付 74,825 行翻译内容、483 个本地化文件、523 次本地化提交，65 名独特贡献者参与
- 网站流量增长显著：2025 年 1300 万次浏览（2024 年 1200 万），500 万会话（2024 年 400 万）
- 不同版本和配置下行为如何变化？
- Java Instrumentation Explorer 原型已展示概念可行性

## 导读

随着 2025 年接近尾声，我们花点时间回顾社区在网站、文档和本地化方面取得的全部成就。对 OpenTelemetry.io 来说，这是又一个激动人心的篇章，我们很高兴与你分享一些亮点。（全文分 5 个小节展开。）

---

## 2025 年亮点

2024 年奠定了多语言文档的基础，2025 年则是本地化成为 OpenTelemetry.io 核心支柱的一年。这意味着更多贡献者、更多翻译、更多支持的语言，以及本地化内容更大的可见性。

我们还着手解决 OpenTelemetry 用户面临的最大挑战之一的创新方案。Ecosystem Explorer 项目让查找和理解配置插桩和采集遥测的所有可用选项变得更加容易。

> 💡 **译注**：本地化从 5 种语言扩到 8 种，真正的门槛不在翻译本身而在**维护**：文档一旦改版，所有语言版本都要跟进同一处变更，否则读者看到的是过期内容。这也是为什么 OTel 的本地化团队要配 reviewer/owner 两级角色——reviewer 保证质量，owner 决定「哪些内容值得同步」；缺了 owner，翻译会退化成一次性快照。

## 本地化：突破之年

[本地化][Localization]是 2025 年最突出的成就之一。在 2024 年推出的五种语言基础上，今年我们新增了三种语言：

- [孟加拉语](https://opentelemetry.io/bn/) — 2025 年 5 月 16 日
- [乌克兰语](https://opentelemetry.io/uk/) — 2025 年 7 月 30 日
- [罗马尼亚语](https://opentelemetry.io/ro/) — 2025 年 9 月 11 日

这使得我们达到 **八种支持的语言**，标志着可访问性和全球覆盖面的重要里程碑。

![自开始以来各语言的本地化贡献](https://opentelemetry.io/blog/2026/2025-year-in-review/localization-contributions-by-lang-since-inception.png)

[Localization]: /docs/contributing/localization/

### 本地化活动数据概览

在所有语言中，贡献者交付了：

- **74,825 行**翻译内容
- **483 个本地化文件**
- **523 次本地化专项**提交
- 跨语言的 **65 位独立贡献者**

综合来看，这些数字表明本地化已成为整个 OpenTelemetry 生态中最活跃、最繁荣的贡献领域之一。

### 翻译完整度

对一个不断变化的文档集进行本地化需要大量时间和精力。我们的本地化团队一直在努力每天增加更多翻译内容。截至年底，日语本地化以 28% 的覆盖率领先：

- 日语 — 28%（169 个文件）
- 中文 — 24%（147 个文件）
- 葡萄牙语 — 18%（109 个文件）
- 西班牙语 — 13%（79 个文件）
- 法语 — 9%（57 个文件）
- 孟加拉语 — 3%（17 个文件）
- 乌克兰语 — 1%（7 个文件）
- 罗马尼亚语 — 1%（4 个文件）

### 最活跃的本地化贡献者

一些贡献者在维护和扩展本地化文档方面发挥了重要作用：

- Masaki Sugimoto ([@Msksgm](https://github.com/Msksgm)) — 127 次提交（日语）
- Vitor Vasconcellos ([@vitorvasc](https://github.com/vitorvasc)) — 74 次提交（葡萄牙语 + 跨语言工作流改进）
- Michael Yao ([@windsonsea](https://github.com/windsonsea)) — 49 次提交（中文）
- Patrice Chalin ([@chalin](https://github.com/chalin)) — 跨语言维护、验证和基础设施

## Ecosystem Explorer：释放元数据的力量

在文档和本地化之外，2025 年也是 **OpenTelemetry [Ecosystem Explorer][Ecosystem Explorer]** 倡议在 Communications SIG 下成型的年份。

随着 OpenTelemetry 生态的发展，用户越来越难回答基本但关键的问题：

- _哪些库和技术被插桩了？_
- _它们发出什么遥测数据（spans、metrics、attributes）？_
- _这些遥测数据如何跨版本和配置变化？_

现有的 [OpenTelemetry Registry][OpenTelemetry Registry] 帮助用户发现组件，但需要大量手动维护，且并不总是提供所需深度的信息。

一个概念验证 [Instrumentation Explorer][] 已展示了这在 Java agent 上的样子：你可以检查插桩、查看发出的遥测数据，并比较跨版本和配置的行为。

特别感谢 [Jay DeLuca (@jaydeluca)][Jay DeLuca] 推动这一努力，以及激发更广泛项目的原始 Java Instrumentation Explorer 原型。

[Ecosystem Explorer]: https://github.com/open-telemetry/community/pull/3000
[OpenTelemetry Registry]: /ecosystem/registry/
[Instrumentation Explorer]:
  https://jaydeluca.github.io/instrumentation-explorer/
[Jay DeLuca]: https://github.com/jaydeluca

## 年度数据

2025 年，我们不仅在提交和文件方面看到了巨大增长，团队自身也在成长。

### 贡献

比较 [2023 年 12 月至 2024 年 11 月][December 2023 to November 2024] 和 [2024 年 12 月至 2025 年 11 月][December 2024 to November 2025] 两个时段，我们观察到提交和文件更改呈上升趋势：

- **提交**增长 43%，从 1,340 增至 1,913。
- **更改文件**增长 16%，从 1,624 增至 1,888。
- **合并 PR**增长 50%，从 1,374 增至 2,067。
- 唯一下降的是**贡献者数量**，从 106 降至 73（31%）。

自仓库于 2019 年 4 月创建以来，社区见证了显著增长：

- 5,966 个合并的 pull request（7,061 次提交）
- 超过 1,000 位贡献者（准确地说是 1,002 位！）

感谢每一位帮助建设和改进 OpenTelemetry 网站的贡献者。你的努力功不可没！

[December 2023 to November 2024]:
  https://github.com/open-telemetry/opentelemetry.io/compare/2023.12...2024.11
[December 2024 to November 2025]:
  https://github.com/open-telemetry/opentelemetry.io/compare/2024.12...2025.11

### 团队精神

管理 OpenTelemetry.io 的 [Communications SIG][Communications SIG] 今年也在成长！我们新增了 **两位**维护者、**两位** approver，创建了 triager 角色并迎来了 **六位**新 triager。

我们这 15 人的团队很兴奋能在 2026 年继续管理 OpenTelemetry 网站和文档。我们期待帮助新老贡献者！

[Communications SIG]: https://github.com/open-telemetry/opentelemetry.io#roles

### 热门页面

我们的公开[分析数据][analytics]显示了页面浏览和热门页面。根据 2024 年 12 月 1 日至 2025 年 11 月 30 日的数据，[opentelemetry.io](/) 在 500 万次会话中被浏览超过 **1300 万**次（2024 年为 1200 万次浏览和 400 万次会话）。

查看访问量最高的文档页面，有几个板块脱颖而出：

| 页面/板块          | 浏览量 | 占总浏览量百分比 [^2] |
| ------------------- | ----: | ------------------: |
| [Collector][]       |  790K |               ~6.0% |
| [Concepts][]        |  725K |               ~5.5% |
| [Languages][]       |  434K |               ~3.3% |
| [Getting Started][] |  326K |               ~2.5% |
| [Demo][]            |  298K |               ~2.3% |

[analytics]: https://lookerstudio.google.com/s/tSTKxK1ECeU
[Collector]: /docs/collector
[Concepts]: /docs/what-is-opentelemetry/
[Languages]: /docs/languages/
[Getting Started]: /docs/getting-started/
[Demo]: /docs/demo/

[^2]: 站点总 1300 万浏览量的百分比。

## 展望未来

今年对 OpenTelemetry 项目来说又将是激动人心的一年！作为项目从 CNCF（Cloud Native Computing Foundation）孵化项目毕业的准备之一，Communications SIG 将对网站进行一些重要改进，包括主页[重新设计][redesign]和 Collector 文档的完整[重构][refactoring]。

无论你是终端用户、贡献者，还是单纯对 OpenTelemetry 充满热情，我们都邀请你参与。你可以通过提 [issue][issues]、参与[讨论][discussions]或[提交 PR][submitting PRs]来[贡献][contribute]。

你也可以加入我们：

- 在 [CNCF Slack](https://slack.cncf.io/) 的任意一个 `#otel` 前缀频道。
- 在 [Comms 会议][Comms meetings]中，每两周一次，太平洋时间周二上午 9:00。

让我们把 2026 年变成 [opentelemetry.io](/) 又一个精彩的一年！

[redesign]:
  https://github.com/open-telemetry/opentelemetry.io/blob/9bd13bd7b3ecd76093fa980c44dc10b5611b4ee0/projects/landing-page-redesign.md?from_branch=main
[refactoring]: https://github.com/orgs/open-telemetry/projects/174/views/3
[Comms meetings]:
  https://docs.google.com/document/d/1wW0jLldwXN8Nptq2xmgETGbGn9eWP8fitvD5njM-xZY
[discussions]: https://github.com/open-telemetry/opentelemetry.io/discussions
[contribute]: /docs/contributing/
[issues]: https://github.com/open-telemetry/opentelemetry.io/issues
[submitting PRs]: /docs/contributing/pull-requests/

---

## 总结

**关键结论**

- OpenTelemetry.io 在 2025 年取得重大进展，本地化成为核心支柱，推出三种新语言（孟加拉语、乌克兰语、罗马尼亚语），总计支持 8 种语言
- 全年贡献者交付 74,825 行翻译内容、483 个本地化文件、523 次本地化提交，65 名独特贡献者参与
- 网站流量增长显著：2025 年 1300 万次浏览（2024 年 1200 万），500 万会话（2024 年 400 万）

**行文脉络**

- 2025 年亮点
- 本地化：突破之年
- Ecosystem Explorer：释放元数据的力量
- 年度数据
- 展望未来

*（本段由正文结构与核心要点自动整理。）*
