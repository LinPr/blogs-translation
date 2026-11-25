# Kubernetes DRA 会取代 HAMi 吗？

> 原文标题：Does Kubernetes DRA Replace HAMi?
> 原文链接：https://www.cncf.io/blog/2026/08/07/does-kubernetes-dra-replace-hami/
> 发布日期：2026-08-07
> 原文作者：Mesut Oezdil（DevOps 工程师，CNCF TAG Infrastructure Tech Lead，HAMi 贡献者）

---

## 核心要点

- 结论是**不会取代，而是分工**：DRA 吸收的是 HAMi 的一半职责——把「8000 MiB 显存 + 10% 算力」这类按比例切分的请求变成调度器看得懂的对象；另一半「在容器内按 CUDA 调用粒度强制限额」DRA 从设计上就不承担。
- 核心 DRA 在 **Kubernetes v1.34 GA**、v1.35 起默认开启；真正实现 HAMi 式共享的 **consumable capacity** 在 v1.34 是 alpha（要开 `DRAConsumableCapacity` gate），v1.36 转 beta 并默认开启。
- 映射几乎是机械的：`nvidia.com/gpumem: 8000` → capacity 的 memory 请求，`nvidia.com/gpucores: 10` → capacity 的 cores 请求，HAMi 用户熟悉的 `CardInsufficientMemory` 变成标准的 unschedulable claim。
- HAMi-DRA 的真正收益不止是兼容旧 YAML，而是**解耦调度器**：它产出标准 `ResourceClaim`，因此可以直接落在 Volcano、KAI Scheduler 或任何 DRA-aware 调度器上，不再需要给每个第三方调度器打补丁。
- 三条硬前提都会卡人：K8s v1.34+ 且能开关 feature gate、CDI-capable 的 containerd/CRI-O + NVIDIA 驱动 440+、以及对应芯片的 DRA 驱动（NVIDIA 成熟，昇腾/燧原/海光在路上）。
- DRA 模式与传统 device plugin 模式**不能在同一集群共存**——两个「记账者」都会认为自己拥有同一块 VRAM，谁也看不见对方的承诺。

## 导读

这篇文章回答的是一个在 HAMi 社区里被反复追问的问题：DRA 来了，HAMi 还有必要吗？作者的答案比「是/否」有用得多——他把 HAMi 拆成「表达」和「强制」两件事，指出 DRA 只接管前者，而后者（在 CUDA 调用层面把配额变成硬上限）恰恰是共享 GPU 多租户真正容易出事的地方。文中还给出了 2026 年中的选型建议、两种模式的完整对照表，以及一份诚实的坑列表（feature gate、CDI、厂商驱动覆盖、模式互斥）。如果你正在规划 Kubernetes 上的 GPU 共享，这篇是目前少见的、把「调度承诺」与「运行时违约」分开讲清楚的资料。

---

