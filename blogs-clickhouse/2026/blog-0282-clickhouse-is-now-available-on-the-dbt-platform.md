# ClickHouse 现已登陆 dbt 平台

> 原文标题：ClickHouse is now available on the dbt platform
> 原文链接：https://clickhouse.com/blog/clickhouse-is-now-available-on-the-dbt-platform
> 发布日期：2026-09-18
> 原文作者：Aditya Chidurala, José Muñoz and Alex Francoeur

---

## 核心要点

- 全新 ClickHouse adapter for dbt 基于 **dbt v2**（dbt 的 Rust 重写版）构建，自 **2026 年 9 月 16 日**起进入公开 beta，随开源 dbt 二进制一起分发，无需额外安装 Python 包。
- ClickHouse 首次以原生支持的数仓身份出现在 **dbt platform** 上，目前处于私有 beta，也是该平台上**第一个由合作方构建的 v2 adapter**。
- adapter 的技术关键是把 dbt 与 ClickHouse 的连接改走 **ADBC driver**，即用 Apache Arrow 标准传输数据，替代 v1 时代的 Python 层。
- 迁移成本很低：模型、测试、`profiles.yml` 都能沿用，只换二进制；对 dbt v1 集成测试套件已通过 **81% 以上**，对适用于 ClickHouse Cloud 的用例通过 **92%**。
- v2 adapter **尚不可用于生产**，官方建议只在开发或预发环境、ClickHouse Cloud 或单节点自管理实例上试用。
- 五年积累没有白费：`dbt-clickhouse` 自 2021 年 1 月诞生以来已有 **2000 多个团队**在生产使用，90 多人贡献过代码。

## 导读

这篇文章在回答一个问题：当 dbt 把引擎用 Rust 重写（dbt v2 / Fusion）之后，ClickHouse 这个在 dbt 生态里成长了五年的数据仓库，该如何跟上并顺势进入 dbt 官方托管平台。答案分两步走——先是把 Python 版 adapter 重做成走 ADBC 的内置 adapter，再是让 ClickHouse 成为 dbt platform 上一个可点选的数据源连接。文章回顾了 `dbt-clickhouse` 从个人项目到厂商支持 adapter 的历史，说明为什么实时分析型负载越来越需要 dbt 这一层治理，然后逐条对比 v1 adapter、v2 adapter 和平台内连接三种用法的状态与安装方式，最后给出通往 GA 的路线图。读完你能判断自己的项目现在该用哪一档、以及从哪里开始试。

---

