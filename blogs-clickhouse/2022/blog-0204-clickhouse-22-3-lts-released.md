# ClickHouse 22.3 LTS 发布

> 原文标题：ClickHouse 22.3 LTS Released
> 原文链接：https://clickhouse.com/blog/clickhouse-22-3-lts-released
> 发布日期：2022-07-12

---

## 核心要点

- 22.3 是**长期支持版本（LTS）**，将持续获得安全更新与重要 bug 修复直到 **2023 年 3 月**；本版含来自 **86** 位贡献者的 **1308** 个新提交，其中 **25** 位是新贡献者。
- **ClickHouse Keeper 可用生产**：兼容 ZooKeeper 协议与数据模型，可作为 ZooKeeper（最高 3.5）的直接替代，既能独立部署也能内嵌进 clickhouse-server；22.3 起读写的延迟与内存、日志与快照的磁盘占用都优于 ZooKeeper。
- **AArch64 可用生产**：CI 中 100% 功能测试通过，发布产物覆盖 deb、rpm、apk、tgz、single-binary 和 Docker；已测过 13 种 CPU 型号，从 Raspberry Pi 到 Apple M1 Max、AWS Graviton 1/2/3。
- **S3 上的虚拟文件系统**：MergeTree 与 ReplicatedMergeTree 在 S3 上的操作已可用于生产，但"零拷贝复制"和本地缓存仍未就绪，GCP 上有已知问题。
- **构建基础设施迁出 Yandex Cloud**：CI 与测试搬到美国 AWS 数据中心，构建与测试 runner 全部开源，构建过程改为**可复现**——自行构建能得到与官方产物逐字节一致的二进制。
- **半结构化数据**：新增实验性 `JSON` 类型（`Object('JSON')`），支持动态子列，写入时自动推断类型并在后台 merge 中转换，查询可用 `data.license.name[1]` 这样的自然语法。

## 导读

这是 22.3 LTS 的发布说明，同样出自 Alexey Milovidov 之手。文章的叙事重心和前一个版本不同：22.2 讲的是"能力增强"，22.3 讲的是**成熟度、安全与可靠性**——Keeper 和 ARM 两个长期实验的特性一起转正，S3 上的 MergeTree 补齐了生产可用性，构建链路从 Yandex Cloud 迁出并做到可复现，测试体系又加了三层（查询设置随机化、向后兼容自动测试、给测试写测试）。文章的结尾才拿出"好玩"的部分：JSON 动态子列，并用 GitHub API 真实数据做了一次演示。读完你能判断：哪些实验特性现在可以上生产，哪些仍标着 preview。

---

新的 ClickHouse 22.3 版本就绪了！这是一个长期支持版本（LTS）——它将在 2023 年 3 月之前持续获得安全更新和重要 bug 修复。

本版本包含来自 **86** 位贡献者的 **1308** 个新提交，其中 **25** 位是新增贡献者：

1lann, Anish Bhanwala, Eugene Galkin, HaiBo Li, Hongbin, Jianmei Zhang, LAL2211, Lars Eidnes, Miel Donkers, NikitaEvs, Nir Peled, Robert Schulze, SiderZhang, Varinara, Xudong Zhang, Yong Wang, cwkyaoyao, heleihelei, kashwy, lincion, metahys, rfraposa, shuchaome, tangjiangling, zhangyifan27。

22.3 的变更主要聚焦在特性成熟度、安全性和可靠性。有几个实验性特性已经可以用于生产：

## ClickHouse Keeper

ClickHouse Keeper 是我们对 ZooKeeper 的替代品。它实现了 ZooKeeper 的协议和数据模型，作为即插即用的 ZooKeeper（最高到 3.5 版本）替代品，既能配合 ClickHouse、也能配合其他应用使用。它既可以作为独立组件运行，也可以嵌入 clickhouse-server。

我们很自豪它能在持续集成中通过 Jepsen 测试，其中包括针对 ZooKeeper 的测试以及为覆盖更多场景而增加的额外测试。此外它还通过了 ClickHouse 的功能测试与集成测试、压力测试和 fuzzing。

从 22.3 版本开始，我们确保它在读取和写入上都比 ZooKeeper 更快，同时占用更少内存。日志和快照的磁盘占用也更低。磁盘上和传输中的数据都带校验和，以防范硬件故障。请求延迟的高百分位更低。这得益于 **Zhang Li Star** 和 **Alexander Sapin** 的贡献。

从 22.3 发布起，ClickHouse Keeper 已可用于生产！事实上它已经在生产环境使用超过半年，所以你不会是第一个生产用户。

## ARM 架构支持

