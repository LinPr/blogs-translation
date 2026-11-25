# 用 Thanos 做多集群监控

> 原文标题：Multi-cluster monitoring with Thanos
> 原文链接：https://www.cncf.io/blog/2021/03/15/multi-cluster-monitoring-with-thanos/
> 发布日期：2021-03-15
> 原文作者：Kevin Lefevre

---

## 核心要点

- 每个集群各自一套 Prometheus + Grafana 的架构在集群数量增长后失效：dashboard 要维护 N 份，且磁盘型存储让「长保留」直接等于「高账单」。
- Thanos 的核心收益是用对象存储换「近乎无限」的保留期；sidecar 每 2 小时把 block 上传到 S3，Prometheus 因此**几乎**无状态——但内存里仍有 2 小时数据，故障时这 2 小时会丢。
- `thanos-query` 是唯一入口：暴露 Prometheus 兼容端点，把查询分发到 storegateway、sidecar 或其他 querier，并负责跨副本 / 跨 store 去重。
- `thanos-compactor` 是**单例、不可水平扩展**的组件，负责压缩与降采样；示例配置 `retentionResolution5m: 90d`，用精度换存储成本。
- 多集群采用 observer / observee 模型：observer 侧用 TLS querier 通过 nginx Ingress 以 mTLS 访问 observee 的 sidecar，Ingress 侧校验客户端证书并信任 observer 的 CA。
- `storegateway` 按 bucket 部署：observer 既查本地 bucket，也查 observee 所在区域（eu-west-3）的 bucket，因此跨区域流量与查询延迟需要提前评估。

## 导读

这篇文章回答的是「集群多起来之后，监控该怎么收口」。作者的路线是先把只有 Prometheus 的栈的毛病讲清楚（Grafana 多份、存储贵、联邦在规模下不可靠），再引入 Thanos 的组件模型，最后用两个真实集群（observer 与 observee，分别位于 eu-west-1 与 eu-west-3）给出基于 tEKS + `kube-prometheus-stack` + Bitnami thanos chart 的可运行配置。读完后你能拿到一套具体的组件分工、Terraform 变量结构，以及跨集群 mTLS 查询的配置要点。注意作者明确说没深挖自定义配置细节，重点在架构决策而非逐行参数。

---

### 引言

本文我们会看一个只用 Prometheus 的监控栈有哪些局限，以及为什么换到基于 Thanos 的栈能改善指标保留期，同时降低整体基础设施成本。

