# 用 seccomp notifier 发现可疑的系统调用

> 原文标题：Finding suspicious syscalls with the seccomp notifier
> 原文链接：https://kubernetes.io/blog/2022/12/02/seccomp-notifier/
> 发布日期：2022-12-02
> 原文作者：Sascha Grunert

---

## 核心要点

- CRI-O v1.26.0 起支持 seccomp notifier：被 seccomp 拦下的系统调用不再静默返回 `ENOSYS`，而是上报到用户态，容器终止原因会写成 `seccomp killed` 并列出具体调用次数。
- 三个前置条件缺一不可：Linux 5.9 及以上内核、runc v1.1.0 或 crun v0.19 及以上、CRI-O 通过 `allowed_annotations` 放行 `io.kubernetes.cri-o.seccompNotifierAction` 注解。
- 注解值为 `stop` 时容器会被终止，取其他值则只记录日志并累加 metrics；notifier 会给最后一次系统调用最多 5 秒宽限期，因此一次测试可累计多个违规调用（如 `chroot (2x), swapoff (2x)`）。
- 硬限制：notifier 无法覆盖 profile 的 `defaultAction`，自定义 profile 必须显式列出待观测的系统调用，否则那些调用既被拒绝也不可见。
- 配套指标 `container_runtime_crio_containers_seccomp_notifier_count_total` 带上容器名与系统调用清单标签，可据此做告警和长时间回归测试。

## 导读

seccomp 是 Kubernetes 里最基础的运行时防护：用一份 JSON 允许列表把应用限制在少数系统调用上。但「少写一条」的代价往往不是崩溃，而是业务逻辑被悄悄改写，而且 `SCMP_ACT_ERRNO` 不会留下任何审计线索。这篇文章讲的是补上这个盲区的手段——Linux 5.9 引入的 seccomp notify，以及 CRI-O v1.26 如何把它接进 Kubernetes：从内核、OCI 运行时到 CRI-O 注解的完整链路，配上可以直接复现的 `chroot`、`swapoff` 实验。读完后你能判断自己的环境是否具备条件，也能理解为什么这项能力仍不能替代 profile 的完整性验证。

---

在生产环境里调试软件，是容器化环境中最棘手的事情之一。要真正理解各项安全选项带来的影响——尤其是在配置部署的时候——是让 Kubernetes 默认安全更牢固的关键环节之一。日志、追踪、指标数据我们其实都已经有了，问题在于：怎么把这些信息拼装成人类可读、可据以行动的东西？

