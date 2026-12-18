# Kubernetes 1.27：为 NodePort Service 分配端口时避免冲突

> 原文标题：Kubernetes 1.27: Avoid Collisions Assigning Ports to NodePort Services
> 原文链接：https://kubernetes.io/blog/2023/05/11/nodeport-dynamic-and-static-allocation/
> 发布日期：2023-05-11
> 原文作者：Xu Zhenglun（Alibaba）

---

## 核心要点

- NodePort 端口可以动态分配（不写 `nodePort`，控制面挑一个空闲端口），也可以静态指定，但手写的端口必须全集群唯一，撞车就直接创建失败。
- 1.27 引入 Alpha 特性门控 `ServiceNodePortStaticSubrange`，借鉴 1.24 对 ClusterIP 的做法，把 nodePort 范围切成静态段与动态段两段。
- 分界偏移量的公式是 `min(max(16, nodeport-size / 32), 128)`，结果落在 16 到 128 之间；范围不足 16 个端口时偏移量为 0，即全部动态分配。
- 静态段从范围起点往上算（默认 30000–30085，共 86 个端口），动态段是剩下的 30086–32767；动态分配**先用高端**，用尽后才回头下沉到静态段。
- 只要把固定用途的服务（例如约定端口 30009 的 MinIO）放在静态段，就不会被并发创建的其他 NodePort/LoadBalancer Service 抢走端口。

## 导读

集群里出现「创建 Service 报端口冲突」往往不是巧合：有人写死了 `nodePort: 30009`，而在它被创建之前，另一个 NodePort Service 已经被动态分配到了同一个端口。1.27 的 Alpha 特性门控 `ServiceNodePortStaticSubrange` 用一个很轻的办法缓解这个问题——把端口范围切成静态段和动态段，让两套分配策略各占一段，互不越界。这篇文章给出了公式、默认范围下的具体数字，以及五种端口范围（极小、下边界、默认、上边界、超大）的完整算例。如果你在运维需要固定端口的服务，或者被这类冲突折腾过，这篇值得读完。

---

在 Kubernetes 中，Service 可以为运行在一组 Pod 上的应用提供统一的流量端点。客户端可以使用 Service 提供的虚拟 IP 地址（或称 *VIP*）进行访问，Kubernetes 会为访问不同后端 Pod 的流量做负载均衡。但 `ClusterIP` 类型的 Service 只能提供集群内节点的访问，来自集群外部的流量无法路由进来。解决这个问题的一种方式是使用 `type: NodePort` 的 Service：它在集群所有节点的某个特定端口上建立映射，从而把外部流量重定向到集群内部。

## Kubernetes 如何为 Service 分配节点端口

创建一个 `type: NodePort` 的 Service 时，其对应的端口会以两种方式之一被分配：

- **动态**：如果 Service 类型是 `NodePort`，且你没有在 Service 的 `spec` 中显式设置 `nodePort` 值，Kubernetes 控制面会在创建时自动分配一个未使用的端口。
- **静态**：除了上述动态自动分配之外，你也可以显式指定一个落在 nodeport 端口范围配置之内的端口。

你手动指定的 `nodePort` 值必须在整个集群内唯一。如果尝试创建一个 `type: NodePort` 的 Service，而显式指定的节点端口已被分配，就会报错。

## 为什么需要预留 NodePort Service 的端口

有时，你可能希望某个 NodePort Service 运行在众所周知的端口上，以便集群内外的其他组件和用户能够使用它们。

在一些复杂的集群部署里，Kubernetes 节点与其他服务器混在同一网络中，这时可能需要用某些预定义端口来通信。尤其是，一些基础组件不能依赖支撑 `type: LoadBalancer` Service 的 VIP，因为该集群的虚拟 IP 地址映射实现本身就依赖这些基础组件。

现在假设你需要把 Kubernetes 上的 MinIO 对象存储服务暴露给集群外运行的客户端，而约定好的端口是 `30009`，那么需要创建如下 Service：

```
apiVersion: v1
kind: Service
metadata:
  name: minio
spec:
  ports:
  - name: api
    nodePort: 30009
    port: 9000
    protocol: TCP
    targetPort: 9000
  selector:
    app: minio
  type: NodePort
```

然而，如前所述，如果 `minio` Service 所需的端口（30009）没有被预留，而另一个 `type: NodePort`（也可能是 `type: LoadBalancer`）的 Service 在 `minio` 创建之前或同时被创建并被动态分配端口，那么 TCP 端口 30009 就可能被分配给那个 Service；这样一来，`minio` Service 的创建就会因节点端口冲突而失败。

## 如何避免 NodePort Service 端口冲突

