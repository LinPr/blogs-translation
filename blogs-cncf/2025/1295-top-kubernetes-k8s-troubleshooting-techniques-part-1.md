# 十大 Kubernetes 故障排查技巧（上）

> 原文标题：Top Kubernetes (K8s) Troubleshooting Techniques – Part 1
> 原文链接：https://www.cncf.io/blog/2025/09/12/top-kubernetes-k8s-troubleshooting-techniques-part-1/
> 发布日期：2025-09-12

---

## 核心要点

- CrashLoopBackOff 的根因大多不在容器本身：用 `kubectl logs --previous` 看上一次崩溃实例的输出，往往能直接读到 `DATABASE_URL` 缺失这类配置错误。
- `ImagePullBackOff` 用三行命令闭环定位：`get pods` 看状态、`describe pod` 看 `Failed to pull image`、再用 `kubectl create secret docker-registry` + `patch deployment` 注入 `imagePullSecrets`。
- 节点 `NotReady` 最常见的具体原因是 `DiskPressure`，`journalctl --vacuum-time=3d` 清掉三天前的日志就能让 kubelet 恢复到 `Ready`。
- Service 连不通时先看 `kubectl get endpoints`：端点为空说明 selector 与 Pod label 不匹配，这一条能排掉大部分「服务发现失败」的误判。
- OOMKilled 的关键判据是节点内存使用率超过 **80%**，而缺少 `memory limit` 的 Pod 会无约束吃掉节点内存并拖垮同节点其他工作负载。
- HPA 的常用起步参数是 `--cpu-percent=70 --min=2 --max=10`，配合 `kubectl get hpa` / `describe hpa` 验证是否真的在工作。

## 导读

Kubernetes 把「容器编排」这件事做得很好，代价是把排障的面拉宽了：同一个「服务不可用」现象，可能出在镜像拉取、容器启动、节点健康、Service 端点、资源限额五个完全不同的层。这篇文章按五个最常见的故障现象组织——CrashLoopBackOff、ImagePullBackOff、NotReady、Pending / 连不通、OOMKilled——每个现象给一条可复制的命令序列和判断依据。原文是 Middleware 博客的「Top 10」系列上半部分，本篇覆盖前五个。

---

不管 Kubernetes 有多流行，即便是最有经验的 DevOps 工程师，也有需要排查 Kubernetes 问题的时候。它擅长在大规模下处理容器化应用，但也带来了独特的排障挑战。

