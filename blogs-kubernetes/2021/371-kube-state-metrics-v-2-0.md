# kube-state-metrics 迈入 v2.0

> 原文标题：kube-state-metrics goes v2.0
> 原文链接：https://kubernetes.io/blog/2021/04/13/kube-state-metrics-v-2-0/
> 发布日期：2021-04-13
> 原文作者：Lili Cosic（Red Hat）、Frederic Branczyk（Polar Signals）、Manuel Rüger（Sony Interactive Entertainment）、Tariq Ibrahim（Salesforce）

---

## 核心要点

- kube-state-metrics 于 2021 年 4 月发布 v2.0，alpha 版本早在 2020 年 9 月就已放出；同一批镜像构建还首次覆盖了 ARM、ARM64、PPC64 与 S390x。
- 用户可见的破坏性变更集中在 flag 重命名：`--namespace` → `--namespaces`、`--collectors` → `--resources`、`--metric-blacklist` / `--metric-whitelist` → `--metric-denylist` / `--metric-allowlist`。
- 所有 `kube_hpa_*` 指标改名为 `kube_horizontalpodautoscaler_*`；与 Kubernetes 相关的指标标签统一改成 snake_case。
- 一批让 Prometheus 基数（cardinality）过高的指标被移除，v1.9 起标记废弃的 stable 指标也在 v2.0 全部删除。
- 镜像从 `quay.io/coreos/kube-state-metrics` 迁到 `k8s.gcr.io/kube-state-metrics/kube-state-metrics`（该仓库后来又被 `registry.k8s.io` 取代），仓库自带的 Helm chart 迁往 prometheus-community。
- v2.0 首次补上了规模与性能测试，用于暴露大集群下的问题，并据此给出资源 request 的推荐值。

## 导读

kube-state-metrics 是 Kubernetes 集群里最容易被误解的一个组件：它不采集 CPU、内存这类用量指标，而是把 API 对象的状态「拍平」成指标。v2.0 是它第一个大版本，动的主要是接口而不是能力——flag 改名、指标改名、删掉高基数指标，让长期维护变得可行。文章解释了它做什么、为什么值得用，然后逐条列出升级时必须处理的破坏性变更。如果你有仪表盘或告警规则直接写着 `kube_hpa_*` 或者用着旧的 flag，这篇是升级前的必读清单。

---

## 是什么？

[kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) 是 Kubernetes 组织下的一个项目，它根据 Kubernetes 原生资源的当前状态生成 Prometheus 格式的指标。做法是监听 Kubernetes API，收集资源与对象的信息，例如 Deployment、Pod、Service、StatefulSet。完整的资源清单在 kube-state-metrics 的[文档](https://github.com/kubernetes/kube-state-metrics/tree/master/docs)中可以查到。

下图示意它的数据路径：

{{< figure src="/images/posts/kubernetes/371-kube-state-metrics-v-2-0/01-metrics-path.svg"
    caption="kube-state-metrics 通过 List/Watch 从 kube-apiserver 读取对象状态，翻译成 Prometheus 指标后由 Prometheus 抓取，供告警规则与仪表盘消费。" >}}

> 💡 **译注**：为什么集群里已经有 metrics-server 或 cAdvisor 了，还需要它？因为那两者回答的是「用了多少」（CPU、内存、网络字节数），kube-state-metrics 回答的是「对象长什么样」——某个 Deployment 期望几个副本、实际几个可用，某个 Pod 重启了几次，某个 PVC 处于什么阶段。前者是从采集端推上来的用量，后者是把 API server 里的对象状态翻译成时序数据，两者互补而不是替代。

## 为什么？

`kube-state-metrics` 开箱即用地提供了大量有用的指标和洞察。这些指标可以用来观察集群：既可以只看指标本身，也可以做成仪表盘，或者接入告警链路。举几个例子：

- `kube_pod_container_status_restarts_total` 可以用来对不断崩溃重启的 Pod 告警。
- `kube_deployment_status_replicas` 配合 `kube_deployment_status_replicas_available`，可以判断一个 Deployment 是成功滚动完成了，还是卡住了。
- `kube_pod_container_resource_requests` 和 `kube_pod_container_resource_limits` 可以用在容量规划的仪表盘里。

可用的指标远不止这些。想了解其他指标及其细节，请查阅[文档](https://github.com/kubernetes/kube-state-metrics/tree/master/docs#readme)。

## v2.0 有哪些新东西？

现在我们知道 kube-state-metrics 是什么了，接下来很高兴宣布下一个版本：kube-state-metrics v2.0！这个版本筹备已久，最早在 2020 年 9 月以 alpha 形式发布。为了降低维护负担，我们清掉了技术债，也调整了一些围绕用户可见 flag 与 API、表述上容易混淆的措辞。我们还移除了一些会给 Prometheus 带来不必要高基数的指标。为了 2.0 这个版本，我们专门搭建了规模与性能测试，这让我们能更好地判断在大集群里是否踩到了问题，也能为你的集群整理出资源 request 的推荐配置。在这个版本（以及 v1.9.8）中，还引入了支持多架构的容器镜像构建，因此 kube-state-metrics 现在可以跑在 ARM、ARM64、PPC64 和 S390x 上。

闲话少说，下面是值得关注、会影响到用户的破坏性变更清单。完整的变更、特性与缺陷修复列表见文末的 changelog。

- flag `--namespace` 重命名为 `--namespaces`。如果你用的是旧名字，部署最新版本前务必改过来。
- flag `--collectors` 重命名为 `--resources`。
- flag `--metric-blacklist` 和 `--metric-whitelist` 重命名为 `--metric-denylist` 和 `--metric-allowlist`。
- flag `--metric-labels-allowlist` 允许你指定一组 Kubernetes label，它们会被转换成 `kube_<resource-name>_labels` 指标的维度。默认情况下，该指标只包含 name 和 namespace 两个 label。
- 所有以 `kube_hpa_*` 为前缀的指标改名为 `kube_horizontalpodautoscaler_*`。
- 与 Kubernetes 相关的指标 label 统一转换为 snake_case。
- 如果你把 kube-state-metrics 当作库来引用，我们的 Go module 路径已更新为 `k8s.io/kube-state-metrics/v2`。
- 按照 [v1.9 版本中的公告](https://github.com/kubernetes/kube-state-metrics/tree/release-1.9/docs#metrics-deprecation)，所有已废弃的 stable 指标都被移除了。
- `quay.io/coreos/kube-state-metrics` 镜像不再更新。`k8s.gcr.io/kube-state-metrics/kube-state-metrics` 成为新的官方位置*（更新：`k8s.gcr.io` 已被 `registry.k8s.io` 取代）*。
- kubernetes/kube-state-metrics 仓库内自带的 Helm chart 已废弃，新位置是 <https://github.com/prometheus-community/helm-charts>。

v2.0 完整变更清单（含新特性、缺陷修复与其他破坏性变更）见完整的 [CHANGELOG](https://github.com/kubernetes/kube-state-metrics/blob/master/CHANGELOG.md)。

> 💡 **译注**：为什么「移除几个指标」值得写进破坏性变更？因为 kube-state-metrics 每个指标都带一堆 label（namespace、pod、container、各种推荐标签），每个 label 组合在 Prometheus 里都是一条独立的 series。像 `kube_pod_annotations` 这种把用户自定义 annotation 当 label 的指标，annotation 一多就能把 series 数量推到百万级，直接吃掉 Prometheus 的内存与查询预算。删掉这类指标不是功能缩水，而是把「默认安全」还给用户——真需要自定义维度时，用 `--metric-labels-allowlist` 显式挑选即可。

## 遇到问题了？

感谢所有用户到目前为止的测试，也感谢所有贡献者提交的 issue 报告以及代码与文档修改！如果你发现问题，我们这些 [maintainer](https://github.com/kubernetes/kube-state-metrics/blob/master/OWNERS) 非常乐意看看，欢迎开一个 [GitHub issue](https://github.com/kubernetes/kube-state-metrics/issues/new/choose) 反馈。

---

## 总结

- v2.0 的实质是「清理接口」：能力没有质变，但 flag、指标名、模块路径三处改名，加上废弃指标被删，让项目能长期维护下去。
- 升级前先自查三样东西：部署清单里的旧 flag、仪表盘/告警里的 `kube_hpa_*`、以及有没有依赖已被删除的 metric。
- 镜像与 Helm chart 都换了家：`quay.io/coreos/...` 不再更新，chart 去 prometheus-community 找。
- `--metric-labels-allowlist` 是控制基数的正门：默认只带 name 和 namespace，想加维度就显式列出来。
- 多架构镜像让 kube-state-metrics 能在 ARM、PPC64、S390x 上运行，边缘与异构集群不必再单独找替代方案。
- 一句话：v2.0 是「一次必要的断腕」，升级前把引用旧名字的地方都改掉，之后就能长期省心。
