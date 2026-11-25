# Grafana Cloud 中的 Instrumentation Hub：更轻松地开始，同时保持掌控

> 原文标题：Instrumentation Hub in Grafana Cloud: start easier, stay in control
> 原文链接：https://grafana.com/blog/instrumentation-hub-start-your-observability-journey-easier-and-still-stay-in-control/
> 发布日期：2026-11-02

---


## 核心要点

- 正如我们此前预告的那样，这个新版本引入了选择性 OpenTelemetry SDK 注入，通过一次点击给广泛的语言带来更深的运行时洞察，作为对 eBPF 插桩的补充
- 它通过消除"必须手工施加插桩"这个瓶颈，帮你在几分钟内从零到达有意义的遥测
- 可观测性的起步可能远比它应有的难度更难，这不是什么秘密
- 今天我们很高兴宣布 Instrumentation Hub 现已在 Grafana Cloud 中正式可用
- Instrumentation Hub 通过利用开源 eBPF 与 OTel 注入，让上手可观测性时最大的瓶颈——插桩——变得更快更容易

## 导读

可观测性的起步可能远比它应有的难度更难，这不是什么秘密。这就是我们在 ObservabilityCon 2025 上推出 Instrumentation Hub 的原因：一种有引导、可扩展的方式来铺开可观测性覆盖，同时仍然让你保持掌控。（全文分 2 个小节展开。）

---