Kubernetes 1.24 针对 `type: ClusterIP` 的 Service 做了改动，把集群 IP 地址的 CIDR 范围划分成两个区段，使用不同的分配策略来[降低冲突风险](https://kubernetes.io/docs/reference/networking/virtual-ips/#avoiding-collisions)。在 Kubernetes 1.27 中，作为 Alpha 特性，你可以对 `type: NodePort` 的 Service 采用类似策略：启用新的[特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) `ServiceNodePortStaticSubrange`。打开它之后，`type: NodePort` 的 Service 会使用不同的端口分配策略，从而降低冲突风险。

`NodePort` 的端口范围会按公式 `min(max(16, nodeport-size / 32), 128)` 进行划分。该公式的结果是一个 16 到 128 之间的数字，并且随着 nodeport 范围变大，步长也随之增大。公式的结果决定了静态端口范围的大小。当端口范围小于 16 时，静态端口范围的大小会被设为 0，这意味着所有端口都将动态分配。

动态端口分配默认使用**上段**，一旦该段耗尽，才会使用下段。这样用户就可以在下段做静态分配，而冲突风险很低。

> 💡 **译注**：为什么动态分配要先从高端开始？因为静态端口是「有人明确要」的，而静态段被安排在范围的低端；动态段从另一端（高端）长过来，两者只有在端口池几乎耗尽时才会相遇。也就是说，这个设计不是把冲突概率减小一点，而是把「动态分配占用了你想预留的端口」这个原因彻底从正常路径上移除。反过来说，如果你的静态端口写在了动态段里，保护就失效了——所以公式算出的静态段边界值得记住。

![NodePort 范围被切成静态段与动态段：手动指定的 nodePort 应落在低端静态段，动态分配从高端出发、仅在耗尽后才下沉。](/images/posts/kubernetes/513-nodeport-dynamic-and-static-allocation/01-port-bands.svg)

## 示例

### 默认范围：30000-32767

| 范围属性 | 值 |
| --- | --- |
| service-node-port-range | 30000-32767 |
| 带宽偏移量 | `min(max(16, 2768/32), 128)` = `min(max(16, 86), 128)` = `min(86, 128)` = 86 |
| 静态段起点 | 30000 |
| 静态段终点 | 30085 |
| 动态段起点 | 30086 |
| 动态段终点 | 32767 |

```
pie showData
    title 30000-32767
    "Static" : 86
    "Dynamic" : 2682
```

### 极小范围：30000-30015

| 范围属性 | 值 |
| --- | --- |
| service-node-port-range | 30000-30015 |
| 带宽偏移量 | 0 |
| 静态段起点 | - |
| 静态段终点 | - |
| 动态段起点 | 30000 |
| 动态段终点 | 30015 |

```
pie showData
    title 30000-30015
    "Static" : 0
    "Dynamic" : 16
```

### 小范围（下边界）：30000-30127

| 范围属性 | 值 |
| --- | --- |
| service-node-port-range | 30000-30127 |
| 带宽偏移量 | `min(max(16, 128/32), 128)` = `min(max(16, 4), 128)` = `min(16, 128)` = 16 |
| 静态段起点 | 30000 |
| 静态段终点 | 30015 |
| 动态段起点 | 30016 |
| 动态段终点 | 30127 |

```
pie showData
    title 30000-30127
    "Static" : 16
    "Dynamic" : 112
```

### 大范围（上边界）：30000-34095

| 范围属性 | 值 |
| --- | --- |
| service-node-port-range | 30000-34095 |
| 带宽偏移量 | `min(max(16, 4096/32), 128)` = `min(max(16, 128), 128)` = `min(128, 128)` = 128 |
| 静态段起点 | 30000 |
| 静态段终点 | 30127 |
| 动态段起点 | 30128 |
| 动态段终点 | 34095 |

```
pie showData
    title 30000-34095
    "Static" : 128
    "Dynamic" : 3968
```

### 超大范围：30000-38191

| 范围属性 | 值 |
| --- | --- |
| service-node-port-range | 30000-38191 |
| 带宽偏移量 | `min(max(16, 8192/32), 128)` = `min(max(16, 256), 128)` = `min(256, 128)` = 128 |
| 静态段起点 | 30000 |
| 静态段终点 | 30127 |
| 动态段起点 | 30128 |
| 动态段终点 | 38191 |

```
pie showData
    title 30000-38191
    "Static" : 128
    "Dynamic" : 8064
```

## 总结

- **问题的真实形态**：冲突只在「写死端口 + 动态分配抢先」时出现。旧行为下动态分配可以从整个范围的任何位置取端口，你无法保证某个端口一定留给自己。
- **机制的要点**：静态段固定在范围低端、大小由 `min(max(16, nodeport-size / 32), 128)` 算出，动态段占据其余部分并从高端开始消耗。两段不重叠，常规路径上的抢端口因此消失。
- **默认范围下的结论**：30000–30085 是静态段（86 个），30086–32767 是动态段。想预留固定端口，就该落在 30000–30085 里。
- **小心两个极端**：范围小于 16 个端口时静态段为 0，全部动态分配；范围超过 4096 个端口后偏移量封顶 128，静态段不再继续变大。
- **别忘了前提**：这是 1.27 的 Alpha 特性，需要显式开启 `ServiceNodePortStaticSubrange` 门控；更要记住端口冲突只是创建失败的一个原因——手工写死端口的服务仍应核对是否落在静态段内，否则保护形同虚设。

