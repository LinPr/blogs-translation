# ClickHouse Cloud 如何借助 AWS Graviton 提升性能与效率

> 原文标题：How ClickHouse Cloud uses AWS Graviton to boost performance and efficiency
> 原文链接：https://clickhouse.com/blog/graviton-boosts-clickhouse-cloud-performance
> 发布日期：2025-01-22
> 原文作者：Kaushik Iska & Francesco Ciocchetti

---

## 核心要点

- 截至 2025 年 1 月 20 日，ClickHouse Cloud 全局节点中 **arm64 已占 82.68%**、amd64 只剩 17.32%，剩余 x86 主要受 AWS 区域容量限制。
- 迁移后整体查询性能提升约 **25%**；ClickBench 上 `r7g.8xlarge` 达 2,800 → 3,500 QPS（+25%），`r8g.8xlarge` 达 4,595 QPS（+64%）。
- 三种典型场景差异明显：CI 日志集群只提升约 **10%**（受 S3 读取的网络带宽限制），公开 demo `adsb.exposed` 从 16.27 GB/s 提到 **26.71 GB/s（+64%）**。
- Graviton4 相比 Graviton3 平均再快 **23–30%**，个别查询最高 **+76%**，但多核扩展并非线性。
- ClickHouse 的 ARM 之路走了 8 年：2016 年首个 AArch64 构建 → 2019 年交叉编译进 CI → 2022 年 Neon 优化并在 Graviton3 上追平主流 AMD64 → 2024 年 Graviton4 压测与云上生产落地。
- 迁移不用搬数据：ClickHouse Cloud 的存算分离让计算节点换架构与数据无关；难点在混合实例自动扩缩容时的「架构跳变」。

## 导读

这是一篇迁移复盘：ClickHouse 把自己云平台的计算节点从 x86 换到了 ARM，并在文中给出了每一个数字。文章先讲 2016 年以来 AArch64 支持的演进，再讲为什么要迁（性价比与能效）、迁之前怎么做兼容性与基准评估、迁的时候怎么处理混合实例与自动扩缩容的坑。最有价值的部分是三个案例：同一个负载在不同实例上差别巨大，说明「换 CPU 架构」不是万能加速键——瓶颈在网络时，再强的 CPU 也没用。读完你能判断自己的负载是否值得迁 ARM，以及迁移中最容易翻车的地方在哪里。

---

在 ClickHouse，我们高度重视速度与效率。作为高性能开源 OLAP 数据库的开发者，我们的目标是帮用户尽可能快地从数据中提取洞察。对性能的这一执着，促使我们去探索 ARM 架构，并最终完成了向 AWS Graviton 处理器的迁移。本文是这段旅程的技术深潜，重点讲我们遇到的挑战、实施的解法，以及由此带来的性能与成本改善。

## ClickHouse 的 ARM 支持历史

