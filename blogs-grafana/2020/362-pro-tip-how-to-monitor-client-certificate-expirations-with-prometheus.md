# 实战技巧：用 Prometheus 监控客户端证书过期时间

> 原文标题：Pro tip: How to monitor client certificate expirations with Prometheus
> 原文链接：https://grafana.com/blog/pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus/
> 发布日期：2020-03-05

---

## 核心要点

- `blackbox_exporter` 只探得动「能通过网络 TLS 握手摸到」的证书，磁盘上的 PEM 文件、kubeconfig 里内嵌或引用的证书、Kubernetes Secret 里的证书它都看不到。
- `cert-exporter`（Joe Elliott 写的）专门补这三类盲区，并以 Prometheus 指标形式暴露过期时间。
- 在 kops 建的 Kubernetes 集群上，它让所有在用证书变得可追踪，证书轮换可以在问题发生前就排进日程。
- 配套的 Grafana dashboard 用橙色/红色标出临近过期的证书，并在顶部展示 exporter 自身的错误计数。
- 部署方式很轻：拉 Docker 镜像 `joeelliott/cert-exporter`，配好采集目标即可。

## 导读

证书过期是典型的「低概率、高代价」故障：它不会随流量上升而变差，只在某一秒突然全线 401。这篇文章回答的是「怎么把证书过期这件事纳入已有的指标监控」，思路很直接——用一个 exporter 把 `NotAfter` 变成 Gauge。真正的难点不在告警配置，而在覆盖面：能被 TLS 探测到的证书只是小头，真正会漏掉的是那些躺在磁盘和 Secret 里的客户端证书。读完你会知道 `blackbox_exporter` 的能力边界在哪、`cert-exporter` 补了什么，以及为什么这类「静态配置型」对象也该被监控。

---

证书很难追踪，对管理员来说也不透明；一旦某张证书悄悄过期而没人发现，就可能酿成令人尴尬的故障。在 Grafana Labs，我们努力让一切可见、可观测——凭什么证书要例外？

本文将探讨一种用 Grafana 和 Prometheus 暴露并监控证书过期时间的简单办法。

我最近为集群里其他应用生成了一些 etcd 客户端证书，然后意识到自己根本没有办法观察这些证书的过期时间。

和 [Prometheus](/oss/prometheus/?pg=pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus&plcmt=in-text) 世界里的多数事情一样，证书也有一个开箱即用的 [exporter](https://github.com/prometheus/blackbox_exporter)。可惜在这个场景里，那个 exporter 只支持我想暴露的证书中的一个子集。那些躺在磁盘上的客户端证书怎么办？或者在 Kubernetes Secret 里的？这些非常重要的信息，blackbox exporter 都够不着。

[cert-exporter](https://github.com/joe-elliott/cert-exporter) 来救场！我设计这个 exporter 就是为了暴露 blackbox exporter 处理不了的那些证书信息，具体包括：

- 磁盘上 PEM 格式的 x509 证书；
- kubeconfig 文件中内嵌或引用的证书；
- 存储在 Kubernetes Secret 中的证书，这对 [cert-manager](https://github.com/jetstack/cert-manager) 这类应用提供了支持。

这些能力恰好帮我们追踪了一个[基于 kops](https://github.com/kubernetes/kops) 的 Kubernetes 集群里用到的所有证书。于是我们有信心可以在任何问题发生之前就安排好证书轮换。

仓库里还有一个[漂亮的 Grafana dashboard](https://github.com/joe-elliott/cert-exporter/blob/master/docs/sample-dashboard.yaml)，清晰地列出 cert-exporter 正在监控的证书。它目前会把临近过期的证书高亮成橙色和红色，当然这都完全可以自定义。cert-exporter 还会发布一个错误计数器，展示在 dashboard 顶部。

{{< figure src="/images/posts/grafana/362-pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus/01-cert-chain.svg" caption="证书过期的监控链路：cert-exporter 从磁盘 PEM、kubeconfig 和 Kubernetes Secret 三处读取证书，把 NotAfter 转成指标交给 Prometheus 抓取，再由 Grafana 着色展示。" >}}

> 💡 **译注**：为什么 `blackbox_exporter` 天然覆盖不到这些证书？它的工作方式是主动发起一次探测（HTTP/TCP/ICMP），能看到的只是「对端在握手中出示的那张证书」。而客户端证书是你自己拿去出示给别人用的，它不会出现在任何可被外部探测的端点上；磁盘上的 PEM 和 Secret 里的字节，对一个只会建连的探针来说完全不可见。这也是为什么需要一个得读文件、读 K8s API 的 exporter——它的输入不是网络，而是文件与对象存储。

## 更多信息

更多细节请查看 [readme](https://github.com/joe-elliott/cert-exporter/)，并拉取 [cert-exporter](https://hub.docker.com/r/joeelliott/cert-exporter) 镜像，今天就开始用！

---

## 总结

- **覆盖面决定这套方案的价值**：只要有一类证书（比如磁盘上的客户端证书）没被采集，告警就是残缺的。部署前先盘清证书的来源清单，再对照 exporter 支持的三类去核对。
- **`NotAfter` 是个 Gauge，不是计数器**：它的值随时间单调减小，所以告警要按「剩余秒数低于阈值」写，而不是按增长速率写；同时要确认 exporter 自身还在正常采集，否则曲线会静默地停在旧值上。
- **错误计数不能忽略**：dashboard 顶部的 error counter 反映的是「读不到证书」这类失败，它比过期更早预示问题——读不到就等同于没有监控。
- **证书轮换要能被排期**：把过期时间可视化之后，真正的收益是把轮换从「事故驱动」变成「例行任务」，这也是原文说「有信心提前安排轮换」的含义。
- 一句话：证书是配置，配置也该有指标。
