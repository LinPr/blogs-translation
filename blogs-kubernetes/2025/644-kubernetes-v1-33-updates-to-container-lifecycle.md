# Kubernetes v1.33：容器生命周期的若干更新

> 原文标题：Kubernetes v1.33: Updates to Container Lifecycle
> 原文链接：https://kubernetes.io/blog/2025/05/14/kubernetes-v1-33-updates-to-container-lifecycle/
> 发布日期：2025-05-14
> 原文作者：Sreeram Venkitesh（DigitalOcean）

---

## 核心要点

- 容器生命周期钩子的 `Sleep` 动作现在支持 0 秒睡眠：`PodLifecycleSleepActionAllowZero` 在 v1.33 升为 beta，并默认启用。
- 此前 0 值不被接受，是因为该字段曾是「必须为正」的校验；0 秒的实际语义就是立即返回，即空操作。
- v1.33 新增 alpha 特性 `ContainerStopSignals`，首次允许在 Pod spec 里通过 `containers[*].lifecycle.stopSignal` 覆盖容器的停止信号。
- 使用前提是 Pod 必须显式声明 `spec.os.name`；Windows 节点只允许 `SIGTERM` 与 `SIGKILL`，Linux 节点可选范围更宽。
- 信号解析有三级优先级：Pod lifecycle 声明 → 镜像 `STOPSIGNAL` → 运行时默认值（containerd 与 CRI-O 均为 `SIGTERM`）。
- 该特性需要 kube-apiserver 与 kubelet 两侧都开启 feature gate，且 containerd / CRI-O 侧的实现仍在推进中。

## 导读

这次 v1.33 的容器生命周期更新是两个方向相反的小改动凑在一起：一个是把已有的 `Sleep` 动作松绑，允许 0 秒这种「合法但此前被拒」的取值；另一个是新增 API 字段，让停止信号从镜像配置上移到 Pod spec。前者解决的是「为了 graceful shutdown 还得往镜像里塞 sleep 二进制」的老问题，后者解决的是「换停止信号就得重新构建镜像」的老问题。两者都指向同一个趋势：把容器运行时层面的可调参数交给 Pod API 表达，而不是绑死在镜像里。读完你会知道各自的启用条件、版本偏移，以及信号优先级到底怎么判。

---

Kubernetes v1.33 对容器生命周期引入了若干更新。容器生命周期钩子的 Sleep 动作现在支持零秒睡眠时长（该特性默认启用）。此外，正在终止容器时发送给容器的停止信号，也有了自定义能力的 alpha 支持。

这篇博客深入介绍容器生命周期的这些新方面，以及如何使用它们。

## Sleep 动作的零值

Kubernetes v1.29 为容器的 PreStop 与 PostStart 生命周期钩子引入了 `Sleep` 动作。Sleep 动作让容器在启动之后、或被终止之前暂停一段指定时长。这样做是为了提供一种管理优雅关闭的直接方式。在 Sleep 动作出现之前，人们只能在容器生命周期钩子里通过 exec 动作运行 `sleep` 命令。而那样做需要容器镜像里存在 `sleep` 命令的二进制文件——如果你用的是第三方镜像，这就很麻烦。

Sleep 动作刚加入时并不支持零秒的睡眠时长。Sleep 动作底层使用的 `time.Sleep` 是支持零秒时长的：睡眠时长为负数或零时会立即返回，等同于空操作。我们希望 Sleep 动作也具备同样的行为。对零时长的支持后来在 v1.32 中通过 `PodLifecycleSleepActionAllowZero` feature gate 加入。

`PodLifecycleSleepActionAllowZero` feature gate 在 v1.33 晋升为 beta，并且现在默认启用。而 `preStop` 与 `postStart` 钩子最初的那个 Sleep 动作，从 Kubernetes v1.30 起就已经默认启用。在运行 Kubernetes v1.33 的集群上，你可以为 Sleep 生命周期钩子设置零时长；对于默认配置的集群，无需启用任何 feature gate 就能做到。

> 💡 **译注**：为什么 0 秒这个看似无意义的取值值得一个独立的 feature gate？因为「立即返回」在语义上并不等于「什么都不做」——`preStop` 的 0 秒睡眠仍然会让 kubelet 走完整个钩子调用流程，只是耗时为 0。对滚动升级的编排、对「先占位、后续再调大时长」的渐进式配置而言，允许 0 值消除了「必须设成 1 秒但实际并不需要等」的尴尬。而之所以要单独开门控而不是直接放开校验，是因为早期版本里 0 会被当成「未设置」，直接接受会带来行为上的歧义。

## 容器停止信号

