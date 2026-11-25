# AI 负载如何重塑 Kubernetes 自动扩缩容

> 原文标题：How AI workloads are reshaping Kubernetes autoscaling
> 原文链接：https://www.cncf.io/blog/2026/10/19/how-ai-workloads-are-reshaping-kubernetes-autoscaling/
> 发布日期：2026-10-19
> 原文作者：Sajjan Gundapuneedi、Neelendra Bhandari（AWS）

---

## 核心要点

- Kubernetes 一直靠**两个几乎不通信的控制循环**分工：scheduler 把 Pod 放到已有节点上，autoscaler 在 Pod 无处可放时加节点。计算资源同质化时这个设计成立。
- 加速器打破了这个前提：会出现「集群并非真的没容量，但 Pod 一直 Pending」的情况——因为 autoscaler 愿意加的节点形状，scheduler 不愿意用。
- 三个加速器带来的硬问题是资源共享的：预留容量（reservation）、拓扑（NUMA / PCIe / 互联层级）、设备切分（partitionable devices 与 consumable capacity）。
- **Dynamic Resource Allocation（DRA）** 把「裸数量」换成结构化 claim，让 scheduler 直接读到设备关系；DRA 感知的 autoscaler 开始复用同一份信息，但支持程度因实现而异。
- 共同语言解决了「节点长什么样」，解决不了「整组一起调度」：gang scheduling 上 scheduler 已通过 Workload / PodGroup API（beta、默认关闭）迈出一步，**autoscaler 仍是逐个 Pod 推理**，会为几个 Pending 成员加节点然后让容量空转。
- 当前桥梁是 provisioning request（配合 Kueue 的 admission check），但它是跨缝隙的外挂件；SIG-Autoscaling 的公开提案正在设计让两个循环直接对话的集成 API。

## 导读

这篇文章回答一个很具体的问题：为什么 GPU 集群里明明还有容量，Pod 却卡在 Pending？答案是 scheduler 与 cluster autoscaler 这两套控制循环对「一个可用节点长什么样」没有共享认知。作者按「问题—社区给出的答案—还缺什么」三段推进：先是 reservation、topology、sharing 三块 DRA 正在补齐的共同语言，再指出共同语言在 gang scheduling 面前失效，最后落到正在设计中的集成 API。读完你能拿到的不是一个配置清单，而是一个判断框架：Pod Pending 时先分清是容量真没了，还是两个循环对节点形状的判断不一致。

---

近十年来，Kubernetes 默默承载着世界上大部分容器化软件，靠的是两个控制循环之间的分工，而这两个循环几乎从来不必互相沟通。scheduler 把每个 Pod 放到一个**已经存在**的节点上；autoscaler 在 Pod 无处可放时**增加**节点。十年来这个分离是合理的设计，因为计算资源在很大程度上是可以互换的，两个循环各自工作、无需了解对方决策太多细节。AI 负载、以及它们跑的加速器，改变了这个前提；干净的分工对大多数工作负载依然好用，而正是 AI 的推进速度让人有必要重新审视它的边界。

问题出现在任何一个跑 GPU 的人都会认得的场景里。一个本该能调度上去的 Pod 就是调度不上，尽管集群并非真的没有容量，而这段延迟会让昂贵的加速器容量闲置。人的直觉是假设这个 region 已经耗尽了，有时确实如此。但在另一些情况下，容量是有的，Pod 依然停在 Pending——因为 autoscaler 愿意加的节点，scheduler 不愿意用。autoscaler 回答的是它被造出来时该回答的问题：要不要加一个节点；而真正的问题是：那个节点的形状对不对。本文其余部分讨论社区已经关掉了其中多大一部分、打算怎么关掉剩下的部分，以及 autoscaler 大概会怎么长成一个更懂 scheduler 的伙伴。

## 难题，以及社区如何回应

加速器带来的若干挑战有一条共同的线索：每一件都是两个循环现在必须以**相同方式**理解的东西。它们并非全是新的，也不全是 AI 独有的；有些对高性能计算和批处理领域的人来说早就熟悉，是加速器把它们变成了所有人的问题。下面三件事可以说明这些共享答案已经走到哪一步。

### 预留：在工作到达之前就承诺容量

这一条最熟悉。因为供给紧张、闲置的加速器又很贵，团队可能会在需求到来之前预留容量。当一次扩容从预留中取用容量时，autoscaler 不仅要考虑要不要扩，还要考虑扩出来的节点用的是不是团队**已经承诺并正在付费**的容量。预留并不是自动扩缩容发明的机制。它是一种长期存在的容量实践，而 autoscaler 可能需要把它纳入计算，因为节点可以针对已承诺的容量启动，而不是依赖未预留的供给。

