# Kubernetes 与 Mesosphere DCOS

> 原文标题：Kubernetes and the Mesosphere DCOS
> 原文链接：https://kubernetes.io/blog/2015/04/kubernetes-and-mesosphere-dcos/
> 发布日期：2015-04-00

---

## 核心要点

- Mesosphere 宣布把 Kubernetes 作为 DCOS 产品的标准组成部分，意味着用户不必再在 Kubernetes 与 Mesos 之间二选一。
- Mesosphere 会在它实例化的每一个 Mesos 部署上附带 Kubernetes，覆盖公有云、私有云和混合部署三种形态。
- 作者把 "cloud native" 归结为三点：容器化部署、动态管理、面向微服务。
- 关键诉求是让新式云原生应用与 Hadoop、Spark、Kafka 等既有工作负载跑在同一批物理资源上，两界合一。
- Kubernetes 的目标是做成“容器能跑的地方就能跑”的通用管理框架，DCOS 集成是该愿景的一步。

## 导读

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

---

# Kubernetes 与 Mesosphere DCOS

作者：**Craig McLuckie（Google）**
2015 年 4 月 22 日，星期三

今天 Mesosphere 宣布把 Kubernetes 加入其 [DCOS](https://mesosphere.com/product/) 产品的标准组成部分。这是把云原生应用管理带向全世界的重要一步，也应当能平息我们反复听到的一个问题：“Kubernetes 还是 Mesos，我该用哪个？”现在你可以两者兼得：都用。今天的发布把 Kubernetes 的覆盖面扩展到新的用户群体，也为所有人带来了一些令人期待的新能力。

作为背景，Kubernetes 是一个由 Google 在九个月前启动的集群管理框架，灵感来自内部的 Borg 系统。你可以在[这篇论文](http://research.google.com/pubs/pub43438.html)里多了解一点 Borg。Kubernetes 的核心提供的是被称为“云原生”（cloud native）的应用管理。对我们来说，三件事合在一起才构成“云原生”：

- **面向容器的部署**：把应用组件连同其所有依赖一起打包，用 Docker 或 Rocket 之类的技术部署。容器极大地简化了部署流程，让发布变得可重复、可预测。
- **动态管理**：依赖现代控制系统在每一时刻对应用的健康管理与调度做出决策，从而大幅提升可靠性与效率。有些事情机器就是比人做得好，让应用持续运行就是其中之一。
- **面向微服务**：把应用拆解成小的、半自治的服务，便于组合消费，从而使最终系统更易理解、易于扩展、易于适配。

Kubernetes 从一开始就是为了让这些能力对所有人可用而设计的，而构建它的正是当年构建内部 Borg 系统的那批工程师。对许多用户来说，“Google 式应用管理”这个承诺很有吸引力，但他们希望把这类新应用跑在和 Hadoop、Spark、Kafka 等既有工作负载相同的物理资源上。现在他们将能获得一个商业支持的方案，把这两个世界连接起来。

Mesosphere 是 Kubernetes 项目最早的拥护者之一，一直在与 Kubernetes 核心团队紧密协作，为希望兼得两者的用户打造自然顺滑的体验——在他们实例化的每一个 Mesos 部署上加上 Kubernetes，无论是公有云、私有云还是混合部署模式。这与 Kubernetes 的整体愿景高度一致：打造一个通用管理框架，容器能运行的地方它就能运行。在一个商业支持、多用途的平台上，你会怎样把旧世界与新世界融合起来，这件事值得期待。

> 💡 **译注**：DCOS（Datacenter Operating System）是 Mesosphere 推出的数据中心操作系统，以 Apache Mesos 作为两层调度的资源层。所谓"两层调度"是指 Mesos 决定把资源分给哪个框架，框架（Marathon、Kubernetes 等）再决定把任务落到哪台机器上——这与 Kubernetes 自己直接做单层调度是本质区别。

下图示意 Mesos + Kubernetes 的两层调度结构：

```
  ┌──────────────────────────────────────────────────────────┐
  │                    Mesos master                          │
  │   · 汇总所有 agent 的可用资源（CPU / 内存 / 端口）        │
  │   · 通过 offer 把资源分发给各个 framework                 │
  └───────────┬────────────────────────────┬─────────────────┘
              │ offer                      │ offer
              ▼                            ▼
   ┌──────────────────────┐     ┌──────────────────────┐
   │  Kubernetes framework│     │  Marathon / 其他框架  │
   │  · 拿到 offer 后调度  │     │                      │
   │  应用自己的 Pod       │     │                      │
   └──────────┬───────────┘     └──────────┬───────────┘
              │ 启动任务                    │
              ▼                            ▼
  ┌──────────────────────────────────────────────────────────┐
  │              Mesos agent（每台物理机/VM）                 │
  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐  │
  │  │  K8s Pod │ │Hadoop    │ │ Spark    │ │  Kafka     │  │
  │  └──────────┘ └──────────┘ └──────────┘ └────────────┘  │
  └──────────────────────────────────────────────────────────┘
```

关键是底层 Mesos agent 上可以同时跑 Kubernetes 的 Pod 和 Hadoop/Spark/Kafka 这类传统负载，这正是文章说的"两个世界共用同一批物理资源"。

- [←上一篇](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_17/)
- [下一篇→](https://kubernetes.io/blog/2015/04/borg-predecessor-to-kubernetes/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- Mesosphere 宣布把 Kubernetes 作为 DCOS 产品的标准组成部分，意味着用户不必再在 Kubernetes 与 Mesos 之间二选一
- Mesosphere 会在它实例化的每一个 Mesos 部署上附带 Kubernetes，覆盖公有云、私有云和混合部署三种形态
- 作者把 "cloud native" 归结为三点：容器化部署、动态管理、面向微服务

*（本段由正文结构与核心要点自动整理。）*
