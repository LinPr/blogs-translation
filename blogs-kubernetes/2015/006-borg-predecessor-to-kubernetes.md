# Borg：Kubernetes 的前身

> 原文标题：Borg: The Predecessor to Kubernetes
> 原文链接：https://kubernetes.io/blog/2015/04/borg-predecessor-to-kubernetes/
> 发布日期：2015-04-00

---

## 核心要点

- Google 内部十多年来几乎所有工作负载都以容器方式运行，Borg 是这套容器集群管理系统的内部代号，论文在 Eurosys 2015 公开。
- Kubernetes 的核心开发者多数来自 Borg 项目，Kubernetes 直接继承了 Borg 的设计思想并试图修正其痛点。
- 四个从 Borg 经验中来的特性：Pod（对应 Borg 的 alloc）、Service、Labels（比 Borg 的 Job 更灵活）、IP-per-Pod。
- Borg 让同机所有 Task 共享宿主机 IP 与端口空间，导致端口必须作为资源调度；Kubernetes 用 overlay 网络给每个 Pod 独立 IP，彻底绕开端口管理。
- Pod 既支持“一个容器一个应用”的简单模型，也支持同 Pod 内容器共享网络与卷的协作模型。

## 导读

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

---

# Borg：Kubernetes 的前身

2015 年 4 月 23 日，星期四

