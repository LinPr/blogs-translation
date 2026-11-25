# 蚂蚁集团安全科技的 Nydus 与 Dragonfly 镜像加速实践

> 原文标题：Ant Group security technology’s Nydus and Dragonfly image acceleration practices
> 原文链接：https://www.cncf.io/blog/2023/05/01/ant-group-security-technologys-nydus-and-dragonfly-image-acceleration-practices/
> 发布日期：2023-05-01
> 原文作者：Dragonfly maintainers

---

## 核心要点

- ZOLOZ 的 AI 推理镜像体积远超一般应用（PyTorch 1.13.1 + CUDA 11.6 + cuDNN 8 的镜像 4.92GB，对比 CentOS:latest 仅约 234MB），冷启动经常要几分钟，成为迭代与扩容的硬瓶颈。
- 基础镜像从 CentOS 7 换成 AnolisOS 8 并精简工具链后，体积从 1.63GB 降到 300MB；配合 BuildKit 的层缓存与多阶段并行构建，构建时间从 180s 降到 130s。
- Nydus 把镜像切成 chunk 并扁平化元数据，实现 chunk 级去重：以基础镜像作为「chunk 字典」，新镜像只需上传增量块，Push 时间从 60s 降到 1s。
- RAFSv6 走内核态 EROFS + FS-Cache，避免 FUSE 用户态频繁陷入内核的开销；测试中 WordPress 端到端启动从 11.7s 降到 4.66s，Java Hello bench 从 9.2s 降到 2.97s。
- Dragonfly 的 P2P 分发让大规模并发拉取不再回源打爆仓库：1GB 随机文件、50 并发场景下完成时间从 145s 降到 65s；大规模场景下 Dragonfly + Nydus 相比 OCIv1 可节省 90% 以上的容器启动时间。
- 端到端效果（3GB 镜像）：构建 180s→130s、推送 60s→1s、节点调度 506s→56s、拉取 4分15秒→560ms；该方案已在阿里云与 AWS 稳定运行三个月。

## 导读

这是一篇少见的「把每个环节的耗时都摆出来」的工程实践文章。ZOLOZ 的问题很具体：AI 算法镜像大、推送慢、拉取慢、节点启动慢，四个环节叠起来让一次迭代要几十分钟。文章按这四个环节逐一给出对策——精简基础镜像、chunk 级去重、按需加载、P2P 分发与 ContainerOS——最后用一张表把端到端耗时对齐。读它的价值不在于照抄工具，而在于看清「镜像加速」不是一个点上的优化，而是构建、分发、启动三段各自都有独立杠杆，且杠杆之间会互相放大。

---

## 引言

