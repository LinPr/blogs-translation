# 正式发布 ClickHouse Kubernetes Operator：规模化分析开箱即用

> 原文标题：Introducing the Official ClickHouse Kubernetes Operator: Seamless Analytics at Scale
> 原文链接：https://clickhouse.com/blog/clickhouse-kubernetes-operator
> 发布日期：2026-05-06
> 原文作者：Grisha Pervakov

---

## 核心要点

- 官方 **ClickHouse Kubernetes Operator** 正式发布，**Apache-2.0** 许可、开源、免费，用来在 Kubernetes 上管理开源版 ClickHouse 发行版。
- 它通过 **CRD** 扩展 Kubernetes API：声明 `ClickHouseCluster` 与 `KeeperCluster` 两个自定义资源，Operator 负责把实际状态收敛到期望状态，不必手写 Pod 和 Service。
- 开箱支持**分片 + 副本**的多节点集群、**ClickHouse Keeper** 部署、**垂直与水平扩缩容**、单次 manifest 变更完成配置与版本升级，以及不停查询的滚动更新。
- 设计上复用 ClickHouse Cloud 的生产经验：**以 Keeper 为唯一协调组件**（没有 "Keeper-less" 模式）、**默认数据库引擎为 Replicated Database**（因此不必在每条 DDL 里写 `ON CLUSTER`）、**每个副本一个 StatefulSet**（便于按副本做升级策略与细粒度控制）。
- ClickHouse ↔ Keeper 与 Client ↔ ClickHouse 之间都支持 **TLS/SSL**，并且 ClickHouse 与 Keeper 都提供**配置覆盖**能力。
- 安装只三步：先装 **cert-manager v1.19.2**（Operator 的 defaulting/validating webhook 需要它签发证书），再装 Operator（`kubectl` 或 Helm chart），最后 `kubectl apply` 一个 YAML 就能起两节点集群。

## 导读

这篇文章是一份产品发布说明，回答的是"在 Kubernetes 上跑 ClickHouse 到底难在哪、官方给了什么解法"。难点很具体：ClickHouse 是有状态的高性能数据库，扩缩容、Pod 重启后的数据持久性、以及不丢查询的升级，都不是普通无状态应用那套 Deployment 滚动更新能覆盖的。Operator 的思路是把这些运维知识固化进 CRD 控制器——你只描述期望的副本数、存储、Keeper 引用，剩下的由它来做。文章给出了关键的设计取舍（为什么选 Keeper、为什么默认 Replicated Database、为什么每个副本单独一个 StatefulSet），然后是一段可以直接复制的三步上手流程。读完你可以判断这个 Operator 是否适合你的场景，并能在几分钟内跑起第一个集群。

在 ClickHouse，我们的使命一直是让实时分析触手可及、快如闪电。随着越来越多的社区成员转向云原生架构，一种健壮、自动化的方式来在 Kubernetes 上管理开源 ClickHouse 发行版的需求变得非常明确。

今天我们非常激动地宣布官方 ClickHouse Kubernetes Operator 发布——现已可用、开源（Apache-2.0 许可）、对所有人免费。

## **为什么需要 Kubernetes Operator？**

在 Kubernetes 上运行像 ClickHouse 这样的有状态、高性能数据库会带来独特的挑战：水平与垂直扩缩容、保证 Pod 重启期间的数据持久性、以及执行无感的升级。

ClickHouse Operator 通过扩展 Kubernetes API 来简化这些任务。它让你用便捷的自定义资源定义（CRD）来管理复杂的 ClickHouse 集群。不必手动配置 Pod 与 Service，你只需描述期望状态，Operator 会处理其余的事。

## **关键特性**

* **自动化集群供给：** 几分钟内部署一个带分片与副本、可用于生产的多节点集群。
* **支持 ClickHouse Keeper：** 部署并管理 ClickHouse Keeper。
* **垂直与水平扩缩容：** 轻松调整 CPU / Memory 资源，或以最小的停机时间给集群增加新分片。
* **配置管理：** 用一次 manifest 变更安全地更新配置与 ClickHouse 版本。Operator 会管理执行顺序，确保新的配置参数只下发到已更新的 Pod，从而消除版本与配置不匹配导致服务中断的风险。
* **无缝升级：** 对新的 ClickHouse 版本执行滚动更新，而不丢弃查询。

## **设计取舍**

在实现这个 Operator 时，我们想复用 ClickHouse Cloud 的生产经验，并建立在久经验证、可靠的功能之上。所以我们：

* 依赖 ClickHouse Keeper 做协调——它是内建的，你不需要单独跑 ZooKeeper，也没有所谓"无 Keeper"模式需要操心。这篇[文章](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp)介绍了它的好处。
* 把 Replicated 设为默认数据库引擎。DatabaseReplicated 从我们业务一开始就在支撑 ClickHouse Cloud，已证明了它的可靠性与便利性。所以我们在 Operator 里也用它，这个选择很自然。它免去了在你发给数据库的每条 DDL 查询里都写 `ON CLUSTER` 子句的需要。
* 每个副本一个 StatefulSet。这个关键决定让我们能实现不同的升级策略，并对每个副本（例如它运行的版本、它的配置等）做细粒度控制。
* 为 ClickHouse ↔ Keeper 以及 Client ↔ ClickHouse 的通信提供 TLS/SSL 加密。
* 为 ClickHouse 与 Keeper 都提供配置覆盖。

