# TOC 投票通过：Rook 晋级 CNCF 孵化阶段

> 原文标题：TOC votes to move Rook into CNCF incubator
> 原文链接：https://www.cncf.io/blog/2018/09/25/toc-votes-to-move-rook/
> 发布日期：2018-09-25
> 原文作者：Jared Watts

---

## 核心要点

- Rook 于 2018 年 1 月成为 CNCF 第一个被接纳的存储类项目，仅 8 个月后 TOC 就投票（cncf/toc PR #139）把它从 Sandbox 提升到 Incubator。
- 提升的量化依据是三项社区指标：容器下载量涨到 13 倍、GitHub star 翻倍、贡献者数量翻倍。
- 8 个月内发布两个版本：v0.7 引入「Rook Framework」，让存储编排从「适配某一种存储」变成可用可复用 spec／逻辑／策略／测试接入多种存储的一般化编排器。
- v0.8 落地 CockroachDB 与 Minio（S3 兼容对象存储）的编排支持，NFS 支持已合入 master，Cassandra、Nexenta、Alluxio 在开发中。
- Ceph 支持进入 Beta 成熟度，意味着 Rook 最核心的存储后端离「stable」只差一步。

## 导读

这是一篇只有几百字的状态公告，但它记录了一个贯穿云原生十年的模式：CNCF 的项目晋级不是评审会上的主观判断，而是由一组可以量化的社区指标驱动的。文章列出了三项指标（下载量、star、贡献者）与两项版本事实（v0.7 的 Framework、v0.8 的多后端支持），把「为什么现在升级」讲得很具体。读完你能知道 Rook 在 2018 年到底做到了什么、Ceph 在其中的位置，以及当时「云原生存储编排」这个概念的边界在哪里。

---

Rook 是一个面向 Kubernetes 的开源云原生存储编排器，也是今年 1 月被 CNCF 接纳的第一个存储类项目。今天，大约 8 个月之后，我们很高兴地宣布 [TOC 已投票通过](https://github.com/cncf/toc/pull/139)，正式把 Rook 从 Sandbox 入门阶段提升到 CNCF Incubator，与 [gRPC](https://grpc.io/)、[Envoy](https://www.envoyproxy.io/) 和 [Helm](https://www.helm.sh/) 等项目并列。

我们要感谢社区，是你们持续把 Rook 塑造成今天的样子。在这么短的时间里，容器下载量增长到 13 倍，GitHub star 翻倍，而最重要的是 Rook 的贡献者数量翻倍。

我们邀请你到 Rook 的[博客](https://blog.rook.io/rook-moves-into-the-cncf-incubator-d25197a6bb14)阅读更多内容，同时也想在这里重点讲一讲社区一起完成的几件事。过去 8 个月我们做了两个大版本，[0.7](https://blog.rook.io/scale-out-your-cluster-with-rook-v0-7-6abf9bcad6a6) 与 [0.8](https://blog.rook.io/rook-v0-8-framework-for-storage-orchestrators-9421848505b3)，包含了不少重要特性与改进。版本亮点包括：

- 面向存储提供方的 [Rook Framework](https://blog.rook.io/rooks-framework-for-cloud-native-storage-orchestration-c66278014df7)，把 Rook 变成一个通用的云原生存储编排器——通过可复用的 spec、逻辑、策略与测试，现在可以支持多种新的存储方案。
- [CockroachDB](https://www.cockroachlabs.com/) 与 [Minio](https://www.minio.io/) 的支持与编排在 v0.8 发布。对网络文件系统（NFS）的支持已合入 master，Cassandra、Nexenta 与 Alluxio 的工作都在推进中。
- Ceph 支持进入 Beta 成熟度，向「宣布稳定」迈出了关键一步。

> 💡 **译注**：这里值得注意的不是「又升了一个项目」，而是 v0.7 的 Rook Framework 改变了项目的抽象层级。在此之前，Rook 更像是「把 Ceph 打包进 Kubernetes 的一套 operator」——存储后端与编排逻辑耦合在一起；Framework 把 operator 的通用部分（生命周期、健康检查、CRD 定义、测试套件）抽出来，让接入一种新存储变成填写 spec 与实现少量钩子，而不是重写一套 operator。这也是为什么 v0.8 能在同一个小版本里同时落地 CockroachDB 与 Minio 两个差异极大的后端：一个是分布式 SQL 数据库，一个是 S3 兼容对象存储，它们对「编排」的需求并不相同。对读者而言，判断一个 operator 类项目是否成熟的信号之一，就是看它有没有把「针对某个后端的硬编码」抽成「面向后端类型的框架」。

参与 Rook 项目有很多种方式，请加入我们，帮助项目继续成长，走向作为 CNCF 托管项目的最后一个阶段：毕业（graduation）。你可以在 Rook [官网](http://rook.io/)了解更多，也可以在 [GitHub](https://github.com/rook/rook) 或 Slack 上参与社区。

## 总结

- 晋级路径是 Sandbox → Incubator → Graduated，Rook 用 8 个月走完第一段，速度在当时的存储类项目里相当快。
- 支撑晋级的是可核对的社区指标，而非技术指标：下载量 13 倍、star 翻倍、贡献者翻倍——这三项对应的是「有人在用」「有人在关注」「有人能维护」。
- v0.7 的 Rook Framework 是这次晋级真正的技术底气：它把「一个存储的 operator」变成「生产 operator 的框架」，直接决定了后续多后端支持的成本。
- 把 Ceph 的成熟度（Beta）与项目整体成熟度分开看：即使项目进了 Incubator，作为默认后端的 Ceph 支持当时仍未宣告 stable。
- 容易踩的坑是把「Incubator」当成「生产可用」的背书——它是治理与社区成熟度的信号，生产可用性仍要按具体后端与具体版本自行验证。
