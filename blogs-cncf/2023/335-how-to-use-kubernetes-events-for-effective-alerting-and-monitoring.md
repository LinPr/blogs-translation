# 如何用 Kubernetes 事件做好告警与监控

> 原文标题：How to use Kubernetes events for effective alerting and monitoring
> 原文链接：https://www.cncf.io/blog/2023/03/13/how-to-use-kubernetes-events-for-effective-alerting-and-monitoring/
> 发布日期：2023-03-13
> 原文作者：Hrittik Roy

---

## 核心要点

- Kubernetes 事件由集群资源（pod、deployment、node 等）的状态变化触发，但**没有任何保留机制，只在产生后 1 小时内可用**。
- 五类最值得盯的事件：失败（Failed，如 `ImagePullBackOff`）、驱逐（Evicted）、调度失败（`FailedScheduling`）、卷事件（`FailedMount` / `FailedAttachVolume`）、节点事件（`NodeNotReady`、`HostPortConflict`）。
- `kubectl get events` 只能看到当下的快照，`kubectl describe <obj>` 的 Events 段也只覆盖对象相关的那几条，两者都解决不了留存问题。
- 可行的留存方案是 Grafana Agent 的 `eventhandler_config` 集成：从 Kubernetes API watch 事件、转发给 Loki，再在 Grafana 里做仪表盘与告警。
- Agent 以 DaemonSet 部署时若没配 `cache_path`，重启会产生重复日志，需要在仪表盘层面去重。
- 这套链路的价值在 LogQL：可以按 `cluster` 过滤、跨时间聚合，并把状态变化、驱逐、错误推到 Slack 或邮件。

## 导读

这篇文章解决一个很具体的落差：Kubernetes 每天都在产生大量事件，但 `kubectl get events` 只能看到最近一小时，出了事想回溯就没数据了。作者先梳理事件从哪来、有哪五种最该关心的类型，再指出原生手段的天花板，最后给出 Grafana Agent + Loki 的留存与告警链路。读者能拿到的不只是一个部署方法，还有事件告警该关注哪些 reason、以及 DaemonSet 部署下重复日志这类实际坑。文章偏工程实践，不含复杂架构，重点在「怎么把一次性信息变成长时间可查的信号」。

---

