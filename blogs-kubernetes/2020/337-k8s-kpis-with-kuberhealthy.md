# 用 Kuberhealthy 定义 K8s KPI

> 原文标题：K8s KPIs with Kuberhealthy
> 原文链接：https://kubernetes.io/blog/2020/05/29/k8s-kpis-with-kuberhealthy/
> 发布日期：2020-05-29
> 原文作者：Joshulyne Park（Comcast）、Eric Greer（Comcast）

---

## 核心要点

- Kuberhealthy 2.0.0 在 KubeCon San Diego 2019 发布，把项目从「一组检查脚本」改造成 Kubernetes operator，任何人都能用任意语言写检查容器；本文配套的版本是 v2.2.0。
- 默认安装后只有两个常驻 Pod，负责创建、协调、追踪检查 Pod，并对外提供 JSON 状态页与 `/metrics`；其余 Pod 都是执行完即销毁的 checker。开箱自带三个检查：`daemonset`、`deployment`（建 Deployment → 滚动更新 → 经 Service 访问 → 全删）与 `dns-status-internal`。
- `check-reaper` cronjob 每几分钟跑一次，确保遗留的已完成 checker Pod 不超过 5 个，避免检查历史把集群撑爆。
- 可用性用 `kuberhealthy_check` 计数器换算：`Uptime = 通过次数 × 检查间隔`，`Downtime = 失败次数 × 检查间隔`，再用一条 PromQL 就能算出 30 天可用率。
- 四个指标撑起四类 KPI：`kuberhealthy_check`（可用性）、资源计数（利用率）、`kuberhealthy_check_duration_seconds`（时延）、告警数（错误）。
- 照抄前要留意两处算式：原文可用率分母 `Uptime * Downtime` 按上下文应为 `Uptime + Downtime`；正文那条 30 天可用率的 PromQL 分母取的是成功次数而非总次数，算出来的值比真实可用率更悲观。

## 导读

把「集群是否健康」变成一个能上报表的 KPI，中间缺的其实是「怎么测」。Kuberhealthy 的思路是把检查也当成 Kubernetes 对象：每个检查是一个 CRD（`khcheck`），每次执行就拉起一个 checker Pod，跑完即销毁，结果落在一个可抓取的 `/metrics` 端点上。这篇来自 Comcast 团队的文章把这条路走完了全程：从 Helm 安装、默认的三个检查、自定义检查怎么写，一直到最后用四条 PromQL 把可用性、利用率、时延、告警算出来。特别值得一看的是它给出的可用性定义——不是「apiserver 能否响应」，而是「我能不能在这个集群里完整走一遍 Deployment 的创建、滚动更新与删除」，这个选择直接把控制面、调度、网络、Service 全部纳入了探测范围。

---

## 从 Kuberhealthy v2.0.0 继续前行

