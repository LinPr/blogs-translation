# Prometheus 权威指南第三部分 —— Prometheus Operator

> 原文标题：Prometheus definitive guide part III – Prometheus operator
> 原文链接：https://www.cncf.io/blog/2021/10/25/prometheus-definitive-guide-part-iii-prometheus-operator/
> 发布日期：2021-10-25
> 原文作者：Ninad Desai

---

## 核心要点

- Operator = CRD + CR + 自定义控制器：控制器持续比对期望状态与集群实际状态，差多少补多少。
- 三条安装路径里，`helm install prometheus prometheus-community/kube-prometheus-stack` 一步即可装好 Prometheus Operator、Prometheus、Alertmanager、Grafana、node-exporter；手工逐个组件写 YAML 最费时且难在多个环境复现。
- ServiceMonitor 会被 operator 翻译成 `scrape_config` 里的一个 job，job 名形如 `default/prometheus-prometheus-oper-prometheus/0`；用 `kubernetes_sd_configs` 的 `role: endpoints` 发现目标。
- 是否有 Service 决定用哪种 Monitor：Pod 已被 Service 暴露就用 ServiceMonitor，否则用 PodMonitor。
- Alertmanager 由 operator 以 StatefulSet 形式创建，配置文件是 `alertmanager.yaml`，靠 `route` 路由、`receiver` 兜底投递、`inhibit_rules` 抑制同因告警。
- Grafana 默认账号 `admin` / `prom-operator`，自带仪表盘来自 `kubernetes-mixin` 项目。

## 导读

这是「Prometheus 权威指南」系列的第三篇，前两篇讲 Prometheus 的架构与 PromQL，这一篇解决最实际的问题：怎么在 Kubernetes 上把 Prometheus 装起来并管住。作者先补了 Operator 的三个前置概念（CRD、CR、自定义控制器），再对比三种安装方式，然后顺着一张 ServiceMonitor 一路追到 pod 里的 `prometheus.env.yaml`，用实测命令证明「你写的 CR 最终变成了哪个 job」。最后落到告警（Alertmanager）和可视化（Grafana）两端。读完你不但会装，还能自己判断「这个 target 到底是谁加进配置的」。

---

