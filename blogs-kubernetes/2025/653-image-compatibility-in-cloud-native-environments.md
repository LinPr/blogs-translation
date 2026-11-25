# 云原生环境中的镜像兼容性

> 原文标题：Image Compatibility In Cloud Native Environments
> 原文链接：https://kubernetes.io/blog/2025/06/25/image-compatibility-in-cloud-native-environments/
> 发布日期：2025-06-25
> 原文作者：Chaoyi Huang（Huawei）、Marcin Franczyk（Huawei）、Vanessa Sochat（Lawrence Livermore National Laboratory）

---

## 核心要点

- OCI 定义了镜像的格式标准，却一直没有定义「这个镜像需要什么样的宿主机」——内核版本、驱动、内核模块、MPI/EFA 这类依赖只能靠文档口口相传。
- 解决方案是把兼容性要求写成一份 **OCI artifact**，用 `oras attach` 挂到镜像上；registry 只需支持 OCI artifact，不必理解这种自定义类型。
- artifact 的 schema 只有四层：`version` 加一组 `compatibilities`，每项含 `rules`（NodeFeatureGroup）、可选的 `weight`、`tag`、`description`。
- 校验侧用 `nfd compat validate-node --image <image-url>`，通过 referrers API 自动发现挂载的 artifact，再拿节点上 NFD 上报的 features 逐条比对。
- 这套能力已经落在 **Node Feature Discovery** 里，客户端在集群内外都能跑，不绑定 Kubernetes。
- 目前只是起点：兼容性还没接入调度器，DRA 的 ResourceSlice 也没有表达「降级设备」。

## 导读

在电信、HPC 与 AI 集群里，「镜像能不能在这台机器上跑」通常靠运维的经验判断：GPU 驱动版本、内核是否编了某个模块、有没有 VFIO 支持。这类要求既不在 Dockerfile 里，也不在 Helm chart 里，一旦换云、换 OS 发行版就会踩坑。这篇文章介绍 Open Container Initiative Image Compatibility 工作组的思路，以及它在 Kubernetes Node Feature Discovery 中的落地形态——把要求写成一份可机读的 artifact 挂在镜像旁边，让「适配性」变得可发现、可编程、可在部署前自动验证。读完你能照着命令跑通一次完整流程。

---

