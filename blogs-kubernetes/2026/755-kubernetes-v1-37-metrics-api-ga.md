# Kubernetes v1.37：Metrics API 晋升 stable

> 原文标题：Kubernetes v1.37: Metrics API graduates to stable
> 原文链接：https://kubernetes.io/blog/2026/08/27/kubernetes-v1-37-metrics-api-ga/
> 发布日期：2026-08-27
> 原文作者：ChengHao Yang

---

## 核心要点

- `metrics.k8s.io` 在 v1.37 升为 `v1`，资源类型与字段与 `v1beta1` **完全一致**，只是 API 版本号毕业，采集口径与返回值都没变。
- 这个 API 早在 v1.6 以 alpha 引入、v1.8 转 beta，此后多年未改，HPA 与 `kubectl top` 一直依赖它——GA 只是给这份事实上稳定的接口补上正式承诺。
- `kubectl top` 两个版本都支持，优先用 `v1`，集群没有 `v1` 时自动回退 `v1beta1`；但 **HPA 控制器目前仍只认 `v1beta1`**，基于发现机制的版本选择要等后续版本。
- 不需要开任何特性门控；前提是你选的实现（如 metrics-server）开始提供 `v1.metrics.k8s.io`，并注册对应的 `APIService`。
- 过渡期实现应**同时提供 `v1` 与 `v1beta1`**，`v1beta1` 在 v1.37 仍然可用，老客户端不会被断掉。

## 导读

`kubectl top` 显示的 CPU 和内存数字来自哪里？来自 `metrics.k8s.io` 这个只有两种资源类型的小 API。它在 v1.37 从 `v1beta1` 升到 `v1`，成为受 Kubernetes 稳定 API 兼容性承诺保护的接口。升级的实际动作很少——不开门控、不改字段、不换指标，但需要确认你集群里的指标实现同时提供两个版本，否则老客户端和 HPA 会分别踩到不同的坑。

---

## 一个长期存在的 API 走向 stable

Kubernetes v1.37 把 `metrics.k8s.io` 升为 stable（`v1`）。该 API 提供节点与 Pod 的 CPU、内存用量，也是 `kubectl top` 以及基于资源指标做自动扩缩的底层接口。

对集群运维者和应用开发者来说，这次毕业意味着该 API 现在拥有了 Kubernetes stable API 所对应的稳定性保证。`v1` 与 `v1beta1` 的资源类型和字段完全相同；这只是一次 **API 版本**的毕业，而不是采集或返回的指标发生了变化。

资源 Metrics API 在 Kubernetes v1.6 以 alpha 引入，v1.8 转为 beta。此后它一直没有改动，多年来被 HorizontalPodAutoscaler（HPA）和 `kubectl top` 等客户端用于生产环境。Kubernetes v1.37 正式把这个久经考验的 API 毕业为 `metrics.k8s.io/v1`。

该 API 暴露两种资源类型：

- `NodeMetrics`，节点的 CPU 与内存用量。
- `PodMetrics`，Pod 的 CPU 与内存用量，并在其 `containers` 字段中按容器细分。

这个 API 有意保持得很小。它只提供自动扩缩和基础巡检所需的资源指标；它不是完整监控流水线的替代品，也不是自定义指标 API（`custom.metrics.k8s.io`）的替代品。

> 💡 **译注**：这里的关键区别是「API 版本稳定性」和「指标能力」是两件事。`v1beta1` → `v1` 的毕业意味着：字段不会再被破坏性修改，删除字段必须走废弃流程并至少保留三个版本。但它并不代表 metrics-server 会突然多出更多指标——资源指标仍然只有 CPU 和内存的瞬时用量，既没有历史聚合，也没有网络、磁盘等维度。想要这些，得去 `custom.metrics.k8s.io`、`external.metrics.k8s.io` 或者真正的监控系统里找。

## v1.37 发布带来了什么变化？

除了 API 版本号，`v1` 的接口面与 `v1beta1` 完全一致。没有重命名的字段，没有新增字段，返回的 CPU 与内存数值含义也没有变化。

例如，客户端可以从 stable 端点读取节点指标：

```
kubectl get --raw /apis/metrics.k8s.io/v1/nodes
```

