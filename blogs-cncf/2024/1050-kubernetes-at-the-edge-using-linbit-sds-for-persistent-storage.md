# 边缘上的 Kubernetes：用 LINBIT SDS 做持久化存储

> 原文标题：Kubernetes at the edge using LINBIT SDS for persistent storage
> 原文链接：https://www.cncf.io/blog/2024/11/28/kubernetes-at-the-edge-using-linbit-sds-for-persistent-storage/
> 发布日期：2024-11-28
> 原文作者：Matt Kereczman

---

## 核心要点

- 在一套 3 节点、总内存 6Gi、单价不到 100 美元的 Le Potato（2GB Raspberry Pi 4B 克隆）ARM SBC 集群上，LINBIT SDS 部署完成后仍留出 **69%–73%** 的 CPU 空闲。
- 静止状态下 LINBIT SDS 全部容器合计占用 **127m CPU / 719Mi 内存**，不到单个 CPU 核的四分之一、不到集群 6Gi 内存的 1/6。
- MinIO 上传 583Mi 数据期间，合计占用升到 **317m CPU / 846Mi 内存**，增量主要来自 LINSTOR satellite 持有 DRBD bitmap。
- 用 `echo c > /proc/sysrq-trigger` 故意让 potato-0 内核崩溃，Kubernetes 约 **5 分钟**后才开始回收该节点上的 Pod，期间 potato-1 的 DRBD 副本状态始终是 `UpToDate`，可以直接接管。
- 重建 Pod 后 MinIO 桶内数据完整，原因是 DRBD **同步复制**：写入在返回前已落到多个节点的物理副本上。
- 若 Pod 被调度到没有物理副本的节点，CSI 驱动会创建 **diskless** 资源，通过 DRBD 复制网络远程读写——这对延迟敏感负载（如数据库）不利，需要显式开启卷本地性（locality）约束。

## 导读

这是一篇「用最差的硬件验证最硬的需求」的实测记录。作者是 LINBIT 的 Matt Kereczman，他把 LINBIT SDS（LINSTOR + DRBD）跑在一套三块 Le Potato ARM 单板机组成的 K3s 集群上——按他自己的说法，这是他能接受的硬件能力下限。文章给出两组 `kubectl top` 数据说明资源占用极低，然后用一次真实的内核崩溃演示了主机级故障下数据不丢、服务能接管的过程。对在边缘场景里纠结「持久化存储要不要上分布式块存储」的人，这篇的价值在于它把「小到极限能不能跑」这个前置问题先答掉了。

---

边缘计算是一种分布式计算范式：把数据处理与计算推向数据来源，或者网络的「边缘」。这降低了延迟，也让「互联网连通性」不再是边缘服务用户单点故障的来源。

由于边缘计算环境涉及的硬件比传统集中式数据中心拓扑更多，就需要让这些硬件保持相对便宜、可替换。一般来说，这意味着边缘上运行的硬件系统资源会比你在中心机房里见到的更少。

LINBIT SDS 由 LINBIT® 的 LINSTOR® 与 DRBD® 组成，对系统资源的占用非常小。这给其他边缘服务与应用留下了更多资源，也让它成为解决边缘持久化存储需求的理想候选。

LINBIT SDS 的核心职能，是为它所集成的众多平台提供有韧性、功能丰富的块存储。韧性来自 DRBD——这个由 LINSTOR 在 LINBIT SDS 中管理的块存储复制驱动，让服务能够容忍主机级故障。这在边缘很重要：当你用的是不那么便宜、也不像数据中心里那样具备容错能力的硬件时，主机级故障会更频繁。

