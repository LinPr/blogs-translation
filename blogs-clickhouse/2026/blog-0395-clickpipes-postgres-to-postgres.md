# ClickHouse Cloud 推出 Postgres 到 Postgres 版 ClickPipes

> 原文标题：Introducing Postgres to Postgres ClickPipes in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/clickpipes-postgres-to-postgres
> 发布日期：2026-06-11
> 原文作者：Amogh Bharadwaj

---

## 核心要点

- Postgres by ClickHouse（现已进入 [public beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)）新增 **Postgres to Postgres ClickPipes**，把跨服务商的 Postgres 迁移做成全托管流程，目标是「最小停机 + 最小运维负担」。
- 迁移难点不在搬表：索引、约束、序列、触发器都承载业务逻辑，必须一起对齐，否则迁移后应用行为会变。
- 核心组件是 **自动化 schema dump**：ClickPipes 在后台完成 dump 与 restore，无需用户安装 `pg_dump` / `psql`，并覆盖 TLS / 证书 / 私网链路、角色冲突、版本兼容、单次往返、事务化幂等重试等边界情况。
- 底层由 **PeerDB** 驱动：**并行初始加载**把 TB 级数据的搬迁时间从「天」压到「小时」，**可靠 CDC** 始终读源端复制槽，支持列自动新增传播与 TOAST，避免割接期昂贵的重同步。
- pull 与 push 两个过程相互独立且全程包着重试，因此可以按失败重试次数触发**邮件与 UI 铃铛通知**；也保留了 manual mode 供有特殊需求的用户自建流程。

## 导读

这篇文章讲的是把 Postgres 从一个服务商搬到另一个服务商时，真实会卡在哪里。结论是：难点从来不是「把表拷过去」，而是 schema 里的索引、序列、触发器、角色这些对象要一并正确重建，同时还要在不停机的前提下用 CDC 持续追平。作者先列出当前主流迁移路径的四个痛点（运维复杂度、专业门槛、大库慢且不可见、在线迁移依赖高可靠 CDC），再逐一说明 Postgres to Postgres ClickPipes 怎么把它们收进托管服务。读完你会知道这套服务到底替你做了哪些事、哪些边界情况已经被覆盖，以及不适用时还有 manual mode 这条退路。

---

