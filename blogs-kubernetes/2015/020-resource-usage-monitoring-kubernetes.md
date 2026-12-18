# Kubernetes 中的资源使用监控

> 原文标题：Resource Usage Monitoring in Kubernetes
> 原文链接：https://kubernetes.io/blog/2015/05/resource-usage-monitoring-kubernetes/
> 发布日期：2015-05-00
> 原文作者：Vishnu Kannan（Google）、Victor Marmol（Google）

---

## 核心要点

- 监控是分层的：容器 → pod → service → 整个集群，Heapster 的定位是在这些层级上都给出资源用量，而不是只做机器级采样。
- 采集链路是 cAdvisor → Kubelet → Heapster → 存储后端四段：cAdvisor 内嵌在 Kubelet 二进制里自动发现本机容器，Kubelet 把容器数据汇总成 pod 维度并通过 REST API 暴露，Heapster 以 Pod 形式运行、遍历所有节点抓取再按 pod + label 聚合。
- Heapster 默认后端是 InfluxDB + Grafana；InfluxDB 与 Grafana 各自以 Pod 运行并暴露成 Service，Heapster 通过 Service 发现它们。
- 另一条路径是把指标全量推给 Google Cloud Monitoring，这是运维成本最低的一档，但绑定托管服务。
- 2015 年时绝大多数集群默认就跑了 Heapster，所以「有没有监控」不是问题，「默认仪表盘够不够用」才是。

## 导读

这篇文章回答的是一个很朴素的问题：应用跑在 Kubernetes 上，我怎么知道它吃了多少 CPU 和内存？答案是 Heapster——一个以 Pod 形式运行在集群里的聚合器，它把 cAdvisor、Kubelet 各自能看到的数据按 pod 维度串起来，再推给可配置的存储后端。

它的价值不在「有个监控工具」，而在于把采集职责切得很清楚：谁负责采、谁负责汇总、谁负责存、谁负责画。读完之后你能看懂 Heapster 时代的监控拓扑，也能理解为什么后来 metrics-server、Prometheus adapter 走上完全不同的路子——因为这篇文章里的架构有一个隐含假设：指标是「抓出来再推走」的，而不是「每个组件自己暴露 endpoint 等人来拉」。这个假设在 2016 年之后被彻底推翻。

---

