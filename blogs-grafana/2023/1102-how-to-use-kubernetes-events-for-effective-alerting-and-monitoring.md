# 如何用 Kubernetes 事件做好告警与监控

> 原文标题：How to use Kubernetes events for effective alerting and monitoring
> 原文链接：https://grafana.com/blog/how-to-use-kubernetes-events-for-effective-alerting-and-monitoring/
> 发布日期：2023-01-24

---

## 核心要点

- Kubernetes 事件是资源状态变更时自动产生的对象，**默认只保留 1 小时**，没有内置的持久化机制，过期即无法查询。
- 事件按成因可分为五类：失败（Failed）、驱逐（Evicted）、调度失败（FailedScheduling）、存储卷（Volume）、节点（Node），每一类都对应一种典型的集群故障模式。
- `kubectl get events` 只能看当下，跨时间聚合必须靠采集侧落地：Grafana Agent 的 `eventhandler_config` 集成从 Kubernetes API 拉取事件并转发到 Loki。
- 事件处理扩展提供 LogQL 查询、`cluster` 标签过滤、按状态变更 / 驱逐 / 错误告警，以及跨时间聚合能力。
- 用 DaemonSet 方式部署 Grafana Agent 且未配置 `cache_path` 时，重启会导致重复日志条目，需要在 dashboard 层去重。

## 导读

集群里「什么对象刚刚变了状态」这件事，Kubernetes 只用一个答案告诉你——事件（Event）。它足够丰富，能覆盖镜像拉取失败、节点驱逐、调度冲突、卷挂载失败、节点失联等绝大多数故障；但它也足够短命，默认一小时后就从 etcd 里消失。这篇文章先拆解事件的产生原因和五种类型，再用 Grafana Agent 的 eventhandler 集成把这一小时的窗口接成可持续查询、可告警的时间序列。读完之后，你能判断该盯哪几类事件，以及怎么把它们接进 Grafana 的可观测链路。

---

