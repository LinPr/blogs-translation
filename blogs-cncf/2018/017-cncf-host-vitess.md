# CNCF 接纳 Vitess 为托管项目

> 原文标题：CNCF to host Vitess
> 原文链接：https://www.cncf.io/blog/2018/02/05/cncf-host-vitess/
> 发布日期：2018-02-05
> 原文作者：Kristen Evans（CNCF）

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过接纳 Vitess 为第 16 个托管项目，成熟度定为 Incubating（孵化中），依据是 CNCF Graduation Criteria v1.0。
- Vitess 是 YouTube 内部为解决海量存储扩展而生的 MySQL 水平扩展编排系统：把分片路由逻辑封在代理层，使应用代码与 SQL 查询对数据分布无感。
- 分片可以在需要时拆分与合并，切换步骤是原子的、只需几秒；这正是 Vitess 区别于「一次性分片方案」的地方。
- 生产用户包括 BetterCloud、Flipkart、Quiz of Kings、Slack、Square Cash、Stitch Labs 和 YouTube；Booking.com、GitHub、HubSpot、Slack、Square 是活跃贡献者。
- 当时项目口径：105 位贡献者、5,413 个 GitHub star、15 个 release、13,733 次提交、707 个 fork；从 2010 年起开发，最初只是一个连接代理。
- 与 Kubernetes 结合后，Vitess 对底层云平台也变得无关：容器集群负责调度，Vitess 提供 MySQL 存储层，因而具备可移植性、没有厂商锁定。

## 导读

这是一篇项目接纳公告，回答的问题是「Vitess 解决的是什么问题，以及它为什么值得进 CNCF」。结论有两层：技术上，Vitess 把「分片」从一次性的数据库改造变成持续可运营的能力——封装路由让应用无感、原子切换让重分片只花几秒；治理上，它填补了云原生版图里长期缺失的一块，即有状态存储如何在容器集群里被调度和扩缩。读完你能理清 VTGate、vttablet 与 MySQL 分片三者的关系，理解「分片路由代理」这个抽象为什么能让应用继续写普通 SQL，也能看到 2018 年初 CNCF 对「有状态工作负载」的态度转折。

---

