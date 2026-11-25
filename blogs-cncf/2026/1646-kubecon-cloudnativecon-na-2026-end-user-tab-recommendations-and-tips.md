# KubeCon + CloudNativeCon NA 2026：终端用户 TAB 的场次推荐与参会提示

> 原文标题：KubeCon + CloudNativeCon NA 2026: End User TAB recommendations and tips
> 原文链接：https://www.cncf.io/blog/2026/10/29/kubecon-cloudnativecon-na-2026-end-user-tab-recommendations-and-tips/
> 发布日期：2026-10-29
> 原文作者：CNCF End User TAB

---

## 核心要点

- 本届 KubeCon + CloudNativeCon NA 2026 在盐湖城举办，BoF（Birds of Feather）形式自 2026 年 3 月阿姆斯特丹站引入后延续，本次围绕新成立的四个终端用户组展开：Platform Engineering、Public Sector、Telecom、Research。
- 今年新增一场「现场共建」环节：把终端用户聚在一间屋子里，尝试**当场**搭出 Agentic AI 部署的参考架构。
- End User TAB Town Hall 继续放在项目展区（project pavilion）旁边，方便听完项目介绍顺手提问。
- TAB 成员共推荐 14 个场次，覆盖多集群 kubectl、CNI 迁移、GPU 拓扑感知调度、eBPF 网络成本归因、FedRAMP 合规等主题；其中 Adobe 的分享基于 **85+ 集群、31K namespace、400K Pod** 的真实规模。
- 除议程外，TAB 明确提示三条「非正式」路径： hallway track、项目展区、poster session——这三处的信息密度往往高于正式演讲。

## 导读

这是一篇参会指南，而不是技术文章：CNCF 终端用户 TAB 的成员按人头列出各自推荐的场次，并给出场次时间、地点和「为什么值得去」。有价值的信息有几层：一是议程结构的变化（BoF 延续、终端用户组落地、Town Hall 挪到展区）；二是每一条推荐背后都带着推荐人的实践视角，比如「你的 apiserver 就是一条被人吼着写的顺序日志」这类一句话总结，比议程摘要有用得多；三是同一场次被多人重复推荐时，通常说明它踩中了真实痛点。打算去盐湖城的人可以把它当筛选器，不去的人也能从中读到 2026 年云原生社区关注什么。

---

KubeCon + CloudNativeCon NA 2026 将在盐湖城举办，把云原生社区与项目、厂商和终端用户聚到一起，是规模最大的开源活动之一。

