# 顶级的 Kubernetes（K8s）排障技巧 —— 第 2 部分

> 原文标题：Top Kubernetes (K8s) Troubleshooting Techniques – Part 2
> 原文链接：https://www.cncf.io/blog/2025/09/19/top-kubernetes-k8s-troubleshooting-techniques-part-2/
> 发布日期：2025-09-19

---

## 核心要点

- PVC 卡在 **Pending** 的根因高度集中在三类：StorageClass 配置错误或不存在、缺 provisioner、集群容量不足；`kubectl describe pvc` 的 **Events** 段几乎总能直接给出答案。
- Events 是「发生了什么」的时间线，**Audit Log 是「谁做的」**——后者默认关闭，必须配置 `audit.k8s.io/v1` 的 Policy 才能采集。
- Kubernetes 有三种 probe：**liveness** 失败重启容器、**readiness** 失败摘流量、**startup** 为慢启动应用争取时间；配置示例里 startup 给到 `30 × 5 = 150` 秒。
- **ephemeral container** 让生产环境的活体调试不需要重启 Pod，`kubectl debug` 还可复制 Pod 或进入节点。
- 节点级排障用 `kubectl debug node/<name>` 起特权 Pod，再 `chroot /host` 访问宿主机文件系统与 `systemctl`/`journalctl`。
- 进阶调试的价值在于「不碰生产负载也能拿到低层细节」，减少猜测与停机时间。

## 导读

这是 Kubernetes 排障系列的第二篇，接续第 1 部分继续往深水区走。四个主题各解决一类真实故障：存储（PVC 一直 Pending）、审计（到底是谁删了 Pod）、可视化（Dashboard 用来发现模式）、以及活体调试（不重启就进容器看现场）。文章给的都是可以直接粘贴执行的命令与完整 YAML，其中 probe 三件套的配合关系和 `kubectl debug` 的三种侵入程度最值得细读。如果你的集群已经过了「能跑起来」的阶段、开始为间歇性故障和误操作买单，这篇正好补上那部分。

---

在我们系列的第 1 部分里，我们探讨了能帮助 DevOps 工程师有效诊断并解决常见集群与应用问题的核心 Kubernetes 排障技巧。然而 Kubernetes 环境本身很复杂，总有更多东西值得挖掘。

在这一第 2 部分里，我们会更深入一些排障策略，覆盖进阶技巧与真实场景，帮你节省时间并避免停机。无论你面对的是持续的 Pod 失败、网络问题还是集群配置错误，这些技巧都会给你足够的知识，让你更有底气地应对 Kubernetes 的挑战。

## Kubernetes 存储排障：解决 PVC Pending 错误

*PersistentVolumeClaim（PVC）Pending* 状态是 Kubernetes 里常见的存储问题，会导致应用无法访问持久化数据。它通常由 StorageClass 配置错误、缺少 volume provisioner、或集群可用存储不足引起。

#### 步骤 1：检查 PV 与 PVC 状态

先列出所有命名空间下的 PersistentVolume（PV）与 PersistentVolumeClaim（PVC）。这条命令给出它们的状态、访问模式、容量，以及是否已绑定的总览：

```
kubectl get pv,pvc --all-namespaces
```

#### 步骤 2：排查挂载问题

要进一步调查卡在 *Pending* 状态的未绑定 PVC，用下面这条命令：

```
kubectl describe pvc
```

看输出底部的 **Events** 区段。它通常能揭示根因，例如：

- 没有匹配的 `PersistentVolume` 可用
- StorageClass 不匹配
- 容量不足
- 缺少 provisioner（原文为 "Missing provisioned"）

#### 步骤 3：核对 StorageClass

StorageClass 写错或不存在是常见元凶。列出所有可用的 StorageClass：

```
kubectl get storageclass
```

然后 describe 某一个，查看 provisioner、parameters 等细节：

```
kubectl describe storageclass
```

确认你的 PVC 引用的是有效且配置正确的 StorageClass。如果指定的 provisioner 不存在或拼写错误，卷就无法完成供给。

