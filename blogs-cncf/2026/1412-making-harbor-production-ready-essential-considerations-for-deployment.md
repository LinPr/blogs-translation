# 让 Harbor 达到生产就绪：部署时的关键考量

> 原文标题：Making Harbor production-ready: Essential considerations for deployment
> 原文链接：https://www.cncf.io/blog/2026/02/24/making-harbor-production-ready-essential-considerations-for-deployment/
> 发布日期：2026-02-24
> 原文作者：Dhruv Tyagi、Daniel Jiang（Broadcom）

---

## 核心要点

- **高可用先做多副本**：`core`、`jobservice`、`portal`、`registry`、`trivy` 各自 `replicas: 3`，前面由 Ingress（如 Traefik）+ cert-manager 提供统一入口和证书。
- **内置 PostgreSQL 不适合生产**：单实例即单点、无法独立扩缩容、备份与升级被绑在 chart 生命周期里；应换成 Patroni / CloudNativePG 或托管数据库，通过 `database.type: external` 接入。
- **Redis 同样要外置**：用 Redis Sentinel / Redis Cluster 或托管服务，`redis.type: external`，并把 `tlsOptions.enable` 打开。
- **安全靠三件事**：全链路 TLS（`expose.tls` + `internalTLS`）、LDAP/OIDC 对接企业身份、Trivy 扫描加 Cosign/Notation 验签，并在项目级别强制只允许已签名镜像部署。
- **监控有现成开关**：各组件在 `8001/metrics` 暴露 Prometheus 指标，用 ServiceMonitor 抓取；业务指标走 exporter，抓取间隔放宽到 60s。
- **审计日志可从 v2.13.0 起重定向**：把「认证失败」这类事件转发到第三方 syslog，无需自己写日志管道。

## 导读

Harbor 装起来不难——难的是把它变成「镜像挂掉也不影响 CI/CD」的基础设施。这篇文章假设你已经用 Helm 把 Harbor 装进了 Kubernetes，然后逐条过一遍生产化必须补的功课：多副本与共享存储、把内置 PostgreSQL 和 Redis 换成外部高可用实例、TLS 与镜像签名、Prometheus 监控与集中日志、以及 Ingress/DNS/代理这类网络细节。文中绝大部分改动都落在 `values.yaml` 上，个别几处（ServiceMonitor 对象）需要单独 apply；配置片段可以直接照抄。它不讲原理，讲的是「上线前逐项打勾」的清单。

---