### 拓扑：设备之间的互联，而不只是数量

拓扑讲的是设备之间怎么连，而不只是它们离得多远。一块加速器依赖那些喂养它的部件：本地 NUMA 域里的 CPU 和内存、与它共享 PCIe 通道的网卡、以及通往对等加速器的高带宽链路；当这些部件共享同一块局部性时，加速器跑得最好，因为流量不必跨越更慢的一跳。这个局部性是一个层级结构——从服务器内同一总线上的设备，到同一机架内由高速加速器互联（fabric）连接的服务器，再到跨数据中心网络连接的机架，每一层都比下面一层更慢。最大的模型会同时跨多台服务器，所以「让它们靠近」这件事远远超出单个节点。

历史上，Kubernetes 通常把加速器资源表示成**数量**，缺少一种可移植的、结构化的方式来表达设备之间的多重关系；节点广播一个数字，Pod 请求一个数字，scheduler 去匹配这两个整数。[Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/) 补上了缺失的部分。工作负载不再提交一个裸数字，而是提交一个结构化的 claim，描述它需要什么，包括像「一块加速器加上喂养它的那张网卡」这样的关系。scheduler 直接读取这些 claim，而 DRA 感知的 autoscaler 在模拟容量时也开始使用同一份信息，尽管支持程度仍然因实现而异。

*盲目边界的代价。DRA 感知的 autoscaler 在选择容量时能把拓扑 claim 算进去；缺了这份支持，它可能开出一个不兼容的节点。*

### 共享：让整块设备干活，而不是只用一部分

一块现代加速器的算力足够强，把它整块交给一个小任务会浪费掉大部分，所以单块设备可以被切分成互相隔离、可并发的实例。有些运行时还会对设备做时间片（time-slice），但那是另一种执行机制，不是 consumable capacity 建模的对象。[Partitionable devices](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/4815-dra-partitionable-devices/README.md) 让一块设备可以按需被提供成更小的切片，而 [consumable capacity](https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/) 走得更细，允许多个工作负载各自取用一份按量计量的份额，于是一个请求可以由设备的**一部分**满足，而不必占用整块设备。scheduler 直接跟踪这些分配，DRA 感知的 autoscaler 在评估候选节点时也开始使用同一套模型，不过支持程度仍然不一。更细的切分可能留下碎片，但合理的 minimum 和 step size 能让碎片比它取代的「全有或全无」式浪费更小。

*效率被挪到了设备内部。切分把一块设备拆成互相隔离的固定实例；consumable capacity 则让多个 claim 同时按量取用。*

拓扑和共享最重要的地方，在于它们**共享**的东西。DRA 及其扩展一起，给了 scheduler 和 autoscaler 同一套描述硬件的语言，于是两者在「什么算一个可用节点」上产生分歧的可能性大大降低。这套共享词汇是实打实的进展，而下一个问题也正从这里开始。

下图示意两个控制循环在 DRA 之后共享了什么：

{{< figure src="/images/posts/cncf/1637-how-ai-workloads-are-reshaping-kubernetes-autoscaling/01-two-loops.svg"
    caption="scheduler 与 autoscaler 各跑一个循环；DRA 让两者读同一份结构化 claim（拓扑关系、可切分容量），分歧点从「节点形状」缩小到「是否需要整组一起放」。" >}}

## 为什么共享词汇还不够

共同语言能让两个循环对「一个节点是什么」达成一致；它不能让两者像**一个**循环那样行动，而有些问题恰恰需要后者。最清楚的例子是 gang scheduling，一个全有或全无的场景——它不新鲜，但在 AI 和容量紧张的双重压力下变得尖锐得多。一个大作业需要它所有的 Pod 一起被调度，否则一个都不调度，而这里正是「仅共享事实」不够用的地方。