今天，[云原生计算基金会](https://www.cncf.io/)（CNCF）[技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）投票通过接纳 [Vitess](http://vitess.io/) 为第 16 个托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd、Linkerd、gRPC、CoreDNS、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF 和 Rook 并列。Vitess 以孵化级别（incubation-level）被接纳，依据 [CNCF Graduation Criteria v1.0](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

TOC 的毕业标准为每个 CNCF 项目规定了对应的成熟度：inception、incubating 或 graduated。作为孵化项目，Vitess 必须书面说明它已被至少三个独立终端用户在生产中成功使用、拥有数量健康的 committer，并展现出持续的、可观的贡献流。

Vitess 最初是 YouTube 的内部方案，用于应对海量存储的扩展问题；它是一个通过通用分片（generalized sharding）实现 MySQL 水平扩展的数据库编排系统。Vitess 把分片路由逻辑封装起来，使应用代码与数据库查询无需关心数据如何分布到多个分片。借助 Vitess，组织甚至可以在需求增长时拆分与合并分片，而切换步骤是原子的、只需几秒。BetterCloud、Flipkart、Quiz of Kings、Slack、Square Cash、Stitch Labs 和 YouTube 等公司在生产与部署的不同阶段使用 Vitess；Booking.com、GitHub、HubSpot、Slack 和 Square 等组织也是项目的活跃贡献者。

{{< figure src="/images/posts/cncf/017-cncf-host-vitess/01-flow.svg" caption="VTGate 是应用唯一的入口：它按 keyrange 把一条 SQL 翻译成「发给哪几个分片」，再把多分片结果聚合回去。应用侧连的仍然是单库单表的 MySQL，因此分片方案属于拓扑数据而非代码常量——这也是重新分片只需要一次数据搬迁加一次元数据切换的原因。" >}}

“Slack 正在对我们服务核心的 MySQL 基础设施做一次大规模迁移，”Slack 高级主任工程师 Michael Demmer 说，“驱动力是需要一套能随最大客户与功能需求增长的架构来扩展，同时又要维持稳定、高性能的服务——我们的服务每小时执行数十亿次 MySQL 事务。我们需要一个提供熟悉的、功能完整的 SQL 接口的方案，并且希望继续用 MySQL 作为后端存储，以保持我们的运维经验与熟练度。Vitess 在这个目标上是自然的选择，到目前为止它服务得很好。”

Vitess 自 2010 年起持续开发。最早的版本是一个连接代理，帮助争取一些余量（headroom）；随着时间推移，功能不断演进，工具与服务器也变得更高效、更容错、更易管理。这段迭代历程造就了今天的 Vitess：一个分布式、基于云的存储方案，同时具备关系型数据库的一些最佳特性。

“面对 YouTube 内部与外部的快速增长，我们必须拿出能越过曲线的东西，而不只是到处救火，”PlanetScale Data CTO、Vitess 联合创造者 Sugu Sougoumarane 说，“当我们最终定下 Vitess 最初的功能清单时，很明显我们面对的是所有成长型组织共有的问题。过去两年我们与 Kubernetes 的协作意味着，现在任何人都可以像 YouTube 那样运行 Vitess：在容器集群里动态扩展与调度。我们很期待与 CNCF 合作，把 Vitess 的能力进一步扩展。”

**主要特性：**

- 结合 MySQL 的重要特性与 NoSQL 数据库的可扩展性
- 让 MySQL 能跑在云上
- 云原生能力，例如支持自动故障转移/恢复、复制与滚动升级
- 支持垂直与水平分片，以及几乎无缝的动态重分片
- 支持多种分片方案，并可插入自定义方案
- 查询路由、改写与净化（sanitization）、黑名单、流式传输与去重
- Master 管理工具（处理 reparenting）
- 性能分析工具

**技术规格：**

- 后端组件用 Go 实现
- 持续在 Ubuntu 14.04（Trusty）与 Debian 8（Jessie）上测试；其他 Linux 发行版应当也可用
- 支持 MySQL 5.6、MariaDB 10.0 及更新的版本
- VTGate 服务器是应用连接 Vitess 的主入口
- 支持把数据备份到网络挂载（如 NFS）或 blob 存储

> 💡 **译注**：为什么「分片路由被封在代理层」这件事值得单独强调？传统做法是把分片键算进业务代码——应用自己算出 `user_id % 16`、自己决定连哪个库、自己把跨库查询拆开再拼起来。这条路径的代价不在写的时候，而在改的时候：分片数一变，所有写死的取模逻辑、所有 SQL、所有报表脚本都要跟着改一遍，于是「扩展」变成了一次全公司范围的代码冻结。Vitess 把这一层抽走后，分片方案是拓扑数据而不是代码常量，重分片就退化成一次数据搬迁加一次元数据切换——原子切换只需几秒，正是因为这个原因。代价是引入了一个必须高可用的代理层和一个额外的运维面，这也是后来 Vitess 的复杂度主要来源。

“要构建成功的云原生应用，开发者必须考虑管理存储的新方式，”云原生计算基金会 COO、Linux 基金会开发者关系副总裁 Chris Aniszczyk 说，“Vitess 是一个极好的例子，把已有的、流行的 MySQL 数据库桥接到云原生方式下进行扩展。”

开源项目 Vitess [最适合在容器化环境中运行](https://cloudplatform.googleblog.com/2015/03/scaling-MySQL-in-the-cloud-with-Vitess-and-Kubernetes.html)。以 Kubernetes 和 Google Kubernetes Engine 作为容器集群管理器，上手已经容易得多。在这个环境里，Vitess 提供一个可靠性、可扩展性与可管理性都更好的 MySQL 存储层；Kubernetes 负责把负载调度到计算集群的节点上、主动管理这些节点上的工作负载，并把组成应用的容器分组，便于管理与发现。此外，[配合 Kubernetes](https://vitess.io/blog/2016-03-10-percona-live-featured-talk-with-sugu-sougoumarane-vitess-the-complete-story/)，Vitess 甚至对底层云平台的选择也变得无关，从而提供无厂商锁定的云可移植性。

**值得注意的里程碑：**

- 105 位贡献者
- 5,413 个 GitHub star
- 15 个 release
- 13,733 次提交
- 707 个 fork

“云方案的一大优势是容易水平扩展，但涉及数据库这类有状态系统时，问题在于应用复杂度和运维开销往往会随实例数一起上升，”TOC 代表、本项目 sponsor Brian Grant 说，“像 Vitess 这样的云原生方案，把水平扩展的复杂度从应用开发者和数据库运维者身上抽象掉了。我们很高兴欢迎 Vitess 成为 CNCF 项目，因为我们正持续让更多类型的工作负载在云原生环境中运行起来。”

作为 CNCF 托管项目，Vitess 成为一个在技术利益上中立、与更广的 Linux 基金会一致的云原生基金会的一部分，从中获得项目治理、市场支持与社区推广方面的帮助。

更多关于 Vitess 的内容，可阅读 DZone 的 Launching Vitess: How to Run Youtube's MySQL Sharding Engine，或观看 Percona Live Open Source Database Conference 2017 上 [Vitess beyond YouTube](https://www.youtube.com/watch?v=57al_MMGr-Q) 场次的录像。你也可以读 Vitess 的[入门指南](http://vitess.io/getting-started/)，在 Kubernetes 上起步。

## 总结

- 这次接纳的分量不在「第 16 个」这个数字，而在成熟度定级：Incubating 要求至少三个独立终端用户在生产使用、committer 数量健康、贡献流持续，而 Vitess 全部满足且用户名单本身就是证据。
- 核心技术主张是「分片可运营」而非「分片可做」：拆分与合并加原子切换，意味着容量规划不必在第一天就押对分片数，这是它相对一次性分片方案的关键差异。
- 抽象的位置决定了代价在哪里：把路由封在 VTGate 里换来应用零改造，代价是多了一个必须高可用、需要单独监控和升级的组件层。
- 与 Kubernetes 的结合是双向的：Kubernetes 提供调度与弹性，Vitess 提供带状态的数据层，两者合起来才让「数据库也按容器方式运维」成立，也让云平台变得可替换。
- 阅读这类公告时要留意数字的口径：105 位贡献者 / 5,413 star / 15 个 release 都是 2018 年 2 月的快照，用来判断项目当时的体量，不是长期指标。
