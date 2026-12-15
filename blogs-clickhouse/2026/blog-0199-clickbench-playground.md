# 我给 110 个数据库系统做了个 Playground

> 原文标题：I created a playground for 110 database systems
> 原文链接：https://clickhouse.com/blog/clickbench-playground
> 发布日期：2026-08-03
> 原文作者：Alexey Milovidov

---

## 核心要点

- ClickBench Playground（[benchmark.clickhouse.com/playground](https://benchmark.clickhouse.com/playground/)）把约 110 个数据库系统放在同一个交互式环境里，每个都预载 1 亿行数据，可以建表、写入、删表，还能选多个系统「同场竞速」或比对结果正确性。
- 关键前提是一次大规模重构：把上百个各写各的 shell 脚本收敛成一套公共接口（`query`、`start`、`stop`、`check`），2026-05-11 完成，此前人工和 AI 都试过多次未果。
- 为省成本，全部系统跑在一台 AWS `r6id.metal`（7.5 TB 本地盘）上，用 Firecracker 微虚拟机做隔离——理由很直接：Docker 隔离不够，很多参赛数据库本身不安全，被拿到反向 shell 会连带宿主。
- 三种资源都被做成「弹性」：CPU 限 4 核 + 看门狗；内存靠「guest swap 落在宿主 page cache」的技巧，让 16 GB 的虚拟机用出更大内存的效果；磁盘靠 XFS reflink + BtrFS `compress-force=zstd:6` 把上百套镜像压进 7.5 TB。
- 快照里数据库进程是活的，冷启动低于 5 秒，因此可以「任何查询报错就重建」——你 `DROP TABLE hits` 甚至 `SYSTEM SHUTDOWN`，下一个人看到的仍是干净环境。
- 横向对照的实验结论：数据集放大 10 倍、把 43 条查询扩到 100 条（加 JOIN、窗口函数、相关子查询）、并发跑测 QPS、换到 2 GB 内存的最小机器——这些都会让一部分「榜单选手」失去竞争力。

## 导读

Alexey Milovidov 想回答一个很朴素的问题：既然 ClickBench 已经跑过上百个分析型数据库，能不能让大家直接上手查它们？难点不在排行榜，而在「同时托管 110 个彼此不信任的数据库」这件事本身。文章的主体其实是一份工程笔记：如何在美国 AWS 上用一台裸金属机器、Firecracker、tap 设备加一个 SNI 代理，造出一个「云里的云」，并且在 CPU、内存、磁盘、网络四个维度上都不炸。最后才回到 Playground 本身，以及它顺带暴露出来的行业现象——很多系统只在默认查询、默认数据集、默认机型上表现良好。读完能拿到的不只是一个新工具，还有一套把「不可信负载」跑在单机上的具体做法。

---

在这里：[benchmark.clickhouse.com/playground](https://benchmark.clickhouse.com/playground/)。你可以从这上百个数据库系统里任选一个来跑查询，可以建表和建库、插入数据、删表等等。每个数据库都预载了 1 亿条记录的数据集，所以你可以直接试示例查询。里面不只有关系型数据库，还有各种奇怪的系统，甚至来自完全不同宇宙的东西，比如 BQN。它还提供「竞赛」模式：你可以选中多个系统，让它们赛跑，或者比对结果的正确性。

据我所知，这是交互式 Playground 里收录数据库系统最多的一次。有类似的网站可以让你查询各种数据库，比如 **sqlfiddle**、**db-fiddle** 和 **codapi**，但没有一个能接近一百个系统。

![Playground 界面](https://clickhouse.com/uploads/plaground_8c2199925a.png)

# 这是怎么做到的

## ClickBench 的由来

它源自 [ClickBench](https://benchmark.clickhouse.com/) 项目。这个基准测试创建于 2013 年，最初是为了对 ClickHouse 做对比测试；2022 年它[被扩展](https://github.com/ClickHouse/ClickBench/blob/main/CHANGELOG.md#2022-07-13)成面向分析型数据库的公开基准。我想尽可能多地测试数据库，所以重点在于「让新增一个数据库变得容易」。每个数据库都表示为一个目录，里面放几个 shell 脚本。[主脚本](https://github.com/ClickHouse/ClickHouse/blob/90064d5f869db91ccc0ff132c395324c52344f51/benchmark/clickhouse/benchmark.sh)负责安装系统、下载数据、插入数据、跑基准测试并输出结果。脚本是手工在一台全新的 EC2 机器上运行的。如果我们要测试某个云上 SaaS 数据库，就写一份[分步操作说明](https://github.com/ClickHouse/ClickHouse/blob/90064d5f869db91ccc0ff132c395324c52344f51/benchmark/snowflake/README.md)来代替脚本。

这带来了很大的灵活性。比如某个系统跑不了 Ubuntu 的 EC2 镜像，你就补一段「用 Docker 运行」的说明；如果它要求某个冷门 JVM 版本的配置，你就把每一步都写进脚本。这个做法是有回报的——用极少的代码，它让基准测试对贡献者更开放，而今天它已经是测试分析型数据库最流行的公开基准。

![ClickBench 排行榜](https://clickhouse.com/uploads/clickbench_4fbab834a5.png)

## 维护它的麻烦

问题在于：怎么维护一百个 shell 脚本，怎么保证它们不过期？开一台 EC2、粘贴脚本、再粘贴结果，做一次很容易，反复做就很不舒服。有些结果会过时，而你想重跑；而如果你想改动基准测试里的任何一点东西——比如试试新查询，或者换一个数据下载地址——你就得把所有活重做一遍。

于是我陆续加了一些自动化。2025 年夏天，我加了一个 [cloud-init 脚本](https://github.com/ClickHouse/ClickBench/blob/main/cloud-init.sh.in)，它可以无人值守地启动机器并运行基准脚本。脚本用可识别的结果格式打印日志，然后把日志上传到 ClickHouse 服务。另一个[脚本](https://github.com/ClickHouse/ClickBench/blob/main/collect-results.sh)负责发现新结果并更新仓库。接下来就是一项庞大而无聊的工作：把每个脚本都更新一遍，确认它们还能跑。

现在又出现了新问题——如果我们想给基准测试加新查询或新数据集，或者想在所有系统之上做一个新基准测试呢？我们有一百个 shell 脚本，全都能用，但每个都以略有不同的方式做重复的事（比如下载数据集、跑查询）。更大的问题是：有些参赛者曾在基准测试里「作弊」——它们「忘了」在查询之间清空 page cache，或者把某些优化工作排除在加载时间之外。多亏了贡献者，当一个参赛者作弊时，另一个会把它抓出来。利用缓存来作弊太容易了，所以我们决定在测量每个冷查询结果之前重启每个系统，这样结果才是有效的。但怎么把「重启」加到一百个略有不同的 shell 脚本里？

我们需要重构它们。让每个系统提供一组实现公共接口的脚本：比如每个目录里应该有 `query` 脚本用于跑单条查询，有 `stop`、`start`、`check` 用于重启，等等。重构一百个 shell 脚本远远超出人类能力，我试过多次——先手工，后来用 AI。几次尝试之后，它[终于完成了](https://github.com/ClickHouse/ClickBench/blob/main/CHANGELOG.md#2026-05-11)。

这并不容易。ClickBench 里不只有真正的数据库，还有不带服务器的数据库引擎。其中一些是数据库的构建块——当有人想造一个自定义 SQL 引擎时，可以围绕 Datafusion 或 DuckDB 来搭。另一些则是用于数据分析的工具或库，比如 Pandas 和 Polars。为了让基准测试统一，这些嵌入式系统被包进一个 Python HTTP server，这样基准测试就能逐条单独执行查询。

你可以在 ClickBench 的 [changelog](https://github.com/ClickHouse/ClickBench/blob/main/CHANGELOG.md) 里读到更多它的历史。

![堆积的 PR](https://clickhouse.com/uploads/pr_mashup_2x_21abbaf5c4.png)

## 新的可能

现在我们有大约 100 个数据库系统，每个都在一套公共接口后面，让我们可以用同样的方式加载数据和查询。表结构和数据加载方式对每个系统可能都不同，但它们都藏在这个接口后面。基准查询集也可以略有差异——为了迁就各种怪癖和小把戏。

我急切地想试各种东西。

如果把数据集放大十倍会怎样？结果会怎么变？我发现其中一个参赛者根本不允许大数据集——他们给非商业版本设了数据集大小阈值，恰好卡在我们的基准测试规模上。我们不做评判。

如果我把基准测试的 43 条查询改成 100 条，加入更多带 JOIN、窗口函数和相关子查询的查询会怎样？我发现一些头部参赛者针对默认查询做了过度优化，换成更广的查询范围后就失去了竞争力。

如果我做一个并发跑所有查询、测量 QPS 的测试呢？结果也很意外——虽然 ClickHouse 位居榜首，但有些系统在任何说得过去的并发度下就停止工作了。

如果我在一个很小或很大的 AWS 实例上跑基准测试呢？我加过内存只有 2 GB 的机器，也加过 192 CPU 的机器，还有 AMD64 和 ARM 两种架构。我发现 ClickHouse 在最小的机器上一次就通过了基准测试（因为 ClickHouse 是生产级系统），而其他系统失败了（很多新系统针对特定基准做了过度优化，缺少生产使用）。

如果我把所有系统都保持运行，让你可以查询它们呢？这就是 ClickBench Playground 的想法。

![Playground 里的系统列表](https://clickhouse.com/uploads/systems_751461559c.png)

# ClickBench Playground

如何托管上百个不同的数据库，既不太贵、又足够安全？我们来看看各种选项……

我们可以把它们托管在 AWS EC2 机器上。ClickBench 用 [c6a.4xlarge](https://instances.vantage.sh/?id=3908098b37fe34ebb7ccacb4946dc0d6a8d45075) 作为最主流的机型，它有 32 GB 内存，每小时 0.6120 美元。让所有系统一直跑着，一年大约要 536,112 美元——太贵了。我不想为一个小实验花掉五十万美元。

即便选这个方案，让所有机器一直跑也不现实——大部分系统会崩，而且不可能把每个数据库都配置到「不崩溃、不进死循环、不 OOM、不吃光磁盘」的程度。我知道有一个系统能这样配，那就是 ClickHouse，除此之外我找不到第二个。

我们可以按需创建机器，这样没人关心的系统就不会被运行。这也不行，原因有好几个。要么我们得把 Playground 的使用限制在登录之后，要么系统会被各种爬到网站上的 bot 拉起来。如果机器必须重建，启动能有多快？在 AWS 上启动一台 EC2 实例大约要半分钟到几分钟——对交互式服务来说太慢了。其实这取决于 OS 镜像（Linux 启动时会做不少可以裁掉的工作）。我们可以做机器快照，但帮助不大——AWS 上从快照恢复很慢，因为页面实际上是从 S3 内部拉取的。我们可以用休眠（hibernation），AWS 支持，但我不太想配。机器崩了还是要从快照或从零重建，所以休眠并不划算。

有人可能会推荐 spot EC2 实例（以更低价格买入、价格由需求决定、随时可能被收回的实例），并用 autoscaling group——但那个人可能是 AWS 顾问。

我们可以用 AWS Lambda。但它因为多个原因行不通。它对镜像大小有限制（.zip 和容器镜像两种方式限额都很小），而大多数基准参赛者都超过这个限制。需要预载的基准数据集更大。AWS Lambda 可以挂载 EFS（类 NFS 文件系统），但不能挂 S3——FUSE 在 Lambda 里不工作。而 EFS 不在同一可用区时和 S3 一样慢。此外 Lambda 的使用体验很差——用它就像在瓶子里造船：你把东西塞进容器，然后收到一堆晦涩的报错（虽然 AI 部分解决了这个问题）。更严肃的是，用 Lambda 可能出现的失控成本会高于固定数量的 EC2 机器。

我们可以用 ECS（容器服务）或 EKS（Kubernetes 服务）。两者都因为众多原因行不通。一个原因是很多参赛者已经要求用 Docker 运行，但这并不意味着基准测试跑在 Docker 里——它的意思是，我们跑一台普通机器，装上 Docker，然后在里面运行系统。要么再重构一次，要么用 Docker in Docker。Docker in Docker 在 ECS 里能不能用——我不知道。另一个障碍是，虽然 Docker 支持基于实验性 CRIU 实现的快照，但 ECS 和 EKS 都不支持。快照至关重要，因为加载数据集很耗时间，甚至启动一个数据库也可能很耗时间。在相同运行时间的前提下，EKS、ECS、Lambda 都不能比 EC2 省钱。

这就引出了另一个选项——创建一台巨大的机器，把所有系统都放在上面。但这会一团糟。我们怎么隔离这些不同的系统，让它们不互相碰撞？一个数据库可能崩溃，另一个可能内存暴涨，第三个可能进入死循环烧 CPU。与 ClickHouse 相比，大多数数据库不是内存安全的，有大量漏洞，很短时间里就会有人攻破它们建立反向 shell、接管整台机器。

Docker 提供的隔离不够，尽管它能限制 CPU、内存和磁盘，还能用 gVisor 加固。但 Docker in Docker 破坏了这一点——要么它需要「privileged」模式从而不能和 gvisor 一起用，要么它需要把宿主的 dockerd 暴露进容器，这立刻就不安全了。我也排除了 Kubernetes。我认识一些热爱 Kubernetes 的朋友，他们这么爱是因为和它的复杂度处于一段虐待关系里。

解决方案是真正的虚拟化。我们可以用 QEMU 或 Firecracker 虚拟机。Firecracker 是 KVM 之上的一层封装，提供配置和管理 API。既然 AWS EC2 本身就是虚拟机，那能不能在虚拟机里再跑虚拟机？这可以用嵌套虚拟化解决，但 AWS 很长时间都不支持，今天也只支持一种少见的机型（虽然 GCP 支持得更普遍）。不过 AWS 还提供「metal」机型，它们不使用虚拟化——每种最大的机型都有一个「metal」变体，比如 `r6i.metal`——我们可以在上面跑自己的小虚拟机。简而言之，我们是在云里造一朵云。

![缩略语汤的螺旋](https://clickhouse.com/uploads/acronym_soup_spiral_2x_b652f0c46a.png)

怎么给虚拟机分配资源？即便是最大的宿主机器，也没有足够的 CPU 和内存来按各系统的需求托管所有虚拟机（比如 100 台机器，每台 16 GB 内存、2 vCPU、200 GB 磁盘）。

## CPU

这是最简单的部分。我们把每台机器限制在 4 个 CPU 核。如果所有机器同时消耗 CPU，就会超售，由宿主 OS 的调度器在它们之间公平共享。我们还加了一个看门狗，杀掉长时间占用 CPU 的机器。

## 内存

这更复杂，因为有些系统连 16 GB 内存都装不下。我甚至想托管 Pandas 和 Polars 这类「dataframe」型的系统，它们会把整个数据集加载进内存。这里有一些有趣的技巧和观察。Firecracker 会创建内存映射，但宿主系统是惰性分配物理内存的，所以虚拟机能看到 16 GB 物理内存，而如果它实际用得少，宿主就只用得少。对需要超过 16 GB 内存的系统，我们可以启用 swap。这听起来奇怪（swap 很慢），但诀窍在于：swap 建在 guest 机器的虚拟磁盘上。guest 的虚拟磁盘映射到宿主的物理磁盘，但 fsync 调用被配置成让虚拟机上要刷出的页仍留在宿主的内存里（不写到磁盘）。于是 guest 的 swap 空间映射到宿主的 page cache，只要宿主的总内存不被争抢，guest 就会表现得像拥有更大内存一样快。这让内存资源也像 CPU 一样弹性，我觉得这个技巧相当有趣。当然，当所有机器同时想要大量内存时，宿主的 OOM killer 会杀掉其中一些。

> 💡 **译注**：这个技巧的本质是「故意让 fsync 不落盘」，把 guest 的 swap 变成宿主的 page cache 里的脏页。它成立的前提有三条：宿主内存有余量、guest 的 swap 访问局部性足够好、以及没有别的进程把这些页挤出去。一旦宿主开始内存争抢，脏页被回收就会变成真正的磁盘 I/O，性能会瞬间塌陷——所以作者必须在最后补一句「OOM killer 会杀掉一些机器」，因为这才是这套设计的真实兜底手段：不是优雅降级，而是直接杀掉。

## 磁盘空间

我们想在所有系统加载完数据之后为它们做快照，这样它们就能随时接受查询。这包括已加载数据集的大小（每个系统从几十 GB 到几百 GB 不等），再加上内存镜像（16 GB 或更多，取决于 swap 使用量）。运行时我们还要分配数 GB 空间供各系统使用。总体算下来，带数据集文件的镜像 200 GB，系统镜像 200 GB，快照和运行时各乘一遍，总共大约 100 TB。

起初我挂了一块大 EBS 卷（网络块设备，虚拟化后在 EC2 机器上表现为磁盘），但它慢得令人发指——慢到我根本无法开发这个服务。AWS 的 EBS 卷可以配置更高的 IOPS 和吞吐，但很贵。于是我决定用带真实磁盘的机器（比如 `r6id.metal`）。但它的磁盘只有 7.5 TB——不够用。

首先，我用了 ext4 的「稀疏」（sparse）文件——这种方式不会为零页占用空间，适合压缩内存快照。（另外，你得确保 guest 的物理内存被零初始化。典型的 Linux 机器是物理内存里原来是什么就是什么，只有虚拟内存在首次访问时零初始化。我们用特定选项配置了 guest Linux 内核（`init_on_free=1`）。）guest 的文件系统镜像也创建为稀疏文件：`truncate -s 200G`、`mkfs.ext4 -E lazy_itable_init=1,lazy_journal_init=1`。另外要注意，稀疏文件在复制过程中会失去稀疏性。为了防止这一点，用 `cp --sparse=always`，它会为连续的零区间重新造出「空洞」。还有，在创建快照前我们得先 sync + drop_caches + fstrim，这样快照里就不会带上多余的东西。

后来我发现了另一个文件系统特性：「reflink」。它意味着一个文件的区间可以链接到另一个文件，并在修改时写时复制。我默认用的宿主文件系统 ext4 不支持 reflink，所以我换成了 XFS。我们用 reflink 来避免快照与可运行镜像之间的重复——这样机器启动时不需要真正复制任何数据。

问题是 7.5 TB 还是装不下所有东西。我决定用压缩文件系统把一切重建。哪个 Linux 文件系统同时支持 reflink 和压缩？XFS 不支持压缩。剩下的选项只有 BtrFS，可能还有 ZFS。起初我不信任 BtrFS，以为它是对 ZFS 的某种拙劣模仿，而且更差。但它同时支持压缩和 reflink，所以我没多少选择，而且我完全不在意 Playground 里的数据。

第一次尝试时我发现压缩没生效（它靠文件的前几个字节判断是否可压缩，而 guest 文件系统快照的前几个字节不具代表性）。把它挂载为 `btrfs defaults,noatime,compress-force=zstd:6,nofail` 并执行 `btrfs filesystem defragment -r -f -czstd -t 128M` 之后，结果是：一百个系统全塞进了 7.5 TB，而且从快照启动很快。

## 网络

Playground 在创建镜像阶段需要联网——下载系统、做 apt-get 或 docker pull 等等。这有风险，但风险适中：安装说明经审查后提交到 GitHub 上的 ClickBench 仓库，而且镜像创建只做一次。所以我决定在安装阶段给它联网，但查询阶段断网。也就是说，镜像构建完成、系统从快照恢复之后，它没有网络访问。

![Playground 网络拓扑](https://clickhouse.com/uploads/playground_network_mono_2x_67f9138cd1.png)

ClickBench 的多数条目用本地数据集，少数有远程选项——它们叫「data lake」（处理 S3 上的 Parquet 文件）和「web」（处理托管在 HTTP server 上的数据集）。我希望所有选项在 Playground 里都能用。但这需要给我们的虚拟机联网，即使是查询时。可这很危险：伴随网络访问，它们可能访问宿主机器 localhost 上运行的服务，从而操纵它并「逃逸」出容器。另外，宿主机器的网络访问会带来对 IMDS（AWS 元数据服务，EC2 机器可以查询各种信息，包括认证令牌）的访问。我没有给这台 EC2 机器任何 IAM（授权）角色，宿主上也没有任何认证令牌，但我仍然不希望 guest 数据库能查询宿主的 IMDS。

为了提供网络访问，每台机器都从一个私有网段获得静态 IP 地址，以及一个虚拟网络设备。在宿主侧，它是一个 `tap` 设备。宿主配置了 `iptables` 路由规则，把 tap 设备的包转发到 Internet，反之亦然。可以说，我们在自己的机器里实现了一个 Internet Gateway 和 NAT。

怎么在运行时限制资源访问，让机器能用 `s3.amazonaws.com`，但不能用 `attacker-command-and-control.xxx`，更重要的是不能访问宿主 localhost 上的服务？为此我们实现了一个小代理——每个包都路由到代理，由它决定怎么处理。它需要放行 DNS、HTTP 和 HTTPS，并维护主机白名单。怎么在不搞乱加密和证书、不做中间人的情况下代理和过滤 HTTPS？这可以做到，因为即便是 HTTPS 流量，也有明文的 SNI（server name indication）字段，里面包含请求的主机名。如果我们只读这个字段、其余原样转发，效果就和请求来自宿主机器、经代理转发给 guest 虚拟机一样。

在把 `tap` 设备回收给不活跃镜像复用时，出过几个问题。另一个有趣的事实——guest 机器里的 `sudo` 在没有 DNS 的情况下不工作，除非你把配置的主机名写进 `/etc/hosts` 供反向 DNS 查询。

还有一个关于 Docker 的大问题。guest 机器里的 Docker 想动自己的 iptables，所以必须小心地禁掉。它还要求在 Linux 内核里提供更多模块（overlay、veth、br_netfilter、iptable_nat）。说实话，我不信任任何必须用 Docker 才能跑的数据库。好的数据库，比如 ClickHouse，在任何系统上都能正常工作。但我还是想支持其他那些不那么好的数据库。

![安全边界](https://clickhouse.com/uploads/security_729c3708dc.png)

## 冷启动时间

系统快照里已经包含运行中（已启动）的数据库进程，加上上面的各种优化，即使是几百 GB 的镜像，启动时间也在 5 秒以内。这很方便——比如我决定在任何查询报错之后都从快照重建系统。所以你可以去 Playground 执行 `DROP TABLE hits` 甚至 `SYSTEM SHUTDOWN`，但它不会「毒化」下一个用户的 Playground——它会被重置。

{{< figure src="/images/posts/clickhouse/blog-0199-clickbench-playground/01-flow.svg" caption="Playground 的请求生命周期：查中快照恢复出活着的数据库进程，查询在隔离的微虚拟机里执行，出错或空闲就丢弃整台虚拟机，下次从同一快照重建。" >}}

# 有趣的事

它能让你比较不同的查询语言。当你选中一条示例查询并在系统之间切换时，它会切换到各系统对应的示例。

**SQL**：`SELECT AdvEngineID, COUNT(*) FROM hits WHERE AdvEngineID <> 0 GROUP BY AdvEngineID ORDER BY COUNT(*) DESC;`

**DataFrame**：`hits[hits['AdvEngineID'] != 0].groupby('AdvEngineID').size().rename('c').reset_index().sort_values('c', ascending=False)`

**BQN**：`util←•Import •wdpath∾"/util.bqn"⋄{𝕤⋄a←util.LoadF"AdvEngineID"⋄k←(0≠a)/a⋄⟨ks,cs⟩←(≠⊣)util._groupBy k⋄o←⍒cs⋄⟨o⊏ks,o⊏cs⟩}@`

**Elastic**：`{"size":0,"query":{"bool":{"must_not":[{"term":{"AdvEngineID":0}}]}},"aggs":{"by_adv":{"terms":{"field":"AdvEngineID","size":1000,"order":{"_count":"desc"}}}}}`

**Mongo**：`[{"$match":{"AdvEngineID":{"$ne":0}}},{"$group":{"_id":"$AdvEngineID","c":{"$sum":1}}},{"$sort":{"c":-1}}]`

**LogsQL**：`{AdvEngineID!=0} | by (AdvEngineID) count() c | sort (c desc)`

# 结果

这个服务是我为自己做的。我喜欢收集各种数据库系统，生产的、实验的、流行的、冷门的，甚至怪异和荒诞的数据库。现在我的收藏有了安放之处。另外，我学到的虚拟化和操作系统知识远超原计划。

我希望这个服务能帮助大家比较不同系统的行为和对标准的遵循程度，也能支持 ClickHouse 和 ClickBench 的开发。

我还找到了一个[同样喜欢收集数据库的朋友](https://www.cs.cmu.edu/~pavlo/)——现在他和我一起在 ClickHouse 工作！

# 另见

看看这些相关项目：

- [ClickHouse Fiddle](https://fiddle.clickhouse.com/) —— 覆盖三千个 ClickHouse 版本的测试 Playground
- [Versions Benchmark](https://benchmark.clickhouse.com/versions) —— ClickHouse 各版本的基准测试，包含 2012 年以来的历史版本
- [Hardware Benchmark](https://benchmark.clickhouse.com/hardware) —— 众包的服务器硬件基准测试，覆盖云与裸金属
- [ClickHouse Playground](https://play.clickhouse.com/) —— 一个开放的只读 ClickHouse 实例，带许多大型数据集
- [sql.clickhouse.com](https://sql.clickhouse.com/) —— 一个开放的只读 ClickHouse 实例，在 ClickHouse Cloud 上有更多大型数据集
- [ADSB.exposed](https://adsb.exposed/) —— 一个开放服务，用于对超大型地理空间数据集做分析

---

## 总结

- **先有接口，才有 Playground**：110 个系统的统一体验，前提是把上百个各自为政的 shell 脚本重构成 `query`/`start`/`stop`/`check` 公共接口；这件事人工做过、AI 做过，最后才在 2026-05-11 落地。
- **隔离必须靠真虚拟化**：Docker（含 gVisor、Docker in Docker）、Lambda、ECS/EKS 都因为镜像大小、快照能力或安全边界被逐一否掉，最终选 metal 机型 + Firecracker，在云里造云。
- **单机托管的关键是让三种资源都弹性**：CPU 靠 4 核限额 + 看门狗，内存靠「guest swap 映射到宿主 page cache」，磁盘靠 reflink + `compress-force=zstd:6` 把 100 TB 压进 7.5 TB。
- **网络是最危险的一环**：安装期联网、查询期断网；需要联网的「data lake」「web」条目走 SNI 白名单代理，且宿主不挂 IAM 角色、避免 guest 触碰 IMDS。
- **低于 5 秒的冷启动换来了「随便破坏」的体验**：任何查询报错就从快照重建，`DROP TABLE` 或 `SYSTEM SHUTDOWN` 都不会污染下一个用户。
- **附带的行业观察**：把数据集放大 10 倍、把查询从 43 条扩到 100 条、改成并发测 QPS、换到最小机型，都会让只在默认条件下调优的系统失去竞争力——这比排行榜名次更能说明工程成熟度。一句话概括：这是一个把「不可信数据库负载」跑在单台裸金属上的完整工程范式，Playground 只是它的用户界面。
