# 庆祝 Kubernetes 十周年：数据库 operator 的演进史

> 原文标题：Celebrating 10 years of Kubernetes: the evolution of database operators
> 原文链接：https://www.cncf.io/blog/2024/06/28/celebrating-10-years-of-kubernetes-the-evolution-of-database-operators/
> 发布日期：2024-06-28

---

## 核心要点

- Kubernetes 于 2014 年 6 月开源、2015 年 7 月发布 v1.0，但早期版本只支持无状态应用，数据库这类有状态负载跑不上去。
- 2016 年是两个转折点：CoreOS 提出 operator 概念，StatefulSet 提供稳定网络标识与持久存储，有状态负载才真正有了落脚点。
- 2017–2020 年数据库 operator 密集出现：CrunchyData PostgreSQL（2017.03）、Oracle MySQL、Zalando Postgres、Couchbase、ClickHouse、Cassandra、Percona 系列、MongoDB 官方 Operator。
- 2021–2022 年生态开始分层：StackGres、KubeGres 出现，EDB 开源 CloudNativePG，PostgreSQL 高可用成为独立赛道。
- CNCF 数据显示 84% 的组织正在使用或评估 Kubernetes，70% 在生产环境运行有状态应用。
- 2020 年成立的 Data on Kubernetes Community（DoKC）与 SIG Storage 等小组共同产出了 Data on Kubernetes 白皮书。

## 导读

这是一篇为 Kubernetes 十周年而写的回顾，视角选得很具体：不看编排能力本身，只看「数据库怎么在 Kubernetes 上跑起来」这一条线。文章按年份列出关键节点，从 2014 年只支持无状态应用，到 2016 年 operator 与 StatefulSet 两个基石出现，再到 2017 年后各家厂商的 operator 陆续落地，最后落到采用率数据与社区组织化。读完后你能拿到一条可直接用于内部分享的时间线，也能理解为什么「数据库上 K8s」这件事花了将近十年才变成常态。

---

自 2014 年 6 月发布以来，Kubernetes 彻底改变了容器编排，重塑了应用的托管与扩缩容方式。Data on Kubernetes Community（DoKC）制作了一张信息图，用来庆祝 Kubernetes 十周年，并突出展示关键里程碑以及社区在「管理有状态应用的 operator」演进上的贡献。这张信息图由 DoKC 的多位成员协作完成：Sergey Pronin、Robert Hodges、Gabriele Bartolini、Chris Malarky、[Mark Kember](mailto:mark.kember@onebite.co.uk)、[Paul Au](mailto:paul@constantia.io) 和 [Luciano Stabel](mailto:luciano.stabel@percona.com)。

下图把这条演进线索按时间排开：

{{< figure src="/images/posts/cncf/859-celebrating-10-years-of-kubernetes-the-evolution-of-database-operators/01-evolution.svg"
    caption="数据库 operator 的十年演进：2016 年的 operator 概念与 StatefulSet 是分水岭，此前的 Kubernetes 无法承载有状态负载。" >}}

**早期与关键发展**

- **2014 年**：Kubernetes 由 Google 以开源容器编排平台的形式推出。最初的 1.0 版本于 2015 年 7 月发布，支持无状态应用，但不支持数据库这类有状态负载。
- **2015 年**：Kubernetes 1.1 带来性能升级和新特性。但数据与存储管理仍不成熟。
- **2016 年**：CoreOS 提出了 operator 概念，极大简化了复杂应用（包括 Kubernetes 上的数据库）的部署与管理。同年 StatefulSet 也被引入，提供稳定的网络标识与持久存储——这两点对数据库管理至关重要。

> 💡 **译注**：为什么 2016 年要同时等来 operator 和 StatefulSet 才算分水岭？因为两者解决的是不同层面的问题：StatefulSet 让 Pod 有了稳定的身份（序号、DNS 名）和独立的持久卷，数据库实例重启后还能找到自己的数据；operator 则把「人怎么运维这个数据库」编码成控制器循环，让扩缩容、主从切换、备份这些操作可以声明式表达。少了前者，实例无法稳定寻址；少了后者，一切运维仍要人工介入。这也是为什么早期在 Kubernetes 上跑数据库的方案大多是「能跑但不敢用」。

**数据库 operator 与社区创新**

**2017 年**：

