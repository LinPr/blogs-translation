# Kubernetes 什么时候会重启你的 Pod，什么时候不会

> 原文标题：When Kubernetes restarts your pod — And when it doesn’t
> 原文链接：https://www.cncf.io/blog/2026/03/17/when-kubernetes-restarts-your-pod-and-when-it-doesnt/
> 发布日期：2026-03-17
> 原文作者：Shamsher Khan（项目维护者）

---

## 核心要点

- 「Pod 重启了」在生产环境里其实指四件不同的事，用 Pod UID 是否变化就能一眼分清：UID 变了是**重建**（restartCount 归零），UID 没变才是**容器重启**（restartCount +1）。
- kubelet **只 watch Pod spec**，不 watch ConfigMap、Secret 或 Istio CRD；spec 没变 kubelet 就不会动，这一条解释了绝大多数「配置为什么没生效」的排查。
- 同一份 ConfigMap 有两种行为：`envFrom` 方式下环境变量在 `execve()` 时被复制进进程内存、永久冻结；volume 方式下 kubelet 靠 `..data` 符号链接原子替换，不重启容器就能换掉内容。
- 热更新首次写入触发的是 `IN_CREATE` 而不是 `IN_MODIFY`，所以监听**目录**才对，监听文件会完全错过——这就是 nginx 默认不会因 ConfigMap 变化而重载的原因。
- Kubernetes 1.35 GA 的原地 resize 让 CPU/内存调整无需重建 Pod，但内存的 `resizePolicy` 默认是 `NotRequired`，不显式声明就会「扩容成功但 JVM 堆还是旧值」。
- 排除法：restartCount 递增且 UID 不变 = CrashLoop；restartCount 为 0 且 UID 变了 = 滚动更新；ImagePullBackOff 期间旧 Pod 会被保留到新 Pod 健康为止。

## 导读

这篇是少数把「重启」这个词拆到可操作粒度的文章。它不讨论要不要重启，而是先问：你要的到底是换进程，还是换 Pod 对象？答案收敛到一条判据——Pod UID 变没变。围绕这条判据，文章把 ConfigMap、镜像更新、原地 resize、Istio 路由、Stakater Reloader 五个高频场景逐一过了一遍，每个场景都附了可复现的实验证据和容易踩的坑。读完你会拿到一张能在凌晨两点的事故里直接照着走的决策表，以及一个更重要的判断习惯：先分清机制，再决定动作。

---