本文介绍每位 [DevOps](https://middleware.io/blog/what-is-devops/) 工程师都应掌握的十大 Kubernetes 排障技巧。这些技巧来自真实场景，展示如何快速、可靠地解决常见且关键的 Kubernetes 问题。

## 1. 修复 Pod 的 CrashLoopBackOff 错误

Kubernetes 中最常见、最令人沮丧的问题之一，是 Pod 在重启过程中反复崩溃，即 CrashLoopBackOff 错误。它发生在容器未能正确启动、而 Kubernetes 不断尝试重启它、从而陷入失败循环的时候。

下图是从现象到根因的收窄路径：

{{< figure src="/images/posts/cncf/1295-top-kubernetes-k8s-troubleshooting-techniques-part-1/01-crashloop-debug.svg"
    caption="CrashLoopBackOff 的四步排查链路：先看 Pod 状态与重启次数，再读 Events，再看当前日志，日志为空时回退到上一次崩溃实例的日志。" >}}

### 第 1 步：列出所有 Pod

调试这个错误的第一步，是先对命名空间里运行的所有 Pod 有个全局视图。可以用下面的命令：

```
kubectl get pods
```

它会显示每个 Pod 的状态、重启次数与存活时长。状态为 `CrashLoopBackOff` 的 Pod 明确表示存在需要立刻处理的问题。

### 第 2 步：describe 受影响的 Pod

确定有问题的 Pod 之后，用 `describe` 命令检查它的内部细节：

```
kubectl describe pod
```

它会给出配置信息、近期事件与消息，这些可能指示崩溃原因。要特别关注 **Events** 部分，它能帮你定位镜像拉取失败、配置缺失或权限错误之类的问题。

### 第 3 步：查看容器日志

日志对理解容器内部出了什么事至关重要。用下面的命令访问 Pod 日志：

```
kubectl logs
```

如果 Pod 在产生日志之前就失败了，你可能会发现日志是空的。这种情况下用 `--previous` 标志查看上一次失败容器实例的日志。这通常能揭示根因，尤其当容器在有意义的活动发生之前就退出时。

*如果你要实时调试 Pod，别错过我们关于* [*用 kubectl tail 日志*](https://middleware.io/blog/kubectl-logs-tail/) *的详细指南，它带你走一遍 `-tail`、`-f` 以及更高级的标志用于实时排障。*

**示例场景**：

我们走一个实际例子：

1. 运行 `kubectl get pods` 并观察输出：

```
kubectl get pods

my-webapp-pod   0/1   CrashLoopBackOff   5 (2m ago)
```

Pod `my-webapp-pod` 在反复崩溃。

2. 尝试 describe 这个 Pod：

```
kubectl describe pod my-webapp-pod
```

如果这没有给出有用的洞察，问题可能在容器日志里。

3. 检查上一次实例的日志：

```
kubectl logs my-webapp-pod --previous:

Error: DATABASE_URL environment variable is not set

Process exiting with code 1
```

日志显示 `DATABASE_URL` 环境变量缺失。这解释了容器为何失败：里面的应用期待一份并未提供的配置。

CrashLoopBackOff 错误常常源于配置错误，例如缺少环境变量、命令写错或依赖失败。通过系统性地检查 Pod、describe 其事件、查看日志（包括上一次容器实例的日志），你可以高效地定位并解决底层原因。

## 2. 排查 Deployment 失败：ImagePullBackOff

当 Kubernetes 因认证问题或镜像名写错而无法拉取容器镜像时，会触发 `ImagePullBackOff` 错误。

### 第 1 步：找出有问题的 Deployment

先检查 Deployment 的状态：

```
kubectl get deployments
```

该命令显示所有 Deployment 及其副本数。密切关注 **READY** 列。例如状态为 "0/3" 表示没有任何 Pod 成功启动，这提示问题在 Pod 层而不是应用本身。

要看更深入的细节，运行：

```
kubectl describe deployment
```

它会给出详细的 Deployment 数据，包括 Pod 模板、conditions 与近期事件。你可能会看到 "ReplicaSet failed to create pods" 之类的消息，这能指示底层问题。

### 第 2 步：监控 rollout 状态与历史

要实时跟踪 Deployment 的滚动发布：

```
kubectl rollout status deployment
```

在 [CI/CD 流水线](https://middleware.io/blog/what-is-a-ci-cd-pipeline/)运行期间监控 Deployment 时，这个命令很有用。

要查看 Deployment 历史：

```
kubectl rollout history deployment
```

用它确认是哪个 revision 引入了问题，并与之前可用的版本对比。

### 第 3 步：调查 ImagePullBackOff 的根因

我们列出 Pod 并找出错误：

```
kubectl get pods

my-app-7d4b8c8f-xyz   0/1   ImagePullBackOff   0   2m
```

现在检查失败的 Pod：

```
kubectl describe pod my-app-7d4b8c8f-xyz

Failed to pull image "private-registry.com/my-app:v1.2.3":

Error response from daemon: pull access denied for private-registry.com/my-app
```

这说明 Kubernetes 因凭据缺失或无效而无法访问私有容器镜像仓库。

### 第 4 步：用 Secret 修复 ImagePullBackOff

要解决这个问题，创建一个 Kubernetes Secret 来安全地保存私有仓库凭据：

```
kubectl create secret docker-registry my-registry-secret \

  --docker-server=private-registry.com \

  --docker-username=myuser \

  --docker-password=mypassword \

  --docker-email=my@email.com
```

现在给 Deployment 打补丁，让它引用这个 Secret：

```
kubectl patch deployment my-app -p '{"spec":{"template":{"spec":{"imagePullSecrets":[{"name":"my-registry-secret"}]}}}}'
```

打好补丁后，Kubernetes 会用正确的凭据重新触发部署。可以用下面的命令监控新的 rollout：

```
kubectl rollout status deployment my-app
```

> 💡 **译注**：这里容易踩的坑是「改了 Secret 但 Pod 没变」。`imagePullSecrets` 属于 Pod 模板的一部分，只有模板变了才会触发新 ReplicaSet；如果你只是更新了已存在的 Secret 内容（比如换了 token），已经处于 `ImagePullBackOff` 的 Pod 不会自动重试成功——要么删掉 Pod 让 Deployment 重建，要么 `rollout restart`。这也是为什么文中用 `patch` 改模板而不是改 Secret：改模板才能保证新 Pod 一定带上新凭据。

## 3. 修复 NotReady 节点错误

另一个经常遇到的错误是节点上的 `NotReady` 状态，它会阻塞 Pod 调度并扰乱工作负载。如果节点上的 kubelet 无法与 server 通信，或者节点未通过健康检查，就会出现 `NotReady` 状态，阻止 Pod 被调度，通常导致应用不可用。

### 第 1 步：检查节点状态

首先检查所有节点的状态：

```
kubectl get nodes -o wide
```

该命令列出集群所有节点，显示其状态、容器运行时、IP 地址与操作系统信息。`-o wide` 标志给出额外上下文，帮助识别节点级问题，例如操作系统不一致，或节点位置相关的模式（比如某个子网内的统一故障）。

### 第 2 步：检查节点 condition 与问题

用下面的命令查看节点的资源容量与健康状态的详细视图：

```
kubectl describe node | grep -A 5 "Capacity\|Allocatable"
```

这会显示节点的可分配资源是在限额之内，还是已被过度使用。

例如，假设你有一个显示 `NotReady` 状态的节点：

```
kubectl get nodes
worker-node-1   NotReady   5d   v1.28.0
```

### 第 3 步：进一步调查

```
kubectl describe node worker-node-1

Conditions:

Type          Status  LastHeartbeatTime  LastTransitionTime  Reason                Message

DiskPressure  True    Mon, 01 Jan 2024   Mon, 01 Jan 2024    KubeletHasDiskPressure  kubelet has disk pressure
```

**修复磁盘压力问题**

在这个例子里，节点报告磁盘压力，通常是因为分区或日志占用了过多空间。

要解决它，用下面的命令清理系统日志：

```
sudo journalctl --vacuum-time=3d
```

它会删除三天之前的日志并释放磁盘空间，帮助 kubelet 让节点回到 `Ready` 状态。

## 4. 诊断 Service 与网络问题：Pending 错误

当 Service 或 Pod 卡在 `Pending` 状态时，Kubernetes 排障就变得必要了。这通常意味着 selector 不匹配、网络配置错误，或 DNS 解析有问题。

Service 连通性问题属于 Kubernetes 中最令人沮丧的一类。先列出所有 Service 以核对其配置：

```
kubectl get services --all-namespaces
```

该命令返回 Service 类型与网络细节，包括 IP 地址与端口。

### 第 1 步：核对 Service

要判断某个 Service 是否缺少匹配的 Pod，用下面的命令列出 endpoints：

```
kubectl get endpoints
```

如果某个 endpoint 为空，说明没有 Pod 匹配该 Service 的 selector——这通常是连接失败的根因。

你可以进一步检查 Service 配置，核对用于定位 Pod 的 label：

```
kubectl describe service
```

把 Service 里的 selector label 与 Pod 上的实际 label 做对比，确保它们一致。

下图给出连不通时的排查顺序：

{{< figure src="/images/posts/cncf/1295-top-kubernetes-k8s-troubleshooting-techniques-part-1/02-service-debug.svg"
    caption="Service 排查的四步：列出 Service → 看 endpoints 是否为空 → 在 Pod 内测 DNS 解析 → 测 HTTP 健康端点是否可达。" >}}

### 第 2 步：检查集群内的 DNS 问题

如果微服务之间的通信失败导致了 `Pending` 状态，DNS 解析可能就是原因。你可以在 Pod 内运行下面的命令：

```
nslookup my-service

nslookup my-service.d
```

如果 DNS 名称无法解析到 IP 地址，集群的 DNS 配置很可能有问题。

**测试 HTTP 连通性**

要确认 Service 是否正确响应，用下面的命令测试其端点：

```
wget -qO- my-service:80/health
```

如果请求失败，可能指示 Service 配置有问题、网络策略有问题，或 Pod selector 写错了。

## 5. 排查资源占用过高：解决 OOMKilled 错误

监控资源是 Kubernetes 排障的关键部分，它让集群保持健康、应用性能保持最优。当容器超出分配给它的内存限额时，Kubernetes 会强制终止它，产生那个臭名昭著的 `OOMKilled` 错误。这可能导致 Pod 被驱逐、应用不可用，或性能严重退化。

### 第 1 步：检查资源用量

要找出内存消耗大的节点与 Pod：

```
kubectl top nodes
```

该命令提供跨节点的实时资源用量。如果某个节点的内存使用率超过 80%，它就可能处于触发 OOMKilled 错误的风险中。

你也可以查看 Pod 级别的资源用量，并按 CPU 或内存排序：

```
kubectl top pods --all-namespaces --sort-by=cpu

kubectl top pods --all-namespaces --sort-by=memory
```

这些命令帮你定位集群中最吃资源的 Pod。

*用 Middleware 的 [K8 agent](https://docs.middleware.io/agent-installation/kubernetes/kubernetes-agent) 实时跟踪 OOMKilled 及其他错误。*

### 第 2 步：调查资源配额、限额与自动扩缩容

理解并监控资源限额至关重要。要检查所有命名空间的配额：

```
kubectl describe quota --all-namespaces
```

[内存泄漏](https://middleware.io/blog/memory-leaks/)常常表现为内存用量随时间逐步上升。你可以用下面的命令每 5 秒监控一次 Pod 的实时内存消耗：

```
watch -n 5 'kubectl top pod memory-hungry-app'
```

这有助于发现内存泄漏或逐步增长的内存占用。

*在内存问题压垮 Pod 之前就避开它。了解如何通过 [Kubernetes 监控](https://middleware.io/blog/kubernetes-monitoring/)尽早发现它们。*

### 第 3 步：检查 Pod 的资源 requests 与 limits

如果 Pod 缺少内存限额，它们可能吃掉过多资源，进而影响其他工作负载。要检查资源 requests 与 limits：

```
kubectl describe pod memory-hungry-app | grep -A 10 "Requests\|Limits"
```

这是一个有用的 Kubernetes 排障技巧，用来找出哪些 Pod 缺少恰当的内存限制。

### 第 4 步：缓解资源相关问题

要防止 OOMKilled 错误并自动平衡资源用量，你可以配置 Horizontal Pod Autoscaling（HPA）。

专业提示：用自动扩缩容来应对资源尖峰。例如，按 70% CPU 使用率自动扩缩一个 Deployment：

```
kubectl autoscale deployment my-app --cpu-percent=70 --min=2 --max=10
```

你可以验证[自动扩缩容](https://middleware.io/blog/what-is-autoscaling/)是否已启用并正常工作：

```
kubectl get hpa

kubectl describe hpa my-app
```

主动管理资源限额并启用自动扩缩容，有助于防止 OOMKilled 错误，并让应用性能更平稳。

下图把 OOMKilled 的处置收敛成四步：

{{< figure src="/images/posts/cncf/1295-top-kubernetes-k8s-troubleshooting-techniques-part-1/03-oomkilled.svg"
    caption="OOMKilled 的四步处置：量化用量 → 查配额与泄漏 → 补 memory limit → 用 HPA 吸收尖峰。" >}}

## 使用监控与追踪工具

虽然 `kubectl` 这类内置工具对初步调试必不可少，但在处理复杂的分布式系统时它们可能力不从心。这正是第三方可观测性平台发挥作用的地方。例如 Middleware 提供了一套完整的可观测性方案，能对你的 Kubernetes 集群提供更深入的可见性。

## 总结

- **排障的起点永远是「当前状态」，不是「猜测」。** 五类故障各自都有第一条命令：`get pods`（状态与重启数）、`get deployments`（READY 列）、`get nodes -o wide`、`get endpoints`、`top nodes`。跳过这一步直接改配置，绝大多数时候是在浪费时间。
- **`describe` 的 Events 是最被低估的信息源。** 镜像拉取失败、配置缺失、权限错误、磁盘压力都写在里面；日志看不到的东西，事件里往往有。
- **`--previous` 是崩溃循环的专用开关。** 容器在启动阶段就退出时当前实例没有日志，必须回看上一次崩溃实例的 stdout/stderr。
- **注意「改了但没生效」这类陷阱。** `imagePullSecrets` 属于 Pod 模板，只改 Secret 内容不会让卡在 `ImagePullBackOff` 的 Pod 重试成功；同理，`Pending` 状态下改 selector 后要确认 endpoints 真的有了新条目。
- **资源类问题要分两层看。** 节点层看 `top nodes` 与 `DiskPressure` 之类的 condition，Pod 层看 `Requests` / `Limits` 是否缺失；只补 HPA 而不补 limit，只是把 OOMKilled 推迟发生。
- **本文是「Top 10」的上半部分。** 覆盖的五类故障（启动、拉镜像、节点、Service、资源）恰好是最常见的那一半；复杂分布式系统的排障仍需引入第三方可观测性平台补齐 tracing 与跨服务视图。
