# 加固 Kubernetes 部署的最佳实践

> 原文标题：Best practices for securing Kubernetes deployments
> 原文链接：https://www.cncf.io/blog/2023/12/15/best-practices-for-securing-kubernetes-deployments/
> 发布日期：2023-12-15
> 原文作者：Sunny Bhambhani

---

## 核心要点

- **本文聚焦 Pod 与 Deployment 这一层**：通过 `securityContext`、`resources`、`replicas`、`image`、`namespace` 五组字段，把「容器能做什么」压到最小。
- **四个最常用的 `securityContext` 开关**：`allowPrivilegeEscalation: false`、`runAsNonRoot: true`、`readOnlyRootFilesystem: true`、`capabilities: {}`，分别对应提权、root 身份、文件系统可写、Linux capability 四类风险。
- **`securityContext` 可在 Pod 与容器两层设置，容器层的配置覆盖 Pod 层**：适合「Pod 层给默认值、容器层按需覆盖」的写法。
- **`resources.requests` / `resources.limits` 不只是性能问题**：request 决定调度时预留多少资源，limit 决定上限；缺失会让节点超卖，过紧会触发 OOMKill。
- **生产部署避免 `:latest` 或无 tag 的镜像**：否则无法判断在跑哪个版本，也无法可靠回滚。

## 导读

Kubernetes 强大且普及，这两点同时让它成为攻击者的首选目标。这篇文章不做全景式的安全论述，只把范围收在 Pod/Deployment 这一层，逐个列出可以立刻落到 YAML 里的配置项：从禁止提权、非 root 运行、只读根文件系统，到丢弃全部 capability、设置资源上下限、固定镜像 tag、避开 default namespace。每一条都配了可以直接抄的片段，适合当作上线前的自查清单。

---

Kubernetes 虽然是一个强大的容器编排平台，但它的复杂度与普及度也让它成为安全攻击的首要目标。本文将梳理一些加固 Kubernetes 部署、保护应用与数据安全的最佳实践。

*本文只讨论 Pod 或 Deployment 层面的内容；我打算在后续文章中覆盖其他与安全相关的主题。*

下面是一组可以实现上述目标的设置与配置项。

- **securityContext.allowPrivilegeEscalation**
  - `securityContext.allowPrivilegeEscalation` 决定容器的权限是否可以被提升。设为 `true` 时，容器会获得超出默认授予范围的额外权限。
  - 把 `allowPrivilegeEscalation` 设为 `false` 有助于降低权限提升攻击的风险。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      allowPrivilegeEscalation: false

  # Output trimmed
```

- **securityContext.runAsNonRoot**
  - `securityContext.runAsNonRoot` 用于防止容器以 `root` 用户运行，因为那可能是危险的。
  - 当 `runAsNonRoot` 设为 `true` 时，容器会以非 root 用户 ID（UID）启动，而不是默认的 root UID 0。
  - 下面的例子用 `securityContext` 段把 `runAsNonRoot` 设为 `true`。这意味着容器将以非 root UID 启动。
  - 一般建议尽可能以非 root 运行容器，以降低权限提升攻击的风险。但要注意，有些应用需要 root 权限才能正常工作。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      runAsNonRoot: true

  # Output trimmed
```

- **securityContext.readOnlyRootFilesystem**
  - `securityContext.readOnlyRootFilesystem` 用于禁止对容器根文件系统的写访问。
  - 启用并设为 `true` 时，容器的根文件系统会以只读方式挂载，任何写入根文件系统的尝试都会导致运行时错误。
  - 启用它当然能减小攻击面，但要注意这个设置并不适合所有容器/应用，尤其是那些需要写根文件系统才能正常工作的应用。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      readOnlyRootFilesystem: true

  # Output trimmed
```

- **securityContext.runAsUser**
  - Kubernetes 中的 `securityContext.runAsUser` 用于指定运行容器时应使用的用户 ID。
  - 容器默认以 `root` 用户运行，一旦攻击者获得容器访问权，这会带来安全风险。
  - 为降低权限提升攻击的风险，应尽可能以非 root 用户运行容器。
  - 该配置可以在 Pod 和/或容器层级使用；如果设在容器层，它会覆盖 Pod 的配置。

```
  securityContext:
    runAsUser: 1000
  containers:
  - name: webapp
    image: nginx:1.17

  # Output trimmed
```

- **securityContext.runAsGroup**
  - `securityContext.runAsGroup` 指定容器主进程运行时所属的组 ID。
  - 该配置同样可以在 Pod 和/或容器层级使用；如果设在容器层，它会覆盖 Pod 的配置。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      runAsGroup: 1000

  # Output trimmed
```

- **securityContext.capabilities**
  - 建议容器丢弃全部 `capabilities`，仅在确有必要时添加被授权或允许的项。
  - 这有助于缓解容器上潜在的权限提升攻击风险。
  - 把 `capabilities` 字段设为空对象 `{}` 可以移除容器的全部 Linux capability。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      capabilities: {}

  # Output trimmed
```

- **securityContext.capabilities.add**
  - 如有需要，可以用 `add` 指定特定的 capability。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      capabilities:
        add:
        - SYS_TIME

  # Output trimmed
```

- **securityContext.capabilities.drop**
  - 如有需要，可以用 `drop` 移除特定的 capability。

```
  containers:
  - name: webapp
    image: nginx:1.17
    securityContext:
      capabilities:
        drop:
        - SYS_ADMIN

  # Output trimmed
```

***注意：***

