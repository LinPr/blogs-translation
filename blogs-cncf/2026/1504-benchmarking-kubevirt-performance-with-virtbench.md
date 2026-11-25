# 用 virtbench 测 KubeVirt 性能：把「VM 就绪」量到 TCP 可达为止

> 原文标题：Benchmarking KubeVirt performance with virtbench
> 原文链接：https://www.cncf.io/blog/2026/06/08/benchmarking-kubevirt-performance-with-virtbench/
> 发布日期：2026-06-08
> 原文作者：Bob Glithero（Portworx by Everpure 高级技术产品营销经理）

---

## 核心要点

- 把计时截到 `pod/Running` 会系统性低估 VM 的就绪时间——在常见部署里误差可达**数分钟**；virtbench 只在 guest 网络栈完成 TCP 握手后才关闭计时器。
- 内置 6 个现成场景：DataSource 克隆、单节点启动风暴、多节点启动风暴、Live Migration、Chaos、故障恢复，直接压 CSI 供给器与 etcd 写入吞吐的饱和拐点。
- 端到端时间被拆成 `clone_duration` / `running_time` / `ping_time` 三段，用来判断性能回归发生在存储层、容器运行时还是 guest OS 初始化。
- 与 kube-burner 测控制面扰动、fio/iperf 测裸设备微基准不同，virtbench 测的是**数据路径与组件交互**，例如迁移**期间**的网络表现、启动风暴**期间**的克隆速度。
- 结果自动渲染成多图 HTML 仪表盘，设计目标是嵌进 staging CI，在存储阵列升级、CNI 更换、Kubernetes 版本升级前后做回归拦截。
- 开源在 `portworx/kubevirt-benchmark`；后续版本还会把 fio 塞进 guest OS 内部做 I/O 基准。

## 导读

把虚拟机机群从传统 hypervisor 搬到 KubeVirt 的团队很快会发现一件事：现成的 Kubernetes 可观测工具是围绕容器工作负载设计的，答不上 VM 运维真正关心的问题。KubeVirt 确实把 VM 当 Pod 调度，但 Kubernetes 调度延迟、CSI 供给器吞吐、SDN overlay 开销这三者会以 `kubectl` 指标和 Pod 级监控看不见的方式相互作用。Portworx 为此做了 virtbench——一个开源 CLI 框架，用「TCP 可达」而不是「Pod Running」来定义就绪，并内置启动风暴、在线迁移、混沌、故障恢复六类场景。这篇是它的设计说明与使用入口。

---

从传统 hypervisor 把虚拟机机群迁移到 KubeVirt 的组织，常会发现一个落差：很多 Kubernetes 可观测工具最初是围绕容器工作负载设计的，而不是围绕以 VM 为中心的运维指标。KubeVirt 确实把 VM 当作 Pod 来调度，但决定性能的变量完全是另一套——Kubernetes 调度器延迟、CSI provisioner 吞吐、SDN overlay 开销，三者的相互作用方式，标准 `kubectl` 指标和 Pod 级监控都呈现不出来。

平台工程团队需要的是可量化、可复现的答案，而这些问题恰恰是容器基准测试忽略的：

- **Time-to-Ready（就绪耗时）：** 从发起 API 调用到确认 guest OS 网络可访问的实际墙钟时间——不是 `pod/Running`。
- **Burst Capacity（突发容量）：** 并发创建 VM 请求（启动风暴）下控制平面与存储子系统的行为。
- **Live Migration Stun Time（迁移停顿时间）：** VMI 在线迁移过程中，经过 overlay 网络时精确到网络层面的服务中断窗口。

