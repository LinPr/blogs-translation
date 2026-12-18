# 用 Tempo Operator 简化 Kubernetes 中 Grafana Tempo 实例的管理

> 原文标题：Simplify managing Grafana Tempo instances in Kubernetes with the Tempo Operator
> 原文链接：https://grafana.com/blog/simplify-managing-grafana-tempo-instances-in-kubernetes-with-the-tempo-operator/
> 发布日期：2023-07-29

---


## 核心要点

- Tempo 支持多种对象存储来保存 trace，例如 Amazon S3、Azure Storage 与 Google Cloud Storage
- 你也可以使用任何 S3 兼容的对象存储，例如 MinIO
- 它会创建并管理所有所需的对象、暴露指标，并支持升级集群中的 Tempo 实例
- 源码：<https://github.com/grafana/tempo-operator
- 文档：https://grafana.com/docs/tempo/latest/setup/operator/

## 导读

*[Andreas Gerstmayr](https://www.andreasgerstmayr.at/) 是 Red Hat 的软件工程师。他致力于用 Tempo 与 OpenTelemetry 简化 OpenShift 上现代分布式追踪技术栈的部署与运维。*（全文分 5 个小节展开。）

---

我使用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 大约半年了，我喜欢它的一个地方是：Tempo 只需要对象存储来保存[追踪数据](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)，这在云环境与本地环境都很容易搭建。另一个出色的特性是 [TraceQL](https://grafana.com/blog/2023/02/07/get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/?pg=blog&plcmt=body-txt)，它让你能用强大的查询语言搜索相关 trace。

现在，设想你是一位忙碌的系统管理员，想在 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 集群里搭建 Tempo。尽管你读过了 [Tempo 文档](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt)，也知道 Tempo 极其灵活，但你还是被大量配置项与部署选项淹没了。

我带来一个好消息：这个问题有解了！

我的团队最近在做的一件事就是新的 Tempo operator，它简化了在 Kubernetes 上部署 Tempo 技术栈。它会创建并管理所有所需的对象、暴露指标，并支持升级集群中的 Tempo 实例。本文中，我会带你走一遍安装流程。

## 什么是 Tempo operator？

如果你熟悉 Kubernetes，你可能知道 Kubernetes operator 通过创建并管理一个新的 Custom Resource 来扩展 Kubernetes API。类似地，Tempo operator 创建了一个新的 `TempoStack` 自定义资源。就像 Kubernetes 的 Deployment 会创建一个或多个 Pod 一样，一个 `TempoStack` 实例会创建以[微服务模式](https://grafana.com/docs/tempo/latest/setup/deployment/?pg=simplify-managing-grafana-tempo-instances-in-kubernetes-with-the-tempo-operator&plcmt=in-text)管理 Tempo 集群所需的所有对象（Deployment、StatefulSet、Service、ConfigMap 等）。

operator 持续观察集群，并把当前状态收敛到 `TempoStack` 对象所定义的期望状态。operator 相较于其他部署方式（manifest 文件、Helm chart）的突出之处在于，它能对变化（例如高负载）做出动态反应，并执行动作（例如增加某个组件的副本数）。

下面这张图示意了 operator 与它所管理对象之间的层级关系：

```
  ┌──────────────────────────────────────────────────────────┐
  │  Tempo Operator（Deployment，监听 TempoStack 变化）       │
  └───────────────────────────┬──────────────────────────────┘
                              │ reconcile：读取期望状态
                              │ 对比集群实际状态，逐步收敛
  ┌───────────────────────────▼──────────────────────────────┐
  │  TempoStack（自定义资源，你写的 yaml 只有 8 行）           │
  │    spec.storage.secret: tempo-storage                    │
  │    spec.storageSize:    2Gi                              │
  └───────────────────────────┬──────────────────────────────┘
                              │ operator 展开成下面这些
        ┌─────────────┬───────┴───────┬─────────────┬──────────────┐
        ▼             ▼               ▼             ▼              ▼
  ┌───────────┐ ┌───────────┐  ┌───────────┐ ┌───────────┐ ┌───────────┐
  │distributor│ │ ingester  │  │  querier  │ │query-     │ │ compactor │
  │ (Deploy)  │ │(StatefulSet)│ │ (Deploy) │ │frontend   │ │ (Deploy)  │
  └───────────┘ └───────────┘  └───────────┘ └───────────┘ └───────────┘
        └─────────────┴───────────────┴─────────────┴──────────────┘
                              │ 共同引用
                     ┌────────▼─────────┐
                     │ Secret: S3 凭证  │
                     │ MinIO / S3 / GCS │
                     └──────────────────┘

  你维护 1 个 CR，operator 维护 N 个对象。
```

> 💡 **译注**：文中提到的「operator 与其他部署方式（manifest / Helm）的差别」值得展开，因为这是选择 operator 的唯一理由：
>
> | 方式 | 你交付什么 | 谁来收敛状态 | 能对变化反应吗 |
> |------|-----------|-------------|---------------|
> | 裸 manifest | 一堆静态 yaml | 没有人（kubectl apply 一次就结束） | 不能 |
> | Helm chart | 模板 + values | 只有 `helm upgrade` 那一刻 | 不能（除非重新 upgrade） |
> | Operator | 一个自定义资源 | **常驻的 controller 循环** | 能——可读负载、可调副本、可滚动升级 |
>
> 关键在于最后一行：Helm 是「渲染 → 应用 → 退出」，Operator 是「一直看着」。所以升级 Tempo 组件、给 ingester 加副本、某个 StatefulSet 掉了自动拉起来这类「运行期决策」才能交给它。文中后面提到的 self-healing 也属于这一类。
>
> 代价也要清楚：自定义资源是**平台特定的**，你的 yaml 从此只能给装了该 operator 的集群用；而且 operator 本身也需要升级。换句话说，你把复杂度从「运维 Tempo」转移到了「运维 operator」。

## 安装 operator

*注意：以下步骤在 Kubernetes v1.26.3 与 OpenShift v4.12 上测试过。*

安装 operator 的一种方式是通过 [Operator Lifecycle Manager](https://olm.operatorframework.io/)。要这么做，请访问 [OperatorHub 上的 tempo-operator 页面](https://operatorhub.io/operator/tempo-operator)并按安装说明操作。

另一种方式是直接把 Kubernetes manifest 应用到集群。这要求集群里已安装 cert-manager。如果还没有，请按 [cert-manager 安装说明](https://cert-manager.io/docs/installation/)操作。完成这一步后，运行以下命令安装 Tempo operator：

```bash
kubectl apply -f https://github.com/grafana/tempo-operator/releases/latest/download/tempo-operator.yaml
```

你可以通过列出 operator 命名空间中的 Pod 来验证安装（通过 manifest 安装时是 `tempo-operator-system`）：

```bash
$ kubectl -n tempo-operator-system get pod
NAME                                         READY   STATUS    RESTARTS   AGE
tempo-operator-controller-7cd46dcd4-gs47m    2/2     Running   0          14s
```

## 设置对象存储

Tempo 支持多种对象存储来保存 trace，例如 [Amazon S3](https://aws.amazon.com/s3/)、[Azure Storage](https://learn.microsoft.com/en-us/azure/storage/) 与 [Google Cloud Storage](https://cloud.google.com/storage)。你也可以使用任何 S3 兼容的对象存储，例如 [MinIO](https://min.io/docs/minio/kubernetes/upstream/index.html)。

这个例子里我们使用 MinIO 作为存储。运行以下命令在 `minio` 命名空间里搭建一个基础 MinIO 实例。（它仅供测试用途。）

```bash
kubectl apply -f https://raw.githubusercontent.com/grafana/tempo-operator/41d57e9ec1f78bc9789d3cf55241b2fed2faa269/minio.yaml
```

下一步，我们配置对对象存储的访问：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: tempo-storage
type: Opaque
stringData:
  endpoint: http://minio.minio:9000
  bucket: tempo
  access_key_id: tempo
  access_key_secret: supersecret
```

## 部署 Tempo 集群

最后一步是配置一个 Tempo 集群。下面这份 manifest 会创建一个基础、开箱即用的集群：

```yaml
apiVersion: tempo.grafana.com/v1alpha1
kind: TempoStack
metadata:
  name: tempostack1
spec:
  storage:
    secret:
      name: tempo-storage
      type: s3
  storageSize: 2Gi
```

你可以观看你那崭新的 Tempo 集群被创建出来：

```bash
kubectl get pod -l app.kubernetes.io/instance=tempostack1 --watch
```

运行以下命令确认所有 Pod 与 Service 都已创建并就绪：

```bash
$ kubectl get pod,svc -l app.kubernetes.io/instance=tempostack1
NAME                                                     READY   STATUS    RESTARTS   AGE
pod/tempo-tempostack1-compactor-75dc75d565-jxzrh         1/1     Running   0          84s
pod/tempo-tempostack1-distributor-64d486d5b6-smwhb       1/1     Running   0          84s
pod/tempo-tempostack1-ingester-0                         1/1     Running   0          84s
pod/tempo-tempostack1-querier-7f95f8dbf5-hhvmh           1/1     Running   0          84s
pod/tempo-tempostack1-query-frontend-5c49496898-fbldg    1/1     Running   0          84s

NAME                                              TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)                      AGE
service/tempo-tempostack1-compactor               ClusterIP   10.109.222.156   <none>        7946/TCP,3200/TCP            84s
service/tempo-tempostack1-distributor             ClusterIP   10.109.177.3     <none>        4317/TCP,3200/TCP            84s
service/tempo-tempostack1-gossip-ring             ClusterIP   None             <none>        7946/TCP                     84s
service/tempo-tempostack1-ingester                ClusterIP   10.98.10.112     <none>        3200/TCP,9095/TCP            84s
service/tempo-tempostack1-querier                 ClusterIP   10.102.129.172   <none>        7946/TCP,3200/TCP,9095/TCP   84s
service/tempo-tempostack1-query-frontend          ClusterIP   10.110.69.170    <none>        3200/TCP,9095/TCP            84s
service/tempo-tempostack1-query-frontend-discovery ClusterIP  None             <none>        3200/TCP,9095/TCP,9096/TCP   84s
```

## 发送 trace 并配置 Grafana

现在该把 trace 送进 Tempo 了。你只需要把应用、[Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 或 OpenTelemetry collector 指向下面这个地址，通过 gRPC 发送 OTLP trace：

```
tempo-tempostack1-distributor.default.svc.cluster.local:4317
```

要生成示例 trace，你可以创建下面这个 Job：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: generate-traces
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: tracegen
        image: ghcr.io/grafana/xk6-client-tracing:v0.0.2
        env:
        - name: ENDPOINT
          value: tempo-tempostack1-distributor.default.svc.cluster.local:4317
```

[我们来配置 Grafana 以查看 trace](https://grafana.com/docs/grafana/latest/datasources/tempo/?pg=blog&plcmt=body-txt)。

在 Grafana 中进入 **Data source** 设置页，点击 **Add new data source**，选择 Tempo，并在 URL 字段输入 `http://tempo-tempostack1-query-frontend.default.svc.cluster.local:3200`。点击 **Save & test** 按钮后，你应该会看到 **"Data source is working"** 的信息框。现在到 Explore 页面，选中刚创建的 Tempo 数据源，开始用 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 查询 Tempo 吧！

数据流的完整路径如下：

```
  应用 / Grafana Agent / OTel Collector
              │ OTLP gRPC :4317
              ▼
  ┌────────────────────────┐
  │ distributor            │  按 traceID 哈希分片
  └───────────┬────────────┘
              │
  ┌───────────▼────────────┐
  │ ingester（StatefulSet）│  在内存中拼装完整 trace
  │  + WAL（本地磁盘）      │  周期性 flush 成 block
  └───────────┬────────────┘
              │ 写出 block
  ┌───────────▼────────────┐
  │ 对象存储（S3/MinIO/GCS）│  ← 唯一的持久化依赖
  └───────────┬────────────┘
              │ 读取
  ┌───────────▼────────────┐
  │ querier ◀── query-frontend  ◀── Grafana :3200
  └────────────────────────┘       （TraceQL 查询）

  注意：写入走 distributor，查询走 query-frontend，
        两个入口是分开的 Service。
```

# 等等，还有更多！

Tempo operator 还支持以下特性：

#### 资源限制

整体的资源 requests 与 limits 可以在 TempoStack CR 中指定，operator 会把其中一部分分配给每个组件（例如 ingester 通常比 query-frontend 组件需要更多 CPU）。

#### 多租户

多个租户的 trace 可以存储在同一个 Tempo 集群中。

#### Jaeger UI

operator 可以部署一个 Jaeger UI 容器，并通过 Ingress 暴露它。

#### 指标

operator 会暴露自身的指标，并可为 Prometheus operator 创建 ServiceMonitor，从而抓取每个 Tempo 组件的指标。

#### mTLS

Tempo 组件之间的通信可以通过 mTLS 加密保护。

# 展望

我希望 Tempo operator 能让系统管理员与 SRE 更容易在生产环境运行 Tempo 集群——把升级、设置资源限制、配置指标与告警、配置 mTLS 这类运维任务委托给 operator。我们在持续改进这个 operator，并计划在未来加入更多自愈（self-healing）能力。

想了解更多关于 Tempo operator 的信息？看看这些资源：

- **源码：**<https://github.com/grafana/tempo-operator>
- **文档：**[https://grafana.com/docs/tempo/latest/setup/operator/](https://grafana.com/docs/tempo/latest/setup/operator/?pg=simplify-managing-grafana-tempo-instances-in-kubernetes-with-the-tempo-operator&plcmt=in-text)
- **OperatorHub：**<https://operatorhub.io/operator/tempo-operator>
- **Grafana 社区 Slack：**[#tempo-operator](https://grafana.slack.com/archives/C0414EUU39A)

*想与社区分享你的 Grafana 故事与仪表盘？给我们来信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- Tempo 支持多种对象存储来保存 trace，例如 Amazon S3、Azure Storage 与 Google Cloud Storage
- 你也可以使用任何 S3 兼容的对象存储，例如 MinIO
- 它会创建并管理所有所需的对象、暴露指标，并支持升级集群中的 Tempo 实例

**行文脉络**

- 什么是 Tempo operator？
- 安装 operator
- 设置对象存储
- 部署 Tempo 集群
- 发送 trace 并配置 Grafana

*（本段由正文结构与核心要点自动整理。）*
