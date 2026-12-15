# 推出 Warehouses：ClickHouse Cloud 的算力与算力分离

> 原文标题：Introducing Warehouses: Compute-compute separation in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud
> 发布日期：2026-04-17

---

## 核心要点

- ClickHouse Cloud 推出 **Warehouses**：一组共享同一份数据（表、视图、函数等）的服务，每个服务有独立的 endpoint、独立的计算节点、独立的网络策略。
- 共享的部分是**数据、keeper 集群、备份（只在 primary 上做）**；隔离的部分是算力、扩缩容、idle 策略、IP 白名单，以及 read-only / read-write 角色。
- 算力之间的隔离靠三样东西撑起来：存算分离（数据放 S3）、**SharedMergeTree**（共享 keeper 上做轻量元数据同步）、Replicated database 的 **replica group** 概念（限制分布式查询与 parallel replicas 的资源边界）。
- 只有 **read-write** 服务执行后台 merge；把关键读负载放到 read-only 服务上，就完全不会被 merge 抢占资源——这是隔离的核心手段。
- 目前有 4 条限制：第一个服务必须常开不能 idle、多个 RW 服务之间的后台 merge 会互相影响、RW 服务的写入会让另一个 RW 服务无法按时休眠、`CREATE/RENAME/DROP DATABASE` 可能被 idle 服务卡住（需 `distributed_ddl_task_timeout=0`）。
- 私有预览客户反馈的数字：Cypress 从 **8 小时降到 30 分钟以内**，ABTasty 从 **30 分钟降到 30 秒**，Beehiiv 用可休眠的 ad-hoc 集群让分析师随便跑低效查询而不影响生产。

## 导读

一个大团队共用一套 ClickHouse，最怕的是某个人提了个低效的 ad-hoc 查询把生产仪表盘拖垮——quota 和 limit 只能缓解，给不了性能保证。Warehouses 解决的问题就是把这个「保证」做实：让不同的服务读同一份数据，但各用各自的算力。这篇文章讲清了共享什么、隔离什么、底层靠哪三个机制实现，以及当前版本四条必须知道的限制。如果你在 ClickHouse Cloud 上管着多团队、或读写负载互相打架，读完之后你应该能判断该开几个服务、哪个设成 read-only、以及哪些操作会踩到限制。

---

对现代云数据库服务来说，算力与算力分离（compute-compute separation）是一种优化数据库性能和资源管理的有力手段：把计算资源按具体负载、用户或业务职能隔离开。与传统资源共享模型不同，这种方式为不同类型的数据库操作——比如读和写——分配专属计算实例，从而降低它们相互干扰的风险。这种安排在需求旺盛的环境中尤其有价值，因为那里面波动的负载本来会影响查询速度和可靠性。

本文宣布 ClickHouse Cloud 引入算力与算力分离，解释它的意义，最重要的是说明它对我们的用户意味着什么。

## 什么是算力与算力分离？

数据库领域的算力与算力分离，指的是能够为不同用户、负载或操作类型分配专属计算资源，确保它们互不干扰。通过隔离计算资源，我们可以保证一条查询的性能和稳定性不会被另一个负载影响。虽然用 quota 和 limit 能部分达到类似效果，但这种做法有局限，缺少算力与算力分离所提供的灵活性和保证。

实际效果就是：用户可以拥有多个彼此隔离的计算池，它们读写同一份数据，但服务于不同任务。

## 这为什么有用？

这种分离在以下场景中极其有用：

### 1. 读写分离

在某些用例中，写操作对查询执行时间极其敏感。这类场景下，数据库里的其他查询不应影响 `INSERT` 和 `UPDATE` 的执行时间。如果数据库里存在用户直接提交、或通过 BI 工具提交的 ad-hoc 查询，这一点尤其难以做到。这类查询可能很低效、包含导致巨大资源消耗的错误，并且影响数据库中的其他查询。

借助算力与算力分离，我们可以把专属计算资源分配给最关键的负载——例如 `INSERT` 操作——确保它们的性能不受其他查询影响。在某些情况下，特定的读操作可能比写更重要。这种场景下，这些操作也会按同样的底层逻辑被分配到独立的计算资源上。

### 2. 为不同团队和职能提供专属计算资源

大公司可能有几十上百个团队和部门访问同一个数据库或数据仓库里的同一批数据。有些团队在访问同一份数据时可能需要不同的性能等级，并且不希望与他人共享计算资源，因为共享资源会导致查询性能不稳定。

此外，这些团队经常希望把自己的数据库使用成本分开，以便核算和做预算。

在这种场景下，算力与算力分离带来多重好处：

- 隔离不同团队的负载，使他们的查询不会影响彼此的性能。
- 给每个团队配置不同的计算规格和 idle 设置，让他们选择最适合自身需求的规格与成本。
- 为每个团队单独计费，让查询成本清晰可见，尤其在他们启用了 idle 的情况下。

