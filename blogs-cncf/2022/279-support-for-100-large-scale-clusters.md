# 支持 100 个大规模集群：Karmada 测试报告

> 原文标题：Support for 100 Large-Scale Clusters: Test Report on Karmada
> 原文链接：https://www.cncf.io/blog/2022/11/29/support-for-100-large-scale-clusters/
> 发布日期：2022-11-29

---

## 核心要点

- Karmada 在实测中同时纳管 100 个集群、单集群 5k 节点 / 20k Pod，合计 50 万节点、200 万 Pod，API 调用延迟与资源分发延迟均满足自定的 SLI/SLO。
- 资源分发 P99 延迟：Push 模式 1298ms、Pull 模式 989ms，都低于 2000ms 的 SLO；调度（cluster_schedule）P99 仅 32ms。
- Karmada 1.3 相比 1.2 在大规模场景下内存占用降低 85%、CPU 占用降低 32%；Pull 模式在内存上优势更明显。
- 单个集群的规模与多集群系统相关但**不是**可扩展性的限制因素：控制面资源数取决于多集群应用的数量，而非成员集群数量。
- 两种模式的分工：Push 适合公有云上的 Kubernetes 集群，Pull 覆盖私有云与边缘场景；Pull 模式下 apiserver 请求量约等于集群数 × agent 配置，需要相应调高 `--max-requests-inflight` 与 etcd 配额。
- 集群注册延迟在 5k 节点集群上 P99 为 6904ms（含 agent 安装与资源建模），禁用集群资源建模后可降到 2000ms 以内且与集群规模无关。

## 导读

多集群系统的「能撑多大」很难用一句话回答，因为集群数量、API 对象数量、单集群规模三者互相牵制。这份报告的价值在于把度量维度、SLI/SLO 定义、测试工具链和实测数据摊开写清楚，而不是只报一个峰值数字。结论是 Karmada 可以用 100 个 5k 节点的集群跑满 200 万 Pod，并且给出了 Push/Pull 两种模式在延迟与资源消耗上的取舍依据——后者对准备上生产的人比峰值数字更有用。

---

## 摘要（TL;DR）

云原生实现的规模与复杂度不断增长，组织在如何高效、可靠地管理大规模资源池以满足日益增长的需求上面临挑战。云领域的玩家曾尝试通过定制原生 Kubernetes 组件来横向扩展单集群，这让单集群的运维变得复杂、让集群升级路径变得模糊，更不用说其他诸多问题。这正是多集群技术登场的地方：它们可以横向扩展资源池，而不必侵入式地修改每一个单集群，同时降低运维成本。

Karmada 的流行正让用户开始关注它的可扩展性与大规模部署能力。因此我们对 Karmada 开展了一次大规模测试，以获得 Karmada 管理多个 Kubernetes 集群的基线性能指标。**对以 Karmada 为代表的多集群系统而言，单个集群的规模并不是限制其可扩展性的因素。** 为此我们参照 **Kubernetes 大规模集群的标准配置与真实落地实践**，测试了 Karmada 同时管理 100 个 Kubernetes 集群（每个集群 5k 节点、20k Pod）的能力。受环境与工具所限，本次测试并非为压测 Karmada 而设计，而是针对生产中的典型多集群场景使用 Karmada。测试结果表明，Karmada 可以**稳定支持 100 个大规模集群**，同时接入 50 万个节点、运行超过 200 万个 Pod。

本文将介绍测试所用的指标、如何开展大规模测试，以及我们如何实现节点与集群的海量连接。

## 背景

云计算正进入多云与分布式云的新阶段。据知名分析公司 Flexera 的调查，超过 93% 的企业在同时使用多家云厂商的服务。单个 Kubernetes 集群受容量与故障恢复能力所限，无法支撑服务按期望的分布式形态运行，尤其当组织希望走向全球化时。混合云或多公有云架构有助于避免厂商锁定或优化成本。Karmada 的用户也在其多集群部署中要求大规模节点与应用管理能力。

## Karmada 简介

Karmada（Kubernetes Armada）是一个 Kubernetes 管理系统，让你无需修改应用即可跨多个 Kubernetes 集群与多云运行云原生应用。通过使用 Kubernetes 原生 API 并提供高级调度能力，Karmada 实现了真正开放的多云 Kubernetes。

