# 好应用不是天生的，是被引导出来的：构建可观测的策略即代码

> 原文标题：Good apps aren’t born, they’re guided: Building observable policy as code
> 原文链接：https://www.cncf.io/blog/2026/08/12/good-apps-arent-born-theyre-guided-building-observable-policy-as-code/
> 发布日期：2026-08-12
> 原文作者：Diana Todea（VictoriaMetrics 开发者关系工程负责人）、Cortney Nickerson（Kyverno 社区）

---

## 核心要点

- 把准入控制 webhook 变成实时指标流：Kyverno 的 `kyverno_admission_requests_total` 经 vmagent 写入 VictoriaMetrics，在 Grafana 上与 CPU、延迟用同一套工具观察，策略不再是黑盒。
- 五类策略覆盖资源全生命周期——Validate（校验）、Mutate（变更）、Generate（生成）、Image Validate（镜像校验）、Delete（删除拦截），每一类都有独立的查询与面板。
- 整条链路只有三个数字：`scrape_interval: 10s` 的抓取间隔、`:8000/metrics` 的暴露端口、`:8428/api/v1/write` 的写入端点——两个 Helm 安装加一条 vmagent 升级就够。
- 学习成本接近零：Kyverno 用标准 YAML + CEL 写策略，VictoriaMetrics 原生支持 PromQL，治理同学不必再学一门专有 DSL。
- 高基数才是成本刺客：每分钟数千次准入请求会生成大量时间序列，VictoriaMetrics 的 Cardinality Explorer 能定位是哪些标签在吃存储。
- 只做拦截等于只做一半：拒绝事件本身是运营信号，回答「谁在违规、违规多少次、团队有没有在改善」。

## 导读

平台工程团队给应用立规矩，就像父母给孩子立边界：规则本身不难，难的是知道规则有没有被遵守、在哪里失效、有没有产生意料之外的副作用。这篇文章把「策略即代码」和可观测性接在一起——用 Kyverno 做准入控制，用 VictoriaMetrics 存指标，把每次 validate / mutate / generate 的结果都变成可查询的时间序列。读者会拿到一套可直接复现的部署命令、五类策略的完整 YAML，以及把它们画成 Grafana 面板的 PromQL。它的核心主张很简单：策略不只是拦截器，它是描述平台真实行为的信号源。

---

身为技术行业的父母，我们很早就明白：孩子和应用一样，没有清晰的边界都不会长好。没有「好」孩子或「坏」孩子，就像没有天生「好」或天生「坏」的应用——只有被周围护栏塑造出来的行为。在育儿中，我们制定规则来鼓励安全、负责任的决策，同时仍然留出独立空间。现代云原生平台需要同一套方法。策略即代码（Policy as Code）就是那些护栏：它定义应用可以如何运行、可以访问哪些资源、如何在规模化的情况下保持合规，而不拖慢创新。

正如父母设立边界帮助孩子做出安全负责的决定，平台工程团队依赖策略来引导应用行为。问题在于，只定规则是不够的；你还需要看清规则有没有被遵守、在哪里失败、有没有造成意料之外的后果。没有实时可观测性，策略执行就会变成一个黑盒——配置错误、合规缺口、以及影响开发者效率的障碍，往往要等它们打到生产环境才被发现。

