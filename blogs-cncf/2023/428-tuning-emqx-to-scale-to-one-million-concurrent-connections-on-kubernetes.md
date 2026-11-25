# 调优 EMQX：在 Kubernetes 上撑到一百万并发连接

> 原文标题：Tuning EMQX to scale to one million concurrent connections on Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/06/13/tuning-emqx-to-scale-to-one-million-concurrent-connections-on-kubernetes/
> 发布日期：2023-06-13
> 原文作者：Burhan、Tushar（InfraCloud Technologies）

---

## 核心要点

- 一百万个 MQTT 并发连接不是靠调一个参数就能达到的，必须同时调三层：Linux 内核、Erlang VM、EMQX Broker 本体，出厂默认配置到不了这个量级。
- 内核参数分两类：`fs.file-max`、`fs.nr_open` 是非命名空间的，只能在节点级别设置；`net.*` 是命名空间的，可以通过 Pod 的 `securityContext` 设置，但必须先用 kubelet 的 `--allowed-unsafe-sysctls` 白名单放行。
- 在托管 Kubernetes 上，非命名空间 sysctl 的落地方式是节点启动脚本（EKS 的 `pre_bootstrap_user_data`，AKS 的 `linux_os_config`，GKE 的 `linux_node_config`），在节点注册进集群之前执行。
- Erlang VM 要放开 `node.process_limit` 与 `node.max_ports`，两者都设到 2097152；通过 Helm `values.yaml` 的 `emqxConfig` 注入，不需要改镜像。
- Broker 侧要把 TCP listener 的 `ACCEPTORS` 提到 64、`MAX_CONNECTIONS` 提到 1024000，否则内核放行了、应用层仍然卡在默认上限。
- 压测端同样要调优：单台压测机从 5 万连接起步，靠多机、多网卡叠加到 100 万，`emqtt_bench` 单进程跑不出这个量级。

## 导读

MQTT 以轻量著称，但当连接数从几万涨到一百万时，瓶颈会从协议本身转移到宿主机的内核参数、Erlang 虚拟机的进程/端口上限，以及 broker 的监听器配置上。这篇文章来自 InfraCloud 的两位 SRE，记录了他们在 Amazon EKS 上把开源自建 EMQX 调到一百万并发连接的完整过程：怎么在内核层放行 `net.*` 参数、怎么用 Terraform 把这些参数固化到节点启动脚本、怎么在 Helm values 里把配置传进容器，最后怎么用 `emqtt_bench` 凑够足够多的压测客户端。读完之后你能拿到一份可以直接照抄的调优清单，也能理解为什么「在多节点上跑多个小 Pod」比「一台大机器」更合适。

---

在构建基于 IoT 的服务时，我们需要一套消息传递机制，把 IoT 设备采集的数据发送到 hub 或服务器。这套机制被称为消息协议（messaging protocol）。消息协议是希望彼此通信的各方共同约定的一组规则与格式。

谈到 IoT，首先想到的往往是这些设备在算力、网络和存储上的受限。这些约束让实现一套消息协议、支撑通信变得很有挑战。理想情况下，我们应该选用一个把这些因素都考虑进去的协议。

于是 MQTT 登场了。它是一个轻量、高效且可靠的消息协议，专为 IoT 设备低功耗、低带宽的环境而设计。对于在设备之上构建需要快速实时通信、又要高效利用有限资源的服务的开发者来说，它已经成了首选。

随着客户端数量增长，即便跑在 MQTT 这样高效的协议之上，扩展性也会成为问题。要保证客户端享受无缝的连接体验，就必须对 MQTT Broker 自身的基础设施、组件和流程做优化。