[Seccomp](https://en.wikipedia.org/wiki/Seccomp) 是保护 Linux 上的 Kubernetes 应用免受恶意行为侵害的标准机制之一，它通过干预[系统调用](https://en.wikipedia.org/wiki/Syscall)来实现这一点。借助它，我们可以把应用限制在一组已定义的可执行动作里，比如修改文件或响应 HTTP 请求。而要把「修改一个本地文件到底需要哪些系统调用」这类知识对应回实际源码，同样并不简单。Kubernetes 的 seccomp profile 必须用 [JSON](https://www.json.org) 编写，可以把它理解成一份按架构区分、且自带超能力的允许列表，例如：

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "defaultErrnoRet": 38,
  "defaultErrno": "ENOSYS",
  "syscalls": [
    {
      "names": ["chmod", "chown", "open", "write"],
      "action": "SCMP_ACT_ALLOW"
    }
  ]
}
```

上面这份 profile 默认报错，因为它把 `defaultAction` 设成了 `SCMP_ACT_ERRNO`。这意味着我们必须通过 `SCMP_ACT_ALLOW` 放行一组系统调用，否则应用什么都做不了。好，那为了允许文件操作，我们只要加上一批文件相关的系统调用，比如 `open`、`write`，大概再加上用 `chmod`、`chown` 改权限的能力就行了，对吧？

基本上是的，但这种简单做法有几个问题：

seccomp profile 必须包含启动应用所需的最小系统调用集合。这还包括来自下层 [Open Container Initiative (OCI)](https://opencontainers.org) 容器运行时的若干系统调用，例如 [runc](https://github.com/opencontainers/runc) 或 [crun](https://github.com/containers/crun)。除此之外，我们只能针对非常具体的运行时版本和应用版本保证所需的系统调用，因为代码在不同发布之间会变。应用的终止过程同样如此，我们部署的目标架构也一样。像「在容器内执行命令」这样的功能，又需要另一批系统调用。更不用说，同一个系统调用存在多个版本、行为略有差异，而 seccomp profile 还能修改它们的参数。对开发者来说，自己写的代码到底用了哪些系统调用也未必清楚，因为他们依赖的是编程语言的抽象或框架。

*那我们怎么知道到底需要哪些系统调用？在开发周期里，又该由谁来创建和维护这些 profile？*

录制和分发 seccomp profile 正是 [Security Profiles Operator](https://github.com/kubernetes-sigs/security-profiles-operator) 要解决的问题域之一，它已经能处理这件事。这个 operator 可以把 [seccomp](https://en.wikipedia.org/wiki/Seccomp)、[SELinux](https://en.wikipedia.org/wiki/Security-Enhanced_Linux) 乃至 [AppArmor](https://en.wikipedia.org/wiki/AppArmor) 的 profile 录制进一个[自定义资源定义（CRD）](https://k8s.io/docs/concepts/extend-kubernetes/api-extension/custom-resources)，再把它们调和到每个节点上供使用。

创建安全 profile 最大的挑战，是覆盖所有会执行系统调用的代码路径。要做到这一点，我们得在跑端到端测试套件时对应用实现 **100%** 的逻辑覆盖率。问题就出在前一句话里：这个目标过于理想化，永远不可能真正达成，更不用说还要把应用开发和部署过程中的所有变动因素算进去。

seccomp profile 允许列表里漏掉一个系统调用，可能给应用带来巨大的负面影响。后果不只是我们能遇到的崩溃——崩溃反而是最容易发现的。它也可能轻微改变逻辑路径、改变业务逻辑、让应用的一部分不可用、拖慢性能，甚至暴露出安全漏洞。而我们根本看不到这些影响的全部，尤其是因为通过 `SCMP_ACT_ERRNO` 拦截的系统调用不会在系统上留下任何额外的[审计](https://linux.die.net/man/8/auditd)日志。

那这是不是意味着我们没救了？梦想一个[所有人都使用默认 seccomp profile](https://github.com/kubernetes/enhancements/issues/2413) 的 Kubernetes 是不是不现实？是不是应该停止追求 Kubernetes 的最大安全性，接受它本来就不打算默认安全？

**绝对不是。** 技术在演进，Kubernetes 幕后有大量的人在间接交付解决这类问题的能力。其中一个就是 *seccomp notifier*，它可以用来在 Kubernetes 中发现可疑的系统调用。

seccomp notify 特性由 Linux 5.9 引入的一组改动构成。它让内核能够把与 seccomp 相关的事件告知用户空间，从而让应用可以基于系统调用采取动作，打开了大量可能的用例。我们不仅需要正确的内核版本，还至少需要 runc v1.1.0（或 crun v0.19），notifier 才能真正工作起来。Kubernetes 容器运行时 [CRI-O](https://cri-o.io) 在 [v1.26.0 中获得了对 seccomp notifier 的支持](https://github.com/cri-o/cri-o/pull/6120)。这项新能力让我们可以识别应用中可能恶意的系统调用，从而有可能去验证 profile 的一致性与完整性。我们来试一试。

下图是通知从容器进程一路上报到 CRI-O 的路径：

{{< figure src="/images/posts/kubernetes/471-seccomp-notifier/01-notify-flow.svg"
    caption="seccomp notifier 事件链路：CRI-O 把 profile 里的拦截动作改写为 SCMP_ACT_NOTIFY，由 OCI 运行时建立 socket，被拦下的系统调用连同计数一起回到 CRI-O。" >}}

这条链路要成立，内核、OCI 运行时、CRI-O 和 Pod 注解四层必须同时满足，缺任何一层注解都会被静默忽略：

{{< figure src="/images/posts/kubernetes/471-seccomp-notifier/02-prerequisites.svg"
    caption="启用 seccomp notifier 的四层前提：从内核的 notify 机制，到 OCI 运行时的 socket、CRI-O 的注解白名单，最后是 Pod 上的注解取值。" >}}

首先我们需要运行 CRI-O 最新的 `main` 版本，因为写作时 v1.26.0 还没发布。你可以从[源码](https://github.com/cri-o/cri-o/blob/main/install.md#build-and-install-cri-o-from-source)编译，或者用 [get 脚本](https://github.com/cri-o/cri-o#installing-cri-o)获取预编译的二进制包。CRI-O 的 seccomp notifier 特性受一个注解控制，必须显式允许，例如用下面这样的配置 drop-in：

```
> cat /etc/crio/crio.conf.d/02-runtimes.conf
```

```
[crio.runtime]
default_runtime = "runc"

