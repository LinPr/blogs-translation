# Istio 加入 Phippy 和朋友们——欢迎 Izzy！

> 原文标题：Istio joins Phippy and friends – Welcome Izzy!
> 原文链接：https://www.cncf.io/blog/2024/03/11/istio-joins-phippy-and-friends-welcome-izzy/
> 发布日期：2024-03-11

---

## 核心要点

- Istio 在 2023 年从 CNCF 毕业，如今正式加入 CNCF 的 Phippy 吉祥物家族，新成员是一只名叫 Izzy Dolphin 的印太瓶鼻海豚。
- Izzy 的用途不是卖萌：它会被用在 Istio 的图解指南里，专门解释 service mesh 与 Istio 新的 ambient mode。
- Istio 最初由 Google 和 IBM 开发，构建在 Lyft 的 Envoy 之上；现在维护者来自 16 家以上公司。
- Istio 提供零信任网络、策略执行、流量管理、负载均衡与可观测能力，且无需改写应用。

## 导读

这条消息不长，但信息量集中在两件事上：一是 Istio 社区在毕业一年后开始认真做「对外解释」，把 service mesh 这种听起来就很重的概念用卡通形象讲给非专业读者听；二是 Izzy 的定位被明确绑定到 ambient mode，说明 ambient 是 Istio 当下最需要被大众理解的部分。如果你一直觉得 service mesh 难讲清楚，这篇文章给了一个可复用的沟通工具。

---

*本文转载自 [Istio 博客](https://istio.io/latest/blog/)。*

宣布 CNCF 吉祥物家族的最新成员。

2023 年，Istio 驶入 Cloud Native Computing Foundation 并自豪地毕业；现在是时候让 Istio 加入 [CNCF Phippy 家族](https://www.cncf.io/phippy/)，一起把云原生计算讲得更通俗、更简单。

Istio 指导委员会（Istio Steering Committee）很高兴揭晓 Izzy Dolphin——一只 Istio 印太瓶鼻海豚，它在今天正式潜入“Phippy and Friends”家族。

Istio 站在多个 CNCF 项目的肩膀上，包括 Kubernetes、Envoy、Prometheus 和 Helm。Izzy 很自豪能加入 Phippy、Hazel 和 Captain Kube 的队伍，把云原生带给大众。

Izzy 不只代表 Istio 来自不同公司的维护者们的心血与想象力，它还会帮我们以轻松的方式图解 service mesh 的概念，以及 Istio 新的 ambient mode。敬请期待——我们正在搭建系列图解指南，Izzy 会用「连小孩都能听懂」的语言把 Istio 和 service mesh 讲清楚！下次你要向不具备相关背景知识的人解释这些概念时，不妨直接借用 Izzy。

> 💡 **译注**：为什么吉祥物要绑定 ambient mode？因为 ambient 改的是「网格怎么落地」这件事本身：经典 Istio 为每个 Pod 注入 sidecar（envoy 容器），资源开销与升级成本都随 Pod 数量线性增长；ambient 把它拆成两层——节点级的 `ztunnel` 负责 L4 mTLS，需要 L7 能力时才按命名空间拉起 `waypoint` 代理。这种「按需 L7」的结构用文字讲很绕，用图讲却只需三格，所以社区才急着做图解。

Istio 最初由 Google 和 IBM 开发，构建在 Lyft 的 Envoy 项目之上。该项目的维护者如今来自 16 家以上公司，其中不乏全球最大的网络厂商与云组织。Istio 提供零信任网络、策略执行、流量管理、负载均衡和监控能力，而无需应用被重写。

这些年来，Istio 在简化云原生网络这个复杂问题上取得了长足进展。我们清楚，这些概念对很多人来说依然复杂——正因如此，我们很自豪能加入 Phippy 的使命：用平易近人、直截了当的方式谈技术。我们希望通过 Izzy 把 service mesh 技术的大门向比以往任何时候都更多的人打开，也让你愿意加入 #teamcloudnative！

---

## 总结

- **这是一次定位明确的发布**：Istio 2023 年从 CNCF 毕业，2024 年 3 月进入 Phippy 家族，吉祥物名为 Izzy Dolphin。
- **Izzy 的主要工作是「解释」**：它将出现在 Istio 的图解指南里，重点讲 service mesh 与 ambient mode，而不是做市场物料。
- **ambient 是当下的叙事重心**：社区选择用 ambient 来代表 Istio 的技术方向，因为它最能体现「零信任默认开启、L7 按需付费」的取舍。
- **项目的底子是深度的**：Envoy 提供数据面，Kubernetes、Prometheus、Helm 构成依赖栈，16 家以上公司共同维护。
- **一句话**：Istio 需要的不只是更强的数据面，还需要一个能把数据面讲明白的形象。
