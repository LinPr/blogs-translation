# ClickHouse 欢迎 Metabase Cloud 正式支持本插件

> 原文标题：ClickHouse welcomes Metabase Cloud GA integration
> 原文链接：https://clickhouse.com/blog/metabase-clickhouse-plugin-ga-release
> 发布日期：2023-02-15

---

## 核心要点

- Metabase 的 ClickHouse 插件正式进入 **Metabase Cloud**（GA），Cloud 用户无需自行安装驱动即可直连 ClickHouse。
- 该插件由社区项目起步，2022 年 11 月仓库移交 ClickHouse 官方维护，随后修复兼容性问题、升级底层 JDBC 驱动、改进 CI 与测试，并支持 SSH 隧道等高级连接设置。
- Cloud 上架需要经过 Metabase 的完整代码评审；由于社区阶段已打磨充分，本次所需改动很小，Metabase 在几天内即给出反馈，插件当天发布。
- 官方已将插件视为可上生产的状态，下一步聚焦两件事：改善表列表展示、让 SSL 证书配置更易用。
- 双方将于 **2023 年 3 月 7 日**联合举办 webinar，演示在数 TB 级数据集上点几下就做出可视化。

## 导读

这是一则生态公告，但背后的路径值得一读：一个由单个用户写起的社区驱动，如何先成为 ClickHouse 官方项目，再被 Metabase 接纳进 Cloud 发行版。文中列出了团队在移交后做的具体工程工作——修兼容、升 JDBC、补测试、通 SSH 隧道——这些正是「上架 Cloud」的隐性门槛。读完你会知道为什么第三方 BI 工具的插件能进 Cloud 是一件比写代码更难的事。

---

<iframe width="764" height="430" src="https://www.youtube.com/embed/UK2fIHiEWOg" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

在 ClickHouse，我们坚信支持开源生态是获得采用、并让用户成功的基础。也正因如此，我们总乐于与其他同样扎根于开源、技术又互补的公司合作。今天我们很高兴宣布：ClickHouse 插件已在 Metabase Cloud 中可用！

本文中，我们会回顾这个插件的历史、它走向 Metabase Cloud 的旅程，以及我们对未来的规划。

想进一步了解 Metabase 与 ClickHouse 插件，欢迎参加我们 [3 月 7 日的联合 webinar](https://clickhouse.com/company/events/2023-03-07-metabase-clickhouse-webinar)——我们会演示如何在多 TB 数据集上点几下就构建出可视化。作为预热，我们录制了一段简单的介绍，配合今天的公告一起发布。

## Metabase 是什么？

刚接触 ClickHouse 的用户有若干可视化选项，选哪个往往取决于现有工具链和需求。但我们越来越多地看到用户倾向 Metabase，原因是它足够简单，并且让用户不必操心写 SQL 就能做出漂亮的可视化。

查询可以通过拖拽字段来构建——这个特性多半会在业务用户中受欢迎。它聚焦于快速的数据探索，可视类型与可定制性也在不断扩展，用户对这套干净简洁的界面与工作流评价很高。

## 一段小历史

我们的许多[社区集成](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar)都走过相似的路径：从服务单个用户的社区项目起步，采用度逐渐扩大，最终成为由 ClickHouse 赞助的官方项目。[Metabase 的 ClickHouse 插件](https://github.com/ClickHouse/metabase-clickhouse-driver)是又一个好例子，这主要归功于 [Felix Mueller](https://github.com/enqueue) 的工作以及[其他贡献者的早期努力](https://github.com/metabase/metabase/pull/8722)——它也是社区成功的又一个例证。去年 11 月，该仓库被移交给 ClickHouse。除了处理[若干兼容性问题](https://github.com/ClickHouse/metabase-clickhouse-driver/pull/107)，我们还[改进了测试](https://github.com/ClickHouse/metabase-clickhouse-driver/pull/112)、[升级了底层 JDBC 驱动](https://github.com/ClickHouse/metabase-clickhouse-driver/issues/90)、[完善了 CI](https://github.com/ClickHouse/metabase-clickhouse-driver/pull/106)，并支持了 [SSH 隧道](https://github.com/ClickHouse/metabase-clickhouse-driver/pull/116)等[高级连接设置](https://github.com/ClickHouse/metabase-clickhouse-driver/pull/109)。

在确认这个集成已经成熟、且被广泛采用之后，我们联系了 Metabase，希望把这个插件暴露在他们的 Cloud 产品中，以求覆盖尽可能广的用户。

> 💡 **译注**：第三方插件「能连上数据库」和「能进 Cloud 发行版」是两件事。Metabase Cloud 是托管服务，插件一旦上架就要对全量租户负责，因此 Metabase 的评审重点通常不在功能多少，而在连接层是否可控——驱动版本、超时与重试、SSL 校验、SSH 隧道这类运维边界。理解了这一点，就能明白为什么这次公告强调的是「评审只花几天、改动很小」，而不是某个新功能。

## 协作

任何插件进入 Metabase Cloud 都需要经过一轮完整的代码评审。1 月下旬，我们启动了让插件在 Metabase Cloud 可用的流程。得益于社区的历史投入和近期的改进，所需的改动很小。令人印象深刻的是，Metabase 在几天内就给出了反馈，插件今天已在 Metabase Cloud 中发布。

## 未来计划

至此，我们认为这个插件已经稳定，可以用于生产部署。未来几周我们还想处理几个小问题——具体是[改善表列表展示](https://github.com/ClickHouse/metabase-clickhouse-driver/issues/137)，以及让 SSL 证书配置[更易于使用](https://github.com/ClickHouse/metabase-clickhouse-driver/issues/136)。不过我们始终欢迎社区反馈，也期待社区提出想法。

---

## 总结

- **真正卡住上架的是工程完备度，不是功能**：插件能进 Metabase Cloud，决定性因素是「成熟且被广泛采用」——修复兼容性、升级 JDBC 驱动、补齐测试与 CI 这些苦活，才是通过 Cloud 上架评审的实际门槛。
- **社区项目转官方维护通常会提速**：Felix Mueller 的社区版本打下了功能基础，移交给 ClickHouse 后由官方补齐工程化短板，再谈合作渠道，这条顺序比一上来就谈官方集成更有效。
- **高级连接设置对 Cloud 用户是关键**：SSH 隧道、SSL 证书这些在企业环境里必需的能力，往往是自建 BI 与云上数据库之间的最后一道坎。
- **适用边界**：「不需要写 SQL」的定位面向业务用户与快速探索；复杂分析、精细调优仍需直接落到 ClickHouse 侧完成。
- **一句话**：这则公告真正记录的不是一次上架，而是一个社区插件用一年多时间把工程完备度补到能通过商业发行版评审的过程。
