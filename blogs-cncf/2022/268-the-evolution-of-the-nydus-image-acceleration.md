# Nydus 镜像加速的演进

> 原文标题：The evolution of the Nydus Image Acceleration
> 原文链接：https://www.cncf.io/blog/2022/11/15/the-evolution-of-the-nydus-image-acceleration/
> 发布日期：2022-11-15
> 原文作者：Jingbo Xu

---

## 核心要点

- Nydus 是 CNCF Dragonfly 的子项目，走的是「文件系统镜像」路线：自定义 RAFS 磁盘格式，把镜像元数据（bootstrap）与数据（blob）彻底分离。
- 早期 RAFS 用 FUSE / virtiofs 在用户态实现，随机小 I/O、频繁内核/用户态切换、buffer 拷贝、FSDAX 窗口占用这四类开销在容器密度升高后无法忽视。
- RAFS v6 改为与内核 EROFS 兼容的格式，配合「EROFS over Fscache」按需加载在 5.19 进入 Linux 主线——按原文说法，这是**第一个**容器镜像的内核态原生方案。
- 镜像已全量落地本地后，读路径完全不再切到用户态，因此性能接近原生文件系统：read 达 ext4 的 0.85、randread 达 0.93、Linux 内核编译与 ext4 持平（156s）。
- 元数据顺序排列让只读的 EROFS 在小文件元数据操作上反超可写的 ext4：`tar` 大量小文件为 0.57s vs 1.04s，约 1.82 倍。
- 用户态进程在这套架构里退化为「只处理 cache miss 的取数器」，因此可做异步预取、一次多拉、故障恢复与热升级；典型 node.js 镜像只对应约 20 个 cache 文件。

## 导读

容器镜像的启动速度长期被「必须先把整层 tar.gz 拉完解压」这一步卡住，Nydus 的答案是把镜像做成一个真正的文件系统：元数据单独成一份 bootstrap，数据按 chunk 存进 blob，于是既能按需拉取，也能跨层、跨镜像做 chunk 级去重。但 Nydus 的第一版仍然是用户态文件系统（FUSE / virtiofs），随着集群密度变高，系统调用开销和内核/用户态上下文切换变成了硬瓶颈。这篇文章讲述的演进，就是把这条路从用户态搬进内核：RAFS v6 复用 EROFS 的磁盘格式，「EROFS over Fscache」把缓存管理留在内核、把取数留给用户态守护进程 Nydusd。读完之后你会明白这套设计为什么在「镜像已落地」这个最常见场景下能做到接近原生文件系统的性能，以及它在哪些指标上还差一点。

---

优化后的容器镜像再叠加 P2P 网络之类的技术，能有效加快容器的部署与启动过程。为此我们开发了 Nydus 镜像加速服务（同时也是 CNCF Dragonfly 的子项目）。

除了启动速度，镜像分层、懒加载（lazy pulling）这些核心特性在容器镜像领域同样重要。但由于没有原生文件系统提供支持，大多数方案选择了用户态实现，Nydus 最初也是如此。然而用户态方案如今面临的挑战越来越多，比如与原生文件系统之间巨大的性能差距，以及在高密度部署场景下不可忽视的资源开销。

因此我们设计并实现了与内核 EROFS 文件系统兼容的 RAFS v6 格式，希望为容器镜像构建一个「内容寻址的」内核态文件系统。在「EROFS over Fscache」的懒加载技术被合入 [5.19 内核](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=65965d9530b0c320759cd18a9a5975fb2e098462)之后，Nydus 的下一代架构逐渐清晰。这是**第一个**面向容器镜像的内核态[原生方案](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/)，为容器镜像提供了高密度、高性能、高可用的一体化思路。

本文从三个视角介绍 Nydus 的演进：Nydus 架构概览、RAFS v6 镜像格式，以及「EROFS over Fscache」按需加载技术。

