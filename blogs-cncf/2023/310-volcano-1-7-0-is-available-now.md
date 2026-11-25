# Volcano 1.7.0 现已发布

> 原文标题：Volcano 1.7.0 is available now
> 原文链接：https://www.cncf.io/blog/2023/02/13/volcano-1-7-0-is-available-now/
> 发布日期：2023-02-13

---

## 核心要点

- Volcano 1.7.0 带来五项主要更新：PyTorch Job 插件增强、Ray on Volcano、面向通用 Kubernetes 服务的调度增强、多架构镜像、队列状态信息优化。
- PyTorch 插件现在自动注入容器端口与 `MASTER_ADDR`、`MASTER_PORT`、`WORLD_SIZE`、`RANK` 环境变量，用户不再手工配置分布式训练的通信参数。
- 从 1.7 起 Volcano 与 Kubernetes 默认调度器完全兼容，可以在同一个集群里用 Volcano 统一调度批处理任务与长运行服务，并支持 NodeVolumeLimits、VolumeZone、PodTopologySpread、SelectorSpread 等插件。
- 支持通过交叉编译产出 amd64 与 arm64 的多架构镜像，安装时按宿主机架构自动选择。
- 队列状态现在实时统计已分配资源，让用户能看清 **Capability** 硬上限之下还剩多少空闲资源，避免因看不清楚而超额提交导致作业挂起、误触发 autoscaler 扩容。
- 该版本支持 Kubernetes 1.25，由 29 位贡献者的数百次提交共同完成；项目官方称已有超过 26,000 名开发者参与、2,800 Stars。

## 导读

Volcano 是面向批处理与高性能计算场景的 Kubernetes 调度器，1.7.0 这个版本的主线很清楚：把「AI/大数据工作负载」与「通用长运行服务」放进同一个调度器管理。前者靠 PyTorch 插件与 Ray 集成降低分布式训练的接入成本，后者靠与默认调度器完全兼容来实现——这是很多团队此前不得不在一个集群里维护两套调度逻辑的根本原因。此外，多架构镜像与队列状态可见性属于运维体感优化，但队列那一项直接关系到云账单。下面按官方的五项特性逐条展开。

---

Volcano 1.7.0 现已可用，包含以下新特性：增强的 PyTorch Job 插件、Ray on Volcano、面向通用 Kubernetes 服务的调度增强、Volcano 多架构镜像，以及优化的队列状态信息。

Volcano 是业界首个云原生批处理计算项目。它于 2019 年 6 月在上海 KubeCon 上开源，2020 年 4 月成为 CNCF 官方项目，2022 年 4 月晋升为 CNCF 孵化项目。截至目前，已有超过 490 名全球开发者向该项目提交代码。社区在开发者、合作伙伴和用户中的受欢迎程度持续上升。

## 主要特性

### 1. 增强的 PyTorch Job 插件

作为最流行的 AI 框架之一，PyTorch 已广泛应用于计算机视觉、自然语言处理等深度学习领域。越来越多的用户转向 Kubernetes，以容器的形式运行 PyTorch，从而获得更高的资源利用率和并行处理效率。

Volcano 1.7 增强了 PyTorch Job 插件，把你从手工配置容器端口以及 `MASTER_ADDR`、`MASTER_PORT`、`WORLD_SIZE`、`RANK` 环境变量的工作中解放出来。

其他被增强的插件还包括 TensorFlow、MPI 和 PyTorch Job 的插件。它们的设计目标是让你能轻松地在想要的训练框架上运行计算作业。

Volcano 还提供了可扩展的开发框架，方便你按需定制 Job 插件。

