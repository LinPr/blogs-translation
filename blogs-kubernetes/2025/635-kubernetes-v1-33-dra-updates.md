# Kubernetes v1.33：Dynamic Resource Allocation 的新特性

> 原文标题：Kubernetes v1.33: New features in DRA
> 原文链接：https://kubernetes.io/blog/2025/05/01/kubernetes-v1-33-dra-updates/
> 发布日期：2025-05-01
> 原文作者：Morten Torkildsen（Google）、Patrick Ohly（Intel）

---

## 核心要点

- DRA 于 v1.26 以 alpha 引入，为 v1.31 做过一次大幅重新设计，v1.32 主体功能进入 beta；v1.33 仍是 beta，项目希望 v1.34 达到 GA。
- 一项特性晋级 beta：Driver-owned Resource Claim Status，驱动可以针对每个已分配设备上报驱动专属状态，对网络设备尤其有用。
- 四项新 alpha：Partitionable Devices（可分区设备）、Device Taints and Tolerations、Prioritized List（优先列表）、Admin Access。
- Admin Access 收紧：只有带 `resource.k8s.io/admin-access: "true"` 标签的命名空间里的用户，才能创建带 `adminAccess` 字段的 ResourceClaim / ResourceClaimTemplate。
- 新增 v1beta2 API 以简化使用体验，同时改进 DRA 的 RBAC 规则，并支持 DRA 驱动的无缝升级。
- v1.34 计划让 DRA 默认在所有集群启用，届时仍为 beta 的 DRA 特性将默认打开，v1.33 新增的 alpha 特性则推进到 beta。

## 导读

DRA 从 v1.26 的 alpha 一路走到 v1.33 的 beta，这个版本没有再动大手术，而是补上一批让它在真实集群里可用的能力：驱动能上报设备状态、一块物理设备可以按需切分、设备可以被打上污点、一次请求可以给出备选设备列表。文章逐条交代了这四项新 alpha 特性和一项刚晋级 beta 的特性，也说明了为 GA 做的 API 与 RBAC 准备。如果你在评估 v1.33 里的设备管理能力，这篇是最直接的一份清单。

---