*一份对照 Kubernetes 1.35 GA 验证过的生产内部机制指南*
配套仓库：[github.com/opscart/k8s-pod-restart-mechanics](https://github.com/opscart/k8s-pod-restart-mechanics)

### 术语问题

工程师说「Pod 重启了」的时候，其实在说四件不同的事。搞错这一点，会写出错误的 runbook，也会在 on-call 时做出错误决策。

| **术语** | **Pod UID 变化？** | **Pod IP 变化？** | **Restart 计数** |
| --- | --- | --- | --- |
| **容器重启**（同一个 Pod 内进程重启） | 否 | 否 | +1 |
| **Pod 重建**（滚动更新、drain） | 是 | 是 | 重置为 0 |
| **原地 resize（1.35 GA）— CPU** | 否 | 否 | 0 |
| **原地 resize（1.35 GA）— 内存（RestartContainer 策略）** | 否 | 否 | +1 |

**实用判据：** Pod UID 变了吗？变了——那是重建，不是容器重启，restart 计数会归零。没变——还是同一个 Pod 对象，只是里面的容器进程重启了。

{{< figure src="/images/posts/cncf/1433-when-kubernetes-restarts-your-pod-and-when-it-doesnt/01-restart-taxonomy.svg"
    caption="两种「重启」的判据：Pod UID 变化即为重建（restartCount 归零），UID 不变才是同一 Pod 内的容器重启（restartCount +1）。" >}}

### 核心洞见：kubelet 到底在 watch 什么

**kubelet watch 的是 Pod spec**——不是 ConfigMap，不是 Secret，也不是 Istio 的 CRD。只要 Pod spec 没变，kubelet 就永远不会被触发。仅这一条事实，就解释了生产环境里大多数「为什么我的配置没更新」的排查。

mutating admission webhook 可以在创建时刻改动 Pod spec，但在准入之后永远不行——它们无法在创建之后触发容器重启。

### 决策矩阵

| **变更** | **容器重启？** | **Pod 重建？** | **自动？** |
| --- | --- | --- | --- |
| **容器镜像** | 是 | 是 | 是——Deployment 控制器 |
| **环境变量（任何来源）** | 是 | 否 | 需手动 rollout |
| **ConfigMap — volume 挂载** | 由应用决定 | 否 | 部分——应用必须监听 inotify |
| **ConfigMap — envFrom** | 是 | 否 | 需手动 rollout |
| **Secret — volume 挂载** | 由应用决定 | 否 | 部分——应用必须监听 inotify |
| **Secret — envFrom** | 是 | 否 | 需手动 rollout |
| **Projected ServiceAccount token** | 从不 | 否 | 是——kubelet 自动轮转 |
| **CPU resize（K8s 1.35+）** | 从不 | 否 | 手动 patch |
| **内存 resize（K8s 1.35+）** | 取决于 resizePolicy | 否 | 手动 patch |
| **Istio VirtualService / DestinationRule** | 从不 | 否 | 是——xDS 推送 |
| **NetworkPolicy** | 从不 | 否 | 是——CNI agent |
| **Service ports** | 从不 | 否 | 是——kube-proxy |
| **RBAC** | 从不 | 否 | 是——API server |
| **节点 drain / 驱逐** | 是 | 是 | 是——自动 |

下面的流程图把同一张矩阵翻译成一条决策路径，凌晨两点排障时可以直接照着走。

*原文此处附有一张完整决策流程图，把同一张矩阵翻译成一条可以照着走的路径：这次变更到底要不要重启 Pod？*

## 场景 1：ConfigMap——为什么同一个变更会有两种行为

*原文此处附有一张 ConfigMap 对比图：环境变量型 Pod 冻结，volume 型 Pod 通过 kubelet 替换符号链接自动同步。*

**环境变量模式**（`envFrom` / `valueFrom`）：内核在 `execve()` 时把环境变量复制进 `/proc/<pid>/environ`。那块内存归进程所有——没有任何外部系统能修改它。你更新 ConfigMap，kubelet 看不到 Pod spec 变化，什么都不做。进程会无限期保留旧值。

**Volume 挂载模式**：kubelet 通过原子性的符号链接切换来同步，而不是写文件：

```
/etc/config/
├── ..2025_12_19_11_30_00/   ← 新的数据目录（kubelet 创建）
│   └── APP_COLOR            ← "red"
├── ..data ─────────────────▶ ..2025_12_19_11_30_00/  ← 符号链接被原子替换
└── APP_COLOR ──────────────▶ ..data/APP_COLOR
```

*符号链接的替换产生的是 `..data` 上的 `IN_CREATE` 事件——而不是文件上的 `IN_MODIFY`。监听某个已打开文件描述符上 `IN_MODIFY` 的应用会完全错过这次变化。这就是为什么不做显式 inotify 处理时，nginx 不会因为 ConfigMap 变化而自动重载。*

### 实验证据（配套仓库中的 01-configmap/）

```
ConfigMap 更新：APP_COLOR blue → red

Pod A（env var）：      APP_COLOR=blue  ← 冻结，restart 计数：0
Pod B（volume mount）： APP_COLOR=red   ← 自动同步，restart 计数：0
```

### 正确的 inotify 姿势——监听目录，而不是文件

```
watcher.Add(filepath.Dir(configPath))  // 监听 /etc/config/ —— 能捕获 IN_CREATE
// watcher.Add(configPath)             // 会完全错过符号链接替换

for event := range watcher.Events {
    if event.Op&fsnotify.Create == fsnotify.Create {
        reloadConfig()
    }
}
```

{{< figure src="/images/posts/cncf/1433-when-kubernetes-restarts-your-pod-and-when-it-doesnt/02-configmap-two-paths.svg"
    caption="同一份 ConfigMap 的两条落地路径：env var 在进程启动时被复制进内存、无法外部修改；volume 挂载靠 kubelet 原子替换 ..data 符号链接，事件是 IN_CREATE 而非 IN_MODIFY。" >}}

## 场景 2：镜像更新——重建、容器重启与 CrashLoop 的区别

这三种情况的表象很接近，但本质完全不同：

### 成功的镜像更新——Pod 被重建

```
之前：Pod UID aaa-bbb, IP 10.244.1.5, nginx:1.25, restarts: 0
之后：Pod UID xxx-yyy, IP 10.244.1.6, nginx:1.27, restarts: 0
                ↑ UID 变了 —— 这是重建，不是容器重启
```

*原文此处附有一张滚动更新流程图，展示新的 ReplicaSet 创建、Pod 重建，以及旧 RS 为了回滚而保留。*

### ImagePullBackOff——旧 Pod 受到保护

```
旧 Pod：Running           ← Kubernetes 让它保持存活
新 Pod：ImagePullBackOff  ← 卡住，新 Pod 健康之前旧 Pod 永不被杀
```

### CrashLoopBackOff——同一个 Pod，restart 计数攀升

```
Pod UID：      aaa-bbb  ← 没变
Restart 计数： 0 → 1 → 2 → 3  ← 同一个 Pod 对象，容器在反复崩溃
```

**诊断规则：** restart 计数攀升且 UID 不变 = 崩溃循环。restart 计数为 0 且 UID 变新 = 滚动更新。

**StatefulSet 提示：** StatefulSet 的 Pod 在镜像变更时同样会被重建，但序号身份（pod-0、pod-1）与 PVC 绑定会被保留。容器重启的语义与 Deployment 完全一致——身份的持久化并不意味着容器在原地重启。

## 场景 3：原地资源 resize（K8s 1.35 GA）

K8s 1.35 让原地 Pod resize 正式 GA（kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-pod-resize-ga）。CPU 和内存都可以在不重建 Pod 的情况下调整——UID 与 IP 永不改变。原地 resize 是否可用取决于 CRI 与节点操作系统支持；已在 containerd 1.7+ 与 Linux cgroups v2 上验证。

**容器**会发生什么，取决于你显式定义的 `resizePolicy`：

```
resizePolicy:
- resourceName: cpu
  restartPolicy: NotRequired      # 更新 cgroup 配额，进程不动
- resourceName: memory
  restartPolicy: RestartContainer # 容器在同一个 Pod 内重启
```

### 实验证据（05-resource-resize/ —— 需要 K8s 1.35+）

```
CPU resize 200m → 500m（NotRequired）：
  UID: d7c99204  IP: 10.244.0.7  Restarts: 0  ← 全部未变

内存 resize 256Mi → 512Mi（RestartContainer）：
  UID: d7c99204  IP: 10.244.0.7  Restarts: 1
       ↑ 同一个 Pod    ↑ 同一个 IP   ↑ 这是我们的策略选择，不是 K8s 强制的
```

*重要：内存的默认 `resizePolicy` 是 `NotRequired`。如果你不写，内存 resize 会静默更新 cgroup 而不重启容器——于是你的 JVM 堆还停留在旧的大小。对内存一定要显式定义 `resizePolicy`。*

> 💡 **译注**：「改了 limit 但堆没变」是原地 resize 最典型的坑，根因在于 limit 与「进程实际看到的上限」是两件事。JVM 在启动时按当时的 cgroup limit 算 `-Xmx`（或按 `MaxRAMPercentage` 推导），之后 cgroup 怎么改它都不会重算。所以对内存这类**启动时一次性读取**的资源，`RestartContainer` 往往是更符合直觉的选择；而对 CPU 这种**运行时持续生效**的配额，`NotRequired` 才能真正做到零中断——`NotRequired` 不是「更安全」，只是「不重启」。

### 如何应用

```
kubectl patch pod my-pod -n my-namespace \
  --subresource resize \
  -p '{"spec":{"containers":[{"name":"app","resources":{
    "requests":{"cpu":"250m","memory":"128Mi"},
    "limits":{"cpu":"500m","memory":"256Mi"}
  }}]}}'
# 注意：不要加 --type=merge —— 与 --subresource resize 一起会触发校验错误
```

## 场景 4：Istio 路由——通过 xDS 实现零重启

Istio 的 VirtualService 与 DestinationRule 变更从不会触发容器重启。Istiod 与每个 Envoy sidecar 之间维持一条持久的双向 gRPC 流——路由更新在毫秒级被推送、在内存中替换，不碰 Pod、不写文件。

### 实验证据（配套仓库中的 04-istio-routing/）

```
四个 Pod。三次路由变更：
  100% v1  →  80/20 灰度  →  100% v2

Restart 计数：变更前 0 0 0 0 / 变更后 0 0 0 0
Pod 存活时长：三次变更全程未变。
```

## 场景 5：Stakater reloader——把手工步骤自动化

当应用通过环境变量消费 ConfigMap 时，每次更新都得有人跑一次 `kubectl rollout restart`。Reloader 用 Kubernetes 的 watch 事件把这个步骤自动化——检测近乎实时，不是轮询。

```
metadata:
  annotations:
    reloader.stakater.com/auto: "true"
```

*生产环境的坑：默认的 Helm 安装使用 `watchGlobally=false`——Reloader 只 watch 自己所在的 namespace。其他 namespace 里打了注解的 Deployment 会被静默忽略，不报任何错。始终用 `watchGlobally=true` 安装。*

```
helm install reloader stakater/reloader \
  --namespace reloader \
  --set reloader.watchGlobally=true
```

### 实验证据（配套仓库中的 07-stakater-reloader/）

```
ConfigMap 已更新。没有手动执行 kubectl rollout restart。

新 Pod 的 APP_MESSAGE："Hello from OpsCart v2 — auto reloaded!"
滚动式的容器重启被自动触发。
```

### 当热重载出问题时

热重载并不总是比容器重启更安全。有两种失败模式值得了解：

### 语义上非法的配置被静默接受

文件更新了，inotify 处理器触发了，没有报错——但新配置里有个逻辑错误。Pod 通过了健康检查，然后带着坏配置跑了好几个小时。带坏配置的容器重启会立刻、响亮地失败；带坏配置的热重载则安静地、延迟地失败。

**缓解措施：** 在原子替换之前校验配置。

### Envoy 静默拒绝 xDS 推送

Istiod 推送了一份 RouteConfiguration，其中引用了一个尚未传播到位的 cluster。Envoy 拒绝它，继续使用旧的路由规则。没有任何 Pod 事件发生。**缓解措施：** 监控 `pilot_xds_push_errors`，并使用 `istioctl proxy-status`。

### 可观测性：每个运维都该会的三条命令

```
# 1. 是容器重启还是 Pod 重建？看 UID 有没有变
kubectl get pod <pod> -o custom-columns=\
  "NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP,RESTARTS:.status.containerStatuses[0].restartCount"

# 2. Pod 上的事件
kubectl describe pod <pod> | grep -A 20 "Events:"

# 3. 原地 resize 的状态
kubectl get pod <pod> -o jsonpath='{.status.resize}'
```

### 结论

容器重启是有破坏性的，但它诚实——失败模式立刻可见。热重载则优先保证可用性，把失败推迟、变细微。两种策略都成立，选择应该是有意识的。

目标不是把重启自动化得更快，而是理解得足够深：只有当进程确实需要去死的时候才触发容器重启，其余情况用别的机制解决。

配套仓库：github.com/opscart/k8s-pod-restart-mechanics

*作者：Shamsher Khan —— 资深 DevOps 工程师、IEEE 高级会员。* [*https://OpsCart.com*](https://opscart.com/)

*本文改编自早前发表于 OpsCart.com 的版本，经授权在此重新发布。*

## 总结

- **先分机制，再选动作**：遇到「重启了」先查 Pod UID。UID 变了是重建（控制器新建对象、restartCount 归零），UID 没变才是容器重启（restartCount 递增）。诊断方向错了，后面所有排查都是白费。
- **kubelet 的视野只有 Pod spec**：ConfigMap、Secret、Istio CRD 的变更本身不构成触发条件。这也是为什么「配置改了没生效」在 90% 的情况下不是 bug，而是设计。
- **volume 挂载的自动同步是个半成品**：kubelet 确实把新内容换了进去，但应用得自己监听目录才能感知；监听文件、监听 `IN_MODIFY` 都会错过。热重载能力是应用的责任，不是 Kubernetes 的。
- **热重载不是免费的可用性**：它把「立刻暴露的失败」换成「延迟暴露的失败」。语义错误与 xDS 拒绝是两种典型表现——前者需要配置校验，后者需要监控推送错误。
- **内存 resize 必须显式声明策略**：默认 `NotRequired` 会让 cgroup 变了而进程内的上限没变，对 JVM 这类启动时读一次限制的运行时尤其危险。
- **一句话概括**：让进程在该死的时候死，其余时候用更便宜、更精确的机制去改它。
