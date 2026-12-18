# 7 个常见的 Kubernetes 坑（以及我是怎么学会避开的）

> 原文标题：7 Common Kubernetes Pitfalls (and How I Learned to Avoid Them)
> 原文链接：https://kubernetes.io/blog/2025/10/20/seven-kubernetes-pitfalls-and-how-to-avoid/
> 发布日期：2025-10-20

---

## 核心要点

- 前两个坑源于同一件事：Kubernetes 的默认行为是乐观的。不设 `resources.requests` 时调度器把 Pod 当零需求，堆到同一节点引发争抢；不设 `limits` 则单个 Pod 可能吃掉别人的内存直到被 OOM killer 杀掉。
- 不定义探针时，只要容器进程没退出，Kubernetes 就认为它「running」——应用卡死、启动未完成都会被当成健康。
- 只靠 `kubectl logs` 排障是脆弱的：日志存在节点本地磁盘，容器被删除、驱逐或节点重启后可能被轮转掉、永久丢失。
- dev 与 prod 用完全相同的 manifest 会出问题，应该用 kustomize overlay 拆分环境差异，敏感数据走 ConfigMap / Secret（可配 Sealed Secrets）；集群也不会自动清理无人使用的资源，需要靠统一 label、定期审计与 Kyverno 这类策略自动化兜底。
- 在吃透 Pod 间通信、ClusterIP Service、DNS 与基础 Ingress 之前就上 service mesh 或自定义 CNI，只会让排障更难。
- 安全上最容易犯的错：以 root 运行、用 `latest` tag、关闭 securityContext、滥用 `cluster-admin`；应配合 Pod Security Admission 与镜像版本固定来收敛。

## 导读

这是一篇踩坑清单，作者把自己早期用 Kubernetes 时犯的错整理成七条：资源配置、探针、日志、环境差异、资源残留、网络、安全与 RBAC。每一条都按「坑是什么 → 背景原理 → 怎么避免 → 我的血泪史」四段展开，读起来不累，但覆盖的都是生产环境真会让人半夜爬起来的问题。如果你刚接手一个集群，或者正在排查「Pod 莫名其妙 OOMKilled」「用户报超时但服务日志一切正常」这类问题,这篇可以当检查表用。

---

Kubernetes 既强大又让人抓狂，这早就不是什么秘密。我刚开始接触容器编排时犯的错足够编成一整份踩坑清单。本文梳理我遇到过（或看到别人踩到）的七个大坑，并分享一些避开它们的建议。无论你只是在试试 Kubernetes，还是已经在管理生产集群，希望这些经验能帮你少受点额外的折磨。

## 1. 跳过资源 requests 与 limits

**坑**：在 Pod spec 里不声明 CPU 与内存需求。这通常是因为 Kubernetes 并不强制要求这两个字段，工作负载在没有它们的情况下往往也能启动、也能跑——于是在早期配置或快速迭代的部署周期里，这个遗漏很容易被忽视。

**背景**：
在 Kubernetes 中，资源 requests 与 limits 对集群的高效管理至关重要。requests 确保调度器为每个 Pod 预留适量的 CPU 与内存，保证它有运行所需的资源。limits 则限制 Pod 最多能使用多少 CPU 与内存，防止单个 Pod 过度占用资源、把其他 Pod 饿死。

未设置 requests 与 limits 时：

1. **资源饥饿**：Pod 可能拿到不足的资源，导致性能下降甚至失败。这是因为 Kubernetes 依据 requests 调度 Pod；没有 requests，调度器可能把过多 Pod 放到同一节点，造成资源争抢与性能瓶颈。
2. **资源囤积**：反过来，没有 limits，一个 Pod 可能占用远超其应得的资源，影响同节点上其他 Pod 的性能与稳定性。这可能引发其他 Pod 因可用内存不足而被驱逐，或被 Out-Of-Memory（OOM）killer 杀掉。

### 如何避免：

- 从适中的 `requests` 起步（例如 `100m` CPU、`128Mi` 内存），观察应用表现。
- 监控真实用量并逐步调整数值；[HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) 可以帮你基于指标自动扩缩。
- 用 `kubectl top pods` 或你的日志/监控工具确认自己没有配置过高或过低。

**我的现实检验**：早期我从没想过内存 limits。本地集群上一切看起来都正常。然后在更大的环境里，Pod 一个接一个被 *OOMKilled*。教训记住了。

关于为容器配置资源 requests 与 limits 的详细说明，请参阅 [Assign Memory Resources to Containers and Pods](https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/)（Kubernetes 官方文档的一部分）。

> 💡 **译注**：为什么 requests 缺失会导致「Pod 被堆到同一节点」？因为调度器做的是**装箱**而不是**实测**：它按 `requests` 之和判断节点剩余可分配量，而不是按实际用量。没有 requests，一个 Pod 在调度器眼里就是「零需求」，于是同一节点会被塞进远超其真实承载能力的 Pod 数量，直到实际内存/CPU 打满。这也是「本地集群没事、生产就崩」的典型原因——本地负载轻，塞多少都不显形。

## 2. 低估 liveness 与 readiness 探针