想在 Kubernetes 上共享一块 GPU 的项目，过去只能绕着一个 API 做事，而不是顺着它做事。设备插件接口能数设备，而它的全部词汇量就是：`nvidia.com/gpu: 1`。意思是一整张卡，要么全拿要么别要。[HAMi](https://github.com/Project-HAMi/HAMi)——CNCF 技术监督委员会（TOC）于 [2026 年 7 月 15 日接受其为孵化项目](https://www.cncf.io/blog/2026/07/15/hami-becomes-a-cncf-incubating-project/)——它的整条流水线（mutating webhook、scheduler extender、annotation、容器内强制）都是为了表达那套词汇表达不了的东西：「给这个 Pod 8000 MiB 显存和 10% 的 GPU 算力，而且这个限额要真的生效。」

然后，词汇变了。[Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)在 Kubernetes v1.34 达到 GA，并从 v1.35 起默认启用。借助[可消费容量（consumable capacity）特性](https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/)，Pod 现在可以直接向调度器申请一块设备内存的切片，原生支持，不涉及任何 annotation。

所以我在 HAMi 的各个沟通渠道里不断看到的问题是：DRA 会让 HAMi 过时吗？简短回答是不会；但完整回答取决于你说的是 HAMi 的哪一份职责。其中一份——把「一张卡里的几分之几」编码到调度器看得见的地方——正是 DRA 要吸收的。另一份——在容器内以 CUDA 调用为粒度强制这些分数配额——是 DRA 从来就没打算做的事。HAMi 的应对是相应地拆分：把强制层留下，把表达层在 3 个仓库上重建于 DRA 之上。下面我们分别看这两半，然后再看今天把 DRA 栈跑起来需要付出什么。

## 当 API 帮不上忙时，GPU 共享是怎么做到的

要看清 DRA 改变了什么，先把被它替换掉的机制讲准确是有帮助的：HAMi 流水线里哪些部分，仅仅是因为设备插件 API 太窄才存在。

HAMi 用户写 3 个 extended resource：

```
resources:
  limits:
    nvidia.com/gpu: 1        # 1 张物理卡的设备
    nvidia.com/gpumem: 8000  # 该卡 VRAM 的 MiB 数
    nvidia.com/gpucores: 10  # 10% 算力，1% 步进
```

这些对默认调度器毫无意义。extended resource 在 Kubernetes 眼里是不透明的整数：它只能从节点总量里减掉，仅此而已。它不知道 `gpumem` 和 `gpucores` 必须落在同一张物理卡上，也不知道 2 个各要 8000 MiB 的 Pod 能放进一块 24 GiB 的卡、而第三个要 12000 MiB 的放不下（HAMi 的调度器在 filter 阶段就会用 `CardInsufficientMemory` 事件拒掉第三个 Pod）。所以 HAMi 让 Pod 经过一个 [mutating webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) 改道到它自己的 scheduler extender，由后者过滤节点、给卡打分、选出具体的设备 UUID，并把决策记录在 API 还留有空间的地方：一个 annotation。

```
hami.io/vgpu-devices-allocated: GPU-<device-uuid>,NVIDIA,8000,10
```

节点上的设备插件随后在 `Allocate()` 里读这个 annotation，把 `CUDA_DEVICE_MEMORY_LIMIT_0=8000m` 和 `CUDA_DEVICE_SM_LIMIT=10` 注入容器，并预载 `libvgpu.so`，让限额真正生效。这套方案能工作，而且已经被大规模验证过（[DaoCloud 在 10 多个数据中心、1 万多块 GPU 上跑它](https://www.cncf.io/case-studies/daocloud/)）。但请注意这套设计里有多少是权宜之计：webhook 存在，是因为调度器解析不了这个请求；annotation 存在，是因为 API 里没有「哪张卡、多少量」这个字段；而调度器与 kubelet 之间的整个约定，都挂在一种只有 HAMi 组件才懂的字符串格式上。

那个年代每一个做 GPU 分数切分的项目都做了同样的交换，各自配一套私有的 annotation 方言。DRA 就是为终结这种局面而生的。

> 💡 **译注**：这里说的「绕」，本质是 Kubernetes 把 extended resource 定义成了只能做加减的标量——没有结构、没有归属、没有拓扑。任何需要「资源之间的关系」（同一张卡、同一块 NVLink 域）的需求，都只能靠旁路机制补：webhook 改道、自定义调度器、私有 annotation。DRA 的 claims 模型之所以是根本性变化，不在于它更强，而在于它把「资源」重新变成了带属性的对象，于是「关系」终于有地方可写。

## DRA 在底层改变了什么

DRA 用 claims 模型替代了整数计数，并且刻意做成 PersistentVolumeClaim（PVC）的形状。`resource.k8s.io/v1` API 组里有四个对象承载整条流程，各自归属不同角色：

- **ResourceSlice。** 由设备驱动发布。按节点描述真实硬件及其结构化属性（型号、内存、架构），于是调度器看到的是设备，而不是一个光秃秃的数字。
- **DeviceClass。** 由集群管理员编写。定义设备类别，用 [Common Expression Language（CEL）](https://cel.dev/)表达式在这些属性上做过滤。
- **ResourceClaim 与 ResourceClaimTemplate。** 由工作负载所有者编写。claim 按 class、selector、constraint 申请设备；template 为每个 Pod 复制出一份 claim，这样每个副本都有属于自己的分配。

调度器在绑定 Pod 之前，为 claim 分配一块具体设备，结果以 typed API 对象的形式保存在 claim 的 status 里。对比上面那个 annotation 字符串：「哪张卡、多少量」这个决策现在有了第一等的存放位置——`kubectl` 能读、RBAC 能管、其他控制器能在上面继续搭。

时间线对规划很重要。核心 DRA 在 [Kubernetes v1.34 GA、v1.35 起锁定开启](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)。扩展特性则按各自的节奏毕业：优先设备列表（先要大卡、退而求其次要两块小卡）在 v1.36 稳定；而可分区设备（partitionable devices）与可消费容量在 [v1.36 处于 beta](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)，截至本文写作（2026 年 7 月）尚未稳定。

## 可消费容量才是这里的关键

只有核心 DRA 并不能给你 HAMi 式的共享。它基础的共享模型是多个 Pod 引用同一个 `ResourceClaim`，也就是它们共享同一份分配，而不是各自拿到一份被记账的切片。真正映射到 HAMi 模型的是[可消费容量](https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/)：v1.34 以 alpha 引入，藏在 `DRAConsumableCapacity` feature gate 后面；[v1.36 起转 beta 并默认开启](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

它加了两件东西。驱动可以把设备标记为 `allowMultipleAllocations`，声明独立的 claim——甚至可以来自不同 namespace——可以同时落在这块设备上。claim 则可以携带容量请求，申请设备上某个具名资源的特定数量，而不是整块设备。于是调度器对 GPU 显存做的事情，和它一直以来对节点内存做的事情一样：记账，保证授予容量之和永远不超过设备宣称的数量。

把这些对上 HAMi 的 extended resource，映射几乎是机械的。`nvidia.com/gpumem: 8000` 变成 memory 的容量请求；`nvidia.com/gpucores: 10` 变成 compute 的容量请求；HAMi scheduler extender 的 filter 步骤（「这张卡还有 8000 MiB 没被许出去吗？」）变成上游调度器自己的算术。HAMi 用户熟悉的 `CardInsufficientMemory` 拒绝，变成一条标准的 unschedulable claim。这就是为什么 HAMi 的维护者把 DRA 视为收敛而不是竞争：上游 Kubernetes 采纳了这个权宜方案一直在实现的同一个模型，而项目的 2026 路线图把「完整适配 DRA 标准」列为目标。

## 调度仍然只是一半问题

这条边界决定了你到底还需不需要 HAMi。DRA，包括可消费容量，是一个**承诺追踪器**。它保证调度器不会许诺超过设备实际拥有的量。它对付不了在运行时违约的容器——而在 GPU 上，那才是真正会让人疼的失败模式：CUDA 不在乎 `ResourceClaim` 里写了什么，一个贪婪的 `cudaMalloc()` 循环会毫不犹豫地拿走邻居指望着的那部分 VRAM。

强制是 HAMi 的第二份职责，它住在 [HAMi-core](https://github.com/Project-HAMi/HAMi-core) 里：一个被预载进容器的 C 库（`libvgpu.so`），拦截 CUDA 与 NVIDIA Management Library（NVML）调用，从用户态施加被授予的限额。在任何共享卡上都能轻松验证这个行为：给 2 个 Pod 各 8000 MiB 的配额，然后让其中一个故意超配。越界者会在刚好 8000 MiB 的边界上收到 CUDA out-of-memory，而邻居不受影响地继续跑——即使物理卡上还有空闲 VRAM。配额就是限制器，按容器生效，这正是共享的多团队集群所需要的。

我也同样诚实地说明它的天花板：这是通过库插入（library interposition）实现的软件强制。绕过预载的工作负载就能逃出去（静态链接驱动、`CUDA_DISABLE_CONTROL`、容器套容器）。对对抗性的多租户，你需要硬件分区（NVIDIA Multi-Instance GPU（MIG），HAMi 也能动态调度它）；而对共享昂贵卡片的协作型团队，拦截在粒度上是赢家：1 MiB 内存步进、1% 算力步进，对比 MIG 的固定档位。

DRA 里没有任何东西替换这一层。DRA 驱动的职责止于 [Container Device Interface](https://docs.docker.com/build/building-cdi/)（CDI）：告诉运行时该挂哪些设备节点、设哪些环境变量。进程开始调用 CUDA 之后发生什么，按设计就不在范围内。所以现实的架构是把两者配对：DRA 作为请求与调度的语言，HAMi-core 作为运行时的肌肉，中间由一个驱动把前者翻译成后者。

{{< figure src="/images/posts/cncf/1567-does-kubernetes-dra-replace-hami/02-responsibility-split.svg"
    caption="一条按比例切分的 GPU 请求要经过四段：表达、记账、交付、强制。DRA 负责前三段，HAMi-core 负责最后一段——这一段决定了配额到底能不能成为硬上限。" >}}

## HAMi 今天交付的 DRA 栈

那个驱动是存在的，而且这项工作分布在 3 个仓库里，值得分别了解，因为它们解决的是不同的运维问题。

[k8s-dra-driver](https://github.com/Project-HAMi/k8s-dra-driver) 是地基：一个 DRA 驱动，把每块 GPU 的内存与算力作为可消费容量发布到 `ResourceSlices` 里，运行 kubelet 插件在节点上解析分配，并通过 CDI 把容器接起来、挂上 HAMi-core 的强制。项目把它描述为第一个为 NVIDIA GPU 启用可消费容量的开源 DRA 驱动。

[HAMi-DRA](https://github.com/Project-HAMi/HAMi-DRA) 回答的是每个平台团队接下来都会问的问题：那已经按 `nvidia.com/gpu` 和 `nvidia.com/gpumem` 写好的几百份 manifest 怎么办？它是一个 mutating admission webhook，把经典 extended resource 从进来的 Pod 上剥掉，并即时生成等价的 `ResourceClaims`，同时保留大家熟悉的 UUID 与设备类型 annotation 用于定向。它翻译的资源名是可配置的（chart values 里的 `resourceName`、`resourceMem`、`resourceCores`），所以改过名或厂商特定的资源也能继续工作。如果这个套路听起来耳熟，那就对了：HAMi 的传统流水线也是从一个 mutating webhook 开始的。但除了向后兼容，还有更深的收益。因为 webhook 产出的是标准 `ResourceClaim` 并把调度交给它的拥有者，HAMi-DRA 可以直接落进跑 [Volcano](https://github.com/volcano-sh/volcano)、KAI Scheduler 或任何其他调度器的集群，而不需要修改它们。传统流水线必须把自己的 extender 注入调度路径，这意味着每个第三方调度器都要做 HAMi 专用集成。DRA 去掉了这层耦合：请求是一个任何 DRA-aware 调度器本来就懂的对象，于是 HAMi 再也不需要改动上游。拦截点在迁移中存活了下来；变的只是写进 Pod 的内容。在 HAMi v2.9 中，[HAMi-DRA v0.2.0 被宣布为生产可用](https://dynamia.ai/de/blog/hami-v29-deep-dive)，该发布线[此后已推进到 v0.2.1](https://github.com/Project-HAMi/HAMi-DRA/tags)。它的平台清单也在 NVIDIA 之外扩到昇腾与燧原，[海光 DCU 通过海光自己的 `k8s-dcu-dra-driver` 得到支持](https://github.com/Project-HAMi/HAMi-DRA)。

[HAMi](https://project-hami.io/docs/installation/how-to-use-hami-dra) 自身从 v2.8 起就把 DRA 模式记录为一种安装选项，可观测性也跟着延续：DRA monitor 组件默认启用，通过 Prometheus（端口 31995）暴露按容器的设备指标，所以基于 HAMi exporter 做的面板在切换后仍然可用。[孵化公告承诺团队会把 DRA 消耗的监控](https://www.cncf.io/blog/2026/07/15/hami-becomes-a-cncf-incubating-project/)作为一等关注点。

把调度留给集群自己的调度器，是有代价的，值得点明。HAMi-DRA 不自带调度器，所以它做不了拓扑感知的放置决策。如果节点上两块 GPU 由 NVLink 相连（比如 GPU0 能高带宽访问 GPU1 和 GPU2，但访问不到 GPU3），那么一个申请两块 GPU 的 claim 应该优先选择 NVLink 相连的一对，避免跨到慢路径上。webhook 表达不了这件事。它交给调度器的只是一个数量和一份容量，而不是拓扑约束。对 GPU 间带宽敏感的工作负载，你要么继续用会对拓扑建模的调度器，要么接受放置是带宽盲的。

安装 webhook 和驱动是 1 个 Helm release，事先要有 [cert-manager](https://cert-manager.io/docs/installation/) 提供 webhook 的服务证书（或者通过 `certs.custom.crt` 和 `certs.custom.key` 自带证书）：

```
helm repo add hami-dra https://project-hami.github.io/HAMi-DRA
helm repo update
helm install hami-dra hami-dra/hami-dra
# 如果 NVIDIA 驱动装在宿主机上而不是由 GPU Operator 管理，
# 加上 --set drivers.nvidia.containerDriver=false
```

如果你的驱动由 GPU Operator 管理，请先用 `devicePlugin.enabled=false` 安装它，因为 DRA 栈取代了设备插件的职责。release 稳定之后你应该看到 3 个 Pod：kubelet 插件、webhook、monitor。`kubectl get resourceslice` 可以确认驱动正在发布 GPU 容量；等工作负载落地后，`kubectl get resourceclaim` 会显示调度器做出的分配——在 API 里，而不是在 annotation 里。

前提条件比传统模式严格，每一条都是真实的门槛：

1. **Kubernetes v1.34 或更新，且开启 DRAConsumableCapacity。** 在 v1.34 和 v1.35 上这个 gate 是 alpha 且默认关闭，所以必须在控制平面上设置——这排除了那些不暴露 API server 参数的托管集群。该 gate [在 v1.36 毕业为 beta 并默认开启](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)，安静地移除了最大的采用障碍。
2. **CDI-capable 的运行时。** containerd 或 CRI-O 且启用了 CDI，外加 NVIDIA 驱动 440 或更新。
3. **对应芯片的 DRA 驱动。** NVIDIA 是成熟路径；昇腾、燧原、海光 DCU 正在到来。HAMi 的传统模式覆盖的清单长得多（截至 v2.9 有 12+ 个设备家族，包括寒武纪 MLU、天数智芯、沐曦、摩尔线程、昆仑芯、AWS Neuron、Vastai），通过各厂商的设备插件实现。在驱动清单追上来之前，异构集群仍然待在设备插件路径上。

**重要提示：** DRA 模式与传统 device plugin 模式不能在同一集群中同时运行。

[文档把这一点说得很直白](https://project-hami.io/docs/installation/how-to-use-hami-dra)，原因也由上面所有内容推出：两个记账者——scheduler extender 和 DRA 调度器——各自都会认为自己拥有同一块 VRAM，而彼此看不见对方的承诺。每个集群选一种模式。

{{< figure src="/images/posts/cncf/1567-does-kubernetes-dra-replace-hami/01-two-pipelines.svg"
    caption="同一份「1/8 张卡」请求的两条路径：左边靠 webhook、extender 和私有 annotation 拼出来，右边由 claims 模型在第一等的 API 对象里表达；但两边最终都必须落到容器内的同一个强制层。" >}}

## 同一块 GPU 切片，旧写法与新写法

这种收敛在 YAML 里最容易看出来，下面两个例子都取自当前的 HAMi DRA 文档。

先从 HAMi 用户写了好多年的形式开始。要一张卡、其中 10 GiB 显存、一半算力：

```
resources:
  limits:
    nvidia.com/gpu: 1
    nvidia.com/gpumem: 10240
    nvidia.com/gpucores: 50
```

在 DRA 模式下这仍然原样可用。webhook 在准入时把它改写成下面这种原生形式，所以没有任何 manifest 需要改动。

下面是同一个请求的原生写法，作为针对 HAMi `DeviceClass` 的 `ResourceClaim`：

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaim
metadata:
  name: gpu-half-claim
spec:
  devices:
    requests:
      - name: gpu
        exactly:
          deviceClassName: hami-core-gpu.project-hami.io
          allocationMode: ExactCount
          count: 1
          capacity:
            requests:
              cores: 50
              memory: "10Gi"
```

Pod 改为引用这个 claim，而不再列资源限额：

```
apiVersion: v1
kind: Pod
metadata:
  name: gpu-test-dra-native
spec:
  containers:
    - name: cuda
      image: nvidia/cuda:13.0.1-base-ubi9
      command: ["sleep", "3600"]
      resources:
        claims:
          - name: gpu
  resourceClaims:
    - name: gpu
      resourceClaimName: gpu-half-claim
  restartPolicy: Never
```

映射是直接的：`nvidia.com/gpu` 变成设备数量，`gpumem` 变成 memory 容量请求，`gpucores` 变成 cores。原生形式更长，但这种啰嗦正是重点。那三行旧写法对调度器是不透明的，这才是 HAMi 需要一个 webhook、一个 extender 和一个 annotation 才能让它生效的原因。`ResourceClaim` 说的是同一件事，但用的是上游调度器能读、RBAC 能守、`kubectl` 能显示的形态，不需要任何私有 annotation 方言。

不管走哪条路，运行中的容器里 `nvidia-smi` 报告的仍然是 10,240 MiB——是被授予的切片而不是物理卡，因为 HAMi-core 还在做它一直在做的同一件事。请求的语言变了，运行时的契约没变。

在给出决策树之前，先看完整的对照：

| 特性 | Device plugin 模式 | DRA 模式 |
| --- | --- | --- |
| **请求语言** | extended resource，不透明整数 | ResourceClaim 的容量请求，typed API |
| **调度决策** | HAMi scheduler extender | 默认 kube-scheduler |
| **分配记录** | 只有 HAMi 能读的 annotation 字符串 | ResourceClaim status，kubectl 与 RBAC 可见 |
| **准入 webhook** | 必需，把 Pod 改道到 extender | 可选，HAMi-DRA 用于翻译遗留 YAML |
| **Kubernetes 版本** | 任意受支持版本 | v1.34+ 且开 feature gate；v1.36 起默认开启 |
| **运行时前提** | 标准容器运行时 | CDI-capable 的 containerd 或 CRI-O，NVIDIA 驱动 440+ |
| **厂商覆盖** | 12+ 设备家族 | NVIDIA 成熟；昇腾、燧原、海光 DCU 在路上 |
| **强制** | HAMi-core（`libvgpu.so`） | 同样的 HAMi-core，未变 |
| **可观测性** | HAMi exporters | DRA monitor，Prometheus 端口 31995 |
| **生产使用里程** | 16 个版本，DaoCloud 上万块 GPU | HAMi-DRA v0.2.1，自 v2.9 起生产可用 |
| **共存** | 绝不在同一集群同时跑两种模式 | 同样的约束 |

## 2026 年中的选型建议

以下是我作为一个既在生产里跑传统流水线、又一直在跟踪 DRA 工作的人的判断：

- **v1.34 或 v1.35 上拿不到 feature gate 权限的托管 Kubernetes，以及任何更老的版本**：毫无疑问用传统模式。这条路有多年的生产里程、[16 个版本](https://www.cncf.io/blog/2026/07/15/hami-becomes-a-cncf-incubating-project/)，背后还有报告 3 倍利用率提升的独立案例研究。
- **混合厂商的加速卡机队**：用传统模式，直到你的芯片有对应的 DRA 驱动。这是 HAMi 最宽的护城河，也是 DRA 最后才会触及的部分。
- **v1.34+ 且你能控制控制平面的 NVIDIA 集群，以及所有 v1.36 上的用户**：现在就在 staging 环境里把 DRA 模式搭起来。从 HAMi-DRA webhook 开始，这样没有任何 manifest 需要改；拿真实的工作负载组合去盯着 `kubectl get resourceclaim`，让结果决定你的生产时间表。你最终会落在一个上游调度器原生就懂的 API 上，而随着优先设备列表这类扩展稳定下来，这种收益会复利。

还有三条诚实的注意事项：可消费容量尚未在上游稳定；k8s-dra-driver 自己的 Helm chart 仍标记为 work in progress；DRA 侧的厂商覆盖只是传统模式的一小部分。这些都没有被藏着；它们都可以用时间修掉，而且两边的行进方向都已经确定——HAMi 2026 路线图把完整适配 DRA 标准列为目标。

Kubernetes 上的 GPU 共享，是在一个「只会数数」的 API 的缝隙里长出来的。DRA 补上了那道缝，HAMi 保留了肌肉，而第一次，请求、调度与强制说着同一种语言。

## 关于作者

Mesut 是一名 DevOps 工程师、CNCF TAG Infrastructure Tech Lead、HAMi 贡献者，常驻德国斯图加特。他的工作在 [GitHub](https://github.com/mesutoezdil) 上可以找到，也可以在 [LinkedIn](https://www.linkedin.com/in/mesut-oezdil/) 上与他联系。

并感谢以下同事在终稿阅读过程中提供的宝贵反馈：Mengxuan Li（HAMi）、Jimmy Song（HAMi）、Sarah Christoff（Linkerd）。

## 参考资料

- Kubernetes 文档，[Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)
- Kubernetes 博客，[Kubernetes v1.34: DRA has graduated to GA](https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/)
- Kubernetes 博客，[Kubernetes v1.34: DRA Consumable Capacity](https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/)
- Kubernetes 文档，[Feature Gates reference](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)
- Kubernetes 文档，[Dynamic Admission Control](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)
- CNCF 博客，[HAMi becomes a CNCF incubating project](https://www.cncf.io/blog/2026/07/15/hami-becomes-a-cncf-incubating-project/)
- Project HAMi，[HAMi 仓库](https://github.com/Project-HAMi/HAMi)
- Project HAMi，[HAMi-core 仓库](https://github.com/Project-HAMi/HAMi-core)
- Project HAMi，[HAMi-DRA 仓库](https://github.com/Project-HAMi/HAMi-DRA)
- Project HAMi，[k8s-dra-driver 仓库](https://github.com/Project-HAMi/k8s-dra-driver)
- HAMi 文档，[How to use HAMi DRA](https://project-hami.io/docs/installation/how-to-use-hami-dra)

---

## 总结

- **问题的正确切分方式**是把 HAMi 拆成「表达」与「强制」：DRA 接管表达（按比例切分的请求、设备属性、调度记账），HAMi-core 保住强制（CUDA/NVML 拦截）。把两者当成替代关系，就会得出错误结论。
- **可消费容量是分水岭**：没有它，DRA 只有「多个 Pod 共享同一份分配」；有了它，才有「独立 claim 各自记账一块切片」，也就是 HAMi 一直在做的模型。
- **版本门槛要按 gate 看，而不是按 DRA 的 GA 看**：核心 DRA v1.34 GA、v1.35 默认开启，但 `DRAConsumableCapacity` 到 v1.36 才 beta 默认开。v1.34/v1.35 上需要控制平面开 gate，这基本把无权限改 API server 参数的托管集群排除在外。
- **HAMi-DRA 的长期价值是解耦**：产出标准 `ResourceClaim` 之后，Volcano、KAI Scheduler 等不需要任何 HAMi 专用集成；代价是放弃了自带调度器带来的拓扑感知放置能力。
- **软件强制有明确天花板**：静态链接驱动、`CUDA_DISABLE_CONTROL`、容器套容器都能绕过 `libvgpu.so`；对抗性多租户应上 MIG，协作型团队共享昂贵卡时 1 MiB / 1% 的粒度更划算。
- **最大的实施陷阱是模式互斥**：DRA 模式与传统 device plugin 模式不能同集群共存，因为两个记账者都认为自己拥有同一块 VRAM。选模式是一个集群级的决定，不是一次灰度发布。