总的来说，我们的核心原则是保持简单。如果某件事能在 ClickHouse 这一侧用 C++ 实现，那就应该在那里实现。这让 Operator 成为 ClickHouse 已有能力之上的一层非常薄的封装。

> 💡 **译注**：为什么"每个副本一个 StatefulSet"是个关键决定？如果用一个 StatefulSet 管所有副本，Kubernetes 只能整批滚动更新，你无法让副本 0 先升到新版本、观察一段时间、再升副本 1。拆成每副本一个 StatefulSet 之后，Operator 可以自己编排顺序与批次，在升级过程中保留一部分旧版本副本继续服务查询——这正是"不丢查询的滚动更新"能实现的前提。

## **上手：你的第一个集群**

跑起来就像应用几个 YAML 文件一样简单。

**1. 安装 cert-manager**

Operator 使用 defaulting 与 validating webhook 来保证自定义资源（CR）对象的合法性。它需要 cert-manager 来签发证书。

```bash
# Using kubectl
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.19.2/cert-manager.yaml
```

```bash
# Or using helmchart
helm install cert-manager --create-namespace --namespace cert-manager oci://quay.io/jetstack/charts/cert-manager --set crds.enabled=true --version v1.19.2
```

**2. 安装 Operator**

```bash
# Using kubectl
kubectl apply -f https://github.com/ClickHouse/clickhouse-operator/releases/latest/download/clickhouse-operator.yaml
```

```bash
# Or our helmchart
helm install clickhouse-operator --create-namespace -n clickhouse-operator-system oci://ghcr.io/clickhouse/clickhouse-operator-helm
```

**3. 部署一个简单集群** 下面是一个用于部署两节点集群的自定义资源（CR）基础示例：

YAML CR

```yaml
apiVersion: clickhouse.com/v1alpha1
kind: KeeperCluster
metadata:
  name: sample
spec:
  replicas: 3
  dataVolumeClaimSpec:
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 10Gi
---
apiVersion: clickhouse.com/v1alpha1
kind: ClickHouseCluster
metadata:
  name: sample
spec:
  replicas: 2
  dataVolumeClaimSpec:
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 10Gi
  keeperClusterRef:
    name: sample
```

## **我们对开源的承诺**

我们相信，用来管理 ClickHouse 的工具应该和数据库本身一样开放。这个 Operator 免费使用。我们邀请社区贡献代码、报告 bug，并帮助我们塑造云原生 ClickHouse 的路线图。

## **加入对话**

我们很想听到你的反馈！

* **向 GitHub issue 提交特性请求：** [https://github.com/ClickHouse/clickhouse-operator/issues](https://github.com/ClickHouse/clickhouse-operator/issues)
* **Slack：** 加入 operator 的 slack 频道 [https://clickhousedb.slack.com/archives/C0ABN03GJA1](https://clickhousedb.slack.com/archives/C0ABN03GJA1)
* **文档：** [https://clickhouse.com/docs/clickhouse-operator/overview](https://clickhouse.com/docs/clickhouse-operator/overview)
* **邮件列表：** operator@clickhouse.com

祝你扩展顺利！

---

## 总结

- **它管的是开源版 ClickHouse 发行版，不是 ClickHouse Cloud**：Operator 的定位是让自管理的 K8s 部署获得接近 Cloud 的运维体验，两者并不互斥——你仍然要自己负责节点、存储与网络。
- **两个 CRD，边界很清楚**：`KeeperCluster` 管协调层、`ClickHouseCluster` 管数据层，后者用 `keeperClusterRef` 指向前者。这个拆分意味着 Keeper 可以被多个 ClickHouse 集群共享，也可以独立扩缩容。
- **默认 Replicated Database 是最省事的决定，也改变了 DDL 习惯**：因为它接管了元数据复制，你写的 DDL 不再需要 `ON CLUSTER`。但从其他部署方式迁过来时要留意——依赖 `ON CLUSTER` 的脚本在这里会多此一举，而某些依赖 `ReplicatedMergeTree` 显式配置的做法也要相应调整。
- **安装前置条件不要跳过**：cert-manager 是硬依赖，不是可选项。Operator 的 webhook 需要它签发证书来做 CR 的合法性校验，跳过这一步会导致 CR 被拒绝或 Operator 无法启动。
- **示例里的 `KeeperCluster` 是 3 副本、`ClickHouseCluster` 是 2 副本**：这是典型的最小可用配置——协调层需要奇数副本做 Raft 仲裁，数据层 2 副本提供冗余；生产环境要按分片数与副本因子重新规划。
- **配置与版本必须一起升**：文中特别强调 Operator 会保证新配置只下发到已更新的 Pod。这提示了一个反向的坑——如果你绕过 Operator 手工改 Pod 配置，这个顺序保证就失效了，版本与配置不匹配可能直接导致启动失败。