**坑**：部署容器时没有明确定义 Kubernetes 该如何检查它的健康或就绪状态。这通常是因为：只要容器里的进程还没退出，Kubernetes 就认为它是「running」。缺少额外信号时，Kubernetes 会假定工作负载正常——即便里面的应用已经无响应、还在初始化，或已卡死。

**背景**：
liveness、readiness、startup 探针是 Kubernetes 用来监控容器健康与可用性的机制。

- **Liveness 探针**判断应用是否还活着。liveness 检查失败，容器会被重启。
- **Readiness 探针**控制容器是否已准备好接收流量。在 readiness 探针通过之前，容器会被从 Service endpoints 中移除。
- **Startup 探针**用于区分「启动慢」与「真的失败了」。

下图是三种探针的分工：

![startupProbe 只在启动期生效，通过后 readiness 与 liveness 才开始判断；readinessProbe 失败只摘流量不重启，livenessProbe 失败才会重启容器。](/images/posts/kubernetes/681-seven-kubernetes-pitfalls-and-how-to-avoid/01-probes.svg)

### 如何避免：

- 加一个简单的 HTTP `livenessProbe` 去检查健康端点（例如 `/healthz`），让 Kubernetes 能够重启卡死的容器。
- 用 `readinessProbe` 确保应用预热完成之前不会有流量打进来。
- 保持探针简单。过于复杂的检查会导致误报和不必要的重启。

**我的现实检验**：有一次我给一个加载较慢的 Web 服务忘了配 readiness 探针。用户在应用就绪前就访问了它，遇到奇怪的超时，我挠头排查了好几个小时。一个三行的 readiness 探针本可以省下这一天。

关于为容器配置 liveness、readiness 与 startup 探针的完整说明，请参阅官方 Kubernetes 文档中的 [Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)。

## 3. 「看容器日志就行了」（遗言）

**坑**：只依赖 `kubectl logs` 拿容器日志。这通常是因为命令又快又方便，而且很多环境里在开发或早期排障阶段日志确实拿得到。然而 `kubectl logs` 只能取到当前正在运行或刚终止的容器的日志，而那些日志存在节点的本地磁盘上。一旦容器被删除、驱逐或节点重启，日志文件就可能被轮转掉或永久丢失。

### 如何避免：