### 3. 为不同负载提供不同的高可用等级

有些负载极其关键，另一些则可以接受较低的正常运行时间以降低成本。例如：

- 面向最终用户的产品图表和可视化应当有最高的可用性，因此应使用三个可用区。不过这类查询可能相当简单，不需要太多 CPU 和 RAM。
- ETL/ELT 查询重要且资源密集，但失败后可以自动重试。因此为这类负载只分配跨两个可用区的两个节点是可以接受的。
- 最后，可能还有重型 ad-hoc 查询，例如[复杂的星型 schema join](/resources/engineering/real-time-analytics-star-schema-joins)，它们要求大内存，由分析师手工执行。由于这个人只在工作时段（5x8）工作，他们的计算资源在闲置时可以被 idle 掉。此外，如果一个节点短暂宕机，他们也能接受偶发的查询失败。这种情况下，单个可用区里的单个节点就足够了。

在这种场景下，算力与算力分离确保每个负载都获得隔离的计算资源，并达到它期望的高可用等级。此外，它还能让使用同一数据库的不同团队实现成本分离。

## 推出 Warehouses

在 ClickHouse Cloud 中，每个数据库实例包含：

* 一组 ClickHouse 节点（或称副本）——取决于可用性设置，一个实例可以由 1 个或多个节点组成。
* 一个 endpoint（或通过 ClickHouse Cloud UI 控制台创建的多个 endpoint），带一个用于连接的 service URL（例如 `https://dv2fzne24g.us-east-1.aws.clickhouse.cloud:8443`）。
* 一个对象存储文件夹，服务把所有数据和部分元数据存在这里。
* 一个 [keeper](https://clickhouse.com/clickhouse/keeper) 实例，通常包含三个节点：

![compute_compute_01.png](https://clickhouse.com/uploads/compute_compute_01_ba2b32bcdd.png)

现在，我们引入 *Warehouses*。一个 warehouse 是一组共享同一份数据——表、视图、函数等——的服务。每个 warehouse 有一个 primary 服务（最先创建的那个）和一个或多个 secondary 服务。例如，下面这个 warehouse 包含两个服务：

![compute_compute_02.png](https://clickhouse.com/uploads/compute_compute_02_9bccc649bb.png)

这样，warehouse 里的每个服务都有它自己的：

* Endpoint——所以你可以调整哪个负载、哪个 BI 工具、哪个 ETL/ELT 系统使用哪一组节点。
* 计算节点——所以你的负载之间不会互相干扰。这也意味着你可以分别扩缩容各个服务。例如，你可以独立地：

    * 调整每个服务的节点数
    * 调整节点规格（以 GiB 计的 RAM，更大的实例同时拥有更多 vCPU）
    * 为服务设置 idle
    * 我们的 Enterprise 层级客户甚至可以为每个服务选择不同的 CPU/RAM 比例！有些负载需要更多 CPU 来做压缩/解压，另一些则需要更多内存来跑更复杂的查询。现在，这两类负载可以分开了。
* 网络访问设置——所以你可以限制应用和用户访问特定服务

以下内容是 warehouse 中所有服务共享的：

* **数据**——所有服务操作同一份数据。也就是说，一条普通的 `SELECT` 查询在 warehouse 的不同服务上执行会返回相同的数据。
* **Keeper 实例**——因为 keeper 帮助在节点之间协调和复制数据，所有使用同一份数据的服务共享同一个 keeper 集群。
* **备份**——显然我们不想从多个服务重复备份同一份数据。因此我们只在 primary 服务（warehouse 中最先创建的服务）上备份数据。
* 目前，一个 warehouse 中所有服务必须保持一致的是：
    * 云服务提供商（AWS、GCP 或 Azure）
    * 区域
    * ClickHouse 数据库版本

从 UI 角度看，第一个拥有两个以上服务的 warehouse 被创建后，属于同一个 warehouse 的所有服务会被归组在一起。下面的例子里我们有两个 warehouse：

* `DWH_pre_prod` 有四个服务
* `DWH_for_tests_us_east_1` 只有一个服务：

![compute_compute_04.png](https://clickhouse.com/uploads/compute_compute_04_93c203d689.png)

{{< figure src="/images/posts/clickhouse/blog-0588-introducing-warehouses-compute-compute-separation-in-clickhouse-cloud/01-flow.svg" caption="一个 warehouse 里的服务共享同一份 S3 数据、同一套 keeper 和同一份备份，但各自拥有 endpoint、计算节点、网络策略和读写角色，因此写、关键读、ad-hoc 分析可以互不干扰。" >}}

### 底层实现

为了实现算力与算力分离，我们主要需要解决两个问题。第一个是不同计算组之间的数据同步。第二个是确保查询负载尊重服务边界，不去使用同一 warehouse 中其他服务的资源。

ClickHouse Cloud 的两个重要架构决策帮助我们高效实现数据同步。首先，我们采用[存算分离](https://clickhouse.com/docs/en/guides/separation-storage-compute)架构。这为算力与算力分离奠定了重要基础：数据共享在同一份云厂商存储（例如 S3）中，使得不同服务之间可以快速同步数据。其次，在表 schema 和元数据的同步上，我们利用 [SharedMergeTree 表引擎](https://clickhouse.com/docs/en/cloud/reference/shared-merge-tree)在共享的 keeper 集群中实现轻量级元数据同步。

在实现算力隔离方面，我们采用了 Replicated 数据库里的 [replica group 概念](https://github.com/ClickHouse/ClickHouse/issues/53620)。这个做法确保对分布式查询或 parallel replicas 来说，负载被限制在各 replica group 内部，资源只在与该 group 同属的服务之间共享。这防止了同一 warehouse 内其他服务消耗额外的资源，维持了隔离性与效率。

> 💡 **译注**：为什么隔离要靠 replica group 而不是「别连过去就行」？因为分布式表和 parallel replicas 的典型实现是让一次查询去问「所有持有该数据的副本」，默认视野是整个集群。如果不给每个服务打上 replica group 标签，Service 2 上的并行读取就会把 Service 1 的节点也拉进来干活——隔离在设计上就破了。所以「共享同一份数据」和「共享同一份算力」在这里必须被明确拆开。

有了这些技术基础，我们就为支持算力与算力分离做好了准备。为了完整支持算力与算力分离，我们还做了以下改动：

* 我们分别监控 warehouse 内的不同服务。这让我们可以独立地对服务做 idle 和自动扩缩容。
* 出于安全考虑，我们实施了 warehouse 级别的网络隔离和存储隔离。
* 我们确保同一 warehouse 内不同服务之间的数据库同步。
* 我们在 read-only 服务上禁用 merge 和 insert 查询，确保后台任务（例如用于 mutation 的任务）不会影响 read-only 服务的性能（详见「后台操作」一节）。

### 数据库凭据

因为 warehouse 内所有服务共享同一组表，它们也共享访问控制（grant）以及用户/角色。这意味着在「Service 1」里创建的所有数据库用户也能以同样的权限（对表、视图等的 grant）使用「Service 2」，反之亦然。用户可以为每个服务使用不同的 endpoint，但用的是同一套用户名和口令。换句话说，*在单个 warehouse 内，用户是跨服务共享的*：

![compute_compute_05.png](https://clickhouse.com/uploads/compute_compute_05_43a6621b33.png)

### 网络访问控制

不过，把特定服务限制为不可被其他应用或 ad-hoc 用户访问，往往是有用的。这可以通过网络限制来实现，配置方式与目前对普通服务的配置类似。要应用这些限制，在 ClickHouse Cloud 控制台中进入对应服务的 **Service** 页签下的 **Settings**。

你可以为每个服务单独应用 IP 过滤设置，从而控制哪些应用和用户能访问哪个服务：

![compute_compute_06.png](https://clickhouse.com/uploads/compute_compute_06_b0c4f114cb.png)

### 只读 vs 读写

有时把写权限限制在某个特定服务上、只允许 warehouse 中的一部分服务写入，是有用的。这可以通过把除第一个服务之外的任何服务创建为 *read-only* 来实现（第一个服务应始终是 read-write）：

![compute_compute_07.png](https://clickhouse.com/uploads/compute_compute_07_749da423e7.png)

#### 后台操作

ClickHouse 会在后台执行若干资源密集型操作，例如数据插入后对 part 做合并。数据库随后在后台合并这些 part，这个过程可能消耗大量内存和 CPU。

为实现完整的算力与算力隔离，我们只允许 read-write 服务执行后台操作。这意味着当你把某个 read-only 服务专门用于关键读负载时，你可以确信读操作不会被 merge 影响。

然而，在存在多个 read-write（RW）服务的情况下，其中任何一个都可能为在任意服务上发起的 `INSERT` 查询执行后台 merge。这是因为 merge 并不直接绑定到触发它的查询。结果是，在少数情况下，重写操作可能互相影响，即使它们在不同服务上执行。未来我们计划引入一个专门的设置，让用户控制由哪些 RW 服务处理后台操作，并根据引发这些操作的查询在 RW 服务之间分配它们。

### Warehouses 的限制

尽管 warehouse 给 ClickHouse Cloud 带来了很大灵活性，当前实现中仍存在一些限制，我们计划后续消除它们：

1. warehouse 中的第一个服务应始终保持运行，不应被 idle。只要还存在至少一个 secondary 服务，你就不能停止或 idle 第一个服务。一旦所有 secondary 服务都被移除，你就可以重新停止或 idle 原来的服务了。

2. 如前所述，所有 read-write 服务都会执行后台 merge 操作。这意味着可能出现这种情况：`INSERT` 查询发生在 Service 1，但 merge 操作由 Service 2 完成。简单说，这意味着一个 RW 服务的负载会影响另一个 RW 服务的性能。注意 read-only 服务不执行后台 merge，所以不会把资源花在这个操作上。建议用一个单独的 RW 服务负责摄入和转换，其他需求交给 RO 服务。

3. 如果启用了 idle，一个 read-write 服务中的插入可能阻止另一个 read-write 服务休眠。由于上一条的原因，第二个服务可能为第一个服务执行后台 merge 操作。这些后台操作会让第二个服务在 idle 时无法入睡。后台操作结束后，该服务就会被 idle。read-only 服务不受影响，会立刻被 idle。

4. 默认情况下，`CREATE`/`RENAME`/`DROP DATABASE` 查询可能被处于 idle/停止状态的服务阻塞，导致这些查询无法完成。要绕过这一点，你可以在会话或查询级别加上 `distributed_ddl_task_timeout=0` 这个 setting 来执行数据库管理查询。例如：

```sql
create database db_test_ddl_single_query_setting
settings distributed_ddl_task_timeout=0
```

### 客户反馈

在发布 warehouse 之前，我们针对一部分客户启动了私有预览计划，让他们在真实生产负载中测试。以下是这些用户的一些反馈：

> "我们有一个专门的、更小的 primary 集群只用来写，它与做读的主集群隔离开。然后还有一个 ad-hoc 集群，不用时就休眠。ad-hoc 这个太棒了，它让用户可以随便跑他们那些低效查询，而不会影响生产。"
>
> Beehiiv.com

> "到目前为止运行得很好！这周 primary 服务上多了一些额外负载，我们能够把流量导到 secondary 服务，让面向客户的查询保持快速。"
>
> CommonRoom.io

> "只想留个言说声谢谢。我们现在在生产环境里跑算力与算力分离，同时用上了 `query_cache`、`allow_experimental_analyzer`、`allow_experimental_parallel_reading_from_replicas`。用上这套新配置，我们进入了一个全新的美好世界。"
>
> Vantage.sh

> "算力与算力分离让人满意。从实验来看，我们常规的计算任务现在大约只要 30 秒，而目前在 BigQuery 里要 30 分钟，因为现在我们可以把负载分开。"
>
> ABTasty.com

> "以前要 8 小时的事现在 30 分钟以内就能完成。对其他服务没有可察觉的影响。A+ 级功能。"
>
> Cypress.io

## 立即开始！

这篇博客讲述了算力与算力分离如何帮助 ClickHouse Cloud 客户实现更好的租户隔离、优化整体资源消耗和成本。

作为新客户想体验 ClickHouse Cloud 中的 warehouse，可以从[这里](https://console.clickhouse.cloud/signUp)开始 300 美元免费试用。作为现有客户，请按产品内的提示把既有部署迁移到支持 warehouse 的新层级之一，有任何问题可参考这份 [FAQ](https://clickhouse.com/docs/en/cloud/manage/jan-2025-faq)。

---

## 总结

- **一句话模型**：warehouse = 一份数据 + 一个 keeper 集群 + 一份备份，挂上 N 个各有 endpoint 和算力的服务。数据共享保证 `SELECT` 结果一致，算力隔离保证性能互不影响。
- **真正提供隔离保证的是 read-only 服务**：因为只有 RW 服务执行后台 merge，把关键读放到 RO 服务上就彻底躲开了 merge 争抢。多个 RW 服务之间仍然存在 merge 交叉，quota 之外没有硬保证。
- **底层三件套**：存算分离让数据落在 S3 上实现快速同步，SharedMergeTree 在共享 keeper 上做轻量元数据同步，Replicated database 的 replica group 把分布式查询与 parallel replicas 的负载关在本服务内。
- **四条限制里最容易踩的是第 1 和第 4 条**：primary 服务不能 idle，否则整个 warehouse 的元数据同步会断；`CREATE/RENAME/DROP DATABASE` 遇到被 idle 的服务会卡住，需要 `distributed_ddl_task_timeout=0`。
- **成本模型要跟着角色走**：RO 服务不执行 merge、可以随时 idle、可以只给单节点单可用区；RW 服务承担写入与后台任务，idle 还受其他 RW 服务影响。按角色而非按团队去配规格更贴合实际。
- **用户与 grant 是 warehouse 级共享的**，网络策略是服务级独立的。想做「同一个库、不同团队不同权限和不同入口」，得靠 IP 白名单加服务拆分，用户本身拆不开。
