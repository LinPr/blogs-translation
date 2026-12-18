# 用 v1.22 的新 alpha 特性为所有工作负载启用 seccomp

> 原文标题：Enable seccomp for all workloads with a new v1.22 alpha feature
> 原文链接：https://kubernetes.io/blog/2021/08/25/seccomp-default/
> 发布日期：2021-08-25

---

## 核心要点

- Kubernetes v1.22 引入 kubelet feature gate `SeccompDefault`（alpha，默认关闭），把 Pod 未显式声明 seccomp profile 时的默认值从 `Unconfined` 改为 `RuntimeDefault`。
- 启用需要两步：先打开 feature gate（`SeccompDefault=true`），再打开特性本身（`--seccomp-default` 或配置里的 `seccompDefault: true`）；只做一步 kubelet 会启动失败。
- `RuntimeDefault` 采用容器运行时（CRI-O / containerd）自带的默认 profile：默认拒绝（`SCMP_ACT_ERRNO`），只放行 `accept`、`write` 等常用 syscall，不同运行时与 CPU 架构的清单不同。
- 该特性不改动任何 Kubernetes API，因此在 `SecurityContext` 里没写 `SeccompProfile` 时，用 `kubectl get` / `describe` 看不到实际生效的 profile，只能靠 `crictl inspect` 查 runtime spec。
- 上线要分步走：开 gate → 用 `strace` 或 e2e 测试验证应用 → 必要时显式声明 `Unconfined` 或自定义 profile → 最后逐节点打开 kubelet 配置。

## 导读

seccomp 能让内核在 syscall 层面裁剪容器的攻击面，但 Kubernetes 直到 1.19 把 seccomp 提升为 GA，也只是把 API 补齐了，默认值仍然是 `Unconfined`——大多数工作负载实际上完全没有 seccomp 保护。这篇文章介绍 1.22 引入的 alpha 特性 `SeccompDefault`：让 kubelet 把默认 profile 换成容器运行时自带的 `RuntimeDefault`。文中给出了开启方式、用 `crictl` 验证 profile 是否生效的方法、多容器 Pod 下的表现，以及一条按风险分四步走的升级路径。读者读完能判断自己的集群能不能安全地打开这个开关。

---

本文介绍 Kubernetes v1.22 中引入的一项新特性，它在现有 seccomp 支持之上再加了一层安全防护。seccomp 是 Linux 进程的一种安全机制，可以按一组已定义的规则过滤系统调用（syscall）。为容器化工作负载应用 seccomp profile，是加固应用部署安全性的关键任务之一。开发者、站点可靠性工程师与基础设施管理员必须通力协作，在应用生命周期内创建、分发并维护这些 profile。