containerd 与 CRI-O 这类容器运行时会遵循容器镜像定义里的 `StopSignal` 指令。该指令可用于指定一个自定义停止信号，运行时将用它来终止基于该镜像的容器。停止信号的配置最初并不属于 Kubernetes 的 Pod API。在 Kubernetes v1.33 之前，若想覆盖容器的停止信号，唯一办法是用新的自定义停止信号重新构建容器镜像（例如在 `Containerfile` 或 `Dockerfile` 中指定 `STOPSIGNAL`）。

Kubernetes v1.33 新加入的 `ContainerStopSignals` feature gate 把停止信号引入了 Kubernetes API。这允许用户在容器 spec 中指定自定义停止信号。停止信号作为一种新的生命周期被加入 API，与已有的 PreStop 和 PostStart 生命周期处理器并列。要使用该特性，我们希望 Pod 通过 `spec.os.name` 指定操作系统。之所以强制这一点，是为了能把停止信号与操作系统交叉校验，确保 Pod 中的容器是按照 Pod 所调度到的操作系统、以合法的停止信号创建的。对于调度到 Windows 节点的 Pod，只允许 `SIGTERM` 与 `SIGKILL` 作为合法停止信号。Linux 节点支持的完整信号列表见[此处](https://github.com/kubernetes/kubernetes/blob/8c1094d54af10eacea24a9b98383978fabf93dc0/staging/src/k8s.io/api/core/v1/types.go#L3138-L3206)。

### 默认行为

如果容器在其 lifecycle 中定义了自定义停止信号，那么容器运行时会用 lifecycle 中定义的信号来杀掉容器——前提是该容器运行时本身也支持自定义停止信号。如果容器 lifecycle 中没有定义自定义停止信号，运行时会回落到容器镜像中定义的停止信号。如果容器镜像中也没有定义停止信号，则使用运行时的默认停止信号。containerd 与 CRI-O 的默认信号都是 `SIGTERM`。

{{< figure src="/images/posts/kubernetes/644-kubernetes-v1-33-updates-to-container-lifecycle/01-stop-signal-resolution.svg" caption="停止信号的解析优先级：Pod lifecycle 的声明优先级最高，其次是镜像里由 STOPSIGNAL 写入的配置，最后回落到运行时默认值；三级都不命中之外没有第四种可能，因此容器总能被终止。" >}}

### 版本偏移（Version skew）

要让该特性按预期工作，Kubernetes 与容器运行时两边的版本都必须支持容器停止信号。对 Kubernetes API 与 kubelet 的改动从 v1.33 起处于 alpha 阶段，可通过 `ContainerStopSignals` feature gate 启用。containerd 与 CRI-O 的容器运行时实现仍在进行中，将会陆续推出。

### 使用容器停止信号

要启用该特性，你需要在 kube-apiserver 与 kubelet 两侧都打开 `ContainerStopSignals` feature gate。等有了已打开该 feature gate 的节点之后，就可以像下面这样创建带有 StopSignal lifecycle 和合法 OS 名称的 Pod：

```
apiVersion: v1
kind: Pod
metadata:
  name: nginx
spec:
  os:
    name: linux
  containers:
    - name: nginx
      image: nginx:latest
      lifecycle:
        stopSignal: SIGUSR1
```

请注意，本例中的 `SIGUSR1` 信号只有在容器所属 Pod 被调度到 Linux 节点时才能使用。因此我们需要把 `spec.os.name` 设为 `linux` 才能使用该信号。如果 Pod 被调度到 Windows 节点，你只能配置 `SIGTERM` 与 `SIGKILL`。另外，如果 `spec.os.name` 字段为 nil 或未设置，你也不能指定 `containers[*].lifecycle.stopSignal`。

## 我该如何参与？

该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。如果你有兴趣帮助开发该特性、反馈意见，或参与 SIG Node 其他正在进行的项目，欢迎联系我们！

你可以通过多种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

你也可以直接联系我：

- GitHub：@sreeram-venkitesh
- Slack：@sreeram.venkitesh

---

## 总结

- **零秒睡眠是可用能力，不是空操作**：它让 `preStop` / `postStart` 钩子保持统一形态，同时不引入真实等待；v1.33 起无需任何 feature gate。
- **停止信号从镜像上移到 Pod**：`lifecycle.stopSignal` 的价值在于不再为改一个信号而重建镜像，但代价是必须显式声明 `spec.os.name`，否则字段会被拒绝。
- **信号合法性按 OS 校验**：Linux 支持较宽的信号集合，Windows 只有 `SIGTERM` / `SIGKILL`，这种差异在写跨平台清单时必须考虑。
- **alpha 的现实约束**：即使 API 侧开好了 gate，运行时实现还没落地，所以现在只能先理解语义、不能期待立即生效。
- **容易踩的坑**：`spec.os.name` 为 nil 时直接写 `stopSignal` 会被拒——这不是 bug，而是刻意用来保证交叉校验有依据。

一句话概括：v1.33 让容器生命周期的两个可调参数——等待时长与终止信号——都变成了可以用 Pod API 表达的东西。