[ZOLOZ](https://www.zoloz.com/) 是蚂蚁集团旗下的全球安全与风险管理平台。通过生物识别、大数据分析和人工智能技术，ZOLOZ 为用户和机构提供安全、便捷的安全与风险管理解决方案。ZOLOZ 已为中国、印度尼西亚、马来西亚、菲律宾等 14 个国家和地区的 70 多家合作伙伴提供安全与风险管理技术支持，覆盖金融、保险、证券、信贷、电信和公共服务等领域，服务用户超过 12 亿。

随着 Kubernetes 与云原生的爆发，ZOLOZ 的应用开始以容器化方式大规模部署在公有云上。ZOLOZ 应用镜像长期维护和更新，层数与整体体积都达到了很大规模（数百 MB 到数 GB）。尤其是 ZOLOZ 的 AI 算法推理应用，其基础镜像体积远大于一般应用镜像（Docker Hub 上 PyTorch/PyTorch:1.13.1-CUDA 11.6-cuDNN 8-Runtime 为 4.92GB，而 CentOS:latest 只有约 234MB）。对容器冷启动而言——也就是本地没有镜像时，需要先从 registry 下载镜像才能创建容器——生产环境中冷启动经常要几分钟，而且随着规模增大，registry 可能因集群内网络拥塞而无法快速下载镜像。这样的大镜像给应用更新和扩容带来了很多挑战。随着公有云上容器化的持续推进，ZOLOZ 应用主要面临三个挑战：

1. 算法镜像大，推送到云端镜像仓库耗时很久。开发过程中在测试环境验证时，开发者往往希望快速迭代、快速验证，但每次改一个分支、发布验证都要几十分钟，效率很低。
2. 拉取算法镜像耗时长，集群扩容时大量拉取镜像文件容易把集群网卡打满，影响业务正常运行。
3. 集群机器启动耗时长，难以满足流量突增和弹性自动扩缩容的需求。

虽然尝试过各种折中方案，但这些方案都有各自的不足。现在，蚂蚁集团、阿里云、字节跳动等多个技术团队协作，开发出了一套在公有云上更通用、改造成本低、性能好的方案，目前看来是一个理想解。

## 术语

OCI：Open Container Initiative，Linux 基金会项目，由 Docker 于 2015 年 6 月发起，目标是设计操作系统级虚拟化（最重要的是 Linux 容器）的开放标准。

OCI Manifest：遵循 OCI Image Spec 的产物。

BuildKit：Docker 出品的新一代构建工具，效率更高、不依赖 Dockerfile、更适合云原生应用。

镜像（Image）：本文中的镜像指 OCI Manifest，包括 Helm Chart 等其他 OCI Manifest。

镜像仓库（Image Repository）：按 OCI Distribution Spec 实现的产品仓库。

ECS：由 CPU、内存和云盘组成的资源集合，每类资源在逻辑上对应数据中心里的一台计算硬件实体。

ACR：阿里云的镜像仓库服务。

ACK：阿里云容器服务 Kubernetes 版，提供高性能、可扩展的容器应用管理能力，支持企业级容器化应用的全生命周期管理。

ACI：Ant Continuous Integration，蚂蚁集团研发效率体系下以流水线为中心的 CI/CD 效率产品。通过智能化的自动构建、测试和部署，提供基于代码流的轻量级持续交付方案，提升团队开发的工作效率。

Private Zone：基于 Virtual Private Cloud（VPC）环境的私有 DNS 服务，允许把私有域名映射到一个或多个自定义 VPC 内的 IP 地址。

P2P：点对点技术。P2P 网络中的一个 Peer 从服务器下载数据后，也可以充当服务器供其他 Peer 下载。大量节点同时下载时，后续节点不必再从服务器获取数据，从而减轻服务器压力。

Dragonfly：基于 P2P 技术的文件分发与镜像加速系统，是云原生架构下镜像加速领域的标准方案与最佳实践，现由云原生计算基金会（CNCF）托管，为孵化级项目。

Nydus：Dragonfly 镜像加速框架的子项目，提供容器镜像的按需加载，生产环境中每天支撑数百万次加速镜像的容器创建。相比 OCIv1，它在启动性能、镜像空间优化、端到端数据一致性和内核级支持等方面都有明显优势。

LifseaOS：阿里云面向容器场景推出的轻量、快速、安全、镜像原子化管理的容器优化操作系统。相比传统操作系统，软件包数量减少 60%，镜像体积减少 70%，首次启动时间从 1 分钟以上降到 2 秒左右。它支持镜像只读与 OSTree 技术、OS 镜像的版本化管理，并能以镜像级别的方式更新操作系统上的软件包或修复配置。

## 解决方案

### 1：镜像体积大

#### 减小基础镜像体积

基础 OS 从 CentOS 7 换成 AnolisOS 8，并精简维护工具的安装。默认只安装必需工具清单（基础维护工具、运行时依赖、日志清理、安全基线等），同时简化安全加固的配置。基础镜像从 1.63GB 降到 300MB。

AnolisOS 仓库：<https://hub.docker.com/r/openanolis/anolisos/tags>

#### Dockerfile 优化

通过 Dockerfile 编写约束、镜像检查等手段，减少不必要的构建资源和构建时间。

Dockerfile 最佳实践：<https://docs.docker.com/develop/develop-images/dockerfile_best-practices/>

#### 并行构建与构建缓存

蚂蚁的构建中心使用 Nydus 社区优化版的 [BuildKit](https://github.com/moby/buildkit/blob/master/docs/nydus.md)，支持层级别缓存。之前的构建产物会被准确引用并缓存；对于 Multistage 类型的 Dockerfile，BuildKit 可以让不同 stage 并行执行。

### 2：推送镜像慢

#### 使用 Nydus 镜像做块级数据去重

在传统 OCI 镜像里，不同镜像之间可共享的最小单位是镜像中的 layer，去重效率非常低。层与层之间可能存在大量重复数据，即使只有微小差异也会被当作不同的层。按照 OCI Image Spec 中对删除文件和硬链接的设计，可能出现上层已删除、但下层仍然存在并被包含进镜像的文件。此外，OCI Image 用 tar+gzip 格式表达镜像中的层，而 tar 格式并不区分归档条目的顺序，这带来一个问题：用户在不同机器上构建同一个镜像，可能因为文件系统不同而得到不同的镜像，但几个不同镜像的实质内容其实完全一致，于是上传和下载的数据量急剧增加。

关于 OCIv1 的问题与 OCIv2 提案：<https://hackmd.io/@cyphar/ociv2-brainstorm>

Nydus 镜像文件被切分为文件 chunk，元数据层被扁平化（去掉中间层）。每个 chunk 在镜像里只保存一次，并且可以指定一个基础镜像作为其他 Nydus 镜像的 chunk 字典。基于 chunk 级去重，它能在不同镜像之间提供低成本的数据去重能力，大幅减少镜像上传和下载的数据量。

{{< figure src="/images/posts/cncf/391-ant-group-security-technologys-nydus-and-dragonfly-image-acceleration-practices/02-chunk-dedup.svg"
    caption="chunk 级去重的效果：Image 1 作为 chunk 字典时，Image 2 只有新增的 4 个 chunk 需要构建和上传，其余块直接复用。" >}}

如上图所示，Nydus 镜像 1 与镜像 2 拥有相同的数据块 B2、C、E1、F。镜像 2 新增了 E2、G1、H1、H2。如果镜像仓库里已存在镜像 1，镜像 2 就可以基于镜像 1 构建，只需要在一层里构建 E2、G1、H1、H2，上传时也只需要把这个层推到镜像仓库。这样就实现了「只上传和拉取文件差异」的效果，缩短了开发周期。

#### 直接构建 Nydus 镜像

目前大多数加速镜像的落地场景中，加速镜像的生产都是基于镜像转换的。眼下有两种 Nydus 转换方案：

##### i. 仓库侧转换

传统镜像构建并推送到镜像仓库后，触发镜像仓库的转换动作完成镜像转换。这种方式的缺点是构建和转换往往在不同机器上完成：镜像构建推送后要拉到转换机，输出还要再推回镜像仓库，多出一整个镜像流转过程，延迟很高。同时它还会占用镜像仓库的网络资源。在加速镜像转换完成之前，应用部署无法享受加速效果，仍然需要拉取整个镜像。

##### ii. 双版本构建

传统镜像构建完成后，直接在本地构建机上转换。为了提升效率，每一层构建完成后就可以立刻开始该层的转换，这能显著降低生成加速镜像的延迟。用这种方式，不必等传统镜像上传完成就能开始转换；而且因为是本地转换，相比方案 i 还能省下转换机与镜像仓库之间的传输开销。如果基础镜像对应的加速镜像不存在，就执行转换；如果已存在就可以跳过拉取——但不可避免的是，推送始终需要双份数据。

##### iii. 直接构建

相比上面两种基于转换的方案，直接构建 Nydus 加速镜像在产出上优势明显。第一，基于 OCI 的镜像构建明显慢于 Nydus 镜像构建。第二，转换是事后行为，多少存在延迟。第三，两种方案都有额外的数据传输。而直接构建步骤更少、更快，也更省资源。

可以看到，构建加速镜像的步骤和数据传输量都显著减少。构建完成后就能直接享受加速镜像的能力，应用部署速度可以大幅提升。

### 3：容器启动慢

#### Nydus 镜像按需加载

镜像数据的实际使用率非常低。例如 [CERN 的论文](https://indico.cern.ch/event/567550/papers/2627182/files/6153-paper.pdf) 提到，一般镜像只有 6% 的内容被真正用到。按需加载的目的是让容器运行时能从 Blob 中的镜像层里选择性地下载和解压文件，但 [OCI](https://github.com/opencontainers/image-spec/)/[Docker](https://github.com/moby/moby/blob/master/image/spec/v1.2.md) 镜像规范把所有镜像层打包成一个 tar 或 tar.gz 归档。这意味着即使只想解出单个文件，也必须扫描整个 Blob；如果镜像用 gzip 压缩，解出特定文件就更困难了。

[RAFS 镜像格式](https://d7y.io/blog/2022/06/06/evolution-of-nydus/)是 Nydus 提出的一种归档压缩格式。它把容器镜像文件系统的数据（Blobs）与元数据（Bootstrap）分离，使原始镜像层只存储文件的数据部分。进一步地，文件按一定粒度切成 chunk，对应的 chunk 数据存放在各层的 Blob 中。用 chunk 粒度既细化了去重粒度，也让层与层、镜像与镜像之间更容易共享数据，还更容易实现按需加载。原始镜像层只存文件的数据部分（即 Blob 层），Blob 层存放 chunk 文件，也就是文件数据的切块。比如一个 10MB 的文件可以切成 10 个 1MB 的块，每个 chunk 的偏移记录在索引里。当需要请求文件的部分数据时，容器运行时可以结合 OCI/Docker 镜像仓库规范支持的 HTTP Range Request，选择性地从镜像仓库获取，从而省下不必要的网络开销。关于 Nydus 镜像格式的更多细节，请参考 [Nydus Image Service 项目](https://github.com/dragonflyoss/image-service)。

元数据与 chunk 索引组合起来形成 Meta 层（Bootstrap），它就是所有镜像层叠加后容器能看到的整个文件系统结构，包括目录树结构、文件元数据、chunk 信息（块大小与偏移，以及每个文件的文件名、文件类型、属主等元数据）。有了 Meta，就能在不扫描整个归档文件的情况下解出所需文件。此外，Meta 层包含一棵哈希树以及每个 chunk 数据块的哈希，保证整个文件树可以在运行时校验；校验整个 Meta 层的签名，就能发现运行时的数据是否被篡改。

Nydus 默认使用用户态文件系统实现 [FUSE](https://www.kernel.org/doc/html/latest/filesystems/fuse.html) 来实现按需加载。用户态的 Nydus daemon 进程把 Nydus 镜像挂载点挂成容器的 RootFS 目录。当容器产生 `read(fd, count)` 这类文件系统 IO 时，内核态 FUSE 驱动把请求加入处理队列；用户态 Nydus daemon 通过 FUSE Device 读取并处理请求，从远端 Registry 拉取对应数量的 Chunk 数据块，最后通过内核态 FUSE 回复给容器。Nydus 还实现了一层本地缓存，已从远端拉取的 chunk 会被解压并缓存在本地。缓存可以在镜像之间按层共享，也可以按 chunk 粒度共享。

{{< figure src="/images/posts/cncf/391-ant-group-security-technologys-nydus-and-dragonfly-image-acceleration-practices/01-ondemand-loading.svg"
    caption="Nydus 的按需加载链路：容器发起一次 read() 后，用户态 Nydus daemon 通过 FUSE 拿到请求，按元数据索引算出缺失的 chunk，再用 HTTP Range 只从 registry 拉取这些块，并解压缓存在本地。" >}}

使用 Nydus 做镜像加速后，不同应用的启动时间都有了质的飞跃，应用能在很短时间内启动，满足云上快速扩缩容的要求。

#### 只读文件系统 EROFS

当容器镜像里文件很多时，频繁的文件操作会产生大量 FUSE 请求，导致内核态与用户态之间频繁上下文切换，形成性能瓶颈。基于内核态 EROFS 文件系统（源自 Linux 4.19），Nydus 做了一系列改造与增强，把它的能力扩展到镜像场景，最终形成了内核态容器镜像格式 Nydus RAFS（Registry Acceleration File System）v6。相比之前的格式，它具有块数据对齐、元数据更简洁、高可扩展性和高性能等优势。当所有镜像数据都已下载到本地时，FUSE 用户态方案会导致访问文件的进程频繁陷入用户态，并涉及内核态与用户态之间的内存拷贝。为此，Nydus 支持 EROFS over FS-Cache 方案（Linux 5.19-rc1）：用户态 Nydusd 直接把下载到的 chunk 写入 FS-Cache 缓存；容器访问数据时可以通过内核态 FS-Cache 直接读取，不再陷入用户态。在容器镜像场景下，这带来了几乎无损的性能与稳定性，优于 FUSE 用户态方案，可与原生文件系统（不做按需加载）相当。

|  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- |
|  | OCI | Fuse + rafsv5 | Fuse + rafsv6 | Fscache + rafsv6 | Fscache + rafsv6 + opt patch |
| e2e startup wordpress | 11.704s, 11.651s, 11.330s | 5.237s, 5.489s, 5.337s | 5.094s, 5.382s, 5.314s | 10.167s, 9.999s, 9.884s | 4.659s, 4.541s, 4.658s |
| e2e startup Hello bench java | 9.2186s, 8.9132s, 8.8412s | 2.8325s, 2.7671s, 2.7671s | 2.7543s, 2.8104, 2.8692s | 4.6904s, 4.7012s, 4.6654s | 2.9691s, 3.0485s, 3.0294s |

目前 Nydus 已在构建、运行和内核态（Linux 5.19-rc1）支持该方案。详细用法请参考 [Nydus EROFS FS-Cache 用户指南](https://github.com/dragonflyoss/image-service/blob/master/docs/nydus-fscache.md)。如果想进一步了解 Nydus 在内核态的实现细节，可以参考 [Nydus 镜像加速：内核的演进之路](https://d7y.io/blog/2022/06/06/evolution-of-nydus/)。

> 💡 **译注**：为什么表格里「Fscache + rafsv6」一度比「Fuse + rafsv6」还慢？因为 FS-Cache 方案的收益要在数据已经落进缓存之后才体现，首次启动仍要走完整的下载与填充路径，早期版本的填充逻辑没有优化，反而多了开销。最后一列的 `opt patch` 正是补上了填充路径的优化，才让内核态方案真正快过 FUSE。这也解释了为什么「按需加载」的性能评估必须区分首启与二次启动。

#### Dragonfly P2P 加速镜像下载

镜像仓库服务和底层存储都有带宽与 QPS 限制。如果只依赖服务端提供的带宽和 QPS，很容易满足不了需求。因此需要引入 P2P 来缓解服务端压力，从而满足大规模并发拉取镜像的需求。在需要大规模拉取镜像的场景中，使用 Dragonfly + Nydus 相比使用 OCIv1 可以节省 90% 以上的容器启动时间。

使用 Nydus 后启动时间更短，是因为镜像的懒加载特性——Pod 只需拉取很小一部分元数据就能启动。在大规模场景下，Dragonfly 回源的镜像数量非常少。而在 OCIv1 场景下，所有镜像拉取都需要回源，因此使用 Dragonfly 后的回源峰值与回源流量都远小于 OCIv1 场景。而且使用 Dragonfly 后，随着并发增加，回源峰值和流量并不会显著上升。

|  |  |  |  |
| --- | --- | --- | --- |
| 1GB 随机文件测试 | | | |
| 并发数 | OCI 镜像完成时间 | Nydus+Dragonfly 镜像完成时间 | 性能提升比例 |
| 1 | 63s | 41s | 53% |
| 5 | 63s | 51s | 23% |
| 50 | 145s | 65s | 123% |

### 4：集群扩容慢

#### ACR 镜像仓库全球同步

为满足客户对高质量体验的需求和数据合规要求，ZOLOZ 在全球多个站点部署在云上。借助 ACR 镜像仓库的跨境同步加速，全球多个区域之间完成同步，提升容器镜像的分发效率。镜像上传与下载都在本地数据中心内完成，因此即使在网络条件较差的国家，也能像在本地数据中心一样部署，真正实现应用在全球范围内的一键部署。

#### 使用 ContainerOS 实现高速启动

借助云原生，客户可以快速扩展资源规模，并利用弹性降低成本。在云上，虚拟机需要快速扩容并加入集群。ContainerOS 简化了 OS 启动流程，并预装了集群管理组件所需的容器镜像，减少节点启动时因拉取镜像而消耗的时间，大幅提升 OS 启动速度，缩短 ACK 链路中的节点扩容时间。ContainerOS 的优化方式如下：

- ContainerOS 简化 OS 启动流程以有效缩短启动时间。ContainerOS 定位为运行在云上虚拟机中的操作系统，不涉及太多硬件驱动。因此 ContainerOS 把必需的核态驱动模块改为内建（built-in）模式；此外还去掉了 initramfs，udev 规则也被大幅简化，从而显著提升 OS 启动速度。例如在 ecs.g7.large ECS 实例上，LifseaOS 的首次启动时间约为 2 秒，而 Alinux3 需要 1 分钟以上。
- ContainerOS 预装集群管理组件所需的容器镜像，以减少节点启动时因拉取镜像而消耗的时间。ECS 节点启动完成后，还需要拉取一些组件容器镜像，它们负责在 ACK 场景中完成一些基础工作。例如 Terway 组件负责网络，节点必须等 Terway 组件容器就绪后才能进入 ready 状态。由于网络拉取的长尾效应会带来很大时间消耗，提前在 OS 中预装该组件就能直接从本地目录获取，避免从网络拉取镜像的耗时。
- ContainerOS 还结合 ACK 控制链路优化，提升节点弹性性能。

最后，我们统计了一个空的 ACK 节点池扩容的端到端 P90 耗时——从发出扩容请求开始计时，到 90% 的节点进入 ready 状态为止——并与 CentOS 和 [Alinux2 Optimized-OS](https://www.alibabacloud.com/help/en/container-service-for-kubernetes/latest/containeros-overview) 方案做了对比。ContainerOS 的性能优势明显。

## 整体方案

1. 通过使用精简的基础镜像并遵循 Dockerfile 规范，减小镜像体积。
2. 利用蚂蚁提供的 BuildKit 做多阶段与并行镜像构建，并用缓存加速重复构建。在直接构建 Nydus 加速镜像时，通过分析镜像间的重复内容进行去重，只把不同的块上传到远端镜像仓库。
3. 利用 ACR 的全球加速同步能力，把镜像分发到全球不同仓库，加快拉取速度。
4. 使用 Dragonfly P2P 网络加速 Nydus 镜像块的按需拉取。
5. 在节点上使用 ContainerOS 操作系统，同时提升 OS 与镜像的启动速度。

{{< figure src="/images/posts/cncf/391-ant-group-security-technologys-nydus-and-dragonfly-image-acceleration-practices/03-end-to-end.svg"
    caption="端到端四个阶段的耗时变化：构建、推送、节点调度、镜像拉取，每个阶段的优化手段各不相同，但收益会叠加。" >}}

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
| 耗时（以 3GB 镜像为例） | 构建镜像 | 推送镜像 | 调度节点 | 拉取镜像 |
| 改造前 | 180s | 60s | 506s | 4m15s |
| 改造后 | 130s | 1s | 56s | 560ms |

\* 调度节点：指在阿里云上创建 ECS 实例到节点加入 K8s 集群并变为 Ready 的时间。得益于 ContainerOS 的优化，这个时间大幅缩短。

通过对整个研发流程中各个阶段做极致优化，我们发现优化之后研发效率与线上稳定性都有了质的提升。目前整套方案已在阿里云和 AWS 上线，并稳定运行三个月。未来将由云厂商提供标准部署环境，以满足更多类型业务场景的需求。

## 使用指南

### Dragonfly 安装

```
$ helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/
$ helm install --wait --timeout 10m --dependency-update --create-namespace --namespace dragonfly-system dragonfly dragonfly/dragonfly --set dfdaemon.config.download.prefetch=true,seedPeer.config.download.prefetch=true
NAME: dragonfly
LAST DEPLOYED: Fri Apr  7 10:35:12 2023
NAMESPACE: dragonfly-system
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
1. Get the scheduler address by running these commands:
  export SCHEDULER_POD_NAME=$(kubectl get pods --namespace dragonfly-system -l "app=dragonfly,release=dragonfly,component=scheduler" -o jsonpath={.items[0].metadata.name})
  export SCHEDULER_CONTAINER_PORT=$(kubectl get pod --namespace dragonfly-system $SCHEDULER_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")
  kubectl --namespace dragonfly-system port-forward $SCHEDULER_POD_NAME 8002:$SCHEDULER_CONTAINER_PORT
  echo "Visit http://127.0.0.1:8002 to use your scheduler"

2. Get the dfdaemon port by running these commands:
  export DFDAEMON_POD_NAME=$(kubectl get pods --namespace dragonfly-system -l "app=dragonfly,release=dragonfly,component=dfdaemon" -o jsonpath={.items[0].metadata.name})
  export DFDAEMON_CONTAINER_PORT=$(kubectl get pod --namespace dragonfly-system $DFDAEMON_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")
  You can use $DFDAEMON_CONTAINER_PORT as a proxy port in Node.

3. Configure runtime to use dragonfly:
  https://d7y.io/docs/getting-started/quick-start/kubernetes/
```

更多细节请参考：<https://d7y.io/zh/docs/setup/integration/nydus>

### Nydus 安装

```
$ curl -fsSL -o config-nydus.yaml https://raw.githubusercontent.com/dragonflyoss/Dragonfly2/main/test/testdata/charts/config-nydus.yaml
$ helm install --wait --timeout 10m --dependency-update --create-namespace --namespace nydus-snapshotter nydus-snapshotter dragonfly/nydus-snapshotter -f config-nydus.yaml
NAME: nydus-snapshotter
LAST DEPLOYED: Fri Apr  7 10:40:50 2023
NAMESPACE: nydus-snapshotter
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
Thank you for installing nydus-snapshotter.

Your release is named nydus-snapshotter.

To learn more about the release, try:

  $ helm status nydus-snapshotter
  $ helm get all nydus-snapshotter
```

更多细节请参考：<https://github.com/dragonflyoss/helm-charts/blob/main/INSTALL.md>

### ContainerOS

ContainerOS 已经实现了面向 ACK 集群节点池弹性扩容场景的高速扩容能力。一方面，LifseaOS 通过简化 OS 启动流程本身来提升启动速度：裁掉大量云场景用不到的硬件驱动，把必需的核态驱动模块改为内建模式，去掉 initramfs，大幅简化 udev 规则。结果是 OS 首次启动时间从传统 OS 的 1 分钟以上降到 2 秒左右。另一方面，ContainerOS 结合 ACK 场景做了定制优化：预装集群管理组件所需的容器镜像，减少节点启动时因拉取镜像消耗的时间，并结合 ACK 控制链路优化（例如调整关键逻辑的探测频率、调整高负载下系统瓶颈的阈值等），大幅提升节点扩容速度。在阿里云控制台上为 ACK 集群创建托管节点池时，可以在配置菜单里选择 ECS 实例的操作系统，从下拉菜单中选择 ContainerOS。OS 镜像名中的版本号「1.24.6」对应集群的 K8s 版本。另外，如果你需要高性能的节点池弹性扩缩容能力，请参考使用 ContainerOS 实现节点高速扩容，以获得最佳的节点扩容性能。

**Nydus 项目：** <https://nydus.dev/>

**Dragonfly 项目：** <https://d7y.io/>

## 参考资料

[1] ZOLOZ：<https://www.zoloz.com/>

[2] BuildKit：<https://github.com/moby/buildkit/blob/master/docs/nydus.md>

[3] CERN 的论文：<https://indico.cern.ch/event/567550/papers/2627182/files/6153-paper.pdf>

[4] OCI：<https://github.com/opencontainers/image-spec/>

[5] Docker：<https://github.com/moby/moby/blob/master/image/spec/v1.2.md>

[6] RAFS 镜像格式：<https://d7y.io/blog/2022/06/06/evolution-of-nydus/>

[7] Nydus Image Service 项目：<https://github.com/dragonflyoss/image-service>

[8] FUSE：<https://www.kernel.org/doc/html/latest/filesystems/fuse.html>

[9] Nydus EROFS fscache 用户指南：<https://github.com/dragonflyoss/image-service/blob/master/docs/nydus-fscache.md>

[10] Nydus 镜像加速的内核演进之路：<https://d7y.io/blog/2022/06/06/evolution-of-nydus/>

[11] Alinux2 Optimized-OS：<https://www.alibabacloud.com/help/en/container-service-for-kubernetes/latest/containeros-overview>

---

## 总结

- **四个瓶颈、四套杠杆**：镜像大（精简基础镜像 + BuildKit 缓存）、推送慢（chunk 级去重 + 直接构建）、拉取慢（按需加载 + P2P）、扩缩容慢（ACR 全球同步 + ContainerOS），它们不是同一个优化，但收益叠加。
- **chunk 化是整个方案的支点**：把去重粒度从 layer 降到 chunk，才同时换来「只传差异」（推送 60s→1s）、「只拉所需」（拉取 560ms）和「可共享缓存」三件事。
- **用户态到内核态是关键一跳**：FUSE 方案在小文件多、并发高的镜像里会因上下文切换成为瓶颈，RAFSv6 + EROFS over FS-Cache 才能把性能拉回接近原生文件系统。
- **P2P 解决的是回源压力而非单次速度**：并发数越高，Dragonfly 相对 OCIv1 的收益越大（50 并发时 145s→65s），因为它的收益来自「不必人人回源」。
- **注意数字的口径**：文中时间多为特定测试（1GB/3GB 镜像、指定实例规格、指定并发数）下的结果，迁移到自己的场景前应重新测量，尤其是首启与二次启动、冷缓存与热缓存要分开看。
