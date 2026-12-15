# 面向批量数据加载的 ClickPipes：新增 S3 与 GCS 支持

> 原文标题：ClickPipes for Batch Data Loading: Introducing S3 and GCS Support
> 原文链接：https://clickhouse.com/blog/s3-gcs-clickpipes-beta
> 发布日期：2024-04-17

---

## 核心要点

- ClickPipes 在 Kafka 连接器之后新增 **Amazon S3** 与 **Google Cloud Storage** 两个对象存储连接器，发布时处于 beta 阶段。
- 目标是解决「从零加载数十亿甚至数万亿行」时的中断风险：任务越久越容易碰上网络抖动，中断还会把目标表留在难以恢复的中间状态。
- 韧性靠三件事：用临时 staging 表把每一批数据变成可重放的原子单元、用 [KeeperMap](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map) 持久化任务进度以支持暂停/恢复、以及 ClickPipes 本身的基础设施。
- beta 阶段只做批量加载：按[通配模式](https://clickhouse.com/docs/en/integrations/clickpipes#s3--gcs-clickpipe-limations)把远端 bucket 里匹配的文件全部导入；出于效率考虑会**跳过大于 1 GB 的文件**，建议自行按 1 GB 切分。
- 支持 JSON、CSV、TSV、Parquet 及其压缩版本；认证方式包括公共 bucket、AWS Access Key ID/Secret 或 Google HMAC 密钥，S3 还支持 IAM role 方式。
- 全部数据插入完成后连接器进入「completed」状态；GA 版本将开启「continuous mode」，让匹配到的新文件随到随入，把任意对象存储 bucket 变成 ClickHouse Cloud 的暂存区。

## 导读

这篇是 ClickPipes 对象存储连接器的发布公告，但它把设计动机讲得比一般公告清楚：批量导入的真正难点不是吞吐，而是「中断之后怎么办」。作者给出的答案是三件工程手段的组合——staging 表的原子性、KeeperMap 的进度持久化、以及可暂停可恢复的编排。读完你能知道 beta 阶段的能力边界（只有批量，没有持续摄入、单文件 1 GB 上限）以及一个可直接拿来验证的公开测试文件。如果你在评估「对象存储里的历史数据怎么搬进 ClickHouse Cloud」，这篇交代了官方路径和当前的限制。

---

## 引言

继 [ClickPipes for Kafka](https://clickhouse.com/blog/clickpipes-is-generally-available) 取得成功之后，我们很高兴宣布连接平台的扩展：新增面向 Amazon S3 和 Google Cloud Storage（GCS）的连接器，目前处于 beta 阶段。

![1.png](https://clickhouse.com/uploads/1_19f50881f7.png)

## 大规模批量数据加载

把数十亿（甚至[数万亿](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)！）行数据从零加载进一个 ClickHouse 服务，会因为任务耗时过长而带来一些挑战。过程越久，遇到瞬时问题的风险就越大，比如一次网络抖动就可能让数据加载停滞或中断。而中断还可能把目标表留在一个部分完成的状态，这种状态很难恢复。新的 ClickPipes 对象存储连接器（Amazon S3 与 Google Cloud Storage，GCS）就是为了攻破这些障碍而设计的，确保无论摄入多少数据，加载过程都能平滑、不中断地完成。

这些数据加载任务之所以有韧性，关键在于聪明而高效地利用了 ClickHouse 目标服务的摄入能力：一套量身定制的编排，借助临时 staging 表提供可重复的原子数据管理单元；一个自定义的 [KeeperMap](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map) 状态用来跟踪进度并暂停/恢复任务；以及 ClickPipes 底层基础设施的韧性。如果你好奇，可以在我们关于 [ClickLoad](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#the-core-approach) 的文章里了解这个功能的核心逻辑——那是一个实现了类似编排思路的开源 Python 脚本。

![2.png](https://clickhouse.com/uploads/2_5647202141.png)

> 💡 **译注**：为什么必须用临时 staging 表 + KeeperMap，而不是「读一个文件、直接 INSERT 进目标表」？因为批量导入的失败模式是「跑到一半断了」，而 ClickHouse 的 INSERT 一旦提交就是一个不可分的 part。如果直接把文件流式灌进目标表，中断时目标表里就有了半份数据，你既不知道断点在哪、也无法安全重跑（重跑会重复计数）。拆成「先完整写入 staging 表 → 再原子替换/插入目标表 → 最后在 KeeperMap 里记账」三步，任何一步失败都能从上一个已提交的批次继续，代价只是一次额外的数据拷贝。

## 持续加载

在 beta 阶段，S3 和 GCS 的 ClickPipes 连接器将提供批量数据加载能力。一个摄入任务会把某个远端 bucket 中被[模式](https://clickhouse.com/docs/en/integrations/clickpipes#s3--gcs-clickpipe-limations)匹配到的所有文件加载进 ClickHouse 目标表。注意，出于效率考虑，ClickPipes 会跳过大于 1 GB 的文件，我们建议把更大的文件切成 1 GB 的块。

![s3_CP.gif](https://clickhouse.com/uploads/s3_CP_ad92afc7ab.gif)

一旦所有数据都成功插入目标表，ClickPipe 对象存储连接器就会进入「completed」状态。在 GA 发布中，我们会启用「continuous mode」：ClickPipes 任务将持续运行，把陆续到达远端对象存储 bucket 的匹配文件持续摄入。这将使用户能够把任意对象存储 bucket 变成一个完整的暂存区，用来向 ClickHouse Cloud 摄入数据。

![4.png](https://clickhouse.com/uploads/4_7b53b840b3.png)

![5.png](https://clickhouse.com/uploads/5_8095c9bfd9.png)

## 支持的格式与认证

在这个 beta 版本中，对象存储连接器支持 JSON、CSV、TSV 和 Parquet 格式（以及它们的压缩版本）。在认证方式上，ClickPipes 支持公共对象存储 bucket，以及带凭据认证（AWS Access Key ID 与 Secret，或 Google HMAC 密钥）的私有 bucket。Amazon S3 bucket 还支持基于 IAM role 的认证。

## 今天就试一试！

从今天起，你可以在 ClickPipes 菜单（Data Sources > ClickPipes）里使用新的对象存储 beta 连接器。你可以接自己的 S3 bucket，也可以直接用下面这个托管在我们公共 bucket 上的测试文件快速验证（69 MB）：

```
https://datasets-documentation.s3.eu-west-3.amazonaws.com/github/github-2022-flat.ndjson.gz
```

![6.png](https://clickhouse.com/uploads/6_07d27aaf60.png)

文档以及更多关于如何上手的内容可以在[这里](https://clickhouse.com/docs/en/integrations/clickpipes)找到。和往常一样，我们很乐意听到你的反馈和建议（[联系我们](https://clickhouse.com/company/contact?loc=clickpipes-s3-beta-blog)）。随着我们继续把 ClickPipes 演进成 ClickHouse Cloud 的终极连接平台，敬请期待更多更新与增强。

---

## 总结

- **beta 的能力边界要记住**：只有一次性批量加载，任务跑完即进入「completed」；文件到达不会被自动感知，持续摄入要等 GA 的 continuous mode。
- **1 GB 是硬限制**：连接器出于效率考虑直接跳过大于 1 GB 的文件，而且不会报错让你察觉，所以导入前先确认 bucket 里最大的文件，必要时自行切分。
- **韧性来自编排层而非引擎本身**：staging 表提供原子重放单元、KeeperMap 记录断点、ClickPipes 负责调度，三者缺一不可。自己实现类似逻辑时，最容易漏掉的恰恰是「记账」这一步。
- **格式与认证覆盖面**：JSON/CSV/TSV/Parquet 及其压缩版本都能用；私有 bucket 用 Access Key 或 HMAC，S3 另有 IAM role 方式，选型时按现有权限体系挑。
- **验证成本很低**：官方提供了一个 69 MB 的公开 NDJSON 测试文件，可以先跑通端到端流程再动生产数据。
