# 如何用 Hubble 与 Grafana 监控 Kubernetes 网络与安全事件

> 原文标题：How to monitor Kubernetes network and security events with Hubble and Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-kubernetes-network-and-security-events-with-hubble-and-grafana/
> 发布日期：2023-07-14

---


## 核心要点

- 然而，可观测性数据如果通过统一界面访问会更有用——最好是集中式的界面
- Grafana 的「大帐篷（big tent）」理念，使它成为从云原生领域常用的大量工具中获取洞察的毫无疑问的选择
- 但吸引我们注意的是 Tempo 提供的服务地图——它用的是 node graph 可视化
- 在 Isovalent，我们利用 eBPF 技术为 Kubernetes 打造下一代网络、安全与可观测性工具
- 去年，我们宣布了与 Grafana Labs 的战略合作，目标是让基础设施团队与开发者团队深入洞察其应用的连通性、安全性与性能

## 导读

*Anna Kapuścińska 是 Isovalent 的软件工程师，在业界积累了丰富的开发者与 SRE 双重经验。现在她负责 Isovalent 的可观测性产品，如 Hubble、Tetragon 与 Timescape，以及它们各自对应的 Grafana 集成。*（全文分 3 个小节展开。）

---

在 Isovalent，我们利用 eBPF 技术为 Kubernetes 打造下一代网络、安全与可观测性工具。去年，我们宣布了[与 Grafana Labs 的战略合作](https://isovalent.com/blog/post/grafana-and-isovalent-cilium-partnership/)，目标是让基础设施团队与开发者团队深入洞察其应用的连通性、安全性与性能。作为[这次合作](https://grafana.com/blog/2022/10/24/grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/?pg=how-to-monitor-kubernetes-network-and-security-events-with-hubble-and-grafana&plcmt=in-text)的一部分，我们开发了 [Hubble 数据源插件](https://grafana.com/grafana/plugins/isovalent-hubble-datasource/?pg=blog&plcmt=body-txt)（目前在 Grafana 中处于 beta 阶段），用来帮助监控网络与安全事件。

## Hubble 是什么，它如何用于可观测性？

Hubble 是构建在 Cilium 之上的网络可观测性工具——Cilium 是一个开源、由 eBPF 驱动的网络与安全方案。Hubble 以完全透明的方式，让你深入看清服务之间以及网络基础设施内部的通信。可以把它想象成一架望向网络的望远镜。

历史上，某些网络与安全问题非常难以诊断。系统管理员可以用高级命令行工具获得一些线索，但要把这些信息与应用性能关联起来，是一项手工而耗时的任务，需要多位具备不同专业知识的工程师协作。

把 eBPF 作为 [Hubble](https://isovalent.com/blog/post/hubble-series-re-introducing-hubble/) 或 [Tetragon](https://isovalent.com/blog/post/2022-05-16-tetragon/) 这类工具的基础——后者是一个灵活高效的可观测性与安全方案——让我们能给用户对网络与安全事件的极细致可视化。这些事件本质上是底层的，但我们用高层上下文（例如 Kubernetes 元数据）来增强它们。

然而，可观测性数据如果通过统一界面访问会更有用——最好是集中式的界面。这正是 Grafana LGTM 技术栈登场的地方（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）。在与客户和开源用户交流时，我们发现几乎每个人都在某种程度上用 Grafana 来可视化自己的数据。Grafana 的[「大帐篷（big tent）」理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx)，使它成为从云原生领域常用的大量工具中获取洞察的毫无疑问的选择。

Hubble 数据源插件背后的理念是：把细粒度的网络与安全事件可视化出来，并且让平台团队与应用团队都能轻松消费。该插件集成了三个底层数据存储：[Hubble Timescape](https://isovalent.com/hubble-timescape/)、Prometheus（存放 Hubble 网络指标）以及 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)（存放可与其他信号关联的 trace）。

下图示意插件与三个数据存储的关系：

```
                        ┌───────────────────────────────┐
   Cilium (eBPF)        │        Grafana 实例           │
   ┌──────────────┐     │  ┌─────────────────────────┐  │
   │ 网络流 / 事件│     │  │  Hubble 数据源插件      │  │
   └──────┬───────┘     │  │  · flows query          │  │
          │             │  │  · process ancestry     │  │
          ▼             │  │  · HTTP service map     │  │
   ┌──────────────┐     │  └───┬─────────┬─────────┬───┘  │
   │   Tetragon   │     │      │         │         │      │
   │ （进程事件） │     │      ▼         ▼         ▼      │
   └──────┬───────┘     │  ┌───────┐ ┌───────┐ ┌───────┐  │
          │             │  │Times- │ │ Prome-│ │ Tempo │  │
          └────────────▶│  │ cape  │ │ theus │ │       │  │
                        │  └───────┘ └───────┘ └───────┘  │
                        └───────────────────────────────┘
     Timescape：明细事件存储    Prometheus：聚合后的指标
     Tempo：可关联到别的信号的 trace
```

> 💡 **译注**：**Hubble** 与 **Tetragon** 都出自 Isovalent、都基于 eBPF，但职责不同，容易混淆：
>
> - **Hubble** 关注**网络层**：它挂在 Cilium 的 datapath 上，记录每一次连接（flow）——谁连谁、协议、端口、被哪条网络策略放行或拒绝、耗时多少。它是「网络流量的观测器」。
> - **Tetragon** 关注**进程与系统调用层**：它挂钩内核的进程执行、文件访问、网络系统调用等，能回答「这个 pod 里跑了什么命令、它的父进程是谁」。它是「运行时安全的执行器」。
>
> 所以本文的三项功能分工很清楚：flows query 用 Hubble 的网络流，process ancestry tree 用 Tetragon 的进程事件，HTTP service map 则把 Hubble 的 HTTP 指标转成节点图。
>
> 至于 **eBPF** 为什么是这两者的基础：eBPF 让程序可以安全地挂载到内核的钩子点上，在内核里直接采集数据，**不需要改应用代码、不需要 sidecar**。相比传统的抓包或代理方案，它的开销更低、视角更全（能看到被 iptables/网络策略丢弃的包，而这类包在应用侧是完全不可见的）。

## 如何用 Grafana 的 Hubble 插件监控 Kubernetes 集群

### 用 flows query 监控 Kubernetes 网络流

我们开发的第一个功能是 *flows query*。思路很简单：让用户能任意切分、组合网络流，就像用 [Hubble CLI](https://github.com/cilium/hubble/) 那样，但不必离开浏览器里的 Grafana 标签页。

Hubble 在所有网络层采集网络流，并用 Kubernetes 元数据为其打上注解。随后这些流被存入 Hubble Timescape——这是 Isovalent 的企业级可观测性平台，客户可以部署到自己的基础设施中——从那里再暴露给 Grafana 实例。

在调试棘手的网络问题时，能带着 Kubernetes 上下文检索细粒度网络流，这一点无可匹敌。我们在客户中最常见的用法，是审查被网络策略丢弃的流量。通过查询被丢弃的流，你可以轻松看出是网络策略缺少某些规则，还是 pod 在尝试发送意外的（可能是恶意的）流量。其他用法包括排查应用配置问题，以及底层网络层的问题。

### 用 process ancestry tree 监控 Kubernetes 进程事件

Hubble 数据源插件的另一个特色功能是 *process ancestry tree*（进程祖先树）。与 flows query 一样，它依赖 Hubble Timescape 作为底层数据存储，但它检索的不是网络流，而是 Tetragon 产生的进程事件。得益于 Tetragon 的 eBPF 钩子，我们能追踪 Kubernetes 集群中所有的进程执行，并为任意 pod 重建完整的进程树。为了可视化这些数据，我们为 Grafana 开发了 [Hubble Process Ancestry 面板插件](https://grafana.com/grafana/plugins/isovalent-hubbleprocessancestry-panel/?pg=blog&plcmt=body-txt)。从安全角度看这特别有用：当安全工程师在 Kubernetes 上下文中看到进程层级时，他们能快速判断一条可疑命令是恶意行为者的产物，还是应用正常操作的结果。

进程事件的来源是内核钩子，所以能画出「谁生出了谁」：

```
  pod: checkout-7d9f
  ┌──────────────────────────────────────────────┐
  │  containerd-shim                             │
  │    └── /app/server            ← 正常启动      │
  │          ├── /bin/sh          ← 可疑：shell   │
  │          │     └── curl ...   ← 可疑：外联    │
  │          └── /app/worker                     │
  └──────────────────────────────────────────────┘
        只要一条命令的祖先链里出现 shell，
        基本就值得人工看一眼
```

### 用 HTTP service map 监控 Kubernetes 中的 HTTP 流量

最后一个功能的灵感，HTTP service map，来自 Grafana Tempo。Tempo 有一个[「traces to metrics」特性](https://grafana.com/blog/2022/08/18/new-in-grafana-9.1-trace-to-metrics-allows-users-to-navigate-from-a-trace-span-to-a-selected-data-source/?pg=blog&plcmt=body-txt)，把分布式 trace 聚合成 Prometheus 指标。类似地，Hubble 把网络流聚合成可用 Prometheus 数据源可视化的指标。但吸引我们注意的是 Tempo 提供的服务地图——它用的是 [node graph](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/node-graph/?pg=blog&plcmt=body-txt) 可视化。Tempo 的服务地图是用 Prometheus 指标渲染出来的。我们决定做同样的事——把 Hubble 的 HTTP 指标转换成一张图。

我们的服务地图可视化流经 Kubernetes 集群的所有 HTTP 流量。你可以在全局集群视图与单个 namespace 视图之间选择。地图的粒度在 Hubble 侧可配置，视你的需求，可以让每个 pod、IP 地址、Kubernetes 工作负载或 Kubernetes 标签成为一个节点。除图形可视化之外，服务地图还展示关于 HTTP 流量的 RED 统计：每秒请求数、错误率以及平均请求耗时。

> 💡 **译注**：**RED** 是 Google SRE 体系里针对「请求型服务」的一组黄金指标：**R**ate（每秒请求数）、**E**rrors（错误率）、**D**uration（耗时）。它常与 **USE**（Utilization / Saturation / Errors，面向资源）配对使用——服务看 RED、资源看 USE。
>
> 这里值得注意的设计是：服务地图上的边说到底是「有流量」，还是「有错误」？RED 三项被放在节点上而非边上，意味着**判读方式是先看节点颜色定位问题服务，再看边确定调用来源**。如果只把错误率画在边上，那么一个被上游疯狂调用、错误率高但根因在自身下游的服务，会看起来像是边的问题。

## Hubble 与 Grafana 的下一步

对我们来说，开发数据源插件的过程真的非常顺畅。尽管我们缺乏 TypeScript 经验（我们多数人是 Go 开发者），借助 [Grafana 面向插件开发者的工具链](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=blog&plcmt=body-txt#updated-grafana-plugin-development-tools)，我们还是迅速上手了。Grafana Labs 团队给我们的反馈也极其有帮助。

故事绝不会到此结束。Hubble 数据源插件目前以 beta 阶段发布，我们正在积极开发它。我们正在扩展已有功能，例如为 flows query 或服务地图增加更多过滤器，同时也在加入全新的功能。

我们路线图上的事项之一，是支持 Hubble Relay——它可以从 Kubernetes 集群流式传输实时网络流。这个功能会让那些不把事件存入 Hubble Timescape 的 Cilium 开源用户也能使用 flows query。

我们非常乐意收到反馈，并在我们的 Slack 社区中讨论新的插件特性。试用一下 Hubble 数据源插件，来 [Cilium & eBPF Slack](https://cilium.slack.com/) 的 #grafana 频道参与讨论吧！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 然而，可观测性数据如果通过统一界面访问会更有用——最好是集中式的界面
- Grafana 的「大帐篷（big tent）」理念，使它成为从云原生领域常用的大量工具中获取洞察的毫无疑问的选择
- 但吸引我们注意的是 Tempo 提供的服务地图——它用的是 node graph 可视化

**行文脉络**

- Hubble 是什么，它如何用于可观测性？
- 如何用 Grafana 的 Hubble 插件监控 Kubernetes 集群
- Hubble 与 Grafana 的下一步

*（本段由正文结构与核心要点自动整理。）*