设计文档：[Pytorch-plugin](https://github.com/volcano-sh/volcano/blob/master/docs/design/distributed-framework-plugins.md#pytorch-plugin)

用户指南：[Pytorch-plugin-user-guide](https://github.com/volcano-sh/volcano/blob/master/docs/user-guide/how_to_use_pytorch_plugin.md#pytorch-plugin-user-guide)

Issue：[#2292](https://github.com/volcano-sh/volcano/issues/2292)

> 💡 **译注**：这几个环境变量是 PyTorch 分布式训练（`torch.distributed`）的约定：`MASTER_ADDR`/`MASTER_PORT` 告诉所有 worker 该连哪个进程做 rendezvous（会合），`WORLD_SIZE` 是总进程数，`RANK` 是当前进程的全局序号。手工维护它们之所以痛苦，是因为这些值依赖「整个 Job 有哪几个 Pod、谁是 0 号」这类集群级信息——而调度器恰好掌握全部信息。由插件注入，本质上就是把「分布式训练需要集群拓扑」这件事交还给调度器，用户只需声明资源需求。

### 2. Ray on Volcano

Ray 是一个用于扩展 AI 与 Python 应用的统一框架。它可运行在任何机器、集群、云和 Kubernetes 集群上。其社区与生态正在稳步成长。

随着机器学习工作负载承载计算作业的密度前所未有地提高，单节点环境已无法为训练任务提供足够资源。这正是 Ray 的用武之地：它无缝协调整个集群（而不是单个节点）的资源来运行同一套代码。Ray 面向通用场景和任意类型的工作负载而设计。

对于运行多种类型 Job 的用户，Volcano 与 Ray 合作提供高性能的批处理调度。Ray on Volcano 已在 [KubeRay 0.4](https://github.com/ray-project/kuberay/releases/tag/v0.4.0) 中发布。

用户指南：[KubeRay-integration-with-Volcano](https://ray-project.github.io/kuberay/guidance/volcano-integration/#kuberay-integration-with-volcano)

Issue：[#2429](https://github.com/volcano-sh/volcano/issues/2429) 和 [#213](https://github.com/ray-project/kuberay/issues/213)

### 3. 增强对通用 Kubernetes 服务的调度能力

不同调度器各有其适用场景下的优势。例如在批处理计算中，Volcano 提供更多调度策略与能力；在通用调度中，Kubernetes 默认调度器更为均衡。然而用户经常在同一个集群里运行多种类型的任务。当批处理任务与通用任务同时存在时，调度就成了一大挑战。

从 1.7 版本开始，Volcano 与 Kubernetes 默认调度器完全兼容，可以调度和管理长运行服务。现在你可以用 Volcano 统一调度批处理计算与通用工作负载。

增强点：

- 为 Volcano scheduler 与 webhook 支持多种类型的调度器。
- 支持 NodeVolumeLimits 插件。
- 支持 VolumeZone 插件。
- 支持 PodTopologySpread 插件。
- 支持 SelectorSpread 插件。

Volcano 1.7 同时支持 Kubernetes 1.25。

Issue：[#2394](https://github.com/volcano-sh/volcano/issues/2394) 和 [#2510](https://github.com/volcano-sh/volcano/issues/2510)

### 4. 多架构镜像

现在你可以通过交叉编译，几次点击就编译出多架构的 Volcano 镜像。例如，你可以在 amd64 宿主机上编译 amd64 与 arm64 两种架构的基础镜像，并把它们推送到镜像仓库。在安装部署时，系统会根据宿主机架构自动为你选择合适的镜像，比以往更友好。

用户指南：[building-docker-images](https://github.com/volcano-sh/volcano/blob/master/docs/development/development.md#building-docker-images)

Issue：[#2435](https://github.com/volcano-sh/volcano/pull/2435)

### 5. 优化的队列状态信息

Volcano 现在能实时把已分配资源的统计写入队列状态信息，这让动态资源调整更容易，也让集群资源得到更好的利用。

Volcano 通过队列来分配和管理集群资源。**Capability** 字段限制每个队列可用的资源量，是一道硬上限。

以前，用户无法清楚看到队列中已分配的资源，以及在 **Capability** 定义的额度之内还有多少空闲资源。在资源不足的情况下创建大量工作负载，可能导致作业挂起，并意外触发 autoscaler 的集群扩容，推高云资源成本。现在有了更详细的状态信息，你可以更高效地管理集群资源并避免多余的支出。

Issue：[#2571](https://github.com/volcano-sh/volcano/issues/2571)

> 💡 **译注**：这类「看不见的空闲额度」问题在配额系统里非常普遍。队列的 Capability 是硬上限，但真正决定作业能否立刻跑起来的是「上限减去已分配」的剩余量——如果这个数字只在调度器内部可见，用户就只能靠试错（提交了才知道排队）来判断，而多出来的待调度 Pod 又会误导 cluster autoscaler 去扩容。把剩余量暴露成状态字段，等于把「该不该再提交」的决策依据交回给用户，顺带掐掉了一条成本泄漏路径。

## 贡献者

Volcano 1.7.0 由 29 位贡献者的数百次代码提交共同促成。感谢你们的贡献。

GitHub 上的贡献者：

@[xiaoxubeii](https://github.com/xiaoxubeii)、@[jsolbrig](https://github.com/jsolbrig)、@[Yikun](https://github.com/Yikun)、@[tgaddair](https://github.com/tgaddair)、@[william-wang](https://github.com/william-wang)、@[elinx](https://github.com/elinx)、@[Abirdcfly](https://github.com/Abirdcfly)、@[xiaoanyunfei](https://github.com/xiaoanyunfei)、@[qiankunli](https://github.com/qiankunli)、@[wpeng102](https://github.com/wpeng102)、@[waiterQ](https://github.com/waiterQ)、@[hwdef](https://github.com/hwdef)、@[WingkaiHo](https://github.com/WingkaiHo)、@[Monokaix](https://github.com/Monokaix)、@[kerthcet](https://github.com/kerthcet)、@[WulixuanS](https://github.com/WulixuanS)、@[autumn0207](https://github.com/autumn0207)、@[jinzhejz](https://github.com/jinzhejz)、@[lucming](https://github.com/lucming)、@[jimoosciuc](https://github.com/jimoosciuc)、@[LY-today](https://github.com/LY-today)、@[dontan001](https://github.com/dontan001)、@[wangyang0616](https://github.com/wangyang0616)、@[Akiqqqqqqq](https://github.com/Akiqqqqqqq)、@[zhoumingcheng](https://github.com/zhoumingcheng)、@[jiangkaihua](https://github.com/jiangkaihua)、@[Thor-wl](https://github.com/Thor-wl)、@[ccchenjiahuan](https://github.com/ccchenjiahuan)、@[zhifanggao](https://github.com/zhifanggao)

## 相关链接

Release note：[v1.7.0](https://github.com/volcano-sh/volcano/releases/tag/v1.7.0)

分支：[release-1.7](https://github.com/volcano-sh/volcano/tree/release-1.7)

## 关于 Volcano

Volcano 面向 AI、大数据、基因测序和渲染等高性能计算应用而设计，并支持主流的通用计算框架。超过 **26,000** 名全球开发者加入我们，其中内部开发者来自**华为、AWS、百度、腾讯、京东和小红书**等公司。项目目前有 **2,800 Stars** 和 **670 Forks**。Volcano 已被证明在大规模数据计算与分析场景（如 AI、大数据和基因测序）中可行。支持的框架包括 Spark、Flink、TensorFlow、PyTorch、Argo、MindSpore、Paddlepaddle、Kubeflow、MPI、Horovod、MXNet、KubeGene 和 Ray。随着更多开发者和用例的加入，生态正在蓬勃发展。

更多关于 Volcano 的信息：

**GitHub：** <https://github.com/volcano-sh/volcano>

**Volcano 官网：** <https://volcano.sh/en>

**周会：** <https://zoom.us/j/91804791393>

---

## 总结

- **1.7.0 的主线是「一个调度器管全部」**：与 Kubernetes 默认调度器完全兼容之后，批处理作业和长运行服务不必再分属两个调度器，这是同集群混跑场景下最实际的收益。
- **AI 框架接入成本被显著拉低**：PyTorch 插件的核心价值不是「少配几个环境变量」，而是把分布式训练所需的集群拓扑信息交给调度器自动注入；Ray on Volcano 则让 Ray 集群也能复用 Volcano 的批处理调度能力。
- **队列状态可见性直接影响账单**：Capability 是硬上限，但用户真正需要知道的是剩余额度。看不见剩余量 → 超额提交 → 作业挂起 + autoscaler 误扩容，这是一条完整的成本泄漏链路。
- **多架构镜像是为异构集群准备的**：交叉编译产出 amd64/arm64 镜像，安装时按宿主机架构自动选择，使 ARM 节点与 x86 节点可以混布同一套部署编排。
- **版本基线要留意**：1.7 支持 Kubernetes 1.25；升级前先确认目标集群版本在支持范围内，再评估默认调度器兼容性对既有调度策略的影响。
