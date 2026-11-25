# 在 Kubernetes 上搭建一座 AI factory

> 原文标题：Building an AI factory on Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/08/27/building-an-ai-factory-on-kubernetes/
> 发布日期：2026-08-27
> 原文作者：Hrittik Roy（CNCF Ambassador、vCluster 平台布道师）

---

## 核心要点

- AI factory 的瓶颈不是模型服务，而是**利用率**：传统 device plugin 模型下 `nvidia.com/gpu: 1` 会把整张卡独占，即使只用了 10%。
- Kubernetes 1.34 GA 的 DRA 让调度器把加速器当成带属性、显存、拓扑的「富设备」，但**它本身不切分 GPU**——密度来自下层设备实现（MIG、HAMi、time-slicing）。
- 整座 factory 是一条 9 层组装栈（硬件生命周期、集群生命周期、节点清单、租户隔离、GPU 分配、工作负载、网络/存储/可观测、可靠性/安全、自助计费），大部分层是 Kubernetes 原生或 CNCF 项目。
- 租户隔离必须拆成两半：控制面用租户集群（每个团队一个虚拟 control plane），数据面靠网络分区、DPU 和运行时沙箱——只做控制面等于把「看不见」当成「进不去」。
- 有机密计算诉求的租户不要共用物理 GPU：整卡分配用于租户间隔离，切分只用于同一信任域内部的密度。
- 判断它是「云」而不是「一堆 GPU」的标准只有两条：租户能自助开通，以及拿到一份说得通的账单（DCGM GPU 秒数 + OpenCost）。

## 导读

这篇文章讨论的不是怎么训练模型，而是怎么把一批昂贵 GPU 安全地分给多个团队同时使用。作者把 AI factory 定义成一个「组装问题」：加速器是最大的资本支出，决定这笔钱是否划算的指标是利用率而不是单次跑的 tokens/s，而拉低利用率的一是资源模型（整卡独占），二是隔离模型（每团队一套专用集群或专用卡）。文章按层拆解这条栈，重点落在 GPU 分配与租户隔离这两层，最后给出从 demo 到生产的两个关键条件：一致性验证与规模。读者读完应该能说清「哪一层该自建、哪一层该组装」，以及为什么拓扑感知比资源感知更难也更重要。

---

AI factory 不只是一个模型，也不只是一个集群。它是一池由许多团队同时取用的 GPU：一个团队在微调，一个在跑推理服务，第三个在跑评测，全都跑在同一批加速器上。NVIDIA 把它描述为「覆盖 AI 全生命周期的基础设施：从数据准备，到训练、微调，再到大规模推理」。落到企业里，这意味着一个资源池（fleet）、许多团队，以及在它之上叠加的不同配额、策略和信任边界。难的问题不再是「怎么训练一个模型」，而是「怎么让每个团队都能安全、隔离地访问同一批昂贵硬件，而互不踩脚」。

两年前，每个平台团队都在搭开发者平台。Kubernetes 已经有成熟的容器、RBAC、自动扩缩、策略原语。它缺的是一个针对加速器的干净答案，以及在同样节点上把租户隔开的答案。这正是 AI factory 必须补上的缺口，而云原生生态现在提供了补上它所需的大部分零件。

## 瓶颈是利用率，不是模型服务