为了把这些运行特征测出来，我们开发了 [KubeVirt Performance Benchmarking Toolkit（virtbench）](https://github.com/portworx/kubevirt-benchmark)——一个开源 CLI 框架，用于在启用了 KubeVirt 的集群上执行可复现的压力测试，包括 OpenShift 上的 KubeVirt，以及使用兼容 CSI 存储的其他环境。

### 面向 VM 类工作负载的基准测试考量

即使 VM 类工作负载已经劣化，标准 Kubernetes 可观测工具仍可能返回健康状态。原因有三处架构层面的错配：

**Pod 就绪 ≠ VM 就绪。** 只要容器进程启动，Kubernetes 的 `Ready` 条件就被满足——通常只要毫秒级。而 KubeVirt 的 VMI 要等到 guest 内核完成引导、用户态服务初始化完毕、guest agent 上报心跳之后，才算运维意义上就绪。把时钟停在 `pod/Running` 的基准测试，在典型部署里会把真实的就绪时间少算好几分钟。virtbench 用一个集群内的 `ssh-test-pod` 持续探测 VMI 的 guest 网络栈，只有确认 SSH 可达，这次测量才算完成。

下图是按正文描述重绘的测量链路：

{{< figure src="/images/posts/cncf/1504-benchmarking-kubevirt-performance-with-virtbench/01-measure-pipeline.svg"
    caption="virtbench 的就绪度测量链路：CLI 在客户端编排，经 API server 生成 DataVolume/PVC，由 CSI 完成克隆与块设备绑定，最后探针压到 VMI 的 guest 网络上；计时器只在 TCP 握手成功后才关闭。" >}}

**多盘 VM 下的 CSI provisioner 负载。** 生产 VM 常常每个实例需要多个 PVC——一个启动卷、一个 swap 卷，外加一个或多个高 IOPS 数据卷。以容器为中心的基准测试，不会去压 CSI 驱动同时为单个 VMI 供给并热挂载多块块设备的能力。virtbench 模拟这类配置，在负载下跑完整个 `DataVolume → PVC → 块设备` 的挂载流水线。

**Overlay 网络在线迁移 vs. vMotion。** vMotion 通过专用高带宽 TCP 通道传输运行中的内存状态。KubeVirt 的在线迁移则把同样的内存传输隧道化到集群的 SDN overlay（例如 OVN-Kubernetes）里，这既引入额外延迟，也会与业务流量争抢带宽。virtbench 测量 stun time——即 VMI 网络接口不可用的那个窗口——覆盖串行与并行迁移两种场景。

下图对比了两种「就绪」的含义为何不能互换：

{{< figure src="/images/posts/cncf/1504-benchmarking-kubevirt-performance-with-virtbench/02-readiness-compare.svg"
    caption="同一个时刻的两个不同问题：容器 Ready 只说明进程已启动，VMI Ready 要求 guest 内核引导、用户态服务初始化和 guest agent 心跳全部完成，两者差值正是基准测试必须计入的部分。" >}}

### virtbench 如何测量 VM 就绪度

virtbench 采用「客户端编排 + 集群内辅助 Pod」的模型。测量流水线如下：

1. **API 触发：** `virtbench` 向 Kubernetes API server 提交 `VirtualMachine` 对象，由 API server 经 CSI 驱动创建关联的 `DataVolume` 与 `PVC` 资源。
2. **状态机跟踪：** CLI 轮询 VMI 状态，跟踪完整的迁移链：`Pending → Scheduled → Bound → Running`。
3. **Guest 网络探测：** 部署在集群内的 `ssh-test-pod` 向每个 VMI 分配到的 IP 地址持续发起 TCP 探测。
4. **测量完成：** 只有 TCP 握手成功，计时器才关闭——这确认了 guest 网络栈已完全可用。

结果以结构化的 **JSON 和 CSV** 输出，再渲染成**交互式 HTML 仪表盘**用于分析。工具内部驱动四个基准引擎——`DataSource Clone`、`Migration`、`Capacity` 和 `Failure Recovery`——每个都作为独立模块实现，直接对接 KubeVirt 与存储 API。

*图 1：virtbench 架构（原文配图未随正文保留）*

### virtbench 内置的基准场景

virtbench 自带六个现成测试场景：

| **场景** | **测什么** |
| --- | --- |
| **DataSource VM Provisioning** | 存储克隆效率与卷创建耗时 |
| **Single Node Boot Storm** | 单节点在同时开机多台 VM 时的容量表现 |
| **Multi-Node Boot Storm** | 集群范围的启动性能；模拟故障后的恢复过程 |
| **Live Migration** | VM 迁移的 stun time；支持串行与并行运行 |
| **Chaos Benchmark** | 并发混沌操作（创建、扩缩容、克隆、重启、快照） |
| **Failure and Recovery** | 通过 Fence Agents Remediation 验证 HA；测量恢复耗时 |

### 把性能瓶颈可视化

结果会自动渲染成一个多图表的 HTML 仪表盘。

*图 2：性能仪表盘（原文配图未随正文保留）*

每张图对应一个独立的测量阶段：

- **Creation Duration（蓝色）：** 串行负载下逐台 VM 的供给延迟——用来建立你的存储与调度器基线。
- **Boot Storm（绿色）：** N 个并发请求下的供给延迟——用来暴露 CSI 驱动或 etcd 写入吞吐的饱和拐点。
- **Live Migration（橙色）：** 节点疏散序列中每台 VMI 的迁移耗时与 stun time——用来给维护窗口的 SLA 定上界。

一张 **Creation Summary** 表把端到端时间拆成三个子阶段：`clone_duration`（CSI 拷贝时间）、`running_time`（kubelet 启动容器）、`ping_time`（guest 网络探测）。这个拆分能隔离出回归到底源自存储层、容器运行时，还是 guest OS 的初始化序列。

### 与其他基准测试思路的对比

| **工具** | **关注点** | **virtbench 的不同之处** |
| --- | --- | --- |
| **kube-burner** | API / 控制平面扰动（etcd、调度器） | 测的是*数据路径*：克隆速度、OS 引导耗时、网络可达性 |
| **fio / iperf 封装** | 裸磁盘 / 网络微基准 | 测的是组件*交互*（例如在线迁移*期间*的网络性能；启动风暴*期间*的克隆速度） |
| **KubeVirt E2E 测试** | 二值化的通过 / 失败 | 定量回答：「这次操作花了多久？」从而在生产之前暴露性能问题 |

**注：** 未来版本会加入 VM 内的 fio 工具，用于从 guest OS 内部做 I/O 基准。

### 跑第一个 virtbench 测试

virtbench 的设计目标是融入 staging CI 流水线。这意味着你可以在基础设施变更（存储阵列升级、CNI 更换、Kubernetes 版本升级）前后各跑一次，在性能回归进入生产之前就把它拦下来。

基准数据往往高度依赖具体环境，因此共享的方法论和可复现的测试方式，对更广泛的 KubeVirt 社区尤其有价值。

> 💡 **译注**：为什么必须用「TCP 可达」而不是「Pod Running」当终点？因为这两者之间夹着的正是 VM 特有的成本：BIOS/固件初始化、内核引导、systemd 拉起整套用户态服务、cloud-init 注入配置。容器镜像再大也只是解压与 exec，而 VM 是「在容器里再跑一个操作系统」。把这段排除在计时之外，得到的就不是 VM 的就绪时间，而是「hypervisor 分配内存的时间」；用它做容量规划，必然低估启动风暴的排空时长。

### 参与贡献与路线图

项目已开源，欢迎社区反馈与贡献：**[github.com/portworx/kubevirt-benchmark](https://github.com/portworx/kubevirt-benchmark)**。

由于基础设施的性能特征在不同存储平台、CNI 和硬件配置之间差异极大，社区的反馈与基准贡献尤其宝贵。项目欢迎可复现的测试用例、平台横向对比，以及来自生产环境 KubeVirt 运维者的新基准模块。

---

## 总结

- **测量口径先对齐，再谈数字。** virtbench 最重要的一处设计不是那些场景，而是把「就绪」的终点从 `pod/Running` 挪到 TCP 握手成功。同一个集群，两种口径可以差出数分钟。
- **三段拆解比一个总数有用。** `clone_duration` / `running_time` / `ping_time` 分别对着存储、运行时、guest OS 三层归因，这是把「慢」变成「哪里慢」的最小可行手段。
- **它是互补项，不是替代项。** kube-burner 压控制面、fio 压裸设备、E2E 判通过与否，virtbench 补的是「数据路径 + 组件交互」这块空白。
- **最有价值的用法是回归对比。** 在存储升级、CNI 更换、版本升级前后各跑一次，比追单次绝对值更可靠——毕竟不同存储平台与硬件配置之间的绝对值本来就不可比。
- **边界仍在。** 目前 I/O 基准只能在 VM 外做，guest 内部视角要等后续版本内置 fio。