这正是策略即代码与可观测性交汇的地方。就像父母需要反馈来了解规则在实践中是否奏效，平台团队需要对其集群内的策略结果有持续的洞察。把 Kubernetes 原生的策略引擎 [**Kyverno**](https://kyverno.io/) 与开源监控方案 [**VictoriaMetrics**](https://docs.victoriametrics.com/victoriametrics/) 结合起来，团队就能消除**策略盲区**，获得合规状态与系统健康的统一视图，从而在不牺牲可见性和开发者速度的前提下扩展治理能力。

下图是从准入请求到面板的完整链路：

{{< figure src="/images/posts/cncf/1572-good-apps-arent-born-theyre-guided-building-observable-policy-as-code/01-policy-telemetry.svg"
    caption="准入决策发生在 Kyverno webhook 内部（允许则写入 etcd，拒绝则返回错误）；同一个进程在 :8000 暴露计数器，由 vmagent 抓取后 remote write 到 VictoriaMetrics，Grafana 用 PromQL 查询。" >}}

## 为什么这很重要：社区影响与从业者价值

历史上，集群安全和基础设施可观测性在平台组织内是两个彼此隔离的竖井。安全团队写策略规则，可靠性团队搭仪表盘。

这个框架改变了这种动态关系——它把策略执行当作一个**一等遥测数据源**。与其依赖被动的、以文本为主的日志文件来搞清楚一次部署为什么失败，这套方案直接把准入控制 webhook 转换成实时指标流。它把策略当作数据处理，让组织能用监控 CPU 使用率或网络延迟的同一套工具来观察合规趋势。

### 它如何直接帮到从业者

- **消除「隐形墙」摩擦：** 开发者经常在部署时撞上突如其来的、没有任何解释的准入控制器拦截。把策略指标暴露在共享的 Grafana 面板上，开发者就能立刻看到集群里到底是哪些校验规则在失败，把安全从路障变成自助反馈。
- **用原生工具简化治理：** 从业者不需要学习专门的、复杂的编程语言来审计集群状态。因为 Kyverno 完全依赖标准 YAML 和 CEL（Common Expression Language），而 VictoriaMetrics 原生支持标准 PromQL 查询，任何从业者都能修改策略或调整监控面板，不需要深厚的专有知识。
- **避免运维开销与账单膨胀：** 高流量集群每分钟可能触发数千次准入请求。对于运行传统监控系统的从业者来说，存储这些高基数指标可能导致内存占用暴涨和高昂的基础设施账单。使用轻量级时间序列后端，团队能在获得完整策略可见性的同时不背上高昂的存储成本。

## 解决的具体运维挑战

### 1. 消除专用语言带来的开销

采纳策略即代码往往会因为专门的、非原生语言而引入陡峭的学习曲线。这会造成运维瓶颈：只有少数工程师能编写、维护或审计合规规则。Kyverno 的应对方式是把[策略](https://kyverno.io/policies/)当作标准 Kubernetes 清单，用声明式 YAML 和 CEL 来管理。

### 2. 处理高基数指标的规模化

在规模化场景下追踪每一次准入请求、变更、校验失败和镜像验证，会产生大量时间序列数据。VictoriaMetrics 是一个资源效率很高的时间序列数据库，能够[以很低的内存开销处理数百万数据点](https://docs.victoriametrics.com/guides/understand-your-setup-size/)。它内置 UI 里的 [Cardinality Explorer](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#cardinality-explorer) 能帮团队定位哪些策略标签占用了最多存储，确保监控基础设施始终维持良好性能。

### 3. 让被执行的规则浮出水面

策略执行有时会变成开发者面前的一堵隐形墙：准入控制器拒绝了工作负载，却没有一个集中面板可以追踪为什么拒绝、拒绝了多少次。这套架构用一个覆盖资源全生命周期的五策略实现，把引擎的原始遥测转发到实时面板。

## 架构部署

### 阶段 1：部署核心组件

首先安装 [**Kyverno 策略引擎**](https://kyverno.io/docs/introduction/how-kyverno-works/) 来处理准入控制，然后[安装](https://docs.victoriametrics.com/helm/victoria-metrics-single/#how-to-install) VictoriaMetrics 作为时间序列数据库后端。

```
# 1. Install Kyverno Policy Engine
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace

# 2. Install VictoriaMetrics Single-Node Server
helm repo add vm https://victoriametrics.github.io/helm-charts/
helm repo update
helm install vm vm/victoria-metrics-single
```

### 阶段 2：配置指标采集

[vmagent](https://docs.victoriametrics.com/victoriametrics/data-ingestion/vmagent/) 通过抓取 Kyverno 专用的指标服务端点（8000 端口）来收集遥测数据，并把这些数据点直接转发给 VictoriaMetrics。

```
helm upgrade --install vmagent victoriametrics/victoria-metrics-agent \
  --set 'remoteWrite[0].url=http://vm-victoria-metrics-single-server.default.svc.cluster.local:8428/api/v1/write' \
  --set 'extraArgs.promscrape.config-global=\n  scrape_interval: 10s\n\nscrape_configs:\n  - job_name: kyverno\n    metrics_path: /metrics\n    static_configs:\n      - targets:\n          - kyverno-svc-metrics.kyverno.svc.cluster.local:8000' \
  --set 'podLabels.app=vmagent' \
  --set 'podLabels.environment=demo' \
  --set 'podLabels.team=observability'
```

验证 `vmagent` 是否使用了正确的目标配置、并成功抓取端点：

```
curl http://localhost:8429/targets
```

预期返回中会显示 `state=up`，以及目标追踪相关的指标。

**部署「好应用」和「坏应用」**

正如清晰的期望有助于引导行为，平台策略能确保应用从被部署的那一刻起就遵循组织标准。为了演示这一点，我们部署一个故意违反组织标准的应用：它省略了必需的 Kubernetes 标签。这是现实世界中很常见的问题，会导致元数据缺失、资源分类不一致、缺少归属信息——这些会直接影响可观测性、成本分摊、治理和事故响应流程。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: bad-app
  template:
    metadata:
      labels:
        app: bad-app
        random-id: "12345"
    spec:
      containers:
        - name: nginx
          image: nginx
```

作为对照，我们再部署一个遵循组织标签与元数据标准的应用。虽然两个应用运行在同一个集群里，但从治理和运维角度看，它们的行为截然不同。这正是策略即代码的威力所在：通过应用策略，我们不仅能强制这些标准，还能观察、度量并理解它们在平台范围内的实际影响。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: good-app
  namespace: default
spec:
  replicas: 2
  selector:
    matchLabels:
      app: good-app
  template:
    metadata:
      labels:
        app: good-app
        environment: demo
        team: platform
    spec:
      containers:
        - name: nginx
          image: nginx:stable
```

在深入 Kyverno 策略生命周期框架之前，我们先通过 Kubernetes 端口转发访问 VictoriaMetrics UI。Kyverno 让我们能验证策略状态与执行行为，而 VictoriaMetrics 的 **vmui** 提供对已采集指标的访问。在 vmui 里，我们可以查询与策略相关的[指标](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#metrics-explorer)，确认数据被正确摄入；也可以查看 **Targets** 页面，确认 Kyverno 正在被成功抓取和监控。

```
kubectl port-forward svc/vm-victoria-metrics-single-server 8428:8428
Forwarding from [::1]:8428 -> 8428
Handling connection for 8428
```

```
kubectl port-forward -n kyverno svc/kyverno-svc-metrics 8000:8000
Forwarding from 127.0.0.1:8000 -> 8000
Forwarding from [::1]:8000 -> 8000
Handling connection for 8000
```

## 五策略生命周期框架

为了超越单纯的拦截、让策略行为变得可观测，我们引入一套结构化的方法，沿着工作负载在集群中的完整生命周期走一遍。我们不再把策略当成孤立的规则，而是把它们建模为一条连续的决策与事件流——可以被检查、度量和关联。

下图是五类策略在生命周期上的分工：

{{< figure src="/images/posts/cncf/1572-good-apps-arent-born-theyre-guided-building-observable-policy-as-code/02-five-policies.svg"
    caption="五类策略从命名空间初始化（Generate）一路覆盖到对象删除拦截（Delete），每一类都在 Kyverno 里对应一种规则类型，并各自产生可查询的准入指标。" >}}

### 1. 校验策略（Validating Policy）

现在来看看策略能怎样管教我们的「坏」应用。我们创建一个校验策略，强制要求必需的标签存在。由于策略在准入时执行，每个部署请求在写入 `etcd` 之前都会被评估。这种做法从源头上阻止了配置漂移，消除了人工评审流程，并确保跨团队的标准一致。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-observability-labels
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: check-required-labels
      match:
        resources:
          kinds:
            - Pod
      validate:
        message: "Missing observability labels: app, environment, team"
        pattern:
          metadata:
            labels:
              app: "?*"
              environment: "?*"
              team: "?*"
```

### 2. 变更策略（Mutating Policy）

为了减少开发者摩擦，我们引入一个变更策略，在资源创建时自动注入缺失的合规标签，引导工作负载走向合规，同时保留开发者体验、避免人工介入。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: add-safe-observability-labels
spec:
  rules:
    - name: add-labels-to-pods-only
      match:
        any:
          - resources:
              kinds:
                - Pod
      mutate:
        patchStrategicMerge:
          metadata:
            labels:
              demo: "true"
              observability: "enabled"
              environment: "demo"
              team: "observability"
```

校验策略正确地拦住了这次变更尝试。原因是：变更策略只加了一个不合规的标签（例如 `demo`），没有注入必需的元数据，比如 `app`、`environment` 和 `team`。结果资源仍然不满足策略要求，于是校验层按预期约束强制执行。

```
kubectl run test-pod --image=nginx
Error from server: admission webhook "validate.kyverno.svc-fail" denied the request:

resource Pod/default/test-pod was blocked due to the following policies

require-observability-labels:
  check-required-labels: 'validation error: Missing observability labels: app, environment, team. rule check-required-labels failed at path /metadata/labels/app/'
```

然而，只有拦截是不够的。当一个不合规的工作负载被拒绝，平台团队需要知道这些违规在何时、何处、以多高的频率发生。没有可观测性层，策略就成了黑盒——它能拦住部署，却几乎提供不了关于合规趋势、重复问题或对开发者工作流影响的任何洞察。

> 💡 **译注**：这里其实揭示了准入控制的两个职责分离——webhook 只负责「拒绝」，它没有状态，也不会主动汇报趋势；把每次决策的计数、标签、结果导出成时间序列，才能把一次性的拦截事件变成可供聚合分析的信号。这也是为什么后面的所有查询都围绕 `kyverno_admission_requests_total` 这一个计数器展开。

### 3. 生成策略（Generating Policy）

生成策略把治理从拦截延伸到自动创建：在命名空间初始化时自动生成所需资源。平台不再要求团队自己去记住最佳实践，而是默认提供——为多租户环境建立标准化的「黄金路径」，包括 ConfigMap、安全默认值和可观测性配置。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: generate-configmap
spec:
  rules:
    - name: generate-config
      match:
        any:
          - resources:
              kinds:
                - Namespace
      generate:
        apiVersion: v1
        kind: ConfigMap
        name: demo-config
        namespace: "{{request.object.metadata.name}}"
        data:
          data:
            message: "Hello from Kyverno"
```

在这个例子里，Kyverno 拦截命名空间创建请求，应用生成策略，自动在新命名空间里创建 `demo-config` ConfigMap。这完全不需要人工设置，展示了平台级自动化如何在降低运维开销的同时保证一致性。

```
kubectl create namespace demo-ns
namespace/demo-ns created

kubectl get configmap -n demo-ns
NAME               DATA   AGE
demo-config        1      8s
kube-root-ca.crt   1      8s
```

综合来看，这说明生成策略把合规从一项人工责任变成了隐式的平台能力，确保每个新环境都从一个定义清晰、前后一致的基线出发。

### 4. 镜像校验策略（Validating Image Policy）

保障软件供应链安全，需要把 Pod 创建限制在受信的容器镜像仓库范围内。我们现在通过只允许受信镜像在部署时生效来强制执行这一点，确保集群里不会运行未经校验的工作负载。

这正是镜像校验策略变得关键的地方。它们确保只有经过批准、受信的镜像才能运行，在供应链安全和合规要求上充当第一道防线。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: restrict-image-registries
spec:
  validationFailureAction: Enforce
  rules:
  - name: validate-image-registry
    match:
      any:
      - resources:
          kinds:
          - Pod
    validate:
      message: "Only images from Docker Hub library are allowed"
      pattern:
        spec:
          containers:
          - image: "nginx*"
```

测试策略极为重要。第一个场景，我们使用一个被允许的镜像 `nginx`，名为 `good-pod` 的 Pod 被创建。

```
kubectl run good-pod --image=nginx
pod/good-pod created
```

第二个场景，我们使用一个未被批准的镜像，镜像校验策略阻止了 `bad-pod` 的创建。

```
kubectl run bad-pod --image=busybox
Error from server: admission webhook "validate.kyverno.svc-fail" denied the request:

resource Pod/default/bad-pod was blocked due to the following policies

restrict-image-registries:
  validate-image-registry: 'validation error: Only images from Docker Hub library 
    are allowed. rule validate-image-registry failed at path /spec/containers/0/image/'
```

然而，只有拦截是不够的。可观测性补上了后半张图：它显示这些策略在实践中表现如何、有多少镜像被拒绝、团队是否在随着时间改善、以及不同环境中浮现出什么模式。这把镜像安全从一条静态规则变成了一个可度量、可持续改进的系统。

### 5. 删除策略（Deleting Policy）

删除策略的设计目标是防止不安全操作：通过显式限制高风险动作，比如删除关键工作负载。例如，我们可以在敏感资源上拦截 `DELETE` 动词，保护集群免于误删或未授权的删除。

在既有人为失误、又有自动化流程可能触发意外变更的环境里，这类策略尤其重要。通过缓解误删和不安全的自动化行为，它们在工作负载生命周期的末端充当最后一道安全层。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: protect-deployments
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: block-deletion-of-deployments
      match:
        any:
          - resources:
              kinds:
                - Deployment
      validate:
        message: "Deletion of Deployments is not allowed in this demo"
        deny:
          conditions:
            any:
              - key: "{{ request.operation }}"
                operator: Equals
                value: DELETE
```

我们可以先创建一个 Deployment，再尝试删除它，以此测试策略。

```
kubectl create deployment test-deploy --image=nginx
deployment.apps/test-deploy created
```

`DELETE` 策略正确地介入，阻止了该 Deployment 被删除。

```
kubectl delete deployment test-deploy
Error from server: admission webhook "validate.kyverno.svc-fail" denied the request:

resource Deployment/default/test-deploy was blocked due to the following policies

protect-deployments:
  block-deletion-of-deployments:
Deletion of Deployments is not allowed in this demo
```

与此同时，这些拒绝事件不只是保护性的，它们本身就是有价值的信号。它们提供关于运维风险模式的洞察，标出反复出现的错误，帮助平台团队判断哪里还需要额外的护栏或对开发者的引导。

## 面板可视化与遥测分析

一旦指标开始流动，执行事件就会通过发往 VictoriaMetrics 的标准 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 查询，直接转化为 Grafana 实时可观测性面板。

下面是 [Grafana](https://grafana.com/oss/) 面板中用于监控这五类 Kyverno 策略行为的关键指标拆解：

### 关键监控指标

- **Webhook 总吞吐：** 追踪准入请求的总量。`kyverno_admission_requests_total`

例如，你可以用 `kyverno_admission_requests_total{resource_kind="Namespace"}` 指标为 Generate 策略活动创建一个面板，它会显示该策略创建资源的频率。这个面板能让你对平台自动化有直观认知。

另一个例子是用 `kyverno_admission_requests_total{request_webhook="MutatingWebhookConfiguration"}` 指标来呈现变更策略的活动。这个指标特别适合发现摩擦点或采纳率的改善，最终告诉我们有多少配置是被自动修正的。

- **按允许/拦截分组的准入请求总数** `sum by (request_allowed)(kyverno_admission_requests_total)`

这个指标会给出两个数字：

- **允许的请求**（`request_allowed="true"`）—— 通过策略检查的工作负载

- **被拦截的请求**（`request_allowed="false"`）—— 被拒绝的工作负载

例如，使用上面的指标

```
sum by (request_allowed) (

kyverno_admission_requests_total {resource_kind="Pod"}

)
```

我们可以为镜像校验策略创建面板来展示即时影响，从而控制破坏性操作、防止关键工作负载被误删或未授权删除。

- **资源分布：** 通过 `sum by (resource_kind)` 聚合，显示哪些资源类型最频繁地受到策略执行影响。

例如，我们可以用下面这个指标创建删除策略的可视化。

```
sum by (resource_kind, request_allowed) (
kyverno_admission_requests_total {resource_request_operation="delete"}
)
```

有了这层分析能力，平台团队就能在上下文中评估运维指标，判断策略是否正常工作、工程团队是否在成功适应、以及执行护栏是否过于严格。

### 管理指标基数

在超大规模集群中追踪全面的策略上下文，会因为高基数指标的爆炸式增长迅速压垮存储基础设施。

借助 VictoriaMetrics 在其 UI（[vmui](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui)）中集成的 [**Cardinality Explorer**](https://victoriametrics.com/blog/cardinality-explorer/)，平台团队可以立刻定位出是哪些高流量命名空间或标签组合在消耗过多资源。例如，查询 `kyverno_admission_requests_total` 是通过 Grafana 面板发起的，因此它会出现在 vmui 里；其他查询还没有被请求过。如果我们不需要某些特定指标，最好把它们移除，以避免延迟或高基数（这是 VictoriaMetrics 的建议）。

## 运维总结

把声明式 Kubernetes 策略与高性能时间序列数据库结合起来，可以让平台团队扩展基础设施安全能力，而不制造可见性盲区。

| 策略类型 | 功能目标 | 运维收益 |
| --- | --- | --- |
| **Validate** | 强制配置合规 | 在资源进入集群前就拦截不合规对象。 |
| **Mutate** | 注入缺失的元数据 | 自动修正配置，维持工作流速度。 |
| **Generate** | 在触发时引导资源创建 | 自动化重复性的基础设施供给。 |
| **Image Validate** | 限制容器镜像仓库 | 强制供应链安全基线。 |
| **Delete** | 拦截资源删除动词 | 保护关键工作负载免于意外终止。 |

总结一下：策略不只是执行机制，它是关于你的平台在真实世界中如何行为的信号。而当你观察这些信号时，就把它们转化成了运维智能。

有效的育儿不在于制定更多规则，而在于理解规则如何塑造行为；有效的平台治理同样不在于写更多策略。它在于知道策略是否达到了预期结果、在哪里制造摩擦、以及可以如何改进。不要只写策略：观察它、度量它、持续改进它。因为成功的团队不是拥有最多策略的团队，而是真正理解自己策略在做什么的团队。

你可以在我们的开源仓库中进一步查看完整配置清单与 Grafana 面板文件：<https://github.com/didiViking/kyverno-victoriametrics-demo>。

---

## 总结

- **策略执行要产出数据，而不只是产出拦截。** Kyverno 在准入路径上做的每一次判断，都会累加到 `kyverno_admission_requests_total` 这一个计数器上；有了 `request_allowed`、`resource_kind`、`request_webhook` 这些标签，一个指标就够支撑吞吐、通过率、资源分布三类面板。
- **五类策略各自的观测角度不同。** Validate 和 Image Validate 关心拒绝率，Mutate 关心自动修正的比例（摩擦是否在下降），Generate 关心命名空间创建时资源被自动创建的次数，Delete 关心高危动词被拦截的频率——它们共用同一个计数器，只是查询条件不同。
- **`validationFailureAction: Enforce` 与 `background: false` 是两个影响可观测性的开关。** 前者决定违规是被记录还是被拒绝，后者决定策略是否会回溯扫描存量资源；做趋势分析时要想清楚你要的是「拦截历史」还是「存量状态」。
- **高基数是这类方案唯一真正的成本风险。** 每次准入请求都会带上命名空间、资源类型、webhook、操作动词等标签，组合爆炸速度远超普通业务指标。上线前先用 Cardinality Explorer 看清哪些标签在吃存储，再决定哪些保留。
- **校验失败信息要写清楚缺了什么。** 例子里的 `Missing observability labels: app, environment, team` 直接把三个缺失项列出来，开发者看报错就知道怎么改；含糊的拒绝理由会把策略变成一堵说不出原因的墙。
- 一句话概括：护栏只有配上反馈回路才成立——不知道规则被执行了多少次、被谁违反、有没有被绕过，规则就只是写在 YAML 里的一厢情愿。