[Kubernetes](https://kubernetes.io/) 是 [Cloud Native Computing Foundation（CNCF）](https://www.cncf.io/)生态中的毕业项目，也是当下最突出、使用最广泛的容器编排系统。它被用来在各种各样的环境里管理和部署容器，从基于树莓派的 IoT 设备，到由数百万服务组成的企业环境。

然而，管理这些集群的团队需要知道集群中对象状态正在发生什么，这就带来一个需求：收集关于集群状态与变化的实时信息。Kubernetes 事件正好满足这一点，它让你对集群有细致的视图，并支撑起有效的告警与监控。

在本指南中，你将了解 Kubernetes 事件如何工作、由什么产生、存放在哪里。你还会学到如何把 Grafana 接入你的 Kubernetes 环境，以便有效利用这些事件提供的信息来支撑你的可观测性策略。

## 什么是 Kubernetes 事件？

Kubernetes 事件是丰富的信息来源。这些对象可用于监控应用与集群状态、响应故障、执行诊断。事件在集群资源——例如 pod、deployment 或 node——状态发生变化时产生。

集群内部只要发生了什么事，就会产生一个事件对象，提供对集群的可见性。然而，Kubernetes 事件并不会在集群整个生命周期内持久保存，因为没有保留（retention）机制。它们是短暂的，只在事件产生后的 1 小时内可用。（本文稍后会展示如何利用 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 从这些事件中获得可执行的洞见。）

事件产生的原因有很多，下面是几种最常见的情形。

### 1. 状态变化

当对集群中的对象执行某些操作时，Kubernetes 事件会自动产生。例如 pod 被创建时，就会创建一个对应的事件。其他例子包括 pod 状态变为 pending、successful 或 failed。这也涵盖 pod 被驱逐（eviction）或集群故障等原因。

请记住：service、PersistentVolume、StorageClass 等其他对象也会产生事件；这里用 pod 举例只是为了简单。

### 2. 配置变更

发生配置变更时也会产生事件。节点的配置变更可以包括通过增加副本做水平扩容，或通过升级内存、磁盘 I/O 容量、处理器核心数做垂直扩容。

### 3. 调度

调度或调度失败的情形也会产生事件。失败可能源于容器镜像仓库访问凭据无效、资源不足，或者容器未通过 liveness 或 readiness 探针。

这不是一份穷尽清单，能产生事件的原因还有很多。

## Kubernetes 事件的类型

你可以通过跟踪事件数量及其内容随时间的变化，并针对特定条件设置告警，用 Kubernetes 事件来监控系统中的问题。告警与频率跟踪能确保问题被及时发现与处理。要理解如何跟踪这些事件，你需要进一步了解这五种事件类型。

### 1. 失败事件（Failed）

失败事件发生在你的对象 manifest 存在 manifest 层面的错误，或从仓库拉取容器镜像出问题时。镜像拉取错误可能由以下原因导致：

私有仓库凭据错误、限流、镜像名或 tag 拼写错误。

排查这个问题最好的办法是确认镜像地址和 tag 是否正确。做法是在把镜像加进 manifest 之前，先用 `docker pull <image_name>` 拉一次。如果在本地拉取或下载失败，就会抛出 ImagePullBackOff 错误。虽然镜像相关的错误种类很多，但最常见的涉及错误的 tag 或名字，其次是凭据不正确。

### 2. 驱逐事件（Evicted）

Kubelet 负责在 Kubernetes 集群的节点上运行容器。它确保所有容器健康运行，并与主节点协作以提供准确的集群状态视图。不过在某些场景下，资源不足会让它把 pod 从资源受限的节点上驱逐出去。

如果有其他资源充足的节点可用，调度器随后会把你的 pod 调度到那个节点上。要避免驱逐，可以用 [taint](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#taint) 阻止新 pod 被调度到利用率高的节点上。

### 3. 调度失败事件（FailedScheduling）

Kubernetes 调度失败事件发生在没有足够合适的节点时。这可能由节点上的 taint、资源不足，或节点不匹配 pod / deployment 的选择器导致。

`FailedScheduling` 消息会提供关于失败条件的细节，你可以用它来制定解决冲突的方案。使用 `kubectl describe object/object-name` 命令获取错误详情并进行修正。

### 4. 卷事件（Volume）

当你需要为工作负载持久化数据时，Kubernetes 里需要持久卷。FailedMount 和 FailedAttachVolume 是常见事件，由持久卷与 PVC 之间的网络或配置错误导致，使磁盘无法被 pod 使用。配置错误的原因包括访问模式（access mode）不正确、新节点挂载点不足，或新节点挂载的磁盘过多。

事件可以为「你的应用要正确运行需要做哪些修正」提供可见性，从而解决错误。排查步骤可以包括手动卸载磁盘，或使用 selector、label 和 toleration 告诉 Kubernetes Scheduler 把 pod 启动在特定节点上。

### 5. 节点事件（Node）

[Kubernetes 节点](https://grafana.com/blog/2022/10/25/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/?pg=blog&plcmt=body-txt)是集群中运行你的应用、存储你的数据的机器。你可以在多种平台上运行 Kubernetes，包括公有云、私有云、裸金属服务器，甚至你的笔记本。然而，不健康的节点会导致 5XX 错误、不健康的 deployment，或其他或多或少的各种事件。

重启节点有助于解决这个问题，重启发生时会生成 rebooted 事件。你可以手动重启，控制平面也可以自动完成。

NodeNotReady 是一个在节点仍处于准备模式、还不具备调度 pod 条件时发生的事件。另一个节点事件是 HostPortConflict，它发生在集群不可达或无法连接时，可能由 NodePort 不正确、DaemonSet 冲突或节点故障导致。

## 访问你的 Kubernetes 事件

[Kubectl](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands) 是一个强大的 Kubernetes 工具，帮助你管理 Kubernetes 对象与资源。查看事件对象最简单的方式是使用 `kubectl get events`。

当你在集群里添加一个 Nginx pod 后，会看到类似这样的输出：

```
hrittik@Azure:~$ kubectl get events
LAST SEEN   TYPE 	REASON      OBJECT         	MESSAGE
5s          Normal   Scheduled   pod/nginxreplica   Successfully assigned default/nginxreplica to aks-nodepool1-26081864-vmss000004
5s          Normal   Pulling 	pod/nginxreplica   Pulling image "nginx"
5s          Normal   Pulled  	pod/nginxreplica   Successfully pulled image "nginx" in 272.563572ms
5s          Normal   Created 	pod/nginxreplica   Created container nginxreplica
5s          Normal   Started 	pod/nginxreplica   Started container nginxreplica
```

这里展示了容器创建、启动和镜像拉取的细节。

要以 JSON 查看数据，给 events 命令加上 `-o json` 标志。新命令如下：

```
kubectl get events -o json
```

你也可以通过 `--namespace=${NAMESPACE}` 标志获取特定命名空间的事件。如果你需要获取与特定对象相关的事件，可以通过 `kubectl describe object/object_name` 描述该对象来实现。你会在对象描述的 Events 段里找到所有与对象相关的事件。

以上面新建的 pod 为例，运行 `kubectl describe pods/nginxreplica` 就能得到同样的 pod 事件信息，然后滚动到 Events 段：

```
hrittik@Azure:~$ kubectl describe pods/nginxreplica
Name:         nginxreplica
Namespace:	default
Priority: 	0
Node:         aks-nodepool1-26081864-vmss000004/10.224.0.4
Start Time:   Wed, 17 Aug 2022 22:32:13 +0000
Labels:       run=nginxreplica
Annotations:  <none>
Status:   	Running
IP:           10.244.0.10
IPs:
  IP:  10.244.0.10
Containers:
  nginxreplica:
	Container ID:   containerd://975825f21309b2d56af402018f3a1678812ec41ad287fe30bfd61f2430e236be
	Image:      	nginx
	Image ID:       docker.io/library/nginx@sha256:790711e34858c9b0741edffef6ed3d8199d8faa33f2870dea5db70f16384df79
	Port:       	<none>
	Host Port:  	<none>
	State:      	Running
  	Started:  	Wed, 17 Aug 2022 22:32:14 +0000
	Ready:      	True
	Restart Count:  0
	Environment:	<none>
	Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-fbhx4 (ro)
Conditions:
  Type          	Status
  Initialized   	True
  Ready         	True
  ContainersReady   True
  PodScheduled  	True
Volumes:
  kube-api-access-fbhx4:
	Type:                	Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
	ConfigMapName:       	kube-root-ca.crt
    ConfigMapOptional:       <nil>
	DownwardAPI:         	true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type	Reason     Age	From           	Message
  ----	------     ----   ----           	-------
  Normal  Scheduled  4m28s  default-scheduler  Successfully assigned default/nginxreplica to aks-nodepool1-26081864-vmss000004
  Normal  Pulling    4m28s  kubelet        	Pulling image "nginx"
  Normal  Pulled     4m28s  kubelet        	Successfully pulled image "nginx" in 272.563572ms
  Normal  Created    4m28s  kubelet        	Created container nginxreplica
  Normal  Started    4m28s  kubelet        	Started container nginxreplica
```

尽管事件里含有大量洞见与信息，但它们的局限是固有的：你无法查询或保留它们超过 1 小时。要得出可执行的洞见，你必须把这些事件抓取并保留下来，这样才能从一段时间的聚合视图里得出结论。

要有效地做到这一点，你需要更健壮的方案，比如 Grafana。

## Grafana Agent 与监控

[Grafana Agent](https://grafana.com/docs/agent/latest/) 是一个轻量级数据采集器，可以安装到你的 Kubernetes 集群里采集遥测数据，例如日志、事件和 trace。这些数据随后可以转发到 Grafana LGTM 栈（Loki 负责日志、Grafana 负责可视化、Tempo 负责 trace、Mimir 负责指标）、Grafana Cloud 或 Grafana Enterprise。无论你部署的是哪种形态的 Grafana，都能创建并共享动态仪表盘，对云原生应用、工具和 Kubernetes 集群做监控与告警。

借助 Grafana Agent，你可以跟踪集群里的**所有**事件——而不只是 1 小时之内的那些。

下图是这条链路：

{{< figure src="/images/posts/cncf/335-how-to-use-kubernetes-events-for-effective-alerting-and-monitoring/01-event-flow.svg"
    caption="事件从 kube-apiserver 到 Grafana 告警的链路：Agent 通过 eventhandler_config 从 API 侧 watch 事件并转发到 Loki，Grafana 再用 LogQL 查询并触发告警。" >}}

### Metrics eventhandler

[eventhandler_config](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/eventhandler-config/?pg=blog&plcmt=body-txt) 是 Grafana Agent 面向 Kubernetes 的一个集成，它让 Agent 能从 Kubernetes API 获取实时事件，并转发到 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)（充当你的日志聚合器）。你可以把 Grafana Agent 部署为 Kubernetes DaemonSet 或 Deployment。

部署 Grafana Agent 有时会引起日志重复问题，原因是在 DaemonSet 模式下缺少一个缓存文件（cache_path），它本应用来保存自集成激活以来的所有日志。因此重启发生时可能重复投递条目；不过你可以在仪表盘层面做去重。

Grafana 长期作为 CNCF 生态中用于监控与可观测性的工具，在你为 Kubernetes 集群寻找简单方案时很能派上用场。使用 event handler 扩展时，你可以获得非常广泛的能力。其中最重要的几项包括：

- 通过 [host_filtering 与分片](https://grafana.com/docs/agent/latest/operation-guide/?pg=blog&plcmt=body-txt)实现可扩展的指标采集。
- 能够在查询之上使用 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)。
- 特定过滤器，例如用 `cluster` 加上你的集群名，来查找来自特定集群的事件。
- 当发生状态变化、驱逐或错误时，通过 Slack、邮件或其他渠道告警。
- 把一段时间的事件聚合成更完整的视图，呈现在日志与仪表盘中。

使用 Grafana Agent 非常简单。你需要能访问一个 Kubernetes 集群和一个 Grafana 实例（SaaS 或自建皆可）。编辑 [agent manifest](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/eventhandler-config/?pg=blog&plcmt=body-txt)，填入正确的 Loki 凭据，然后把它应用到集群，并连接到你的 [Grafana 实例](https://grafana.com/docs/agent/latest/set-up/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：为什么事件类数据要落进 Loki 而不是做成指标？因为 Event 的载荷是「谁在什么对象上因为什么原因做了什么」，本质是带结构化元数据的高基数文本，用日志存最划算：不需要为每种 reason 预先定义 label，查询时可以任意按 `reason`、`namespace`、`cluster` 过滤，还能直接保留原始 message。反过来，如果做成 counter 指标，你只能预先枚举 reason，遇到没登记的失败原因就什么都看不到——这也是告警里「用日志找原因、用指标定阈值」的常见分工。

*如果你有兴趣监控自己的 Kubernetes 集群，但不想完全自己动手，我们提供 [Grafana Cloud 里的 Kubernetes Monitoring](https://www.grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)——这是面向所有 Kubernetes 使用深度的完整方案，开箱即得 Kubernetes 基础设施的指标、日志和 Kubernetes 事件，以及预置的仪表盘与告警。Kubernetes Monitoring 对所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户开放，包括我们慷慨的免费额度层。如果你还没有 Grafana Cloud 账号，可以[今天注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **事件的真正限制不是种类而是留存**：1 小时 TTL 决定了原生手段只能做「当下排查」，任何历史回溯、趋势分析和事后复盘都必须自己接一条留存链路。
- **五类事件覆盖了绝大多数故障面**：Failed 指向 manifest 与镜像问题，Evicted 指向资源压力，FailedScheduling 指向调度约束，Volume 事件指向存储挂载，Node 事件指向节点健康——告警规则围绕这五类展开基本不会漏大问题。
- **`kubectl get events` 与 `kubectl describe` 是互补的**：前者看全集群近况，后者只看单个对象的因果链（包含 `from` 字段说明是谁报的）。
- **Agent + Loki 的分工是「采集与存储归 Agent、查询与告警归 Grafana」**：LogQL 让你按 `cluster`、`reason`、`namespace` 任意维度筛选，还能跨时间聚合，这是原生事件做不到的。
- **DaemonSet 部署要盯 `cache_path`**：不配缓存文件时重启会重复投递，作者的建议是在仪表盘层面去重——说明这类重复是部署形态带来的固有副作用，而不是偶发 bug。
- **事件适合做「原因」，指标适合做「阈值」**：把两者混在同一套告警里，才能既知道「出了多少」，也知道「为什么」。
