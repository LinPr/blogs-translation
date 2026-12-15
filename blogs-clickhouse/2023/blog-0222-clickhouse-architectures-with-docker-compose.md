# 部署 ClickHouse：来自支持团队的示例

> 原文标题：Deploying ClickHouse: Examples from Support Services
> 原文链接：https://clickhouse.com/blog/clickhouse-architectures-with-docker-compose
> 发布日期：2023-05-02
> 原文作者：Tony Bonuccelli

---

## 核心要点

- ClickHouse 支持团队把自己日常用来复现用户环境的 **docker compose 文件公开出来**，让用户直接拿到「已经过验证」的部署拓扑，而不是从零摸索。
- 术语只有三个：**Replica（副本）** 是同一份数据的拷贝、**Shard（分片）** 是表数据的一部分、**1S_2R** 表示一个分片加两份副本。
- 选型判据很干脆：如果权威数据在 OLTP 库里、ClickHouse 只是导入来分析，**一个分片一份副本**（单机）就够；如果数据只存在于 ClickHouse 且无法重建，就上**一个分片两份副本**（两台机器）。
- 「需要多少分片」的标准答案始终是**一个**——直到单机硬件撑不住、且无法再纵向扩容为止。
- 真正的例外只有两类：需要**存算分离**（数据放 S3/GCS 对象存储）和需要**跨两个数据中心做容灾复制**。

## 导读

这篇文章没有讲 ClickHouse 的内部原理，它解决的是一个非常具体的前置问题：在真正开始用 ClickHouse 之前，到底该部署成什么形状。作者是 ClickHouse 支持工程师，每天要看各种配置组合引发的问题，于是他们把内部用来复现客户环境的 compose 文件开源出来。读完你会拿到一套可以直接落地的决策规则：什么时候单机够、什么时候必须双副本、什么时候才轮到分片，以及这些拓扑在官方仓库里的确切位置。

---

