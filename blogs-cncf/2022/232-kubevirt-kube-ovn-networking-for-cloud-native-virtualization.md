# KubeVirt + Kube-OVN：云原生虚拟化的网络方案

> 原文标题：KubeVirt + Kube-OVN: Networking for cloud native virtualization
> 原文链接：https://www.cncf.io/blog/2022/07/11/kubevirt-kube-ovn-networking-for-cloud-native-virtualization/
> 发布日期：2022-07-11

---

## 核心要点

- 创建 VM 时在 KubeVirt `VirtualMachine`（`kubevirt.io/v1alpha3`）的 `spec.template` 上加 `ovn.kubernetes.io/ip_address` 注解即可指定固定 IP，地址在整个 VM 生命周期内不变。
- Kube-OVN v1.8.3 与 v1.9.1 起，打开 `--keep-vm-ip=true` 就能让随机分配的 IP 与 VirtualMachine 实例一对一绑定、同生共死，管理员无需手工分配。
- 热迁移要先用 multus-cni 把迁移网络（KubeVirt 默认网络）与业务网络分开，再加 `allow_live_migration` 和 `default_route` 两个注解，由 Kube-OVN 自己挑网络切换时机。
- 多租户靠 VPC、Subnet、NAT-Gateway 三组 CRD 补上 Kubernetes 原生缺失的租户隔离，并额外提供 LB/EIP/NAT/Route Table 控制面，用法对齐传统数据中心网络。
- SR-IOV 走 smart NIC 的 OVS offload 直通给 VM，同时保留 OVN 逻辑流表与地址分配，在性能与 SDN 功能之间取平衡；OVS-DPDK 则是由社区自研补上的一条路。

## 导读

这篇文章回答的是：当企业想用 Kubernetes 统一管理虚拟机和容器时，网络这一层到底卡在哪里、KubeVirt 社区又做了哪些针对性改进。作者的结论是容器网络方案默认假设「IP 可以漂、租户隔离不必要」，这与 VM 场景的诉求正好相反，因此需要通过 Kube-OVN 把 OVN/OVS 那套传统虚拟化网络能力接回 Kubernetes。读完你可以拿到四块具体能力（静态 IP、热迁移不断网、多租户 VPC、SR-IOV/DPDK 加速）的配置写法与设计权衡，以及每个方案背后的取舍边界。

---

随着云原生技术向数据中心和基础设施层收敛，越来越多的企业开始用 Kubernetes 和 KubeVirt 运行虚拟化负载，在一个统一控制面里同时管理虚拟机和容器。然而 VM 的使用场景与容器差别很大；与此同时，新兴的容器网络方案并不是为虚拟化场景设计的——它们的功能集和性能特征与传统数据中心网络相去甚远。网络已经成了落地云原生虚拟化的瓶颈。

