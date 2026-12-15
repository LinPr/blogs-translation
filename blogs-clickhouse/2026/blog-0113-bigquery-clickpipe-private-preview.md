# ClickPipes 的 BigQuery connector 进入 Private Preview

> 原文标题：BigQuery connector for ClickPipes is now in Private Preview
> 原文链接：https://clickhouse.com/blog/bigquery-clickpipe-private-preview
> 发布日期：2026-01-28
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 新增 **BigQuery connector**，目前处于 **Private Preview**，需要申请 waitlist 才能使用。
- 走 BigQuery **原生 export job**（本身免费）把表导出成压缩 Avro（按 **1 GB** 自动分片）落到中间 GCS 桶，避开查询处理费用。
- 支持表级与列级过滤、自定义列映射、`NULL` 处理，以及隐式类型映射（如 days-since-epoch 的 `DATE`、需要 base64 解码的 `BYTES`）。
- Private Preview 只支持**全量加载**，不支持增量同步和 log-based CDC；增量方案仍在评估中（timestamp 增量、按分区同步、元数据驱动触发等）。
- 已提供 `bigquery` source 类型的 OpenAPI 定义与 ClickHouse Terraform Provider 支持（**3.8.3-alpha1** 及以上）。
- 想持续同步，官方建议先用 GCS ClickPipe 接住 BigQuery 的持续导出。

## 导读

这篇文章回答的是 ClickHouse Cloud 客户在"把 BigQuery 当数仓、把 ClickHouse 当速度层"这一常见架构里的第一个门槛：数据怎么搬过去。过去团队要自己写导出脚本、处理两边的 service account 权限、手写 SQL 做 schema 映射，往往折腾好几天才能开始测第一条查询。新推出的 BigQuery ClickPipe 把这套流程收进 UI：指到 dataset、配好目标表，导出与加载交给 connector。文章还讲清了当前的能力边界——只有全量加载，增量同步仍在设计阶段，并明确征集 design partner。

## 摘要

只需几次点击就能把数据从 BigQuery 加载到 ClickHouse Cloud，用于快速探索与原型验证。这个 connector 简化了数据迁移的工作，让你可以在自己的 BigQuery 数据集上测试 ClickHouse 的实时查询性能。

把 ClickHouse Cloud 当作 BigQuery 之上的**速度层（speed-layer）**是一种越来越常见的架构：让 BigQuery 负责批处理与数据仓库，由 ClickHouse 支撑**需要亚秒级延迟的交互式查询**。随着越来越多客户采用这种架构，我们清楚地看到，把数据搬过来是上手体验中的第一个大障碍。团队往往要花好几天反复修改导出脚本、编写自定义类型转换逻辑、不断试错——而这还只是在他们能开始做原型和测查询之前。

