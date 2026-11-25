# 使用 Kubernetes Device Plugin 与 RuntimeClass 在 Ingress Controller 中实现硬件加速的 SSL/TLS 终止

> 原文标题：Hardware Accelerated SSL/TLS Termination in Ingress Controllers using Kubernetes Device Plugins and RuntimeClass
> 原文链接：https://kubernetes.io/blog/2019/04/24/hardware-accelerated-ssl/tls-termination-in-ingress-controllers-using-kubernetes-device-plugins-and-runtimeclass/
> 发布日期：2019-04-24

---

## 核心要点

- SSL/TLS 终止是 CPU 密集型操作，OpenSSL 的 **ENGINE** 机制（0.9.6 起）可以把加解密运算卸载到专用加密加速卡，把 CPU 周期让给其他任务、提升代理整体吞吐。
- 动态 ENGINE 让硬件相关代码做成独立可加载模块，应用无需改动代码就能在「有卡」与「没卡」两种机器上跑同一套镜像，差异由 ConfigMap 之类的配置管理。
- 需要的 Kubernetes 能力只有两个，**在 1.14 中都处于 beta**：device plugin framework（1.8 引入）负责把硬件资源注册给 kubelet 并按 Pod 分配，RuntimeClass 负责选运行时。
- 硬件隔离靠 **IOMMU**：加密卡所在的 IOMMU group 提供隔离资源；若 PCIe 设备支持 **SR-IOV**，还能进一步拆成多个 VF，各自独立成组。vfio-pci 驱动再用 *PCI passthrough* 把设备以字符设备形式暴露给用户态。
- 只把 VFIO 设备节点交给容器还不够，仍需 **Kata Containers** 作为 RuntimeClass：它的硬件虚拟化隔离层让 VFIO 设备能真正 passthrough 进容器，前提是 Kata 的内核里开了对应驱动。
- 参考实现用 Intel® QAT 卡 + HAproxy-ingress，容器里预置 QAT HAL 与 OpenSSL QAT Engine，ConfigMap 打开 `ssl-engine="qat"` 与 `ssl-mode-async=true`，并通过 `/sys/kernel/debug/*/fw_counters` 验证硬件确实在干活。

## 导读

这篇文章回答的是「如何让容器里的 Ingress 代理用上加密加速卡，同时不牺牲隔离性」。它的难点不在「挂载设备」，而在「挂载的设备必须是硬件隔离过的、并且要有能把它 passthrough 进容器的运行时」。作者据此把方案压缩成两个 Kubernetes 原语加一个运行时选择：device plugin 负责申请与分配，vfio-pci + IOMMU 负责隔离，Kata Containers 负责把隔离后的设备真正交给容器。后半篇给出一份完整的参考搭建清单——集群、宿主机、Ingress controller 三层各需要什么，以及如何用固件计数器验证加速真的生效。读完你能判断自己的场景是否值得做硬件卸载，也知道该从哪里下手。

---

## 摘要

Kubernetes Ingress 是把集群内服务连接到集群外部世界的一种方式。为了把流量正确地路由到服务后端，集群需要一个 Ingress controller。Ingress controller 负责根据 Ingress API 对象里的信息，为后端设置正确的目标地址。实际流量则经由一个代理服务器转发，该代理负责负载均衡和 SSL/TLS 终止等任务（下文中的 "SSL" 同时指 SSL 与 TLS）。由于涉及密码学运算，SSL 终止是一项 CPU 密集型操作。为了把部分 CPU 密集的工作从 CPU 上卸走，基于 OpenSSL 的代理服务器可以利用 OpenSSL Engine API 和专用加密硬件。这为其他任务腾出了 CPU 周期，并提升了代理服务器的整体吞吐。

本文会展示：利用近来出现的几个 Kubernetes 构建块——device plugin framework 与 RuntimeClass——让运行 Ingress controller 代理的容器用上硬件加速的密码学是多么容易。最后给出一个参考搭建方案，使用基于 HAproxy 的 Ingress controller，并以 Intel® QuickAssist Technology 加速卡来加速。

## 关于代理、OpenSSL Engine 与加密硬件