加速器是这座建筑里占主导的资本支出，而决定这笔支出是否划算的指标是利用率，不是单次跑出来的峰值 tokens/s。市场评价 GPU 云的方式也一样。SemiAnalysis 的 [ClusterMAX](https://www.clustermax.ai/) 按安全、网络、存储、可靠性、支持打分，而不是按原始吞吐；它的安全项奖励「硬性」的按租户隔离——细到按租户的 Kubernetes 集群和基于 DPU 的隔离——同时把「许多租户塞在一个集群里」这类弱边界标出来。被评判的是 GPU 外面那层东西。

两件事让利用率上不去。第一是资源模型：在传统 device plugin 模型下，一个 Pod 申请 `nvidia.com/gpu: 1` 就会独占整张加速器，哪怕只用了百分之十。[Dynamic Resource Allocation（DRA）](https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/) 在 Kubernetes 1.34 中 GA，让调度器把加速器视为带属性、显存和拓扑信息的富设备，但它本身并不把 GPU 切成碎片；密度来自它下面的设备层。第二是隔离模型：为了把团队隔开，平台默认给每个团队一套专用集群或一组专用 GPU——在信任严格时这是安全选择，同时也浪费了大部分硬件。

同样的模式在现实中反复出现：运维用裸金属装机器加手工变通来管理租户，或者给每个客户一整块专用 GPU，然后拒绝那些无法干净隔离的需求。解法不是一个新的模型服务器，而是一套栈：既能把加速器分配得既不闲置也不越界，又能把租户隔开，使混部站得住。

## 这套栈，逐层来看

AI factory 是一个组装问题。大部分层是 Kubernetes 原生或 CNCF 项目，另有少数 OSS 工具，例如 NVIDIA 的 MIG、vCluster 和 Dynamo。下图给出整体形状，表格列出每层负责的事。

| **层** | **职责** | **积木** |
| --- | --- | --- |
| 硬件生命周期 | 装机并验证裸金属 | Metal3 / Ironic、Tinkerbell、Redfish、NetBox |
| 集群生命周期 | 创建并版本化集群，GitOps | Cluster API、Argo CD 或 Flux、[NVIDIA AICR](https://www.vcluster.com/blog/nvidia-aicr-with-vcluster) |
| 节点清单 | 给 GPU、NIC、MIG、拓扑打标签 | Node Feature Discovery、GPU & Network Operator（NVIDIA、AMD） |
| 租户隔离 | 在同一批硬件上把团队隔开 | 租户集群（[vCluster](https://github.com/loft-sh/vcluster)）、沙箱运行时 |
| GPU 分配 | 分配并调度加速器 | DRA、MIG、HAMi、time-slicing；KAI Scheduler（[拓扑感知调度](http://hrittikhere.com/posts/kubernetes-topology-aware-scheduling-kai)）、Volcano、Kueue |
| 推理与服务 | 把模型跑在 API 之后 | vLLM、KServe、llm-d |
| 批处理与 HPC | 跑 SLURM 负载 | Slinky（Kubernetes 上的 SLURM） |
| 虚机 | 给租户跑虚拟机 | KubeVirt |
| 网关与自动扩缩 | 路由并伸缩 endpoint | Gateway API、Envoy、LiteLLM、KEDA、HPA |
| 网络 | 在 GPU 之间搬数据，隔离租户 | Cilium、Multus、SR-IOV、基于 RDMA 的网络方案 |
| 存储与数据 | 持久化数据集、checkpoint、模型 | CSI、Rook / Ceph、并行文件系统 CSI、对象存储 |
| 可观测性 | 看利用率、日志、traces | Prometheus、OpenTelemetry、DCGM exporter |
| 身份与策略 | 认证、授权、配额、护栏 | Keycloak（OIDC）、ResourceQuota / Kueue、Kyverno 或 OPA |
| 密钥与安全 | 密钥、运行时、供应链 | OpenBao + External Secrets、Falco、Trivy |
| 可靠性与修复 | 发现并从节点故障中恢复 | DCGM 健康检查、Node Problem Detector、drain / cordon |
| 自助与计费 | 给租户开通并计费 | API / OpenTofu / GitOps、OpenCost、DCGM GPU 秒数 |

{{< figure src="/images/posts/cncf/1586-building-an-ai-factory-on-kubernetes/01-stack.svg"
    caption="AI factory 的分层栈：越往下越贴近硬件，越往上越贴近租户；每一层都面临同一个「自建还是组装」的选择。" >}}

### 从裸金属到可用容量

一切都从机架开始。

以一个典型的现代 AI 超算平台为例。在任何 GPU 能跑负载之前，必须有东西把裸服务器变成可用的池子。这就是装机层，通常是一个随系统交付的专有硬件管理器。

它分几步工作。首先发现每个节点并做盘点：有哪些 GPU、各多少张，显存是否健康（ECC 状态，即纠错已开启且没有记录故障），以及网卡的标识（InfiniBand GUID 和 NIC MAC，这些是用于接线和启动节点的永久硬件 ID）。然后网络引导节点，安装一个内置 GPU 驱动、CUDA 和 NCCL 库的 OS 镜像，让它一起来就能计算。接着按节点目标应用 BIOS 设置：baseline、performance 或 confidential-compute。

在节点加入池子之前要先测试。这个 burn-in 流程让节点在负载下跑，以捕捉早期故障；一轮 NCCL 测试确认 GPU 之间确实能以全带宽互通。结果写进像 NetBox 这样的可信源，同时也追踪 IP 分配（IPAM）。退役一个节点则反向执行：擦盘、重置远程管理登录（例如 BMC），把干净的节点还回池子。

那个专有管理器是厂商对这一层的「全家桶」做法，与自家系统紧耦合。另一条路是用开放积木搭出同样的循环：Metal3 驱动 Ironic，或者像 vMetal 这样的方案，让你按自己的方式完成发现、装镜像、验证、回收的闭环，而不是整体采纳厂商的栈。这就是「自建 vs 组装」的选择，它在上面的每一层都会重现。我在最后会回到这一点。

### GPU 分配：让经济账成立的这一层

> 原文此处配图：整卡分配 vs 切分后的 GPU（原图未随抓取内容提供）。

DRA 提供了更丰富的设备申请模型，但「分数密度」来自设备实现。[HAMi](https://project-hami.io/) 是一个 CNCF 孵化项目，它在软件层强制每 Pod 的显存与算力上限，让多个 Pod 跑在一张卡上并在彼此间设护栏，而且它覆盖多个加速器厂商。

面向机密计算的运维不会把互不信任的租户放在同一张物理 GPU 上；他们给每个租户一整张卡，只把切分留给同一信任域内的工作负载。MIG 确实在硬件层隔离显存和故障，但把它当作敌对租户之间的边界仍有争议，所以保守的默认是每租户整卡。这一层有两个职责：用整卡分配做租户隔离，用切分做租户内部的密度。调度是另一件事：KAI Scheduler 和 Volcano 负责 gang 调度与拓扑感知放置，Kueue 负责排队、准入和配额。

### 工作负载层：服务、Slurm 和虚机

分配层之上是团队真正跑的东西。推理方面，vLLM 是常见引擎，KServe（CNCF 孵化项目）在外面包一层自动扩缩和标准 endpoint；NVIDIA Dynamo 和 llm-d 则在更大规模部署上推进分离式推理。前面由 Gateway API 负责路由，LiteLLM 再叠一个 OpenAI 兼容网关，让几十个专用模型说同一种 API。

训练客户通常住在 Slurm 里，而模式已经收敛到通过 SchedMD 的 [Slinky](https://slinky.schedmd.com/) 在 Kubernetes 上跑 Slurm：它把 Slurm 守护进程表达成 CRD，并与 GPU Operator 和 DRA 集成以实现拓扑感知调度，配合 pyxis、enroot，跑满 NCCL 带宽的 GPUDirect RDMA，以及 prolog、epilog 健康检查。还有一些租户要的是普通虚拟机而不是 Pod；KubeVirt 把虚机当 Kubernetes 负载来跑，于是一个平台可以从同一个池化机群里、在同一套 RBAC 和配额之下，同时发放容器和虚机。

### 网络、存储与可观测性

训练和分离式推理是带宽受限的，所以网络是设计的一部分。Cilium 负责主 CNI 和网络策略；在快路径上，Multus 和 SR-IOV 直接暴露网卡，节点间 GPU 流量走 RoCEv2 上的 RDMA 或 InfiniBand，而隔离层被刻意排除在这条数据路径之外。

一个真正的云还会给租户他们预期的云边缘服务：弹性 IP、NAT，以及位于 fabric 前面的网关提供的 L4 负载均衡。存储需要按租户持久化，通常是 CSI 配 Rook 和 Ceph，或者并行文件系统，由按租户的 StorageClass 和配额治理。

可观测性方面，OpenTelemetry 是中立的采集层，让后端可替换；指标用 Prometheus，日志用 VictoriaLogs；DCGM exporter 发布 GPU 遥测——只有加上标签和一条成本流水线，这些遥测才成为「按租户」的，而 OpenCost 把 GPU 秒数变成计费。

### 可靠性与安全

在机群规模上，GPU 一直在坏：ECC 错误、从总线上掉下来的卡、NVLink 和过热故障。运维的职责是在租户之前发现这些，这就使健康成为一等公民层，而不是仪表盘上的事后补充。

DCGM 上的主动与被动检查监视性能退化，Node Problem Detector 把硬件信号变成节点 condition，再由一个修复循环在可疑节点接新活之前将它 cordon 并 drain。这是评级体系最看重的类别之一，因为客户最先感受到的是可靠性而不是峰值吞吐。身份与策略补上最后一块：OIDC 上的 Keycloak、配 External Secrets Operator 的 OpenBao、做护栏的 Kyverno 或 OPA、做运行时与供应链的 Falco 和 Trivy，审计日志导出到可观测性栈，传输中流量加密。

## 隔离租户

上面每一层都假设了一件事：你能在同一批硬件上安全地跑不止一个团队。这就是租户隔离问题，它有两半，值得分开看。

第一半是控制面。租户集群模式给每个团队一个虚拟 control plane：一个完整的 Kubernetes API server，有自己的 CRD、admission webhook、版本和 RBAC，作为一个负载跑在单个底层集群上，看不到其他租户。多个 CNCF 和开源项目实现了这个模式，比如 vCluster。由于每个租户集群都是符合规范的 Kubernetes——原生 kubectl、Helm、Argo CD，没有专有扩展——这个模型给租户留了一条干净的退出路径，而不是锁定。

> 原文此处配图：一个底层集群上的多个租户集群，从池化的 GPU 机群取用算力（原图未随抓取内容提供）。

实践中运维会跑两个档位。高信任或企业租户拿到专用集群，有时还有专用硬件，边界是物理的；较小或对成本敏感的租户在池化容量上拿一个租户集群。同一套控制面同时驱动两者。可靠性来自同一套设计：因为租户控制面是作为 Pod 跑的，Kubernetes 会在故障时把它重新调起来；真正开放的问题是爆炸半径，所以运维会限制单个底层集群上承载多少个租户。

第二半是数据面，这一半租户集群自己解决不了。你仍然需要网络隔离、存储隔离、配额、Pod Security 和一个运行时边界。网络隔离通常来自 fabric 而不是 Kubernetes：控制面用以太网侧的 VXLAN 与 EVPN、InfiniBand 侧的分区键划分按租户的 VPC。越来越多的执行被下推到硬件，DPU（Data Processing Units）如 NVIDIA BlueField 或 AMD Pensando 把隔离和加密从主机 CPU 上移走，这也是运维达成机密计算姿态的路径。

共享节点上的运行时边界，选项从专用节点到 vNode 这类沙箱运行时。真正的云的门槛是硬件强制的隔离，而不是 namespace 加良好意愿。

{{< figure src="/images/posts/cncf/1586-building-an-ai-factory-on-kubernetes/02-isolation.svg"
    caption="租户隔离的两半：控制面靠租户集群给出独立的 API server 与 RBAC，数据面靠 fabric 分区、DPU 与运行时沙箱——只做控制面隔离，等于把「看不见」当成「进不去」。" >}}

## 是什么让它成为云，而不只是基础设施

一堆 GPU 和一个云之间的界线在于：客户能自己开通，并拿到一份说得通的账单。这两件事都是云原生问题。自助意味着 API 优先、没有只能走 UI 的路径：租户通过 API、Terraform provider 或 GitOps 创建和删除集群，资源以声明式 CRD 表达并由 Flux 或 Argo CD 调和，访问通过 OIDC 由 RBAC 限定范围。

账单来自计量层：DCGM 驱动的 GPU 秒数加上 OpenCost 分配，按租户导出。这些都不光鲜，而这通常正是实验室与产品之间最大的差距。它也比原始性能更能决定客户日常的体验。

## 从 demo 到生产

把栈拼起来，demo 很简单：两个团队、两个租户集群、两个模型 endpoint、一张物理 GPU 被 MIG 或软件限额切开，各自有自己的 RBAC、网络策略、指标和成本条目，互不知晓对方。这在 KubeCon + CloudNativeCon 的舞台上现场演示过，用一张现代 GPU 同时服务两个模型。

要把它变成生产，有两件事。第一是一致性：像 NVIDIA 的 AI Cluster Runtime 这样的工具会拿你实际拥有的硬件去校验集群配置，并产出可复现的 Helm 或 GitOps 制品；在 1.35 版本中引入的 Kubernetes AI Conformance 计划把同样的思路推到平台层。

第二是规模：设计必须在数百个 GPU 节点和多个数据中心上成立，而不是你验证时的那几台——这才是把基础定为 GitOps、声明式租户和单一可信源的真正原因。这里还有一个战略选择：硬件厂商正在用一个集成套件进入这一层，即 NVIDIA 的 DSX OS，于是运维要逐层决定是采纳它、用云原生项目组装等价物，还是把两者组合起来。

## 结论

AI factory 不是又一个 AI 平台或模型服务产品。它是在 Kubernetes 上大规模运行 GPU 基础设施的一种运营模型。正如 Kubernetes 成为云原生应用的操作系统，它正在成为 AI 基础设施的地基：让 GPU 成为可调度的资源，为租户提供隔离环境，并让算力按需可得。挑战不在于部署 MIG、DRA、HAMi 或 vLLM 这些技术，而在于把它们组合成一个在利用率、隔离和成本之间取得平衡的平台，让多个团队安全共享昂贵的 GPU 基础设施，同时不牺牲性能或安全。

软件只是一半。硬件层同样难，往往更难。[拓扑决定性能](http://hrittikhere.com/posts/kubernetes-topology-aware-scheduling-kai)：哪些 GPU 共享同一个 NVLink 或 NVSwitch 域，每个节点如何接入 rail-optimized 的 InfiniBand 或 RoCE fabric，GPU、NIC、CPU 是否在同一个 NUMA 节点上，以及 GPUDirect RDMA 是否有一条干净的路径。调度时不考虑这些，集合通信就会卡在最慢的那一跳上，不管平台在纸面上看起来多健康。这套栈必须是拓扑感知的，而不只是资源感知的。

难的部分不是说出工具的名字，而是让密度、隔离和计费同时成立，在信任模型要求的地方给出硬件强制的边界，同时不把 GPU 数据路径藏进抽象背后。

> 💡 **译注**：为什么文章反复强调「整卡隔离、切分只用于同信任域内」？因为 MIG 虽然把显存和故障隔在硬件层，但它共享同一套驱动、同一块 HBM 控制器和同一条 PCIe 通路，历史上出现过跨实例的侧信道与故障传播。对互不信任的租户，安全边界必须落在物理卡这一级（或 DPU、独立节点），而把 MIG / time-slicing / HAMi 这类软件切分用于「同一家公司内部的多个团队」——那里省下的是成本，不是信任。

---

## 总结

- **换指标**：AI factory 的经营指标是利用率，不是单次 tokens/s。资源模型（整卡独占）与隔离模型（每团队专用硬件）是两个具体的漏点，前者靠 DRA + 设备层切分解决，后者靠租户集群 + 硬件边界解决。
- **DRA 不是万能钥匙**：它把加速器变成带属性和拓扑的富设备，让调度器能做更好的放置决策，但真正的「分数 GPU」来自下面的设备实现（MIG、HAMi、time-slicing），DRA 只是把申请模型标准化了。
- **隔离要分控制面与数据面**：租户集群解决的是「看不见」和「API 冲突」，解决不了网络、存储、运行时边界；后者要靠 VPC/EVPN、InfiniBand 分区键、DPU 和沙箱运行时。两个档位（高信任专用集群、成本敏感租户共享池）用同一套控制面驱动。
- **每一层都有「自建 vs 组装」**：硬件层可以是厂商的一体化管理器，也可以是 Metal3 + Ironic；集群层可以是 AICR，也可以是 CAPI + GitOps。选择标准不是谁更先进，而是你愿不愿意把这层的运维责任留在自己手里。
- **决定「是不是云」的是自助与计量**：API 优先的开通路径，加上 DCGM GPU 秒数与 OpenCost 组成的按租户账单。这部分最不光鲜，但它是实验室与产品之间最大的差距。
- **一句话**：把密度、隔离和计费同时做实，并且让栈对拓扑（NVLink 域、rail 优化 fabric、NUMA、GPUDirect RDMA 路径）敏感——这才是 AI factory 与「一堆 GPU」的区别。