#### 步骤 4：常见错误与解决

假设你定义了一个 PVC，引用名为 `fast-ssd` 的 StorageClass，但它一直供给失败。执行：

```
kubectl describe pvc my-data-pvc
```

你可能会看到类似这样的错误：

```
Warning  ProvisioningFailed  3m    persistentvolume-controller

storageclass.storage.k8s.io "fast-ssd" not found
```

现在列出所有可用的 StorageClass 来确认：

```
kubectl get storageclass
```

如果 `fast-ssd` 不存在，但 `gp2` 或 `standard` 存在，就把 PVC 改到有效的类上。

下图把这条排查链路按顺序串起来：

{{< figure src="/images/posts/cncf/1299-top-kubernetes-k8s-troubleshooting-techniques-part-2/01-pvc-pending-flow.svg"
    caption="PVC Pending 的四步收敛：先看状态，再读 describe 的 Events，最后核对 StorageClass 的 provisioner 是否存在。" >}}

> 💡 **译注**：`ProvisioningFailed` 事件里的报错字符串比 PVC 的 Phase 有用得多——`Pending` 只是个状态，而 Events 会告诉你到底卡在「找不到 StorageClass」「找不到匹配 PV」还是「provisioner 报错」。这也是为什么排障顺序应该是「先 describe 再看配置」，而不是一上来就改 YAML：一个拼写错误和一个容量不足，在 Phase 字段上长得一模一样。

## 7. 使用事件与审计日志：做系统级深度分析

Kubernetes 提供两个强大的调试工具：事件（events）与审计日志（audit logs）。它们帮你追踪发生了什么、什么时候发生的、为什么发生，为根因分析提供一条系统活动的时间线。

#### 步骤 1：理解 Kubernetes Events

Kubernetes 里的事件记录集群内部正在发生什么。你可以列出所有命名空间的事件，并按创建时间排序，让最新活动落在底部。这有助于把问题与最近的系统行为关联起来。