[crio.runtime.runtimes.runc]
allowed_annotations = [ "io.kubernetes.cri-o.seccompNotifierAction" ]
```

如果 CRI-O 正常启动，它应该也会提示 seccomp notifier 可用：

```
> sudo ./bin/crio --enable-metrics
…
INFO[…] Starting seccomp notifier watcher
INFO[…] Serving metrics on :9090 via HTTP
…
```

我们同时开启了 metrics，因为它提供了关于 notifier 的额外遥测数据。现在为了演示，需要一个运行中的 Kubernetes 集群。本次演示主要沿用 [`hack/local-up-cluster.sh`](https://github.com/cri-o/cri-o#running-kubernetes-with-cri-o) 这种方式，在本地拉起单节点 Kubernetes 集群。

如果一切就绪，我们就得为测试定义一个 seccomp profile。但我们不必自己写，直接用每个容器运行时都会附带的 `RuntimeDefault` profile 即可。例如 CRI-O 的 `RuntimeDefault` profile 可以在 [containers/common](https://github.com/containers/common/blob/afff1d6/pkg/seccomp/seccomp.json) 库里找到。

接下来需要一个测试容器，可以就是一个简单的 [nginx](https://www.nginx.com) Pod：

```
apiVersion: v1
kind: Pod
metadata:
  name: nginx
  annotations:
    io.kubernetes.cri-o.seccompNotifierAction: "stop"
spec:
  restartPolicy: Never
  containers:
    - name: nginx
      image: nginx:1.23.2
      securityContext:
        seccompProfile:
          type: RuntimeDefault
```

请注意注解 `io.kubernetes.cri-o.seccompNotifierAction`，它为这个工作负载启用了 seccomp notifier。注解的取值可以是 `stop`（停止工作负载），也可以是其他任意值（只记录日志并上报 metrics，不做别的）。由于会被终止，我们同时设置了 `restartPolicy: Never`，避免失败后自动重建容器。

我们运行这个 Pod，看看是否正常：

```
> kubectl apply -f nginx.yaml
```

```
> kubectl get pods -o wide
NAME    READY   STATUS    RESTARTS   AGE     IP          NODE        NOMINATED NODE   READINESS GATES
nginx   1/1     Running   0          3m39s   10.85.0.3   127.0.0.1   <none>           <none>
```

我们还可以测一下 Web 服务器本身是否按预期工作：

```
> curl 10.85.0.3
<!DOCTYPE html>
<html>
<head>
<title>Welcome to nginx!</title>
…
```

一切运行正常的同时，CRI-O 也会提示它已经启动了 seccomp notifier：

```
…
INFO[…] Injecting seccomp notifier into seccomp profile of container 662a3bb0fdc7dd1bf5a88a8aa8ef9eba6296b593146d988b4a9b85822422febb
…
```

如果此时我们在容器里执行一个被禁止的系统调用，就可以预期这个工作负载会被终止。我们用 `chroot` 在容器的命名空间里试一下：

```
> kubectl exec -it nginx -- bash
```

```
root@nginx:/# chroot /tmp
chroot: cannot change root directory to '/tmp': Function not implemented
root@nginx:/# command terminated with exit code 137
```

exec 会话被终止了，所以容器看起来已经不再运行：

```
> kubectl get pods
NAME    READY   STATUS           RESTARTS   AGE
nginx   0/1     seccomp killed   0          96s
```

好，容器被 seccomp 杀掉了。我们还能拿到更多关于到底发生了什么的信息吗？

```
> kubectl describe pod nginx
Name:             nginx
…
Containers:
  nginx:
    …
    State:          Terminated
      Reason:       seccomp killed
      Message:      Used forbidden syscalls: chroot (1x)
      Exit Code:    137
      Started:      Mon, 14 Nov 2022 12:19:46 +0100
      Finished:     Mon, 14 Nov 2022 12:20:26 +0100
…
```

CRI-O 的 seccomp notifier 特性正确地设置了终止原因和消息，包括哪个被禁止的系统调用被用了多少次（`1x`）。多少次？是的，notifier 在最后一次观测到系统调用之后，最多会给应用 5 秒才开始终止，这意味着一次测试里可以捕获多个被禁止的系统调用，不必耗时地反复试错。

```
> kubectl exec -it nginx -- chroot /tmp
chroot: cannot change root directory to '/tmp': Function not implemented
command terminated with exit code 125
> kubectl exec -it nginx -- chroot /tmp
chroot: cannot change root directory to '/tmp': Function not implemented
command terminated with exit code 125
> kubectl exec -it nginx -- swapoff -a
command terminated with exit code 32
> kubectl exec -it nginx -- swapoff -a
command terminated with exit code 32
```

```
> kubectl describe pod nginx | grep Message
      Message:      Used forbidden syscalls: chroot (2x), swapoff (2x)