在电信、高性能计算或 AI 计算这类要求系统长期可靠运行、并满足严格性能指标的行业里，容器化应用往往需要特定的操作系统配置或硬件存在。要求使用特定版本的内核、其配置、设备驱动或系统组件，是常见做法。尽管已经存在[开放容器倡议（OCI）](https://opencontainers.org/)——一个为容器镜像制定标准与规范的治理社区——这类兼容性要求的表达方式一直是个空白。解决这个问题的需求催生了不同的提案，并最终在 Kubernetes 的 [Node Feature Discovery（NFD）](https://kubernetes-sigs.github.io/node-feature-discovery/stable/get-started/index.html)中形成了实现。

[NFD](https://kubernetes-sigs.github.io/node-feature-discovery/stable/get-started/index.html) 是一个开源的 Kubernetes 项目，能自动探测并上报集群节点的[硬件与系统特征](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/usage/customization-guide.html#available-features)。这些信息帮助用户把工作负载调度到满足特定系统要求的节点上，对存在严格硬件或操作系统依赖的应用尤其有用。

> 💡 **译注**：为什么这件事必须由镜像作者来声明，而不是由平台方枚举？因为依赖关系是**双向**的：容器里的某个库要求宿主机驱动落在某个版本区间内，而这个区间只有库的维护者知道。平台方即使采集了全量节点特征，也无从判断「CUDA 12.4 需要 >= 550 的驱动」这种领域知识。把要求写在镜像旁边，等于让最了解约束的人做声明，平台只负责比对——这也是 OCI artifact 而不是新增 Pod 字段的原因：它对集群完全透明。

## 为什么需要镜像兼容性规范

### 容器与宿主机 OS 之间的依赖

容器镜像构建在基础镜像之上，基础镜像提供一个最小运行时环境，通常是一套精简的 Linux userland，也可能是完全空的或 distroless 的。当应用需要宿主机操作系统的某些能力时，兼容性问题就出现了。这些依赖有多种表现形式：

- **驱动**：
  宿主机驱动版本必须落在容器内某个库版本支持的区间内，否则会出现兼容性问题。例子包括 GPU 与网络驱动。
- **库或软件**：
  容器必须携带某个特定版本或版本区间的库或软件，才能在环境中以最优状态运行。高性能计算领域的例子有 MPI、EFA、Infiniband。
- **内核模块或特性**：
  必须存在特定的内核特性或模块。例子包括支持 write-protected huge page faults，或存在 VFIO。
- 以及其他……

虽然 Kubernetes 中的容器是这类需求最可能的抽象单元，但兼容性的定义还可以进一步扩展到其他容器技术（如 Singularity），以及其他 OCI artifact（例如来自 spack binary cache 的二进制文件）。

### 多云与混合云的挑战

容器化应用会被部署到各种 Kubernetes 发行版和云厂商环境中，而不同的宿主机操作系统会带来兼容性挑战。这些系统往往必须在工作负载部署之前就预先配置好，或者干脆是不可变的。例如，不同云厂商会采用不同的操作系统：

- **RHCOS/RHEL**
- **Photon OS**
- **Amazon Linux 2**
- **Container-Optimized OS**
- **Azure Linux OS**
- 以及其他……

每个 OS 都有各自的内核版本、配置与驱动，对需要特定能力的应用来说，兼容性因此成为一个不轻松的问题。必须能够快速评估一个容器是否适合在某个特定环境中运行。

### 镜像兼容性倡议

[Open Containers Initiative Image Compatibility](https://github.com/opencontainers/wg-image-compatibility) 工作组曾努力推动为镜像兼容性元数据引入一套标准。一套兼容性规范能让容器作者声明所需的宿主机 OS 特性，使兼容性要求变得可发现、可编程。在 Kubernetes Node Feature Discovery 中实现的这套规范，就是讨论中的提案之一。它的目标是：

- **定义一种在 OCI 镜像 manifest 中表达兼容性的结构化方式。**
- **支持在镜像仓库中把兼容性规范与容器镜像并存。**
- **允许在调度容器之前对兼容性做自动校验。**

这一概念此后已在 Kubernetes Node Feature Discovery 项目中实现。

### 在 Node Feature Discovery 中的实现

该方案通过 NFD 的 features 与 [NodeFeatureGroup](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/usage/custom-resources.html#nodefeaturegroup) API，把兼容性元数据集成进 Kubernetes。这个接口让用户能够基于暴露出来的硬件与软件特征，把容器匹配到节点上，从而实现智能调度与工作负载优化。

### 兼容性规范

兼容性规范是一份结构化的兼容性对象列表，其中每个对象包含 *[Node Feature Groups](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/usage/custom-resources.html#nodefeaturegroup)*。这些对象定义镜像的要求，并支撑针对宿主节点的校验。特性要求通过 NFD 项目的[可用特性列表](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/usage/customization-guide.html#available-features)来描述。schema 结构如下：

- **version**（string）—— 指定 API 版本。
- **compatibilities**（对象数组）—— 兼容性集合列表。
  - **rules**（对象）—— 指定用于定义镜像要求的 [NodeFeatureGroup](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/usage/custom-resources.html#nodefeaturegroup)。
  - **weight**（int，可选）—— 节点亲和性权重。
  - **tag**（string，可选）—— 分类标签。
  - **description**（string，可选）—— 简短描述。

一个示例可能如下所示：

```
version: v1alpha1
compatibilities:
- description: "My image requirements"
  rules:
  - name: "kernel and cpu"
    matchFeatures:
    - feature: kernel.loadedmodule
      matchExpressions:
        vfio-pci: {op: Exists}
    - feature: cpu.model
      matchExpressions:
        vendor_id: {op: In, value: ["Intel", "AMD"]}
  - name: "one of available nics"
    matchAny:
    - matchFeatures:
      - feature: pci.device
        matchExpressions:
          vendor: {op: In, value: ["0eee"]}
          class: {op: In, value: ["0200"]}
    - matchFeatures:
      - feature: pci.device
        matchExpressions:
          vendor: {op: In, value: ["0fff"]}
          class: {op: In, value: ["0200"]}
```

### 用于节点校验的客户端实现

为简化兼容性校验，我们实现了一个[客户端工具](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/reference/node-feature-client-reference.html)，可以基于镜像的兼容性 artifact 对节点进行校验。在这个流程中，镜像作者会生成一个兼容性 artifact，并通过 referrers API 在 registry 中指向它所描述的镜像。当需要评估某个镜像与某台主机的匹配程度时，工具可以发现该 artifact，并在部署之前验证镜像与节点的兼容性。该客户端既能校验 Kubernetes 集群内部的节点，也能校验集群外部的节点，从而把这个工具的用途扩展到超出单一 Kubernetes 场景。

下图是 artifact 的附着与校验链路：

{{< figure src="/images/posts/kubernetes/653-image-compatibility-in-cloud-native-environments/01-artifact-flow.svg"
    caption="镜像本身不被修改，兼容性要求作为独立的 OCI artifact 通过 referrers API 挂在镜像旁；校验时 nfd client 先发现 artifact 拿到 rules，再与节点上 NFD 上报的 features 逐条比对，因此同一份 artifact 在集群内外都可用。" >}}

未来，镜像兼容性可能在基于镜像兼容性要求创建特定工作负载 profile 方面扮演关键角色，帮助实现更高效的调度。此外，它还可能在一定程度上支持节点的自动配置，进一步优化资源分配，并确保专用工作负载的无缝部署。

### 使用示例

1. **定义镜像兼容性元数据**

   一个[容器镜像](/docs/concepts/containers/images/)可以带上元数据，描述它基于节点上发现的特征（例如内核模块或 CPU 型号）所提出的要求。本文前面给出的兼容性规范示例就演示了这一用例。
2. **把 artifact 附着到镜像上**

   镜像兼容性规范以 OCI artifact 的形式存储。你可以用 [oras](https://oras.land/) 工具把这份元数据附着到容器镜像上。registry 只需支持 OCI artifact，不需要支持任意类型。注意容器镜像与 artifact 必须存放在同一个 registry 中。使用以下命令把 artifact 附着到镜像：

   ```
   oras attach \
   --artifact-type application/vnd.nfd.image-compatibility.v1alpha1 <image-url> \ 
   <path-to-spec>.yaml:application/vnd.nfd.image-compatibility.spec.v1alpha1+yaml
   ```
3. **校验镜像兼容性**

   附着兼容性规范之后，你可以校验某个节点是否满足该镜像的要求。这项校验可以用 [nfd client](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/reference/node-feature-client-reference.html) 完成：

   ```
   nfd compat validate-node --image <image-url>
   ```
4. **读取客户端的输出**

   最后，你可以读取该工具生成的报告，或者用你自己的工具基于生成的 JSON 报告采取行动。

## 结论

通过 Node Feature Discovery 把镜像兼容性引入 Kubernetes，凸显了在云原生环境中处理兼容性问题日益增长的重要性。这只是一个开始，因为还需要更多工作才能把兼容性集成进 Kubernetes 内外的工作负载调度。不过，随着这项能力进入 Kubernetes，关键任务负载现在可以更高效地定义并校验宿主机 OS 要求。展望未来，Kubernetes 生态内对兼容性元数据的采用，将显著提升专用容器化应用的可靠性与性能，确保它们满足电信、高性能计算等行业的严格要求，或任何需要特殊硬件或宿主机 OS 配置的环境。

## 参与进来

如果你有兴趣参与 Image Compatibility API 与工具的设计和开发，欢迎加入 [Kubernetes Node Feature Discovery](https://kubernetes-sigs.github.io/node-feature-discovery/v0.17/contributing/) 项目。我们始终欢迎新的贡献者。

---

## 总结

- **补的是 OCI 规范的一块空白**：OCI 管镜像长什么样，不管镜像需要什么样的宿主。兼容性元数据把这条隐性约束变成显式声明，与镜像同仓存放、随镜像一起分发。
- **实现成本极低**：不需要新 registry 能力，只要支持 OCI artifact 与 referrers API；用 `oras attach` 一条命令挂上去，`nfd compat validate-node` 一条命令验证回来。
- **schema 的表达力来自 NodeFeatureGroup 已有词汇**，因此不用为兼容性另造一套特性模型——内核模块、CPU 型号、PCI 设备都直接复用 NFD 的 feature 命名，`matchAny` 还支持「满足其一即可」的柔性要求。
- **注意 `weight` 与 `tag` 的定位**：前者是节点亲和性权重，用来在都兼容的节点之间做偏好排序；后者是分类标签，方便按场景筛选。两者都不改变「兼容 / 不兼容」的判定。
- **边界要清楚**：目前它只做「部署前校验」，不会自动让调度器避开不兼容节点，也没有在 DRA 的 ResourceSlice 里表达性能降级。生产上仍需配合亲和性与准入策略把校验结果用起来。