- 想了解更多关于 capabilities 的信息，执行 `man capabilities`。

- **resources.limits.cpu**
- **resources.limits.memory**
  - `resources.limits.cpu` 与 `resources.limits.memory` 指定容器可使用的 CPU/内存 `最大值`。
  - 它用于限制容器可占用的 CPU/内存资源量。

```
  containers:
  - name: webapp
    image: nginx:1.17
    resources:
      limits:
        cpu: "1"
        memory: "512Mi"

  # Output trimmed
```

- **resources.requests.cpu**
- **resources.requests.memory**
  - `resources.requests.cpu` 与 `resources.requests.memory` 指定容器应使用的 CPU/内存 `最小值`。
  - 它用于为容器在节点上分配（预留）相应数量的 CPU/内存资源。

```
  containers:
  - name: webapp
    image: nginx:1.17
    resources:
      requests:
        cpu: "0.5"
        memory: "256Mi"
```

- **replicas**
  - 副本（replica）是运行同一个应用的多个 Pod 实例。在 Kubernetes 中部署应用时，可以用 `replicas` 键指定你想要的副本数量。
  - 它告诉 Kubernetes 在任何给定时刻应该有多少个 Pod 实例在运行。
  - 在下面的例子中，我们把 `replicas` 设为 `3`，意味着集群中将运行 `3` 个相同的 Pod。

```
  apiVersion: apps/v1
  kind: Deployment
  metadata:
    name: webapp
  spec:
    replicas: 3

  # Output trimmed
```

- **image**
  - 在生产环境部署应用时，Deployment 或 Pod 应指定 `image` tag。最好避免使用 `:latest` 这种 tag，或者干脆不带 tag。
  - 否则会很难判断正在使用哪个版本的镜像，也难以做版本回滚。
  - 下面的例子为 `nginx` 镜像指定了 tag `1.17`。

```
  containers:
  - name: webapp
    image: nginx:1.17

  # Output trimmed
```

- **namespace**
  - Deployment 不应配置在 `default` namespace 下；请确保不使用 `default` namespace。
  - 下面的例子把 namespace 指定为 `frontend`，应用 `webapp` 将部署在那里。

```
  apiVersion: apps/v1
  kind: Deployment
  metadata:
    name: webapp
    namespace: frontend
  spec:

  # Output trimmed
```

***注意：***

- 还有许多其他 securityContext 选项，但以上这些是最常用的。

供参考，以下是 Pod 层接受的选项列表（想了解更多，执行 `kubectl explain pod.spec.securityContext`）：

- fsGroup
- fsGroupChangePolicy
- runAsGroup
- runAsNonRoot
- runAsUser
- seLinuxOptions
- seccompProfile
- supplementalGroups
- sysctls
- windowsOptions

以下是容器层接受的选项（想了解更多，执行 `kubectl explain pod.spec.containers.securityContext`）：

- allowPrivilegeEscalation
- capabilities
- privileged
- procMount
- readOnlyRootFilesystem
- runAsGroup
- runAsNonRoot
- runAsUser
- seLinuxOptions
- seccompProfile
- windowsOptions

下图把这两层的关系画出来：Pod 层给默认值，容器层覆盖，最终落到进程上的那一组权限才是真正生效的。

{{< figure src="/images/posts/cncf/641-best-practices-for-securing-kubernetes-deployments/01-securitycontext-scope.svg"
    caption="securityContext 的覆盖顺序：Pod 层提供默认值，容器层同名字段覆盖它，只有最终落到容器进程上的 UID/GID、挂载与 capability 才真正决定攻击面。" >}}

如果从 Deployment 的角度看，还有哪些重要配置或用例被我漏掉了，欢迎补充。

参考资料：

- <https://kubernetes.io/docs/home/>
- Linux man pages。
- `kubectl explain` 命令的文档。

> 💡 **译注**：为什么 Pod 层和容器层的字段要分开列？因为它们的**作用域与覆盖规则不同**。Pod 层的 `securityContext` 对该 Pod 内所有容器生效，容器层的只对该容器生效且优先级更高——这正好对应「给一组同构容器设默认值，个别容器按需放宽或收紧」的常见需求。也正因为容器层能覆盖，审计时不能只看 Deployment 顶层的 `securityContext`，必须逐容器检查，否则很容易漏掉某个容器偷偷把 `runAsUser` 设回了 0。

---

## 总结

- **最小权限要从四个维度同时收**：能不能提权（`allowPrivilegeEscalation`）、以谁运行（`runAsNonRoot` / `runAsUser` / `runAsGroup`）、能改哪些文件（`readOnlyRootFilesystem`）、能调用哪些内核能力（`capabilities`）。只关一个维度，另外三个仍然敞着。
- **`capabilities: {}` 比挑着 drop 更安全**：默认丢弃全部再显式 `add`，漏配的后果是「功能不可用」而不是「权限过大」——失败的朝向应该是安全的一侧。
- **限制项要成对出现**：只设 `limits` 会让调度器按 request=0 处理，节点被超卖；只设 `requests` 则容器可能吃满节点内存。两者都写，调度与隔离才都成立。
- **镜像 tag 与 namespace 属于「可追溯性」**：固定 tag 让回滚有据可依，不用 `default` namespace 让 RBAC、NetworkPolicy、ResourceQuota 能按团队/环境生效。
- **清单式的加固不是一次性的**：这些字段最适合固化进基线模板（如 Kyverno/Gatekeeper 策略或组织内部的 Helm chart 默认值），否则每次新建 Deployment 都要靠人记得。