*如需更全面地了解 Kubernetes 如何跨节点与集群处理日志，可参阅我们的* [*Kubernetes logging*](https://middleware.io/blog/kubernetes-logging/) *完整指南。*

按时间排序查看全部事件：

```
kubectl get events --all-namespaces 
--sort-by='.metadata.creationTimestamp'
```

只筛选某个时间点之后发生的事件：

```
kubectl get events 
--field-selector='lastTimestamp>2023-10-01T10:00:00Z'
```

只看 Warning 类型的事件（这类事件往往预示潜在问题）：

```
kubectl get events --field-selector type=Warning
```

你也可以用 `--watch` 标志实时监控事件。当你正在排障、希望立刻观察部署或修改资源之后发生了什么时，这很有用：

```
kubectl get events --watch
```

如果你在调查某个特定的 pod、deployment 或 service，可以把事件过滤到只关注那个对象。例如：

```
kubectl get events --field-selector involvedObject.name=my-pod
```

如果你遇到 Pod 无法被调度的情况，可以把事件过滤到 reason 为 "FailedScheduling"。这会显示 Kubernetes 为什么无法把 Pod 放到节点上，比如资源不足或亲和性冲突：

```
kubectl get events --field-selector reason=FailedScheduling
```

#### 步骤 2：用审计日志做深度排障

事件帮你理解「正在发生什么」，而审计日志让你在 API 层面看到**谁做了什么**——这对安全调查或追踪管理操作至关重要。

审计日志默认不开启。要启用它们，你必须配置审计策略（audit policy）。下面是一份示例审计策略，为 pods、services、deployments 等核心资源捕获详细日志：

```
apiVersion: audit.k8s.io/v1

kind: Policy

rules:

- level: RequestResponse

  resources:

  - group: ""

    resources: ["pods", "services"]

  - group: "apps"

    resources: ["deployments", "replicasets"]

- level: Request

  resources:

  - group: ""

    resources: ["configmaps", "secrets"]
```

配置完成后，审计日志能帮你追查这类问题：

```
{

  "kind": "Event",

  "apiVersion": "audit.k8s.io/v1",

  "level": "RequestResponse",

  "auditID": "4d2c8b7a-f3e1-4b2a-9c8d-1e3f5a7b9c2d",

  "stage": "ResponseComplete",

  "requestURI": "/api/v1/namespaces/production/pods/web-app-7d4b8c9f-xyz",

  "verb": "delete",

  "user": {

    "username": "admin@company.com",

    "groups": ["system:authenticated"]

  },

  "sourceIPs": ["192.168.1.100"],

  "userAgent": "kubectl/v1.28.0",

  "objectRef": {

    "resource": "pods",

    "namespace": "production",

    "name": "web-app-7d4b8c9f-xyz"

  },

  "responseStatus": {

    "code": 200

  },

  "requestReceivedTimestamp": "2024-01-15T10:30:00.000Z",

  "stageTimestamp": "2024-01-15T10:30:00.123Z"

}
```

启用审计日志后，日志会显示这些关键细节：

- 哪个用户发起了 API 请求
- 来自哪个 IP 地址
- 使用的 HTTP 动词（如 GET、POST、DELETE）
- 受影响的资源（如 pod、deployment）
- 操作的时间戳
- 请求是否成功

**示例：** 一条审计日志可能显示某个 pod 在某个具体时间、被某个具体的管理员用户、从某个 IP 地址删除。当你诊断由误操作或未授权变更引发的问题时，这种透明度至关重要。

## 8. 使用 Kubernetes Dashboard 与可视化工具

虽然 `kubectl` 这类命令行工具提供了强大的集群检查能力，但可视化工具能简化集群管理，尤其是在需要从 metrics、logs、events 中识别模式的时候。

#### 步骤 1：Kubernetes Dashboard 概览

Kubernetes Dashboard 是一个基于 Web 的界面，让你以可视化方式管理集群资源。它提供对 deployments、资源用量、日志与事件的详细洞察，让诊断问题不再需要连续敲多条 CLI 命令。

出于安全考虑，生产环境默认不安装 Dashboard。不过你可以手动部署：

**1. 部署 Dashboard：执行下面的命令应用推荐配置：**

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes/dashboard/v2.7.0/aio/deploy/recommended.yaml
```

**2. 创建一个用于访问的 service account。**

```
kubectl create serviceaccount dashboard-admin -n kubernetes-dashboard

kubectl create clusterrolebinding dashboard-admin --clusterrole=cluster-admin --serviceaccount=kubernetes-dashboard:dashboard-admin
```

**3. 生成访问 Token：**

```
kubectl create token dashboard-admin -n kubernetes-dashboard
```

部署完成后，Dashboard 让你可以：

- 随时间监控 CPU 与内存用量
- 把事件时间线可视化
- 浏览 Kubernetes 资源之间的关系
- 直接在浏览器里流式查看应用日志

**示例场景：**

假设你的应用出现间歇性失败。Dashboard 可能显示 CPU 使用尖峰与这些失败时间吻合，而事件日志显示 Pod 正在被 OOMKilled。这类模式靠肉眼比对图形比读原始 CLI 日志容易得多。

## 9. 实施健康检查与探针

Kubernetes 里的健康检查作用类似例行体检，帮助尽早发现问题，确保一切按预期运行。

Kubernetes 用*探针（probes）*来监控应用容器的健康与可用性。这些探针让集群能发现问题并在必要时采取自动动作，比如重启容器或停止流量路由。

#### 理解 Readiness 与 Liveness 探针

Kubernetes 提供三种类型的探针，各自在维持容器健康上扮演特定角色：

1. Liveness Probe：检查容器是否仍在运行。如果连续失败，Kubernetes 会重启容器。
2. Readiness Probe：检查容器是否已准备好接收流量。如果失败，容器会被临时从 service endpoints 中移除。
3. Startup Probe：在其他探针启动之前，给容器额外时间完成启动逻辑。这对启动时间较长的应用很有用。

**示例：同时配置三种探针**

下面是一个把三种探针组合进同一个 deployment 的配置示例：

```
apiVersion: apps/v1

kind: Deployment

metadata:

  name: web-application

spec:

  replicas: 3

  selector:

    matchLabels:

      app: web-application

  template:

    metadata:

      labels:

        app: web-application

    spec:

      containers:

      - name: web-app

        image: my-app:v1.2.3

        ports:

        - containerPort: 8080

        # Startup probe - gives the app time to initialize

        startupProbe:

          httpGet:

            path: /health/startup

            port: 8080

          initialDelaySeconds: 10

          periodSeconds: 5

          timeoutSeconds: 3

          failureThreshold: 30  # 30 * 5 = 150 seconds to start

          successThreshold: 1

        # Liveness probe - restarts container if unhealthy

        livenessProbe:

          httpGet:

            path: /health/live

            port: 8080

          initialDelaySeconds: 30

          periodSeconds: 10

          timeoutSeconds: 5

          failureThreshold: 3

          successThreshold: 1

        # Readiness probe - removes from service if not ready

        readinessProbe:

          httpGet:

            path: /health/ready

            port: 8080

          initialDelaySeconds: 5

          periodSeconds: 5

          timeoutSeconds: 3

          failureThreshold: 3

          successThreshold: 1

        resources:

          requests:

            memory: "256Mi"

            cpu: "250m"

          limits:

            memory: "512Mi"

            cpu: "500m"
```

**这些探针如何配合工作**

- Startup Probe：最先被检查。它每 5 秒运行一次，最多允许 150 秒让应用完成初始化数据库、加载配置等启动任务。这段时间内其他探针处于暂停状态。
- Liveness Probe：startup 探针成功后，liveness 探针接管。它确保容器保持健康。如果连续三次检查失败，Kubernetes 会自动重启容器。
- Readiness Probe：它确保容器已准备好处理进来的流量。如果检查失败（例如数据库临时不可用），Kubernetes 会临时把该 Pod 从负载均衡中移除，但不重启它。

{{< figure src="/images/posts/cncf/1299-top-kubernetes-k8s-troubleshooting-techniques-part-2/02-probe-lifecycle.svg"
    caption="探针的接管关系：startup 未通过前另两个探针被暂停，通过后 liveness 与 readiness 并行生效，但失败后的动作不同。" >}}

## 10. 进阶调试技巧

标准的 Kubernetes 调试方法能处理日常的多数问题，但有时候需要更进阶的手段，尤其是在诊断复杂性能瓶颈、意外的[应用行为](https://middleware.io/blog/what-is-application-performance-monitoring/)，或基础工具无法解析的深层网络问题时。

#### 步骤 1：用临时容器（ephemeral container）做活体调试

临时容器是一种强大的方式，可以在不重启 Pod、不改变其状态的前提下排障运行中的应用。它们让你把一个调试容器临时注入到运行中的 Pod 里，非常适合停机不可接受的生产调试。

例如，在一个运行中的 Pod 里启动一个基础调试容器：

```
kubectl debug -it --image=busybox --target=
```

要带上特定的调试工具（如 bash、curl、dig），可以用 Ubuntu 这类镜像：

```
kubectl debug database-pod -it --image=ubuntu --target=postgres -- bash
```

### 实战示例：网络问题调查

设想你的 Web 应用正遭遇间歇性连通问题。你可以挂上一个带网络工具的调试容器，比如 `netshoot`：

```
kubectl debug web-app-7d4b8c9f-xyz -it --image=nicolaka/netshoot --target=web-app
```

在调试容器内部，我们现在可以检查网络连通性：

```
ping database-service

nslookup database-service
```

在调试容器内部，你可以执行多种诊断：

**检查服务连通性**：

```
ping database-service

nslookup database-service
```

**测试端口是否开放**：

```
telnet database-service 5432
```

**查看网络接口**：

```
ip addr show

ss -tuln
```

**验证 DNS 解析**：

```
dig database-service.default.svc.cluster.local
```

**监控网络流量**：

```
tcpdump -i any port 5432
```

**查看运行中的进程**：

```
ps aux
```

**以及检查文件系统：**

```
ls -la /app/

cat /app/config.yaml
```

这种在活体环境中的调试，能精确定位那些只在真实生产条件下才会出现的问题。

#### 步骤 2：用 `kubectl debug` 应对更广的场景

`kubectl debug` 命令除临时容器外，还支持更进阶的操作：

**创建一个完整的 Pod 调试副本**：

```
kubectl debug web-app-7d4b8c9f-xyz --copy-to=web-app-debug --image=ubuntu --set-image=web-app=ubuntu -- sleep 1d
```

你也可以用相同的配置、不同的镜像创建一个新 Pod：

```
kubectl exec -it web-app-debug -- bash
```

**在节点级别调试**：你可以在某个节点上启动一个特权 Pod，调查节点级问题：

```
kubectl debug node/worker-node-1 -it --image=ubuntu
```

在这个特权容器内部，你可以访问宿主机的文件系统与服务：

```
chroot /host bash

systemctl status kubelet

journalctl -u kubelet -f
```

**添加 profiling 容器做性能分析**：

如果你在排查 CPU profiling 或内存泄漏，一个带 Go 或其他 profiling 工具的容器会有帮助：

```
kubectl debug web-app-7d4b8c9f-xyz -it --image=golang:1.21 --target=web-app
```

下图按「影响范围」排列这三种入口，从最小侵入到最大视野：

{{< figure src="/images/posts/cncf/1299-top-kubernetes-k8s-troubleshooting-techniques-part-2/03-debug-modes.svg"
    caption="kubectl debug 的三种入口：临时容器注入活 Pod、copy-to 复制副本、node/<name> 进入节点，代价与视野同步放大。" >}}

**为什么这些技巧重要**

进阶调试的意义不只是多几条命令，而是拥有灵活性——在不影响生产负载的前提下拿到低层细节。借助临时容器、节点级访问以及完整的 Pod 复制，你几乎可以在任何问题发生的现场、带上上下文完成排障，把猜测和停机时间压到最低。

> 💡 **译注**：临时容器真正的威力在于它共享目标容器的 **PID namespace**（`--target` 指定）与网络命名空间——这意味着 `ps aux` 能看到业务进程、`ss -tuln` 看到的是同一个网络栈、`tcpdump` 抓的是同一块网卡。这解决了「精简镜像里没有 shell 和工具」这个长期痛点：不用为了排障给生产镜像装一堆东西，也不用把 Pod 重启一遍换镜像。

### 结语

高效地排障 Kubernetes，关键在于知道何时、以及如何用对调试手段。`kubectl`、events 与 audit logs 这类工具是日常调试的基石。但把它们与一个专门的 [Kubernetes 可观测性](https://middleware.io/blog/kubernetes-observability/)平台结合起来，能进一步提升可见性、[缩短 MTTR](https://middleware.io/blog/how-to-reduce-mttr/)（平均解决时间），让整个 Kubernetes 环境的运行更顺畅。

---

## 总结

- **排障顺序比工具更重要**：PVC 先 `describe` 读 Events 再看配置，Pod 先看事件再看探针，跳步的代价是反复改 YAML 却打不中根因。
- **Events 与 Audit Log 是两种互补的时间线**：前者回答「系统发生了什么」，后者回答「谁在 API 层做了什么」，后者必须显式配置 audit policy 才有数据。
- **三种探针不能互相替代**：startup 解决慢启动，liveness 解决僵死，readiness 解决「暂时不该接流量」；把 readiness 换成 liveness 会让一次数据库抖动变成全员重启。
- **调试手段按侵入程度分级**：ephemeral container → `--copy-to` 副本 → `node/<name>` 特权 Pod，先试侵入小的，确认需要再看节点。
- **Dashboard 适合发现模式，不适合定位精度**：它擅长把 CPU 尖峰和 OOMKilled 事件对上，但精确到某个对象的状态仍得回到 CLI。
- 一句话：这些技巧的共同点是「先观测、再动手」，把有限的变更次数留给真正的修复。