代理服务器在 Kubernetes Ingress controller 的职能中扮演着关键角色。它按照 Ingress 对象的路由把流量代理到后端。在高流量负载下，性能会变得至关重要，尤其是当代理涉及 SSL 加密这类 CPU 密集型操作时。

OpenSSL 项目提供了被广泛采用的、用于实现 SSL 协议的库。在 Kubernetes Ingress controller 常用的代理服务器中，Nginx 和 HAproxy 使用 OpenSSL。CNCF 毕业项目 Envoy 使用 BoringSSL，不过看起来[社区也有兴趣让它把 OpenSSL 作为替代方案](https://github.com/envoyproxy/envoy/pull/5161#issuecomment-446374130)。

> 💡 **译注**：这里区分 OpenSSL 与 BoringSSL 不是掉书袋，而是决定「能不能用现成的加速引擎模块」。主流硬件厂商的加速模块几乎都是按 OpenSSL 的 ENGINE API 实现的动态库；换到 BoringSSL，就得自己重写一层适配，这也是后文提到要把「基于 OpenSSL 的 TLS transport socket」作为扩展编进 Envoy 的原因。

OpenSSL 的 SSL 协议库依赖实现密码学函数的 libcrypto。很长一段时间以来（0.9.6 版本首次引入），OpenSSL 就提供了一个 [ENGINE 概念](https://github.com/openssl/openssl/blob/master/README.ENGINE)，允许把这些密码学操作卸载到专用的加密加速硬件上。之后，一种特殊的*动态* ENGINE 让硬件相关的部分可以实现在一个独立可加载模块中，该模块能够在 OpenSSL 代码库之外开发、并单独分发。从应用的角度看这也是理想的做法，因为应用不需要了解如何使用硬件的细节，而硬件相关的模块可以在硬件可用时被加载和使用。

如前所述，基于硬件的密码学由于在 SSL 操作中使用了硬件加速处理，能大幅提升云应用的性能，并且还能提供密钥生成、随机数生成等其他加密服务。云可以用动态 ENGINE 让硬件易于获取，已有多个可加载模块实现，例如 [CloudHSM](https://docs.aws.amazon.com/cloudhsm/latest/userguide/openssl-library.html)、[IBMCA](https://github.com/opencryptoki/openssl-ibmca) 或 [QAT Engine](https://github.com/intel/QAT_Engine/)。

对于云上部署，理想场景是让这些模块随容器负载一起分发。负载会被调度到一个能提供该模块所需底层硬件的节点上。另一方面，无论加密加速硬件是否存在，负载都应当以相同方式运行、且不需要修改代码。OpenSSL 动态 engine 正是为此而生。下面的图 1 以一个典型的 Ingress controller 容器为例，说明了这两种场景。标准容器与启用了加密硬件 engine 的容器之间的差异，集中在硬件适配库、engine 模块与若干配置项上。值得指出的是，这些配置变化并不必然要求另做一个容器版本，因为这些配置可以通过例如 ConfigMap 来管理。

{{< figure src="/images/posts/kubernetes/280-hardware-accelerated-ssl-tls-termination-in-ingress-controllers-using-kubernetes-device-plugins-and-runtimeclass/01-compare.svg" caption="同一套镜像的两个版本：右侧仅多出硬件适配库与 OpenSSL engine 模块，以及指向 qat 的配置项，业务代码不变。" >}}

## 硬件资源与隔离

要部署带硬件依赖的负载，Kubernetes 提供了出色的扩展与可配置机制。我们来细看 Kubernetes 的 [device plugin framework](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/)（1.14 中为 beta）和 [RuntimeClass](https://kubernetes.io/docs/concepts/containers/runtime-class/)（1.14 中为 beta），了解如何利用它们把加密硬件暴露给负载。

device plugin framework 最初在 Kubernetes 1.8 中引入，它为硬件厂商提供了一种向 kubelet 注册并分配节点硬件资源的方式。插件实现硬件相关的初始化逻辑与资源管理。Pod 可以在自己的 PodSpec 中请求硬件资源，这也保证了该 Pod 会被调度到能提供这些资源的节点上。

为容器分配设备资源并非简单的事。对于处理安全的应用，硬件级隔离至关重要。基于 PCIe 的加密加速设备功能可以借助 IO 硬件虚拟化，通过 I/O Memory Management Unit（IOMMU）来提供隔离：设备所属的 *IOMMU group* 为某个负载提供隔离后的资源（前提是这些加密卡不与其他设备共享 IOMMU group）。如果 PCIe 设备支持 Single-Root I/O Virtualization（SR-IOV）规范，隔离资源的数量还可以进一步增加。SR-IOV 允许把 PCIe 设备进一步拆分为*虚拟功能*（VF，virtual function），它们派生自*物理功能*（PF，physical function）设备，各自属于独立的 IOMMU group。要把这些被 IOMMU 隔离的设备功能暴露给用户空间和容器，宿主内核应当把它们绑定到特定的设备驱动。在 Linux 上，这个驱动是 vfio-pci，它让每个设备通过用户空间的一个字符设备变得可用。内核的 vfio-pci 驱动通过一种称为 *PCI passthrough* 的机制，为用户空间应用提供直通的、由 IOMMU 支撑的 PCIe 设备与功能访问。该接口可以被 Data Plane Development Kit（DPDK）等用户空间框架利用。此外，虚拟机（VM）的 hypervisor 可以把这些用户空间设备节点提供给 VM，并以 PCI 设备的形式暴露给 guest 内核。在 guest 内核支持的前提下，VM 就能接近原生性能地直接访问底层宿主机设备。

为了向 Kubernetes 通告这些设备资源，我们可以写一个简单的 Kubernetes device plugin：它执行初始化（即绑定），调用 kubelet 的 `Registration` gRPC 服务，并实现 kubelet 所调用的 DevicePlugin gRPC 服务——例如在创建 Pod 时 `Allocate` 资源。

## 设备分配与 Pod 部署

到这里你可能会问：容器拿着一个 VFIO 设备节点能做什么？答案要等我们先快速看一下 Kubernetes RuntimeClass。

Kubernetes RuntimeClass 的诞生，是为了对集群中可用的各种*运行时*提供更好的控制和可配置性（早先的一篇[博客文章](https://kubernetes.io/blog/2018/10/10/kubernetes-v1.12-introducing-runtimeclass/)详细讨论了它的需求、状态与路线图）。本质上，RuntimeClass 为集群用户提供了更好的工具，用来挑选并使用最适合某个 Pod 用例的运行时。

OCI 兼容的 [Kata Containers 运行时](https://katacontainers.io/)为负载提供了硬件虚拟化的隔离层。除了负载隔离之外，Kata Containers 的 VM 还有一个额外好处：由 device plugin `Allocate` 出来的 VFIO 设备可以作为硬件隔离设备 passthrough 进容器。唯一的要求是 Kata Containers 的内核里启用了针对所暴露设备的驱动。

要让容器负载用上硬件加速的密码学，真的就只需要这些。总结一下：

1. 集群需要在提供硬件的节点上运行一个 device plugin
2. device plugin 使用 VFIO 驱动把硬件暴露给用户空间
3. Pod 请求设备资源，并在 PodSpec 中指定 Kata Containers 作为 RuntimeClass
4. 容器里要有硬件适配库和 OpenSSL engine 模块

图 2 展示了前面描述的容器 A 的完整搭建。

{{< figure src="/images/posts/kubernetes/280-hardware-accelerated-ssl-tls-termination-in-ingress-controllers-using-kubernetes-device-plugins-and-runtimeclass/02-topology.svg" caption="调度侧由 device plugin 向 kubelet 注册 qat.intel.com 资源，运行侧由 Kata VM 把 vfio 设备 passthrough 进容器，OpenSSL 再通过 QAT engine 调用硬件。" >}}

## 参考搭建

最后我们描述构建图 2 中那套可用方案所需的组件与步骤：在 Ingress controller 中用 Intel® QuickAssist Technology（QAT）PCIe 设备实现硬件加速的 SSL 终止。需要说明的是，用例并不局限于 Ingress controller，任何基于 OpenSSL 的负载都可以被加速。

### 集群配置：

- Kubernetes 1.14（已启用 `RuntimeClass` 与 `DevicePlugin` 特性门控，两者在 1.14 中均为 `true`）
- 已就绪的 RuntimeClass 运行时，并配置好 Kata Containers

### 宿主机配置：

- Intel® QAT 驱动发布包，且已为宿主内核与 Kata Containers 内核都安装好内核驱动（或以可加载模块形式放在 rootfs 上）
- 已部署 [QAT device plugin](https://github.com/intel/intel-device-plugins-for-kubernetes/tree/master/cmd/qat_plugin) DaemonSet

### Ingress controller 配置与部署：

- 使用改造过的容器运行 [HAproxy-ingress](https://github.com/jcmoraisjr/haproxy-ingress) ingress controller，容器内包含
  - QAT 硬件抽象层（HAL）用户空间库（属于 Intel® QAT 软件发布包的一部分），以及
  - 编译好的 [OpenSSL QAT Engine](https://github.com/intel/QAT_Engine/)
- Haproxy-ingress 的 ConfigMap 用于开启 QAT engine
  - `ssl-engine=”qat”`
  - `ssl-mode-async=true`
- Haproxy-ingress 部署的 `.yaml` 需要
  - 请求 `qat.intel.com: n` 资源
  - 请求 `runtimeClassName: kata-containers`（名称取值取决于集群配置）
- （为每个请求到的设备资源准备 QAT 设备配置文件，并在容器内使配置好的 OpenSSL engine 可用）

这些构建块就绪后，就可以按照 [TLS 终止示例](https://github.com/jcmoraisjr/haproxy-ingress/tree/master/examples/tls-termination)的步骤来测试硬件加速的 SSL/TLS。要验证硬件确实被使用，可以查看宿主机上的 `/sys/kernel/debug/*/fw_counters` 文件，它们会被 Intel® QAT 固件更新。

之所以选用 Haproxy-ingress 和 HAproxy，是因为 HAproxy 可以通过 `ssl-engine <name> [algo ALGOs]` 配置项直接指定使用 OpenSSL engine，而无需修改全局 openssl 配置文件。此外，HAproxy 可以通过异步调用（配合 `ssl-mode-async`）卸载已配置的算法，进一步提升性能。

## 行动号召

本文展示了如何用 Kubernetes Device Plugin 与 RuntimeClass，为 Pod 中的应用提供隔离的硬件访问，从而把密码学运算卸载到硬件加速器。硬件加速器可以用来加速密码学运算，同时为其他任务节省 CPU 周期。我们以已经支持 OpenSSL 异步密码学卸载的 HAproxy 演示了这套搭建。

我们团队接下来的工作是把同样的方案复制到 Envoy 上（使用一个作为扩展编译的、基于 OpenSSL 的 TLS transport socket）。此外，我们正在努力增强 Envoy，使其能够[把 BoringSSL 的异步私钥运算卸载](https://github.com/envoyproxy/envoy/issues/6248)到加密加速硬件。欢迎任何评审反馈或帮助！

把密码学处理卸载到专用加速器后，你的加密应用能为其他任务省下多少 CPU 周期？

---

## 总结

- **两个 beta 特性凑成一条完整通路**：`DevicePlugin` 解决「让调度器知道有这块卡」，`RuntimeClass` 解决「让容器真的拿到这块卡」。少任何一个，方案都走不通——这也是 1.14 之前难以落地硬件卸载的直接原因。
- **隔离性靠内核不靠配置**：vfio-pci + IOMMU group 提供的是硬件级 DMA 隔离，而不是 Namespace 那种逻辑隔离。对处在安全边界上的 TLS 代理，这个区别是必须的；代价是被占用设备的 IOMMU group 无法与其他设备共享。
- **SR-IOV 决定密度**：单卡单 VF 意味着一台机器只能服务一个 Pod；支持 SR-IOV 的卡可以拆成多个 VF，每个 VF 独占一个 IOMMU group，才能让多个代理实例共享一张卡。
- 容易踩的坑：一是**驱动要装在两个内核里**——宿主内核用于绑定 vfio-pci，Kata 的 guest 内核还需要设备本身的驱动，两者都要；二是**异步模式必须显式打开**（`ssl-mode-async=true`），否则即使 engine 被加载，也只是同步调用硬件，省不下多少延迟。
- 验证别只看日志：`/sys/kernel/debug/*/fw_counters` 是固件侧的计数器，它增长才说明运算真的落在了卡上。
- 一句话：这篇的正确读法是「一个资源申请问题 + 一个运行时选择问题」，而不是「一个设备挂载技巧」。
