# 实战指南：调试 Kubernetes 应用

> 原文标题：How-to guide: Debugging a Kubernetes application
> 原文链接：https://www.cncf.io/blog/2020/02/14/how-to-guide-debugging-a-kubernetes-application/
> 发布日期：2020-02-14
> 原文作者：Ran Ribenzaft（原文发布于 Epsagon）

---

## 核心要点

- 排查顺序应当是从集群层往容器内下钻：Pod 卡在 *Pending* 时 `kubectl get pods` 里根本看不到异常，原因是只存在于 events 里。
- 内存超出 limit 会被 OOMKill 直接终止 Pod，CPU 超出 limit 只在操作系统层被 throttle、永远不会被驱逐——这两类「超限」的处置方式完全相反。
- liveness 探针失败会让 kubelet 反复重启容器，readiness 探针失败只是把 Pod 从 Service 的 endpoints 里摘掉，容器本身不会被重启。
- Pod 被终止或被驱逐后本地日志一并消失，所以日志存储必须与 Pod 生命周期解耦（例如集中式日志）。
- sidecar 容器共享 emptyDir 与 localhost 回环，是主容器崩溃时仍能观测、抓日志的关键手段。
- 网络问题要分层验证：先 `nslookup` 确认 DNS 能解析，再看 Service 的 endpoints 是否为空，最后查 NetworkPolicy 是否把流量拦掉了。

## 导读

这篇回答的是「Kubernetes 上的应用出了问题，从哪儿下手、按什么顺序看」——结论是别急着重建 Pod、改代码，先按 events → describe → logs → exec 这条路径把信息拿全，再判断根因。文章先给三条通用原则（盯根因、会求助、及时休息），再列出部署阶段最容易踩的五个坑：资源 limits、探针、网络、RBAC、Pod 安全策略。随后逐一给出对应的 kubectl 命令和判读方法，包括共享进程命名空间的 sidecar 技巧与三层网络验证法。读完你手上会有一条可复用的排障清单，而不是一堆零散命令。

---

调试 Kubernetes 应用通常是个痛苦的过程，充满未知和不可预测的副作用。当你的 Kubernetes 集群不再自我修复时会怎样？配置错误的 Resource Limits 会如何影响生产环境上的应用？如果不遵循一些基本原则，处理这类问题往往会让 Kubernetes 调试变成一件让人崩溃的事。

