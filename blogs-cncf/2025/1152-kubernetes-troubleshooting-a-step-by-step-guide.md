# Kubernetes 故障排查：一步一步的实战指南

> 原文标题：Kubernetes Troubleshooting: A Step-by-Step Guide
> 原文链接：https://www.cncf.io/blog/2025/03/13/kubernetes-troubleshooting-a-step-by-step-guide/
> 发布日期：2025-03-13

---

## 核心要点

- `CrashLoopBackOff` 不是一种故障原因，而是一种现象：Kubelet 反复重启崩溃的容器，退避间隔按 3s、6s 逐步翻倍，直到累积到 40s 量级。
- 崩溃循环的两大主因是 **OOM Killed**（申请的内存小于实际需求，或代码存在内存泄漏）与 **CPU Throttling**（CPU 配额被打满，进程被限流）。
- 修 OOM 的路径是改 Deployment 模板里的 `resources.limits`；修 CPU 限流的路径同理——同一份模板改 CPU 配额，然后在监控面板上复查利用率是否回落。
- 环境变量/Secret 配错会表现为 **502 Bad Gateway**，排查入口是 Pod manifest 与 ConfigMap 的交叉核对，尤其注意数据库 URL 这类「看起来对、实际指向错误实例」的字段。
- 数据库连不上时，先用 ephemeral container 进 Pod 执行 `telnet` 测连通性；`connection refused` 有可能不是网络问题，而是数据库 Pod 处于休眠（hibernation）状态。
- 这四个案例的共同套路是：**先看 manifest 拿「原因」，再改配置，最后用监控或实测验证**，而不是先怀疑代码。

## 导读

这是一篇以实操为主的排查手册，作者用四个高频故障（CrashLoopBackOff、CPU 限流、环境变量与 Secret 挂载错误、数据库连接失败）串起一条统一的排查路径：从 Pod manifest 里读出事件与状态，定位是资源不足还是配置错误，改完再验证。文章的工具载体是 Devtron 的可视化面板，但它给出的判断逻辑与工具无关——`kubectl describe`、`kubectl logs` 同样适用。读完后你会得到一套可复用的顺序：先确认「现象是不是 CrashLoopBackOff」，再区分「OOM」与「CPU 限流」，最后才去查配置与网络。

---

在软件行业的现代阶段，微服务架构与 Kubernetes 已成为全球范围内被普遍采用的方案，组织用它来追求可伸缩性与运维效率。这些前沿技术在帮助组织大规模运转的同时，也让穿越其复杂度变得困难——你必然会遇到各种错误与错误配置，它们会拖慢你抵达生产服务器的节奏。这篇博文将讨论最常见的 Kubernetes 错误及其解决方案。

## **我们将讨论的错误**

- 容器 CRASHLOOPBACKOFF 问题（OOM Killed 与 CPU 限流）。
- 环境变量/Secret 挂载问题。
- 数据库连接问题。

## **容器 CRASHLOOPBACKOFF 问题**

先理解这个问题本身。CRASHLOOPBACKOFF 一般出现在容器因内部代码故障而崩溃，或无法连上它所需的依赖时。Kubelet 负责创建 Pod 并启动其中的容器。随着容器不断崩溃，Kubelet 会不停尝试重启容器，于是形成崩溃循环。在这个循环里，从容器崩溃到容器重启之间会有一段时延，这就是 backoff 时间，而 backoff 时间会随每次重启不断增长。

为了理解 CRASHLOOPBACKOFF 的流程，我们举个例子：假设我们要在 Kubernetes Pod 里部署一个容器化应用，一旦触发部署流水线，流程会是这样：Container > Container Running > Container Stopped（原因 CRASHLOOPBACKOFF）。此时容器已启动失败，Kubelet 会在一个固定时延（比如 3 秒）后尝试重启容器。3 秒之后容器被重启，但由于存在错误配置，容器会再次失败。于是又出现一次时延，这次是 6 秒，循环继续。

下图把这个退避节奏按时间轴摊开：

{{< figure src="/images/posts/cncf/1152-kubernetes-troubleshooting-a-step-by-step-guide/01-crashloop-backoff.svg"
    caption="CrashLoopBackOff 的退避节奏：容器每崩一次，重启间隔就拉长一次，所以日志里崩溃的时间戳会越来越稀。" >}}