理解应用部署后的行为，对扩容应用和提供可靠服务至关重要。在 Kubernetes 集群里，应用性能可以从很多层级去考察：容器、[pod](https://kubernetes.io/docs/user-guide/pods)、[service](https://kubernetes.io/docs/user-guide/services)，以及整个集群。作为 Kubernetes 的一部分，我们希望在这些层级上都为用户提供运行中应用的详细资源用量信息。这能让用户深入了解应用的表现，并在可能的情况下定位应用瓶颈。为此，[Heapster](https://github.com/kubernetes/heapster) 应运而生——它是一个为 Kubernetes 提供基础监控平台的项目。

下图是这条采集链路的四段结构：

![cAdvisor 只管采集本机容器，Kubelet 把数据汇总成 pod 维度，Heapster 跨节点抓取并按 label 聚合，最后推给存储后端供查询与展示。](/images/posts/kubernetes/020-resource-usage-monitoring-kubernetes/01-flow.svg)

**概览**

Heapster 是一个集群级的监控与事件数据聚合器。它原生支持 Kubernetes，并且能在所有 Kubernetes 部署形态上运行。Heapster 以 Pod 的形式运行在集群中，和任何普通 Kubernetes 应用没有区别。Heapster Pod 会发现集群中所有节点，并向节点上的 [Kubelet](https://github.com/kubernetes/kubernetes/blob/master/DESIGN.md#kubelet)——也就是机器上的 Kubernetes agent——查询用量信息。Kubelet 自己则从 [cAdvisor](https://github.com/google/cadvisor) 取数据。Heapster 把信息按 pod 分组，并带上相关的 label。这些数据随后被推送到可配置的后端，用于存储与可视化。当前支持的后端包括 [InfluxDB](http://influxdb.com/)（配 [Grafana](http://grafana.org/) 做可视化）、[Google Cloud Monitoring](https://cloud.google.com/monitoring/) 以及其他若干种，更详细的说明见此。这个服务的整体架构见下图：

[](https://2.bp.blogspot.com/-6Bu15356Zqk/V4mGINP8eOI/AAAAAAAAAmk/-RwvkJUt4rY2cmjqYFBmRo25FQQPRb27ACEw/s1600/monitoring-architecture.png)

我们接着细看其中几个组件。

**cAdvisor**

cAdvisor 是一个开源的容器资源用量与性能分析 agent。它是专为容器打造的，原生支持 Docker 容器。在 Kubernetes 中，cAdvisor 被集成进 Kubelet 二进制。cAdvisor 自动发现机器上的所有容器，采集 CPU、内存、文件系统与网络的使用统计。cAdvisor 还会通过分析机器上的「根」容器来给出整机用量。

在大多数 Kubernetes 集群上，cAdvisor 在 4194 端口暴露一个简单的 UI，用于查看本机容器。下面是 cAdvisor UI 中展示整机用量的部分截图：

[](https://3.bp.blogspot.com/-V5KAfomW7Cg/V4mGH6OTKSI/AAAAAAAAAmo/EZHcG0afrs0606eTDMCryT6j6SoNzu3PgCEw/s1600/cadvisor.png)

**Kubelet**

Kubelet 充当 Kubernetes master 与节点之间的桥梁。它管理一台机器上运行的 pod 与容器。Kubelet 把每个 pod 翻译成它由哪些容器组成，并从 cAdvisor 抓取单个容器的使用统计，然后通过 REST API 暴露聚合后的 pod 资源用量统计。

**存储后端**

**InfluxDB 与 Grafana**

InfluxDB 搭配 Grafana 是开源世界里非常流行的监控组合。InfluxDB 提供易用的 API 来写入与查询时间序列数据。在大多数 Kubernetes 集群上，Heapster 默认就配置为使用这个存储后端。详细的配置指南见[这里](https://github.com/kubernetes/heapster/blob/master/docs/influxdb.md)。InfluxDB 与 Grafana 都以 Pod 运行。该 Pod 把自己暴露为 Kubernetes service，Heapster 正是通过它来发现后端。

Grafana 容器提供 Grafana 的 UI，也就是一个易于配置的仪表盘界面。Kubernetes 的默认仪表盘里包含一个示例面板，用于监控集群及其中 pod 的资源用量。这个仪表盘可以很方便地定制与扩展。InfluxDB 的存储 schema 见此[链接](https://github.com/kubernetes/heapster/blob/master/docs/storage-schema.md#metrics)。

下面这段视频演示如何用 heapster、InfluxDB 与 Grafana 监控 Kubernetes 集群：

[](https://www.youtube.com/watch?SZgqjMrxo3g)

下面是默认 Kubernetes Grafana 仪表盘的截图，展示了整个集群、各个 pod 与容器的 CPU 和内存用量：

[](https://1.bp.blogspot.com/-lHMeU_4UnAk/V4mGHyrWkBI/AAAAAAAAAms/SvnncgJ7ieAduBqQzpI86oaboIkAKEpEQCEw/s1600/influx.png)

**Google Cloud Monitoring**

Google Cloud Monitoring 是一个托管监控服务，让你可视化应用中的重要指标并对其设置告警。Heapster 可以配置为把所有采集到的指标自动推送到 Google Cloud Monitoring。这些指标随后可在 [Cloud Monitoring Console](https://app.google.stackdriver.com/) 中查看。这个存储后端是最容易搭建与维护的。通过监控控制台，你可以用导出的数据轻松创建和定制仪表盘。

下面这段视频演示如何搭建并运行以 Google Cloud Monitoring 为后端的 Heapster：
"https://youtube.com/embed/xSMNR2fcoLs"
下面是 Google Cloud Monitoring 仪表盘的截图，展示集群范围的资源用量。

[](https://2.bp.blogspot.com/-F2j3kYn3IoA/V4mGH3M-0gI/AAAAAAAAAmg/aoml93zPeKsKbTX1tN5sTtRRTw7dAKsxwCEw/s1600/gcm.png)

**试一试！**

现在你已经对 Heapster 有了一些了解，不妨在自己的集群上试试。[Heapster 仓库](https://github.com/kubernetes/heapster)托管在 GitHub 上，里面有搭建 Heapster 及其存储后端的详细说明。Heapster 在大多数 Kubernetes 集群上默认运行，所以你手上可能已经有了。我们始终欢迎反馈，如果遇到问题，请通过故障排查渠道告知我们。

> 💡 **译注**：为什么这套 2015 年的架构后来会被整个换掉？关键在最后那一步「push」。Heapster 是**主动去拉**各个 Kubelet 的数据，再**主动推**给后端——这意味着监控的规模和形态被 Heapster 这个单点决定了：它必须知道所有节点、必须能把数据转换成一两种后端的格式、后端换一种就得改 Heapster 的代码。2016 年之后 Kubernetes 转向了相反的方向：每个组件自己暴露 `/metrics`，由 Prometheus 这类系统按服务发现去拉。职责从「一个聚合器全包」变成「生产者只负责暴露、消费者只负责拉取」，于是新增一种后端不再需要动集群侧的代码。理解这一点，就能理解为什么这篇文章里的 cAdvisor → Kubelet → Heapster 链路今天只剩前两段还以 metrics-server 的形式存在。

- [←上一篇](https://kubernetes.io/blog/2015/05/Weekly-Kubernetes-Community-Hangout/)
- [下一篇→](https://kubernetes.io/blog/2015/05/kubernetes-release-0170/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **监控的粒度是可选的**：容器、pod、service、集群四个层级各自能回答不同问题，先想清楚要看哪一层，再决定用哪套工具。
- **Heapster 的职责是「翻译 + 聚合」，不是采集**：真正采数据的是 cAdvisor，Heapster 只是把容器维度翻译成 pod 维度、加上 label，再推走。
- **默认组合是 InfluxDB + Grafana，两者都以 Pod 运行并暴露为 Service**：Heapster 通过 Service 做服务发现，所以后端换了位置也不需要改配置。
- **托管后端（Cloud Monitoring）省运维，但把指标锁在云里**；自建 InfluxDB 灵活，却要自己管存储容量与保留期。
- **这套「拉取 + 推送」的架构有天花板**：它把后端种类和集群规模都绑在 Heapster 身上，这也是后来 metrics-server 与 Prometheus 拉模型接管的原因。