![Architecture.1S_2R_ReplicatedMergeTree_5-nodes.3.CH.Keeper.nodes.2.CH.nodes.png](https://clickhouse.com/uploads/Architecture_1_S_2_R_Replicated_Merge_Tree_5_nodes_3_CH_Keeper_nodes_2_CH_nodes_eff30f0b05.png)

## 引言

在 ClickHouse 支持团队，我们每天都会面对种类惊人的技术挑战，从查询性能评审，到排查 ClickHouse 所能支持的各种配置组合。

ClickHouse Cloud 免去了管理这些复杂配置的痛苦，让你能专注于分析数据集这件有趣的部分；但我们也清楚，出于各种原因——往往取决于你处在 ClickHouse 之旅的哪个阶段——在本地自建（on-premise）运行 ClickHouse 仍然是必要的。

作为支持工程师，我们必须跟上所有特性，才能为用户提供世界级的支持。为此，我们使用 docker compose 文件来快速复刻特定的架构与配置。今天，本着开源精神，我们把这些 docker-compose 文件提供出来，让用户有一个更高的起点，并确信自己用的是经过验证的架构。

注意：如果你是刚开始上手，仍然可以用一条命令下载 ClickHouse 二进制文件。更多细节见[快速开始](https://clickhouse.com/docs/en/getting-started/quick-start)。

这里描述的示例面向的是**超出一台简单单机安装**的生产部署。如果你在找多机部署的 Docker compose 文件，或者想看快速开始之外的指南——比如把计算与存储分离，或者为了容灾在两个数据中心之间复制数据——那就继续往下读。

## 术语

详细的术语说明在文档里，这里是简版：

**Replica（副本）**：副本是你数据的一份拷贝。你永远至少有一个。当你创建一张表，该表数据的初始实例就是第一个副本。为了承受服务器丢失、网络中断或其他问题，你可能想在第二台服务器上再放一个副本。

**Shard（分片）**：分片是表数据的一部分。你也永远至少有一个分片。我们建议在服务器跟不上查询负载、且无法纵向扩容之前，只保留一个分片。

**1S_2R**：如果你看本文顶部那张图，会发现集群名叫 **cluster_1S_2R**。这意味着该集群有一个分片、两个副本。**1S_2R** 是 ClickHouse 社区里常用的简写。

{{< figure src="/images/posts/clickhouse/blog-0222-clickhouse-architectures-with-docker-compose/01-topology.svg" caption="1S_2R 拓扑：两台 ClickHouse 节点持有同一分片的两份副本，复制元数据交给独立的 3 节点 ClickHouse Keeper 集群，奇数个 Keeper 才能形成仲裁。" >}}

### 部署选型考量

如果你搭建 ClickHouse 服务器只是为了导入数据做分析，而权威记录仍在某个 OLTP 数据库或一组数据文件里，那你大概只需要**一个分片一份副本**（也就是一台 ClickHouse 服务器）。

如果你的数据只存在于 ClickHouse 里，而且这份数据无法重建或重新生成，那你大概需要**一个分片两份副本**（也就是两台 ClickHouse 服务器）。

常见的问题是「我需要多少分片？」。我们的回答是：「一个，直到你超出当前硬件的容量、并且无法纵向扩容硬件为止。」

## 细节

单分片双副本、以及双分片单副本的文档在 [https://clickhouse.com/docs/en/architecture/introduction](https://clickhouse.com/docs/en/architecture/introduction)。

要分离存储与计算，见[使用 S3 对象存储](https://clickhouse.com/docs/en/integrations/s3#s3-multi-region)以及[同样用 GCS 的做法](https://clickhouse.com/docs/en/integrations/gcs#gcs-multi-region)。

更多示例在 [ClickHouse/examples](https://github.com/ClickHouse/examples/blob/main/docker-compose-recipes/README.md) 这个 GitHub 仓库里，含有全部配置与 Docker compose 文件。例如：

* ClickHouse 搭配 S3/MinIO 对象存储
* ClickHouse 搭配 Grafana
* ClickHouse 搭配 Vector
* ClickHouse Proxy
* 复制（Replication）
* 分片（Sharding）

> 💡 **译注**：这里的排序其实是**从简单到复杂**的路线图，而不是并列的功能清单。把对象存储接进来解决的是「存储成本」，接 Grafana/Vector 解决的是「怎么看得见、怎么把数据喂进来」，而 Replication 与 Sharding 才是改变集群形状的拓扑变更。支持团队建议的顺序也是按这个来的：先把单机跑通、把可观测性和数据管道摆好，等到真的撞上容量或可用性边界，再动副本与分片——因为一旦上了复制，Keeper 的运维成本会跟着进来。

## 更多示例

我们一直很想听社区的实际体验；如果你设计出了有意思的部署方案，欢迎在 [ClickHouse 文档仓库](https://github.com/ClickHouse/clickhouse-docs/pulls)提 pull request。如果提 PR 不是你的风格，或者你有问题，可以[开 issue](https://github.com/ClickHouse/clickhouse-docs/issues)，或者到 [Slack 上的社区](https://clickhouse.com/slack)聊。我们期待你的消息！

---

## 总结

- **先定数据能否重建，再定副本数**：权威数据在别处 → 1S1R 单机；数据只在 ClickHouse 且不可再生 → 1S2R 双机。这条判据比任何容量估算都先决。
- **分片是最后手段，不是起步配置**：官方口径是「一个分片，直到纵向扩不动」。过早分片会同时引入分布式查询开销和运维复杂度。
- **复制需要 Keeper**：一旦选择 1S2R，集群里就多出一个必须单独运维的 ClickHouse Keeper 集群，节点数要为奇数（本文示例是 3 个）。
- **两种真正的例外**：存算分离（S3/GCS 对象存储）与跨数据中心容灾复制，官方都单独给了 docker-compose 配方，不必自己拼装。
- **compose 文件的价值在于「已验证」**：它来自支持团队复现客户环境的日常工具，等于把踩坑经验提前固化成了配置。