> [*加入 waitlist*](https://clickhouse.com/cloud/clickpipes/bigquery-connector)*，今天就试用 ClickPipes 的 BigQuery connector！*

今天，我们宣布让这个集成变得毫无门槛的第一步：**ClickPipes 的全新 BigQuery connector**，进入 Private Preview！无论你是在评估 ClickHouse Cloud 能否胜任那些亚秒级查询延迟至关重要的场景，还是在探索 BigQuery 与 ClickHouse 如何在你的数据架构中协同工作，这个 connector 都提供了一条直接的路径，把数据送进 ClickHouse Cloud 做快速原型验证与性能测试。

<iframe width="768" height="432" src="https://www.youtube.com/embed/9skyBoIQbTM?si=y3LwPrrj7s5Vsi6N" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 为什么要做一个 ClickPipe？

**比自己搭管道更简单。** 以前从 BigQuery 加载数据到 ClickHouse，意味着手工把表导出到 GCS、在两个平台上分别管理 service account 权限、编写自定义 SQL、并自己处理 schema 映射。BigQuery ClickPipe 把这一切自动化：指向你的 BigQuery 数据集，配好目标表，connector 替你管理所有中间步骤。

**为持续摄入而设计。** 这个 connector 构建在 [PeerDB](http://github.com/PeerDB-io/peerdb) 之上——一个由 ClickHouse 维护的 ✨开源✨ 数据复制平台。虽然 BigQuery 没有用于 log-based CDC 的复制日志，但 PeerDB 具备支持基于查询的 CDC 以做增量同步的基础原语。我们会用它来在后续版本中增加持续摄入能力，同时评估 BigQuery 架构下合适的成本-性能折衷。

**数据搬运只是开始。** 把 BigQuery 表加载进 ClickHouse 已经能让你走很远：你可以做查询原型、验证性能、为你想要迁移的交互式负载构建 PoC。但一次成功的端到端负载迁移，还意味着翻译 SQL 查询、针对 ClickHouse 的架构优化 schema、并在（可能成千上万条）查询上校验结果。随着我们团队在 AI 辅助迁移上取得进展（近期例子见 [clickhouse.build](https://clickhouse.com/blog/clickhouse-build-agentic-cli-accelerate-postgres-clickhouse-apps)），我们也在探索如何把这一套打包给 BigQuery 和其他 connector 使用！

## 主要特性

#### 高效的批量加载

Private Preview 支持从 BigQuery 表进行**批量数据加载**。这正是大多数团队需要的第一步：加载一个有代表性的数据集、测几条查询、验证 ClickHouse 的表现符合预期。connector 把每张表导出为压缩 Avro 文件（按每文件 1 GB 自动分片）到一个中间 GCS 桶，然后并行加载进 ClickHouse Cloud。对于非常大的数据集，可以调整摄入设置与规格来加速首次加载。

#### 表级与列级过滤

connector 会自动发现你的 BigQuery 项目中（关联 service account 所授权范围内）所有 dataset 与 table。在 ClickPipes UI 中，你可以对要加载的内容做细粒度控制——单张表、整个 dataset，甚至跨不同 dataset 的多张表。

![image2.png](https://clickhouse.com/uploads/image2_4fd922a530.png)

对每张表，你可以排除特定列、自定义列映射，并配置诸如如何处理 `NULL` 值的细粒度设置。这免去了逐表导出的手工活，并且让你不写一行代码就能控制哪些数据落到 ClickHouse。

#### 隐式类型映射

connector 自动处理 BigQuery 的类型体系，包括那些无法直接映射到 ClickHouse 的复杂转换（例如以 days-since-epoch 存储的 `DATE` 值会被转成合适的 ClickHouse 日期，`BYTES` 列会被 base64 解码）。类型映射不再是你的负担，你就不必编写容易出错的转换逻辑，也不用在数据加载失败或查询返回意外结果时花时间去调边界情况。

#### Terraform 与 Open API 支持

尽管 Private Preview 只能同步整表，但对较小的表来说，做定期的全量重载是有用的。为了支持工作流自动化和以代码方式管理 ClickPipe，[ClickPipes OpenAPI 规范](https://clickhouse.com/docs/cloud/manage/api/swagger#tag/ClickPipes)中新增了 `bigquery` source 类型，ClickHouse Terraform Provider（[3.8.3-alpha1](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.8.3-alpha1) 及以上）也已支持。

## 它是怎么工作的？

为云数据仓库构建 connector 会面临一个独特的挑战：如何高效搬运（可能非常）大的数据集，同时把上游成本压到最低。新的 ClickPipes connector 使用 BigQuery 的原生导出作业（**免费！**）来避免产生查询处理费用。

![image1.jpg](https://clickhouse.com/uploads/image1_a424ad43f3.jpg)

***BigQuery ClickPipe：** 用户配置一个 ClickPipe 指向 BigQuery 中所需的目标表，提供服务账号密钥用于认证（1）。一个 BigQuery 作业把数据导出到中间 GCS 桶（2-3）。ClickPipes 从暂存桶读取（4），并把数据插入 ClickHouse Cloud 的表（5）。服务之间的认证通过 IAM 管理。*

{{< figure src="/images/posts/clickhouse/blog-0113-bigquery-clickpipe-private-preview/01-flow.svg" caption="BigQuery ClickPipe 的数据路径：原生 export job 先把表写成 1 GB 分片的压缩 Avro 落进中间 GCS 桶，ClickPipes 再从暂存桶并行读出写入 ClickHouse Cloud，全程用 IAM 授权。" >}}

**前置准备：**

* 一个包含你想导出表的 dataset 的 BigQuery 项目，以及一个 [ClickHouse Cloud 账号](https://clickhouse.com/cloud)。
* 一个 Google Cloud service account，具备 BigQuery 的 `dataViewer` 与 `jobUser` 权限，以及 GCS 的 `objectAdmin` 与 bucketViewer 权限。
* 一个专用于中间暂存的 GCS 桶。在 Private Preview 中，这个桶必须在你自己的 GCP 账号里创建。未来 ClickPipes 会自行置备并管理暂存桶。

> 💡 **译注**：为什么非要绕一次 GCS？因为 BigQuery 没有对外提供"流式拉取整表"的廉价接口——最直接的办法是执行 `SELECT *`，但那会按扫描字节计费，对几百 GB 的表就是真金白银。BigQuery 的 export job 是另一条路径：它由存储层直接把数据写成文件，不产生查询处理费用，只收 GCS 存储与出网的钱。因此 connector 的设计是"借道对象存储"：用免费的计算路径换一次落地，再用 ClickPipes 擅长的对象存储并行读取把数据灌进 ClickHouse。这也解释了为什么在增量同步上要谨慎——增量没有对应的免费导出原语，只能查询表来发现变更，成本结构完全不同。

## 下一步：增量同步

在顺利完成上手之后，客户最常提出的需求是做增量加载，让 BigQuery 与 ClickHouse 保持同步。与带事务日志的数据库不同，BigQuery 需要查询表来发现变更，或者使用 time travel 这类高级（$$）特性——这些都会推高成本。📈 我们正在评估基于查询的 CDC 策略，例如针对 append-only 表的基于时间戳的增量加载、针对时间分区数据的按分区感知同步，以及由元数据驱动的触发器以最小化查询成本。**如果增量同步对你的用例很关键，我们非常希望邀请你作为 design partner 一起打磨。**

在此期间，我们建议在通过 BigQuery ClickPipes 完成首次加载后，[使用 Google Cloud Storage ClickPipe](https://clickhouse.com/docs/integrations/clickpipes/object-storage/gcs/overview) 把 BigQuery 的数据导出持续同步到 ClickHouse Cloud。我们会在接下来几周发布如何实现这种模式的指南！

## 如何申请 Private Preview？

BigQuery connector 处于 Private Preview，按需开通。填写[这个表单](https://clickhouse.com/cloud/clickpipes/bigquery-connector)加入 waitlist，或者联系你的 ClickHouse Cloud 客户经理！我们会尽快处理请求，最坏情况下也会在你报名后几天内联系你。

我们正在积极寻找 design partner 来帮助塑造这个 connector，尤其是需要增量同步的团队，或者正在规划大规模 BigQuery 迁移的团队。你的需求与反馈会直接影响我们接下来的开发方向！

---

## 准备用你的 BigQuery 数据测试 ClickHouse 了？

在我们的基准测试中，ClickHouse 为交互式分析提供最高快 4 倍的查询速度，并带来显著的成本节省。

[立即加入 waitlist](https://clickhouse.com/cloud/clickpipes/bigquery-connector?loc=blog-cta-47-ready-to-test-clickhouse-with-your-bigquery-data-join-the-waitlist-today&utm_blogctaid=47)

---

## 总结

- **当前能力边界要看清**：Private Preview 只有全量加载（整表同步），没有增量、没有 CDC。适合"搬一份代表性数据做 PoC"，不适合当生产同步链路。
- **成本设计是核心亮点**：走 BigQuery 原生 export job 而非查询，绕开了按扫描字节计费的查询处理成本；代价是多一跳 GCS，需要自己提供暂存桶与相应 IAM 权限。
- **最小权限清单**：BigQuery 侧 `dataViewer` + `jobUser`，GCS 侧 `objectAdmin` + bucketViewer。缺 `jobUser` 导不出，缺 `objectAdmin` 写不进暂存桶，这两处是最常见的配置失败点。
- **类型映射省掉的是隐性成本**：days-since-epoch 的 `DATE`、base64 的 `BYTES` 这类"看起来能直接映射、实际不能"的转换，正是手写脚本最容易在边界数据上翻车的地方。
- **增量同步仍是开放问题**：BigQuery 无复制日志，基于查询的 CDC 必然要权衡成本；官方给出的过渡方案是先用 GCS ClickPipe 承接持续导出，这比等待 connector 支持增量更务实。
- **可纳入 IaC**：`bigquery` source 类型已进 OpenAPI 规范，Terraform Provider 3.8.3-alpha1+ 可用，但注意 alpha 版本用于生产前需评估稳定性。