- 面向 PostgreSQL 的 [CrunchyData Operator](https://www.crunchydata.com/news/crunchy-postgresql-10-for-kubernetes) 首个版本于 2017 年 3 月发布

**2018 年**：

- **MySQL Operator**：由 Oracle 推出。
- [Zalando Postgres Operator](https://github.com/zalando/postgres-operator/releases/tag/v1.0.0)
- [Couchbase](https://docs-archive.couchbase.com/operator/1.0/release-notes.html) Autonomous Operator。

**2019 年**：

- ClickHouse 与 **Cassandra Operators** 发布。
- [Percona](https://www.percona.com/software/percona-operators) 推出了自己的一套 Kubernetes Operator，用于管理 MySQL 与 MongoDB 的 Percona Server 实例，提升了 Kubernetes 环境下的数据库管理能力。

**2020 年**：

- **MongoDB Operator**：由 MongoDB Inc. 开发。

**2021 年**：

- [StackGres](https://gitlab.com/ongresinc/stackgres/-/releases?after=eyJyZWxlYXNlZF9hdCI6IjIwMTktMTAtMTggMTk6MjM6MjUuNTg2MDIzMDAwICswMDAwIiwiaWQiOiIxMDI1NjY3In0) 与 [KubeGres](https://github.com/reactive-tech/kubegres)

**2022 年**：

- [CloudNativePG 由 EDB 开源](https://www.enterprisedb.com/blog/introducing-cloudnativepg-new-open-source-kubernetes-operator-postgres)

**社区成长与协作努力**

到 2020 年，Data on Kubernetes Community（DoKC）成立，主要目标是围绕在 Kubernetes 上运行数据密集型应用展开协作、分享最佳实践。

此后，聚焦存储、大数据与应用场景的 Kubernetes 特别兴趣小组（SIG）成为关键的协作工作组。这些小组产出了有价值的资料，例如与 CNCF Storage TAG 合作编写的 [Data on Kubernetes 白皮书](https://github.com/cncf/tag-storage/blob/master/data-on-kubernetes-whitepaper/data-on-kubernetes-whitepaper-databases.md)。

**采用与影响**

据 CNCF 的数据，84% 的组织正在使用或评估 Kubernetes，70% 在生产环境中运行有状态应用。随着时间推移，用户与容器数量持续增加，这一点可以从贡献者数量增长、云原生技术采用面扩大，以及 Kubernetes 上处理有状态应用的用例变多看出来。

**展望未来**

在我们庆祝 Kubernetes 十周年之际，数据库的集成本身仍在社区协作与技术进步的推动下持续演进。Percona Everest 就是一个很好的例子。Percona Everest 不只是一个面向数据库的 Kubernetes Operator，它代表了 Kubernetes 上数据库的未来。它提供了一种简便的方式，在云端 Kubernetes 集群上运行任意类型的数据库，并且完全开源。想试试吗？欢迎访问我们的 [GitHub 仓库](https://github.com/percona/everest)，如果觉得有用就给我们点个星。任何反馈或意见，都可以在我们的 [Percona Everest 论坛](https://forums.percona.com/c/percona-everest/81)留言。

想了解更多细节，欢迎到 [Data on Kubernetes Community](https://dok.community) 探索 Kubernetes 生态的丰富历史与持续进展，并加入关于 Kubernetes 上数据库管理未来的讨论。

---

## 总结

- **时间线是这条演进的主轴**：2014–2015 只支持无状态，2016 年 operator + StatefulSet 补齐两处缺口，2017 年后各数据库厂商陆续入场。
- **两个技术前提缺一不可**：StatefulSet 解决「实例身份与存储持久化」，operator 解决「运维知识代码化」；只具备其中一个，生产环境都不敢真正把数据库搬上去。
- **厂商格局值得注意**：PostgreSQL 赛道最拥挤（CrunchyData、Zalando、StackGres、KubeGres、CloudNativePG、Percona），MySQL 与 MongoDB 由官方或 Percona 主导，ClickHouse、Cassandra 属专项 operator。
- **采用率是结论性证据**：84% 使用或评估 Kubernetes、70% 在生产跑有状态应用，说明「数据库不适合 K8s」的旧判断已经过时。
- **本文立场**：这是 CNCF Ambassador 的客座文章，结尾推荐了 Percona 自家的 Percona Everest，读时注意区分历史事实与产品推广。