[Harbor](https://goharbor.io/) 是一个开源容器镜像仓库，用策略和基于角色的访问控制（RBAC）来保护制品，确保镜像经过漏洞扫描、并以可信身份签名。想了解 Harbor 是什么、以及如何在虚拟机（VM）和 Kubernetes（K8s）上部署它，可以看这个系列的[第 1 篇](https://www.cncf.io/blog/2025/12/08/harbor-enterprise-grade-container-registry-for-modern-private-cloud/)和[第 2 篇](https://www.cncf.io/blog/2025/12/08/harbor-enterprise-grade-container-registry-for-modern-private-cloud/)。

部署 Harbor 本身很直接，但要让它在生产环境跑得住，就需要认真考虑几个关键方面。这篇文章列出这些关键因素，帮你把 Harbor 实例做成健壮、安全、可扩展的生产系统。

本文以「在 Kubernetes 上通过 Helm 部署 Harbor」为基准，只针对这种部署形态给建议。

## 1. 高可用（HA）与可扩展性

对生产环境来说，单点故障是不可接受的——尤其当这个仓库要为开发和生产的应用集中存放、分发镜像与制品时。因此为 Harbor 做高可用至关重要，涉及以下几个关键点：

- **用 Ingress 暴露服务：** 在 Harbor 实例前面配置一个 Ingress controller 类型的 Kubernetes Service（例如 Traefik），高效分发进来的流量，并提供统一入口；证书管理交给 cert-manager。在 `values.yaml` 里这样写：

```
expose:
  type: ingress
  tls:
    enabled: true
    certSource: secret 
  ingress:
    hosts:
      core: harbor.yourdomain.com
    annotations:
      # Specify your ingress class
      kubernetes.io/ingress.class: traefik
      # Reference your ClusterIssuer (e.g., self-signed or internal CA)
      cert-manager.io/cluster-issuer: "harbor-cluster-issuer"
```

`values.yaml` 的位置可以参考[上一篇博客](https://www.cncf.io/blog/2026/01/05/deploying-harbor-on-kubernetes-using-helm/)。

- **使用多个 Harbor 实例：** 在 `values.yaml` 里给关键组件（`core`、`jobservice`、`portal`、`registry`、`trivy`）提高副本数，以获得冗余。

```
core:
  replicas: 3
jobservice:
  replicas: 3
portal:
  replicas: 3
registry:
  replicas: 3
trivy:
  replicas: 3

# While not strictly for the HA of the registry itself, consider increasing exporter replicas for robust monitoring availability
exporter:
  replicas: 3

# Optionally, if using Ingress, consider increasing the Nginx replicas for improving Ingress availability
nginx:
  replicas: 3
```

{{< figure src="/images/posts/cncf/1412-making-harbor-production-ready-essential-considerations-for-deployment/01-ha-topology.svg"
    caption="Harbor 生产化部署形态：Ingress 承接唯一入口，core / registry / jobservice / portal 各自多副本，把无状态层变成可随意重建的一层。" >}}

**配置共享存储：** 持久化数据要配置 Kubernetes StorageClass 和 PersistentVolume，指向共享存储方案，例如 vSAN 或分布式文件系统。在 `values.yaml` 里这样指定：

```
persistence:
  enabled: true
  resourcePolicy: "keep"
  persistentVolumeClaim:
    registry:
      #If left empty, the kubernetes cluster default storage class will be used
      storageClass: "your-storage-class"
    jobservice:
      storageClass: "your-storage-class"
    database:
      storageClass: "your-storage-class"
    redis:
      storageClass: "your-storage-class"
    trivy:
      storageClass: "your-storage-class"
```

- **启用数据库高可用（PostgreSQL）：** 虽然 Harbor 自带内置 PostgreSQL，但它不适合生产环境，原因有三：

1. **缺少高可用：** Harbor Helm chart 默认的内置 PostgreSQL 通常是单实例，这本身就是单点故障。那个数据库 Pod 一挂，整个 Harbor 实例就不可用。

2. **扩展性受限：** 嵌入式数据库不是为独立扩缩容设计的。Harbor 用量增长后，你可能撞上数据库性能瓶颈，而要解决它几乎必然要打断 Harbor 自己。

3. **生命周期管理复杂：** 在应用的 Helm chart 里直接管理一个有状态数据库的备份、时间点恢复、打补丁和升级，比用专用数据库方案复杂得多、也更容易出错。

因此建议在 Kubernetes 里部署一个高可用 PostgreSQL 集群（例如用 Patroni 或 CloudNativePG 的 Helm chart），或者直接使用集群外的托管数据库服务。把 Harbor 指向这个高可用数据库，修改 `values.yaml`：

```
database:
  type: "external"
  external:
    host: "192.168.0.1"
    port: "5432"
    username: "user"
    password: "password"
    coreDatabase: "registry"
    # If using an existing secret, the key must be "password"
    existingSecret: ""
    # "disable" - No SSL
    # "require" - Always SSL (skip verification)
    # "verify-ca" - Always SSL (verify that the certificate presented by the
    # server was signed by a trusted CA)
    # "verify-full" - Always SSL (verify that the certification presented by the
    # server was signed by a trusted CA and the server host name matches the one
    # in the certificate)
    sslmode: "verify-full"
```

**实现 Redis 高可用：** 在 Kubernetes 里部署一个高可用 Redis 集群（例如用 Redis Sentinel 或 Redis Cluster 的 Helm chart），或者使用托管的 Redis 服务。修改 `values.yaml` 里的 `redis.type` 和连接信息，让 Harbor 连到这个高可用 Redis：

```
redis:
  type: external
  external:
    addr: "192.168.0.2:6397"
    sentinelMasterSet: ""
    tlsOptions:
      enable: true
    username: ""
    password: ""
```

> 💡 **译注**：原文这里的端口写的是 `6397`，Redis 的默认端口是 `6379`，看着像手误。照抄配置前请按自己实例的实际端口确认——Harbor 启动时会直接连接失败，报的是 core 组件 CrashLoopBackOff，而不是「端口写错」这种明确提示，排查时容易绕远路。

把第 1 节的依赖按「能重建」和「不能重建」分开看，四层结构会更清楚：

{{< figure src="/images/posts/cncf/1412-making-harbor-production-ready-essential-considerations-for-deployment/02-layers.svg"
    caption="生产化的四层依赖：上面两层可以随时重建，前提是共享存储与外部有状态服务不成为新的单点。" >}}

## 2. 安全最佳实践

安全对任何生产系统都是第一位的，对容器镜像仓库尤其如此。

**启用 TLS/SSL**：务必为所有 Harbor 组件开启 TLS/SSL。

```
expose:
  tls:
    enabled: true
    certSource: auto # change to manual if using cert-manager
    auto:
      commonName: ""
internalTLS:
  enabled: true
  strong_ssl_ciphers: true
  certSource: "auto"
  core:
    secretName: ""
  jobService:
    secretName: ""
  registry:
    secretName: ""
  portal:
    secretName: ""
  trivy:
    secretName: ""
```

**配置认证与授权：** 用 Harbor 支持的认证与授权机制来管理对 Harbor 资源的访问。Harbor 部署完成后，按官方配置指南对接企业身份提供方，例如 LDAP 或 OIDC：[配置 LDAP/Active Directory 认证](https://goharbor.io/docs/2.14.0/administration/configure-authentication/ldap-auth/) 或 [配置 OIDC 提供方认证](https://goharbor.io/docs/2.14.0/administration/configure-authentication/oidc-auth/)。

**启用漏洞扫描：** 确认 `values.yaml` 里漏洞扫描是开启的。Harbor 默认使用 Trivy，请在 Helm chart 中核实它的启用状态与配置。

```
trivy:
 enabled: true
```

**启用内容信任**：Harbor 支持多种内容信任机制来保证制品完整性。现代 OCI 制品签名推荐用 **Cosign** 和 **Notation**。在 Harbor UI 或通过 Harbor API 在项目级别强制执行部署安全策略，只允许经过验证的镜像被部署——这样只有受信任、带密码学签名的镜像才能上线。

- **保持定期升级：** 定期更新 Harbor Helm chart 和底层的 Kubernetes 组件，以获取最新的安全补丁和缺陷修复，用 `helm upgrade` 完成。

- **自动化用 robot 账号：** CI/CD 流水线这类自动化场景应使用 robot 账号（服务账号），而不是个人凭据。这样 robot 账号只持有完成该任务所需的最小权限，作用域受控。
- **细粒度审计日志：** 从 Harbor v2.13.0 起，支持把审计日志中的特定事件重定向出去。例如可以配置「认证失败」事件，把它转发到第三方 syslog 端点。

## 3. 存储考量

高效可靠的存储直接决定 Harbor 的性能与稳定性。

- **选择合适的存储类型：** 定义与底层基础设施匹配的 Kubernetes StorageClass（例如 `nfs-client`、`aws-ebs`、`azure-disk`、`gcp-pd`）。在 `values.yaml` 里这样设置：

```
persistence:
  enabled: true
  resourcePolicy: "keep"
  imageChartStorage:
    #Specify storage type: "filesystem", "azure", "gcs", "s3", "swift", "oss"
    type: ""
    #Configure specific storage type section based on the selected option
```

- **估算存储容量：** 根据预期的镜像数量与大小、以及你定义的保留策略，仔细计算存储需求，并在 `values.yaml` 里配置 PersistentVolumeClaim 的大小。

- **做好备份与恢复：** 为 Harbor 的全部数据制定完整的备份策略。Kubernetes 原生方案可以考虑 **Velero**，用来备份 PersistentVolume 和 Kubernetes 资源；对象存储则用云厂商的备份机制或外部备份方案。恢复流程要定期演练。

- **配置并执行垃圾回收：** 配置好 Harbor 的垃圾回收（garbage collection）并定期执行。可以在 Harbor UI 里设定自动运行的调度，清理不再使用的 blob，有效回收存储空间。

## 4. 监控与告警

主动的监控与告警能在问题影响用户之前发现并处理它。

**采集完整指标：** 部署 Prometheus 并配置它抓取 Harbor 各组件的指标。Harbor Helm chart 在 `values.yaml` 里暴露了 Prometheus 兼容端点。用 Grafana 做可视化。

```
metrics:
  enabled: true
  core:
    path: /metrics
    port: 8001
  registry:
    path: /metrics
    port: 8001
  jobservice:
    path: /metrics
    port: 8001
  exporter:
    path: /metrics
    port: 8001
  serviceMonitor:
    enabled: true
    # This label ensures the prometheus operator picks up these monitors
    additionalLabels:
      release: kube-prometheus-stack

# Example Service Monitor objects:

# Harbor Core (API and Auth Performance)
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: harbor-core
  labels:
    app: harbor
    release: kube-prometheus-stack
spec:
  selector:
    matchLabels:
      app: harbor
      component: core
  endpoints:
  - port: metrics # Defaults to 8001
    path: /metrics
    interval: 30s

# Harbor Exporter (Business Metrics)
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: harbor-exporter
  labels:
    app: harbor
    release: kube-prometheus-stack
spec:
  selector:
    matchLabels:
      app: harbor
      component: exporter
  endpoints:
  - port: metrics
    path: /metrics
    interval: 60s # Scraped less frequently as these are high-level stats
```

- **集中式日志：** 在 Kubernetes 里部署集中式日志方案，例如 ELK 栈（Elasticsearch、Logstash、Kibana），或者 Grafana 配合 Fluentd/Fluent Bit。

- **配置关键告警：** 在 Prometheus（Alertmanager）或 Grafana 里为关键事件设置告警规则，例如组件故障、资源使用率过高（CPU/内存接近 limit）、存储将满、漏洞扫描失败、未授权访问尝试。阈值按你的生产需求确定。

## 5. 网络配置

网络配置得当，Harbor 各组件之间、以及外部客户端与 Harbor 之间才能顺畅通信。

- **配置 Ingress 或负载均衡与 DNS 解析：** 如前所述，部署 Kubernetes Ingress controller 或 LoadBalancer 把 Harbor 暴露到外部，并确保 DNS 记录指向负载均衡器的 IP 地址。

- **设置代理（如适用）：** 如果 Harbor 组件需要通过企业代理访问外部资源，在 `values.yaml` 里配置代理。要注意 `proxy.components` 字段显式声明了哪些 Harbor 组件（例如 `core`、`jobservice`、`trivy`）会用这些代理设置做对外通信。

```
proxy:
  httpProxy:
  httpsProxy:
  noProxy: 127.0.0.1,localhost,.local,.internal
  components:
    - core
    - jobservice
    - trivy
```

- **分配足够带宽：** 确保 Kubernetes 集群底层网络与节点有足够带宽应对镜像推送和拉取的峰值。同时监控运行 Harbor Pod 的节点上的网络 I/O。

## 结语

认真处理上面这些点，你就能把基础版 Harbor 部署升级成一个健壮、安全、高可用的生产级容器镜像仓库。这样一来，Harbor 才能真正成为云原生基础设施的基石，支撑苛刻的开发与生产工作流。从实现高可用和严格的安全措施，到优化存储、建立主动监控，每一步都在让这套制品管理系统更有韧性、更高效。

继续阅读 cncf.io 上的 Harbor 博客系列：

[Blog 1 – Harbor: Enterprise-grade container registry for modern private cloud](https://www.cncf.io/blog/2025/12/08/harbor-enterprise-grade-container-registry-for-modern-private-cloud/)

[Blog 2 – Deploying Harbor on Kubernetes using Helm](https://www.cncf.io/blog/2026/01/05/deploying-harbor-on-kubernetes-using-helm/)

---

## 总结

- **先定「不可重建」的那一层**：无状态组件多副本只是必要条件，PostgreSQL、Redis、blob 存储才是可用性的实际下界；这三者任一为单实例，多副本就只是把故障面放大。
- **`persistence.resourcePolicy: "keep"` 要显式写上**：它决定 `helm uninstall` 之后 PVC 是否被一并删除——生产环境里这条配置直接对应「误操作会不会丢镜像」。
- **扫描与签名是两件事**：Trivy 解决「镜像里有没有已知漏洞」，Cosign/Notation 解决「这个镜像是不是我们签的」；原文建议在项目级别同时强制，缺一项都挡不住供应链攻击。
- **监控分两层频率**：core/registry/jobservice 走 30s 抓取（接口耗时、认证失败这类要快），exporter 的业务统计走 60s 即可，避免高频聚合查询给数据库添压力。
- **网络三件套别漏**：Ingress 或 LoadBalancer 决定流量怎么进来、DNS 决定客户端能不能解析到、`proxy.components` 决定哪些组件出网走代理——漏掉代理配置时，典型症状是 Trivy 拉不到漏洞库、扫描任务一直 pending。
- 一句话概括：Harbor 的生产化不是把副本数调大，而是把「有状态的东西」全部移出 chart 的生命周期，再用 Ingress、TLS、扫描、监控把这层壳包起来。