在服务商之间迁移 [Postgres](https://www.postgresql.org/) 往往需要用户付出比预期更多的手工劳动。这篇博客讨论当前迁移路径的挑战，以及 [Postgres by ClickHouse](https://clickhouse.com/cloud/postgres)（现已进入 [public beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)！）中新的 **Postgres to Postgres ClickPipes** 如何实现无缝的、**全托管**的迁移，同时把停机时间与运维开销降到最低。

## 当下 Postgres 迁移的复杂度 {#the-complexity-of-postgres-migrations-today}

要做到真正「对等」的迁移体验，对 Postgres 到 Postgres 的迁移至关重要。一个 Postgres 数据库远不只是一堆表的集合：索引、约束、序列、触发器以及其他数据库对象，每一个都在支撑核心业务逻辑的运行。正确地保留这些对象，是迁移后应用行为保持一致的先决条件。

尽管如此，大多数托管 Postgres 服务商只是把用户指向各种工具的文档，缺少专门为迁移打造的全托管工具。

把这些工具拼装成一条可靠的迁移工作流，会带来若干麻烦：

* **运维复杂度成为采纳门槛。** 用户需要自己安装和管理命令行工具、生成 schema dump、正确地恢复它们，并亲自协调整个迁移过程。
* **迁移需要许多用户并不具备的专业知识。** 虽然 [`pg_dump`](https://www.postgresql.org/docs/current/app-pgdump.html) 与 [`pg_restore`](https://www.postgresql.org/docs/current/app-pgrestore.html) 是很强大的工具，但它们把 Postgres 的各种细节暴露给用户。这提高了出错风险，也让迁移显得更加令人生畏。
* **大规模迁移又慢又不透明。** 标准的 `pg_dump` / `pg_restore` 或原生逻辑复制工作流在大型数据集上可能耗时数小时，同时对进度或失败几乎不提供可见性。监控这些长时间运行的管道本身常常就变成了运维负担。[这份基准测试](https://clickhouse.com/blog/practical-postgres-migrations-at-scale-peerdb#benchmarking-large-postgres-migrations)对此有深入分析。
* **在线迁移需要高度可靠的 CDC。** 团队通常依赖变更数据捕获（CDC）在准备受控割接的同时保持目标端持续同步。由于从头重启的代价很高，CDC 管道必须高度可靠。

## 推出 Postgres to Postgres ClickPipes {#introducing-postgres-to-postgres-clickpipes}

为了解决上一节讨论的挑战，我们在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里为 Postgres by ClickHouse 构建了一个全托管的 Postgres 迁移服务。Postgres to Postgres ClickPipes 把搭建和运行一次迁移所涉及的绝大部分运维复杂度都抽象掉了。

![](https://clickhouse.com/uploads/postgres_clickpipes_jun2026_image3_ef085baf50.jpg)

### 自动化 schema dump {#automated-schema-dump}

它的关键特性之一是[**自动化 schema 迁移**](https://github.com/PeerDB-io/peerdb/pull/4283)。用户不再需要安装并运行 `pg_dump`、`psql` 这类工具，ClickPipes 会在底层完成 schema 的 dump 与 restore。

既然我们把这件事从用户那里抽象掉了，就确保覆盖了可能遇到的各种边界情况。下面列出几个要点：

* 支持到源端的**安全连接**，包括 TLS、证书，甚至 private link。
* 避免 **Postgres 角色**引起的冲突。这些角色完全可以在割接时再创建，数据搬迁本身并不需要它们。
* 处理源端与目标端 **Postgres 版本**的差异。`pg_dump` 的版本与源服务器版本必须相互兼容。
* 向目标端应用时采用**单次往返**连接，降低延迟。否则在 dump 文件里逐条语句顺序执行可能耗时很长，进而撞上超时。
* **事务化**地应用 schema dump，以支持**幂等**重试。这给了用户灵活度与随时做修正和调整的空间，不必重建 ClickPipe。
* dump 错误会立刻显示在 ClickPipes UI 中，同时通过**通知**发出。

在 ClickHouse Cloud 内部执行这些操作还带来**就近部署（colocation）**的好处——schema dump 与初始加载在靠近源数据库的位置执行，因此比你从本机跑更快。

对于有特殊需求的用户，ClickPipes **也支持手动模式**，允许自定义迁移工作流，并附有相关文档的链接。

![](https://clickhouse.com/uploads/postgres_clickpipes_jun2026_image2_5477b13b51.png)

### 并行初始加载与可靠的 CDC {#parallel-initial-loads-and-reliable-cdc}

Postgres to Postgres ClickPipes 由 PeerDB 驱动，它为在线迁移提供两项关键能力：**并行初始加载**，把 TB 级数据的搬迁时间从数天缩短到数小时；以及**可靠的 CDC**，始终读取源端的复制槽，并支持**列自动新增**传播与 TOAST 等特性，避免割接期间昂贵的重同步。

想深入了解，可以看我们早前的这篇博客（[链接](https://clickhouse.com/blog/practical-postgres-migrations-at-scale-peerdb#benchmarking-large-postgres-migrations)）。

### 重试机制与告警 {#retry-mechanisms-and-alerting}

Postgres to Postgres ClickPipe 对拉取与推送两侧的瞬时错误都具备韧性，两个过程彼此独立，且有重试包裹着每一项活动。

除了健壮性，这也让我们能实现更聪明的**通知系统**，可以按失败重试的次数发送邮件与 UI 铃铛通知。

![](https://clickhouse.com/uploads/postgres_clickpipes_jun2026_image1_710956fdde.png)

### 演示 {#demo}

下面的演示展示了上手体验：你会看到通过一个干净的分步向导、只需点几下就创建出一个 ClickPipe。

> 原文此处是一段产品演示视频（`https://clickhouse.com/uploads/PG_Auto_Full_web_1addd06105.mp4`），展示向导式的 ClickPipe 创建流程，可回到原文页面查看。

{{< figure src="/images/posts/clickhouse/blog-0395-clickpipes-postgres-to-postgres/01-flow.svg" caption="托管迁移的三段分工：源端 Postgres 的全部数据库对象先被自动 dump，ClickPipe 在服务内事务化 restore 并接上并行初始加载与 CDC，割接后应用直连 Postgres by ClickHouse，对象已保留所以行为不变。" >}}

> 💡 **译注**：为什么「事务化应用 schema dump + 幂等重试」这件事值得单列一条？因为一次 dump 文件里通常有几百到几千条 DDL，任何一条失败都会留下一个「半迁移」的目标库——表建了一半、序列没建、触发器缺失。传统做法是人工定位失败点、手工补执行，再祈祷没有副作用。把整个 dump 包在一个事务里，失败即整体回滚，重试就是从干净状态重来；代价是目标端要能承受一个大事务，收益是反复重试不会污染目标库。

## 下一步 {#next-steps}

把事务型负载迁移到 Postgres by ClickHouse 之后，你现在已经可以接上由 ClickHouse 驱动的极速**分析**能力了。下面几个链接可以帮你在几分钟内完成这件事：

* [把 Postgres 数据与 ClickHouse 集成](https://clickhouse.com/docs/cloud/managed-postgres/clickhouse-integration)
* [用我们自己的扩展 pg_clickhouse 从 PSQL 查询 ClickHouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse)

我们路线图上的下一批是一组辅助**割接**的特性，为迁移到 Postgres by ClickHouse 提供更顺畅的端到端体验。敬请期待！

## 总结

- **迁移的对等性取决于对象而非行数**：索引、约束、序列、触发器、角色都要重建，否则「数据一致」但「行为不一致」，这是最隐蔽的失败模式。
- **全托管的真正价值在边界情况**：TLS / 证书 / private link、角色冲突、dump 与 server 版本兼容、单次往返避免超时、事务化幂等重试——这些才是自建流程里最耗人的部分。
- **就近执行是常被忽略的加速项**：dump 与初始加载跑在靠近源库的云内位置，比从本地机器跑更快，也省掉了出网带宽。
- **并行初始加载 + 可靠 CDC 是停机时间的两个决定因素**：前者把 TB 级搬迁从「天」压到「小时」，后者决定了割接窗口能开多小；对列新增与 TOAST 的支持避免了一次昂贵的全量重同步。
- **notify 而不是 fail silently**：pull 与 push 相互独立、全程重试，因此失败重试的次数本身就是一个可用的告警信号。
- **边界要看清**：这是 Postgres → Postgres by ClickHouse 的迁移工具，不是通用 ETL；有特殊流程的用户走 manual mode，而不是硬掰标准路径。