本文 demo 用到的内容在这里和[那里](https://github.com/particuleio/terraform-kubernetes-addons/tree/main/modules/aws)可以找到，各受其相应许可证约束。

### Kubernetes Prometheus 栈

在为客户部署 Kubernetes 基础设施时，标准做法是在每个集群上部署一套监控栈。这套栈通常由几个组件组成：

- [Prometheus](https://prometheus.io/)：采集指标
- [AlertManager](https://prometheus.io/docs/alerting/latest/alertmanager/)：基于指标查询向各类提供方发送告警
- [Grafana](https://grafana.com/)：漂亮的面板

简化的架构如下：每个集群各自一套 Prometheus + AlertManager + Grafana，彼此完全独立。

#### 问题

这个架构有一些问题，当你想要获取指标的集群数量增加时，它无法很好地横向扩展。

##### 多个 Grafana

在这种设置里，每个集群都有自己的 Grafana 和自己的一套 dashboard，维护起来很痛苦。

##### 存储指标很贵

Prometheus 把指标存在磁盘上，你必须在存储空间与指标保留时长之间做取舍。如果你想长期保存数据，又跑在云厂商上，当你把 TB 级数据存在块存储上时，成本可能很高。而且在生产环境里，Prometheus 常常以副本或分片的方式运行，或者两者兼有，这会让你的存储需求翻倍甚至翻四倍。

#### 解法

##### 多个 Grafana 数据源

可以把 Prometheus 端点暴露到外网，并在单个 Grafana 里把它们加为数据源。你只需要给这些外部 Prometheus 端点加上安全措施，例如双向 TLS，或 TLS 加 basic auth。这个方案的缺点是，你无法基于不同数据源做联合计算。

##### Prometheus 联邦

[Prometheus 联邦](https://prometheus.io/docs/prometheus/latest/federation/)让 Prometheus 去抓取 Prometheus，在你没有抓取很多指标时这个方案工作得不错。但在规模上来之后，如果你所有 Prometheus 目标的抓取总耗时超过抓取间隔，就可能遇到严重问题。

##### Prometheus remote write

[remote write](https://prometheus.io/docs/practices/remote_write/)是一种解法（Thanos receiver 也实现了它），但本文不讨论「推送指标」这条路径。你可以在这里阅读推送指标的利弊。建议把推送指标作为最后手段，或者用于不信任多集群 / 多租户的场景（例如构建 Prometheus as a Service 产品时）。总之这可能是后续文章的主题，本文聚焦在抓取侧。

> 💡 **译注**：为什么作者强调「抓取侧」而不是 remote write？因为两者对「谁是数据主人」的定义不同。抓取模型下，每个集群的 Prometheus 依然是完整可信的数据源，中心侧只是按需拉取/查询，单点故障不会污染数据；remote write 则要求所有数据先涌向中心接收端，中心一挂就全丢，而且多租户隔离和重复数据都要在中心侧重新解决。代价是抓取侧查询要穿透网络，时延和连通性都更敏感——这正是后文要配 mTLS Ingress 的原因。

### 引入 Thanos

[Thanos](https://thanos.io/) 是「*开源、高可用的 Prometheus 方案，具备长期存储能力*」。Thanos 被很多知名公司使用，也是 [CNCF 孵化项目](https://www.cncf.io/projects/)的一部分。

Thanos 的主要特性之一是支持「无限」存储。怎么做到的？靠对象存储（例如 S3），几乎所有云厂商都提供。如果在本地机房，可以用 [rook](https://rook.io/) 或 [minio](https://min.io/) 之类的方案提供对象存储。

#### 它如何工作？

Thanos 与 Prometheus 并行运行。通常的做法是先从只用 Prometheus 的架构起步，再升级到 Thanos。

Thanos 拆分为若干组件，每个组件只有一个目标（就像每个服务都该如此 🙂）。组件之间通过 gRPC 通信。

##### Thanos Sidecar

Thanos 与 Prometheus 并行运行（以 sidecar 形式），每 2 小时把 Prometheus 指标导出到对象存储。这使 Prometheus **几乎**无状态。Prometheus 仍然在内存里保留 2 小时的指标，所以发生故障时你仍可能丢掉 2 小时的数据（这个问题应该由你的 Prometheus 架构——HA/分片——来处理，而不是 Thanos）。

[Thanos sidecar](https://thanos.io/tip/components/sidecar.md/) 在 [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator) 与 [Kube Prometheus Stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack) 中是开箱可用的，很容易部署。该组件对 Thanos Query 而言扮演一个 store。

> 💡 **译注**：为什么是「每 2 小时」而不是随时上传？因为 Prometheus 的 TSDB 按 2 小时一个 block 落盘，block 是不可变的最小持久化单元。sidecar 只在 block 完成（head 被 compact 成 block）之后才能安全上传，所以上传节奏天然被这个 2 小时窗口绑死。这也解释了「几乎无状态」的准确含义：已经落成 block 的部分有了副本，head 里的最后一段只存在于本地磁盘与内存，进程崩溃或节点丢失就补不回来。

##### Thanos Store

[Thanos store](https://thanos.io/tip/components/store.md/) 充当把查询翻译到远端对象存储的网关。它也可以在本地存储上缓存部分信息。基本上，它就是让你能对对象存储查询指标的组件。该组件对 Thanos Query 而言扮演一个 store。

##### Thanos Compactor

[Thanos compactor](https://thanos.io/tip/components/compact.md/) 是一个单例（它不可横向扩展），负责压缩与降采样对象存储中的指标。降采样是指让指标随时间推移损失粒度。例如你可能想把指标保留 2 到 3 年，但不需要像昨天的指标那样多的数据点。这就是 compactor 的作用：为你节省对象存储上的字节，因此也节省美元。

##### Thanos Query

[Thanos Query](https://thanos.io/tip/components/query.md/) 是 Thanos 的主要组件，是你发送 PromQL 查询的中心点。Thanos query 暴露兼容 Prometheus 的端点，然后把查询分发给它所有的「store」。记住，store 可以是任何提供指标的 Thanos 组件。Thanos query 可以把查询分发到：

- 另一个 Thanos query（它们可以堆叠）
- Thanos store
- Thanos sidecar

如果相同的指标来自不同的 store 或不同的 Prometheus，Thanos query 也负责去重。例如某个指标既在某个 Prometheus 里、又在对象存储里，Thanos query 可以对它去重。在 Prometheus 高可用部署的情况下，去重也会基于 Prometheus 副本与分片进行。

##### Thanos Query Frontend

顾名思义，[Thanos Query Frontend](https://thanos.io/tip/components/query-frontend.md/) 充当 Thanos Query 的前端，它的目标是把大查询拆成多个小查询，并缓存查询结果（在内存中或在 memcached 中）。

还有其他组件，比如用于 remote write 的 Thanos Receive，但那仍然不是本文的主题。

### 多集群架构

把这些组件部署到多个 Kubernetes 集群有多种方式，视用例不同有些更好，我们无法在这里穷尽。

我们的示例跑在 AWS 上，两个集群用 [**tEKS**](https://github.com/particuleio/teks) 部署——这是我们用来在 AWS 上部署生产级 EKS 集群的一体化方案：

- 一个 Observer 集群
- 一个 Observee 集群

我们的部署使用官方的 [`kube-prometheus-stack`](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack) 与 [`bitnami thanos` chart](https://github.com/bitnami/charts/tree/master/bitnami/thanos)。

所有内容都整理在我们的 [`terraform-kubernetes-addons`](https://github.com/particuleio/terraform-kubernetes-addons) 仓库里。

[`thanos`](https://github.com/particuleio/teks/tree/main/terragrunt/live/thanos) demo 目录内部的结构如下：

```
.
├── env_tags.yaml
├── eu-west-1
│  ├── clusters
│  │  └── observer
│  │     ├── eks
│  │     │  ├── kubeconfig
│  │     │  └── terragrunt.hcl
│  │     ├── eks-addons
│  │     │  └── terragrunt.hcl
│  │     └── vpc
│  │        └── terragrunt.hcl
│  └── region_values.yaml
└── eu-west-3
   ├── clusters
   │  └── observee
   │     ├── cluster_values.yaml
   │     ├── eks
   │     │  ├── kubeconfig
   │     │  └── terragrunt.hcl
   │     ├── eks-addons
   │     │  └── terragrunt.hcl
   │     └── vpc
   │        └── terragrunt.hcl
   └── region_values.yaml
```

这带来了 DRY（Don't Repeat Yourself）的基础设施，并且能轻松扩展 AWS 账号、区域与集群的数量。

下图是两个集群之间的组件关系与两条数据路径：

{{< figure src="/images/posts/cncf/111-multi-cluster-monitoring-with-thanos/01-architecture.svg"
    caption="写路径：observee 的 sidecar 每 2 小时把 block 上传 S3，compactor 在桶上做压缩与降采样。查路径：observer 的 query 把请求分发给 storegateway（读历史 block）和 tls-querier（经 Ingress 以 mTLS 访问 observee 的 sidecar）。" >}}

#### Observer 集群

observer 集群是我们的主集群，我们从它查询其他集群：

Prometheus-operator 的运行配置为：

- 启用 Grafana
- Thanos sidecar 上传到 observee 专属的 bucket

```
kube-prometheus-stack = {
  enabled                     = true
  allowed_cidrs               = dependency.vpc.outputs.private_subnets_cidr_blocks
  thanos_sidecar_enabled      = true
  thanos_bucket_force_destroy = true
  extra_values                = <<-EXTRA_VALUES
    grafana:
      deploymentStrategy:
        type: Recreate
      ingress:
        enabled: true
        annotations:
          kubernetes.io/ingress.class: nginx
          cert-manager.io/cluster-issuer: "letsencrypt"
        hosts:
          - grafana.${local.default_domain_suffix}
        tls:
          - secretName: grafana.${local.default_domain_suffix}
            hosts:
              - grafana.${local.default_domain_suffix}
      persistence:
        enabled: true
        storageClassName: ebs-sc
        accessModes:
          - ReadWriteOnce
        size: 1Gi
    prometheus:
      prometheusSpec:
        replicas: 1
        retention: 2d
        retentionSize: "10GB"
        ruleSelectorNilUsesHelmValues: false
        serviceMonitorSelectorNilUsesHelmValues: false
        podMonitorSelectorNilUsesHelmValues: false
        storageSpec:
          volumeClaimTemplate:
            spec:
              storageClassName: ebs-sc
              accessModes: ["ReadWriteOnce"]
              resources:
                requests:
                  storage: 10Gi
    EXTRA_VALUES
```

为 observer 集群生成一个 CA：

- observee 集群的 Ingress sidecar 会信任这个 CA
- 为将要查询 observee 集群的 Thanos querier 组件生成 TLS 证书

部署的 Thanos 组件：

- 部署了所有 Thanos 组件
- Query Frontend 作为 Grafana 的数据源端点
- Storegateway 用于查询 observer 的 bucket
- Query 会向 storegateway 与其他 querier 发起查询

额外部署的 Thanos 组件：

- 带 TLS 配置的 Thanos querier，用于查询每个 observee 集群

```
thanos-tls-querier = {
  "observee" = {
    enabled                 = true
    default_global_requests = true
    default_global_limits   = false
    stores = [
      "thanos-sidecar.${local.default_domain_suffix}:443"
    ]
  }
}

thanos-storegateway = {
  "observee" = {
    enabled                 = true
    default_global_requests = true
    default_global_limits   = false
    bucket                  = "thanos-store-pio-thanos-observee"
    region                  = "eu-west-3"
  }
}
```

#### Observee 集群

observee 集群是仅安装最小 Prometheus/Thanos 的 Kubernetes 集群，会被 Observer 集群查询。

Prometheus operator 的运行配置为：

- Thanos sidecar 上传到 observee 专属的 bucket
- Thanos sidecar 通过一个带 TLS 客户端认证的 `Ingress` 对象暴露，并信任 observer 集群的 CA

```
 kube-prometheus-stack = {
  enabled                     = true
  allowed_cidrs               = dependency.vpc.outputs.private_subnets_cidr_blocks
  thanos_sidecar_enabled      = true
  thanos_bucket_force_destroy = true
  extra_values                = <<-EXTRA_VALUES
    grafana:
      enabled: false
    prometheus:
      thanosIngress:
        enabled: true
        ingressClassName: nginx
        annotations:
          cert-manager.io/cluster-issuer: "letsencrypt"
          nginx.ingress.kubernetes.io/ssl-redirect: "true"
          nginx.ingress.kubernetes.io/backend-protocol: "GRPC"
          nginx.ingress.kubernetes.io/auth-tls-verify-client: "on"
          nginx.ingress.kubernetes.io/auth-tls-secret: "monitoring/thanos-ca"
        hosts:
        - thanos-sidecar.${local.default_domain_suffix}
        paths:
        - /
        tls:
        - secretName: thanos-sidecar.${local.default_domain_suffix}
          hosts:
          - thanos-sidecar.${local.default_domain_suffix}
      prometheusSpec:
        replicas: 1
        retention: 2d
        retentionSize: "6GB"
        ruleSelectorNilUsesHelmValues: false
        serviceMonitorSelectorNilUsesHelmValues: false
        podMonitorSelectorNilUsesHelmValues: false
        storageSpec:
          volumeClaimTemplate:
            spec:
              storageClassName: ebs-sc
              accessModes: ["ReadWriteOnce"]
              resources:
                requests:
                  storage: 10Gi
    EXTRA_VALUES
```

部署的 Thanos 组件：

- Thanos compactor，用来管理这个集群的降采样

```
thanos = {
  enabled = true
  bucket_force_destroy = true
  trusted_ca_content      = dependency.thanos-ca.outputs.thanos_ca
  extra_values = <<-EXTRA_VALUES
    compactor:
      retentionResolution5m: 90d
    query:
      enabled: false
    queryFrontend:
      enabled: false
    storegateway:
      enabled: false
    EXTRA_VALUES
}
```

### 再深入一点

来看看我们的集群上跑着什么。在 `observer` 上：

```
kubectl -n monitoring get pods
NAME                                                        READY   STATUS    RESTARTS   AGE
alertmanager-kube-prometheus-stack-alertmanager-0           2/2     Running   0          120m
kube-prometheus-stack-grafana-c8768466b-rd8wm               2/2     Running   0          120m
kube-prometheus-stack-kube-state-metrics-5cf575d8f8-x59rd   1/1     Running   0          120m
kube-prometheus-stack-operator-6856b9bb58-hdrb2             1/1     Running   0          119m
kube-prometheus-stack-prometheus-node-exporter-8hvmv        1/1     Running   0          117m
kube-prometheus-stack-prometheus-node-exporter-cwlfd        1/1     Running   0          120m
kube-prometheus-stack-prometheus-node-exporter-rsss5        1/1     Running   0          120m
kube-prometheus-stack-prometheus-node-exporter-rzgr9        1/1     Running   0          120m
prometheus-kube-prometheus-stack-prometheus-0               3/3     Running   1          120m
thanos-compactor-74784bd59d-vmvps                           1/1     Running   0          119m
thanos-query-7c74db546c-d7bp8                               1/1     Running   0          12m
thanos-query-7c74db546c-ndnx2                               1/1     Running   0          12m
thanos-query-frontend-5cbcb65b57-5sx8z                      1/1     Running   0          119m
thanos-query-frontend-5cbcb65b57-qjhxg                      1/1     Running   0          119m
thanos-storegateway-0                                       1/1     Running   0          119m
thanos-storegateway-1                                       1/1     Running   0          118m
thanos-storegateway-observee-storegateway-0                 1/1     Running   0          12m
thanos-storegateway-observee-storegateway-1                 1/1     Running   0          11m
thanos-tls-querier-observee-query-dfb9f79f9-4str8           1/1     Running   0          29m
thanos-tls-querier-observee-query-dfb9f79f9-xsq24           1/1     Running   0          29m

kubectl -n monitoring get ingress
NAME                            CLASS    HOSTS                                            ADDRESS                                                                         PORTS     AGE
kube-prometheus-stack-grafana   <none>   grafana.thanos.teks-tg.clusterfrak-dynamics.io   k8s-ingressn-ingressn-afa0a48374-f507283b6cd101c5.elb.eu-west-1.amazonaws.com   80, 443   123m
```

在 `observee` 上：

```
kubectl -n monitoring get pods
NAME                                                        READY   STATUS    RESTARTS   AGE
alertmanager-kube-prometheus-stack-alertmanager-0           2/2     Running   0          39m
kube-prometheus-stack-kube-state-metrics-5cf575d8f8-ct292   1/1     Running   0          39m
kube-prometheus-stack-operator-6856b9bb58-4cngc             1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-bs4wp        1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-c57ss        1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-cp5ch        1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-tnqvq        1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-z2p49        1/1     Running   0          39m
kube-prometheus-stack-prometheus-node-exporter-zzqp7        1/1     Running   0          39m
prometheus-kube-prometheus-stack-prometheus-0               3/3     Running   1          39m
thanos-compactor-7576dcbcfc-6pd4v                           1/1     Running   0          38m

kubectl -n monitoring get ingress
NAME                                   CLASS   HOSTS                                                   ADDRESS                                                                         PORTS     AGE
kube-prometheus-stack-thanos-gateway   nginx   thanos-sidecar.thanos.teks-tg.clusterfrak-dynamics.io   k8s-ingressn-ingressn-95903f6102-d2ce9013ac068b9e.elb.eu-west-3.amazonaws.com   80, 443   40m
```

我们的 TLS querier 应该能够查询 observee 集群的指标了。看看它们的行为：

```
k -n monitoring logs -f thanos-tls-querier-observee-query-687dd88ff5-nzpdh

level=info ts=2021-02-23T15:37:35.692346206Z caller=storeset.go:387 component=storeset msg="adding new storeAPI to query storeset" address=thanos-sidecar.thanos.teks-tg.clusterfrak-dynamics.io:443 extLset="{cluster=\"pio-thanos-observee\", prometheus=\"monitoring/kube-prometheus-stack-prometheus\", prometheus_replica=\"prometheus-kube-prometheus-stack-prometheus-0\"}"
```

所以这个 querier pod 可以查询我的另一个集群。如果看 web UI，我们可以看到 store：

```
kubectl -n monitoring port-forward thanos-tls-querier-observee-query-687dd88ff5-nzpdh 10902
```

很好，但我只有一个 store！记得我们说过 querier 可以层层堆叠。在 observer 集群里我们有标准的 HTTP querier，像架构图里那样可以查询其他组件。

```
kubectl -n monitoring port-forward thanos-query-7c74db546c-d7bp8 10902
```

这里可以看到所有加入到我们中央 querier 的 store：

- observer 集群本地的 thanos sidecar
- 我们的 storegateway（一个对应远端 observee 集群，一个对应本地 observer 集群）
- 本地 TLS querier，它能够查询 observee 的 sidecar

### 在 Grafana 中可视化

最后我们可以到 Grafana 看看默认的 Kubernetes dashboard 是如何被改造成兼容多集群的。

### 结论

Thanos 是一个确实复杂的系统，活动部件很多。我们没有深入讲这里涉及的具体自定义配置，因为那会占用太多篇幅。

我们在 [tEKS](https://github.com/particuleio/teks) 仓库里为 AWS 提供了一份相当完整的实现，它把许多复杂度（主要是 mTLS 部分）抽象掉了，同时允许大量定制。你也可以把我们的 [`terraform-kubernetes-addons`](https://github.com/particuleio/terraform-kubernetes-addons/tree/main/modules/aws) 模块作为独立组件使用。我们计划将来支持其他云厂商。欢迎通过这两个项目任一仓库的 GitHub Issues 联系我们。

根据你的基础设施与需求，可能有许多种 Thanos 实现适合你。

如果你想更深入 Thanos，可以看官方 [`kube-thanos`](https://github.com/thanos-io/kube-thanos) 仓库，以及他们关于[跨集群通信的建议](https://thanos.io/tip/operating/cross-cluster-tls-communication.md/)。

当然，我们也很乐意帮你搭建云原生监控栈，联系邮箱 [contact@particule.io](mailto:contact@particule.io) 🙂

你每天也可以在 CNCF/Kubernetes 的 Slack 频道找到我们。

---

## 总结

- 这套架构的骨架可以概括成一句话：**写路径全走对象存储，查路径全走 gRPC**。两侧解耦之后，保留期由 bucket 的生命周期策略决定，而不是由 Prometheus 的磁盘大小决定。
- `compactor` 的单例属性是最容易被忽略的运维约束：它不能水平扩展，所以一个 bucket 只能有一个实例在同一时刻工作；跨区域部署时要确认它对着正确的 region，否则压缩与降采样都不会生效。
- sidecar 的 2 小时窗口意味着「几乎无状态」不等于「无状态」：节点故障仍会丢最近 2 小时数据，HA 与分片是 Prometheus 层的问题，Thanos 不负责补这块。
- 跨集群查询的信任链条必须成对配置：observee 侧 Ingress 用 `auth-tls-verify-client: on` 校验客户端证书并信任 observer 的 CA，observer 侧 querier 用该 CA 签发的证书连接；同时 `backend-protocol: GRPC` 不能漏，否则 nginx 会按 HTTP/1 解析 gRPC 帧而失败。
- storegateway 是「按 bucket 一个」的：observee 的 bucket 在 eu-west-3，observer 在 eu-west-1，查询历史数据会产生跨区域流量，成本和延迟都要提前算。
- 适用边界：这套方案适合「集群数量会持续增长、且需要长保留」的场景；如果只有一两个集群、保留期在两周内，自建 Thanos 的复杂度（尤其是 mTLS 与 querier 堆叠）大概率不划算。