[Kubernetes](https://kubernetes.io/) 是 [Cloud Native Computing Foundation (CNCF)](https://www.cncf.io/) 生态中已毕业的项目，也是目前最知名、使用最广泛的容器编排系统。它被用来在各种环境中管理和部署容器，从基于 Raspberry Pi 的 IoT 设备，到由数百万个服务组成的企业环境。

然而，管理这些集群的团队需要知道集群中对象的状态正在发生什么，这又进一步引出了实时收集集群状态与变更信息的需求。Kubernetes 事件正是为此而生：它让你对集群有细粒度的视野，从而支撑有效的告警与监控。

本指南会讲清 Kubernetes 事件如何工作、由什么产生、存在哪里；随后再演示如何把 Grafana 接入你的 Kubernetes 环境，利用这些事件提供的信息来支撑可观测性策略。

## 什么是 Kubernetes 事件？

Kubernetes 事件是一个丰富的信息来源。这些对象可以用来监控应用与集群状态、响应故障、执行诊断。事件在集群资源（如 pod、deployment 或 node）发生状态变更时产生。

只要集群内部有事情发生，就会产生一个事件对象，让你的集群变得可见。但 Kubernetes 事件并不会贯穿集群的整个生命周期，因为并没有保留（retention）机制。它们是短命的：事件产生后只有一小时可查。（后文会演示如何借助 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 从这些事件中得到可执行的洞察。）

事件的产生原因很多，下面是最常见的几类。

### 1. 状态变更

当对集群中的对象执行某些操作时，Kubernetes 事件会自动生成。例如创建一个 pod，就会生成一个对应的事件。其他例子包括 pod 状态变为 pending、successful 或 failed，其中也涵盖 pod 被驱逐或集群故障这类原因。

请记住：service、PersistentVolume、StorageClass 等对象同样会产生事件；这里用 pod 只是为了让例子简单。

### 2. 配置变更

发生配置变更时也会产生事件。节点的配置变更可以包括横向扩容（增加副本数），或纵向扩容（升级内存、磁盘 I/O 容量或处理器核数）。

### 3. 调度

调度或调度失败场景同样会产生事件。失败可能源于容器镜像仓库访问凭证无效、资源不足，或容器未通过 liveness / readiness 探针。

这并非一份完整清单，能产生事件的原因还有很多。

## Kubernetes 事件的类型

你可以通过随时间跟踪事件数量与内容、并针对特定条件设置告警，来用 Kubernetes 事件监控系统的问题。告警与频次跟踪能确保问题被及时发现和处理。要理解如何跟踪这些事件，你需要先了解事件的五种类型。

### 1. 失败事件（Failed）

失败事件由对象 manifest 层面的错误引起，或者由从仓库拉取容器镜像时的问题引起。镜像拉取错误可能来自：

- 私有仓库的凭证不对
- 触发限流
- 镜像名或 tag 拼写错误

排查的最佳方式是确认镜像地址与 tag 是否正确。做法是在把镜像写进 manifest 之前，先用 `docker pull <image_name>` 拉一次。如果在本地拉取或下载失败，它会抛出 ImagePullBackOff 错误。镜像相关的错误有很多，但最常见的是 tag 或名字写错，其次是凭证不正确。

### 2. 驱逐事件（Evicted）

Kubelet 负责在 Kubernetes 集群的节点上运行容器。它确保所有容器健康运行，并与主节点协同以提供准确的集群状态视图。但在某些场景下，资源不足会让它把 pod 从资源受限的节点上驱逐出去。

如果还有其他资源充足的节点可用，调度器随后会把 pod 调度到那个节点上。要避免驱逐，可以用 [taint](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#taint) 阻止新 pod 被调度到利用率过高的节点上。

### 3. 调度失败事件（FailedScheduling）

Kubernetes 调度失败事件发生在没有足够合适的节点时。原因可能是节点上带有 taint、资源不足，或节点不匹配 pod / deployment 的选择器。

`FailedScheduling` 消息会给出与失败相关的条件细节，你可以据此制定解决冲突的方案。用 `kubectl describe object/object-name` 命令获取错误详情并做修正。

### 4. 存储卷事件（Volume）

只要你想为工作负载持久化数据，就需要 Kubernetes 中的持久卷。FailedMount 与 FailedAttachVolume 是常见事件，由持久卷与其 claim 之间的网络或配置错误引起，导致磁盘无法被 pod 使用。配置错误的原因包括访问模式不正确、新节点的挂载点不足，或新节点挂载了过多磁盘。

事件能让你看清应用要正常运行还需要哪些修正、错误该怎么解。排查步骤可能包括手动卸载磁盘，或用 selector、label、toleration 告诉 Kubernetes Scheduler 把 pod 启动在特定节点上。

### 5. 节点事件（Node）

[Kubernetes 节点](https://grafana.com/blog/2022/10/25/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/?pg=blog&plcmt=body-txt)是集群中运行应用、存储数据的机器。你可以在多种平台上运行 Kubernetes，包括公有云、私有云、裸金属服务器，甚至自己的笔记本。但不健康的节点会引发 5XX 错误、不健康的 deployment，以及其他频繁或不频繁出现的事件。

重启节点有助于解决这类问题，重启发生时会产生 rebooted 事件。你可以手动重启，控制平面也可以自动完成。

NodeNotReady 是节点仍处于准备模式、尚未就绪到可以调度 pod 时产生的事件。另一个节点事件是 HostPortConflict，它在集群不可达或无法连接时发生，可能源于错误的 NodePort、DaemonSet 冲突或节点故障。

## 访问 Kubernetes 事件

[Kubectl](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands) 是一个强大的 Kubernetes 工具，帮助你管理 Kubernetes 对象与资源。查看事件对象最简单的方式是 `kubectl get events`。

当你在集群里添加一个 Nginx pod 后，会看到类似下面的输出：

```
hrittik@Azure:~$ kubectl get events
LAST SEEN   TYPE    REASON      OBJECT          MESSAGE
5s          Normal   Scheduled   pod/nginxreplica   Successfully assigned default/nginxreplica to aks-nodepool1-26081864-vmss000004
5s          Normal   Pulling    pod/nginxreplica   Pulling image "nginx"
5s          Normal   Pulled     pod/nginxreplica   Successfully pulled image "nginx" in 272.563572ms
5s          Normal   Created    pod/nginxreplica   Created container nginxreplica
5s          Normal   Started    pod/nginxreplica   Started container nginxreplica
```

这里容器创建、启动与镜像拉取的细节都展示出来了。

要以 JSON 查看数据，给事件命令加上 `-o json` 标志。新命令如下：

```
kubectl get events -o json
```

你也可以用 `--namespace=${NAMESPACE}` 标志获取特定命名空间下的事件。如果需要获取与特定对象相关的事件，可以用 `kubectl describe object/object_name` 描述该对象。在对象描述的 Events 一节里，你能找到所有与该对象相关的事件。

以上面新建的 pod 为例，运行 `kubectl describe pods/nginxreplica` 就能拿到同样的 pod 事件信息，往下翻到 Events 一节即可：

```
hrittik@Azure:~$ kubectl describe pods/nginxreplica
Name:         nginxreplica
Namespace:  default
Priority:   0
Node:         aks-nodepool1-26081864-vmss000004/10.224.0.4
Start Time:   Wed, 17 Aug 2022 22:32:13 +0000
Labels:       run=nginxreplica
Annotations:  <none>
Status:     Running
IP:           10.244.0.10
IPs:
  IP:  10.244.0.10
Containers:
  nginxreplica:
    Container ID:   containerd://975825f21309b2d56af402018f3a1678812ec41ad287fe30bfd61f2430e236be
    Image:          nginx
    Image ID:       docker.io/library/nginx@sha256:790711e34858c9b0741edffef6ed3d8199d8faa33f2870dea5db70f16384df79
    Port:           <none>
    Host Port:      <none>
    State:          Running
    Started:    Wed, 17 Aug 2022 22:32:14 +0000
    Ready:          True
    Restart Count:  0
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-fbhx4 (ro)
Conditions:
  Type              Status
  Initialized       True
  Ready             True
  ContainersReady   True
  PodScheduled      True
Volumes:
  kube-api-access-fbhx4:
    Type:                   Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:          kube-root-ca.crt
    ConfigMapOptional:       <nil>
    DownwardAPI:            true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type  Reason     Age  From            Message
  ----  ------     ----   ----              -------
  Normal  Scheduled  4m28s  default-scheduler  Successfully assigned default/nginxreplica to aks-nodepool1-26081864-vmss000004
  Normal  Pulling    4m28s  kubelet         Pulling image "nginx"
  Normal  Pulled     4m28s  kubelet         Successfully pulled image "nginx" in 272.563572ms
  Normal  Created    4m28s  kubelet         Created container nginxreplica
  Normal  Started    4m28s  kubelet         Started container nginxreplica
```

事件里包含大量洞察与信息，但它天然受限：你无法查询或保留超过一小时。要得到可执行的洞察，你必须把事件抓取并保留下来，这样才能对一段时间内的聚合视图下结论。

要高效地做到这点，你需要更健壮的方案，比如 Grafana。

## Grafana Agent 与监控

[Grafana Agent](https://grafana.com/docs/agent/latest/?pg=how-to-use-kubernetes-events-for-effective-alerting-and-monitoring&plcmt=in-text) 是一个轻量级数据采集器，可以安装在 Kubernetes 集群中，采集日志、事件、trace 等遥测数据。这些数据随后可转发到 Grafana LGTM Stack（日志用 Loki、可视化用 Grafana、trace 用 Tempo、指标用 Mimir）、Grafana Cloud 或 Grafana Enterprise。无论部署哪种形态的 Grafana，你都能创建并共享动态 dashboard，对云原生应用、工具和 Kubernetes 集群做监控与告警。

借助 Grafana Agent，你可以跟踪集群里的**所有**事件——不再只是最近一小时的。

### Metrics eventhandler

[eventhandler_config](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/eventhandler-config/?pg=blog&plcmt=body-txt) 是 Grafana Agent 面向 Kubernetes 的一个集成，允许 agent 从 Kubernetes API 拉取实时事件并转发到 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——由它充当日志聚合器。Grafana Agent 可以以 Kubernetes DaemonSet 或 Deployment 的方式部署。

下图是从 Kubernetes 到 Loki 再到 Grafana 的架构与数据流：

```
  Kubernetes API                        Grafana Agent                           Grafana stack
┌──────────────────────┐                ┌──────────────────────┐                ┌──────────────────────┐
│  Event objects       │  watch         │  eventhandler_config │  push          │  Loki                │
│  pod/node/volume     │  ──────▶       │  + cluster 标签      │  ──────▶       │  retention 由它定    │
│  默认保留 1 小时     │                │  DaemonSet / Deploy  │                │  LogQL 可查          │
└──────────────────────┘                └──────────────────────┘                └──────────────────────┘
                                                                                            │ LogQL
                                                                                            ▼
                                                                                ┌──────────────────────┐
                                                                                │  Grafana             │
                                                                                │  dashboard + 告警     │
                                                                                └──────────────────────┘
```

事件的保留期由 Loki 的存储策略决定，而不是 Kubernetes；这条链路的意义就在于把「一小时的窗口」换成可长期查询的日志流。

用 DaemonSet 部署 Grafana Agent 时，由于缺少一个缓存文件（`cache_path`）来保存集成启用以来的所有日志，有时会出现日志重复的问题。因此发生重启时可能重复投递条目；不过你可以在 dashboard 层对日志去重。

Grafana 长期以来一直是 CNCF 生态中用于监控与可观测性的工具，当你为 Kubernetes 集群寻找简单方案时它很趁手。使用 event handler 扩展后，你能获得非常广泛的能力，其中最重要的包括：

- 通过 [host_filtering 与 sharding](https://grafana.com/docs/agent/latest/operation-guide/?pg=blog&plcmt=body-txt) 实现可伸缩的指标采集。
- 能够在查询之上使用 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)。
- 特定过滤器，例如用 `cluster` 加上你的集群名，来筛选特定集群的事件。
- 在状态变更、驱逐或出错时向 Slack、邮件或其他渠道告警。
- 对一段时间内的事件做聚合，从而在日志与 dashboard 中提供更完整的视图。

使用 Grafana Agent 非常简单。你需要能访问一个 Kubernetes 集群和一个 Grafana 实例（SaaS 或自托管均可）。编辑 [agent manifest](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/eventhandler-config/?pg=blog&plcmt=body-txt)，填入正确的 Loki 凭证值，然后把它应用到集群并连接到你的 [Grafana 实例](https://grafana.com/docs/agent/latest/set-up/?pg=blog&plcmt=body-txt)。

*如果你有兴趣监控自己的 Kubernetes 集群，但又不想全部自己动手，我们提供* *[Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)* *—— 覆盖各层级 Kubernetes 使用场景的完整方案，开箱即用地提供 Kubernetes 基础设施的指标、日志与 Kubernetes 事件，以及预构建的 dashboard 与告警。Kubernetes Monitoring 对所有* *[Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)* *用户开放，包括我们慷慨的免费套餐用户。如果你还没有 Grafana Cloud 账号，可以* *[今天注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)* *！*

## 总结

- **事件是「此刻」的答案，不是「历史」的答案。** Kubernetes 事件默认只保留一小时，任何跨时间的趋势、聚合、回归分析都必须先把事件采集出去。
- **盯住五类事件就抓住了大部分故障模式。** Failed 对应镜像与 manifest，Evicted 对应资源压力，FailedScheduling 对应调度约束，FailedMount / FailedAttachVolume 对应存储与网络，NodeNotReady / HostPortConflict 对应节点层问题。
- **采集侧选 Grafana Agent 的 `eventhandler_config`，落地到 Loki。** 保留期由 Loki 决定，查询用 LogQL，告警可以按 `cluster` 标签区分集群，再发到 Slack 或邮件。
- **部署方式会带来不同的坑。** DaemonSet 且未设 `cache_path` 时，重启会产生重复日志条目，需要在 dashboard 层去重；这不是数据错误，但会让计数类查询虚高。
- **`kubectl` 是排查入口，不是监控方案。** `kubectl get events`、`kubectl describe` 适合现场定位单个对象，长期可观测性必须依赖采集与存储链路。

> 💡 **译注**：Kubernetes 事件之所以只保留一小时，是因为它们和 pod、service 一样存放在 etcd 里，而 etcd 是控制平面的强一致数据库——把高频、短命、价值随时间快速衰减的事件长期堆在里面，会同时推高写入压力与存储成本。所以事件的设计定位是「给人看的现场快照」，而不是「给机器算的时间序列」。这也解释了为什么几乎所有 Kubernetes 可观测性方案的第一件事都是把事件导出：`kube-state-metrics` 导出的是对象的**状态**（desired vs. current），而事件导出的是对象的**变化过程**，前者能告诉你「现在有几个副本」，后者才能告诉你「为什么副本起不来」。