> 💡 **译注**：退避（backoff）递增的意义在于避免「崩溃—重启」把节点 CPU 打满。如果 Kubelet 不做退避，一个启动即崩的容器会以秒级频率反复拉起，日志与镜像拉取会把节点拖垮，而真正的错误信息反而被淹没。所以看到 `CrashLoopBackOff` 时，别急着加资源，先看 `restartCount` 与 `Last State` 里的退出码：`OOMKilled` 指向内存，`Error` + 非零退出码指向应用代码，`Completed` 则可能是启动命令写错。

现在我们知道 CRASHLOOPBACKOFF 是什么了，来看看常见原因：

- OOM Killed
- CPU Throttling

### **OOM Killed**

CRASHLOOPBACKOFF 最常见的原因是应用耗尽内存，通常称为 OOM Killed。这可能是代码里的内存泄漏，也可能是某个节点缺乏运行该应用的资源——即该节点分配到的内存少于应用的实际需求。

排查 OOMKilled 错误，意味着按应用的实际需求修正已分配的资源。如果错误原因是内存泄漏这类问题，则需要在应用代码层面做优化来修复。

排查由 OOM Killed 引起的 CRASHLOOPBACKOFF：

### **步骤 1：把应用部署到 Kubernetes**

- 当我们把 Java 应用部署到 Kubernetes 集群时，遇到了 CRASHLOOPBACKOFF 问题。让我们调查一下，试着找到解决方案。

### **步骤 2：理解原因**

- 排查任何错误的第一步，都是理解问题背后的真实原因。我们来看运行着该容器的 Pod 的 manifest。
- 在 Pod 操作里点击 manifest 即可查看。
- 查看 manifest 后，可以看到原因是 OOM Killed；再往下还能看到容器启动失败，且当前 backoff 时间已到 40s 量级。

- 我们遇到的 CRASHLOOPBACKOFF 背后的原因就是 OOM Killed。接下来看看如何排查这个错误。

### **步骤 3：排查错误**

- OOM Killed 错误源于内存不足，也就是说应用需要的内存超过了已分配的量。我们试着从应用部署模板里提高分配的资源。

在部署模板中更新所需资源之后，为保险起见，我们会到高级 YAML 部署模板里确认资源是否已更新。

既然已经为应用提高了资源，我们重新部署应用，看看它能否平稳运行。

- 我们的应用已成功部署，并平稳运行。

## **CPU Throttling**

在通过提高 Pod 内存分配解决 OOMKilled 问题之后，应用跑起来了。但我们又面临新的挑战：性能低于预期，而且 Pod 在重启。这很可能是因为分配给应用的 CPU 不足——应用正以最大容量使用已分配的 CPU。这种情况也被称为 CPU throttling。我们来看看快速的解决办法：

### **步骤 1：识别 CPU Throttling**

- 为了跟踪应用的资源利用率，我们部署了一套监控栈，如下图所示。借助 Grafana 面板，我们观察到应用正以最大 CPU 容量运行，从而出现了 CPU throttling。

### **步骤 2：提高 CPU 分配**

- 为解决这个问题，我们会提高应用的 CPU 分配。做法与上一节步骤 3 调整内存分配时类似：在应用的部署模板里修改 CPU 分配。提高 CPU 分配后的部署模板如下所示：

### **步骤 3：验证解决方案**

- 我们重新部署应用，并在 Grafana 面板上查看性能指标。

- 复查后可以确认，应用的 CPU 利用率已恢复正常，限流不再发生。

## **环境变量/Secret 挂载问题**

配置错误的环境变量与挂载不当的 Secret 会在 Kubernetes 环境中引发严重问题。这些问题可能导致应用失败、安全漏洞或难以诊断的异常行为。下面看看如何借助工具诊断并修复它们。

- 在 Kubernetes 上部署应用时，我们要处理大量环境变量与 Secret。在我们的案例里，遇到了一个 Pod 错误，它导致了 502 Bad Gateway。

为了调查，我们最初的排查步骤是检查 Pod 的 manifest。

分析 Pod manifest 后发现，不正确的环境变量与 Secret 触发了该错误。我们来看一下自己的配置与 Secret，并做交叉核对。

交叉核对时，我们发现数据库 URL 存在错误配置。我们把正确的 URL 替换进去。

在 ConfigMap 中更新取值之后，我们重新部署应用来验证修复。

现在应用已恢复正常运行，我们来看看能否访问到数据。

> 💡 **译注**：为什么这类问题会表现为 502 而不是应用报错？因为 502 是网关（Ingress controller 或反向代理）返回的：应用进程要么没起来，要么起来了但连不上依赖，网关的上游健康检查失败，于是把请求判为「后端不可用」。所以看到 502 时，正确的第一反应是「后端真的在服务吗」，而不是「网关坏了」——去读 Pod manifest 与 `kubectl logs` 往往能直接看到数据库 URL 或 Secret 键名写错。

