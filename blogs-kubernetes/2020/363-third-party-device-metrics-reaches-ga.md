# 第三方设备指标正式 GA

> 原文标题：Third Party Device Metrics Reaches GA
> 原文链接：https://kubernetes.io/blog/2020/12/16/third-party-device-metrics-reaches-ga/
> 发布日期：2020-12-16
> 原文作者：Renaud Gaubert（NVIDIA）、David Ashpole（Google）、Pramod Ramarao（NVIDIA）

---

## 核心要点

- Pod Resources API 在 1.13 引入、1.20 毕业到 GA：插件终于能以稳定的接口查询「哪个 pod/container 占用了哪个设备」，而不必在 Kubernetes 主干里塞厂商代码。
- `DisableAcceleratorMetrics` 在 1.20 进入 beta 并默认启用，kubelet 不再上报 NVIDIA GPU 指标，NVIDIA 在 Kubernetes 里不再是「特殊公民」。
- 三个 kubelet GPU 指标有明确替代：`container_accelerator_duty_cycle` → `DCGM_FI_DEV_GPU_UTIL`，`container_accelerator_memory_used_bytes` → `DCGM_FI_DEV_FB_USED`，`container_accelerator_memory_total_bytes` → `DCGM_FI_DEV_FB_FREE + DCGM_FI_DEV_FB_USED`。
- 迁移成本落在运维侧：装了旧版本监控插件、或直接引用 `container_accelerator_*` 的仪表盘和告警，必须换成 dcgm-exporter 并改指标名；本版本仍可把 feature gate 设为 `false` 临时回退。
- 插件只需暴露 Prometheus 格式指标就能接入现有流水线，`pod_resources_endpoint_requests_total` 则提供了 observe 这个新接口本身的手段。

## 导读

设备指标一直是 Kubernetes 里最不「Kubernetes」的一块：设备种类繁多、厂商专用逻辑深，而 kubelet 又必须替所有厂商背书。1.20 把这件事拆成了两半——kubelet 保留通用接口（Pod Resources API 毕业到 GA），指标产生则彻底交给厂商的 out-of-tree 插件。文章的实操价值在于它给出了 kubelet 指标与 dcgm-exporter 指标的精确映射表，以及那个容易被忽略的细节：插件之所以能把指标标注到具体 Pod 上，是因为它反向向 kubelet 查询了分配关系。读完你会清楚升级到 1.20 后哪些仪表盘会变空、该换上哪些指标名。

---

在 Kubernetes 1.20 中，管理大规模 Kubernetes 集群的基础设施团队见证了两个令人期待已久的特性毕业：

- Pod Resources API（1.13 引入）终于毕业到 GA。这让 Kubernetes 插件能够获得节点的资源使用与分配信息；例如：哪个 pod/container 占用了哪个设备。
- `DisableAcceleratorMetrics` 特性（1.19 引入）进入 beta 并将默认启用。它移除了 kubelet 上报的设备指标，改用新的插件架构。

与基础设备支持相关的许多特性（设备发现、插件、监控）都已经达到相当稳固的程度。Kubernetes 用户应当把这些特性看作通往更复杂用例（网络、调度、存储等）的垫脚石！

其中一个例子是 NUMA（Non Uniform Memory Access，非统一内存访问）放置：在选择设备时，应用通常希望确保 CPU 内存和设备内存之间的数据传输尽可能快。在某些情况下，错误的 NUMA 放置会抵消掉把计算卸载到外部设备所带来的收益。

如果这些话题让你感兴趣，可以考虑加入 [Kubernetes Node Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-node)（SIG Node），那里覆盖与 Kubernetes 节点相关的所有话题；也可以加入 COD（container orchestrated device）工作组讨论运行时相关话题，或者加入 resource management forum 讨论资源管理相关话题！

## Pod Resources API —— 为什么需要它？

Kubernetes 是一个厂商中立的平台。如果我们想让它支持设备监控，在 Kubernetes 代码库里添加厂商专用代码并不是一个理想的方案。设备终究是需要深厚专业知识的领域，最有能力在该领域添加和维护代码的人，正是设备厂商自己。

Pod Resources API 就是为解决这个问题而构建的。每个厂商都可以构建并维护自己的 out-of-tree 监控插件。这个监控插件通常以独立 Pod 的形式部署在集群里，它能够把设备发出的指标与正在使用该设备的 Pod 关联起来。

例如，使用 NVIDIA GPU 的 dcgm-exporter 以 Prometheus 格式抓取指标：