本文我们专门挑出面向终端用户的内容，以及来自 [CNCF End User Technical Advisory Board (TAB)](https://www.cncf.io/people/end-user-technical-advisory-board/) 成员的场次推荐，另附一些让参会更高效的实用提示。

### Birds of Feather（BoF）

BoF 系列场次是 2026 年 3 月在阿姆斯特丹的 KubeCon EU 上首次引入的，这次在盐湖城会继续办。[BoF 场次列表](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?search=bof) 上一次场场爆满，讨论和头脑风暴的主题集中在 AI 基础设施与平台、AI 可观测性，以及面向训练、推理和 GPU 效率的优化基础设施。

这一次我们会把话筒交给新成立的 [终端用户组](https://endusers.cncf.io/community/user-groups/)：TAB 近期批准了 [Platform Engineering](https://endusers.cncf.io/community/user-groups/platform-engineering/)、[Public Sector](https://endusers.cncf.io/community/user-groups/public-sector/)、[Telecom](https://endusers.cncf.io/community/user-groups/telecom/) 和 [Research](https://endusers.cncf.io/community/user-groups/research/) 这四个组。

在 [另一场场次](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1374950) 里，我们给自己出了个难题：把所有终端用户关进一间屋子，尝试**现场**搭出一份 Agentic AI 部署的参考架构。考虑到这个领域变化之快、用例差异之大，最后能走到哪一步还真不好说……但这应该会是一场收获很大的交流，而且一定很好玩。

### Town Hall

在阿姆斯特丹，我们把 [End User TAB Town Hall 挪到了项目展区](https://kubecon-cloudnativecon-north-america-2026.sessionize.com/session/1370913)，反馈很好。所以这次沿用这个安排：你可以直接在项目展位旁边找到我们提问。

### Poster session

你知道 KubeCon 还有 [poster session](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?search=post&all-sessions=poster-sessions) 吗？这是与作者进行更深入讨论的理想场合，这次也有若干面向终端用户的展示。

一如既往，下面是 TAB 成员为终端用户挑选的有趣内容。

**Joseph Sandoval**

- [**Surviving the Churn: Read Replicas and Controllers for Busy Kubernetes Clusters**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1249997)（11 月 10 日 12:20，Salt Palace，Grand Ballroom ACE）。你的 apiserver 本质上就是一条顺序日志，而所有人都在冲着它喊；当 watcher 落后时，它会收到 410 Gone 并触发 relist，反而让情况更糟。Anthropic 的实战故事：一次无辜的 LIST 让一个数万节点的集群陷入死亡螺旋，两周内发生了两次。我们当中有些人是带着伤疤来的。
- [**N Clusters, One kubectl: Multi-Cluster That Just Works**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247848)（11 月 10 日 15:40，Hyatt Regency，Salt Lake Ballroom C）。OCM 风格的多集群解决了集群舰队的问题，同时又制造了一个开发者问题：hub 侧的模板才是真相源，所以你刚敲下的 `kubectl scale` 会被悄悄回滚。Salesforce 与 NVIDIA 做了一个代理层，让整个舰队重新像「一个集群」那样可用——连 `kubectl edit` 都算在内。每一个平台侧的修复都会把账单转给另一个人，这个演讲讲的就是他们怎么把这笔账还上。
- [**Anatomy of an Outage: When Bursty ML Workloads Break the Kubernetes Scheduler**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1248310)（11 月 11 日 11:00，Salt Palace，Grand Ballroom H）。处于 Pending 的工作负载把 webhook 打到超时，进而拖垮了控制面——这在设计评审时大概是看不出来的。Isomorphic Labs 和 Google 复盘了他们如何用解耦队列与 Kueue 调优把它稳定下来。我很期待逐条核对账单。
- [**Hardening Kubernetes for GovCloud: A 3-Year Journey to FedRAMP Moderate Authorization**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1251004)（11 月 11 日 11:50，Salt Palace，Grand Ballroom ACE）。任何为部署流水线与审计员掰扯过的人，都会觉得「三年拿到 ATO」这个节奏挺合理。致敬 Verkada 团队：为了满足隔离要求自建了部署系统，接着又扛下 FedRAMP 的补丁强制要求。如果你在受监管环境里工作，或者正朝这个方向努力，这场「踩坑经验」值得坐第一排。

> 💡 **译注**：410 Gone 之所以会引发死亡螺旋，是因为它把「落后」变成了「重新全量拉取」。watch 的语义是从某个 resourceVersion 起接收增量变更；一旦该版本已被 apiserver 压缩（compaction）掉，客户端只能从零 relist。而 relist 是大范围读，会把更多压力压到 etcd 和 apiserver 上，导致更多 watcher 落后、更多 410——正反馈就此闭合。这也是「read replica + 分离 controller」这类方案的价值所在：把海量 list/watch 从主 apiserver 分走，而不是靠加大超时或重试硬扛。

**Juliano Martinez**

- [**Zero Downtime CNI Migration at Scale: Canal to Cilium Across Hundreds of Production Clusters**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250187)（11 月 10 日 16:40，Salt Palace，Level 1，151）。在生产环境迁移 CNI 插件是 Kubernetes 基础设施里风险最高的操作之一。Walmart 在云上与本地环境运行着数百个集群，其团队遇到的麻烦包括：Flannel 在超过 300 节点时出现路由丢失、服务规模增长导致 iptables 规则爆炸、etcd v2 不兼容阻塞升级。在那个规模上做零停机 CNI 替换，此前并没有公开的 playbook 可循。
- [**Saturated by Design – Maximizing Cluster Allocation in On-Premises Kubernetes**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250350)（11 月 10 日 11:30）。本地算力不具备弹性，成本又基本是一次性前置投入；但工作负载需求与硬件健康状态随时会变。怎样才能把本地投资用足，同时不冒容量超卖和随之而来的故障风险？
- [**Running Secure Agents at Scale**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247666)（11 月 11 日 17:00，Salt Palace，Level 1，Grand Ballroom GI）。大规模构建安全且可扩展的 agent 很难。从多租户和 noisy-neighbor 风险，到工具访问与数据边界，团队需要的远不止一个 prompt 加一个容器镜像；他们需要一套刻意设计过的执行模型。
- [**From Packets to Paychecks: eBPF-Based Network Cost Attribution at Scale**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247749)（11 月 12 日 11:50，Salt Palace，Level 1，Grand Ballroom BDF）。云厂商账单里的出口流量成本只有一个行项目——它不会告诉你哪个租户造成的。在 Adobe，我们要在横跨 **85+ 个多租户 Kubernetes 集群**、**31K 个 namespace**、**400K 个 Pod** 的规模上回答这个问题：用 Retina eBPF agent 在内核层面抓取 Pod 级流量，由 Prometheus 结合节点拓扑做富化，再用基于 CIDR 的分类器把每个目的 IP 映射到一个成本类别（Local、Internet、Peering、Transit Gateway、VPC Endpoint），并叠加跨 AZ、跨区域的修正项，使其与云厂商的计费口径对齐。

**Kenta Tada**

- [**Lessons Learned Sandboxing Agents with kagent**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247753)
  - AI agent 看起来和普通 Kubernetes 工作负载没什么两样，但它们长生命周期、有状态、权限又极高的特征，使得「做沙箱」成为一件本质不同的事。这场分享来自用 kagent 构建 agent 沙箱的实践，覆盖文件系统与工具访问、凭据、网络、身份以及清理，并说明 NVIDIA 的 OpenShell、Kubernetes 的 agent-sandbox 和 Google 的 substrate 如何影响了设计走向。
- [**GPU Observability with eBPF: From Kernel Hooks to Kubernetes Metrics**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1244576)
  - GPU 正在成为 Kubernetes 里的关键资源，但「GPU 上到底发生了什么」仍然是黑盒。这场分享展示如何用 eBPF 构建生产级 GPU 可观测性：从挂钩 GPU 接口、为遥测补充 Kubernetes 上下文，到把程序打包成 OCI 镜像，再把指标接入 Prometheus 和 OpenTelemetry。

**Chad Beaudin – Boeing**

- [**Birds of a Feather: Public Sector user Group**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1244576)
  - Public Sector 用户组最近走完了新流程，被正式认可为 CNCF 官方用户组。他们已经是一个健康运作了几年的用户组，我很期待旁听他们的 BoF，听听这个行业的领导者们当下面临的挑战（以及解决办法！）。
- **Hallway Track**
  - 这个说法之所以成为陈词滥调，是有原因的。我在 KubeCon 上从与其他从业者的交流里收获巨大——正是在这些对话里，我才能真正搞清楚他们的痛点是什么、什么方法对他们有效、他们对**我的**问题有什么建议。
- [**Project Pavillion**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?all-sessions=project-pavilion-stage%7Cproject-pavilion-tours)
  - 我特别喜欢去项目展区，和 sandbox、incubation 阶段的新项目聊。KubeCon 是唯一一个能让我直接问 maintainer「项目往哪走、真实世界的采用情况如何、技术缺口在哪」的场合。

**Ricardo Rocha**

[**Why We Bet the Data Platform on Kubernetes – And How AI Is Changing How We Operate It**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1227395)

一场由终端用户讲、也为终端用户讲的演讲。Day 2 运维正是自动化与 AI 开始产生显著影响的领域。无论你已经把 agent 接进运维栈、让它们上报并给出行动建议，还是正在考虑这么做，都值得来听听别人是怎么做的。

[**Anatomy of an Outage: When Bursty ML Workloads Break the Kubernetes Scheduler**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1248310)

主题偏进阶，但如果你在 Kubernetes 上跑 ML 训练负载，就值得关注。既有终端用户现身说法，也有工具构建者视角，各取所需。

[**Beyond the Cluster Boundary: Sharing GPUs at Scale**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250789)

不算新话题，但一旦涉及 GPU，大家都头疼。这次的方案是 virtual kubelet 与 Kueue 的集成，跟我在自己公司试过的那套思路很接近。

[**Quota Isn't Enough: Topology Aware Scheduling on Modern GPU Clusters**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1236394)

我们不是人人手上都有 GB200 或 GB300，但即便没有，GPU 时代也已经把「拓扑感知调度」这一整套需求带回来了，让人有种回到大型机年代。这场我很期待。

---

## 总结

- **议程结构在变**：BoF 从阿姆斯特丹站延续到盐湖城，并与新获批的四个终端用户组绑定；Town Hall 挪到项目展区，本质是把「听项目」和「问 TAB」压缩到同一个空间里。
- **最值得关注的一场**：现场共建 Agentic AI 参考架构。它把「参考架构」从文档变成了集体讨论过程，也说明这个领域的共识还没固化。
- **技术线索集中在三处**：控制面与调度器的极限（apiserver 的 410 Gone 重列表、突发 ML 负载打崩 webhook、Kueue 调优）、GPU 的拓扑与观测（virtual kubelet + Kueue、eBPF GPU 观测、topology aware scheduling）、以及规模化运维（CNI 零停机迁移、eBPF 成本归因）。
- **规模数字是可信度来源**：Walmart 的数百个集群、Adobe 的 85+ 集群 / 31K namespace / 400K Pod，都是在这些数字上踩出来的结论，比单纯的方案介绍更有参考价值。
- **别只盯着议程**：TAB 反复强调 hallway track、项目展区和 poster session——这三处的信息密度往往高于正式演讲，尤其是 poster session 更适合追问细节。
