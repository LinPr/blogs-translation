# ClickHouse 文档换新颜

> 原文标题：ClickHouse Docs have a new look and feel!
> 原文链接：https://clickhouse.com/blog/clickhouse-docs-have-a-new-look-and-feel
> 发布日期：2022-07-12

---

## 核心要点

- ClickHouse 文档站**整体重做**，不只是改样式，而是新建了一整套内容（[clickhouse.com/docs](https://clickhouse.com/docs)）。
- 新增四大板块：重设计的 **Quick Start** 与 **Tutorial**、**Connect a UI**（Grafana、Metabase、Superset、Tableau）、**Integrations**（Kafka、AWS S3、PostgreSQL、MySQL、Airbyte 等）、**User Guides**。
- 原有技术细节迁入新的 **Reference** 分类：完整 SQL 参考、各数据类型说明、从源码构建的指引等。
- 文档源码迁到新的公开仓库 **ClickHouse/clickhouse-docs**，采用 **Creative Commons** 许可，接受 PR 贡献；历史文档的改动仍走 **ClickHouse/ClickHouse** 仓库。
- 引用了 Github Open Source Survey 的数据：**93%** 的受访者遇到过文档不完整或过时的问题，但 **60%** 的贡献者表示很少或从不贡献文档。

## 导读

这是一篇文档改版公告，但里面藏着一个挺关键的判断：ClickHouse 把文档当成产品来做，而不是代码的附属物。改版的动作分两块——内容重构（把「查手册」和「学怎么用」分开成 Reference 与 User Guides）和工程侧开源（文档迁到独立仓库、用 CC 许可接受社区 PR）。文章最后引用的一组调查数据解释了为什么这件事值得专门发一篇公告：文档烂是共识，但愿意动手修的人很少。

---

ClickHouse 快得令人印象深刻，事实上这正是我们工程理念与项目目标的核心。

理解 ClickHouse（或任何新产品）并有效地使用它，是一段旅程。这就是为什么文档对整个行业、也对我们自己如此基础。我们最近在文档上花了相当多的时间，不仅是改进已有内容，还[搭建了一整套全新的内容集合](https://clickhouse.com/docs)，帮助开发者、管理员、架构师与分析师获得成功使用 ClickHouse 所需的知识。

新版文档中你会看到这些内容：

* 重新设计的 **[Quick Start](https://clickhouse.com/docs/en/quick-start/)** 与 **[Tutorial](https://clickhouse.com/docs/en/tutorial)**，帮你快速跑起来
* 新的 **[Connect a UI](https://clickhouse.com/docs/en/connect-a-ui)** 板块，包含如何把 Grafana、Metabase、Superset、Tableau 等主流 UI/BI 工具连到 ClickHouse 的指南
* 新的 **[Integrations](https://clickhouse.com/docs/en/integrations)** 板块，指导如何把 ClickHouse 与 Kafka、AWS S3、PostgreSQL、MySQL、Airbyte 等外部系统连接起来
* 我们尤其对新的 **[User Guides](https://clickhouse.com/docs/en/guides)** 板块感到兴奋，里面装满了文章、教程与 how-to 指南，覆盖 ClickHouse 各类基础与进阶主题。我们希望用户理解一些重要问题，比如如何选择主键、如何配置新的 ClickHouse Keeper、如何提升查询性能，以及许多其他有用的技巧
* 历史文档可以在新的 **[Reference](https://clickhouse.com/docs/category/reference)** 板块中找到，那里有全部技术细节：完整的 ClickHouse SQL 参考、各种 ClickHouse 数据类型的解释、从源码构建 ClickHouse 的说明等等

你有没有想过给开源项目做贡献？你是 ClickHouse 的粉丝，还是自己也在学习路上？文档往往是一个很好的起点。

根据 [Github Open Source Survey](https://opensourcesurvey.org/2017/) 的调查：

> 文档不完整或过时是一个普遍问题，93% 的受访者都观察到了这一点，然而 60% 的贡献者表示他们很少或从不给文档做贡献。

我们强烈鼓励 ClickHouse 用户与集成平台提供者贡献新文章与用户指南。要贡献，只需在新的公开仓库 [ClickHouse/clickhouse-docs](https://github.com/ClickHouse/clickhouse-docs) 里提交一个 pull request。我们为新文档选择了用户友好的 Creative Commons 许可，以支持贡献与非商业使用。（注意：历史文档的修改与贡献仍将在 [ClickHouse/ClickHouse](https://github.com/ClickHouse/ClickHouse/tree/master/docs) 仓库中进行。）

> 💡 **译注**：为什么要把文档拆成两个仓库、两种许可？历史文档（SQL 参考、数据类型）与代码强耦合——语法变了文档必须跟着改，所以留在主仓库里，跟代码同一个 PR 评审。而 Quick Start、Integrations、User Guides 这类内容生命周期长、作者可能不是内核开发者，放在独立仓库用 CC 许可，法律上就允许外部公司和个人改写、转载、二次分发而不用担心代码仓库的 CLA。这次改版真正立起来的是这条「内容与代码分离」的流水线，界面只是它的外在表现。

欢迎大家加入我们记录文档的旅程！

---

## 总结

- **改版的核心是信息架构**：「查参数」进 Reference，「学用法」进 User Guides，「接系统」进 Integrations，三类读者的路径被分开。
- **文档站开始接受社区 PR**，且用 CC 许可而非代码许可，这降低了外部贡献的法律门槛，也解释了为什么需要独立仓库。
- **2022 年这份清单是后来文档体系的地基**：Quick Start / Guides / Reference 的三段式结构一直沿用到今天。
- **公告本身没有性能或功能数据**，它的价值在于告诉你文档在哪、怎么提 PR。