```
$ curl -sL http://127.0.01:8080/metrics

# HELP DCGM_FI_DEV_SM_CLOCK SM clock frequency (in MHz).
# TYPE DCGM_FI_DEV_SM_CLOCK gauge
# HELP DCGM_FI_DEV_MEM_CLOCK Memory clock frequency (in MHz).
# TYPE DCGM_FI_DEV_MEM_CLOCK gauge
# HELP DCGM_FI_DEV_MEMORY_TEMP Memory temperature (in C).
# TYPE DCGM_FI_DEV_MEMORY_TEMP gauge
...
DCGM_FI_DEV_SM_CLOCK{gpu="0", UUID="GPU-604ac76c-d9cf-fef3-62e9-d92044ab6e52",container="foo",namespace="bar",pod="baz"} 139
DCGM_FI_DEV_MEM_CLOCK{gpu="0", UUID="GPU-604ac76c-d9cf-fef3-62e9-d92044ab6e52",container="foo",namespace="bar",pod="baz"} 405
DCGM_FI_DEV_MEMORY_TEMP{gpu="0", UUID="GPU-604ac76c-d9cf-fef3-62e9-d92044ab6e52",container="foo",namespace="bar",pod="baz"} 9223372036854775794
```

![设备指标之所以能带上 Pod 归属，是因为 exporter 除了读 GPU，还要向 kubelet 的 PodResources API 反查「这块卡分配给了哪个 Pod」。](/images/posts/kubernetes/363-third-party-device-metrics-reaches-ga/01-plugin-metrics-flow.svg)

每个 agent 都应当遵循节点监控指南。换句话说，插件应当以 Prometheus 格式产生指标，新指标不应当对 Kubernetes 基础本身有任何依赖。

这样，指标的消费方就能用兼容的监控流水线，去收集和分析来自各种 agent 的指标——即便这些 agent 由不同厂商维护。

## 关掉 NVIDIA GPU 指标 —— 一个警告

随着插件监控系统毕业，Kubernetes 正在弃用由 kubelet 上报的 NVIDIA GPU 指标。

