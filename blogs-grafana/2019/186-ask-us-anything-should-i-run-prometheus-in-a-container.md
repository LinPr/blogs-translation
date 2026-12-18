# 有问必答：我应该把 Prometheus 跑在容器里吗？

> 原文标题：Ask us anything: Should I run Prometheus in a container?
> 原文链接：https://grafana.com/blog/ask-us-anything-should-i-run-prometheus-in-a-container/
> 发布日期：2019-05-08

---

## 核心要点

- 结论先给：如果你在 Kubernetes 里监控服务，那 Prometheus 就应该跑在 Kubernetes 里，也就是跑成容器。
- 原因是硬约束——Prometheus 必须能直连每一个 target 才能抓取指标，而 Kubernetes 给每个 Pod 的唯一 IP 通常只在集群内可达。
- 通用原则是「Prometheus 尽量贴近被监控的服务」：互相不通的多个私有网络，就需要多个 Prometheus（或每个网络两个做 HA）。
- 容器与否对 Prometheus 本身影响很小：它是无依赖的单二进制，容器内外跑得一样好；大集群里常见做法是整台节点只留给 Prometheus，哪怕它仍然是个容器。
- 真正不适合容器化的是 `node_exporter` 这类需要访问大量内核接口的组件，它们更适合直接跑在宿主机上（或以特权 DaemonSet 形式跑）。
- 「谁来监控监控者」的答案是 Dead Man's Switch：让 Prometheus 持续发出一个永远在触发的告警，由外部服务在「告警长时间没来」时报警。

## 导读

这篇来自 Grafana Labs 客户答疑，回答的是一个很常见但容易答错的部署问题：Prometheus 到底该跑容器还是跑 VM。答案不是「看情况」这种和稀泥，而是一条很清晰的判断链：先看你监控的对象在哪（决定网络可达性），再看组件是否依赖内核接口（决定能否容器化），最后补一个「监控者自己挂了谁通知你」的兜底。读完你能得到一个可以直接套用到自己集群的部署结论，以及一个容易被忽略的 Dead Man's Switch 配置思路。

---

在 Grafana Labs，客户关于最佳实践的问题我们天天都在处理。最近有家公司问，它是不是应该跑容器化的 Prometheus 环境，而不是基于 VM 的。我们觉得这个回答也值得在这里分享。

**那么：你应该把 [Prometheus](https://grafana.com/oss/prometheus/?pg=ask-us-anything-should-i-run-prometheus-in-a-container&plcmt=in-text) 跑在容器里吗？**

如果你在 Kubernetes 里监控服务，那你大概会想把 Prometheus 跑在 Kubernetes 里，因此也就是跑成容器。这是因为 Prometheus 需要能直连每一个 target 才能抓取指标。Kubernetes 给每个 Pod 一个唯一 IP 地址，但通常这些地址只在 Kubernetes 集群内部可达。

下图把这条约束画清楚了：Prometheus 抓取走的是普通 HTTP 请求，能不能抓到完全取决于它和目标之间有没有网络路径。

![Prometheus 主动向每个 target 发起 scrape；当 target 只有集群内的 Pod IP 时，跑在集群外的 Prometheus 根本没有路由可以过去。](/images/posts/grafana/186-ask-us-anything-should-i-run-prometheus-in-a-container/01-flow.svg)

一般而言，你希望 Prometheus 服务器尽可能靠近你的服务运行。如果你有多个彼此无法通信的私有网络，那你多半需要多个 Prometheus 服务器，每个私有网络一个——或者每个网络两个以实现 HA。

除此之外，Prometheus 是一个无依赖的单二进制。它在容器内外跑得一样好。Prometheus 的「向上」扩展能力非常好，对于大型 Kubernetes 集群，常见的做法是把一整台节点专门留给 Prometheus——哪怕它仍然是个容器。

系统里另外一些组件，比如 [node_exporter](https://github.com/prometheus/node_exporter)（用于节点级指标），在容器里跑就稍微麻烦一点。它们需要直接访问大量内核接口。所以在这些情况下，直接跑在宿主机上可能更合适。我们在自己的 Kubernetes 集群上把它们跑成 DaemonSet，并配上[一些特殊配置来映射正确的接口](https://github.com/grafana/jsonnet-libs/blob/master/prometheus-ksonnet/lib/node-exporter.libsonnet)。

> 💡 **译注**：为什么「Prometheus 是单二进制、无依赖」这句话会成为容器化讨论里的关键论据？因为容器化通常要求进程把状态放在外部（便于迁移），而 Prometheus 默认恰恰把 TSDB 写在本地磁盘上——所以它「适合容器」的前提是你给它挂一个持久卷，或者在用 remote write 把数据转走后允许本地数据丢失。作者说「容器内外一样好」，指的是**进程本身**没有容器化障碍（不需要特权的内核访问、不需要 systemd、不需要改配置路径），而不是说它的数据模型天然无状态。这也是为什么大集群里常见「独占一台节点跑一个 Prometheus 容器」这种看起来不太「云原生」的部署方式：StatefulSet 式的心智模型比 Deployment 式更贴近它的真实性质。

那么问题来了：谁来监控监控者？如果 Kubernetes 集群本身出了问题，Prometheus 没法把问题通知给你怎么办？这种情况下，你应该让 Prometheus 发出一个永远在触发的告警（也就是 Dead Man's Switch），然后由一个外部服务在「该告警已经很久没触发」时通知你。这样就同时保证了 Prometheus 本身在工作，以及整条告警链路是通的。

**有关于监控最佳实践的问题想问我们？发邮件到 [help@grafana.com](mailto:help@grafana.com)。**

**想了解更多，看我们所有[与 Prometheus 相关的博客文章](https://grafana.com/tags/prometheus/?pg=ask-us-anything-should-i-run-prometheus-in-a-container&plcmt=in-text)。**

## 总结

- 判断顺序应该是「网络可达性 → 组件依赖 → 兜底监控」，而不是先问「容器是不是更先进」：Prometheus 抓不到的 target，跑得再云原生也没有意义。
- Pod IP 只在集群内可达这一条，基本决定了「监控 Kubernetes 里服务」的场景下 Prometheus 必须进集群；跨多个隔离网络时，正确做法是每个网络各部署一套，而不是想办法打通网络。
- 容器化对 Prometheus 主进程几乎无成本，但要记住它的 TSDB 是本地状态——要么挂持久卷，要么接受本地数据可丢、靠 remote write 转走。
- `node_exporter` 与 Prometheus 应分开考虑：前者依赖大量内核接口，跑在宿主机或特权 DaemonSet 上更稳，不要因为「统一用容器」而牺牲它的采集能力。
- 大集群里「整台节点只跑一个 Prometheus 容器」是常见且合理的选择，别被「容器应该小、应该共享节点」的直觉带偏。
- 最容易漏的一步是 Dead Man's Switch：没有它，Prometheus 自己挂掉时你不会收到任何告警，而这恰恰是最需要知道的故障。