- **集中化日志**：用 [Fluentd](https://kubernetes.io/docs/concepts/cluster-administration/logging/#sidecar-container-with-a-logging-agent) 或 [Fluent Bit](https://fluentbit.io/) 这类 CNCF 工具汇总所有 Pod 的输出。
- **采用 OpenTelemetry**：获得日志、指标以及（按需的）trace 的统一视图，从而发现基础设施事件与应用行为之间的关联。
- **让日志与 Prometheus 指标配对**：把集群级数据和应用日志放在一起看。如果需要分布式追踪，可以考虑 [Jaeger](https://www.jaegertracing.io/) 这类 CNCF 项目。

**我的现实检验**：第一次因为一次快速重启而丢掉 Pod 日志时，我才意识到单独依赖 `kubectl logs` 有多单薄。从那以后，我给每个集群都配了正经的日志管道，避免错过关键线索。

## 4. 把 dev 和 prod 当成一回事

**坑**：在开发、预发、生产环境部署完全相同的 manifest、使用完全相同的设置。这往往发生在团队追求一致性与复用的时候，却忽略了环境特定因素——流量模式、资源可用性、扩缩需求、访问控制——可能差异很大。缺少定制化，为一个环境优化的配置可能在另一个环境造成不稳定、性能低下或安全缺口。

### 如何避免：

- 使用环境 overlay 或 [kustomize](https://kustomize.io/)，维护一份共享 base，同时为各环境定制 resource requests、副本数或配置。
- 把环境特定配置抽到 ConfigMap 和/或 Secret。可以用 [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets) 这类专门工具管理机密数据。
- 为生产环境的规模做好规划。你的 dev 集群用最小的 CPU/内存大概也能跑，但 prod 可能需要多得多。

**我的现实检验**：有一次我为了「测试」，在一个很小的 dev 环境里把 `replicaCount` 从 2 扩到 10，结果立刻耗尽资源，花了半天收拾残局。呃。

## 5. 让旧东西一直漂着

**坑**：把不再使用或过时的资源——Deployment、Service、ConfigMap、PersistentVolumeClaim——继续留在集群里。这往往是因为 Kubernetes 除非明确指示，否则不会自动删除资源，也没有内置机制追踪归属或过期时间。日积月累，这些被遗忘的对象会消耗集群资源、推高云账单，并造成运维混乱，尤其是当陈旧的 Service 或 LoadBalancer 还在持续转发流量时。

### 如何避免：

- **给所有东西打 label**，标明用途或负责人。这样你可以轻松查出哪些资源已经没人需要。
- **定期审计**集群：跑 `kubectl get all -n <namespace>` 看看实际在跑什么，确认都是合理的。
- **采用 Kubernetes 的垃圾回收**：[K8s 文档](https://kubernetes.io/docs/concepts/workloads/controllers/garbage-collection/)说明了如何自动移除从属对象。
- **借助策略自动化**：[Kyverno](https://kyverno.io/) 这类工具可以在一定时间后自动删除或阻止陈旧资源，或强制执行生命周期策略，让你不必记住每一个清理步骤。

**我的现实检验**：一次黑客松之后，我忘了拆掉一个绑了外部负载均衡器的 `test-svc`。三周后我才意识到，这三周一直在为那个负载均衡器付费。捂脸。

> 💡 **译注**：为什么「打个 label」比「记得清理」更可靠？因为 Kubernetes 的垃圾回收依赖 ownerReference 这类**对象间引用**，而 Label 是唯一能跨资源类型做批量查询的索引。没有统一 label，你就只能用 `kubectl get all` 一屏屏人肉看，而 `get all` 并不包含 ConfigMap、Secret、PVC、PDB 等一大批资源，漏掉是必然的。把 `app`、`owner`、`expires-at` 定为团队强制 label，是成本最低的治理手段。

## 6. 太早上网络深水区

**坑**：在完全理解 Kubernetes 原生网络原语之前，就引入高级网络方案——service mesh、自定义 CNI 插件、多集群通信。这常见于团队在还没掌握核心网络机制（Pod 间通信、ClusterIP Service、DNS 解析、基础 Ingress 流量处理）时，就用外部工具去实现流量路由、可观测性或 mTLS。结果是网络问题更难排查，尤其当 overlay 又引入额外抽象与故障点时。

### 如何避免：

- 从小处开始：一个 Deployment、一个 Service，加一个基于 NGINX 的基础 Ingress controller（例如 Ingress-NGINX）。
- 确保你理解流量如何在集群内流动、服务发现如何工作、DNS 如何配置。
- 只有在确实需要时才上完整 mesh 或高级 CNI 特性——复杂网络是有代价的。

**我的现实检验**：有次我在一个内部小应用上试了 Istio，结果花在调试 Istio 本身上的时间比调试应用还多。最终我退回来，把 Istio 去掉，一切正常了。

## 7. 安全与 RBAC 抓得太松

**坑**：用不安全的配置部署工作负载，例如以 root 用户运行容器、使用 `latest` 镜像 tag、关闭 security context，或分配 `cluster-admin` 这类过宽的 RBAC 角色。这些做法之所以长期存在，是因为 Kubernetes 开箱并不强制严格的安全默认值，这个平台的设计取向是灵活而非有主见。在缺少明确安全策略的情况下，集群会持续暴露于容器逃逸、非授权提权，或因镜像版本未固定而导致的生产环境意外变更等风险。

### 如何避免：

- 用 [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 定义 Kubernetes 内的角色与权限。RBAC 是默认且支持最广的授权机制，但 Kubernetes 也允许使用其他 authorizer。对于更高级或外部的策略需求，可以考虑 [OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/)（基于 Rego）、[Kyverno](https://kyverno.io/)，或用 CEL、[Cedar](https://cedarpolicy.com/) 这类策略语言编写的自定义 webhook。
- 把镜像固定到具体版本（别再用 `:latest` 了！）。这能让你清楚知道实际部署的是什么。
- 研究 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)（或 Kyverno 等方案），强制执行非 root 容器、只读文件系统等要求。

**我的现实检验**：我从没遭遇过重大的安全事故，但听过的警示故事足够多。如果不收紧，出事只是时间问题。

## 最后的想法

Kubernetes 很棒，但它不会读心——你不告诉它你需要什么，它不会自动做对。把这些坑记在心里，能帮你避免大量头疼和浪费时间。错误总会发生（相信我，我犯过不少），但每一次都是更深入理解 Kubernetes 底层工作原理的机会。

如果你想深入，[官方文档](https://kubernetes.io/docs/home/)和[社区 Slack](http://slack.kubernetes.io/)是很好的下一步。当然也欢迎分享你自己的惨痛经历或成功经验——毕竟我们都在同一场云原生冒险里。

**祝你发布顺利！**

---

## 总结

- **前两条是同一类问题**：Kubernetes 的默认行为是「乐观的」——没写 requests 就当零需求，没写探针就当一直健康。所有「本地好好的、生产就崩」的故事，多半能追到这两条。
- **日志必须离开节点**：`kubectl logs` 适合现场看，不适合当留档。Fluent Bit / OpenTelemetry Collector 这类采集端要在集群层面就配好，而不是出事才装。
- **环境差异用 overlay 表达，不要用复制粘贴**：kustomize 的 base + overlay 模型能让你在共享一份配置的同时表达环境差异，避免「prod 的副本数被 dev 的 manifest 覆盖」这类事故。
- **资源清理要自动化**：label + 定期审计是人工兜底，Kyverno / Garbage Collection 才是长期解法。云账单异常往往是这类「忘了删」的累积。
- **网络与安全都遵循同一条建议**：先用原生能力把问题跑通，再考虑引入抽象层。mesh 和复杂策略引擎会增加故障点，而它们本身也需要排障能力。
- 一句话概括：Kubernetes 不会替你做决定，它只是忠实执行你写下的（以及你没写下的）那些默认值。