[Kube-OVN](https://github.com/kubeovn/kube-ovn)，顾名思义，是把基于 OVN/OVS 的网络与 Kubernetes 集成起来。由于 OVN 和 OVS 在传统虚拟化场景中已被广泛使用，Kube-OVN 自开源起就受到了 KubeVirt 社区的很多关注。一些 KubeVirt 的早期采用者针对自己的场景进一步完善了 Kube-OVN 的网络能力，由此催生了一大批新增和优化过的 Kube-OVN 特性，专门用来解决 KubeVirt 面临的网络挑战。

> 💡 **译注**：OVS（Open vSwitch）是数据面，负责真正转发报文；OVN 是架在它之上的控制面，用逻辑流表描述「谁和谁能通」。之所以要强调 Kube-OVN「保留了 OVN 逻辑流表」，是因为单纯把网卡直通给 VM（SR-IOV 的常见做法）会让流量绕过这套逻辑网络，安全组、ACL、多租户隔离随之全部失效——保住流表，才谈得上性能与功能兼顾。

下图是这套方案的层次关系：KubeVirt 只表达「VM 要什么网络」，真正的寻址与隔离由 Kube-OVN 翻译成 OVN 逻辑网络，再由节点上的 OVS 落成转发规则。

{{< figure src="/images/posts/cncf/232-kubevirt-kube-ovn-networking-for-cloud-native-virtualization/01-layers.svg"
    caption="KubeVirt 声明网络诉求，Kube-OVN 把它翻译成 VPC/Subnet 与 OVN 逻辑流表，节点上的 OVS 负责实际转发。" >}}

## VM 静态 IP 地址

容器网络通常不要求 IP 地址固定。但在 VM 的使用场景里，IP 地址往往就是主要的访问方式。用户通常要求 VM 在重启、升级或迁移时地址保持不变。虚拟化管理员也有控制地址分配的需求，希望自己能指定 VM 的地址。

经过若干次迭代，Kube-OVN 现在支持：

- 创建 VM 时指定 IP 地址，地址在 VM 的整个生命周期内保持稳定。
- 创建 VM 时随机分配 IP 地址，地址在 VM 的整个生命周期内保持稳定。
- 热迁移过程中网卡保持不变。

## 创建 VM 时指定静态 IP 地址

要在创建时就给 VM 指定一个具体的 IP 地址，只需在 KubeVirt `VirtualMachine` 资源的 `template` 上添加 `ovn.kubernetes.io/ip_address` 注解：

```yaml
apiVersion: kubevirt.io/v1alpha3
kind: VirtualMachine
metadata:
  name: testvm
spec:
  template:
    metadata:
      annotations:
        ovn.kubernetes.io/ip_address: 10.16.0.15
```

以这种方式创建的 VM，Kube-OVN 会按注解字段自动分配指定的 IP 地址，该地址在 VM 生命周期的剩余时间里保持稳定。

## 创建 VM 时随机分配静态 IP 地址

在某些情况下，管理员并不想每次创建 VM 都手工分配一个 IP 地址，但仍然希望地址在 VM 的整个生命周期内保持固定。

把已分配的地址与 VirtualMachine 实例关联起来的能力，在 Kube-OVN v1.8.3 和 v1.9.1 中引入。Kube-OVN 中已分配 IP 地址的生命周期将与 VirtualMachine 实例的生命周期对齐，形成一对一映射。管理员不必再为保持地址稳定而手工分配 VM 地址。

要启用这个特性，只需给 kube-ovn-controller 加上以下参数：

```
--keep-vm-ip=true
```

相关实现见 [issue #1297](https://github.com/kubeovn/kube-ovn/issues/1297) 与 [PR #1307](https://github.com/kubeovn/kube-ovn/pull/1307)。

## 热迁移过程中保持 IP 地址稳定

KubeVirt 的热迁移面临很多网络挑战，在固定 IP 场景下尤其麻烦——要避免 IP 冲突会更复杂。KubeVirt 在热迁移期间使用默认网络做状态同步。通过 multus-cni 把业务网络与迁移网络分离，我们就可以在功能层面对 IP 地址的迁移进行管理。

1. 默认网络只用于热迁移，需要 multus-cni 把 Kube-OVN 作为附加网卡挂到 VM 上。
2. 给 VM 添加相应注解，启用固定 IP 与热迁移支持：

```
<attach>.<ns>.ovn.kubernetes.io/allow_live_migration: 'true'
```

3. KubeVirt 的 DHCP 会设置错误的默认路由。需要再加一个注解：

```
<attach>.<ns>.ovn.kubernetes.io/default_route: 'true'
```

以此选中正确的默认路由网卡。

完成上述配置后，Kube-OVN 会接管热迁移过程中的网络转移，并选择合适的时机完成网络切换。

相关实现见 [PR #1001](https://github.com/kubeovn/kube-ovn/pull/1001)。

下图把热迁移的两个平面拆开看：业务流量一直走 Kube-OVN 管理的那块网卡，迁移流量走 KubeVirt 默认网络，切换动作发生在目标节点接管之后。

{{< figure src="/images/posts/cncf/232-kubevirt-kube-ovn-networking-for-cloud-native-virtualization/02-migration.svg"
    caption="热迁移的分工：默认网络只搬运内存与设备状态，业务网络的 IP 由 Kube-OVN 在切换点转移，对客户端几乎无感。" >}}

## 多租户网络

在传统虚拟化场景里，用 VPC 做多租户通常被许多企业 IT 环境视为最佳实践。然而 Kubernetes 原生缺乏租户级隔离支持，导致容器网络与 KubeVirt 在多租户能力上存在短板。

Kube-OVN 通过引入一组新的网络 CRD——VPC、Subnet、NAT-Gateway——在 Kubernetes 中实现多租户网络。KubeVirt 里的虚拟化控制面可以管理 VPC 和 Subnet，让不同的 VM 落在不同的租户网络中，从而在虚拟化场景下获得完整的多租户能力。

此外，Kube-OVN 还围绕 LB/EIP/NAT/Route Table 等提供了控制旋钮。这让管理员可以像管理传统数据中心网络那样，管理一套云原生虚拟化网络。

相关文档：`kube-ovn/vpc.md at master · kubeovn/kube-ovn`

## SR-IOV 与 OVS-DPDK 支持

KubeVirt 默认的 Pod 模式网络因为要适配 CNI 规范，数据路径长、性能不佳。另一方面，SR-IOV 模式功能不灵活、配置复杂。

Kube-OVN 通过 smart NIC 的 OVS offload 能力，把 SR-IOV 设备直通给 KubeVirt VM，从而实现高性能。Kube-OVN 同时保留了地址分配与 OVN 逻辑流表能力，既能做完整的 SDN 组网，又在性能与功能之间取得了良好的平衡。

虽然上游 KubeVirt 不支持 OVS-DPDK 类型的网络，但 Kube-OVN 社区的许多用户已各自开发了 KubeVirt 对 OVS-DPDK 的支持。因此即使是一块普通网卡，在 OVS-DPDK 加速下也能提升 VM 内的网络吞吐。

相关文档：`kube-ovn/hw-offload-mellanox.md`、`kube-ovn/hw-offload-corigine.md`、`kube-ovn/dpdk-hybrid.md`（均在 kubeovn/kube-ovn 仓库）

## 小结

本文介绍了设计云原生虚拟化网络结构时的几个有意思的用例与特殊考虑。KubeVirt 社区为 Kube-OVN 贡献了多项与虚拟化相关的特性，包括 VM 静态 IP 地址、多租户网络，以及 SR-IOV 和 OVS-DPDK。我们认为 Kube-OVN 是 KubeVirt 的好搭档，两者配合使用时，确实能把云原生虚拟化的体验点亮。希望更多 KubeVirt 社区的用户试用这些特性并给我们反馈。

## 总结

- **静态 IP 是 VM 场景的一等公民。** 容器习惯「地址漂移 + Service 发现」，VM 习惯「记住这个 IP」，所以 Kube-OVN 把地址的分配与生命周期管理做成了注解和控制器参数，而不是让上层自己维护一张 IP 表。
- **`--keep-vm-ip=true` 改变的是生命周期归属。** 开启后地址绑定到 VirtualMachine 实例而非 Pod，VM 重建后仍拿到原地址；这也意味着 IP 回收必须跟着 VM 走，删 VM 要确认地址真的释放了，否则地址池会慢慢泄漏。
- **热迁移的关键不是「不断网」，而是「切换点可控」。** 两个注解里 `default_route` 最容易被漏掉：KubeVirt 的 DHCP 会写入错误的默认路由，漏配的结果是 VM 迁移成功但流量出不去。
- **多租户要按 VPC 而不是 Namespace 建模。** Kubernetes 的 Namespace 只是名字隔离，不提供网络隔离；需要真正的租户边界时，用 Kube-OVN 的 VPC/Subnet 并配合 NAT-Gateway 规划南北向出口。
- **SR-IOV 与 OVS-DPDK 是两条不同的加速路径。** 前者依赖支持 OVS offload 的 smart NIC，功能完整但硬件门槛高；后者能用普通网卡换吞吐，代价是要接受社区自研支持、不在上游 KubeVirt 支持范围内这一事实。