项目细节请参考 [Nydus](https://github.com/dragonflyoss/image-service)。现在你可以通过这份[用户指南](https://github.com/dragonflyoss/image-service/blob/master/docs/nydus-fscache.md)体验上述全部新特性。

## Nydus 架构概览

简而言之，Nydus 是一个*基于文件系统*的镜像加速服务：它设计了 RAFS（Registry Acceleration File System）磁盘格式，用来优化 OCIv1 容器镜像的启动性能。

容器镜像的根本目的是提供容器的根目录（rootfs），它可以由文件系统承载，也可以由归档格式承载；还可以配合自定义的块格式实现，但无论如何都要呈现为一棵*目录树*，向容器提供文件接口。

先看 OCIv1 标准镜像格式。OCIv1 是基于 *Docker Image Manifest Version 2 Schema 2* 的镜像格式规范，由 manifest、镜像索引（可选）、一系列容器镜像层和配置文件组成。本质上 OCIv1 是一种基于层的镜像格式，每一层以 tgz 归档格式存放文件级差分数据。

受 tgz 的限制，OCIv1 有一些固有缺陷：无法按需加载、去重粒度偏粗、每层的哈希摘要不稳定等。

自定义块格式在设计上同样有短板：

- 容器镜像最终要呈现为目录树，因此上面还需要一层文件系统（如 ext4）。此时依赖链是「自定义块格式 + 用户态块设备 + 文件系统」，明显比原生文件系统方案复杂；
- 块格式不感知上层文件系统，因此无法区分文件系统的元数据与数据并分别处理（比如压缩）；
- 同理，它也无法实现基于文件的镜像分析能力，例如安全扫描、热点分析、运行时拦截等；
- 无法在不修改 blob 镜像的前提下，把多个已有镜像直接合并成一个大镜像——而这本是文件系统方案的天然能力。

因此 Nydus 选择了基于文件系统的容器镜像加速方案。它引入 RAFS 镜像格式：镜像的数据（blob）与元数据（bootstrap）分离，镜像层只存数据部分。镜像内的文件被切成 chunk 用于去重，每个镜像层存放对应的 chunk 数据。由此，chunk 级去重可以发生在层与层之间、镜像与镜像之间，也顺带实现了按需加载。元数据与数据分离后又被归并到一处，访问元数据时不必拉取对应数据，文件访问速度因此大幅提升。

Nydus RAFS 镜像格式与 OCIv1 的结构差异如下图：

{{< figure src="/images/posts/cncf/268-the-evolution-of-the-nydus-image-acceleration/01-compare-oci-vs-rafs.svg"
    caption="OCIv1 把元数据与数据绑死在层内 tgz 里，访问任何文件都得先拉整层；RAFS 把 bootstrap 与 blob 拆开，元数据先行，文件区间才能按需拉取、chunk 才能跨层跨镜像复用。" >}}

## RAFS v6 镜像格式

### RAFS 镜像格式的演进

在引入 RAFS v6 之前，Nydus 使用的是一套完全用户态实现的镜像格式，通过 FUSE 或 virtiofs 工作。但用户态文件系统有以下缺陷：

- 大量系统调用的开销不可忽视，尤其是在深度为 1 的随机小 I/O 场景；
- 频繁的文件操作会产生大量 FUSE 请求，导致内核态/用户态上下文频繁切换，反过来成为性能瓶颈；
- 在非 FSDAX 场景下，用户态到内核态的 buffer 拷贝会消耗 CPU；
- 在 FSDAX（经由 virtiofs）场景下，大量小文件会占用可观的 DAX window 资源，带来潜在的性能抖动；小文件之间频繁切换也会产生明显的 DAX 映射建立开销。

这些问题的本质是**用户态**文件系统方案的天然局限。如果容器文件系统本身就是内核态文件系统，上述问题在实践中就能被解决。于是我们引入了 RAFS v6 镜像格式——一种基于 EROFS 文件系统、在内核中实现的容器镜像格式。

> 💡 **译注**：为什么一定要把镜像「做成文件系统」而不是「做成压缩包」？因为容器运行时最终要的是 `open/read/mmap` 这套文件接口，内核只能通过文件系统提供它。走用户态（FUSE）意味着每次 `read` 都要陷入一次用户态进程，镜像再快也要付这份过路费；而一旦格式能被内核直接解析（EROFS），这份过路费在数据已在本地的场景下就彻底消失了。

### EROFS 文件系统简介

EROFS 文件系统从 Linux 4.19 起进入主线。它过去主要用于移动设备，如今存在于各大发行版中（如 Fedora、Ubuntu、Archlinux、Debian、Gentoo 等）。用户态工具 erofs-utils 也已在上述发行版以及 [OIN Linux system definition](https://openinventionnetwork.com/linux-system/table-11/) 清单中存在，社区相当活跃。

EROFS 文件系统具有以下特性：

- 原生本地只读、基于块的文件系统，适用于多种场景，磁盘格式定义了最小 I/O 单元；
- 页大小块对齐、未压缩的元数据；
- 通过 Tail-packing inline 技术有效节省空间，同时保持高性能；
- 数据按块寻址（对 mmap I/O 友好，无需 I/O 后处理）；
- 磁盘目录格式对随机访问友好；
- 磁盘格式简单，易于扩展 payload，可扩展性更好；
- 支持 DIRECT I/O 访问；支持块设备、FSDAX 等后端；
- 预留了启动扇区，可满足 bootstrap 等需求。

### RAFS v6 镜像格式简介

过去一年里，阿里云内核团队对 EROFS 文件系统做了多项改进与增强，使其适配容器镜像存储场景，最终以内核侧实现的容器镜像格式——RAFS v6——呈现出来。此外 RAFS v6 还针对镜像格式做了一系列优化，比如块对齐、更紧凑的元数据等。

新的 RAFS v6 镜像格式组成如下图：

{{< figure src="/images/posts/cncf/268-the-evolution-of-the-nydus-image-acceleration/02-rafs-v6-layout.svg"
    caption="RAFS v6 镜像 = 一份完整 bootstrap（超级块、inode、目录项、chunk 索引）+ 若干只存 chunk 数据的 blob；启动时只拉 bootstrap，blob 里的区间按 chunk 索引逐个触发。" >}}

改进后的 Nydus 镜像服务架构在原有链路上增加了对（基于 EROFS 的）RAFS v6 镜像格式的支持，核心组件仍是用户态守护进程 Nydusd 与内核侧的 EROFS、fscache，读路径的细节见下一节。

## EROFS over Fscache

erofs over fscache 是阿里云内核团队为 Nydus 研发的下一代容器镜像**按需加载**技术，也是 Linux 内核**原生**的镜像按需加载特性，已合入 [Linux 内核主线 5.19](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=65965d9530b0c320759cd18a9a5975fb2e098462)。

LWN.net 曾把它列为 5.19 合并窗口的[亮点特性](https://lwn.net/SubscriberLink/896140/3d7b8c63b70776d4/)。

在此之前，几乎所有的懒加载方案都在用户态。用户态方案伴随着频繁的内核/用户态上下文切换以及两者之间的内存拷贝，形成性能瓶颈。这个问题在「所有容器镜像都已下载到本地」时尤为突出——此时文件访问仍然要切到用户态。

为了避免这份不必要的开销，我们可以把两件事解耦：1）镜像数据的缓存管理；2）cache miss 时从多种来源（如网络）取数据。缓存管理完全可以放在内核态，这样当镜像已在本地就绪时，就能避免内核/用户态上下文切换。这正是 erofs over fscache 技术的主要收益。

### 简要介绍

fscache/cachefiles（下文统称 fscache）是 Linux 系统中相对成熟的文件缓存方案，广泛用于网络文件系统（如 NFS、Ceph 等）。我们的尝试是让它为 EROFS 这类本地文件系统提供按需加载能力。

在这套机制下，当容器访问镜像数据时，fscache 会检查请求的数据是否已被缓存。命中时直接从 cache 文件读取，全程在内核中处理，不会切到用户态。

否则（cache miss），会通知用户态服务 Nydusd 处理该请求，容器进程在此睡眠；Nydusd 从远端拉取数据，通过 fscache 写入 cache 文件，再唤醒原先睡眠的进程。进程被唤醒后即可从 cache 文件读到数据。

{{< figure src="/images/posts/cncf/268-the-evolution-of-the-nydus-image-acceleration/03-erofs-fscache-path.svg"
    caption="读路径的两分支：cache hit 全程在内核里完成，不产生上下文切换；只有 cache miss 才唤醒 Nydusd，进程睡到数据被写进 cachefile 为止。" >}}

### 方案优势

如前所述，当镜像已下载到本地时，用户态方案在访问时仍然要切到用户态，还伴随内核/用户态之间的内存拷贝。而 erofs over fscache 不再切到用户态，按需加载才真正「按需」。换句话说，当镜像已在本地就绪时，它具备**原生的性能与稳定性**。简言之，它在 1）按需加载、2）提前下载容器镜像这两个场景下，实现了真正的一站式、无损方案。

具体来说，相比用户态方案，erofs over fscache 有以下优势。

#### 1. 异步预取

容器创建之后，即使没有触发按需加载（cache miss），Nydusd 也可以开始下载镜像。Nydusd 把数据下载并写入 cache 文件，之后访问特定文件区间时，EROFS 会直接从 cache 文件读取，**不会切到用户态**；而其他用户态方案必须走一趟往返。

#### 2. 网络 I/O 优化

当触发按需加载（cache miss）时，Nydusd 一次可以下载比请求更多的数据。例如请求的是 4KB I/O，Nydusd 实际可以一次下载 1MB，以降低单位文件大小的网络传输延迟。之后容器访问这 1MB 内的其余数据时，就不再切到用户态。用户态方案做不到这一点，因为在预取范围内访问数据仍需切到用户态。

#### 3. 更好的性能

当镜像已下载到本地（此场景不考虑按需加载的影响），erofs over fscache 的表现明显优于用户态方案，与原生文件系统相比性能相近。以下是几种负载下的性能数据[1]。

##### read/randread IO

文件 read/randread 缓冲 I/O 的性能数据如下[2]：

| read | IOPS | BW | 性能 |
| --- | --- | --- | --- |
| native ext4 | 267K | 1093MB/s | 1 |
| loop | 240K | 982MB/s | 0.90 |
| fscache | 227K | 931MB/s | 0.85 |
| fuse | 191K | 764MB/s | 0.70 |

| randread | IOPS | BW | 性能 |
| --- | --- | --- | --- |
| native ext4 | 10.1K | 41.2MB/s | 1 |
| loop | 8.7K | 34.8MB/s | 0.84 |
| fscache | 9.5K | 38.2MB/s | 0.93 |
| fuse | 7.6K | 31.2MB/s | 0.76 |

> - "native" 表示测试文件直接放在本地 ext4 文件系统上；
> - "loop" 表示测试文件位于 erofs 镜像内，该镜像通过 loop 设备的 DIRECT IO 模式挂载；
> - "fscache" 表示测试文件位于 erofs 镜像内，该镜像通过 erofs over fscache 方案挂载；
> - "fuse" 表示测试文件位于 fuse 文件系统中[3]；
> - "性能" 列以 native ext4 文件系统的性能为基准，对各模式的统计数据做了归一化。

可以看到，fscache 模式下的 read/randread 性能与 loop 模式基本一致，且优于 fuse 模式；但与原生 ext4 文件系统仍有差距。我们正在进一步分析与优化，理论上它可以做到与原生文件系统基本无损的性能。

##### 文件元数据操作

通过对大量小文件执行 tar 操作来测试文件元数据操作的性能[4]。

|  | 耗时 | 性能 |
| --- | --- | --- |
| native ext4 | 1.04s | 1 |
| loop | 0.550s | 1.89 |
| fscache | 0.570s | 1.82 |
| fuse | 3.2s | 0.33 |

可以看到 erofs 格式甚至优于原生 ext4 文件系统，这源于 erofs 优化的文件系统格式：erofs 是只读文件系统，所有元数据可以紧密排列；而 ext4 是可写文件系统，元数据分散在多个 BG（block group）之中。

##### 典型负载

用 Linux 源码编译作为典型负载来测试性能[5]。

| Linux 编译 | 耗时 | 性能 |
| --- | --- | --- |
| native ext4 | 156s | 1 |
| loop | 154s | 1.0 |
| fscache | 156s | 1.0 |
| fuse | 200s | 0.78 |

可以看到 fscache 模式与 loop 模式、原生 ext4 文件系统基本一致，且优于 fuse 模式。

#### 4. 高密度部署

由于 erofs over fscache 技术是基于文件实现的——每个容器镜像在 fscache 下表现为若干 cache 文件——它天然支持高密度部署场景。例如一个典型的 node.js 容器镜像在该方案下对应约 20 个 cache 文件；那么在一台部署了数百个容器的机器上，只需维护数千个 cache 文件。

#### 5. 故障转移与热升级

当所有镜像文件都已下载到本地后，文件访问不再需要用户态服务进程介入。此时用户态服务进程有了更充裕的时间窗口去实现**故障恢复与热升级**；在这个场景下甚至不再需要用户态进程，从而提升了方案的稳定性。

#### 6. 容器镜像的一站式方案

凭借 RAFS v6 镜像格式与 erofs over fscache 按需加载技术，Nydus 同时适用于 runc 与 Kata，在这两种场景下都是容器镜像分发的一站式方案。

更重要的是，erofs over fscache 在 1）按需加载、2）提前下载容器镜像这两个场景下，确实是**一站式**且**无损**的方案。一方面，按需加载特性让容器启动显著加速，因为不必先把完整镜像下载到本地；另一方面，它兼容镜像已下载到本地的场景——此时不再切到用户态，从而获得与原生文件系统几乎无损的性能与稳定性。

## 未来

接下来我们会继续改进 erofs over fscache 技术，比如容器间更细粒度的镜像去重、stargz 支持、FSDAX 支持以及性能优化。

最后，感谢在项目开发过程中支持与帮助过我们的所有个人与团队，特别感谢字节跳动和快手的同学们给予的坚实支持。让我们一起建设更好的容器镜像生态 🙂

## 附：测试环境与命令

1. 测试环境：ecs.i2ne.4xlarge（16 vCPU，128 GiB 内存，本地 NVMe 盘）
2. 测试命令 "fio -ioengine=psync -bs=4k -direct=0 -rw=[read|randread] -numjobs=1"
3. 使用 [passthrough_hp](https://github.com/libfuse/libfuse/blob/master/example/passthrough_hp.cc) 作为 fuse 守护进程
4. 测试 "tar -cf /dev/null linux_src_dir" 命令的执行时间
5. 测试 "time make -j16" 命令的执行时间

## 总结

- **核心取舍是「谁来做文件系统」**：用户态 FUSE 保留了灵活性，但把每次读都变成一次进程往返；把格式搬进内核（EROFS）则把这层成本在数据本地化的场景下压到接近零。Nydus 的演进本质上就是这一次搬家。
- **bootstrap / blob 分离是两条能力的前提**：元数据一次拉全、数据按 chunk 按需拉，才有「按需加载」与「跨层跨镜像 chunk 去重」；这也是它跟 OCIv1「层内 tgz」最本质的区别。
- **fscache 带来的是「缓存管理留在内核、取数留给用户态」的解耦**：命中走纯内核路径，miss 才唤醒 Nydusd，容器进程睡到数据落进 cachefile。于是异步预取、一次多拉（4KB 请求拉 1MB）这些优化才成立。
- **性能数据要分场景看**：镜像已落地时 fscache 模式在 read/randread 上分别是 ext4 的 0.85 / 0.93，内核编译持平；小文件元数据操作反而以 1.82 倍反超 ext4，靠的是只读格式允许元数据紧密排列。原文也承认与 ext4 仍有差距，正在优化。
- **工程上的隐性收益常被忽略**：用户态进程退化为「只处理 miss 的取数器」后，故障恢复和热升级有了时间窗口；以文件为单位的缓存还让高密度部署只需维护数千个 cache 文件。
- **适用边界**：需要内核 5.19+，且依赖 fscache / EROFS 的本地只读特性；镜像若需要频繁改写，仍要回落到可写文件系统方案。
