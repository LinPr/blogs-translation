# Volcano v1.11 发布：云原生批处理调度进入 AI 与大数据的新阶段

> 原文标题：Volcano v1.11 Released! A New Era of Cloud-Native Scheduling for AI and Big Data
> 原文链接：https://www.cncf.io/blog/2025/03/05/volcano-v1-11-released-a-new-era-of-cloud-native-scheduling-for-ai-and-big-data/
> 发布日期：2025-03-05

---

## 核心要点

- Volcano 已有 **800+ 贡献者**、来自 **30+ 国家**、数万次提交，在 **60+ 企业**的生产环境中落地。
- v1.11 的两个主推特性是**网络拓扑感知调度**与**多集群 AI 作业调度**，直指大模型训练/推理的性能与分发问题。
- 面向 AI 场景还带 NPU 调度与虚拟化、GPU 动态分区（MIG / MPS）、DRA、checkpoint 与故障恢复优化。
- 大数据场景新增**弹性分层队列**；微服务场景新增**在线/离线混部 + 动态资源超卖**与**负载感知的调度与驱逐**。
- v1.11.0 共 **39 位社区成员**贡献代码。

## 导读

Volcano 是 Kubernetes 上的批处理调度器，解决的是「原生调度器按 Pod 逐个调度、不关心作业整体」这个问题——在 AI 训练、大数据、HPC 这类作业型负载里，部分 Pod 起来而其余等待，比全部等待更糟。这次 v1.11 的方向很明确：一面往 AI 场景纵深走（拓扑感知、NPU、GPU 分区、多集群），一面往通用能力补齐（分层队列、混部超卖、负载感知驱逐）。这篇文章本身是发布公告，功能只点名不展开，真正的实现细节在 volcano.sh 的发布博客里。

---

作为云原生批处理计算的事实标准，Volcano 已被广泛应用于 AI、大数据与高性能计算（HPC）等多种场景。凭借来自 30 多个国家的 800 多位贡献者和数万次代码提交，Volcano 已在全球 60 多家企业的生产环境中部署。它为业界提供了云原生批处理计算方面的优秀实践标准与方案。

随着用户场景日益复杂，尤其在 LLM 相关场景中，训练与推理负载对性能、GPU 资源利用率和可用性的要求显著提高。这推动 Volcano 持续扩展能力、回应核心用户需求。在 28 个版本的迭代过程中，Volcano 针对批处理计算场景引入了一系列增强与优化，帮助用户把负载无缝迁移到云原生平台。这些改进解决了大量痛点，为平台赢得了广泛好评，也培育出一个拥有 30 多位 approver 与 reviewer 的活跃社区，形成共赢生态。

Volcano 的新版本将成为 2025 年的一个新里程碑，社区将引入一系列重要特性，继续深耕 CNAI（Cloud Native AI）与大数据等领域，关键特性包括：

**AI 场景：**

- **网络拓扑感知调度**：降低训练任务之间的网络通信开销，优化大模型训练的性能。
- **NPU 调度与虚拟化**：提升 NPU 资源利用率。
- **GPU 动态分区**：引入 MIG 与 MPS 动态分区，提高 GPU 资源利用率。
- **面向多集群 AI 作业调度的 Volcano Global**：支持多集群 AI 作业的部署与分发。
- **Checkpoint 与故障恢复优化**：支持更细粒度的作业重启策略。
- **动态资源分配（DRA）**：支持对异构资源进行灵活高效的管理。

**大数据场景：**

- **弹性分层队列**：助力大数据负载平滑迁移到云原生平台。

**微服务场景：**

- **在线与离线负载混部 + 动态资源超卖**：提升资源利用率，同时保证在线负载的 QoS。
- **负载感知的调度与驱逐**：提供资源碎片整理与负载均衡能力。

