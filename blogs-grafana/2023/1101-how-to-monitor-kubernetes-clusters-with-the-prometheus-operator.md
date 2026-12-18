# 如何用 Prometheus Operator 监控 Kubernetes 集群

> 原文标题：How to monitor Kubernetes clusters with the Prometheus Operator
> 原文链接：https://grafana.com/blog/how-to-monitor-kubernetes-clusters-with-the-prometheus-operator/
> 发布日期：2023-01-20

---

## 核心要点

- Prometheus Operator 把 Prometheus 的部署、配置与 RBAC 抽象成 CRD，用一条 `bundle.yaml` 就能在本集群里装好 8 个 CRD 与对应的控制器。
- 若 `bundle.yaml` 报出 `metadata.annotations: Too long` 错误，改用 `--force-conflicts=true --server-side=true` 重新 apply，其中 `--force-conflicts` 必须与 `--server-side` 搭配使用。
- 一个 15 行的 `Prometheus` CR 就能拉起实例，`serviceMonitorSelector: {}` 表示匹配全部 ServiceMonitor，否则用 `matchLabels` 精确选择。
- ServiceMonitor 决定「抓谁、怎么抓」：`selector.matchLabels` 选 Service，`endpoints` 里的 `interval` 与 `path` 决定频率和端点，示例配置为每 30 秒抓一次 `/metrics`。
- Grafana 侧要用 NodePort 或 LoadBalancer 暴露 Prometheus，容器里的 `http://localhost:9090` 对 Grafana 不可达，这是搭建过程中最常见的一处踩坑。

## 导读

这是一篇完整的动手教程：从 Kubernetes operator 与 controller 的区别讲起，然后一步一步装 Prometheus Operator、配 RBAC、拉起 Prometheus 实例、用 ServiceMonitor 指定抓取目标，最后在集群里跑起 Grafana 并画出第一个面板。它值得收藏的地方在于把几处容易卡住的细节都写明了——CRD 注解超长、ServiceMonitor 的选择器语义、Grafana 数据源地址不能写 localhost。照着做完，你会得到一个能持续采集集群指标的基线环境。

---

Kubernetes 已成为 DevOps 工程师在一台或多台服务器上部署、管理容器化应用的首选工具。这些计算节点也被称为集群，它们的性能对应用能否成功至关重要。

如果 Kubernetes 集群没有以最优状态运行，应用的可用性与性能就会受影响，导致用户不满，甚至造成收入损失。幸运的是，Kubernetes 生态里有不少工具能帮你有效监控集群，其中就包括 Prometheus。

本指南中，你会了解使用 Kubernetes operator 的好处，也会学会如何部署并使用 Prometheus Operator 来配置和管理集群里的 Prometheus 实例。最后，你还会看到如何在 Kubernetes 集群里部署 Grafana，用来分析与可视化集群的健康状况。

## 为什么用 Prometheus 监控 Kubernetes 集群？