[我们与 ARM 的缘分始于 2016 年](https://pastila.nl/?00017b4c/03706598582b9fc616403aed35b1b1a4#acdJJpQRUnVGX2vykJKwTg==)，那是 ClickHouse 第一次为 AArch64 构建。自那以后，我们一直在稳步扩大对该架构的支持与优化。

早期的努力集中在确保基本兼容性和扩大平台支持。到 2019 年，我们已把交叉编译集成进 CI 流水线，从而能在更广泛的 ARM 系统上做测试。这带来了各类平台上的基准结果，包括 AWS Graviton1、树莓派、Android 和华为服务器。

2021 年，我们把支持扩展到 Apple M1 与 FreeBSD AArch64，并在 CI 中加入相应测试与包，以保证质量一致。2022 年性能优化成为重点：我们实现了 ARM Neon 优化，并在 AWS Graviton 2 和 3 上做了大量基准测试。到 2022 年底，AArch64 已经成熟，在 AWS Graviton3 上的性能与主流 AMD64 处理器相当——配齐完整测试套件后达到生产可用状态。

整个 2023 年，我们专注于工具链与开发者体验，为 AArch64 构建增加了 profiling 与 introspection 工具。这为 2024 年在 AWS Graviton4 上的基准测试、以及 AArch64 在 ClickHouse Cloud 上的成功生产上线铺平了道路。

今天，ClickHouse 已具备全面的 AArch64 支持，包括：

- 自动化构建、软件包与 Docker 镜像。
- 完整的功能测试运行。
- 自动化性能测试。
- 查询的 JIT 编译。
- ARM Neon 优化。
- 查询 profiling 与 introspection。

## 我们为什么迁移

我们决定迁到 AWS Graviton 处理器，是希望利用 ARM 架构的固有优势。具体来说，我们想从 ARM 更好的性价比与能效中获益。

### AWS Graviton 的演进

![0_graviton.png](https://clickhouse.com/uploads/0_graviton_53874eab9c.png)

自 2018 年首次亮相以来，AWS Graviton 每一代都有显著进步。Graviton1 引入了 16 个 Cortex-A72 核心，Graviton2 扩展到 64 个 Neoverse-N1 核心和更快的 DDR4 内存。2022 年，Graviton3 升级到 Neoverse-V1 核心与 DDR5-4800，在性能与效率两个维度上都有改进。最新的 Graviton4 增加了 96 个 Neoverse-V2 核心与 12 通道 DDR5-5600 内存，进一步提升吞吐、降低延迟。

ARM 的指令集架构以高效功耗与精简执行著称，这与 ClickHouse 这类数据密集型应用的性能需求高度契合。

> 💡 **译注**：这里说的「性价比」不只是芯片便宜。Graviton 从 V1 到 V4 的内存带宽提升（DDR4 → DDR5-4800 → 12 通道 DDR5-5600）对 ClickHouse 尤其关键——它的扫描型查询是内存带宽密集型的，每核性能之外，真正决定吞吐的是「能多快把列数据喂进 CPU」。这也解释了后文为什么 CI 日志集群只提升 10%：那个场景的瓶颈在从 S3 拉数据的网络，而不是在 CPU 或内存。

### 迁移前的状况

迁移之前，我们的 AWS 环境主要依赖 M5 和 R5 这类 x86 实例，存储由对象存储提供，临时盘用于缓存。网络按高带宽、低延迟配置。

为了建立性能基线，我们细致分析了既有基础设施，重点关注 CPU 利用率、内存使用和 I/O 吞吐。这项分析帮我们识别出潜在瓶颈，并为迁移设定了符合实际的目标。

### 为迁移做准备：有算计的做法

我们以彻底性与风险缓解为重点来推进这次迁移。具体包括：

- **兼容性评估：** 我们做了全面评估，确保 ClickHouse 及其所有依赖都完全兼容 ARM 架构。有些实例依赖 Intel 专属的编解码器（如 `deflate_qpl` 和 `zstd_qat`），必须迁走。
- **基准策略：** 为了准确衡量迁移的影响，我们用一个 [ClickBench「类似」的基准](https://pastila.nl/?000b2ce8/0fd4f785b19f5ddf2f0a7f833ba65d48.html#h0NjIu5roX1bUTxLiJu6cA==)来同时测试 arm64 和 amd64 上的性能。
- **风险分析与缓解：** 我们主动识别了潜在挑战，比如兼容性问题和性能回退，并制定了回滚流程与应急预案。我们按 cohort 分批推出改动，进一步降低风险。

## 执行向 Graviton 的迁移

迁移过程包含几个关键步骤：

- **选择 Graviton 实例：** 我们依据性能需求、性价比和 AWS 容量情况仔细挑选了 Graviton 实例类型。由于较大规格的 Graviton 实例供给有限，我们采用了混合实例策略，借助 [AWS Auto Scaling Groups](https://docs.aws.amazon.com/autoscaling/ec2/userguide/auto-scaling-groups.html)（ASG）和自研的 ClickHouse autoscaler，把 m7gd 与 m6gd 实例混用。
- **处理实例规格与架构跳变：** 为了让混合实例类型下的自动扩缩容顺畅，我们调整了 m6gd 实例的内存分配使其与 m7gd 对齐，避免出现无法调度的 Pod。我们还实现了动态 Pod 分配，通过 webhook 改动节点选择，把小于 236Gi 的 Pod 引导到 ARM 实例。此外，我们对容量做了超额配置并优化了 autoscaler 逻辑，以应对「架构跳变」——Pod 可能先被调度到较大的 x86 实例上，之后又可能被缩减到较小的 ARM 实例。
- **数据迁移：** 这一步不需要，因为 ClickHouse Cloud 天然是存算分离的。

{{< figure src="/images/posts/clickhouse/blog-0507-graviton-boosts-clickhouse-cloud-performance/01-flow.svg" caption="迁移的四段路径：先做兼容性与基准评估，再用 m7gd/m6gd 混合实例选型，然后按 cohort 灰度切换，最后全量落在 arm64；任一阶段出现性能回退或兼容问题即回滚到上一 cohort。" >}}

### 当前状态（全球范围，2025 年 1 月 20 日）

**实例类型分布：**

- m7gd.16xlarge：30.03%
- m7g.4xlarge：23.06%
- r7g.xlarge：15.02%
- r7gd.2xlarge：10.63%
- m5d.24xlarge：7.14%
- m6gd.16xlarge：2.53%
- m5d.8xlarge：2.19%
- m5.2xlarge：3.49%
- r6gd.2xlarge：1.12%
- 其他（含 r5.xlarge、r5d.2xlarge、m5.xlarge 等）：4.79%

**架构分布**：

- amd64：17.32%
- arm64：82.68%

*ClickHouse server 与 keeper 节点的占比（黄色 = arm64，蓝色 = amd64）*

![1_graviton.png](https://clickhouse.com/uploads/1_graviton_1071f52532.png)

*Server 节点分布（AMD64 vs. ARM64，不含 24.xlarge，因为它在 m6 和 m7 里没有对应规格），剩余 10% 位于因 AWS 容量而无法使用 Graviton 的区域*

![2_graviton.png](https://clickhouse.com/uploads/2_graviton_0aa87f4587.png)


### 性能基准与分析：结果

[我们完整的基准计划](https://pastila.nl/?cafebabe/0ff5789e951d51d89cc7696a4d926ad1.html)覆盖了多样化的负载，模拟真实世界的使用模式。结果很有说服力：在广泛的查询范围内，我们观察到整体性能提升约 **25%**。

![3_graviton.png](https://clickhouse.com/uploads/3_graviton_8723f4b2c1.png)

以下是三个体现性能改善的案例：

#### 案例一：CI 日志集群

我们在一套 CI 日志集群上测试了性能，该集群收集所有构建与测试的数据——一套每天处理约 200 万个测试的系统。集群承载：

- 4.3 万亿行
- 65 TiB 压缩数据
- 1.39 PiB 未压缩数据

测试一条扫描超过 1 万亿条记录的重查询，结果是：

- 迁移前：2.8545 亿行/秒，99.90 GB/s
- 迁移后：3.1699 亿行/秒，110.93 GB/s
- 结果：约 10% 的性能提升

提升幅度不大，主要原因是读 S3 时受网络带宽限制，我们本应改用网络优化型实例。

#### 案例二：公开 demo 的性能

我们的公开 demo（[adsb.exposed](https://adsb.exposed/)）展现了更显著的提升，对比如下：

- r6i.metal：16.27 GB/sec
- r8g.24xlarge（Graviton 4）：26.71 GB/sec
- 结果：64% 的性能提升

#### 案例三：ClickBench 性能

我们跑了 ClickBench——一个模拟分析型负载的标准化基准。测试使用 32 个并发用户，命令为 `clickhouse-benchmark -c32 -i1000 < queries.sql`。[结果可以在这里查看](https://pastila.nl/?0001ba6/c224ddf960900f4f2d0d9e100cef5445.html)。

| 实例 | QPS | 相对基线 |
| :---- | :---- | :---- |
| r7i.8xlarge | 2,800 | 基线 |
| r7g.8xlarge | 3,500 | \+25% |
| r8g.8xlarge | 4,595 | \+64% |

ClickBench 是公开的，地址在 [https://benchmark.clickhouse.com/hardware](https://benchmark.clickhouse.com/hardware)。任何人都可以在自己的硬件上跑这些基准并提交结果，以比较不同的系统配置。[这份演讲](https://presentations.clickhouse.com/2024-aws/index.html)和这场 [Twitch 直播](https://m.twitch.tv/videos/2152236905)也对此做了更详细的讲解。

更多外部基准也可以在这里看到：[https://www.phoronix.com/review/aws-graviton4-benchmarks/6](https://www.phoronix.com/review/aws-graviton4-benchmarks/6)。

#### Graviton4：相对 Graviton3 的性能提升

我们在 us-east-1 的 r8g 实例上对比了 Graviton4 与 Graviton3，结果是：

- 跨查询类型平均提升 23–30%
- 某些查询最高提升 76%
- 性能随核心数增加而扩展，但在所有负载上并非线性

测试同时使用了 r8g.8xlarge 和 r8g.24xlarge 实例，以评估单核性能与扩展特性。从简单聚合到复杂分析负载，各类查询模式上的改善都是一致的。

这些来自 Graviton4 的结果表明，在我们最初迁到 ARM 架构之后，仍有相当大的性能增益。

## 结论

我们走向 AWS Graviton 的旅程说明，对于 ClickHouse 这类数据密集型负载，ARM 架构可以同时大幅改善性能与效率。从验证兼容性、重写自动扩缩容策略，到为多架构构建调整 CI/CD，每个阶段都需要细致的规划与执行。最终的结果——更好的查询性能、更低的运营成本、更具适应性的基础设施——让我们更加确信：基于 ARM 的方案已经可以正式上场。

我们希望这份技术综述对正在考虑类似迁移的人有所帮助。如果你也考虑转向 ARM，欢迎提出问题和反馈；随着我们进一步打磨和优化 AArch64 部署，期待继续这场对话。

---

## 总结

- **ARM 是 ClickHouse 的长期投入，不是临时试水。** 从 2016 年的首个 AArch64 构建到 2024 年的生产全量落地，中间补齐了交叉编译、Neon 优化、JIT、profiling 与完整测试套件——没有这些，82.68% 的 arm64 占比是拿不到的。
- **换架构之前先量化基线。** 官方先用 ClickBench「类似」的基准同时测 arm64 与 amd64，又按 cohort 灰度上线并预置回滚流程，把「架构迁移」当成一次普通的变更风险管理来做。
- **收益高度依赖瓶颈位置。** CI 日志集群因读 S3 受网络限制只提升 10%，而纯计算密集的 `adsb.exposed` 提升 64%。如果你的负载卡在网络或磁盘，换 CPU 架构收益有限，应先换网络优化型实例。
- **存算分离让迁移不需要搬数据**，但混合实例的自动扩缩容会引入「架构跳变」：Pod 可能从 x86 大规格被缩到 ARM 小规格。文中用内存规格对齐、webhook 动态调度、超额配置来化解。
- **Graviton4 相对 Graviton3 仍有 23–30% 的平均提升**，说明这一代际红利还没吃完；但多核扩展并非线性，容量规划不能按核心数简单外推。