市面上有多种 broker 可选，比如 [VerneMQ](https://vernemq.com/intro/index.html)、[HiveMQ](https://www.hivemq.com/)、[Mosquitto](https://github.com/eclipse/mosquitto)。本文选用 [EMQX 的开源版本](https://www.emqx.com/en/products/emqx) 作为 MQTT Broker，因为它在业界被广泛使用，具备高可扩展性、可靠性和性能。

本文将深入探讨如何在 Kubernetes 上把 EMQX 跑到 100 万连接的量级，以及随之而来的挑战。

## 什么是 MQTT？

消息传递（messaging）是一种让系统之间异步、可靠地交换信息，同时彼此不必紧密耦合的机制。

一些被广泛使用的协议包括：

1. [WebSocket](https://www.rfc-editor.org/rfc/rfc6455) —— 支撑实时聊天。
2. [WebRTC](https://webrtc.org/) —— 让浏览器与设备之间实现实时通信。
3. [XMPP](https://xmpp.org/) —— 支持跨平台通信。

还有另一个为机器对机器（Machine to Machine）通信而设计的协议，尤其面向资源与网络受限的 IoT 设备，那就是 MQTT。

MQTT 采用[发布/订阅（Pub/Sub）模型](https://aws.amazon.com/pub-sub-messaging/)，带来以下好处：

1. 代码占用小
2. 消息负载可采用可压缩的二进制格式
3. 减少设备收发消息的活跃时间
4. 提供服务质量（QoS）等级

## 为什么要在 Kubernetes 上运行 MQTT？

在 Kubernetes 上运行 MQTT 带来一系列好处：

- **单一入口**：客户端只需连接一个端点，负载会分散到各个 broker Pod 上。
- **容错**：即使部分 broker Pod 或节点宕掉，其余实例仍能保证服务可靠运行。客户端不需要做任何补救动作，会自动连到另一个 broker。
- **智能伸缩**：根据事件、流量或资源利用率动态增减 broker，既能接住需求，也能优化开销。
- **自愈与高效运维**：一个 broker 通常要服务成百上千台 IoT 设备，在这样量级下，像 Kubernetes 这样的自愈平台能减少重复人工运维的开销，提升效率。

## 什么是 EMQX？

EMQX 是业界使用最广泛的 MQTT 平台之一。它能支撑数百万连接，并提供亚毫秒级延迟。

它提供分布式的 MQTT broker，使我们能够在 Kubernetes 上原生使用它。broker 必须是分布式的才能部署在 Kubernetes 上，因为客户端的连接可能落在任意一个 broker Pod 上，消息需要在它们之间转发，才能正确投递给对应的订阅者。

EMQX broker 集群维护两张表和一棵树：

1. **订阅表（Subscription table）**：记录主题到订阅者的映射，该表只存在于订阅者所连接的那个 broker 节点上。
2. **路由表（Routing table）**：记录主题到「订阅者所连节点」的映射，每个 broker 节点都持有一份完整的副本。
3. **主题树（Topic tree）**：每个 broker 节点维护一棵主题树，表示主题、订阅者与 broker 节点之间的关系。

{{< figure src="/images/posts/cncf/428-tuning-emqx-to-scale-to-one-million-concurrent-connections-on-kubernetes/01-emqx-cluster.svg"
    caption="EMQX 集群的连接与消息路径：客户端连接落在任意 Pod，订阅表只在本节点，消息靠全局复制的路由表找到订阅者所在节点再转发。" >}}

> 💡 **译注**：之所以要区分「订阅表只在本节点、路由表全局复制」，是因为连接的物理归属无法事先决定——客户端的 TCP 连接落在哪个 Pod，取决于负载均衡。把订阅关系留在本节点可以省掉全局同步的开销，而路由表必须全局可见，否则 A 节点上的发布者根本不知道该把消息交给 B 节点。代价是节点越多、主题越多，路由表的同步与内存开销越大，这也是后文把「主题数量」列为容量估算因素之一的原因。

## 在 Kubernetes 上运行 EMQX

第一步是拉起一个 Kubernetes 集群。为保证最佳性能，为集群 worker 节点（broker Pod 将部署其上）选对机器规格非常关键。

选机器规格取决于几个因素：

- 连接到 broker 的客户端数量。
- 消息吞吐：broker 每秒处理的消息发布与订阅数量。
- 服务质量：QoS 越高，消耗资源越多。
- 负载大小：通过 MQTT 传输的 payload 越大，资源利用率越高。
- 主题数量：路由表中加入的主题越多，资源利用率也越高。分布式 EMQX 依靠路由表把消息路由到正确节点，从而投递给订阅者。

最简单的方式之一是使用 [EMQX Server Estimate 计算器](https://www.emqx.com/en/server-estimate)。这个计算器就是按上述参数开发和验证的。你只需填入（预期的）客户端连接数，以及每秒的吞吐（收发消息数）。

假设我们的场景需要 16 个 CPU 核和 32 GB 内存。与其跑一个这么大的单节点，不如把它拆成多个节点，再在上面部署多个 EMQX broker Pod。这样既引入了容错，也可以根据用量对 Pod 和节点双向伸缩。

- 你可以用 [Learnk8s Kubernetes Instance Calculator](https://learnk8s.io/kubernetes-instance-calculator)，把 broker Pod 的资源 request 喂进去，看哪种实例类型效率更高。
- 不过你仍然需要通过压测验证 broker 在压力下的真实表现。

在 Kubernetes 上安装 EMQX Broker 可以直接用它的 [Helm Chart](https://github.com/emqx/emqx/tree/master/deploy/charts/emqx)。

我们用的是 Amazon EKS。你也可以用任何其他 Kubernetes 集群，只要它允许你修改 `sysctl` 参数，或者允许在节点上运行一段 sysctl 命令的用户数据脚本，并且允许在集群引导脚本里加入 kubelet 参数来给这些 sysctl 加白名单。主流云厂商多少都提供这类配置能力。后文会给出几个例子。

## 为 100 万并发连接做调优

当我们希望 EMQX 系统支撑 100 万并发连接时，必须调优多个系统组件才能做到。开箱即用的配置撑不到这个量级。

需要校准的组件有：

1. Linux 内核
2. Erlang VM
3. Broker

### Linux 内核调优

在[托管 Kubernetes 服务](https://www.infracloud.io/managed-services-kubernetes/)上调内核参数并不简单，尤其是当 sysctl 命令默认不被支持时——从安全角度考虑，本来就该如此。

EMQX 建议[校准这些参数](https://www.emqx.io/docs/en/v4.4/tutorial/tune.html#linux-kernel-tuning)。它们能提升任何 broker 的性能，而不只是 EMQX。

下面逐一说明如何配置，但先定义它们。

- Linux 中 TCP/IP 连接所使用的套接字 IPC API 依赖文件描述符。因此，已打开的[文件描述符](https://www.baeldung.com/linux/limit-file-descriptors)数量是我们首先会遇到的限制之一。

```
# Sets the maximum number of file handles allowed by the kernel
sysctl -w fs.file-max=2097152

# Sets the maximum number of open file descriptors that a process can have
sysctl -w fs.nr_open=2097152
```

- MQTT 跑在 TCP 之上，因此还需要修改若干 TCP 参数。

```
# Sets the maximum number of connections that can be queued for acceptance by the kernel.
sysctl -w net.core.somaxconn=32768

# Sets the maximum number of SYN requests that can be queued by the kernel
sysctl -w net.ipv4.tcp_max_syn_backlog=16384

# Setting the minimum, default and maximum size of TCP Buffer
sysctl -w net.ipv4.tcp_rmem='1024 4096 16777216'
sysctl -w net.ipv4.tcp_wmem='1024 4096 16777216'

# Setting Parameters for TCP Connection Tracking
sysctl -w net.netfilter.nf_conntrack_tcp_timeout_time_wait=30

# Controls the maximum number of entries in the TCP time-wait bucket table
sysctl -w net.ipv4.tcp_max_tw_buckets=1048576

# Controls Timeout for FIN-WAIT-2 Sockets:
sysctl -w net.ipv4.tcp_fin_timeout=15
```

既然已经明确了需要校准的内核参数，我们就需要一个在 Kubernetes 上运行 broker 时的落地方式。

在容器世界里，`sysctls` 分为两类：

1. 非命名空间（Non-Namespaced）：
   - 这类参数应在节点/全局层面设置，节点上所有进程共用同一份取值，无论是否容器化。它们不能在容器或 Pod 层面设置。
   - 其中一部分仍可以通过容器在节点层面设置，但需要提升权限，而且设置会影响整个节点。从稳定性和安全性角度看，不推荐这么做。
2. 命名空间（Namespaced）：可以在容器层面独立设置。

Kubernetes 进一步把 sysctl 调用分为两类：

1. 安全（Safe）：修改后不太可能引发系统不稳定或安全问题，也不影响节点上运行的其他 Pod。
2. 不安全（Unsafe）：可能引发系统不稳定或安全问题，并且可能影响机器上运行的其他工作负载。某些内核参数甚至允许容器耗尽过多系统资源，导致拒绝服务。

你可以在[这里进一步了解 sysctl](https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/#safe-and-unsafe-sysctls)。

先列出我们可以在节点层面设置、也就是非命名空间的 sysctl：

```
sysctl -w fs.file-max=2097152
sysctl -w fs.nr_open=2097152
```

以下是命名空间的 sysctl：

```
sysctl -w net.core.somaxconn=65536
sysctl -w net.ipv4.tcp_max_syn_backlog=16384
sysctl -w net.ipv4.tcp_rmem='1024 4096 16777216'
sysctl -w net.ipv4.tcp_wmem='1024 4096 16777216'
sysctl -w net.netfilter.nf_conntrack_tcp_timeout_time_wait=30
sysctl -w net.ipv4.tcp_max_tw_buckets=1048576
sysctl -w net.ipv4.tcp_fin_timeout=15
```

每个网络命名空间的参数值都继承自 init 命名空间。容器有自己的网络命名空间，这就是为什么在节点层面设置 `net.*` sysctl 只是配置了根网络命名空间，并不会反映到容器内部。

还有一些命名空间 sysctl 能进一步提升性能，但由于一个[尚未关闭的 issue](https://github.com/moby/moby/issues/42282#issuecomment-817748865)，我们无法在容器层面设置它们：

```
# Sets the size of the backlog queue for the network device
sysctl -w net.core.netdev_max_backlog=16384

# Amount of memory that is allocated for storing incoming and outgoing  data for a socket
sysctl -w net.core.rmem_default=262144
sysctl -w net.core.wmem_default=262144

# Setting the maximum amount of memory for the socket buffers
sysctl -w net.core.rmem_max=16777216
sysctl -w net.core.wmem_max=16777216
sysctl -w net.core.optmem_max=16777216
```

#### 设置非命名空间 sysctl

我们会在节点创建时、也就是它注册为 Kubernetes 集群 worker 节点之前，运行这些 sysctl 命令。这样就能在规模化场景下把内核参数一致地校准到所有节点上。

我们需要在 Terraform 中自管理 Amazon EKS 节点组的 [`pre_bootstrap_user_data`](https://registry.terraform.io/modules/terraform-aws-modules/eks/aws/19.7.0/submodules/_user_data#input_pre_bootstrap_user_data) 里设置这些 sysctl 命令。

```
self_managed_node_groups = {
  worker-a = {
    name                              	= "worker-a"
    key_name                          	= "worker-a"
    min_size                          	= 1
    max_size                          	= 4
    desired_size                      	= 2
    create_launch_template              = true
    enable_bootstrap_user_data          = true
    pre_bootstrap_user_data             = <<-EOT
    sysctl -w fs.file-max=2097152
    sysctl -w fs.nr_open=2097152
    EOT
  }
}
```

Azure Kubernetes Service（AKS）通过 [Linux OS Custom Configuration](https://learn.microsoft.com/en-us/azure/aks/custom-node-configuration#linux-os-custom-configuration) 支持定制 Linux 内核参数。如果用 Terraform，需要在 [`linux_os_config`](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/kubernetes_cluster_node_pool#linux_os_config) 下指定这些参数。

Google Kubernetes Engine（GKE）通过 [Node System Config](https://cloud.google.com/kubernetes-engine/docs/how-to/node-system-config) 提供同样的能力。如果用 Terraform，需要在 node pool 的 [`node_config`](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/container_node_pool#node_config) → [`linux_node_config`](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/container_cluster#linux_node_config) 下指定。

#### 设置命名空间 sysctl

我们想用的大部分 sysctl 命令都属于 unsafe 类别，Kubernetes 默认已将其禁用。

要在 Kubernetes 上启用 unsafe sysctl，需要通过把参数加入 kubelet 启动脚本来加白名单，而且这是按节点组逐一进行的。

一个良好的实践是：只对特定节点放开这些改动，并把需要这些参数的工作负载调度到那些节点上。在我们的场景里，应该只在那些节点上调度 EMQX Pod。这有助于缩小攻击面。[污点与容忍（Taints and Tolerations）](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)和[节点亲和（Node Affinity）](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity)能帮我们落实这一点。

我们需要以 `--allowed-unsafe-sysctls` 标志把这些内核参数传给 kubelet。在 Amazon EKS 上，需要通过 `--kubelet-extra-args` 标志传入。用 Terraform 时，可以在自管理节点组的 `bootstrap_extra_args` 里指定。

```
node_group_2 = {
      name                  = "venus"
      min_size              = 1
      max_size              = 5
      desired_size          = 2
      bootstrap_extra_args  = "--kubelet-extra-args '--allowed-unsafe-sysctls \"net.core.somaxconn,net.ipv4,
      tcp_max_syn_backlog,net.ipv4.tcp_rmem,net.ipv4.tcp_wmem,net.netfilter.nf_conntrack_tcp_timeout_time_wait,
      net.ipv4.tcp_max_tw_buckets,net.ipv4.tcp_fin_timeout\"'"
}
```

在 AKS 上可以通过 [Linux Kubelet Custom Configuration](https://learn.microsoft.com/en-us/azure/aks/custom-node-configuration#linux-kubelet-custom-configuration) 指定。如果你用 Terraform，[`kubelet_config`](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/kubernetes_cluster_node_pool#kubelet_config) 块里有 `allowed_unsafe_sysctls` 属性。

加完白名单后，我们还需要在 `values.yaml` 的 [podSecurityContext](https://github.com/emqx/emqx/blob/fb3c0c1fe9c599e661370f787bde1054a91e6e6a/deploy/charts/emqx/values.yaml#LL221) 下设置它们。

```
sysctls:
  - name: net.core.somaxconn
    value: "32768"
  - name: net.ipv4.tcp_max_syn_backlog
    value: "16384"
  - name: net.ipv4.tcp_rmem
    value: 1024 4096 16777216
  - name: net.ipv4.tcp_wmem
    value: 1024 4096 16777216
  - name: net.ipv4.ip_local_port_range
    value: ”1000 65535”
  - name: net.ipv4.tcp_max_tw_buckets
    value: "1048576"
  - name: net.ipv4.tcp_fin_timeout
    value: "15"
  - name: net.netfilter.nf_conntrack_tcp_timeout_time_wait
    value: "30"
```

请注意：在 Kubernetes 中，只有命名空间 sysctl 才能通过 Pod 的 securityContext 配置。

如果你使用的 Kubernetes 版本仍在使用 Pod Security Policy，你需要创建一个 pod security policy 并显式为 Pod 指定 unsafe sysctl，它才能执行那些 sysctl 命令。

如果 Kubernetes 版本支持 Pod Security Admission 与 Pod Security Standards，且默认设置为 `enforce: privileged`，那你不需要做任何事。否则，可以在命名空间层面[配置 Pod Security Standards](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/#requiring-the-baseline-pod-security-standard-with-namespace-labels)。

### Erlang VM 调优

EMQX Broker 基于 [Erlang/OTP 平台](https://www.erlang.org/)，运行在 [Erlang VM](https://www.erlang.org/blog/a-brief-beam-primer/) 之上（可以类比 Java Virtual Machine，即 JVM）。我们必须优化它的参数，确保 broker 能处理大量并发连接和进程而不耗尽资源。

```
## Erlang Process Limit
node.process_limit = 2097152

## Sets the maximum number of simultaneously existing ports for this system
node.max_ports = 2097152
```

由于我们把 EMQX Broker 作为 Pod 运行，必须在容器层面配置 Erlang VM 参数。既然是通过 [Helm Chart](https://github.com/emqx/emqx/tree/master/deploy/charts/emqx) 部署 broker，我们可以在 `values.yaml` 的 [emqxConfig](https://github.com/emqx/emqx/blob/fb3c0c1fe9c599e661370f787bde1054a91e6e6a/deploy/charts/emqx/values.yaml#L116) 下设置这些参数。

```
emqxConfig:
  # Other configuration…
  # Erlang Process Limit
  EMQX_NODE__PROCESS_LIMIT: 2097152
  # Sets the maximum number of simultaneously existing ports for this system
  EMQX_NODE__MAX_PORTS: 2097152
```

### EMQX Broker 调优

我们需要配置 broker 的外部 TCP 监听器，以提高它能接受的 TCP 连接数，同时指定该监听器用于处理入站连接请求的 acceptor 线程数。

```
# Other configuration…
EMQX_LISTENER__TCP__EXTERNAL: "0.0.0.0:1883"
EMQX_LISTENER__TCP__EXTERNAL__ACCEPTORS: 64
EMQX_LISTENER__TCP__EXTERNAL__MAX_CONNECTIONS: 1024000
```

这些同样需要在 [emqxConfig](https://github.com/emqx/emqx/blob/fb3c0c1fe9c599e661370f787bde1054a91e6e6a/deploy/charts/emqx/values.yaml#L116) 下指定。

{{< figure src="/images/posts/cncf/428-tuning-emqx-to-scale-to-one-million-concurrent-connections-on-kubernetes/02-tuning-layers.svg"
    caption="一百万连接要依次穿过三层上限：EMQX 监听器（max_connections）、Erlang VM（process_limit / max_ports）、内核（file-max 与 net.* sysctl）；任一层仍停在默认值，前面的调优都白做。" >}}

> 💡 **译注**：三层上限是层层递进的「木桶」关系。内核对每个 TCP 连接消耗一个文件描述符，所以 `fs.file-max` / `fs.nr_open` 先决定「能不能建连」；`net.core.somaxconn` 与 `tcp_max_syn_backlog` 决定「建连请求能不能排队」；到了 Erlang VM，每个连接对应若干个 Erlang process 和 port，`process_limit` / `max_ports` 决定「进程能不能起来」；最后 EMQX 监听器的 `MAX_CONNECTIONS` 才是应用层的准入上限。默认值通常只有 1024 或 65536 的量级，任何一层不放开，压测就会在某个固定数字上停住。

## 测试 EMQX Broker 的性能

完成调优之后，就该测试 broker 的性能了。

我们将使用 [emqtt-bench](https://github.com/emqx/emqtt-bench) 工具做测试。市面上还有很多 MQTT 压测工具，比如 [mqtt-benchmark](https://github.com/krylovsk/mqtt-benchmark) 以及[其他工具](https://www.hivemq.com/mqtt-toolbox/)。

用 100 万并发连接压测 broker 不是件简单的事。建议准备多台压测机，先对这些客户端机器做调优以支撑大量连接，然后从这些客户端向 broker 发起 MQTT 连接。

你也可以用更少但配置更好的压测机，靠多块网卡从单机发出更多连接。可参考 [device-and-deployment-topology](https://www.emqx.io/docs/en/v4.4/tutorial/benchmark.html#device-and-deployment-topology)。

每台客户端机器上要做的调优：

```
sysctl -w net.ipv4.ip_local_port_range="500 65535"
echo 1000000 > /proc/sys/fs/nr_open
ulimit -n 100000
```

我们的目标是总共 100 万并发连接。那就从每台压测机 5 万连接开始；如果你的机器配置了多块网卡，可以从每块网卡各发 5 万连接。

参见 [emqtt_bench conn 命令](https://github.com/emqx/emqtt-bench#connect-benchmark)。

```
./emqtt_bench conn -c 50000 -h 216.105.138.192 -p 1883 -u myuser -P mypass

44s connect_succ total=28822 rate=659.00/sec
45s connect_succ total=29485 rate=663.00/sec
46s connect_succ total=30147 rate=662.00/sec
47s connect_succ total=30797 rate=650.00/sec
48s connect_succ total=31450 rate=653.00/sec
49s connect_succ total=32013 rate=562.44/sec
50s connect_succ total=32171 rate=158.16/sec
51s connect_succ total=32337 rate=164.36/sec
52s connect_succ total=32502 rate=165.33/sec

2m42s connect_succ total=49554 rate=143.71/sec
2m43s connect_succ total=49702 rate=147.70/sec
2m44s connect_succ total=49844 rate=142.28/sec
2m45s connect_succ total=49986 rate=143.29/sec
2m46s connect_succ total=50000 rate=14.00/sec

# If you have multiple network cards:
./emqtt_bench conn -h 216.105.138.192 -p 1883 -c 50000 --ifaddr 192.168.0.100
./emqtt_bench conn -h 216.105.138.192 -p 1883 -c 50000 --ifaddr 192.168.0.101
./emqtt_bench conn -h 216.105.138.192 -p 1883 -c 50000 --ifaddr 192.168.0.102
# So on and so forth……
```

我们可以把 EMQX Pod 端口转发出来，在 `http://localhost:18083/` 通过 EMQX Dashboard 观察当前连接数。

「Connections count」显示每个 EMQX Broker Pod 当前的活跃连接数，在测试过程中会持续增长。

你也可以在 emqx Pod 内执行这条命令：

```
./bin/emqx_ctl listeners
```

如果你已经[配置了 Prometheus](https://www.infracloud.io/prometheus-commercial-support/) 并搭配 push-gateway，可以用 [emqx prometheus 插件](https://github.com/emqx/emqx-prometheus)把数据推给 push-gateway，再由 Prometheus server 拉取。这也能帮你在仪表盘上监控 EMQX 的统计信息，例如活跃连接数。

## 结论

我们聊了 MQTT，以及把它跑在 Kubernetes 上的好处。我们选择 EMQX 作为 MQTT 平台，深入探讨了把它扩展到支撑 100 万并发连接的细节，也讨论了如何配置压测机来模拟这样的高负载、并对 broker 做性能基准测试。

按照本文列出的步骤，你可以确保自己的 EMQX broker 已经优化到位，能够承接基于 MQTT 的应用的需求，交付用户期望的性能与可靠性。

我们很想听听你的看法，欢迎联系 [Tushar](https://www.linkedin.com/in/tushar-purohit1994/) 和 [Burhan](https://www.linkedin.com/in/burhanshaikh/) 展开讨论、分享你的想法。

正在寻求构建 DevOps 策略方面的帮助，或者想把 DevOps 外包给专家？了解为什么众多初创公司和企业把我们视为[最佳 DevOps 咨询与服务公司](https://www.infracloud.io/devops-consulting-services/)之一。

---

## 总结

- **一百万连接是三层木桶，不是单个开关**：内核文件描述符与 TCP 队列、Erlang VM 的 process/port 上限、EMQX 监听器的 `MAX_CONNECTIONS`，任何一层停留在默认值，压测就会卡在固定的天花板数字上。
- **sysctl 要先分清命名空间**：`fs.*` 属于非命名空间参数，只能写进节点启动脚本（EKS 的 `pre_bootstrap_user_data`、AKS 的 `linux_os_config`、GKE 的 `linux_node_config`）；`net.*` 属于命名空间参数，可经 Pod 的 `securityContext` 下放，但前提是 kubelet 已用 `--allowed-unsafe-sysctls` 放行。
- **unsafe sysctl 只对专用节点放开**：用污点/容忍与节点亲和把 EMQX 限定在这些节点上，避免整集群都暴露在放开的内核参数下。
- **配置入口统一走 Helm values**：Erlang VM 参数放 `emqxConfig`，内核参数放 `podSecurityContext.sysctls`，不修改镜像、不手工进容器改。
- **压测端也是瓶颈**：单机连接数受临时端口范围与 `ulimit -n` 限制，实际要靠多台压测机或多网卡叠加，`emqtt_bench` 的日志里 `connect_succ` 的速率下降往往说明客户端侧先到顶了。
- **容量估算先算再做**：客户端数、吞吐、QoS、payload 大小、主题数量共同决定规格；16 核 32 GB 的需求拆成多个小节点比单台大机器更划算，因为保留了故障容忍与双向伸缩能力。