Google 已经在生产环境运行容器化工作负载超过十年。无论是像 Web 前端和有状态服务器这样的服务型作业，像 [Bigtable](http://research.google.com/archive/bigtable.html) 和 [Spanner](http://research.google.com/archive/spanner.html) 这样的基础设施系统，还是像 [MapReduce](http://research.google.com/archive/mapreduce.html) 和 [Millwheel](http://research.google.com/pubs/pub41378.html) 这样的批处理框架，Google 里几乎所有东西都以容器形式运行。今天，我们揭开了 Borg 的面纱——这是 Google 内部长期传闻的、面向容器的集群管理系统，详情已在学术计算机系统会议 [Eurosys](http://eurosys2015.labri.fr/) 上发布。论文见[这里](https://research.google.com/pubs/pub43438.html)。

Kubernetes 的血统直接来自 Borg。Google 内部许多做 Kubernetes 的开发者此前都是 Borg 项目的开发者。我们把 Borg 中最好的想法吸收进了 Kubernetes，并尝试解决用户多年来在 Borg 上遇到的痛点。

为让你有个直观感受，以下是四个源自 Borg 经验的 Kubernetes 特性：

1. [Pod](https://kubernetes.io/docs/concepts/workloads/pods/)。Pod 是 Kubernetes 中的调度单位。它是一个资源信封，一个或多个容器在其中运行。属于同一个 Pod 的容器保证会被一起调度到同一台机器上，并可以通过本地卷共享状态。

Borg 有一个类似的抽象，称为 alloc（"resource allocation" 的缩写）。Borg 中 alloc 的常见用法包括：把产生日志的 Web 服务器与一个轻量日志收集进程放在一起，后者把日志发往集群文件系统（类似 fluentd 或 logstash）；把一个 Web 服务器与一个进程放在一起，该进程从集群文件系统读取数据、准备并暂存到磁盘目录，供 Web 服务器提供内容（类似内容管理系统）；以及把用户定义的处理函数与一个存储分片放在一起。Pod 不仅支持这些用例，还提供了类似在单台 VM 中运行多个进程的环境——Kubernetes 用户可以在一个 Pod 内部署多个同机协作的进程，同时不必放弃“一个容器一个应用”这种简单部署模型。

2. [Service](https://kubernetes.io/docs/concepts/services-networking/service/)。虽然 Borg 的主要角色是管理任务与机器的生命周期，但运行在 Borg 之上的应用还受益于许多其他集群服务，包括命名与负载均衡。Kubernetes 通过 service 抽象支持命名与负载均衡：一个 service 有名字，并映射到由标签选择器（见下一节）定义的动态 Pod 集合。集群中任何容器都可以用 service 名字连接该 service。底层上，Kubernetes 在匹配标签选择器的 Pod 之间自动对连接做负载均衡，并在 Pod 因故障被重新调度时持续跟踪它们实际运行的位置。

3. [Labels](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)。Borg 中的一个容器通常是一个集合里的一个副本，该集合由相同或近乎相同的容器组成，对应某个互联网服务的一个层级（例如 Google Maps 的前端），或者某个批处理作业的 worker（例如一个 MapReduce）。这个集合称为 Job，每个副本称为 Task。Job 是非常有用的抽象，但也有局限。比如，用户常常希望把整个服务（由多个 Job 组成）当作单一实体管理，或者统一管理服务的多个相关实例，例如分离的金丝雀（canary）与稳定发布轨道。在另一极端，用户又经常希望针对并控制 Job 内的任务子集——最常见的例子是滚动更新期间，不同子集需要不同配置。

Kubernetes 通过用标签组织 Pod 来支持比 Borg 更灵活的集合，标签是任意键值对，用户可以把它们附加到 Pod（实际上可以附加到系统中任何对象）上。用户可以在 Pod 上使用 `job:<jobname>` 标签，创建等价于 Borg Job 的分组；但也可以额外用标签标记服务名、服务实例（production、staging、test），乃至任意 Pod 子集。标签查询（称为"标签选择器"）用于选定某个操作应作用于哪一组 Pod。标签与 [replication controller](https://kubernetes.io/docs/concepts/workloads/controllers/replicationcontroller/) 结合起来，就能支持非常灵活的更新语义，以及跨越 Borg Job 等价范围的操作。

4. IP-per-Pod。在 Borg 中，一台机器上的所有任务都使用该宿主机的 IP 地址，因而共享宿主机的端口空间。这意味着 Borg 可以使用普通网络，但也给基础设施开发者和应用开发者带来不少负担：Borg 必须把端口当作资源来调度；任务必须预先声明需要多少端口，并把实际使用的端口作为启动参数接收；Borglet（节点代理）必须强制端口隔离；命名与 RPC 系统也必须同时处理端口和 IP 地址。

得益于软件定义 overlay 网络的出现，例如 [flannel](https://coreos.com/blog/introducing-rudder/) 或[公有云](https://cloud.google.com/compute/docs/networking)内置的网络，Kubernetes 能够给每个 Pod 和 service 分配独立 IP 地址。这消除了管理端口带来的基础设施复杂度，并允许开发者任意选择端口，而不必让自己的软件去适配基础设施选定的端口。后一点对“轻松在 Kubernetes 上运行现成开源应用”至关重要——Pod 可以像 VM 或物理主机一样对待，拥有完整的端口空间，而无须知晓自己可能与其他 Pod 共享同一台物理机。

随着基于容器的微服务架构日益流行，Google 在内部运行这类系统所积累的经验，越来越受到外部 DevOps 社区的关注。通过披露集群管理器 Borg 的部分内部机制，并把下一代集群管理器同时做成开源项目（Kubernetes）和公开可用的托管服务（[Google Container Engine](http://cloud.google.com/container-engine)），我们希望这些经验能惠及 Google 之外的更广泛社区，推动容器调度与集群管理的最新实践向前发展。

> 💡 **译注**：Borg 论文（"Large-scale cluster management at Google with Borg"，Eurosys 2015）是分布式调度领域的经典文献，其中的 alloc set、优先级与抢占、机队（cell）划分等设计，日后在 Kubernetes 里都能找到对应物——Pod ≈ alloc、PriorityClass/Preemption ≈ Borg 的优先级抢占、node ≈ Borglet 所在机器。

下图示意 Borg 与 Kubernetes 在网络模型上的关键差异：

```
        Borg 模型                              Kubernetes 模型
  ┌──────────────────────────┐          ┌──────────────────────────┐
  │  物理机 / VM  (1 个 IP)  │          │  物理机 / VM             │
  │  ┌────────┐ ┌────────┐   │          │  ┌────────┐ ┌────────┐   │
  │  │ Task A │ │ Task B │   │          │  │  Pod   │ │  Pod   │   │
  │  │ :8080  │ │ :8081  │   │          │  │10.1.0.5│ │10.1.0.6│   │
  │  └────────┘ └────────┘   │          │  │ :8080  │ │ :8080  │   │
  │   共享宿主机端口空间      │          │  └────────┘ └────────┘   │
  │   → 端口必须被调度        │          │   每 Pod 独立 IP         │
  └──────────────────────────┘          │   → 端口不再需要调度     │
                                        └──────────────────────────┘
             │                                      │
             ▼                                      ▼
    端口作为资源，需预声明、               overlay 网络（flannel 等）
    由 Borglet 强制隔离                   负责跨节点三层可达
```

左侧是 Borg 的共享端口空间模型，右侧是 Kubernetes 的每 Pod 一 IP 模型。把端口从“需要调度的稀缺资源”变成“容器内部自由选择”的细节，是 Kubernetes 能直接跑现成开源软件的关键。

- [←上一篇](https://kubernetes.io/blog/2015/04/kubernetes-and-mesosphere-dcos/)
- [下一篇→](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_29/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- Google 内部十多年来几乎所有工作负载都以容器方式运行，Borg 是这套容器集群管理系统的内部代号，论文在 Eurosys 2015 公开
- Kubernetes 的核心开发者多数来自 Borg 项目，Kubernetes 直接继承了 Borg 的设计思想并试图修正其痛点
- 四个从 Borg 经验中来的特性：Pod（对应 Borg 的 alloc）、Service、Labels（比 Borg 的 Job 更灵活）、IP-per-Pod

*（本段由正文结构与核心要点自动整理。）*