[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 是一个开源工具，为云原生环境提供监控与告警能力。它从这些环境中采集指标数据并以时序数据形式存储，把带时间戳的信息记录在内存或本地磁盘中。

你可以借助 [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator) 这类 Kubernetes operator 在集群上安装并配置 Prometheus。

## 什么是 Kubernetes operator？

Kubernetes operator 是软件扩展，它扩展了 Kubernetes API 的功能，用于配置和管理其他 Kubernetes 应用。它们利用[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)来管理这些应用及其组件。

### Kubernetes controller

在 Kubernetes 中存在称为 controller 的控制循环，它们监控集群状态，确保其与期望状态相近或一致。例如，你想部署一个新的容器化应用时，会用 [kubectl 客户端](https://kubernetes.io/docs/tasks/tools/)或 Kubernetes dashboard 在集群中创建一个带必要细节的 deployment 对象。Kubernetes controller 收到这个新对象的信息后，执行所需动作，把应用部署到集群。同样地，当你编辑该对象时，controller 也会收到更新并执行必要动作。

### Kubernetes operator

Kubernetes operator 以略微不同的方式使用这套 controller 模式。它们是应用专属的——不同应用可以有自己的 operator（可在 [OperatorHub.io](https://operatorhub.io/) 上找到）。Operator 监控集群中的应用，执行所需任务，确保应用以你在自定义资源定义（CRD）中配置的期望状态运行。

如果不用 Prometheus Operator 或 Prometheus Helm chart，而是手工部署 Prometheus 实例，过程会既繁琐又耗时。你需要自行配置 ConfigMap、Secret、Deployment、Service 等 Kubernetes 对象，而 Prometheus Operator 会替你把这些抽象掉。此外，Prometheus Operator 还能帮你做到资源的动态更新，例如以零停机方式更新 Prometheus 规则。

下图示意这套控制链路：你只声明 CRD，Operator 负责把声明翻译成真正在跑的 Prometheus。

![Prometheus Operator 的控制链路：CRD 声明期望状态，Operator 监听变更并调谐，最终生成 Prometheus Pod 的抓取配置；Grafana 只与 Prometheus 的查询接口交互。](/images/posts/grafana/1101-how-to-monitor-kubernetes-clusters-with-the-prometheus-operator/01-operator-arch.svg)

## 使用 Kubernetes operator 的好处

Operator 为 Kubernetes 生态带来了多重好处。

### 1. 打包、部署与管理应用

Kubernetes operator 让应用的部署与管理更顺畅。例如，安装流程与维护步骤复杂的云原生应用可以更容易处理，因为你可以创建自定义资源来把复杂的安装流程自动化、简单化。Operator 也改善了对数据库这类有状态应用的管理，备份与配置因此更容易。借助 operator，你可以把这些复杂流程以及更多流程自动化。

### 2. 用 kubectl 执行基础操作

由于 Kubernetes operator 扩展了 Kubernetes API server 的功能，它们也允许你用 kubectl 客户端对自定义资源执行 GET、LIST 等基础命令，从而用你在终端里已经熟悉的命令管理自定义资源。

### 3. 便于资源监控

因为 Kubernetes operator 基于 CRD 对应用执行自定义任务，它们会持续监控应用与集群，检查是否有任何异常。如果应用状态出现偏差，例如没有处于期望状态，operator 会自动纠正。这就省去了集群管理员自行发现并修复问题的工作。

## 如何在 Kubernetes 中部署并配置 Prometheus Operator

如前所述，Prometheus 很适合监控 Kubernetes 集群中的应用与资源。下面我们演示如何用 Prometheus Operator 在集群中部署并配置 Prometheus 实例。

> ### 前置条件
>
> 本指南需要以下条件：
>
> 1. 一个运行中的 Kubernetes 集群。你可以用 [minikube](https://minikube.sigs.k8s.io/)（支持 Linux、Mac 和 Windows）在本机搭一个本地集群。
> 2. 本机已安装 [kubectl 客户端](https://kubernetes.io/docs/tasks/tools/)。

## 部署 Prometheus Operator

你将在集群中部署 Prometheus Operator，然后为它配置所需的权限，使其能够抓取集群中的目标。

通过应用 Prometheus Operator GitHub 仓库中的 `bundle.yaml` 文件即可完成部署：

```
kubectl apply -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/bundle.yaml
```

如果你遇到错误 `The CustomResourceDefinition "prometheuses.monitoring.coreos.com" is invalid: metadata.annotations: Too long: must have at most 262144 bytes`，那请运行下面的命令：

```
kubectl apply -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/bundle.yaml --force-conflicts=true --server-side=true
```

这条命令让你在集群中安装 operator 时，即使遇到冲突也不会被 Kubernetes 修改部署而中断。在这个场景里，集群抱怨的是 metadata 注解过长、超出了 Kubernetes 的限制，而 `--force-conflicts=true` 让安装得以继续，不会被该告警拦住。另外要注意，`--force-conflicts` 只能与 `--server-side` 一起用。关于 `--server-side` 和 `--force-conflicts` 的更多信息，见[这里](https://kubernetes.io/docs/reference/using-api/server-side-apply/)。

执行命令后，你应该会看到类似下面的输出：

```
customresourcedefinition.apiextensions.k8s.io/alertmanagerconfigs.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/alertmanagers.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/podmonitors.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/probes.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/prometheuses.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/prometheusrules.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/servicemonitors.monitoring.coreos.com created
customresourcedefinition.apiextensions.k8s.io/thanosrulers.monitoring.coreos.com created
clusterrolebinding.rbac.authorization.k8s.io/prometheus-operator created
clusterrole.rbac.authorization.k8s.io/prometheus-operator created
deployment.apps/prometheus-operator created
serviceaccount/prometheus-operator created
service/prometheus-operator created
```

运行 `kubectl get deployments`，可以看到 Prometheus Operator 已完成部署：

```
NAME                  READY   UP-TO-DATE   AVAILABLE   AGE
prometheus-operator   1/1     1            1           6m1s
```

> 💡 **译注**：为什么 `metadata.annotations: Too long` 这个报错需要 `--server-side`？因为客户端 apply 会把整个对象作为最后一个 applied-configuration 注解写回对象上，体积随 CRD 变大而膨胀；server-side apply 改为在 API server 侧合并字段所有权，不再把这些内容塞进注解，所以能绕开 256 KB 上限。

接下来，你要配置基于角色的访问控制（RBAC）权限，让 Prometheus server 能访问 Kubernetes API 抓取目标，并访问 Alertmanager 集群。为此需要部署一个 ServiceAccount。创建名为 `prometheus_rbac.yaml` 的文件，粘贴以下内容：

```
apiVersion: v1
kind: ServiceAccount
metadata:
    name: prometheus
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
    name: prometheus
rules:
    - apiGroups: [""]
      resources:
          - nodes
          - nodes/metrics
          - services
          - endpoints
          - pods
      verbs: ["get", "list", "watch"]
    - apiGroups: [""]
      resources:
          - configmaps
      verbs: ["get"]
    - apiGroups:
          - networking.k8s.io
      resources:
          - ingresses
      verbs: ["get", "list", "watch"]
    - nonResourceURLs: ["/metrics"]
      verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
    name: prometheus
roleRef:
    apiGroup: rbac.authorization.k8s.io
    kind: ClusterRole
    name: prometheus
subjects:
    - kind: ServiceAccount
      name: prometheus
      namespace: default
```

然后把文件应用到集群：

```
kubectl apply -f prometheus_rbac.yaml
```

你应该会得到如下响应：

```
serviceaccount/prometheus created
clusterrole.rbac.authorization.k8s.io/prometheus created
clusterrolebinding.rbac.authorization.k8s.io/prometheus created
```

### 部署 Prometheus

现在 Prometheus Operator 已部署到集群，接下来你要用 YAML 文件中定义的 Prometheus CRD 创建一个 Prometheus 实例。创建名为 `prometheus_instance.yaml` 的文件并粘贴以下内容：

```
apiVersion: monitoring.coreos.com/v1
kind: Prometheus
metadata:
    name: prometheus
spec:
    serviceAccountName: prometheus
    serviceMonitorSelector: {}
    resources:
        requests:
            memory: 300Mi
```

然后运行：

```
kubectl apply -f prometheus_instance.yaml
```

在上面的 YAML 中，`serviceAccountName` 引用的就是你先前为 ClusterRoleBinding 创建的 ServiceAccount。`serviceMonitorSelector` 指向一个 ServiceMonitor，使 Prometheus 能监控集群中的特定服务。如果你想让 Prometheus 选中所有已存在的 ServiceMonitor，就给 `serviceMonitorSelector` 键赋 `{}`；如果不想选中任何 ServiceMonitor，就不要在 Prometheus CRD 中包含该字段。

要选中某个特定的 ServiceMonitor，可以这样写：

```
serviceMonitorSelector:
    matchLabels:
      app: frontend
```

应用 `prometheus_instance.yaml` 之后，会创建一个 `prometheus-operated` 服务，运行 `kubectl get svc` 就能看到它。

现在通过本地端口转发访问 Prometheus 服务：

```
kubectl port-forward svc/prometheus-operated 9090:9090
```

在浏览器中打开 <http://localhost:9090>，你会看到类似下图的页面。

### 配置 Prometheus 监控服务与应用

在一个同时运行着许多应用的集群里，你可能不希望单个 Prometheus 实例去抓取所有应用的指标。你心里大概率有特定的应用，只想抓它们的指标，这时可以用 ServiceMonitor CRD 来指定。

ServiceMonitor CRD 让你能自定义 Prometheus 抓取指标的行为。你可以配置 Prometheus 只从所有带 `Frontend` 或 `Staging` 标签的服务抓取指标，甚至可以配置它从一组服务抓取指标的间隔。ServiceMonitor CRD 赋予了你对 Prometheus 在集群中监控方式的极大控制力。

#### 创建一个 ServiceMonitor CRD

接下来，你要创建一个示例 ServiceMonitor CRD。创建名为 `service_monitor.yaml` 的文件并粘贴以下内容：

```
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
    labels:
        name: prometheus
    name: prometheus
spec:
    endpoints:
        - interval: 30s
          targetPort: 9090
          path: /metrics
    namespaceSelector:
        any: true
    selector:
        matchLabels:
            operated-prometheus: "true"
```

这段代码告诉 Prometheus 每 30 秒抓取一次带 `operated-prometheus: "true"` 标签的服务的指标，端点路径为 `/metrics`。这也意味着 Prometheus 会抓取自己的数据、监控自身的健康状况。同时要注意，你应当把 `matchLabels` 里的键值对（即 `operated-prometheus: "true"`）改成你实际想监控的服务的标签。这里的 `matchLabels` 键值只是本文的示例。

运行下面的命令把它应用到 Kubernetes 集群：

```
kubectl apply -f service_monitor.yaml
```

下图说明选择器如何把 Service 与 ServiceMonitor 对应起来。

![ServiceMonitor 的选择链路：selector 通过 label 匹配 Service，endpoints 中的 path 与 interval 决定 Prometheus 从哪个端点、以多高频率抓取。](/images/posts/grafana/1101-how-to-monitor-kubernetes-clusters-with-the-prometheus-operator/02-servicemonitor.svg)

### 用 CRD 对象配置 Prometheus Operator

Prometheus Operator 提供多种 CRD，可应用到集群中管理你的 Prometheus 应用。本指南已经提到过其中的 Prometheus CRD 和 ServiceMonitor CRD，其他选项还包括 PrometheusRules、Alertmanager 和 PodMonitor。关于其他 CRD 对象的更多内容，可参阅 [GitHub 文档](https://github.com/prometheus-operator/prometheus-operator/blob/main/Documentation/design.md)。

## 在 Kubernetes 集群中部署 Grafana

接下来，我们看看如何在 Kubernetes 中部署 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)。Grafana 让你无论指标存在哪里，都能查询、可视化、告警并理解它们。

在终端中运行以下命令：

```
kubectl create deployment grafana --image=docker.io/grafana/grafana:latest
```

你可以运行 `kubectl get deployments` 确认 Grafana 已部署：

```
NAME                  READY   UP-TO-DATE   AVAILABLE   AGE
grafana               1/1     1            1           7m27s
```

接着为 Grafana deployment 创建服务：

```
kubectl expose deployment grafana --port 3000
```

用下面的命令把 `3000` 端口转发到服务：

```
kubectl port-forward svc/grafana 3000:3000
```

在浏览器中打开 <http://localhost:3000> 访问 Grafana dashboard。用 `admin` 作为用户名和密码登录，随后会被重定向到要求修改密码的页面，改完之后就能看到 Grafana 首页。

点击 **Data Sources**，选择 **Prometheus**，填入你的配置细节，例如 Prometheus Server URL、access、认证类型和抓取间隔。

你不能用 `http://localhost:9090` 作为 HTTP URL，因为 Grafana 访问不到它。必须通过 NodePort 或 LoadBalancer 暴露 `prometheus`。

创建名为 `expose_prometheus.yaml` 的文件并粘贴以下内容：

```
apiVersion: v1
kind: Service
metadata:
    name: prometheus
spec:
    type: NodePort
    ports:
        - name: web
          nodePort: 30900
          port: 9090
          protocol: TCP
          targetPort: web
    selector:
        prometheus: prometheus
```

运行 `kubectl apply -f expose_prometheus.yaml`。之后 Grafana 就能从 `http://<node_ip>:30900` 拉取指标。要查看 `<node_ip>`，运行 `kubectl get nodes -o wide`。

在 **URL** 输入框中填入 `http://<node_ip>:30900`，然后点击 **Save & Test**。

> 💡 **译注**：这里的关键是网络命名空间。`localhost` 在 Grafana Pod 内指向 Grafana 自己，而不是同集群里的 Prometheus Pod；Service 的 DNS 名虽然可达，但跨 namespace 或缺 Service 时也不一定通。NodePort 把服务暴露到每个节点的固定端口上，等于给了 Grafana 一个从集群外部也能用、且不随 Pod 重建而变化的稳定地址。

### 创建一个 Grafana dashboard 监控 Kubernetes 事件

我们来创建一个 dashboard，展示 Prometheus Pod 处理的 Kubernetes 事件总数的图表。把鼠标悬停在屏幕左侧的面板上，选择 **Dashboards > New dashboard**，然后选择 **Add a new panel**。

选择 **Prometheus** 作为 **Data source**，指标选择 `prometheus_sd_kubernetes_events_total`，在 labels 输入框中选择 `prometheus-prometheus-0`，你也可以选择任何想监控的指标与标签。然后点击 **Run queries**。

在 dashboard 面板配置的右侧，你可以设置图表样式、图例位置、图表标题等细节。

完成后点击 **Apply**，你会被重定向到包含 dashboard 的新页面。你可以点击 **Add panel** 继续增加面板，或点击 **Save dashboard** 完成创建。

点击 **Save** 按钮，给你的 dashboard 起一个自定义名字并保存。

现在 dashboard 已配置好，你可以按需添加任意数量的面板，监控集群中 Prometheus 实例抓取到的不同指标。

## 结论

Kubernetes 管理员和用户常常为部署与管理复杂应用而头疼，而 Kubernetes operator 能帮上忙。应用专属的 operator 简化了从 Kubernetes 管理员到 Kubernetes API 之间的部署与管理流程。Prometheus Operator 更是让 Prometheus 的管理变简单了：它的 CRD 让你能更轻松地抓取集群与应用指标用于监控。

你固然可以把 operator 视作在一个本就复杂的系统里又多出的一层抽象，但它带来的效率提升不应被轻视。把配置与运维流程自动化，能腾出时间去从事更好、更有创新性的工作。

*如果你有兴趣监控 Kubernetes 集群，但不想全靠自己动手，我们提供 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)——这是适用于各种 Kubernetes 使用程度的完整方案，开箱即可访问 Kubernetes 基础设施的指标、日志与 Kubernetes 事件，还有预置的 dashboard 与告警。所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户（包括慷慨的免费套餐用户）都可以使用 Kubernetes Monitoring。如果还没有 Grafana Cloud 账号，你可以[今天注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **Operator 的核心价值是「声明式替代操作手册」。** 你不用再写一份「先建 ConfigMap、再改 Deployment」的步骤文档，而是声明一个 CRD，由 controller 持续把实际状态拉向期望状态。
- **CRD 是这套机制的接口，选对 CRD 比记住命令更重要。** Prometheus 管实例、ServiceMonitor 管抓取目标、PrometheusRules 管告警规则、PodMonitor 管不走 Service 的抓取，边界清晰。
- **`serviceMonitorSelector` 与 `selector.matchLabels` 是两层不同的选择器。** 前者决定 Prometheus 认领哪些 ServiceMonitor，后者决定 ServiceMonitor 认领哪些 Service，两层都要匹配上才会真正产生抓取任务。
- **RBAC 是最容易漏的一步。** 没有对应的 ClusterRole 与 ClusterRoleBinding，Prometheus 会静默地抓不到 node、pod 等目标，界面上只表现为 target 消失而非报错。
- **Grafana 的数据源地址要写集群可达的地址。** 用 NodePort 或 LoadBalancer，别写 `localhost`；这是新手排查最久的坑之一。
- 一句话：Prometheus Operator 把「装一个 Prometheus」变成了「提交一份声明」，代价是多学一层 CRD，收益是配置从此可以进 Git。
