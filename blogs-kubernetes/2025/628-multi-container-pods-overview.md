# Kubernetes 多容器 Pod 概览

> 原文标题：Kubernetes Multicontainer Pods: An Overview
> 原文链接：https://kubernetes.io/blog/2025/04/22/multi-container-pods-overview/
> 发布日期：2025-04-22
> 原文作者：Agata Skorupka（The Scale Factory）

---

## 核心要点

- Kubernetes v1.29.0 起原生支持 sidecar：把它写在 `spec.initContainers` 里，并把 `restartPolicy` 设为 `Always`，这是与经典 init container 的唯一区分点。
- 原生 sidecar 的语义是：在主容器之前启动、整个 Pod 生命周期内保持运行、主容器退出后自动终止。
- sidecar 不是默认选择。每加一个都带来复杂度、资源开销和潜在的网络延迟；能靠内置库或共享基础设施解决就不要加。
- 四种多容器协作模式：init container（启动前初始化）、ambassador（代理出向流量）、configuration helper（动态下发配置）、adapter（转换格式/协议）。
- 判断要不要加 sidecar，看的是「能否不改动原应用代码就补上横切能力」，而不是「能不能塞进同一个 Pod」。

## 导读

「sidecar」这个词被用得越来越随意，但它其实有精确的边界：在 Kubernetes 里，一个容器到底算不算原生 sidecar，取决于它在哪个数组里、以及 `restartPolicy` 写的是什么。这篇从 sidecar 模式的历史讲起，落到 v1.29 的原生实现细节，再给出四种经典多容器模式的取舍。它还明确反对滥用 sidecar——加之前先问有没有更简单的办法。读完你能分清 init container 与 sidecar 的语义差别，并知道什么时候该用哪种模式。

---

随着云原生架构持续演进，Kubernetes 已成为部署复杂分布式系统的首选平台。在这个生态中，最强大也最微妙的设计模式之一就是 sidecar 模式——它让开发者无需深入改动源码，就能扩展应用功能。

## sidecar 模式的由来

可以把 sidecar 想成摩托车上的边车，一个可靠的伴生附件。从历史上看，IT 基础设施一直在用辅助服务来承担关键任务。在容器出现之前，我们靠后台进程和辅助守护进程来管理日志、监控和网络。微服务革命改变了这种做法，让 sidecar 成为一种结构化、有意识的架构选择。

随着微服务兴起，sidecar 模式的定义变得更清晰，让开发者可以把特定职责从主服务上卸下来，而不改动它的代码。Istio 和 Linkerd 这类服务网格普及了 sidecar 代理，展示了这些伴生容器如何在分布式系统中优雅地处理可观测性、安全与流量管理。

## Kubernetes 中的实现

在 Kubernetes 中，[sidecar 容器](/docs/concepts/workloads/pods/sidecar-containers/)与主应用运行在同一个 Pod 内，从而可以通信并共享资源。

听起来这不就是在 Pod 里并排定义多个容器吗？确实如此，这也正是 Kubernetes v1.29.0 引入 sidecar 原生支持之前，sidecar 只能这么实现的原因。

现在，sidecar 容器可以在 Pod manifest 里通过 `spec.initContainers` 字段定义。让它成为 sidecar 容器的关键，是你给它指定了 `restartPolicy: Always`。下面是示例，只是完整 Kubernetes manifest 的一小段：

```
initContainers:
  - name: logshipper
    image: alpine:latest
    restartPolicy: Always
  command: ['sh', '-c', 'tail -F /opt/logs.txt']
    volumeMounts:
    - name: data
        mountPath: /opt
```

`spec.initContainers` 这个字段名可能让人困惑：想定义一个 sidecar 容器，为什么得往 `spec.initContainers` 数组里塞一条记录？`spec.initContainers` 是在主应用启动之前运行到完成的，属于一次性任务，而 sidecar 往往与主应用容器并行运行。正是带 `restartPolicy:Always` 的 `spec.initContainers`，把经典 [init container](/docs/concepts/workloads/pods/init-containers/) 与 Kubernetes 原生的 sidecar 容器区分开来，并确保它们始终保持运行。

下图对比这两者的差别：

{{< figure src="/images/posts/kubernetes/628-multi-container-pods-overview/02-init-vs-sidecar.svg" caption="两者都写在 spec.initContainers 里，唯一区别是 restartPolicy：不写就是跑完即退出的 init container，写 Always 才是常驻的 sidecar。" >}}