为了验证并展示我上面关于 LINBIT SDS 的这些说法，我用了我那套可靠的 [Libre Computer AML-S905X-CC（Le Potato）ARM 单板机（SBC）](https://libre.computer/products/aml-s905x-cc/)集群来跑 LINBIT SDS 与 [K3s](https://k3s.io/)。如果你不熟悉「Le Potato」SBC，它其实就是 2GB 版 Raspberry Pi 4 model B 的克隆。我会把我这套「土豆集群」形容为：相比 LINBIT 部分用户使用的企业级硬件，它严重算力不足；我甚至会说，这就是我愿意尝试这类方案的硬件能力下限。想看 LINBIT SDS 在强得多的 ARM 系统上的表现，可以读我另一篇博客 [Benchmarking on Ampere Altra Max Platform with LINBIT SDS](https://linbit.com/blog/benchmarking-on-ampere-altra-max-platform-with-linbit-sds/)。话虽如此——如果 LINBIT SDS 能跑在我这套廉价的树莓派克隆集群上，那它跑在哪都行。

下面是我家实验室里土豆集群与散热系统的真实照片\*：

📝 **注意**：这不是真实照片。

## 系统资源占用很小

我用的这套集群可用资源并不多。用 `kubectl top node` 命令，可以看到在已经部署 LINBIT SDS 的情况下，每个节点还剩多少资源。

```
root@potato-0:~# kubectl top node
NAME       CPU(cores)   CPU%   MEMORY(bytes)   MEMORY%
potato-0   1111m        27%    1495Mi          77%
potato-1   1277m        31%    1666Mi          86%
potato-2   1096m        27%    1634Mi          84%
```

这些四核 Libre Computer SBC 的单个 CPU 核心等于 1000m，也就是 1000 millicpu。上面的输出说明：在跑着 LINBIT SDS 与 Kubernetes 的情况下，它们仍有 **69%–73% 的 CPU 资源可用**。这些 2Gi 的 SBC 上内存压力极其紧张，但多少还剩一点腾挪空间。

Kubernetes 里一个典型的 LINBIT SDS 部署包含以下容器：

- LINSTOR operator
- LINSTOR controller
- LINSTOR satellites
- LINSTOR CSI controller
- LINSTOR CSI daemonset
- LINSTOR 高可用（HA）controller daemonset

> 📝 **注意**：想确认最新版 LINBIT SDS 在 Kubernetes 中用到哪些容器，可以查看 LINBIT 维护的镜像清单：[charts.linstor.io](https://charts.linstor.io/)。

用 `kubectl top pods -n linbit-sds --sum` 可以看到 LINBIT SDS 各容器占了多少内存与 CPU。

```
root@potato-0:~# kubectl top -n linbit-sds pods --sum
NAME                                                   CPU(cores)   MEMORY(bytes)
ha-controller-bk2rh                                    4m           20Mi
ha-controller-bxhs7                                    5m           19Mi
ha-controller-knvg8                                    3m           21Mi
linstor-controller-5b84bfc497-wrbdn                    25m          168Mi
linstor-csi-controller-8c9fdd6c-q7rj5                  45m          124Mi
linstor-csi-node-c46bb                                 3m           31Mi
linstor-csi-node-knmv2                                 4m           29Mi
linstor-csi-node-x9bhr                                 3m           33Mi
linstor-operator-controller-manager-6dd5bfbfc8-cfp7t   10m          57Mi
potato-0                                               9m           87Mi
potato-1                                               10m          68Mi
potato-2                                               10m          57Mi
                                                       ________     ________
                                                       127m         719Mi
```

也就是不到单个 CPU 核心的四分之一、不到我这套小集群 6Gi 内存里的 1Gi。

如果我为演示用的 MinIO Pod 创建一个由 LINBIT SDS 供给、双副本的持久卷声明（PVC），就能在真正跑着服务的时候再看一次利用率。用下面这份 PVC 与 Pod 清单，LINBIT SDS 会供给一个 LINSTOR 卷、按 storageClass 里的定义用 DRBD 在两个节点间复制它，并把 MinIO Pod 调度上去、数据落到 LINBIT SDS 管理的存储上。

```
root@potato-0:~# kubectl apply -f - <<EOF
apiVersion: v1
kind: Namespace
metadata:
  name: minio
  labels:
    name: minio
EOF
namespace/minio created

root@potato-0:~# kubectl apply -f - <<EOF
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: demo-pvc-0
  namespace: minio
spec:
  storageClassName: linstor-csi-lvm-thin-r2
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 4G
EOF
persistentvolumeclaim/demo-pvc-0 created

root@potato-0:~# kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  labels:
    app: minio
  name: minio
  namespace: minio
spec:
  containers:
  - name: minio
    image: quay.io/minio/minio:latest
    command:
    - /bin/bash
    - -c
    args:
    - minio server /data --console-address :9090
    volumeMounts:
    - mountPath: /data
      name: demo-pvc-0
  volumes:
  - name: demo-pvc-0
    persistentVolumeClaim:
      claimName: demo-pvc-0
EOF
pod/minio created
```

用 `kubectl port-forward pod/minio 9000 9090 -n minio --address 0.0.0.0` 命令，我把 `potato-0` 节点上 9000 端口的流量转发到了 MinIO Pod。接着我通过 [https://potato-0:9000](https://potato-0:9000/) 上的 MinIO 控制台，开始往一个新桶（`bucket-0`）里上传一个 Debian 镜像（583Mi）。上传期间我又抓了一次 `kubectl top` 的输出，与之前的结果对比。

```
root@potato-2:~# kubectl top pods -n linbit-sds --sum
NAME                                                   CPU(cores)   MEMORY(bytes)
ha-controller-bk2rh                                    3m           22Mi
ha-controller-bxhs7                                    5m           26Mi
ha-controller-knvg8                                    6m           16Mi
linstor-controller-5b84bfc497-wrbdn                    72m          174Mi
linstor-csi-controller-8c9fdd6c-q7rj5                  30m          127Mi
linstor-csi-node-c46bb                                 8m           33Mi
linstor-csi-node-knmv2                                 3m           25Mi
linstor-csi-node-x9bhr                                 2m           31Mi
linstor-operator-controller-manager-6dd5bfbfc8-cfp7t   174m         58Mi
potato-0                                               4m           118Mi
potato-1                                               8m           131Mi
potato-2                                               7m           81Mi
                                                       ________     ________
                                                       317m         846Mi
root@potato-2:~# kubectl top node
NAME       CPU(cores)   CPU%   MEMORY(bytes)   MEMORY%
potato-0   2581m        64%    1623Mi          84%
potato-1   1556m        38%    1713Mi          88%
potato-2   1147m        28%    1636Mi          84%
```

差别相当小。LINSTOR satellite Pod（potato-0、potato-1、potato-2）的内存比第一次采样多了一点。多出来的内存很可能是用来存 DRBD 的 bitmap：potato-0 和 potato-1 上有物理副本，而 potato-2 上是一个不带 bitmap 的 diskless「仲裁者」（tiebreaker）分配。

```
root@potato-2:~# kubectl exec -n linbit-sds deployments/linstor-controller -- linstor resource list
+----------------------------------------------------------------------------------------------------------------+
| ResourceName                             | Node     | Port | Usage  | Conns |      State | CreatedOn           |
|================================================================================================================|
| pvc-e5c40aa3-e9b2-40dc-b096-e96a61a27d47 | potato-0 | 7000 | InUse  | Ok    |   UpToDate | 2023-09-08 17:37:32 |
| pvc-e5c40aa3-e9b2-40dc-b096-e96a61a27d47 | potato-1 | 7000 | Unused | Ok    |   UpToDate | 2023-09-08 17:37:18 |
| pvc-e5c40aa3-e9b2-40dc-b096-e96a61a27d47 | potato-2 | 7000 | Unused | Ok    | TieBreaker | 2023-09-08 17:37:40 |
+----------------------------------------------------------------------------------------------------------------+
```

上面这些容器在集群里的位置关系如下：

{{< figure src="/images/posts/cncf/1050-kubernetes-at-the-edge-using-linbit-sds-for-persistent-storage/01-linbit-layers.svg"
    caption="LINBIT SDS 的组件分层：工作负载只认 PVC，LINSTOR 负责卷的放置决策、satellite 在节点上执行，DRBD 负责把同一份块设备同步复制到多个节点。" >}}

## 主机故障时的韧性

现在存储里已经有数据了，我可以模拟一次集群故障，看看数据是否还在。从 `linstor resource list` 的输出可以看出 MinIO Pod 跑在 potato-0 上（该 PVC 在 potato-0 上显示为 `InUse`）。于是我直接在 potato-0 上执行 `echo c > /proc/sysrq-trigger`。这会立刻让内核崩溃，除非你另行配置，否则它不会自己重启。

在等 Kubernetes 察觉并对故障作出反应的过程中，我查看了剩余节点上 DRBD 的状态，看到 potato-1 这个仍然「有盘」的 peer 报告数据为 `UpToDate`，因此它有能力接管服务：

```
root@potato-2:~# kubectl exec -it -n linbit-sds potato-1 -- drbdadm status
pvc-e5c40aa3-e9b2-40dc-b096-e96a61a27d47 role:Secondary
  disk:UpToDate
  potato-0 connection:Connecting
  potato-2 role:Secondary
    peer-disk:Diskless

root@potato-2:~# kubectl exec -it -n linbit-sds potato-2 -- drbdadm status
pvc-e5c40aa3-e9b2-40dc-b096-e96a61a27d47 role:Secondary
  disk:Diskless
  potato-0 connection:Connecting
  potato-1 role:Secondary
    peer-disk:UpToDate
```

大约 **五分钟后**，Kubernetes 才察觉到故障，并开始终止 potato-0 上的 Pod。我这里没有用 Deployment 或其他工作负载资源来管理这个 Pod，所以它不会自己重新调度。要把 Pod 从一个已死的节点上删掉，得用强制方式：`kubectl delete pod -n minio minio --force`。Pod 删掉后，我就可以用之前那条命令把它重建出来：

```
root@potato-2:~# kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  labels:
    app: minio
  name: minio
  namespace: minio
spec:
  containers:
  - name: minio
    image: quay.io/minio/minio:latest
    command:
    - /bin/bash
    - -c
    args:
    - minio server /data --console-address :9090
    volumeMounts:
    - mountPath: /data
      name: demo-pvc-0
  volumes:
  - name: demo-pvc-0
    persistentVolumeClaim:
      claimName: demo-pvc-0
EOF
pod/minio created
```

Pod 被重新调度到 potato-1、并从 potato-1 重启了到 MinIO Pod 的端口转发之后，我再次访问控制台，看到桶里的内容完好无损。这是因为 LINBIT SDS 为 MinIO 的持久存储创建的 DRBD 资源，会在集群 peer 之间**同步复制**写入。也就是说，用了 DRBD，你在集群中不止一个节点上任何时刻都持有块设备的逐块副本。

在这个场景里，K3s 恰好把 MinIO Pod 重新调度到了另一个持有 DRBD 设备物理副本的节点上，但并不总是这么走运。如果 K3s 把 Pod 调度到一个没有物理副本的节点上，LINSTOR CSI 驱动会在那个节点上创建我们称之为「diskless」的资源。diskless 资源借助 DRBD 的复制网络，把「无盘 peer」挂到集群里持有物理副本的节点上，从而通过网络完成读写。你可以把它类比成 NVMe-oF 或 iSCSI 的 target 与 initiator，只不过它用的是 DRBD 内部协议。由于这对延迟敏感的工作负载（比如数据库）可能不可接受，你可以[配置 LINBIT SDS 在 Kubernetes 中强制卷本地性](https://linbit.com/drbd-user-guide/linstor-guide-1_0-en/#s-kubernetes-volume-accessibility-and-locality)。

{{< figure src="/images/posts/cncf/1050-kubernetes-at-the-edge-using-linbit-sds-for-persistent-storage/02-failover.svg"
    caption="主机级故障的接管过程：potato-0 崩溃后，potato-1 上的物理副本仍是 UpToDate，因此重建 Pod 后数据可直接继续服务，不依赖任何数据重建。" >}}

> 💡 **译注**：这里最容易被忽略的是「5 分钟」这个数字。Kubernetes 默认的 node monitor 周期与 Pod 驱逐超时，决定了无状态应用和数据库在故障下的表现完全不同——数据库通常有更严格的恢复时间目标（RTO），所以生产环境里要么调短 `node-monitor-grace-period` 一类参数，要么直接用带 quorum 的分布式存储来绕开「等待节点被判死」这一步。作者用裸 Pod 演示，把这个延迟暴露得很清楚。

## 总拥有成本（TCO）

LINBIT SDS 是开源的，LINBIT 以订阅方式提供[支持与服务](https://linbit.com/software-defined-storage/)。这意味着从采购角度看，总拥有成本（TCO）最低可以只等于你的硬件价格。写这篇博客时，我那套土豆集群[在 Amazon 上不到 100 美元](https://www.amazon.com/Libre-Computer-AML-S905X-CC-Potato-64-bit/dp/B074P6BNGZ/)就能买到。现实中你不会真的拿几块树莓派克隆板去跑什么正经业务，但我想我已经说明了：跑一套 LINBIT SDS 集群并不需要花几万美元买硬件。

TCO 的另一面是运营成本，而涉及开源软件时这部分会更抽象一些。招一个熟悉分布式存储的 Linux 系统管理员的成本，因你所在地区而差异很大；而且你还得有足够多的其他工作让这位管理员忙起来，这笔薪水才算划算。如果这让开源听起来很贵，你也没错——但 LINBIT 用远低于自雇一名[分布式存储专家](https://www.youtube.com/watch?v=r_3GcGCXtUo)的价格向用户提供订阅，来为它的软件和用户背书。

最终，真实 TCO 取决于你组织内部已有的专业能力，以及他们能拿出多少空闲精力去维护一个像 LINBIT SDS 这样的开源方案。我觉得这里正好可以引用一句关于开源软件的我最喜欢的说法：「自由是言论自由的那种自由，不是免费啤酒的那种免费。」

## 结语

我已经证明了——至少对我自己，也希望对你这位读者——你*确实*能在一套塞得进鞋盒的集群上跑 LINBIT SDS 与 Kubernetes，而且这套集群的价格大概比你那个鞋盒里原本装的鞋还便宜。LINSTOR 的效率，配上 DRBD 提供的韧性块存储，让用可替换硬件跑边缘服务成为可能。Kubernetes 与 LINBIT SDS 的自愈特性，让替换一个节点简化成执行一条把它加入集群的命令——这个组合因此成为在边缘跑持久化容器的出色平台。

为了写这篇博客，我用这套「土豆集群」跑了几天，我对它很满意，但也急着去折腾一些更强一点的 ARM 系统。过去我在小型 Micro ATX、Intel 处理器的板子上用 DRBD 加 Pacemaker 做过高可用集群，效果很好；而新一代 ARM 系统的低功耗与小体积，对边缘环境更有吸引力。如果你有符合这些条件的特定硬件平台经验，欢迎[加入 LINBIT Slack 社区](https://forums.linbit.com/)给我留言。

---

## 总结

- **资源占用是这篇最硬的证据**：静止 127m / 719Mi，跑满上传时 317m / 846Mi，说明 LINSTOR + DRBD 的控制面开销在边缘这种「每个 MB 都要算」的环境里是可以接受的。
- **同步复制决定了故障语义**：写入返回前就已经落到多个物理副本，所以主机崩溃后剩下的副本可以直接服务；代价是写延迟取决于最慢的那个 peer。
- **diskless 是双刃剑**：它让 Pod 在任何节点都能挂上卷（调度自由），但读写要过网络；对数据库这类延迟敏感负载，必须显式配置卷本地性。
- **别忽略「等待节点被判死」的延迟**：作者实测约 5 分钟 Kubernetes 才开始回收故障节点上的 Pod，这个数字直接进入 RTO，需要用参数或架构手段处理。
- **TCO 的算法要算全**：「不到 100 美元」只是采购成本，真正的成本是「有没有一个懂分布式存储的人长期看着它」——这也是开源方案最容易被低估的一项。
- 一句话：边缘持久化存储的瓶颈通常不在软件能不能跑，而在你愿不愿意为「硬件一定会坏」这件事设计流程。