在上一篇文章中，我们讨论了监控基础，包括 [Prometheus、指标及其最常见的使用场景](https://www.infracloud.io/blogs/prometheus-architecture-metrics-use-cases/)，以及[如何用 PromQL 查询 Prometheus 数据](https://www.infracloud.io/blogs/promql-prometheus-guide/)。如果你刚开始接触 Prometheus，我强烈建议先读「Prometheus 权威指南」系列的前两部分。本文将聚焦于如何借助 Prometheus Operator 和 Helm，以一种简单的方式在 Kubernetes 集群上安装并管理 Prometheus。我们开始吧！

## 什么是 Operator？

在直接进入用 Prometheus Operator 安装 Prometheus 之前，我们先理解几个理解 Prometheus Operator 所必需的关键概念。

**Custom Resource Definition（CRD）**是一种定义你自己的资源类型的方式，就像 Deployment、StatefulSet 那样。CRD 定义了自定义类型的结构与校验规则。

**Custom Resource（CR）**是按照某个 Custom Resource Definition（CRD）的结构创建出来的资源实例。

**自定义控制器（Custom Controller）**负责确保我们的 Kubernetes 集群或应用的实际状态，始终与我们期望的状态一致。

所以，**Operator** 就是我们在集群里部署的一组 Kubernetes 自定义控制器。它们监听自己所拥有的自定义资源（即我们用 CRD 创建的那些）上的变更，并执行创建、修改、删除 Kubernetes 资源等动作。

*你可以在 [Custom Resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 文档页读到更多内容。*

## Kubernetes Operator 有哪些使用场景？

一个 Kubernetes operator 可以：

- 为在 Kubernetes 上部署数据库这类有状态服务提供很好的方式
- 处理应用代码的升级
- 依据性能指标对资源做水平伸缩
- 按需备份与恢复应用状态或数据库
- 把监控、存储、vault 类方案部署到 Kubernetes

## 什么是 Prometheus Operator？

简单来说，[Prometheus Operator](https://prometheus-operator.dev/) 是一种完全自动化的方式，用来部署（就像任何标准的 Kubernetes Deployment 对象一样）Prometheus server、Alertmanager 以及所有相关的 Secret、ConfigMap 等；它能帮助你[搭建 Prometheus 监控](https://www.infracloud.io/observability-consulting/)生态，并在几分钟内实例化 Kubernetes 集群监控。

部署之后，Prometheus Operator 提供以下能力：

**自动化：** 轻松为你的某个 Kubernetes namespace、某个特定应用或某个团队启动一个 Prometheus 实例。

**服务发现：** 用熟悉的 Kubernetes 标签查询自动发现要监控的目标；无需学习 Prometheus 专有的配置语言。

**易配置：** 从一个 Kubernetes 资源里管理 Prometheus 关键资源的配置，例如版本、持久化、保留策略与副本数。

下图是这套机制的层次结构：你只写上面几层 CR，operator 负责把它们翻译成最底下 Prometheus 真正读取的配置：

{{< figure src="/images/posts/cncf/159-prometheus-definitive-guide-part-iii-prometheus-operator/01-operator-layers.svg" caption="ServiceMonitor / PodMonitor / PrometheusRule 是声明层，Prometheus Operator 是翻译层，prometheus.env.yaml 是 Prometheus 进程最终读取的那份配置。" >}}

## 安装 Prometheus 技术栈的几种方式

在 Kubernetes 中搭建 Prometheus 监控栈有三种不同方式。

### 1. 全部自己动手创建

如果你完全熟悉 Prometheus 各组件及其每一项前置条件，那么你可以按依赖顺序，手动为每个组件（Prometheus、Alertmanager、Grafana，以及 Prometheus 技术栈用到的所有 Secret 和 ConfigMap）部署 YAML spec 文件。

这种方式相当耗时，部署和管理 Prometheus 生态需要投入很多精力。而且为了能在其他环境复现，你还得编写一份很详尽的文档。

### 2. 使用 Prometheus Operator

我们在概念上已经看到了 Prometheus Operator 如何凭一己之力管理所有 Prometheus 组件的生命周期，从而让生活更轻松。

我们可以[在这里找到 Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator)，用它来在你的 Kubernetes 集群内部署 Prometheus。

### 3. 用 Helm chart 部署 operator

这种方式是最高效、也更好的选择：使用 Prometheus 社区维护的 Helm chart 来部署 Prometheus Operator。简而言之，Helm 会完成 Prometheus Operator 的初始安装，并创建 `Prometheus`、`Alertmanager` 等自定义资源；随后由 Prometheus Operator 管理这些自定义资源的整个生命周期。安装非常简单直接，只需执行以下步骤：

```
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts

helm repo update

helm install prometheus prometheus-community/kube-prometheus-stack
```

这个 kube-prometheus-stack chart 会安装以下组件：

- Prometheus Operator
- Prometheus 与 Alertmanager（创建 `Prometheus`、`Alertmanager` 及相关 CR）
- Grafana
- node-exporter，以及其他几个 exporter

它们之间已预先配置好协同关系，并为你搭好基础的集群监控，同时也便于你调整和添加自己的定制。

上述命令的执行会很快完成，但要让所有组件真正跑起来还需要几分钟。

你可以运行 `helm get manifest prometheus | kubectl get -f -` 命令，查看创建出来的所有对象，如下所示：

你应该能看到 Prometheus 技术栈的 Deployment、StatefulSet 等各类资源被创建出来，如上所示。

## Prometheus 如何找到要监控和抓取的所有目标？

要让 Prometheus 知道自己需要监控什么，我们需要传入一个 YAML 配置文件，通常名为 `prometheus.yaml`；Prometheus 会参照它开始监控。每个待监控的目标端点都定义在 prometheus.yaml 的 `scrape_configs` 段落下。Prometheus 发布 tar 包中自带的一个典型示例配置如下：

```yaml
# my global config
global:
  scrape_interval:     15s # Set the scrape interval to every 15 seconds. Default is every 1 minute.
  evaluation_interval: 15s # Evaluate rules every 15 seconds. The default is every 1 minute.
  # scrape_timeout is set to the global default (10s).

# Alertmanager configuration
alerting:
  alertmanagers:
  - static_configs:
    - targets:
       - localhost:9093

# Load rules once and periodically evaluate them according to the global 'evaluation_interval'.
rule_files:
  - '/etc/prometheus/alert.rules'
    
  # - "first_rules.yml"
  # - "second_rules.yml"

# A scrape configuration containing exactly one endpoint to scrape:
# Here it's Prometheus itself.
scrape_configs:
  # The job name is added as a label `job=<job_name>` to any timeseries scraped from this config.
  - job_name: 'prometheus'

    # metrics_path defaults to '/metrics'
    # scheme defaults to 'http'.

    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'node_exporter'
    scrape_interval: 5s
    static_configs:
      - targets: ['localhost:9100']
```

那么，我们深入看看 prometheus.yaml 文件中的几个主要关键术语。

有两种方式可以指定**要被 Prometheus 抓取**的目标端点集合：

- 使用 `scrape_config`
- 使用 ServiceMonitor（Prometheus Operator 特有）

### scrape\_config vs ServiceMonitor：什么时候用哪个？

**scrape\_config** 指定了一组目标以及描述如何抓取它们的配置参数。在这种方式下，每个目标都需要定义一个抓取配置块，就像上面的示例 prometheus.yaml 那样。

**ServiceMonitor** 让我们以一种更简单、更 Kubernetes 原生的方式，在 `scrape_config` 里创建 job 条目。在内部，Prometheus Operator 会把每个 ServiceMonitor 资源里的配置翻译到 prometheus.yaml 的 `scrape_config` 段落。kube-prometheus-stack 创建的 `Prometheus` 资源带有一个选择器，意思是「对所有带有 `release: prometheus` 标签的 ServiceMonitor 生效」（见[配置](https://github.com/prometheus-community/helm-charts/blob/2a0d552bab9f9686008fbcdb9ad63c6382485f98/charts/kube-prometheus-stack/values.yaml#L2078-L2099)）。看下图了解它如何工作：

图片来源：[CoreOS](https://www.openshift.com/blog)

我们以 Prometheus 服务本身为例，验证一下 ServiceMonitor 是否会自动在 Prometheus 配置文件里创建一条 scrape\_config 条目。

```
kubectl get services prometheus-prometheus-oper-prometheus -o wide --show-labels 
NAME                                    TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)    AGE   SELECTOR                                                          LABELS
prometheus-prometheus-oper-prometheus   ClusterIP   10.105.67.172   <none>        9090/TCP   12d   app=prometheus,prometheus=prometheus-oper-prometheus   app=prometheus-operator-prometheus,release=prometheus,self-monitor=true
```

我们来看看 Prometheus 服务的对应 ServiceMonitor 是否就位。

```
kubectl get servicemonitors.monitoring.coreos.com -l app=prometheus-operator-prometheus
NAME                                    AGE
prometheus-prometheus-oper-prometheus   12d
```

这证实了 Prometheus 服务自身的 ServiceMonitor 是存在的。现在我们来看看这个 ServiceMonitor「prometheus-prometheus-oper-prometheus」是否已在 Prometheus 配置 YAML 文件中添加了 job。

要检查这一点，我们首先需要进入 Prometheus Operator 创建的 Prometheus Pod。

```
kubectl exec -it prometheus-prometheus-prometheus-oper-prometheus-0 -- /bin/sh
/prometheus $
```

进入 Pod 后，我们来看看现在 Prometheus 在 Pod 内使用的配置文件名是什么。

```
/prometheus $ ps

PID   USER     TIME  COMMAND
1     1000      4h58 /bin/prometheus … --config.file=/etc/prometheus/config_out/prometheus.env.yaml
59    1000      0:00 /bin/sh
```

我们在上面可以看到，名为 prometheus.env.yaml 的配置文件是由 operator 创建、并由 Prometheus server 用来确定要监控和抓取的目标端点的。最后，我们来查一下这个配置文件里是否由 ServiceMonitor 加上了 Prometheus 服务自身的 job：

```
/prometheus $ cat /etc/prometheus/config_out/prometheus.env.yaml | grep -i -A 10 "job_name: default/prometheus-prometheus-oper-prometheus/0"
```

```
- job_name: default/prometheus-prometheus-oper-prometheus/0
  honor_labels: false
  kubernetes_sd_configs:
  - role: endpoints
    namespaces:
      names:
      - default
  metrics_path: /metrics
```

我们看到了 Prometheus 服务的 job。所以这说明 ServiceMonitor 会自动为待监控、待抓取的 Kubernetes 服务创建 job。

还有一种方式可以直接在 Prometheus Web UI 的 **Status** -> **Configuration** 里查看 scrape\_config，如下图所示：

除了 ServiceMonitor，还有另一种抓取 Kubernetes Pod 的方式叫 PodMonitor。它同样是由 Prometheus Operator 处理的自定义资源。

## 什么是 PodMonitor，什么时候需要它？

PodMonitor 以声明式方式指定如何直接监控一组 Pod。

#### PodMonitor vs ServiceMonitor

有人可能会想：既然已经有 ServiceMonitor 了，为什么还需要做同样事情的 PodMonitor？

在我看来，如果你已经为 Pod 有了一个 Service，那么 ServiceMonitor 是合适的；而如果在某些场景下你没有 Service，那么 PodMonitor 就是正确选择。

下图把这条分界线画出来：

{{< figure src="/images/posts/cncf/159-prometheus-definitive-guide-part-iii-prometheus-operator/02-servicemonitor-vs-podmonitor.svg" caption="ServiceMonitor 通过 Service 的 Endpoints 找到目标，PodMonitor 直接按 Pod 标签选择；两者的产物都是 operator 渲染进配置的一个 job。" >}}

### 发现要抓取的目标

要抓取目标端点，Prometheus 首先必须知道哪些是目标、以及如何监控它们。所以在 Prometheus 配置中，主要有两种方式定义**要监控的**目标端点。

#### 使用 static\_config 机制

如果你要监控的 Kubernetes service/endpoint 数量很少且固定，那么可以在 prometheus.yml 文件里用 static\_config 定义这些静态端点。

看看[这个示例](https://github.com/prometheus/prometheus/blob/release-2.29/documentation/examples/prometheus.yml)，它展示了如何配置 Prometheus，使其默认使用 static\_configs 监控 Prometheus 自身。

这对于简单场景没问题，但实践中，随着机器的增删，你得不断手动维护 prometheus.yml，这会变得很烦人——尤其当你处在 Kubernetes 这种动态环境中，应用服务的新实例可能每分钟都在被拉起来。

#### 使用 service\_discovery 机制

Prometheus 支持多种服务发现机制，如 DNS、Kubernetes、AWS、Consul、自定义机制等。这些机制动态地发现要监控和抓取的目标端点。就 Kubernetes 而言，它使用 Kubernetes API 发现要监控和抓取的目标端点列表。

看看[这个示例](https://github.com/prometheus/prometheus/blob/release-2.29/documentation/examples/prometheus-kubernetes.yml)，它展示了如何为 Kubernetes 配置 Prometheus。

Prometheus Operator 会基于 [ServiceMonitor](https://prometheus-operator.dev/docs/operator/api/#servicemonitor) 和 [PodMonitor](https://prometheus-operator.dev/docs/operator/api/#podmonitor) 资源来完成上述配置。

### Prometheus 中的规则

Prometheus 支持两类可按固定间隔配置并求值的规则，主要是：

- Recording rules
- Alerting rules

你可以创建一个包含规则语句的 YAML 文件，并通过 [Prometheus 配置](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)中的 rule\_files 字段把它加载进 Prometheus。

使用 Prometheus Operator 时，这些规则可以借助 [PrometheusRule](https://prometheus-operator.dev/docs/operator/api/#prometheusrule) 资源来创建。

#### Recording rules

Recording rules 允许你预先计算那些被频繁使用、且内部需要相对较多步骤才能得出结果的 PromQL 表达式。下次执行同一条 PromQL 查询时，结果会直接从预计算的结果中获取。这比反复重新执行同一条查询更快。

例如：

```
groups:
  - name: example
    rules:
    - record: job:http_inprogress_requests:sum
      expr: sum by (job) (http_inprogress_requests)
```

#### Alerting rules

Alerting rules 允许你基于 PromQL 定义告警条件，并把触发中的告警通知发送给外部接收方。只要告警表达式在任意时刻求值为 True，它就会发送告警。

例如：

```
groups:
- name: example
  rules:
  - alert: HighRequestLatency
    expr: job:request_latency_seconds:mean5m{job="myjob"} > 0.5
    for: 10m
    labels:
      severity: page
    annotations:
      summary: High request latency
```

## 告警与可视化

Credit: [Prometheus introduction](https://www.youtube.com/watch?v=9GMWvFcQjYI&t=314s)

一旦配置好 Alerting rules，我们就希望把告警发送给外部接收方。我们需要有人来补充告警摘要、做控制，有时还要对接收方收到的通知数量做静默。这正是 Alertmanager 登场的地方。

### Alertmanager 解析

如上图所示，Alertmanager 会周期性从 Prometheus server 接收告警状态信息，然后负责分组、去重，并把通知发送到指定的接收方，例如 email、PagerDuty 等。

那么在 Kubernetes 集群里，该在哪里、如何定义或搭建 Alertmanager？不用担心，我们之前借 Helm chart 部署的 Prometheus Operator 已经以一个 StatefulSet 的形式创建了 Alertmanager，你可以看到：

```
kubectl get statefulsets.apps 

NAME                                                    READY      AGE
alertmanager-prometheus-prometheus-oper-alertmanager    1/1         8d
```

这个 Alertmanager StatefulSet 内部使用一个名为 alertmanager.yaml 的配置文件，如下所示（在 alertmanager Pod 内）：

```
/bin/alertmanager --config.file=/etc/alertmanager/config/alertmanager.yaml
```

在这个 alertmanager.yaml 文件里（如下所示），定义了 route、receiver 等关键内容。

这里，

**route：** 它是一个代码块，定义告警接下来会被路由到哪里。

**receiver：** Receiver 是告警最终被发送或通知到的对象。它可以是一个 webhook、一个邮箱地址，或者像 PagerDuty 这样的工具。

**inhibit\_rules：** inhibit rules 段落允许在「已有一条同因告警正在触发」的前提下，把另一组告警静默掉。例如，通常如果某个应用服务宕机，那么 warning 级别的通知会被静默，因为该服务已经进入 critical 状态了。

你可以看看下面这份示例 Alertmanager 配置文件。

```yaml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'web.hook'
receivers:
- name: 'web.hook'
  webhook_configs:
  - url: 'http://127.0.0.1:5001/'
inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'dev', 'instance']
```

### 用 Grafana 做指标可视化

好了，前面这些解析已经够了，我们直接去访问 Grafana——这是一个标准工具，可以帮助你把用 Prometheus 采集到的所有指标可视化出来。

我们的 kube-prometheus-stack Helm chart 已经帮我们部署好了 Grafana。现在，要访问 Grafana 仪表盘，我们首先需要找到 Grafana 的 service。

```
kubectl get services 

NAME                               TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)                      

prometheus-grafana                ClusterIP    10.104.143.147    <none>       80/TCP
```

我们把这个 service 做端口转发，以便访问 Grafana Web 界面。

```
kubectl port-forward svc/prometheus-grafana 3000:80

Forwarding from 127.0.0.1:3000 -> 3000
Forwarding from [::1]:3000 -> 3000
```

然后在浏览器里访问 `<http://localhost:3000>`。

如果你能看到下面这个 Grafana 仪表盘，恭喜你！！！

输入默认的*用户名：admin* 和*密码：prom-operator*（你可以在[这个 prometheus-operator Github 仓库](https://github.com/helm/charts/tree/master/stable/prometheus-operator)里找到它们）来访问 Grafana。

填入这些凭据后，你就能像下面这样登录 Grafana 了：

点击 **Dashboard** -> **Manage**，你就能看到 kube-prometheus-stack 提供的、关于我们 Kubernetes 集群的所有仪表盘：

然后你可以浏览其中任意一个仪表盘。例如下面这个「Kubernetes/Compute Resources/Pod」仪表盘：

这些标准仪表盘基本上都生成自 [kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 项目。

## 小结

在结束本文之前，我们快速回顾一下。我们讨论了 Prometheus Operator 是什么，以及如何借助 Prometheus Operator 与 Helm chart 轻松配置 Prometheus。我们还探究了 Prometheus 如何发现要监控的资源、需要配置 Prometheus 的哪些组件以及它们如何工作。此外，我们也看了如何设置告警以及如何把它们可视化。

希望这篇文章对你有用且有趣。想读更多类似文章，欢迎订阅我们的每周通讯。我很想听听你对本文的看法，欢迎在 [Twitter](https://www.twitter.com/infracloudio) 或 [LinkedIn](https://www.linkedin.com/company/infracloudio) 上聊聊 :)。

### 参考资料与延伸阅读：

- [Prometheus 官方文档](https://prometheus.io/)
- [Setup Prometheus Monitoring on Kubernetes using Helm and Prometheus Operator](https://www.youtube.com/watch?v=QoDqxm7ybLc&t=284s&ab_channel=TechWorldwithNana)
- [Prometheus-operator Github](https://github.com/prometheus-operator/prometheus-operator)

> 💡 **译注**：为什么 ServiceMonitor 比直接写 `scrape_config` 更值得用？关键不在语法更短，而在「谁拥有这段配置」。手写 `scrape_config` 时，配置文件的唯一所有者是运维，任何团队想加一个抓取目标都得改同一份文件；换成 ServiceMonitor 后，抓取配置被拆成一群带标签的独立对象，谁的应用谁自己声明，Operator 只负责按标签聚合。这也是为什么 operator 生成的 job 名会带 `default/<service-monitor 名>/0` 这种前缀——它是从 CR 的身份推导出来的，能直接回溯到「这条 job 是哪个对象加进来的」。
>
> 另一个容易忽略的点：`prometheus.env.yaml` 在 `config_out/` 目录下，而 `--config.file` 指向它而不是仓库里那份。这意味着你在 Pod 里手改配置毫无意义，下一次 reconcile 就会覆盖；要改配置只能改 CR。

---

## 总结

- **Operator 的本质是控制循环，不是安装器**。它持续比对期望状态与实况，所以你改 CR 之后配置会自愈；反过来，直接改 Pod 里的文件一定会被覆盖回去。
- **安装路径的取舍**：手工 YAML 可控但难复现；直接装 Operator 省了编排但还要自己写 Prometheus/Alertmanager CR；`kube-prometheus-stack` 一步到位，代价是引入的组件多、默认值需要按环境调。
- **排查「这个 target 从哪来」的正确顺序**：Prometheus UI 的 Status → Configuration 看生效配置 → 反查 job 名前缀对应的 ServiceMonitor/PodMonitor → 确认该对象的标签是否命中 `Prometheus` CR 的 selector（默认 `release: prometheus`）。
- **ServiceMonitor vs PodMonitor 只看一件事**：Pod 前面有没有 Service。有 Service 走 Endpoints 发现，没有就按 Pod 标签直接选。
- **踩坑点**：Alertmanager 的 `inhibit_rules` 需要 `equal` 字段里的标签在源告警与目标告警上同时存在且相等，否则抑制不会生效——文中示例用的 `dev` 标签在多数环境中并不存在，照抄会静默失败。
- **版本提示**：文中的命令与输出基于 2021 年的 kube-prometheus-stack 与 Prometheus 2.29 时代。Grafana 默认账号 `admin` / `prom-operator` 是该 chart 的默认值，生产环境必须替换；不同 chart 版本对默认密码的存放方式可能不同（可能由 chart 生成的 Secret 提供），升级前以实际 values 为准。

一句话概括：Prometheus Operator 把「改配置」变成了「声明资源」，你能省下的不只是 YAML，还有配置漂移带来的排查成本。