同样，也可以读取某个命名空间下 Pod 的指标：

```
kubectl get --raw /apis/metrics.k8s.io/v1/namespaces/default/pods
```

`kubectl top` 支持两个 API 版本。它在可用时优先使用 `v1`，在尚未提供 `v1` 的集群上自动回退到 `v1beta1`。HPA 控制器目前只支持 `v1beta1`；基于发现机制在 `v1` 与 `v1beta1` 之间做选择的支持已经列入计划，但在 Kubernetes v1.37 中尚不可用。

下图是这套 API 的请求路径——注意 `kube-apiserver` 在这里只做聚合层转发，指标本身由集群里安装的 `metrics-server` 从 `kubelet` 采集：

![metrics.k8s.io/v1 的请求路径：kubectl top 或 HPA 请求经 API 聚合层转发给 metrics-server，metrics-server 再从 kubelet 的 Summary API 取原始用量。](/images/posts/kubernetes/755-kubernetes-v1-37-metrics-api-ga/01-aggregation-path.svg)

## 你需要做什么

你不需要开启任何特性门控。Metrics API 通过 [API 聚合层](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-aggregation-layer/)提供，由 [metrics-server](https://github.com/kubernetes-sigs/metrics-server) 之类的实现来支撑。你可以选择 `metrics.k8s.io` 的任意实现；要让 `v1` 版指标 API 在你的集群里可用，你选的实现必须提供 `v1.metrics.k8s.io` API，并且你需要[注册](https://kubernetes.io/docs/tasks/extend-kubernetes/configure-aggregation-layer/)一个关联的 [`APIService`](https://kubernetes.io/docs/reference/kubernetes-api/apiregistration/api-service-v1/)。

在过渡期，各实现应同时提供 `v1` 和 `v1beta1`。保留两个版本可以维持与老客户端的兼容性。`v1beta1` API 在 Kubernetes v1.37 中仍然可用。

你可以这样查看集群提供了哪些版本：

```
kubectl get --raw /apis/metrics.k8s.io/ | jq .
```

一旦你的指标实现支持 `v1`，还可以检查它的 `APIService` 是否可用：

```
kubectl get apiservice v1.metrics.k8s.io
```

## 延伸阅读

- 阅读 [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) 文档。
- 阅读 [KEP-5207](https://www.kubernetes.dev/resources/keps/5207/)，即该 API（毕业）的提案。
- 了解 [Metrics API](https://github.com/kubernetes/metrics#resource-metrics-api) 及其参考实现 [metrics-server](https://github.com/kubernetes-sigs/metrics-server)。

## 参与贡献

Metrics API 由 [SIG Instrumentation](https://www.kubernetes.dev/community/community-groups/sigs/instrumentation/) 维护。想提问、反馈或贡献，请加入 Kubernetes Slack 的 [#sig-instrumentation](https://kubernetes.slack.com/messages/sig-instrumentation) 频道，或参加 SIG Instrumentation 的例会。

---

## 总结

- **这次升级是「版本号毕业」，不是「能力升级」**：字段、语义、返回值都没动。如果你的实现已经提供 `v1`，切换成本接近零；如果还没提供，`v1beta1` 在 v1.37 依然在服务，不必紧急改造。
- **真正需要动手的是实现方**：`metrics-server` 等要注册 `v1.metrics.k8s.io` 的 `APIService`，并在过渡期同时服务两个版本——只提供 `v1` 会让仍按 `v1beta1` 硬编码的客户端（包括当前的 HPA 控制器）拿不到数据。
- **`kubectl top` 与 HPA 的节奏不同**：前者已经会按发现结果挑版本，后者仍锁定 `v1beta1`。排查「`kubectl top` 正常但 HPA 报 unknown metric」时，先看这一步差异，而不是指标链路本身。
- **边界**：`metrics.k8s.io` 只给节点与 Pod 的 CPU、内存瞬时用量，没有历史、没有网络与磁盘。把它当「监控」用会很快撞到墙——容量分析、趋势告警仍然要靠 Prometheus 一类的系统。
- **一句话**：v1.37 之后，`kubectl top` 背后的那个小 API 终于拿到了和它实际地位相称的稳定承诺。