在[《The Art of Software Testing, Second Edition》](https://www.oreilly.com/library/view/the-art-of/9780471469124/)中，作者写道：「这些原则本质上是心理层面的，直觉上显而易见，却常常被遗忘或忽视。」有多少次，你因为压根没用对方法而苦苦寻找根因，最后发现答案其实明摆着？

就排查和调试而言，无论应用跑在 Kubernetes 上还是裸 VM 上，流程都是一样的。而如果你一开始就了解一些关键准则和可能遇到的问题，就能让调试过程轻松得多。

本文提供一些在 Kubernetes 环境中排查、调试应用的通用技巧，并覆盖你可能遇到的最常见问题。

## 三个减轻痛苦的简单办法

很多时候我们会忘掉手边那些简单的技巧，而它们能让工作高效得多、也少让人头疼。下面三个技巧专治排查。

### 聚焦根因

调试过程中很容易陷进去，反而忽略了真正的问题。所以要确保自己盯着问题的根因，并且**认真读错误信息**！当某件事没有按预期工作时，过去常见的做法是尝试一堆与真正排查毫无关系的办法——比如不停地重建 Pod，或者随手改一行代码，以为这样就能修好。

但调试是一个解决问题的过程。所以首先你得**思考**，通过理解问题为什么会发生来找到根因，比如仔细查看 Kubernetes events 或应用日志。

### 求助

去 Google 搜一个问题、去 StackOverflow 找相似案例、向别人请教，这都不丢人。很可能有人已经踩过同一个坑，那就利用这一点！

针对 Kubernetes 特有的问题，值得一试的有：

- 加入 [Kubernetes Slack 频道](https://slack.k8s.io/)。
- 翻 [Kubernetes GitHub 仓库的 issue](https://github.com/kubernetes/kubernetes/issues)。
- 融入 [Kubernetes 社区](https://github.com/kubernetes/community/tree/master/communication)。

### 休息一下

听起来像废话，但清楚自己的精力上限、以及能维持高质量专注多久，非常重要。如果在合理的时间内定位不到错误，就先放下，去做别的事。

## Kubernetes 部署中可能出错的 5 件事

上一节讲的是调试时的通用原则。现在来看看使用 Kubernetes 时可能出什么问题、常见问题有哪些、以及怎么识别它们。

### 资源 limits 配置不当

当资源 limits 设得过高，而集群的资源容量不够时，应用就无法被调度到节点上。这意味着它会一直停在 *Pending* 阶段，运行 `kubectl get pods` 时甚至看不到它——所以你得去看 Kubernetes events。

当超出内存 limit 时，Kubernetes 会因 OOM（Out of memory）错误终止 Pod。而超出 CPU limit 只会在操作系统层面 throttle 容器进程，容器永远不会因此被驱逐。

> 💡 **译注**：为什么这两者的处置结果差这么远？内存是不可压缩资源（non-compressible），进程一旦申请到内存就真的占住了，超限只能杀；CPU 是可压缩资源，cgroup 的 CPU quota 用完后内核只是把进程的调度时间片掐住，请求变慢但不会失败。所以排查「偶发超时」要怀疑 CPU throttling，排查「容器莫名重启、退出码 137」要怀疑内存 OOMKill，两者的调参方向也相反。

### liveness / readiness 探针失败

liveness 探针是 Kubernetes 自愈机制的一部分。如果 liveness 探针因为某种原因失败，Kubernetes 会重启你的 Pod，直到它恢复健康。

readiness 探针决定应用什么时候可以开始接流量，也就是说，在探针恢复健康之前，Kubernetes Service 不会把任何流量转发给这个应用。

### 网络问题

如今使用托管 Kubernetes 集群时，容器网络（CNI）由云厂商负责监控和维护。但这并不意味着不会出问题。

另一方面，配置不当的 Network Security Policy 和/或 Ingress 会导致进出应用的连接出问题。

### RBAC（基于角色的访问控制）问题

当 Kubernetes 中启用了 RBAC，你的应用需要用一个[Service Account](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) 并为之绑定细粒度的 [role](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#default-roles-and-role-bindings)。但有时这些权限并不够，从而导致应用本身出问题。

### Pod 安全策略配置不当或限制过严

当应用需要某些特殊权限，比如访问宿主机 volume 或网络时，就要靠 Pod Security Policy 了。策略配置不当意味着应用起不来。

## Kubernetes 原生方案

这一节聚焦 Kubernetes 内置的、能帮我们调试应用的机制。

### Kubernetes events

Kubernetes events 记录了 Kubernetes 资源状态的各种变更与错误，包括超出资源配额、因 RBAC 角色配置错误导致 Pod 处于 Pending，以及其他各类信息性消息。举个例子，看这个 issue：「[Kubernetes keeps failing at mounting a volume #29166](https://github.com/kubernetes/kubernetes/issues/29166)」，对应的 event 如下：

```
Warning     FailedSync Error syncing pod, skipping: timeout expired waiting for volumes to attach/mount for pod "cinder-init-jrryr"/"default". list of unattached/unmounted volumes=[default-token-ea2n7]
```

如上例所示，这条 event 表明 Pod 的 volume 挂载因超时而失败。

要获取指定 namespace 的 Kubernetes events，运行：

```
kubectl get events --namespace <namespace-name> --sort-by='{.lastTimestamp}'
```

下图是这条排查路径的信息获取顺序——越往右的命令拿到的信息越贴近应用本身，所以不要一上手就直接 exec 进容器：

{{< figure src="/images/posts/cncf/056-how-to-guide-debugging-a-kubernetes-application/01-flow.svg" caption="Pod 不 Ready 或服务 5xx 时，先看 events 与 describe 拿到「谁拒绝了它、为什么重启」，再看日志与容器内实测；跳过前两步直接 exec，往往只能确认现象而找不到原因。" >}}

## 调试 Pod 与容器

### 容器日志

调试容器最直接的方式是通过日志机制。在 Kubernetes 中，除非配置了默认之外的方式（例如写入 *.log* 文件），每个容器通常都输出到标准输出（stdout）和标准错误（stderr）。

应用日志可以用下面的命令取到：

```
kubectl -n logs <pod-name> 
kubectl -n logs <pod-name>  --container <container-name>.
```

更多 kubectl 日志示例见[这份速查表](https://kubernetes.io/docs/reference/kubectl/cheatsheet/#interacting-with-running-pods)。

> 💡 **译注**：上面两行命令在原文里就少了子命令，照抄会报错。正确形式是 `kubectl -n <namespace> logs <pod-name>`，多容器 Pod 再加 `-c <container-name>`。之所以容易写错，是因为 `-n` 后面跟的是 namespace，而 `logs` 这个动词必须紧跟 `kubectl`；一旦顺序颠倒，kubectl 会把 `logs` 当成 namespace 名，报 "No resources found"。排障时先把命令写对，可以省掉一轮自我怀疑。

不过，当 Pod 被终止或从节点上驱逐后，对应的日志文件全都没了。为避免这种丢失，你需要让日志存储与 Kubernetes 应用的生命周期分离。这里有一个用 ELK stack 做集中式日志的例子。

### Pod 阶段

Pod 的生命周期由[五个阶段](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)组成，如下所述：

运行以下命令，可以看到 Pod 实际的阶段与状态：

```
kubectl describe pod <pod-name> 
kubectl describe pod <pod-name>  -o wide
kubectl describe pod <pod-name>  -o yaml
```

当容器不停崩溃时，值得根据 *status* 段里的 termination exit code [判断 Pod 失败的原因](https://kubernetes.io/docs/tasks/debug-application-cluster/determine-reason-pod-failure/)。

另外，当 Pod 阶段是 *Pending* 时，说明应用因为某些问题没能启动，比如缺少权限（RBAC 角色）或超出资源 limits。这种情况下，值得看看 Kubernetes events：

```
kubectl get events --namespace <namespace-name> --sort-by='{.lastTimestamp}'
```

### liveness 与 readiness 探针

[liveness 与 readiness 探针](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)是 Kubernetes 实现高可用和自愈的关键组成部分。当 liveness 探针失败时，你的 Pod 不会处于 *Running* 阶段，Kubernetes 会不断重启它。可以用下面的命令确认：

```
kubectl describe pod <pod-name>
```

某些情况下，应用重启会比平时更久，原因可能是初始的数据索引过程让 liveness 和 readiness 探针失败。这种情况下，你需要根据应用的启动时间调整探针的阈值。

### 资源 limits 与 quota

按最佳实践，应当指定[资源 limits](https://kubernetes.io/docs/concepts/configuration/manage-compute-resources-container/)，帮助 Kubernetes 调度器判断你的应用能否放进某个节点。

在资源更紧张的 Kubernetes 环境里，集群运维人员习惯为 CPU、内存以及其他 Kubernetes 资源（比如 volume 数量、允许的 Pod 数）在集群/namespace 级别配置资源配额。

当应用不满足资源需求时，这套设置就会带来麻烦。发现这里有问题的最简单办法就是看 Kubernetes events：

```
kubectl get events --sort-by='{.lastTimestamp}'
Error from server (Forbidden): error when creating "examples/admin/resource/quota-mem-cpu-pod-2.yaml":
pods "quota-mem-cpu-demo-2" is forbidden: exceeded quota: mem-cpu-demo,
requested: requests.memory=700Mi,used: requests.memory=600Mi, limited: requests.memory=1Gi
```

如上面的例子所示，该 Pod 的内存 request 是 700 MiB。但把它加到已用的内存 request 上之后，总量超过了 memory 的 [namespace 资源配额](https://kubernetes.io/docs/tasks/administer-cluster/manage-resources/quota-memory-cpu-namespace/)，于是 Pod 无法运行。

如果你想在 namespace/集群级别监控资源配额使用情况，可以运行：

```
kubectl describe quota
kubectl describe quota --namespace <namespace-name>
```

### 进入运行中的容器拿 shell

另一种有意思的排查方式，是直接用 *kubectl exec* 在容器里执行命令、拿到一个 shell。

```
kubectl run exec-test-nginx --image=nginx
kubectl exec -it exec-test-nginx-6558988d5-fgxgg -- sh
$ ps -ef |grep kubectl
501  8507 8409   0 7:19PM ttys000    0:00.13 kubectl exec -it exec-test-nginx-6558988d5-fgxgg -- sh
```

进去之后，你就可以像在本地环境一样调试应用。注意 Pod 必须处于 *Running* 阶段才能这么做，也就是说，你没法 exec 进一个正在崩溃的容器。

关于 kubectl exec 底层是怎么工作的，可以看[这篇文章](https://erkanerol.github.io/post/how-kubectl-exec-works/)。

### sidecar 与共享进程命名空间

在一个 Pod 里跑两个容器的场景下，两个容器可以共享 volume 和网络，并借此通信。

按 [Container Design Patterns for Kubernetes](https://www.weave.works/blog/container-design-patterns-for-kubernetes/) 的说法：「sidecar 容器对主容器做扩展、与主容器协同工作。当主容器与需要为它完成的次要任务之间有清晰界限时，这个模式最适用。」

下面的 Pod manifest 展示了一个简单的 sidecar 模式：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod-with-sidecar
spec:
  volumes:
  - name: shared-logs 
    emptyDir: {}
  containers:
  - name: app-container
    image: alpine
    command: ["/bin/sh"]
    args: ["-c", "while true; do date >> /var/log/app.txt; sleep 1;done"]
    volumeMounts:
    - name: shared-logs
      mountPath: /var/log
  - name: sidecar-container
    image: alpine
    volumeMounts:
    - name: shared-logs
      mountPath: /var/log/app-logs
```

这对调试有什么帮助？共享存储加上可通过 [localhost](https://en.wikipedia.org/wiki/Localhost) 回环通信的共享网络，让你可以从另一个容器监控和排查应用——即使主应用容器正在崩溃也没关系！

如果你的应用以 Deployment 形式运行，可以直接用下面的命令增加一个 sidecar 容器：

```
kubectl edit <deployment-name>
```

改完之后，就可以像上一节说的那样，进入运行中的 sidecar 容器拿 shell。

## 调试网络

排查和调试 Kubernetes 网络问题很难。它要求你对 OSI 分层、软件定义网络、操作系统，以及云厂商特有的网络实现都有不错的理解。

Kubernetes 支持[多种](https://kubernetes.io/docs/concepts/cluster-administration/networking/)容器网络接口（CNI），每种的工作方式略有不同。例如 [Flannel](https://github.com/coreos/flannel) 依赖 VxLAN overlay 网络，把 IP 包封装在 UDP 之上传输；而 [Cilium](https://cilium.io/) 基于 Linux 内核的一项底层技术 [BPF](https://en.wikipedia.org/wiki/Berkeley_Packet_Filter)。可以看到，取决于你用哪种 CNI 实现，调试过程可能完全不同。

下面看看 Kubernetes 中一些常见的网络问题。

### 防火墙规则阻断网络流量

如果容器无法与外部世界、或与同一 Kubernetes 集群中的其他服务通信，我们需要 exec 进容器，在里面跑一个简单的 *ping* 命令来验证外部连通性：

```
kubectl exec <pod-name>
$ ping google.com
PING google.com (216.58.215.110) 56(84) bytes of data.
64 bytes from waw02s17-in-f14.1e100.net (216.58.215.110): icmp_seq=1 ttl=53 time=19.0 ms
64 bytes from waw02s17-in-f14.1e100.net (216.58.215.110): icmp_seq=2 ttl=53 time=21.8 ms
^C
--- google.com ping statistics ---
2 packets transmitted, 2 received, 0% packet loss, time 1002ms
rtt min/avg/max/mdev = 19.085/20.466/21.847/1.381 ms
```

另外，如果你想用其他网络协议测试，可以看看 [iperf](https://iperf.fr/)：

```
#  on the server side container
iperf -s -p 8081 -u
# on the client side container
iperf -c 172.28.128.123 -u -p 8081 -b 1K
```

更多细节可以看 Kubernetes Network Benchmarking with iperf。

### Kubernetes Service 不工作

在开始调试 Service 的 endpoint 之前，必须先确认 Service 名字能被 DNS 解析。为此，可以 exec 进 Pod 运行：

```
nslookup <service-name>
Address 1: 10.0.0.12 kube-dns.kube-system.svc.cluster.local
```

当 Service 的 *spec.selector* 段定义不正确时，一个常见现象就是 endpoints 段是空的。用下面的命令确认你的 Pod 是否被 Service 选中：

```
kubectl get endpoints <service-name>
NAME        ENDPOINTS
hostnames   10.244.0.5:9376,10.244.0.6:9376,10.244.0.7:9376
```

更多信息见 [Debug Services](https://kubernetes.io/docs/tasks/debug-application-cluster/debug-service/)。

### 网络策略阻断 Kubernetes namespace 之间的流量

当容器无法跨 Kubernetes namespace 通信时，原因可能是 Network Policy 拦截了流量。

下面的 Network Policy 选中所有 Pod，但不允许任何入站流量到这些 Pod：

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector: {}
  policyTypes:
  - Ingress
```

你可以用下面的命令查看所有策略：

```
kubectl describe networkpolicy -o yaml --all-namespaces
```

## 结语

本文回顾了一些在 Kubernetes 集群上排查和调试应用的技巧。当然，在 Kubernetes 这样动态的环境里，要预测并覆盖大多数问题并不容易，很多情况下仍会有意外。但希望读完之后，你对可能遇到什么、以及修复最常见问题的整体流程有了更清楚的认识。

## 总结

- 排障的信息来源有固定顺序：`kubectl get events` / `describe pod` 看清状态机与拒绝原因，`logs` 拿应用侧报错，最后才 `exec` 进容器实测。Pod 卡 Pending 时 `get pods` 里信息极少，只有 events 会说清是配额、RBAC 还是调度失败。
- 「超限」有两种完全不同的后果：内存超 limit 被 OOMKill（退出码 137），CPU 超 limit 只被 throttle 变慢。前者要改内存请求与限制，后者要考虑调 CPU limit 或减少单请求计算量，别把两者混为一谈。
- 探针语义别搞反：liveness 失败触发重启，readiness 失败只是从 Service endpoints 摘除流量。应用启动慢（如建索引）应向 startupProbe 或调大 `initialDelaySeconds`/`failureThreshold`，而不是简单关掉 liveness。
- 日志必须与 Pod 生命周期解耦：容器被终止或被驱逐后本地日志随之消失，所以要么上集中式日志（如 ELK），要么用 sidecar 把日志写到共享 emptyDir 之外的地方。
- sidecar + 共享 emptyDir + localhost 回环，是主容器崩溃时仍能观测、抓日志、跑 `ps`/`tcpdump` 的最后一招；但 `kubectl exec` 要求容器处于 Running，崩溃中的容器只能用 sidecar 或 `--previous` 日志看。
- 网络问题按 DNS → endpoints → NetworkPolicy 三层验证：先 `nslookup` 确认名字能解析，再 `kubectl get endpoints` 确认 Service 选中了 Pod，最后查 `default-deny` 这类策略是否把流量拦了。CNI 实现（Flannel 的 VxLAN 与 Cilium 的 BPF）决定了具体抓包方式，别用同一套方法硬套。