去年 11 月在 KubeCon San Diego 2019，我们宣布了 [Kuberhealthy 2.0.0](https://www.youtube.com/watch?v=aAJlWhBtzqY) 的发布——把 Kuberhealthy 改造为一个用于合成监控（synthetic monitoring）的 Kubernetes operator。这项新能力让开发者可以创建自己的 Kuberhealthy 检查容器，对自己的应用与集群做合成监控。社区很快接受了这个新特性，我们感谢每一位在集群中实现并测试 Kuberhealthy 2.0.0 的人。感谢所有报告问题、在 #kuberhealthy Slack 频道参与讨论的各位。我们很快着手用更新的版本回应大家的全部反馈。此外，我们还写了一份指南，讲如何轻松安装和使用 Kuberhealthy，以便采集一些有用的合成 [KPI](https://kpi.org/KPI-Basics)。

## 部署 Kuberhealthy

要安装 Kuberhealthy，请确保已安装 [Helm 3](https://helm.sh/docs/intro/install/)。如果没有，你也可以使用这个 [deploy 目录](https://github.com/Comcast/kuberhealthy/tree/master/deploy)里的扁平 spec 文件。如果你不使用 [Prometheus Operator](https://github.com/coreos/prometheus-operator)，应使用 [kuberhealthy-prometheus.yaml](https://github.com/Comcast/kuberhealthy/blob/master/deploy/kuberhealthy-prometheus.yaml)；如果使用，则用 [kuberhealthy-prometheus-operator.yaml](https://github.com/Comcast/kuberhealthy/blob/master/deploy/kuberhealthy-prometheus-operator.yaml)。如果你完全不用 Prometheus，也仍然可以通过 JSON 状态页和/或 InfluxDB 集成来使用 Kuberhealthy，用的是[这份 spec](https://github.com/Comcast/kuberhealthy/blob/master/deploy/kuberhealthy.yaml)。

### 用 Helm 3 安装：

#### 1. 在目标 Kubernetes 集群/上下文中创建名为 "kuberhealthy" 的 namespace：

```
kubectl create namespace kuberhealthy
```

#### 2. 把当前 namespace 设为 "kuberhealthy"：

```
kubectl config set-context --current --namespace=kuberhealthy
```

#### 3. 把 kuberhealthy 仓库加入 Helm：

```
helm repo add kuberhealthy https://comcast.github.io/kuberhealthy/helm-repos
```

#### 4. 根据你的 Prometheus 实现，用适合你集群的命令安装 Kuberhealthy：

- 如果你使用 [Prometheus Operator](https://github.com/coreos/prometheus-operator)：

```
helm install kuberhealthy kuberhealthy/kuberhealthy --set prometheus.enabled=true,prometheus.enableAlerting=true,prometheus.enableScraping=true,prometheus.serviceMonitor=true
```

- 如果你使用 Prometheus，但不使用 Prometheus Operator：

```
helm install kuberhealthy kuberhealthy/kuberhealthy --set prometheus.enabled=true,prometheus.enableAlerting=true,prometheus.enableScraping=true
```

关于如何配置合适的 scrape annotation，请参见下文的 [Prometheus 集成细节](#prometheus-集成细节)一节。

- 最后，如果你不使用 Prometheus：

```
helm install kuberhealthy kuberhealthy/kuberhealthy
```

执行 Helm 命令会自动安装最新版本的 Kuberhealthy（v2.2.0）以及几个基础检查。如果执行 `kubectl get pods`，你应该会看到两个 Kuberhealthy Pod。这两个 Pod 负责创建、协调并追踪测试 Pod。它们同时提供 JSON 状态页与 `/metrics` 端点。你看到的其他每个 Pod 都是 checker Pod，设计为执行完就关闭。

下图示意一次检查从声明到被采集的路径：

{{< figure src="/images/posts/kubernetes/337-k8s-kpis-with-kuberhealthy/01-check-lifecycle.svg"
    caption="khcheck CRD 声明「要检查什么、多久跑一次」，控制 Pod 按 runInterval 创建 checker Pod，checker 跑完即销毁，结果汇总到同一组 /metrics 指标上供 Prometheus 抓取。" >}}

这个拆分解释了为什么 Kuberhealthy 的指标看起来像「计数器」而不是「瞬时状态」：每次检查执行都会为 `kuberhealthy_check` 增加一个样本，可观测性系统看到的是历史事件流，而不是某个 Pod 当前的存活状态。

## 配置额外的检查

接下来，你可以执行 `kubectl get khchecks`。默认应该会看到三个 Kuberhealthy 检查：

- [daemonset](https://github.com/Comcast/kuberhealthy/tree/master/cmd/daemonset-check)：部署并拆除一个 DaemonSet，以确保集群中所有节点都正常。
- [deployment](https://github.com/Comcast/kuberhealthy/tree/master/cmd/deployment-check)：创建一个 Deployment，然后触发一次滚动更新，测试该 Deployment 能通过 Service 访问，最后把一切删除。这个过程中的任何问题都会让该检查报告失败。
- [dns-status-internal](https://github.com/Comcast/kuberhealthy/tree/master/cmd/dns-resolution-check)：验证集群内部 DNS 是否按预期工作。

要查看其他可用的外部检查，请浏览[外部检查注册表](https://github.com/Comcast/kuberhealthy/blob/master/docs/EXTERNAL_CHECKS_REGISTRY.md)，在那里你能找到其他可以应用到集群、用来启用各种检查的 yaml 文件。

Kuberhealthy 检查 Pod 应该在 Kuberhealthy 开始运行后不久（1–2 分钟）就开始工作。此外，`check-reaper` cronjob 每隔几分钟运行一次，确保同一时间遗留的已完成的 checker Pod 不超过 5 个。

要查看这些检查的状态页，你需要通过编辑 `kuberhealthy` Service 并把 `Type: LoadBalancer` 设置上去，来把该服务对外暴露，或者使用 `kubectl port-forward service/kuberhealthy 8080:80`。访问时，该服务端点会显示如下 JSON 状态页：

```
{
    "OK": true,
    "Errors": [],
    "CheckDetails": {
        "kuberhealthy/daemonset": {
            "OK": true,
            "Errors": [],
            "RunDuration": "22.512278967s",
            "Namespace": "kuberhealthy",
            "LastRun": "2020-04-06T23:20:31.7176964Z",
            "AuthoritativePod": "kuberhealthy-67bf8c4686-mbl2j",
            "uuid": "9abd3ec0-b82f-44f0-b8a7-fa6709f759cd"
        },
        "kuberhealthy/deployment": {
            "OK": true,
            "Errors": [],
            "RunDuration": "29.142295647s",
            "Namespace": "kuberhealthy",
            "LastRun": "2020-04-06T23:20:31.7176964Z",
            "AuthoritativePod": "kuberhealthy-67bf8c4686-mbl2j",
            "uuid": "5f0d2765-60c9-47e8-b2c9-8bc6e61727b2"
        },
        "kuberhealthy/dns-status-internal": {
            "OK": true,
            "Errors": [],
            "RunDuration": "2.43940936s",
            "Namespace": "kuberhealthy",
            "LastRun": "2020-04-06T23:20:44.6294547Z",
            "AuthoritativePod": "kuberhealthy-67bf8c4686-mbl2j",
            "uuid": "c85f95cb-87e2-4ff5-b513-e02b3d25973a"
        }
    },
    "CurrentMaster": "kuberhealthy-7cf79bdc86-m78qr"
}
```

这个 JSON 页面展示了集群中正在运行的所有 Kuberhealthy 检查。如果你的 Kuberhealthy 检查分布在不同 namespace，可以在状态页 URL 后加上 `GET` 变量 `namespace` 参数来过滤：`?namespace=kuberhealthy,kube-system`。

## 编写你自己的检查

Kuberhealthy 的设计目标是可扩展：任何人都能编写自定义检查容器来检查任何东西。这些检查可以用任何语言编写，只要打包进容器即可。这让 Kuberhealthy 成为创建自定义合成检查的优秀平台！

编写自己的检查是验证客户端库、模拟真实用户工作流、并为你的服务或系统可用性建立高度信心的好办法。

关于编写自定义检查的更多内容以及简单示例，请查看[自定义检查创建](https://github.com/Comcast/kuberhealthy/blob/master/docs/EXTERNAL_CHECK_CREATION.md)文档。

## Prometheus 集成细节

启用 Prometheus（非 operator）时，Kuberhealthy 服务会被加上以下 annotation：

```
prometheus.io/path: /metrics
prometheus.io/port: "80"
prometheus.io/scrape: "true"
```

在你的 Prometheus 配置里，加入下面这个示例 `scrape_config`，它会依据新增的 prometheus annotation 抓取 Kuberhealthy 服务：

```
- job_name: 'kuberhealthy'
  scrape_interval: 1m
  honor_labels: true
  metrics_path: /metrics
  kubernetes_sd_configs:
  - role: service
    namespaces:
      names:
        - kuberhealthy
  relabel_configs:
    - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_scrape]
      action: keep
      regex: true
```

你也可以用下面这个示例 job 直接指定要抓取的目标端点：

```
- job_name: kuberhealthy
  scrape_interval: 1m
  honor_labels: true
  metrics_path: /metrics
  static_configs:
    - targets:
      - kuberhealthy.kuberhealthy.svc.cluster.local:80
```

应用合适的 Prometheus 配置后，你应该能看到以下 Kuberhealthy 指标：

- `kuberhealthy_check`
- `kuberhealthy_check_duration_seconds`
- `kuberhealthy_cluster_states`
- `kuberhealthy_running`

## 创建关键绩效指标

利用这些 Kuberhealthy 指标，我们团队得以按下面的定义、计算方式与 PromQL 查询来采集 KPI。

*可用性（Availability）*

我们把可用性定义为「K8s 集群控制面处于运行状态并按预期工作」。它的衡量方式是：我们能否在设定时间段内创建一个 Deployment、完成一次滚动更新、再把它删除。

我们通过统计 Kuberhealthy 的 [deployment 检查](https://github.com/Comcast/kuberhealthy/tree/master/cmd/deployment-check)的成功与失败次数来计算它。

- Availability = Uptime / (Uptime \* Downtime)
- Uptime = Deployment 检查通过次数 \* 检查运行间隔
- Downtime = Deployment 检查失败次数 \* 检查运行间隔
- 检查运行间隔 = 检查跑得多频繁（在你的 KuberhealthyCheck Spec 里设置的 `runInterval`）
- PromQL 查询（过去 30 天的可用率百分比）：

  ```
  1 - (sum(count_over_time(kuberhealthy_check{check="kuberhealthy/deployment", status="0"}[30d])) OR vector(0)) / sum(count_over_time(kuberhealthy_check{check="kuberhealthy/deployment", status="1"}[30d]))
  ```

> 💡 **译注**：这里选 deployment 检查而不是探 `/healthz`，是因为单点探活只能证明 apiserver 的某个端点还在，而「创建 Deployment → 滚动更新 → 经 Service 访问 → 删除」这条链路同时压到了 apiserver 的写入、controller-manager 的调度、kubelet 的拉镜像、以及 kube-proxy 的 Service 转发。代价也很明显：检查本身会在集群里制造真实负载，所以 `runInterval` 不能设得太密——否则你测到的可用性其实是检查自己压出来的。

*利用率（Utilization）*

我们把利用率定义为用户对产品（k8s）及其资源（Pod、Service 等）的采用程度。它的衡量方式是：我们的客户使用了多少节点、Deployment、StatefulSet、PersistentVolume、Service、Pod 与 Job。

我们通过统计节点、Deployment、StatefulSet、PersistentVolume、Service、Pod 与 Job 的总数来计算它。

*时延（Duration / Latency）*

我们把时延定义为控制面的吞吐能力与吞吐利用情况。我们通过抓取一次 Kuberhealthy [deployment 检查](https://github.com/Comcast/kuberhealthy/tree/master/cmd/deployment-check)运行的平均耗时来计算它。

- PromQL 查询（Deployment 检查的平均运行时长）：

  ```
  avg(kuberhealthy_check_duration_seconds{check="kuberhealthy/deployment"})
  ```

*错误 / 告警（Errors / Alerts）*

我们把错误定义为所有与 k8s 集群及 Kuberhealthy 相关的告警。每当我们的某个 Kuberhealthy 检查失败，我们都会收到这次失败的告警。

## 谢谢！

再次感谢社区里每一位的贡献与帮助！我们很期待看到你会构建出什么。一如既往，如果你发现问题、有特性需求，或者需要提交 pull request，请在 GitHub 项目上[提 issue](https://github.com/Comcast/kuberhealthy/issues)。

---

## 总结

- **Kuberhealthy 的模型值得单独记住**：检查本身是 CRD，每次执行产出一个短命的 checker Pod，结果由常驻的控制 Pod 汇总成 JSON 状态页与 `/metrics`。所以「加一个检查」等于「加一个 CRD + 一个镜像」，不需要改 Kuberhealthy 本身。
- **它测的是端到端能力，不是组件存活**：deployment 检查覆盖创建、滚动更新、Service 可达、删除四个环节，任何一环坏掉都会让可用性下降。这比只探 `/healthz` 更接近用户真实体验，代价是每次检查都要在集群里起真实负载。
- **采集侧有两条路**：用 Prometheus Operator 就让 ServiceMonitor 干活，不用就依赖 `prometheus.io/*` annotation 加 relabel；两条路的最终产物都是那四个 `kuberhealthy_*` 指标。
- **四类 KPI 的映射关系**：可用性 ← `kuberhealthy_check`（status 0/1 计数）、时延 ← `kuberhealthy_check_duration_seconds`、利用率 ← 各类资源的数量、错误 ← 检查失败触发的告警。只有前两类真正来自 Kuberhealthy，后两类要靠额外的资源计数指标补齐。
- **两处算式要先核对再上线**：可用性分母原文写成了乘号（应为加号），PromQL 的分母用的是成功次数（应为成功加失败）；虽然后者会让数字偏保守、不至于虚报，但拿去做 SLA 报表会失真。另外 `check-reaper` 的「最多 5 个遗留 Pod」是硬编码上限，检查频率高或并发多时要确认它是否仍然合适。
- 一句话：Kuberhealthy 把「合成监控」做成了 Kubernetes 原生的一等公民——用 CRD 声明检查、用 Pod 执行检查、用 Prometheus 消费结果。