这部分正在被解决，但只解决了一侧。通过 [workload-aware scheduling](https://kubernetes.io/blog/2026/09/08/kubernetes-v1-37-advancing-workload-aware-scheduling/)，其 Workload 和 PodGroup API 在上游处于 beta、默认仍然关闭，scheduler 正在学会把一个组当成一个全有或全无的单元，先扣住组内的 Pod，直到能一起放下的数量足够，这样一个只放下一半的作业不再占着硬件不放。autoscaler 没有参与这次改动。它仍然逐个 Pod 推理，于是可能为一个 gang 里几个 Pending 的成员加一两个节点，把这些容量浪费掉，而作业始终没启动。

一个配套机制——[provisioning request](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/proposals/provisioning-request.md)——是当前的过渡桥梁。它让工作负载一次性向 autoscaler 请求**一整组**的容量，而不是逐个 Pod 请求。配合一个已配置的准入检查，[Kueue](https://kueue.sigs.k8s.io/docs/concepts/admission_check/provisioning_request/) 会预留配额、创建请求、等待容量被报告为就绪，然后才准入该工作负载。原子化扩容是尽力而为的，并且依赖云厂商的支持。它本质上仍是跨着一条缝隙的外挂件，而不是共享理解，但它指向了更深层的模式。

一个足够能干的 autoscaler 其实已经在某种程度上像 scheduler 那样推理了：它预测 scheduler 会把 Pod 放到哪里，以此判断新节点有没有用。最明显的迹象是已经内建进来的重复劳动。autoscaler 模拟 scheduler 的放置决策来决定要开什么，而节点一旦存在，scheduler 又自己做一次放置决策，把同一套推理重复一遍。

> 💡 **译注**：为什么这条「重复劳动」是问题的核心？因为扩容决策的输入是「scheduler 会怎么放」，而这个输入 autoscaler 只能靠模拟猜。一旦猜错——比如 PodGroup 需要 8 个 Pod 落到同一拓扑域，而模拟只看到一个 Pod 能放下——扩出来的节点就是废的：钱已经花了，作业还是起不来。所以真正的解法不是让 autoscaler 猜得更准，而是让 scheduler 把它「愿意放」的信息直接告诉 autoscaler。

下图对比 gang scheduling 在两个循环之间的断点：

{{< figure src="/images/posts/cncf/1637-how-ai-workloads-are-reshaping-kubernetes-autoscaling/02-gang-gap.svg"
    caption="scheduler 已能按 PodGroup 全有或全无地裁决，autoscaler 仍按单个 Pod 扩容：它为 3 个 Pending 成员各加一个节点，剩下的 5 个成员依旧无处可放，容量空转、作业不启动。" >}}

## 社区接下来在建什么

这就是为什么两个循环——它们仍然在做不同的事——越来越需要一起设计，而这种收敛正在成为一场活跃的设计讨论。workload-aware scheduling 的工作已经表明，它的范围随时间会越过 scheduler、延伸到自动扩缩容；而 SIG-Autoscaling 社区里的一份[公开提案](https://groups.google.com/g/kubernetes-sig-autoscaling/c/CzuCD--BETM)现在已经勾勒出让两者直接对话的集成 API。一个让 scheduler 能看到**可以被提供**的容量，而不仅是已经存在的节点；一个用来表达跨这些容量的放置偏好；还有一个用来显式地请求它。更深的动机在于流程：如果自动扩缩容在设计特性时就被当成一等关注点，那么容量的提供会在新的放置原语成型的过程中被考虑，而不是等它发布之后才补，于是这条缝隙变成社区在设计时就会权衡的东西，而不是每个版本发布后 autoscaler 要去追赶填补的东西。

## 要点回顾

值得留下的心智模型是：**一套硬件模型，两个消费者**。一块稀缺加速器有多大用处，取决于调度它的循环和提供它的循环之间的一致程度；凡是只有其中一个理解某项能力的地方，就是它们可能产生分歧、并让昂贵硬件闲置的地方。所以当 Pod 停在 Pending，不要假设容量已经没了；先检查 scheduler 和 autoscaler 对「一个可用节点长什么样」是否一致。推理（inference）是让这件事变得紧迫而非学术的原因，因为突发式的在线服务和 agentic workload 没有耐心等一个冷节点。这些接口正在公开地被画出来，在 SIG-Autoscaling 和 SIG-Scheduling 里，而不是在某一家厂商的产品里，所以任何跑加速器的人既与结果利益相关，也有机会在设计定型之前参与塑造它。

---

## 总结

- **Pending 不等于没容量**。先分的不是「region 是否耗尽」，而是「autoscaler 想开的节点形状 scheduler 用不用得上」——这两件事前者有答案、后者才是坑。
- **DRA 是这套演化的地基**。它把加速器从「整数计数」升级成结构化 claim（设备、关系、可切分容量），scheduler 与 autoscaler 从此读同一份事实；但 DRA 感知扩缩容的支持仍因实现而异，选型时要确认。
- **共同语言有明确上限**。它解决「节点长什么样」，不解决「整组一起放」。gang scheduling 是全有或全无，而 autoscaler 逐个 Pod 扩容会稳定地浪费容量，这不是调参能补的。
- **provisioning request 是过渡件，不是终局**。它靠 Kueue 的 admission check 做原子化扩容，尽力而为、依赖厂商支持，本质仍是跨缝隙外挂。
- **关注 SIG 而非某家产品**。集成 API 正在 SIG-Autoscaling / SIG-Scheduling 公开设计，跑 GPU 的团队现在参与的成本远低于设计定型后适配的成本。
- 一句话：**一处没被两个循环共同理解的能力，就是一个会烧钱的缝隙。**