64 位 ARM CPU 架构（AArch64）在云端服务器应用中越来越流行，在笔记本和工作站上也是如此。曾经考虑过在网络设备和手机上跑 ClickHouse 吗？告诉你吧，ClickHouse 能在所有这些设备上运行，并榨干它们的每一分性能。

我们从 2016 年 2 月开始把 ClickHouse 移植到 AArch64，此后验证了 13 种不同的 CPU 型号：APM X-Gene；Cavium ThunderX 1、2；Raspberry Pi；Pinebook；Google Pixel；Apple M1、M1 Max；华为泰山；AWS Graviton 1、2、3；Ampere Altra。ARM CPU 厂商之间差异巨大，我们很高兴能提供支持。我们也维护着一份[不同硬件的对比基准](https://clickhouse.com/benchmark/hardware/)合集。

22.3 版本在 AArch64 支持上有两个重要里程碑：

1. 持续集成中 100% 功能测试通过。
2. 完整支持所有发布产物：deb、rpm、apk、tgz、single-binary 和 Docker。

这得益于 **Mikhail Shiryaev** 的工作。从 22.3 发布起，AArch64 上的 ClickHouse 已可用于生产！

ClickHouse 针对 x86_64 指令集架构有更多专门优化，而 AArch64 专属优化只有几处；尽管如此，在主流云厂商的 AArch64 上它给出的性价比更高。

一些 x86 专属特性在 AArch64 上被禁用：Hyperscan 支持、来自 [PMU](https://perfmon-events.intel.com/) 的硬件指标支持。还有些特性没有包含在构建里，比如 GRPC API 支持。不建议运行混合架构的集群，不过截至目前没有已知问题。

接下来会做什么？我们正在开发 PowerPC 64 小端和 RISC-V 64 的支持。如果你对别的 CPU 架构感兴趣，请告诉我们。

> 💡 **译注**：ARM 的排名靠前不是因为 ClickHouse 在 ARM 上有更多优化，而是因为"更少优化 × 更好的硬件性价比"这件事本身能赢。代码里 x86 专属的 SIMD、哈希、压缩实现更多，所以 ARM 版本在单核极限性能上通常落后；但云上同等价格能拿到更多 ARM 核，吞吐和成本一摊，ARM 反而占优。这也是为什么原文强调"在主流云厂商上性价比更高"，而不是"绝对性能更强"。

## S3 上的虚拟文件系统

对 S3 之上 VFS 的实验性支持已经存在了大约两年。过程是这样的：

- 用于数据导入导出的 s3 函数，由 **Vladimir Chebotarev** 实现
- 磁盘、卷和存储策略，由 **Igor Mineev** 和 **Alexander Sapin** 实现
- 数据 part 在磁盘之间的自动与用户触发的移动，由 **Vladimir Chebotarev** 实现
- 虚拟文件系统接口，由 **Alexander Burmak** 实现
- S3 之上 VFS 的实现，由 **Pavel Kovalenko**、**Grigory Pervakov** 和 **Anton Ivashkin** 完成
- 异步读取，由 **Alexey Milovidov**、**Kseniia Sumarokova** 和 **Alexander Sapin** 完成
- 完整的功能测试覆盖、正确性与可靠性，由 **Alexander Sapin** 负责

从 22.3 起，我们确保在 S3 之上有最大的查询性能，并对每个提交做持续测试。MergeTree 和 ReplicatedMergeTree 在 S3 上的操作已可用于生产。

不过有些新特性还没有达到生产可用："zero-copy replication"（在同一区域内存在多个副本时确保只有一份数据）和本地缓存。测试已在 AWS S3 和 Minio 上做过，GCP 上有已知问题。

## 安全的构建基础设施

在之前的版本中，我们使用 Yandex Cloud 里的服务器。从 22.3 发布起，我们把基础设施迁到了不同的地点。

持续集成与测试搬到了美国的 AWS 数据中心。我们还将全部构建与测试 runner [开源](https://github.com/ClickHouse/ClickHouse/tree/master/.github/workflows)。构建过程已做到[可复现](https://reproducible-builds.org/)：你可以自己跑一遍构建，得到与官方二进制逐字节一致、无法区分的产物。构建过程是封闭的，不依赖操作系统发行版和环境。最终的发布构建存放在 [JFrog Artifactory](https://www.jfrog.com/)，并在 [packages.clickhouse.com](https://packages.clickhouse.com/) 提供下载。

这项工作由 **Mikhail Shiryaev**、**Alexander Sapin** 和 **Alexey Milovidov** 完成。

请阅读[这些变更的动机](https://clickhouse.com/blog/we-stand-with-ukraine/)。

## 安全特性

X.509 客户端证书认证由 **Eungenue** 贡献。另有 **Heena Bansal** 贡献的两个特性：一个开关，用于禁止用户使用明文密码或无密码；以及在 MySQL、PostgreSQL 联邦查询中过滤出站连接。

## 更多测试与 Fuzzing

我们相信 [fuzzing](https://en.wikipedia.org/wiki/Fuzzing) 是构建可靠软件的绝对必需。而 fuzzing 的首要原则是：应该做更多 fuzzing。所以在 ClickHouse CI 里我们有很多 fuzzing 手段：LLVM 的 libFuzzer、基于 AST 的查询 fuzzer、Ad-hoc SQL 函数 fuzzer、线程调度顺序随机化、时区随机化、SQLancer（逻辑 fuzzer）、压力测试和 Jepsen 测试。

但这还不够。

从 22.3 版本开始，我们加入了_功能测试中查询设置的随机化_。这样我们能在不同设置的各种组合下运行测试。

我们还加入了向后兼容的自动化测试。它会尝试创建各种可能的数据库、表和字典，然后安装上一个 ClickHouse 版本，检查它能否成功启动。这让我们能提前知道某个新特性是否会阻止版本降级。

我们对测试如此热衷，以至于决定给测试本身也加上自动化测试。每当有人贡献 bugfix，我们会自动检查它是否包含测试，以及这些测试在之前的 ClickHouse 版本上是否会失败。

## 半结构化数据

好，我已经花掉你 15 分钟，讲了安全、可靠性、合规、透明度……但**好玩的部分**呢？

在 22.3 版本里我们有一个新的实验性特性——支持动态子列和半结构化数据！

假设你有一堆 JSON 想分析，但不想在表里指定数据类型。你希望表能自动适应 schema 变化，自动加新列。而且一切都带层级对象和深层嵌套的数组！现在这已经可以了，而且用起来像魔法。

让我用 GitHub API 举个例子演示。

我从 [GH Explorer](https://ghe.clickhouse.tech/) 拿到了按 star 数排序的 GitHub 仓库列表。然后我用下面这个脚本从 GitHub API 查询最热门仓库的元数据：

```
cut -f1 repos.tsv | while read repo; do
    [ -f "${repo/\//@}.json" ] && continue;
    echo $repo;
    while true;
        do curl -sS -u 'alexey-milovidov:***' "https://api.github.com/repos/${repo}" > ${repo/\//@}.json;
        grep -F 'API rate limit exceeded for user' ${repo/\//@}.json && sleep 60 || break;
    done;
done
```

（有时候我确实有写 shell 脚本这种恶趣味。）

数据里包含主仓库语言、实际 star 数、fork 数和订阅者数等细节。响应 JSON 对象里也有大量冗余。

我可以把它们全部加载进 ClickHouse，完全不用关心数据类型和嵌套层级：

```
SET allow_experimental_object_type = 1;
CREATE TABLE repositories (data JSON) ENGINE = MergeTree;
INSERT INTO repositories FROM INFILE '*.json' FORMAT JSONAsObject;
```

然后算点有意思的东西：

```
SELECT
    1 + rowNumberInAllBlocks() AS n,
    *
FROM
(
    SELECT DISTINCT
        data.full_name,
        data.stargazers_count,
        data.license.name
    FROM repositories
    WHERE data.language = 'C++'
    ORDER BY data.stargazers_count DESC
)
LIMIT 20

Query id: 175ccd7e-d689-493b-b0bc-57a584f09590

┌──n─┬─data.full_name────────────────────────┬─data.stargazers_count─┬─data.license.name───────────────────────┐
│  1 │ tensorflow/tensorflow                 │                164038 │ Apache License 2.0                      │
│  2 │ electron/electron                     │                101133 │ MIT License                             │
│  3 │ microsoft/terminal                    │                 82110 │ MIT License                             │
│  4 │ opencv/opencv                         │                 60681 │ Other                                   │
│  5 │ apple/swift                           │                 59164 │ Apache License 2.0                      │
│  6 │ pytorch/pytorch                       │                 55051 │ Other                                   │
│  7 │ protocolbuffers/protobuf              │                 53704 │ Other                                   │
│  8 │ x64dbg/x64dbg                         │                 38319 │ GNU General Public License v3.0         │
│  9 │ BVLC/caffe                            │                 32370 │ Other                                   │
│ 10 │ nlohmann/json                         │                 29284 │ MIT License                             │
│ 11 │ google/leveldb                        │                 28826 │ BSD 3-Clause "New" or "Revised" License │
│ 12 │ topjohnwu/Magisk                      │                 24989 │ GNU General Public License v3.0         │
│ 13 │ microsoft/calculator                  │                 24045 │ MIT License                             │
│ 14 │ CMU-Perceptual-Computing-Lab/openpose │                 23777 │ Other                                   │
│ 15 │ huihut/interview                      │                 23490 │ Other                                   │
│ 16 │ cmderdev/cmder                        │                 23453 │ MIT License                             │
│ 17 │ ClickHouse/ClickHouse                 │                 22957 │ Apache License 2.0                      │
│ 18 │ facebook/rocksdb                      │                 22198 │ Other                                   │
│ 19 │ mongodb/mongo                         │                 21409 │ Other                                   │
│ 20 │ apache/incubator-mxnet                │                 19938 │ Apache License 2.0                      │
└────┴───────────────────────────────────────┴───────────────────────┴─────────────────────────────────────────┘
```

所以，ClickHouse 是 GitHub 上第 17 受欢迎的 C++ 仓库。还不错。

让我解释动态子列是怎么工作的：

有一个新的 `JSON` 数据类型，你也可以写成 `Object('JSON')`。这个类型能解析任意 JSON，并且包含动态子列。同一张表里可以同时有普通类型和 `JSON` 类型。动态子列在插入时创建，以列式格式存储，和普通列一样，因此查询这些子列与查询普通列一样高效。数据类型会自动推断，并在后台 merge 期间转换，所以不同的 `INSERT` 可以有不同的 schema。查询使用自然语法，比如 `data.license.name[1]`，而不必写 `JSONExtractString(data, 'license', 'name', 1)` 或 `JSON_QUERY(data, '$.license.name[1]')`。

这个特性由 **Anton Popov** 实现，在 22.3 版本中以 preview 形式提供。我们很乐意听到你的反馈。

> 💡 **译注**：动态子列之所以能做到"查询像普通列一样快"，是因为它在存储层真的变成了普通列——每个新出现的 JSON 路径（如 `license.name`）都会变成一个独立的列文件，带上自己的类型和压缩。代价是列的数量会随数据里的字段基数膨胀，同一路径在不同批次里类型冲突时还要靠后台 merge 收敛。所以这个特性适合字段相对稳定、偶尔新增的场景，字段名本身是高基数的（比如把用户 ID 当 key）会迅速把 part 撑爆。

## 性能改进

ClickHouse 里有大量性能优化，每个新版本它都变得更快。

**Maksim Kita** 通过排序优化（当 order key 由多个数值列组成时）把写入 MergeTree 表的性能最多提升了**两倍**。

如果你的 `SELECT` 查询里 `WHERE IN` 带了一个巨大的列表，这些查询在 ClickHouse 22.3 里会快最多 **3 倍**：

```
SELECT * FROM table
WHERE key IN (111, 222, ... a megabyte of something)
```

## 远程文件系统的本地缓存

当 ClickHouse 从本地文件系统读取时，数据会被操作系统缓存在 page cache 里。在多通道内存的服务器上，多线程从 page cache 读取的典型性能大约是 **50 GB/sec**，所以热查询真的很快。

但如果 ClickHouse 从远程文件系统读取，操作系统看不到这些读取，也就无法使用 page cache。因此我们需要 ClickHouse 自己的 page cache。从 22.3 版本开始，ClickHouse 有了针对远程文件系统的缓存，由 **Ksenia Sumarokova** 实现。该特性以 preview 形式提供。

它带来了[巨大的性能提升](https://youtu.be/GzeANZzPras?t=389)。这个缓存是混合型的——同时使用本地磁盘和 RAM。

## 还有什么？

22.3 版本的[完整 changelog](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md) 见这里，也欢迎跟进[路线图](https://github.com/ClickHouse/ClickHouse/issues/32513)。

---

## 总结

- **两个长期实验的特性同时转正。** ClickHouse Keeper 可以直替 ZooKeeper 3.5，且读写更快、内存与磁盘占用更低；AArch64 的 CI 功能测试 100% 通过、发布产物齐全。这两项都不是新功能，而是"可以上生产"的信号。
- **S3 上的 MergeTree 可用于生产，但要看清边界。** 零拷贝复制和本地缓存仍是 preview，GCP 有已知问题；也就是说多副本同区域时仍可能存多份数据，冷读路径也没有本地缓存兜底。
- **可复现构建的实际意义是供应链可信。** 构建与测试 runner 全开源、产物与官方逐字节一致，你可以自己验证发布的二进制确实来自那棵源码树。
- **测试体系补了三层**：查询设置随机化（跑组合而不是单点）、向后兼容自动测试（用上一版本启动新版本建出的 schema）、以及"给测试写测试"（确保 bugfix 真的带回归测试）。
- **半结构化数据还是 preview。** `JSON` / `Object('JSON')` 的动态子列按列式存储、查询高效，但字段基数高会迅速放大列数与 part 大小，别当成 schemaless 的万能解。
- 一句话：22.3 是一次"把地基验收一遍"的 LTS——Keeper、ARM、S3、构建链路、测试体系，五件基础设施同时到线。