在 Kubernetes 1.20 中 [DisableAcceleratorMetrics](https://kubernetes.io/docs/concepts/cluster-administration/system-metrics/#disable-accelerator-metrics) 特性默认启用，NVIDIA GPU 不再是 Kubernetes 中的特殊公民。从厂商中立的角度看这是件好事，也让最合适的人可以按自己的发布节奏维护插件！

用户现在需要安装 [NVIDIA GDGM exporter](https://github.com/NVIDIA/gpu-monitoring-tools)，或者使用 [bindings](https://github.com/nvidia/go-nvml) 来采集更准确、更完整的 NVIDIA GPU 指标。这次弃用意味着你不能再依赖 kubelet 上报的指标，例如 `container_accelerator_duty_cycle` 或 `container_accelerator_memory_used_bytes`——它们此前被用来获取 NVIDIA GPU 的内存使用率。

这意味着，过去依赖 kubelet 上报的 NVIDIA GPU 指标的用户必须更新自己的引用，并部署 NVIDIA 插件。具体来说，Kubernetes 上报的几个指标对应关系如下：

| Kubernetes 指标 | NVIDIA dcgm-exporter 指标 |
| --- | --- |
| `container_accelerator_duty_cycle` | `DCGM_FI_DEV_GPU_UTIL` |
| `container_accelerator_memory_used_bytes` | `DCGM_FI_DEV_FB_USED` |
| `container_accelerator_memory_total_bytes` | `DCGM_FI_DEV_FB_FREE + DCGM_FI_DEV_FB_USED` |

你可能还会对其他指标感兴趣，例如 `DCGM_FI_DEV_GPU_TEMP`（GPU 温度）或 DCGM\_FI\_DEV\_POWER\_USAGE（功耗）。[默认指标集合](https://github.com/NVIDIA/gpu-monitoring-tools/blob/d5c9bb55b4d1529ca07068b7f81e690921ce2b59/etc/dcgm-exporter/default-counters.csv)可以在 NVIDIA 的 [Data Center GPU Manager 文档](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/group__dcgmFieldIdentifiers.html)中找到。

注意，在这个版本中你仍然可以把 `DisableAcceleratorMetrics` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 设为 *false*，这样就重新启用了 kubelet 上报 NVIDIA GPU 指标的能力。

配合 Pod Resources API 的毕业，这些工具可以用来生成[能用于可视化仪表盘](https://grafana.com/grafana/dashboards/12239)的 GPU 遥测数据；原文此处以一张示例图展示了效果（抓取到的正文只保留了占位，图片资源已丢失，故此处从略）。

> 💡 **译注**：为什么这个开关叫「Disable」而不是「Enable」？因为被 gate 住的是「删除」这个动作：gate 开启 = 新行为生效（kubelet 不再上报加速器指标），gate 关闭 = 退回旧行为。这种否定式命名在功能下线的过渡期很常见，好处是默认值天然对齐「新行为」，代价是排查时容易把 `true` 读反——升级后指标消失，先确认的不是有没有装 exporter，而是这个 gate 是不是被谁显式设成了 `false`。

## Pod Resources API —— 我还能用它做什么？

这个接口一经引入，很多厂商就开始把它用于差异极大的场景！举几个例子：

OpenStack 的 [kuryr-kubernetes](https://github.com/openstack/kuryr-kubernetes) CNI 插件与 [intel-sriov-device-plugin](https://github.com/intel/sriov-network-device-plugin) 配合使用。这让 CNI 插件能够知道 kubelet 做了哪些 SR-IOV Virtual Functions（VF）的分配，并用这些信息正确地配置容器网络命名空间，让设备使用合适的 NUMA 节点。我们也期待这个接口被用来跟踪已分配和可用的资源，并附带工作节点 NUMA 拓扑的信息。

另一个用例是 GPU 遥测：GPU 指标可以关联到 GPU 被分配给的容器和 Pod。NVIDIA 的 `dcgm-exporter` 就是一个例子，其他实现也可以按同样的范式轻松构建。

Pod Resources API 是一个简单的 gRPC 服务，它把 kubelet 所知道的 Pod 信息告知客户端。这些信息涉及 kubelet 做出的设备分配以及 CPU 分配，分别取自 kubelet 的 Device Manager 和 CPU Manager 的内部状态。

下面是一个 API 示例，以及一个 Go 客户端如何用几行代码使用这些信息：

```
service PodResourcesLister {
    rpc List(ListPodResourcesRequest) returns (ListPodResourcesResponse) {}
    rpc GetAllocatableResources(AllocatableResourcesRequest) returns (AllocatableResourcesResponse) {}

    // Kubernetes 1.21
    rpc Watch(WatchPodResourcesRequest) returns (stream WatchPodResourcesResponse) {}
}
```

```
func main() {
	ctx, cancel := context.WithTimeout(context.Background(), connectionTimeout)
	defer cancel()

	socket := "/var/lib/kubelet/pod-resources/kubelet.sock"
	conn, err := grpc.DialContext(ctx, socket, grpc.WithInsecure(), grpc.WithBlock(),
		grpc.WithDialer(func(addr string, timeout time.Duration) (net.Conn, error) {
			return net.DialTimeout("unix", addr, timeout)
		}),
	)

	if err != nil {
		panic(err)
	}

    client := podresourcesapi.NewPodResourcesListerClient(conn)
    resp, err := client.List(ctx, &podresourcesapi.ListPodResourcesRequest{})
	if err != nil {
		panic(err)
	}
	net.Printf("%+v\n", resp)
}
```

最后，你可以通过观察 kubelet `/metrics` 端点上新增的 `pod_resources_endpoint_requests_total` 指标，来监控发往 Pod Resources 端点的请求数量。

> 💡 **译注**：为什么非要这样一个接口，让 exporter 自己从 cgroup 或环境变量里推断不行吗？因为「哪个设备分配给了哪个容器」这个决策发生在 kubelet 内部：Device Manager 和 CPU Manager 在 admit 阶段就把它记在自己的内存状态里，外部进程没有可靠途径重建这份映射。dcgm-exporter 只知道「我管的那块卡 UUID 是多少」，并不知道这块卡被谁用着——所以它必须反查 kubelet。这也是为什么接口走的是 unix socket `/var/lib/kubelet/pod-resources/kubelet.sock` 而不是 apiserver：数据源头就在节点上，绕一圈反而引入权限与延迟问题。

## 设备监控适合生产环境吗？可以扩展吗？可以贡献吗？

可以！这个特性在 1.13 发布，距今接近两年，已经被广泛采用，也已被不同的云托管服务使用；随着它在 Kubernetes 1.20 中毕业到 GA，它已经生产就绪！

如果你是设备厂商，今天就可以开始使用它！如果你只是想监控集群里的设备，去获取你的监控插件的最新版本吧！

如果你对这块领域有热情，加入 Kubernetes 社区，帮助改进这个 API，或者贡献设备监控插件！

## 致谢

我们感谢社区中为该特性做出贡献或提供反馈的成员，包括 WG-Resource-Management、SIG-Node 以及 resource management forum 的成员！

## 总结

- **职责切分是本篇的主线**：kubelet 只保留「设备分配给了谁」这个通用事实的查询接口，指标本身由厂商插件产生。设备种类再多，Kubernetes 主干也不必增加一行厂商专用代码。
- **升级 1.20 一定会踩到的点是仪表盘**：`container_accelerator_duty_cycle` 这类指标会直接消失，必须改查 dcgm-exporter 的 `DCGM_FI_DEV_*`。映射表里最容易搞错的是总量指标——dcgm-exporter 没有 `total`，要用 `DCGM_FI_DEV_FB_FREE + DCGM_FI_DEV_FB_USED` 相加。
- **回退手段只有一个版本窗口**：把 `DisableAcceleratorMetrics` 设为 `false` 能让 kubelet 继续上报，但这只是过渡，长期方向是插件化。
- **Pod Resources API 的适用面比 GPU 更广**：任何需要「设备/CPU 与 Pod 对应关系」的场景都能用，例如 SR-IOV VF 的网络命名空间配置、NUMA 感知调度。
- **可观测性要覆盖接口本身**：`pod_resources_endpoint_requests_total` 让你看到插件反查 kubelet 的频率，接口调用异常时它是第一手信号。