**正式发布的** [**Volcano v1.11**](https://github.com/volcano-sh/volcano/releases/tag/v1.11.0) 翻开了云原生批处理计算的新篇章。本次更新聚焦 AI 与大数据的核心需求，引入**网络拓扑感知调度**与**多集群 AI 作业调度**，显著提升 AI 训练与推理任务的性能。此外，**在线与离线负载混部 + 动态资源超卖**以及**负载感知的驱逐**进一步优化了资源利用率，保障在线服务的高可用。**弹性分层队列**的引入为大数据场景提供了更灵活的调度策略。

> 💡 **译注**：为什么「网络拓扑感知」对 AI 训练特别关键？因为大模型训练是**AllReduce 式的同步通信**：一次迭代里每个 worker 都要和其他 worker 交换梯度。如果调度器把同一个作业的 Pod 随机撒到跨 spine 交换机、甚至跨可用区的机器上，通信就会从「机架内几百 GB/s 的 NVLink/RDMA」退化到「跨交换机甚至跨区的带宽瓶颈」，整个作业被最慢的那条链路拖住——GPU 明明占着，利用率却上不去。所以调度器必须知道「哪台机器挂在哪个 leaf 交换机下」，把通信密集的 Pod 尽量收拢到同一拓扑域内。这也是它和「普通负载均衡」的根本区别：这里要的不是分散，而是聚拢。

{{< figure src="/images/posts/cncf/1139-volcano-v1-11-released-a-new-era-of-cloud-native-scheduling-for-ai-and-big-data/01-topology-aware.svg" caption="同一个训练作业的两种调度结果：拓扑感知把 Pod 收拢到同一交换机域，通信留在机架内的 RDMA/NVLink；散列调度则把 Pod 撒到跨 spine 的机器上，梯度交换退化到最慢的那条链路。" >}}

## 深入关键特性

访问 <https://volcano.sh/en/blog/volcano-1.11.0-release/> 深入了解 Volcano v1.11 的关键特性。

**立即体验 Volcano v1.11.0，迈入高效计算的新阶段！**

**Volcano v1.11.0 发布页：** <https://github.com/volcano-sh/volcano/releases/tag/v1.11.0>

## 致谢

Volcano v1.11.0 包含 39 位社区成员的贡献。特别感谢所有贡献者：

|  |  |  |
| --- | --- | --- |
| @QingyaFan | @JesseStutler | @bogo-y |
| @bibibox | @zedongh | @archlitchi |
| @dongjiang1989 | @william-wang | @fengruotj |
| @SataQiu | @lowang-bh | @Rui-Gan |
| @xovoxy | @wangyang0616 | @PigNatovsky |
| @Yanping-io | @lishangyuzi | @hwdef |
| @bood | @kerthcet | @WY-Dev0 |
| @raravena80 | @SherlockShemol | @zhifanggao |
| @conghuhu | @MondayCha | @vie-serendipity |
| @Prepmachine4 | @Monokaix | @lengrongfu |
| @jasondrogba | @sceneryback | @TymonLee |
| @liuyuanchun11 | @Vacant2333 | @matbme |
| @lekaf974 | @kursataktas | @lut777 |

---

## 总结

- **v1.11 的重心是 AI 场景**：网络拓扑感知调度解决通信开销，多集群调度解决作业分发，两者都直接对应大模型训练的瓶颈。
- **资源利用率的三个抓手**：NPU 虚拟化、GPU 动态分区（MIG 按硬件切、MPS 按时间片切）、在线离线混部超卖，分别对应不同粒度。
- **大数据与微服务场景补齐了通用能力**：弹性分层队列服务批处理迁移，负载感知驱逐负责碎片整理。
- **故障恢复细粒度化**：checkpoint + 更细的重启策略，意味着长跑训练作业不必整体重来。
- 这篇文章只是功能点名，具体配置与行为变化要看 [v1.11.0 release note](https://github.com/volcano-sh/volcano/releases/tag/v1.11.0) 与 volcano.sh 的实现说明。