## **数据库连接问题**

「数据库连接问题」指的是无法建立或维持到数据库的连接。这类问题可能由多种原因造成，例如数据库凭证不正确、网络问题、数据库服务器停机，或数据库设置配置错误。

下面看看我们如何排查应用的数据库连接问题：

- 为调查数据库连接问题，我们会通过 Devtron 在应用 Pod 上部署一个 ephemeral container（临时容器）。启动后，我们用 `telnet` 命令测试数据库连接。
- 要启动 ephemeral container，请依次进入 **Pod > Terminal > Launch Ephemeral Container**。

执行 `telnet` 命令后，我们收到 “connection refused” 错误，说明无法连接远程主机（也就是我们的数据库）。

我们来看一下数据库：可以看到我们应用的数据库处于休眠（hibernation）状态。所以连接被拒绝的原因是数据库休眠了。

为解决这个问题，我们会扩容数据库 Pod，然后在 ephemeral container 上再次用 `telnet` 命令测试连接。

重新测试数据库连接后，可以看到连接已成功建立。

数据库连接问题也解决了，应用同样恢复正常运行。我们应当能够取到数据了。

## **结论**

调试 Kubernetes 一直是个复杂的任务，涉及多次上下文切换与在繁复命令之间的穿行。Devtron 简化了这一过程，它通过一个直观的面板让调试与管理 Kubernetes 更容易，该面板提供对 Kubernetes 环境的全面视图。Devtron 充当 Kubernetes 生态的中心枢纽：除了直观面板上能处理大部分事情，它还提供集群与 Pod 的终端，用户可以在其中执行编辑当前生效的 manifest、查看当前 manifest、检查事件、下载文件、监控日志等各种操作。有了 Devtron，故障排查变得更直接，因为与命令行工具搏斗的冗长过程被抽象掉了。为进一步增强排查能力，Devtron 的 Resource Watcher 特性会自动修复 Kubernetes 问题，提供额外的优势。在 Kubernetes 排查系列的后续博文中，我们会看更多 Kubernetes 世界里的常见问题，以及如何通过 Devtron 处理它们。

## **FAQ**

#### **Kubernetes 中 CRASHLOOPBACKOFF 错误由什么引起？**

CRASHLOOPBACKOFF 发生在容器反复崩溃时，通常源于错误配置或资源不足。

#### **如何修复 Kubernetes 中的 OOMKilled 错误？**

通过提高内存分配，或优化应用的内存使用来修复 OOMKilled 错误。

#### **Kubernetes 中的 CPU throttling 是什么，如何解决？**

CPU throttling 发生在应用超出已分配的 CPU 时，通过提高 CPU 资源来解决。

#### **Kubernetes 中数据库连接问题的常见原因有哪些？**

常见原因包括凭证不正确、网络配置错误，或数据库 Pod 处于休眠状态。

---

## 总结

- **先分辨现象与原因。** `CrashLoopBackOff` 是 Kubelet 的行为，不是根因；真正的根因在 `Last State` 的退出码里——`OOMKilled`、非零 `Error`、`Completed` 分别指向三条完全不同的排查线。
- **资源类问题要用「改配额 → 再验证」闭环。** 提高 `resources.limits` 只能解决「配额小于真实需求」，若根因是内存泄漏，加多少内存都会再次 OOM，必须回到代码层做优化。
- **CPU 限流的证据在监控，不在日志。** 面板上 CPU 打满并伴随 `container_cpu_cfs_throttled_seconds_total` 上升，就说明该调 CPU 配额；仅凭 Pod 重启无法区分 OOM 与限流。
- **502 先怀疑后端，不怀疑网关。** 环境变量/Secret 配错会让应用连不上依赖，网关于是返回 502；排查顺序是 Pod manifest → ConfigMap/Secret 交叉核对 → 重新部署验证。
- **`connection refused` 未必是网络问题。** 用 ephemeral container 加 `telnet` 能快速区分「网络不通」与「对端没监听」，本例里对端是休眠的数据库 Pod，扩容即恢复。
- **可视化工具省的是上下文切换，不是判断力。** Devtron 这类面板把 manifest、终端、事件、日志收在一处，但定位问题靠的仍是「看状态码 → 分类 → 改配置 → 验证」这套与工具无关的流程。