Kubernetes 的 [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（DRA）最初在 v1.26 中作为 alpha 特性引入，随后在为 Kubernetes v1.31 准备时又经历了一次大幅重新设计。DRA 的主体功能在 v1.32 进入 beta，项目希望它能在 Kubernetes v1.34 达到正式可用（GA）。

DRA 的基础能力集提供了一套比 Device Plugin 强大得多、也灵活得多的设备请求 API。虽然 DRA 在 v1.33 中仍是 beta 特性，但 DRA 团队一直在密集实现新特性和使用体验改进：一项特性晋级 beta，一批新特性以 alpha 形式加入，团队也在让 DRA 离 GA 更近一步。

## 晋级到 beta 的特性

[Driver-owned Resource Claim Status](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#resourceclaim-device-status) 晋级 beta。它允许驱动为 resource claim 中每个已分配的设备上报驱动专属的设备状态数据，这在支持网络设备时特别有用。

## 新增的 alpha 特性

[Partitionable Devices](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#partitionable-devices) 允许驱动对外公布若干相互重叠的逻辑设备（“分区”），并让驱动根据实际被分配的设备动态重新配置物理设备。这样就能按需切分设备以满足工作负载的需求，从而提高利用率。

![可分区设备的分配回路：驱动公布重叠分区，调度器只按逻辑设备做分配决策，物理设备如何切分最终由驱动按实际分配结果决定。](/images/posts/kubernetes/635-kubernetes-v1-33-dra-updates/01-partitionable-devices.svg)

> 💡 **译注**：为什么分区能力必须由驱动而不是调度器来兑现？因为调度器看到的只是驱动在 ResourceSlice 里声明的逻辑设备视图，它并不知道这些分区在硬件上是否可以共存——比如 GPU 的 MIG 切分对内存与算力有组合约束。把“公布分区”和“按分配结果重配硬件”这两步都留给驱动，调度器才能保持无状态，而硬件约束仍由最了解它的那一层负责。

[Device Taints and Tolerations](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/device-taints/#device-taints-and-tolerations) 允许给设备打上污点，并让工作负载去容忍这些污点。驱动或集群管理员因此可以把设备标记为不可用。视污点的效果而定，这可以阻止设备被分配，也可以驱逐正在使用该设备的 Pod。

[Prioritized List](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#prioritized-list) 让用户为工作负载指定一份可接受设备的列表，而不只是单一类型的设备。比如工作负载在单块高性能 GPU 上跑得最好，但用两块中端 GPU 也能跑。调度器会按顺序尝试满足列表中的备选项，因此工作负载会拿到集群中当前可用的最优设备组合。

[Admin Access](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#admin-access) 做了更新：现在只有位于带 `resource.k8s.io/admin-access: "true"` 标签的命名空间内的用户，才有权在该命名空间中创建带 `adminAccess` 字段的 ResourceClaim 或 ResourceClaimTemplate 对象。这赋予管理员访问使用中设备的能力，并且在把设备暴露给容器时可能开启额外权限。这条限制确保非管理员用户无法滥用该特性。

## 为正式可用做准备

新增了 v1beta2 API，用于简化使用体验，并为将来加入更多特性打基础。DRA 的 RBAC 规则得到改进，同时加入了对 DRA 驱动无缝升级的支持。

## 下一步

v1.34 的计划比 v1.33 更有野心。最重要的是，我们（Kubernetes 设备管理工作组）希望把 DRA 带到正式可用，这将使它在所有 v1.34 集群上默认可用。这也意味着 v1.34 中许多——也许是全部——仍处于 beta 的 DRA 特性将默认启用，使用起来会容易得多。

在 v1.33 中加入的那些 alpha 特性，将在 v1.34 推进到 beta。

## 参与其中

一个好的起点是加入 WG Device Management 的 [Slack 频道](https://kubernetes.slack.com/archives/C0409NGC1TK)和[例会](https://docs.google.com/document/d/1qxI87VqGtgN7EAJlqVfxx86HGKEAc2A3SKru8nJHNkQ/edit?tab=t.0#heading=h.tgg8gganowxq)，会议时间同时照顾到美/欧与欧/亚太两个时段。

并非所有增强想法都已经登记为 issue，所以如果你想帮忙，或者自己就有想法，欢迎来和我们聊。各个层次都有活可干，从困难的核心改动到 kubectl 的易用性改进，新人都可以接手。

## 致谢

衷心感谢所有贡献者：

- Cici Huang（[cici37](https://github.com/cici37)）
- Ed Bartosh（[bart0sh](https://github.com/bart0sh)）
- John Belamaric（[johnbelamaric](https://github.com/johnbelamaric)）
- Jon Huhn（[nojnhuh](https://github.com/nojnhuh)）
- Kevin Klues（[klueska](https://github.com/klueska)）
- Morten Torkildsen（[mortent](https://github.com/mortent)）
- Patrick Ohly（[pohly](https://github.com/pohly)）
- Rita Zhang（[ritazh](https://github.com/ritazh)）
- Shingo Omura（[everpeace](https://github.com/everpeace)）

## 总结

- 这个版本对 DRA 而言是“补齐拼图”而非“重做设计”：API 已进入 v1beta2 的收敛期，剩下的扩张都发生在可选特性上。
- 四项 alpha 分别覆盖“设备怎么切”（Partitionable Devices）、“设备能不能用”（Device Taints）、“设备不够好但有替代”（Prioritized List）、“谁能越权访问设备”（Admin Access），正好对应设备管理最常见的四类需求。
- Driver-owned Resource Claim Status 晋级 beta 值得重点关注：设备黑盒是 DRA 相对 Device Plugin 的主要劣势之一，把设备状态回传给 API server 是补齐可观测性的关键一步。
- `adminAccess` 的命名空间标签白名单是一个安全默认值：没有这个标签，普通用户可以借 DRA 绕开常规的设备访问限制。
- 真正的分水岭是 v1.34：DRA GA 之后特性门控默认打开，届时升级前必须确认驱动已适配 v1beta2 API 与无缝升级流程，否则设备申请会随 API 版本一起失效。