今天我们很高兴宣布 [Instrumentation Hub](https://grafana.com/docs/grafana-cloud/send-data/inst-hub-setup/?pg=instrumentation-hub-start-your-observability-journey-easier-and-still-stay-in-control&plcmt=in-text) 现已在 Grafana Cloud 中正式可用。

正如我们[此前预告](https://grafana.com/blog/instrumentation-hub-a-guided-scalable-way-to-roll-out-your-observability-coverage-without-losing-control/?pg=instrumentation-hub-start-your-observability-journey-easier-and-still-stay-in-control&plcmt=in-text)的那样，这个新版本引入了选择性 OpenTelemetry SDK 注入，通过一次点击给广泛的语言带来更深的运行时洞察，作为对 eBPF 插桩的补充。

## 什么是 Instrumentation Hub？

Instrumentation Hub 通过利用开源 eBPF 与 OTel 注入，让上手可观测性时最大的瓶颈——插桩——变得更快更容易。

在 Grafana Labs，我们拥护基于开放标准的可观测性，但我们也意识到，让你的系统获得有意义的覆盖，往往意味着数月的人工苦工。每一层都需要各自的插桩方式、权衡技术取舍、以及独特的脆弱步骤。

组织层面的挑战会加剧这个过程，让可观测性变成一个移动靶：覆盖不均、盲点长期存在，最终让你怀疑那份努力是否值得那份痛苦。

我们相信有更好的办法。Instrumentation Hub 是一个用于远程发现与选择性自动插桩的控制平面。它通过消除"必须手工施加插桩"这个瓶颈，帮你在几分钟内从零到达有意义的遥测。

## Instrumentation Hub 如何工作

前提很简单：你在 Kubernetes 集群上运行一条 Helm 命令来安装 [Alloy](https://grafana.com/docs/alloy/latest/?pg=instrumentation-hub-start-your-observability-journey-easier-and-still-stay-in-control&plcmt=in-text)——我们对 OpenTelemetry Collector 的发行版。

安装完成后，Instrumentation Hub 会自动编目集群上运行的一切，按 namespace 与技术分类。团队可以立刻看到存在什么、什么已被插桩、什么还没有。

然后，你使用 Grafana Cloud UI、API 自动化，或你喜欢的 LLM agent 来描述你想收集和监控**什么**以及**如何**收集和监控。

在底层，Instrumentation Hub 把这些选择翻译成可观测性 pipeline，无需手动配置。几分钟内，你就可以开始在 Grafana Cloud 可观测性平台中探索跨基础设施与服务的洞察。

当然，这不是一次性设置。团队可以随时回来，按 namespace 细化其可观测性范围，启用或禁用特定的信号收集，以平衡可观测性预算。某个服务行为异常需要 profiles？临时启用它们。某个嘈杂负载的日志太多？排除它们。想减少支出？把不再需要的收集调低。

### 可观测性是一个渐进过程

去年在 ObservabilityCon，我们提出了**可观测性需求层级（hierarchy of observability needs）**这一心智模型，用来描绘一条有效的可观测性落地路径。我们描述了应当如何从对你整个资产面的全局鸟瞰开始，逐步走向更深、更定制化的洞察。

下图示意 Instrumentation Hub 的工作回路：

```
   ① 一条 Helm 命令
   ┌──────────────────────────────────────────────────────────────┐
   │  Kubernetes 集群  ──helm install──▶  Alloy                   │
   │                                     (OTel Collector 发行版)  │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ② 自动发现与编目
   ┌──────────────────────────────────────────────────────────────┐
   │  按 namespace + 技术分类，列出：                             │
   │    ✓ 已插桩        ✗ 未插桩                                  │
   │  团队立刻看清"存在什么 / 覆盖了什么 / 漏了什么"               │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ③ 描述意图（三种入口）
   ┌──────────────────────────────────────────────────────────────┐
   │  Grafana Cloud UI │ API 自动化 │ LLM agent                   │
   │  说清楚：收集什么（what）+ 怎么收集（how）                   │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ④ 自动翻译为 pipeline
   ┌──────────────────────────────────────────────────────────────┐
   │  eBPF 插桩（零代码）  +  选择性 OTel SDK 注入（更深运行时）  │
   │  → 无需手工配置                                              │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ⑤ 持续调优（不是一次性设置）
   ┌──────────────────────────────────────────────────────────────┐
   │  按 namespace 细化范围：                                     │
   │   · 异常服务 → 临时启用 profiles                             │
   │   · 嘈杂负载 → 排除日志                                      │
   │   · 要省钱   → 调低不再需要的收集                            │
   └───────────────────────────┬──────────────────────────────────┘
                               │
                               └──▶ 回到 ③ 继续迭代
```

> 💡 **译注**：这篇文章的核心概念是 **"控制平面（control plane）"**，这个词用得很准确，值得展开。① Instrumentation Hub 被定义为"用于远程发现与选择性自动插桩的控制平面"。这里的"控制平面"意味着**它不下数据，只下指令**——真正采集数据的仍然是集群里的 Alloy（OTel Collector 发行版）。这个架构选择很关键：数据不需要经过 Grafana Cloud 中转才能被路由，采集逻辑在本地执行，控制逻辑在云端。这样既有了集中管理的便利，又避免了把 Grafana Cloud 变成数据链路上的单点。② **"选择性（selective）OTel SDK 注入"** 这个"选择性"是本次 GA 的关键增量。早先的版本主要靠 eBPF——eBPF 的优势是**零代码改动、零重启**，能立刻看到 HTTP/gRPC/SQL 等通用协议层面的信号；但它的局限也明显：**它只能看到内核能观察到的东西**，对于应用内部的业务逻辑（比如"这个函数处理了哪个客户的订单"）无能为力。OTel SDK 注入则能提供**应用内语义**（span 名称、业务属性、自定义 metric），代价是需要重启 Pod、有语言/框架依赖。把两者组合并让用户**按需选择**，才是完整方案——eBPF 先覆盖广度，SDK 注入再补深度。③ **"按 namespace 与技术分类自动编目"** 解决的是可观测性落地中最实际的一个问题：**你不知道自己有什么**。在大型 Kubernetes 集群里，几百个 workload 由不同团队在不同时间部署，没人能说清"哪些已经在发遥测、哪些完全没有"。这种"资产清单的缺失"是覆盖不均与盲点的根源。自动编目把这份清单变成可见的、结构化的，让"补盲点"从一件无从下手的事变成一件可以逐项打勾的事。④ **"从零到达有意义的遥测只需几分钟"对比"数月的人工苦工"** —— 这个对比不是营销夸张。"数月"的来源是真实的：每一层（基础设施、运行时、应用、业务）用不同的插桩技术，每个团队有自己的 CI/CD 与部署节奏，跨团队协调的时间远超过技术实施的时间。Instrumentation Hub 压缩的与其说是技术时间，不如说是**协调时间**。⑤ **"可观测性是一个渐进过程"** 和"需求层级"这个概念特别值得记住。它反对的是"一次性把所有东西都插桩"的冲动——那会导致成本失控与信号淹没。正确的路径是：先从全局鸟瞰（有什么、大概健康与否），再逐步深入到特定服务的细节。而第 ⑤ 步那个"持续调优"的能力正是支撑渐进式的必要条件：**如果开启插桩是不可逆的、或者关闭很麻烦，团队就不敢试**。⑥ 最后一条实用模式：**"某个服务行为异常需要 profiles？临时启用它们。"** 这个"临时（temporarily）"用得很准。Profiling 的开销相对较高（CPU/内存采样），长期全量开启不经济；但出问题时恰恰最需要它。能按需开关、事后关闭，才让 profiling 从"要么全开要么全关"的昂贵选项变成一种**可临时动用的诊断工具**。

---

## 总结

**关键结论**

- 正如我们此前预告的那样，这个新版本引入了选择性 OpenTelemetry SDK 注入，通过一次点击给广泛的语言带来更深的运行时洞察，作为对 eBPF 插桩的补充
- 它通过消除"必须手工施加插桩"这个瓶颈，帮你在几分钟内从零到达有意义的遥测
- 可观测性的起步可能远比它应有的难度更难，这不是什么秘密

**行文脉络**

- 什么是 Instrumentation Hub？
- Instrumentation Hub 如何工作

*（本段由正文结构与核心要点自动整理。）*