```

CRI-O 的 metrics 也会反映这一点：

```
> curl -sf localhost:9090/metrics | grep seccomp_notifier
# HELP container_runtime_crio_containers_seccomp_notifier_count_total Amount of containers stopped because they used a forbidden syscalls by their name
# TYPE container_runtime_crio_containers_seccomp_notifier_count_total counter
container_runtime_crio_containers_seccomp_notifier_count_total{name="…",syscalls="chroot (1x)"} 1
container_runtime_crio_containers_seccomp_notifier_count_total{name="…",syscalls="chroot (2x), swapoff (2x)"} 1
```

细节上它是怎么工作的？CRI-O 使用选定的 seccomp profile，把 `SCMP_ACT_ERRNO`、`SCMP_ACT_KILL`、`SCMP_ACT_KILL_PROCESS` 或 `SCMP_ACT_KILL_THREAD` 替换注入为 `SCMP_ACT_NOTIFY`。它还会设置一个本地 listener 路径，由下层 OCI 运行时（runc 或 crun）用这个路径创建 seccomp notifier socket。socket 与 CRI-O 之间的连接一旦建立，CRI-O 就会收到每一个被 seccomp 干预的系统调用的通知。CRI-O 把这些系统调用存下来，给它们留一点超时窗口，然后在 `seccompNotifierAction=stop` 时终止容器。遗憾的是，seccomp notifier 无法对 `defaultAction` 发出通知，这意味着要测试自定义 profile，必须先有一份系统调用清单。CRI-O 也在日志里说明了这一限制：

```
INFO[…] The seccomp profile default action SCMP_ACT_ERRNO cannot be overridden to SCMP_ACT_NOTIFY,
        which means that syscalls using that default action can't be traced by the notifier
```

> 💡 **译注**：为什么 `defaultAction` 必须能改写成 `SCMP_ACT_NOTIFY` 才行？因为「通知」这个动作是**绑定在规则条目上**的：内核只对显式声明了 `SCMP_ACT_NOTIFY` 的那几条系统调用建立通知通道，`defaultAction` 是个兜底分支，内核没有为它准备用户态监听者。所以如果你只在 profile 里写 `defaultAction: SCMP_ACT_ERRNO` 再加几条 `SCMP_ACT_ALLOW`，那么所有未列出的调用仍然会被静默拒绝、且不可见——这正是「notifier 只能验证你已经知道的那部分」的原因。要观测某个调用，就必须把它单列出来并标成 `SCMP_ACT_NOTIFY`。

总结一下，CRI-O 里的 seccomp notifier 实现可以用来验证应用在使用 `RuntimeDefault` 或任何自定义 profile 时行为是否正常。可以基于这些 metrics 创建告警，围绕该特性搭建长时间运行的测试场景。让 seccomp 变得可理解、更易用，既能提升采用率，也能帮助我们走向一个默认更安全的 Kubernetes。

感谢阅读这篇博客。如果你想进一步了解 seccomp notifier，可以参考以下资料：

- The Seccomp Notifier - New Frontiers in Unprivileged Container Development：<https://brauner.io/2020/07/23/seccomp-notify.html>
- Bringing Seccomp Notify to Runc and Kubernetes：<https://kinvolk.io/blog/2022/03/bringing-seccomp-notify-to-runc-and-kubernetes>
- Seccomp Agent 参考实现：<https://github.com/opencontainers/runc/tree/6b16d00/contrib/cmd/seccompagent>

---

## 总结

- **它解决了什么**：seccomp 用 `SCMP_ACT_ERRNO` 拦下系统调用时既不审计、也不区分「预期内的拒绝」和「profile 漏写」，notifier 把这两件事都补上了——既给出调用名和次数，也能据此终止容器。
- **怎么用**：开启 `ContainerCheckpoint` 之外的三个前提（内核 5.9+、runc v1.1.0 / crun v0.19+、注解放行），在 Pod 上加 `io.kubernetes.cri-o.seccompNotifierAction: "stop"`，用 `kubectl describe pod` 查看 `Used forbidden syscalls: chroot (2x), swapoff (2x)`。
- **边界条件**：只能观测 profile 里显式标为 `SCMP_ACT_NOTIFY` 的系统调用，`defaultAction` 覆盖不到；5 秒宽限期意味着高频调用会被合并计数，读数应以「出现过」而非「精确频次」来理解。
- **生产上的用法**：把 `container_runtime_crio_containers_seccomp_notifier_count_total` 接到告警，就等于给 seccomp profile 装了一个「漏写探测器」，适合配合 Security Profiles Operator 的录制功能逐步收敛 profile。

一句话概括：seccomp notifier 让「被 seccomp 拒绝」从沉默的 `ENOSYS` 变成可观测、可告警、可定位到具体系统调用的事件。