你可以使用 Pod 及其容器的 `securityContext` 字段来调整工作负载的安全相关配置。在 v1.19.0 中 [seccomp 提升为通用可用（GA）](https://kubernetes.io/blog/2020/08/26/kubernetes-release-1.19-accentuate-the-paw-sitive/#graduated-to-stable)时，Kubernetes 在这个 `SecurityContext` 里引入了[专门的 seccomp 相关 API 字段](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context-1)。这项增强让指定「整个 Pod 或某个容器应以哪种方式运行」变得更简单：

- `Unconfined`：不启用 seccomp
- `RuntimeDefault`：使用容器运行时的默认 profile
- `Localhost`：应用节点本地 profile，通过相对 kubelet 的 seccomp profile 根目录（`<kubelet-root-dir>/seccomp`）的相对路径引用

随着 seccomp 毕业，从整体安全角度看其实什么都没变，因为 `Unconfined` 仍然是默认值。如果从 Kubernetes 版本的升级路径与向后兼容性角度考虑，这完全合理。但它也意味着工作负载更有可能在完全没有 seccomp 的情况下运行，这个问题长期来看应该被解决。

## 用 `SeccompDefault` 来救场

Kubernetes v1.22.0 引入了一个新的 kubelet [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) `SeccompDefault`，和其它新特性一样以 `alpha` 状态加入。这意味着它默认关闭，可以在每个 Kubernetes 节点上手动启用。

这个特性做什么？它只是把默认的 seccomp profile 从 `Unconfined` 改为 `RuntimeDefault`。如果 Pod manifest 里没有另行指定，该特性就会通过使用容器运行时的默认 profile，施加一套更高的安全约束。这些 profile 在不同运行时之间会有差异，比如 [CRI-O](https://github.com/cri-o/cri-o/blob/fe30d62/vendor/github.com/containers/common/pkg/seccomp/default_linux.go#L45) 与 [containerd](https://github.com/containerd/containerd/blob/e1445df/contrib/seccomp/seccomp_default.go#L51)。它们也会因所用的硬件架构不同而不同。但总体而言，这些默认 profile 会放行一批常用的 syscall，同时拦截那些更危险、在容器化应用中不太可能使用或使用起来不安全的 syscall。

下图对比了默认值在开启前后的差别：

![SeccompDefault 只改 kubelet 的默认取值：未显式声明 profile 的 Pod 从 Unconfined 变为 RuntimeDefault，显式声明仍然优先。](/images/posts/kubernetes/395-seccomp-default/01-default-shift.svg)

### 启用该特性

要启用这个特性，需要做两处 kubelet 配置改动：

1. **使能 feature gate**：通过命令行（`--feature-gates`）或 [kubelet 配置文件](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/)设置 `SeccompDefault=true`。
2. **打开特性本身**：通过添加 `--seccomp-default` 命令行参数，或经由 [kubelet 配置](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/)文件（`seccompDefault: true`）启用。

如果只做了上面两步中的一步，kubelet 会在启动时报错。

> 💡 **译注**：为什么要拆成「gate + 开关」两个开关？feature gate 控制的是**代码是否存在**，属于集群级的编译/发布决策；`seccompDefault` 才是**行为是否生效**，属于节点级的运维决策。拆开之后，管理员可以先把 gate 在所有节点上打开（此时行为不变、零风险），再按节点分批打开行为开关，也能在出问题时只回退行为而不用重启整批节点的二进制版本。kubelet 在启动时强制两者一致，是为了避免出现「以为开了其实没开」的静默失效。

### 试一试

如果某个节点上已启用该特性，你可以这样创建一个新工作负载：

```
apiVersion: v1
kind: Pod
metadata:
  name: test-pod
spec:
  containers:
    - name: test-container
      image: nginx:1.21
```

现在可以用 [`crictl`](https://github.com/kubernetes-sigs/cri-tools) 查看容器[运行时规范](https://github.com/opencontainers/runtime-spec/blob/0c021c1/config-linux.md#seccomp)，从而检查实际使用的 seccomp profile：

```
CONTAINER_ID=$(sudo crictl ps -q --name=test-container)
sudo crictl inspect $CONTAINER_ID | jq .info.runtimeSpec.linux.seccomp
```

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "architectures": ["SCMP_ARCH_X86_64", "SCMP_ARCH_X86", "SCMP_ARCH_X32"],
  "syscalls": [
    {
      "names": ["_llseek", "_newselect", "accept", …, "write", "writev"],
      "action": "SCMP_ACT_ALLOW"
    },
    …
  ]
}
```

可以看到，更底层的容器运行时（本例中是 [CRI-O](https://github.com/cri-o/cri-o) 与 [runc](https://github.com/opencontainers/runc)）成功应用了默认 seccomp profile。这个 profile 默认拒绝所有 syscall，同时放行 [`accept`](https://man7.org/linux/man-pages/man2/accept.2.html)、[`write`](https://man7.org/linux/man-pages/man2/write.2.html) 这类常用调用。

请注意，该特性目前不会影响任何 Kubernetes API。因此，如果 `SecurityContext` 里没有设置 [`SeccompProfile`](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#security-context-1) 字段，你就无法通过 `kubectl` 的 `get` 或 `describe` 拿到实际使用的 seccomp profile。

该特性在一个 Pod 内含多个容器时同样有效，例如你创建这样一个 Pod：

```
apiVersion: v1
kind: Pod
metadata:
  name: test-pod
spec:
  containers:
    - name: test-container-nginx
      image: nginx:1.21
      securityContext:
        seccompProfile:
          type: Unconfined
    - name: test-container-redis
      image: redis:6.2
```

那么你会看到 `test-container-nginx` 在没有 seccomp profile 的情况下运行：

```
sudo crictl inspect $(sudo crictl ps -q --name=test-container-nginx) |
    jq '.info.runtimeSpec.linux.seccomp == null'
true
```

而容器 `test-container-redis` 则以 `RuntimeDefault` 运行：

```
sudo crictl inspect $(sudo crictl ps -q --name=test-container-redis) |
    jq '.info.runtimeSpec.linux.seccomp != null'
true
```

Pod 本身也一样，它同样以默认 profile 运行：

```
sudo crictl inspectp (sudo crictl pods -q --name test-pod) |
    jq '.info.runtimeSpec.linux.seccomp != null'
true
```

### 升级策略

建议分多步启用该特性，每一步都有不同的风险和缓解措施。

#### 使能 feature gate

在 kubelet 层面使能 feature gate 并不会打开特性本身，只是让它变得可用（通过 kubelet 配置里的 `SeccompDefault` 或 `--seccomp-default` 命令行参数）。管理员可以针对整个集群做这一步，也可以只对一部分节点做。

#### 测试应用

如果你在专门的测试环境中尝试，那么在某个节点上启用特性之前，必须确认应用代码不会触发被 `RuntimeDefault` profile 拦截的 syscall。可以这样做：

- *推荐*：分析代码（人工分析，或用 [strace](https://man7.org/linux/man-pages/man1/strace.1.html) 运行应用），找出可能被默认 profile 拦截的 syscall。如果是这种情况，你可以显式把 Pod 或容器设为以 `Unconfined` 运行来覆盖默认值。另一种办法是基于默认 profile 创建自定义 seccomp profile（见下面的可选步骤），把额外的 syscall 加到 `"action": "SCMP_ACT_ALLOW"` 段里。
- *推荐*：手动为目标工作负载设置 profile，并用滚动升级的方式部署到生产。如果应用没有按预期工作，就回滚这次部署。
- *可选*：让应用跑一遍端到端测试套件，在启用 `RuntimeDefault` 的前提下触发所有相关代码路径。如果某个测试失败，采用上面提到的相同缓解措施。
- *可选*：基于默认 profile 创建自定义 seccomp profile，并把它的默认动作从 `SCMP_ACT_ERRNO` 改为 `SCMP_ACT_LOG`。这意味着针对未知 syscall 的 seccomp 过滤器对应用完全不起作用，但系统日志会记录哪些 syscall 可能被拦截。这至少要求内核版本 4.14，以及较新的 [runc](https://github.com/opencontainers/runc) 版本。请监控应用宿主机的审计日志（默认位于 `/var/log/audit/audit.log`）或 syslog 条目（默认位于 `/var/log/syslog`），查找 `type=SECCOMP`（审计日志）或 `type=1326`（syslog）标记的 syscall。把 syscall ID 与[Linux 内核源码中列出的](https://github.com/torvalds/linux/blob/7bb7f2a/arch/x86/entry/syscalls/syscall_64.tbl)编号对照，并把它们加入自定义 profile。要注意，自定义审计策略可能导致 syscall 被漏记，这取决于 auditd 的配置。
- *可选*：借助集群附加组件，比如 [Security Profiles Operator](https://github.com/kubernetes-sigs/security-profiles-operator)，通过它的[日志富化](https://github.com/kubernetes-sigs/security-profiles-operator/blob/c90ef3a/installation-usage.md#record-profiles-from-workloads-with-profilerecordings)能力为应用做 profiling，或用它的[录制特性](https://github.com/kubernetes-sigs/security-profiles-operator/blob/c90ef3a/installation-usage.md#using-the-log-enricher)录制 profile。这样上面提到的手工日志排查就变得多余了。

#### 部署修改后的应用

根据应用测试的结果，可能需要改动应用部署：要么指定 `Unconfined`，要么使用自定义 seccomp profile。如果应用在 `RuntimeDefault` 下工作正常，就不需要这一步。

#### 启用 kubelet 配置

如果一切顺利，特性就可以通过 kubelet 配置或对应的命令行参数打开了。这一步应按节点逐个进行，以降低运行应用测试时漏掉某个 syscall 的整体风险。如果集群内能够监控审计日志，建议对最终漏掉的 seccomp 事件也这样做。如果应用工作正常，就可以在集群内的更多节点上启用该特性。

## 结论

感谢阅读这篇博客！我希望你能像我一样，乐于看到 seccomp profile 的使用在 Kubernetes 过去几个版本中是如何演进的。在你自己的集群里，把默认 seccomp profile 改成 `RuntimeDefault`（用这个新特性），看看它带来的安全收益；当然，随时欢迎反馈或提问。

---

*编者注：如果你对这篇博客有任何疑问或反馈，欢迎通过 [Kubernetes slack 的 #sig-node 频道](https://kubernetes.slack.com/messages/sig-node)联系我们。*

---

## 总结

- **这个特性解决的问题**：seccomp 早在 1.19 就是 GA，但默认值 `Unconfined` 让绝大多数工作负载实际上没有 syscall 过滤。`SeccompDefault` 把默认值改成运行时的 `RuntimeDefault`，让「不写配置也安全」成为可能。
- **默认 profile 不是白名单**：它默认拒绝、显式放行常用调用，放行清单随运行时（CRI-O / containerd）和硬件架构而变。因此同一个 Pod 在不同节点上可能拿到不同的效果，不要假设它跨环境完全一致。
- **不会自动修好所有应用**：静态编译的 Go 程序通常无感，但用 JIT、直接调冷门 syscall 或依赖 `clone3` 之类的应用可能直接崩溃。上线前必须用 `strace`、e2e 测试或 `SCMP_ACT_LOG` 模式验证。
- **可观测性仍然缺一块**：特性不改 API，`kubectl describe` 看不到实际生效的 profile，验证只能下沉到 `crictl inspect` 或审计日志。这是 alpha 阶段的已知缺口。
- **升级路径要按节点推进**：gate 可以集群范围先开（零行为变化），行为开关则应逐节点打开并观察审计日志，出问题时对该节点显式声明 `Unconfined` 即可回退。