Karmada 旨在为多云与混合云场景下的多集群应用管理提供开箱即用的自动化，关键特性包括集中式多云管理、高可用、故障恢复与流量调度。

Karmada 控制面由以下组件构成：

- Karmada API Server
- Karmada Controller Manager
- Karmada Scheduler

ETCD 存储 Karmada API 对象，API Server 是所有其他组件通信的 REST 端点，Karmada Controller Manager 则基于你通过 API server 创建的 API 对象执行操作。

Karmada Controller Manager 运行各类 controller，这些 controller 监听 Karmada 对象，然后与下层集群的 API server 通信，创建常规的 Kubernetes 资源。

下图示意控制面组件与成员集群之间的连接方式：

{{< figure src="/images/posts/cncf/279-support-for-100-large-scale-clusters/01-karmada-arch.svg"
    caption="Karmada 控制面继承 Kubernetes 的分层：apiserver 是唯一入口，etcd 存 API 对象，controller-manager 与 scheduler 通过 apiserver 读写并下发给成员集群。Push 模式由控制面直连成员集群 apiserver，Pull 模式则由成员侧的 karmada-agent 反向拉取。" >}}

## 多集群可扩展性的维度与阈值

多集群系统的可扩展性并不只指集群数量，即 Scalability != #Num of Clusters。它包含多个度量维度。脱离其他维度只谈集群数量是没有意义的。

我们**按优先级**用以下三个维度描述多集群系统的可扩展性：