我们本周在拉斯维加斯参加 [dbt Summit](https://www.getdbt.com/dbt-summit/)（2026 年 9 月 15 日至 18 日），很高兴向两个共享的社区宣布两件事。

第一，面向 dbt v2 的 ClickHouse adapter 已进入公开 beta，你可以立刻感受到这个基于 Rust 的引擎带来的性能提升。第二，ClickHouse 现在作为原生支持的数据仓库出现在 dbt Platform 上。它目前处于私有 beta，也是该平台上第一个由合作方构建的 v2 adapter。

看到这两个流行的开源项目走到一起，我们非常兴奋。ClickHouse 自 2016 年起就以 Apache 2.0 许可发布。dbt 引擎的最新版本同样在 Apache 2.0 之下，dbt Fusion 构建在其之上。我们这套 ClickHouse dbt v2 adapter 的秘诀是 [ADBC driver](https://clickhouse.com/blog/introducing-the-clickhouse-adbc-driver)，它让 dbt 能以 Apache Arrow 标准连接 ClickHouse。开源刻在两家公司的基因里，这保证了我们的社区能够参与开发，贡献想法与代码。

> 💡 **译注**：为什么换用 ADBC 就这么关键？v1 adapter 是纯 Python 的，查询结果要先在 Python 里物化成行对象再交给 dbt 处理，大结果集下这部分开销相当可观。ADBC（Arrow Database Connectivity）把结果直接以 Arrow 列式内存格式交给上层，全程不转行、不反序列化，dbt 的 Rust 引擎又能零拷贝读取同一块内存——所以"Rust 重写"和"走 ADBC"这两件事是配套的，只做前者收益有限。

> *"在 AI 上胜出的公司，将是那些能让 agent 被信任去处理数字的公司。这需要一个快到 agent 能大规模查询的分析引擎——这正是 ClickHouse 做的事；还需要一个让每个模型都被测试、被治理、可追溯的数据基础——这正是 dbt 做的事。把两者在 dbt v2 和 dbt platform 上结合起来，数据团队就同时拥有了这两样东西。"*
>
> Shawn Toldo，dbt Labs 全球合作伙伴生态副总裁

**使用 dbt 搭配 ClickHouse 的几种方式**

|  | dbt v1 adapter | dbt v2 adapter | dbt platform 中的 ClickHouse |
| :---- | :---- | :---- | :---- |
| 状态 | 已 GA 并持续维护，自 2021 年起 | 公开 beta，2026 年 9 月 16 日可用 | 私有 beta，2026 年 9 月 16 日可用 |
| 是什么 | Python adapter `dbt-clickhouse`，已有数千个团队在生产运行 | 同一个 adapter 为 dbt 的 Rust 引擎重建，通过 ADBC 连接，随 dbt 二进制一起分发 | 在 dbt platform 里作为一个连接：Studio、环境、调度作业、Catalog |
| 如何获取 | `pip install dbt-core dbt-clickhouse` | `python -m pip install --pre dbt` | 通过[私有 beta 表单](https://docs.google.com/forms/d/1iffnA8pf_ETZnhcqjtda5v-RLIQCrNFKXaIL_7M5dOk/)申请访问；dbt 按账号开通该连接 |
| 文档 | [Integrating dbt and ClickHouse](https://clickhouse.com/docs/integrations/dbt) | [dbt v2、dbt Fusion 与 dbt platform](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/dbt-core-v2-fusion-and-platform) | [dbt v2、dbt Fusion 与 dbt platform](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/dbt-core-v2-fusion-and-platform) 以及 [dbt 文档](https://github.com/dbt-labs/docs.getdbt.com/pull/9975) |

## dbt + ClickHouse 的五年 {#five_years_of_dbt__clickhouse}

2021 年 1 月，[Dmitriy Sokolov](https://github.com/silentsokolov) 为了让自己的 dbt 项目能跑在 ClickHouse 上，写了 `dbt-clickhouse`，并以 Apache 2.0 许可发布。采用者逐渐增多，2022 年这个项目[迁到了 ClickHouse 的 GitHub 组织](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar)下，我们把它作为一个 ClickHouse 官方支持的 adapter 来维护，并且每次发版都在 ClickHouse Cloud 上测试。
`dbt-clickhouse` 一直既是社区 adapter，也是厂商支持的 adapter。有 90 多人做过贡献，adapter 里一些最常用的特性就来自 ClickHouse 之外。截至[最新版本](https://github.com/ClickHouse/dbt-clickhouse/releases)，`dbt-clickhouse` 支持 dbt 1.12，包含 table、view、incremental、microbatch 物化，以及 seeds、snapshots、contracts、数据测试与单元测试等特性。除了 dbt 本身的功能，这个 adapter 还支持 ClickHouse 特有的物化：[物化视图](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/materialization-materialized-view)、[字典与分布式表](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/materializations)，以及把[表设置](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/features-and-configurations)（排序键、codec、TTL、跳数索引、projection）写成模型配置。
超过 2,000 个团队在生产环境运行 `dbt-clickhouse`，从用来做内部 BI 的数据团队，到用 dbt 模型驱动面向客户的分析产品的产品团队。

![](https://clickhouse.com/uploads/dbt_platform_sep2026_image2_7ccd23d1d2.png)
*ClickHouse 在 dbt 生态中的开源采用正在加速*

我们计划并行支持 dbt 1.x adapter 与 2.x，确保两者始终跟上最新功能。

## 为什么团队把 dbt 跑在 ClickHouse 上 {#why_teams_run_dbt_on_clickhouse}

dbt 诞生于批处理数仓的时代。云数据仓库是为定时报表设计的——一个模型晚上跑十分钟没问题。但从那以后，数据需求越来越实时化。ClickHouse 面向的负载是：对几秒前刚落地的数据做亚秒级查询、大量并发用户与 agent 读同一批表、分析结果实时送达消费者而不是每周一张看板。把 dbt 带到 ClickHouse 上，意味着同一套模型、测试与血缘可以放在这些操作性、分析性负载之前。

**没有刷新周期的数据新鲜度。** ClickHouse 的[物化视图](https://clickhouse.com/docs/concepts/features/materialized-views/incremental-materialized-view)在写入路径上计算，所以原始行一落地，预聚合就是最新的。adapter 的 `materialized_view` 物化让你能把它们定义成 dbt 模型并挂上测试，v1 与 v2 adapter 都支持。再配上用于 Kafka 与 Postgres CDC 的 [ClickPipes](https://clickhouse.com/cloud/clickpipes)，你的 dbt 项目就能跑在只有几秒钟历史的数据之上。

**面向人和 agent 的并发。** 同一批表既服务面向客户的面板，也服务通过 [ClickHouse MCP Server](https://clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp) 持续发查询的 AI agent。dbt 让这些 agent 查询的是经过整理、有文档的表，而不是原始事件，并且 dbt 的测试与 contracts 能在 schema 漂移到 agent 之前就拦住它。

**这个速度下的成本。** 在 2026 年 9 月 10 日发布的 [CostBench](https://clickhouse.com/blog/clickhouse-vs-snowflake-real-time-performance-per-dollar) 中，在同样写入 1,132 亿行、运行相同的持续查询负载的前提下，ClickHouse Cloud 的端到端实时性能每美元比 Snowflake 好 412 倍，聚合查询 P99 延迟 42 ms 对 22.20 秒。完整方法论见[基准测试中心](https://clickhouse.com/benchmarks)。

**一个引擎，部署方式随你选。** ClickHouse dbt v2 adapter 瞄准的是同一个引擎，无论你把它跑在自己的硬件上开源自管理、跑在 ClickHouse Cloud 上，还是用 [BYOC](https://clickhouse.com/cloud/bring-your-own-cloud) 跑在自己的云账号里。在一处能跑的模型，在别处也能跑。

## dbt v2 adapter：公开 beta {#the_dbt_v2_adapter_public_beta}

dbt v2 是用 Rust 从底层重写 dbt 的成果，adapter 也随之变化。v1 adapter 是一个独立的 Python 包，你把它装在 dbt-core 旁边。v2 adapter 则活在 dbt 自己的代码库里，通过 ADBC 与数据库通信。ClickHouse adapter 随 dbt 二进制一起分发，没有单独的包要装。dbt Labs 把自家拥有的 adapter 都为 v2 重建了一遍。

### 为什么 v2 更好

**速度。** dbt Labs 报告解析时间比 dbt v1 快最多 30 倍，所以一个原本要编译一分钟的项目现在几秒就编译完，编辑器里的反馈回路短到足以保持心流。
**一个二进制，原生连接。** adapter 内建在 dbt 里，连接走 [ClickHouse ADBC driver](https://clickhouse.com/blog/introducing-the-clickhouse-adbc-driver)。dbt 会在首次使用时下载驱动。
**同一个项目。** 模型、测试、profiles 都能沿用，不同的只有二进制。有些特性暂时还缺，我们已接近与 `dbt-clickhouse` 持平。在测试既有项目之前，请先看 [v1 与 v2 的能力对照表](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt/dbt-core-v2-fusion-and-platform)。
**一条通往 dbt platform 的路。** dbt platform 的未来建立在 v2 adapter 上。随着 ClickHouse 的 v2 adapter 进入 dbt platform，我们既能为旧特性、也能为新特性打下基础。

### 在 v2 上运行你的项目

用 pip 安装 dbt v2 并检查版本。其他安装方式见 [dbt v2 升级指南](https://docs.getdbt.com/docs/dbt-versions/dbt-upgrade/upgrading-to-v2)。

```bash
python -m pip install --pre dbt
dbt --version
```

在运行项目之前，先按 v2 adapter 支持的连接设置检查一遍现有的 `profiles.yml`。一个最小的 ClickHouse Cloud profile 会设置 type、host、凭据与目标数据库。

```yaml
clickhouse_cloud:
  target: prod
  outputs:
    prod:
      type: clickhouse
      host: <your-service>.clickhouse.cloud
      port: 8443
      user: default
      password: <password>
      schema: analytics
      secure: true
```

然后像以前一样运行项目。

```bash
dbt debug
dbt build
```

首次运行会自动拉取 ClickHouse ADBC 驱动。如果你想要一个沙箱而不是自己的项目，[jaffle-shop-clickhouse](https://github.com/ClickHouse/jaffle-shop-clickhouse) 是我们对 dbt 示例项目的 fork，能跑在 v1 adapter、v2 adapter 和 dbt platform 上。
![](https://clickhouse.com/uploads/dbt_platform_sep2026_image4_e7f7c4a6b9.png)
*在 VS Code 扩展中用 dbt v2 运行一个 ClickHouse dbt 项目。*

面对 dbt v1 集成测试套件，v2 adapter 通过全套的 81% 以上、适用于 ClickHouse Cloud 的那些测试的 92%。这些差距很快会补上，你可以在[这里](https://clickhouse.com/docs/integrations/dbt/dbt-core-v2-fusion-and-platform#parity)查看两个 adapter 的对照表。如果你的项目行为有差异，请务必在[我们的仓库](https://github.com/ClickHouse/dbt-clickhouse)里开 issue。dbt v2 adapter 尚未可用于生产负载。请在开发或预发环境中使用 beta，目标可以是 ClickHouse Cloud 或单节点自管理实例。

## dbt platform 上的 ClickHouse：私有 beta {#clickhouse_on_the_dbt_platform_private_beta}

今天我们很高兴宣布，ClickHouse 新的 v2 adapter 是 dbt platform 上第一个由合作方构建的 v2 adapter。
在此之前，想在 ClickHouse 上用 dbt，就得自己跑 dbt。跑在笔记本上、跑在 CI runner 里，或由某个编排器拉起。现在 ClickHouse 进入 dbt platform，情况不同了。在私有 beta 中，你可以创建一个 ClickHouse 连接，在 Studio（浏览器里的 IDE）中开发模型，在开发与预发环境之间测试它们，用带日志与重试的调度作业运行它们，并在 Catalog 中浏览它们。ClickHouse 连接使用 dbt v2 adapter，因此与本地 adapter 有相同的 beta 限制。

![](https://clickhouse.com/uploads/dbt_platform_sep2026_image3_7254afc22d.png)
*从 dbt platform 连接 ClickHouse Cloud。*

要申请提前访问，请填写[私有 beta 表单](https://docs.google.com/forms/d/1iffnA8pf_ETZnhcqjtda5v-RLIQCrNFKXaIL_7M5dOk/)。加入私有 beta，你就能在开发的关键阶段提供反馈，帮我们为 GA 设计出尽可能好的 adapter。这个 beta 是动手性质的：dbt 会按账号开通 ClickHouse 连接，你会有一条直通双方工程团队的渠道，而我们在这一阶段听到的意见会影响剩余部分的交付顺序。你最在意哪些缺失特性、哪些对你的负载最关键？我们很想了解。今天就加入私有 beta，帮我们针对你的用例来构建。

![](https://clickhouse.com/uploads/dbt_platform_sep2026_image1_48f985b577.png)
*一个针对 ClickHouse Cloud 运行的调度 dbt 作业。*

## 接下来：通往 GA 的路 {#what_comes_next_the_path_to_ga}

在把 adapter 推到 GA 之前我们还有大量工作，而一切都从你开始。你的输入与反馈会同时影响质量与方向。

至少，我们明确要做到与 ClickHouse v1 adapter `dbt-clickhouse` 持平。这包括 `ON CLUSTER` DDL 与分布式物化，这样开源集群能获得今天 ClickHouse Cloud 已有的同等覆盖。

再往后，我们计划支持 Fusion 的能力，例如方言感知的校验、静态分析、language server、VS Code 扩展里的列感知，以及引擎侧的列级血缘。进度可以在 [issue #736](https://github.com/ClickHouse/dbt-clickhouse/issues/736) 跟踪。

dbt Platform 还有许多特性，比如 Semantic Layer 和 MetricFlow，我们的社区与客户希望我们支持。

试用 ClickHouse dbt v2 adapter 公开 beta，或申请 dbt platform 上 ClickHouse 私有 beta 的访问权限。告诉我们什么好用、报告问题，并告诉我们你接下来需要哪些特性。

* 今天就开始用 dbt v2 adapter：看[安装指南与 ClickHouse 连接指南](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/dbt)
* 用[这张表单](https://docs.google.com/forms/d/1iffnA8pf_ETZnhcqjtda5v-RLIQCrNFKXaIL_7M5dOk/)报名私有 beta
* 加入我们的 [Slack 社区](https://clickhouse.com/slack)、[dbt Slack 里的 clickhouse 频道](https://getdbt.slack.com/archives/C03KVDLMNV6)，并在[讨论区](https://github.com/dbt-labs/dbt/discussions)聊聊你希望看到哪些特性

---

## 总结

- **两条独立的产品线，不要混淆**：v2 adapter 是"引擎侧"的升级（Rust + ADBC，装一个 dbt 二进制即可），dbt platform 上的 ClickHouse 是"托管侧"的升级（Studio / 环境 / 调度 / Catalog）。前者公开 beta，后者私有 beta。
- **ADBC 是这次改造的核心杠杆**：v1 时代数据要穿过 Python 层，v2 直接用 Apache Arrow 列式格式传输，省掉了序列化与拷贝，这也是解析时间能快 30 倍之外的另一个收益来源。
- **迁移成本主要在 `profiles.yml`**：模型、测试、血缘定义都不动。但因为部分特性尚未对齐（`ON CLUSTER` DDL、分布式物化），上线前一定要过一遍官方 parity 表，别指望直接照搬。
- **生产环境暂时别碰 v2 adapter**：81% / 92% 的测试通过率意味着仍有边角行为差异，官方明确建议只在开发、预发、Cloud 或单节点自管理实例上试。
- **实时性是这次合作的真正卖点**：dbt 诞生于批处理数仓时代，而 ClickHouse 的物化视图在写入路径上计算、配合 ClickPipes 的 CDC 摄入，能让 dbt 项目跑在秒级新鲜的数据上——这才是"把 dbt 带到 ClickHouse"与"把 dbt 带到另一个批处理数仓"的区别。