> 💡 **译注**：为什么 Kubernetes 要把 sidecar 塞进 `initContainers` 而不是新开一个字段？关键在于**启动顺序与退出顺序**。init container 天生具备「在主容器之前按顺序执行」的保证，复用它意味着 sidecar 一定先于应用就绪（比如日志收集器先起来，才不会漏掉应用的第一行日志）；而 `restartPolicy: Always` 又让它不会「跑完就退出」，并在主容器结束后被自动终止。代价是字段名和语义对不上，读 manifest 的人必须先看到 `restartPolicy` 才能判断这条到底是哪种容器——这也是这篇文章要专门解释这件事的原因。

## 何时该用（或该避开）sidecar

sidecar 模式在很多场景下都有用，但除非用例确实站得住脚，它通常不是首选方案。增加一个 sidecar 会带来更高的复杂度、更多的资源消耗以及潜在的网络延迟。相反，应当优先考虑内置库、共享基础设施这类更简单的替代方案。

**在这些情况下部署 sidecar：**

1. 你需要在不改动原代码的前提下扩展应用功能
2. 实现日志、监控或安全这类横切关注点
3. 处理需要现代网络能力的遗留应用
4. 设计需要独立伸缩与独立更新的微服务

**这些情况下要谨慎：**

1. 资源效率是你的首要关注点
2. 极低的网络延迟至关重要
3. 存在更简单的替代方案
4. 你想把排障复杂度降到最低

## 四种必备的多容器模式

下图是这四种模式的分工：

{{< figure src="/images/posts/kubernetes/628-multi-container-pods-overview/01-patterns.svg" caption="同一个 Pod 内共享网络命名空间与卷，四种旁路容器分别承担初始化、出向代理、配置下发和协议转换。" >}}

### Init container 模式

**Init container** 模式用于在主应用容器启动之前执行（往往是关键的）准备工作。与普通容器不同，init container 运行到完成后就终止，从而确保主应用的前置条件已经满足。

**适用于：**

1. 准备配置
2. 加载 secret
3. 校验依赖是否可用
4. 执行数据库迁移

init container 让应用无需改动代码，就能在一个可预测、受控的环境中启动。

### Ambassador 模式

ambassador 容器提供 Pod 本地的辅助服务，为访问某个网络服务暴露出简单入口。通常，ambassador 容器代表应用容器发起网络请求，并负责服务发现、对端身份校验、传输加密这类难题。

**在以下需求下最合适：**

1. 把客户端连接相关的关注点卸载出去
2. 实现与语言无关的网络能力
3. 增加 TLS 之类的安全层
4. 构建健壮的熔断与重试机制

### Configuration helper 模式

*configuration helper* sidecar 动态地向应用提供配置更新，确保应用始终能拿到最新设置，同时不中断服务。通常，这个 helper 需要在应用能够成功启动之前先提供一份初始配置。

**使用场景：**

1. 获取环境变量与 secret
2. 轮询配置变更
3. 把配置管理与应用逻辑解耦

### Adapter 模式

*adapter*（有时也叫 *façade*）容器让主应用容器与外部服务之间可以互操作。它通过转换数据格式、协议或 API 来做到这一点。

**优势：**

1. 转换遗留数据格式
2. 桥接通信协议
3. 促成不匹配的服务之间完成集成

## 小结

sidecar 模式提供了极大的灵活性，但它不是万能药。每增加一个 sidecar，就多一分复杂度、多一份资源消耗，也可能多一层运维负担。始终先评估更简单的替代方案。

关键在于有策略地实施：把 sidecar 当作解决特定架构难题的精密工具，而不是默认选项。用得对，它们能在容器化环境中改善安全、网络与配置管理。

明智地选择，谨慎地实施，让你的 sidecar 提升整个容器生态。

---

## 总结

- **术语要精确**：在 Kubernetes 语境下，「sidecar」特指写在 `spec.initContainers` 且 `restartPolicy: Always` 的容器，不是「Pod 里有第二个容器」的泛称。
- **它复用了 init container 的时序保证**：先于主容器启动，因此不会漏掉应用早期的日志或流量；主容器退出后自动终止，不会留下孤儿进程。
- **默认答案是「不加」**：能靠应用内置的库、或集群层面的共享基础设施解决的，就不要引入进程外的旁路容器。
- **四种模式对应四种职责边界**：初始化用 init container、出向网络用 ambassador、配置用 configuration helper、协议差异用 adapter——模式选错的代价是后续排障时找不到责任方。
- **每个 sidecar 都是一份长期运维成本**：它有自己的镜像、资源请求、健康探针与升级节奏，评估时要把它当作一个独立服务来算账。