1. 集群数量（Num of Clusters）：集群数量是衡量多集群系统资源池规模与可扩展性最直接、最重要的维度。在其他维度不变的情况下，系统能接入的集群越多，资源池越大、承载能力越强。
2. 资源数量（API 对象，Num of Resources）：对多集群系统的控制面而言，存储并非无限，控制面上创建的 API 对象数量与总体积受控制面存储限制，这也是制约多集群系统资源池规模的重要维度。这里的 API 对象不仅指分发到成员集群的资源模板，还包括集群调度策略、多集群服务等资源。
3. 集群规模（Cluster Size）：集群规模是衡量多集群系统资源池规模时不可忽视的维度。一方面，在集群数量相同时，单集群规模越大，整个多集群系统的资源池越大。另一方面，多集群系统的上层特性依赖系统对集群的资源画像，例如在调度过程中，目标集群的资源状态是不可或缺的因素。**综上，单集群规模与多集群系统密切相关，但不是其限制因素。** 用户可以通过优化原生 Kubernetes 组件来扩容单集群，从而扩大整个多集群系统的资源池，但这并不是衡量多集群系统性能的重点。本次测试参照 Kubernetes 的[大规模集群标准配置](https://kubernetes.io/docs/setup/best-practices/cluster-large/)，并结合测试工具的性能，来确定贴近真实生产环境的被测集群规模。在集群资源中，节点与 Pod 是最重要的两类：节点是计算、存储等资源的最小载体，Pod 数量代表集群的应用承载能力。实际上单集群的 API 对象还包括 Service、ConfigMap、Secret 等常见对象，引入这些变量会让测试过程更复杂，因此本次测试不过多关注上述变量。
   - 节点数量（Num of Nodes）
   - Pod 数量（Num of Pods）

对多集群系统而言，Kubernetes 集群不可能在满足 SLIs/SLOs 的同时无限制地扩展资源对象。各维度是相互作用的：一个维度权重上升，其余维度权重就下降。以 #Num of Clusters 与 #Num of Nodes 两个维度为例：从 100 个集群各 5k 节点扩展到各 10k 节点，或者在保持单集群规模不变的情况下扩展到 200 个集群，其他维度的规格必然会受影响。要测试所有场景需要巨大的工作量。本次测试聚焦典型场景，在满足 SLIs/SLOs 的基础上实现了对 100 个集群、每集群 5k 节点与 20k Pod 的接入与管理。

## SLIs/SLOs

可扩展性与性能是多集群联邦的重要特性。作为多集群联邦的使用者，我们期望上述两方面的服务质量得到保证。在开展大规模性能测试之前，需要先定义度量指标。参考 Kubernetes 社区的 SLI（Service Level Indicator）/SLO（Service Level Objectives）以及多集群的典型应用，Karmada 社区定义了如下 SLI/SLO 来衡量多集群联邦的服务质量。

1. API 调用延迟

| **状态** | **SLI** | **SLO** |
| --- | --- | --- |
| 官方 | 最近 5 分钟内对单个资源对象的变更类 API 调用（含 POST、PUT、DELETE、PATCH）的 P99 延迟 | P99 <= 1s |
| 官方 | 最近 5 分钟内非流式只读 API 调用（含 GET 与 LIST）的 P99 延迟 | (a) Scope=resource，P99 <= 1s；(b) Scope=namespace 或 Scope=cluster，P99 <= 30s |

2. 资源分发延迟

| **状态** | **SLI** | **SLO** |
| --- | --- | --- |
| 官方 | 用户在联邦控制面提交资源模板并下发策略后，从资源在成员集群上创建完成所经历的 P99 延迟，不计控制面与成员集群之间的网络抖动 | P99 <= 2s |

3. 集群注册延迟

| **状态** | **SLI** | **SLO** |
| --- | --- | --- |
| WIP | 从集群注册到联邦控制面，到控制面能够采集到其状态所经历的 P99 延迟 | 待定 |

4. 资源用量

| **状态** | **SLI** | **SLO** |
| --- | --- | --- |
| WIP | 在注册一定数量集群后，集群联邦为维持正常运行所需的资源用量 | 待定 |

## 说明：

1. 度量指标不考虑控制面与成员集群之间的网络波动，也不考虑集群内部的 SLO。
2. 资源用量是多集群系统非常重要的指标，但各系统提供的上层服务不同，资源需求也不同，我们在此不做硬性约束。
3. 集群注册延迟包含从集群注册到控制面，到集群变为可用状态的时长。它依赖控制面获取集群状态的方式。

## 测试工具

### ClusterLoader2

ClusterLoader2 是一个开源的 Kubernetes 集群性能测试工具。它可以测试 Kubernetes 的 SLIs/SLOs 以检查集群是否满足服务质量标准，也能对数据做可视化，用于定位集群问题与优化集群性能。测试结束后，用户会得到一份包含详细测试结果的性能报告。但 ClusterLoader2 是为单个 Kubernetes 集群定制的测试工具，在多集群场景下无法获取所有集群的资源。这里我们只使用 ClusterLoader2 来分发资源。

### Prometheus

Prometheus 是一个系统与服务监控系统。它按给定间隔从配置的目标采集指标、评估规则表达式、展示结果，并在观察到特定条件时触发告警。在分析 ClusterLoader2 处理指标的过程之后，我们使用 Prometheus 按特定查询语句监控控制面的各项指标。

### Kind

Kind 是一个用 Docker 容器作为「节点」来运行本地 Kubernetes 集群的工具。为了测试 Karmada 的应用分发能力，我们需要一个真实的单集群控制面来管理由联邦控制面分发出去的应用。Kind 能在节省资源的同时模拟真实集群。

### Fake-kubelet

Fake-kubelet 是一个用于模拟任意数量节点并在这些节点上维持 Pod 的工具。与 Kubemark 相比，fake-kubelet 只做维持节点与 Pod 的最小工作，非常适合模拟大量节点与 Pod 来对控制面做压力测试。

**本次测试的集群部署方案**

Kubernetes 控制面部署为单 master 节点，etcd、kube-apiserver、kube-scheduler 与 kube-controller 均以单实例部署。Karmada 控制面组件部署在 Kubernetes master 节点上，同样全部为单实例。Kubernetes 控制面与 Karmada 控制面的组件都运行在高性能节点上且不限制资源。我们通过 kind 模拟单 master 集群，并通过 fake-kubelet 模拟集群中的工作节点。

### 测试环境信息

控制面操作系统版本

Ubuntu 18.04.6 LTS (Bionic Beaver)

Kubernetes 版本

Kubernetes v1.23.10

Karmada 版本

Karmada v1.3.0-4-g1f13ad97

Karmada 控制面节点配置

- CPU

```
Architecture:        x86_64
CPU op-mode(s):      32-bit, 64-bit
Byte Order:          Little Endian
CPU(s):              64
On-line CPU(s) list: 0-63
Thread(s) per core:  2
Core(s) per socket:  16
Socket(s):           2
NUMA node(s):        2
Vendor ID:           GenuineIntel
CPU family:          6
Model:               85
Model name:          Intel(R) Xeon(R) Gold 6266C CPU @ 3.00GHz
Stepping:            7
CPU MHz:             3000.000
BogoMIPS:            6000.00
Hypervisor vendor:   KVM
Virtualization type: full
L1d cache:           32K
L1i cache:           32K
L2 cache:            1024K
L3 cache:            30976K
NUMA node0 CPU(s):   0-31
NUMA node1 CPU(s):   32-63
```

- 内存

```
Maximum Capacity: 512 GB
```

- 磁盘

```
Disk /dev/vda: 200 GiB, 214748364800 bytes, 419430400 sectors
```

**组件参数配置**

1. karmada-apiserver

```
--max-requests-inflight=2000
--max-mutating-requests-inflight=1000
```

2. karmada-aggregated-server

```
--kube-api-qps=200
--kube-api-burst=400
```

3. karmada-scheduler

```
--kube-api-qps=200
--kube-api-burst=400
```

4. karmada-controller-manager

```
--kube-api-qps=200
--kube-api-burst=400
```

5. karmada-agent

```
--kube-api-qps=40
--kube-api-burst=60
```

6. karmada-etcd

```
--quota-backend-bytes=8G
```

### 测试执行

在使用 ClusterLoader2 执行性能测试之前，我们通过配置文件定义了测试策略。所用配置文件可在 <https://karmada.io/docs/next/developers/performance-test-setup-for-karmada> 获取。

下表描述详细的 Kubernetes 资源配置：

| **最大值类型** | **最大值** |
| --- | --- |
| 集群数量 | 100 |
| Pod 数量 | 2000000 |
| 每集群节点数 | 5000 |
| 每集群 Pod 数 | 20000 |
| 每集群 Namespace 数 | 20 |
| 每 Namespace Pod 数 | 1000 |

测试方法与流程的细节见以下链接：

<https://github.com/kubernetes/perf-tests/blob/master/clusterloader2/docs/GETTING_STARTED.md>

### 测试结果

APIResponsivenessPrometheus：

集群注册延迟：

| **指标** | **P50(ms)** | **P90(ms)** | **P99(ms)** | **SLO** |
| --- | --- | --- | --- | --- |
| cluster_register | 5356 | 6125 | 6904 | N/A |

**注意**：Karmada 的 Pull 模式适用于私有云场景。与 Push 模式相比，成员集群侧多了一个名为 karmada-agent 的组件，它会拉取用户提交的应用并在本地运行。在 Pull 模式的集群注册过程中，延迟会包含 karmada-agent 在成员集群中的安装时间。当 karmada-agent 的镜像已就绪时，延迟取决于单集群内 Pod 的启动延迟。本文不对 Pull 模式的该指标做过多描述。

资源分发延迟：

| **指标** | **P50(ms)** | **P90(ms)** | **P99(ms)** | **SLO** |
| --- | --- | --- | --- | --- |
| cluster_schedule | 12 | 15 | 32 | N/A |
| resource_distribution(Push) | 706 | 899 | 1298 | 2000 |
| resource_distribution(Pull) | 612 | 881 | 989 | 2000 |

## Push 模式

Etcd 延迟：

资源用量：

（原文此处为监控图表，从略。）

## Pull 模式

Etcd 延迟：

资源用量：

（原文此处为监控图表，从略。）

成员集群中的 karmada-agent 在管理 5k 节点与 2w Pod 时消耗 40m CPU（cores）与 266Mi 内存（bytes）。

## 结论与分析

从上述测试结果看，API 调用延迟与资源分发延迟均满足上文 SLIs/SLOs，整个过程系统消耗的资源也在可控范围内。因此 Karmada 可以**稳定支持 100 个大规模集群**，运行超过 50 万个节点与 200 万个 Pod。在生产中，Karmada 能有效支撑数百个大型集群的管理。下面我们逐项分析各指标的数据。

## 资源模板与策略

Karmada 使用 Kubernetes 原生 API 作为联邦资源模板，并使用可复用的 Policy API 表达集群调度策略。这让 Karmada 能与 Kubernetes 生态集成，并大幅减少控制面上的资源数量。基于此，控制面的资源数量不取决于控制面上有多少集群，而取决于有多少多集群应用。

Karmada 的架构继承了 Kubernetes 的简洁性与可扩展性。作为控制面入口的 karmada-apiserver 就相当于 Kubernetes 中的 kube-apiserver，你可以在多集群场景中沿用单集群配置所需的参数来优化该组件。

在整个资源分发过程中，API 调用延迟都处于合理区间。

## 集群注册与资源分发

在 Karmada 1.3 中，我们提供了基于 Bootstrap token 注册 Pull 模式集群的能力，这不仅简化了集群注册流程，也便于访问控制。无论 Push 还是 Pull 模式，都可以用 karmadactl CLI 完成集群注册。与 Push 模式不同，Pull 模式会在成员集群上运行一个名为 karmada-agent 的组件。

上文的集群注册延迟包含控制面成功采集成员集群状态的延迟。在集群生命周期管理过程中，Karmada 会采集集群版本、API 启用情况以及集群是否在线或健康。此外，Karmada 会获取集群的资源用量来对集群建模，以便调度器更好地选择目标集群。这种情况下，集群注册延迟取决于集群规模。本文展示的是加入一个 5000 节点集群直至其就绪的延迟。你可以[禁用集群资源建模](https://karmada.io/docs/next/userguide/scheduling/cluster-resources#disable-cluster-resource-modeling)，这样集群注册延迟将与集群规模无关，并低于 2000ms。

无论使用 Push 还是 Pull 模式，Karmada 分发资源到成员集群的速度都很快。唯一的区别在于：Push 模式下由控制面的 karmada-controller-manager 负责所有集群资源的分发，而 Pull 模式下 karmada-agent 只负责一个集群。因此在资源分发高并发时，相同配置下 Pull 模式会比 Push 模式略快。此外，你可以调整 karmada-controller-manager 的 `--concurrent-work-syncs` 参数来提升性能。

## Push 模式与 Pull 模式的资源用量

在 Karmada 1.3 中，我们做了大量工作来降低管理大规模集群时 Karmada 的资源消耗。与 1.2 版本相比，Karmada 1.3 在大规模场景下内存消耗降低 **85%**、CPU 消耗降低 **32%**。总体而言，Pull 模式在内存使用上有明显优势，其余资源消耗相近。

Push 模式下，控制面的主要资源消耗集中在 karmada-controller-manager，karmada-apiserver 压力不大。

从 karmada-apiserver 的 qps 与 karmada-etcd 的请求延迟可以看出，对 karmada-apiserver 的请求数保持在较低水平。Push 模式下所有请求都来自控制面的 karmada-controller-manager，你可以通过配置 karmada-controller-manager 的 `--kube-api-qps` 与 `--kube-api-burst` 把请求控制在某个阈值内。

Pull 模式下，控制面的主要资源消耗集中在 karmada-apiserver，而不是 karmada-controller-manager。

从 karmada-apiserver 的 qps 与 karmada-etcd 的请求延迟可以看出，对 karmada-apiserver 的请求数保持在较高水平。Pull 模式下，每个成员集群的 karmada-agent 都需要与 karmada-apiserver 维持长连接。很容易得出结论：对 karmada-apiserver 的请求数将是 karmada-agent 中配置的 N 倍（N = 集群数量）。因此在大量 Pull 模式集群的场景下，我们建议调高 karmada-apiserver 的 `--max-requests-inflight`、`--max-mutating-requests-inflight` 以及 karmada-etcd 的 `--quota-backend-bytes`，以提升控制面的吞吐。

现在 Karmada 提供了名为[集群资源建模](https://karmada.io/docs/next/userguide/scheduling/cluster-resources)的能力，可基于空闲集群资源在动态副本分配场景中做调度决策。在资源建模过程中，它会从 Karmada 管理的所有集群采集节点与 Pod 信息，这在大规模场景下会带来相当大的性能负担。如果你不使用该能力，可以[禁用集群资源建模](https://karmada.io/docs/next/userguide/scheduling/cluster-resources#disable-cluster-resource-modeling)以进一步降低资源消耗。

下图对比两种模式下控制面的压力落点：

{{< figure src="/images/posts/cncf/279-support-for-100-large-scale-clusters/02-push-vs-pull.svg"
    caption="Push 模式下控制面的压力集中在 karmada-controller-manager（它要替所有集群发请求）；Pull 模式下压力前移到 karmada-apiserver（每个 member 的 agent 各占一条长连接），因此两者的调优参数完全不同。" >}}

## 总结与展望

根据对测试结果的分析，Karmada 可以**稳定支持 100 个大规模集群**，运行超过 50 万个节点与 200 万个 Pod。

在使用场景上，Push 模式适合管理公有云上的 Kubernetes 集群，Pull 模式覆盖私有云与边缘相关场景。在性能与安全方面，Pull 模式优于 Push 模式：每个集群由集群内的 karmada-agent 组件管理，彼此完全隔离。但 Pull 模式在提升性能的同时，也需要相应提升 karmada-apiserver 与 karmada-etcd 的性能，以应对流量密集与高并发场景的挑战。具体方法可参考 Kubernetes 对大规模集群的优化。总体而言，用户可以根据使用场景选择不同的部署模式，并通过参数调优等手段提升整个多集群系统的性能。

受环境与工具所限，本次测试并未对 Karmada 做压力测试。业界对多集群系统的性能测试才刚刚起步，我们下一步将研究更好的工具与方法论，在更多场景下测试多集群系统。

## 参考：

[1]

https://github.com/kubernetes/perf-tests/blob/master/clusterloader2/docs/GETTING_STARTED.md：<https://github.com/kubernetes/perf-tests/blob/master/clusterloader2/docs/GETTING_STARTED.md>

[2]

禁用集群资源建模：<https://karmada.io/docs/next/userguide/scheduling/cluster-resources#disable-cluster-resource-modeling>

[3]

基于集群资源建模的调度：<https://karmada.io/docs/next/userguide/scheduling/cluster-resources>

> 💡 **译注**：为什么「集群注册延迟」这个指标最容易被误读？因为它不是一个纯控制面指标。Pull 模式下注册延迟包含 karmada-agent 在成员集群里的安装时间，还包含控制面为调度而采集全集群节点与 Pod 的资源建模时间——这两段都跟集群规模成正比。所以 6904ms 的 P99 并非 Karmada 处理慢，而是「给一个 5k 节点的集群拍一张资源快照」本身就要花时间；一旦禁用资源建模，延迟立刻与规模解耦并降到 2s 以内。评估多集群系统时，把这类「被测对象之外的成本」从指标里拆出来看，才不会把规模问题误判成性能问题。

---

## 总结

- **结论有条件**：100 集群 / 50 万节点 / 200 万 Pod 是在单 master、单实例控制面、高性能物理机且不限资源的条件下取得的，属于基线而非上限；原文明确说这不是压测。
- **看指标要连带看前提**：集群注册延迟包含 agent 安装与资源建模，和集群规模强相关；禁掉资源建模就能与规模解耦，这个开关是大规模场景的第一优化项。
- **两种模式是压力位置不同，不是快慢之分**：Push 把请求压在 controller-manager 上（用 `--kube-api-qps`/`--kube-api-burst` 限流），Pull 把连接压在 apiserver 上（要调 inflight 与 etcd 配额），选型取决于云环境与隔离要求。
- **1.3 的优化幅度值得记住**：相比 1.2，内存降 85%、CPU 降 32%，说明多集群控制面的资源开销有很大一部分来自实现细节而非架构本身。
- **控制面资源数取决于应用数而非集群数**：这是 Karmada 复用 Kubernetes 原生 API、用 Policy 表达调度策略的直接收益，也是它能横向扩展到上百集群的结构性原因。
- 一句话：多集群的可扩展性要用「集群数 × 资源对象数 × 单集群规模」三个维度一起描述，只报集群数没有意义。
