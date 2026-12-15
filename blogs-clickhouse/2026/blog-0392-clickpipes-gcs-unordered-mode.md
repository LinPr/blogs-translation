# GCS ClickPipes 的 unordered 模式现已可用

> 原文标题：Unordered mode for GCS ClickPipes is now available
> 原文链接：https://clickhouse.com/blog/clickpipes-gcs-unordered-mode
> 发布日期：2026-03-16
> 原文作者：Marta Paes

---

## 核心要点

- GCS ClickPipes 新增 **unordered 模式**（即「Any order」摄取模式），不再要求文件名按字典序递增，文件以任意顺序落入 bucket 都能被摄取。
- 实现方式从「每 30 秒轮询 bucket 找下一个文件」改为**监听 Pub/Sub 通知**：bucket 配置 `OBJECT_FINALIZE` 事件通知，文件落地即触发处理。
- 解决的问题是回填与迟到数据：`events_2024-11-30.parquet` 在 `events_2024-12-03.parquet` 之后到达时，旧模式下会被**直接忽略**。
- 每个文件仍用 metadata store 跟踪处理状态，跨系统失败会自动重试，并保证 **exactly-once** 语义，重复处理不会在目标表中产生重复行。
- 配置需要额外步骤：创建 Pub/Sub topic、配最小权限 service account、用 `gcloud storage buckets notifications create` 注册通知（此步骤无法在 Console 中完成），官方建议同时配置 **Dead-Letter topic**。
- 该能力此前已在 Amazon S3 可用，官方计划不久后扩展到 **Azure Blob Storage**，以实现所有对象存储 ClickPipes 的功能对齐。

## 导读

对象存储摄取看起来简单——列一下文件、按名字排序、依次读取——但这套设计隐含假设「文件名和时间顺序一致」，一旦要做历史回填、重放失败批次或处理迟到数据，假设就崩了。GCS ClickPipes 的 unordered 模式把「轮询比较文件名」换成「订阅新文件事件」，从根上取消了顺序依赖。这篇文章讲清了旧模式为什么会漏文件、新模式的链路怎么串起来、exactly-once 是在哪一层保证的，以及动手前必须在 `gcloud` 里补的那一步配置。如果你正在用 GCS 做数据湖并打算接 ClickHouse，这篇的配置顺序值得照着走一遍。

---

> *以**任意顺序**把 Google Cloud Storage 中的数据摄取进 ClickHouse Cloud，实现事件驱动的极速分析。文件不再需要遵循字典序。*

几个月前，我们通过[支持以任意顺序摄取文件](https://clickhouse.com/blog/clickpipes-s3-unordered-mode)（也就是 unordered 模式）消除了 S3 ClickPipes 上一个最大的易用性硬伤。现在，借助 [Google Cloud Storage 的 Pub/Sub 通知](https://docs.cloud.google.com/storage/docs/pubsub-notifications)，我们把这套能力扩展到了 Google Cloud Storage（GCS）连接器。

![GCS unordered 模式示意](https://clickhouse.com/uploads/gcs_unordered_mode_fd4559c5df.png)

这意味着你不必再操心文件是否按字典序落进 bucket：在 unordered 模式下，我们只是监听新文件的通知，文件一落入 GCS bucket 就立即摄取。无论是回填、重试、迟到数据，还是其他任何造成乱序的原因，现在都覆盖到了。

---

## 今天就开始使用

今天就注册 ClickHouse Cloud，试用 ClickPipes 的 GCS 连接器！

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-103-get-started-today-sign-up&utm_blogctaid=103)

---

## 为什么这件事很重要？ {#why-is-this-a-big-deal}

默认情况下，GCS ClickPipe 假设文件是以字典序加入 bucket 的，并依赖这个隐式顺序来依次摄取文件。这意味着任何新文件*必须*在字典序上大于上一个已摄取的文件，而这在现实世界里并不总是成立。例如，名为 `events_2024-12-01.parquet`、`events_2024-12-02.parquet` 和 `events_2024-12-03.parquet` 的文件会按序被摄取，但如果之后有一个名为 `events_2024-11-30.parquet` 的回填文件落入 bucket，它就会被忽略。

这显然不合理。

在 unordered 模式下，这个限制不再适用：ClickPipe 不再每 30 秒轮询 bucket 寻找下一个待处理文件，而是等待新文件的通知。通知到达时，ClickPipes 直接去处理那个文件，不管它与已处理文件的相对顺序如何。虽然这需要一点额外配置，但在面对数百万个对象时，这是一种更健壮、更可扩展的做法。

## 它是如何工作的？ {#how-does-it-work}

要把 GCS ClickPipe 配置成摄取没有隐式顺序的文件，你需要配置从 bucket 到 Pub/Sub topic 的通知。ClickPipes 随后就能监听 `OBJECT_FINALIZE` 事件，并摄取任何新文件，不受文件命名约定的限制。

![GCS 通知驱动摄取链路](https://clickhouse.com/uploads/564927906_277a62f5_799d_4d30_951d_35ebc8b346f2_56abffa4ed.jpg)

_**Unordered 模式：** 文件以**任意顺序**落入 GCS（A），并触发 Pub/Sub 通知（B-C）。ClickPipes 在指定路径下拉取并处理文件，用 metadata store 跟踪状态（1-5）。数据以 exactly-once 保证写入目标表（6）。_

***「那失败怎么办？」*** 因为上述步骤横跨多个系统、并不在一个事务里完成，失败可能发生在任何一步——从 GCS 读取、标记文件已处理、向 ClickHouse 插入数据，等等。一旦发生失败，ClickPipes 会自动重新处理该批次。***「那重复怎么办？」*** 即使文件被多次重新处理，GCS ClickPipe 仍保证 exactly-once 语义，不会有重复数据进入你的目标表。

{{< figure src="/images/posts/clickhouse/blog-0392-clickpipes-gcs-unordered-mode/01-flow.svg" caption="unordered 模式链路：文件以任意顺序落入 GCS 即触发 Pub/Sub 通知，ClickPipe 按通知逐文件处理，用 metadata store 记录状态，重试时靠它去重以实现 exactly-once。" >}}

> 💡 **译注**：旧模式的根本问题是「用文件名充当游标」——游标只能单调前进，所以任何字典序更小的文件天然不可见。换成事件驱动后，游标不再是文件名，而是 metadata store 里每个文件各自的处理状态，乱序和重试因此都不再有害。代价是链路里多了一个 Pub/Sub 依赖：通知丢失或订阅积压会直接表现为数据延迟，所以官方建议配 Dead-Letter topic——它不是可选的美化项，而是出问题时唯一能看到失败通知的地方。

我们来看看实际操作。

### 创建一个 Pub/Sub topic {#create-a-pubsub-topic}

*以下步骤假设你已经有一个存有数据的 GCS bucket，并且拥有足够的权限在 Google Cloud 账号中管理 IAM 角色和创建新资源。*

**1\.** 在 Google Cloud Console 中，进入 **Pub/Sub > Topics > Create topic**。创建一个带默认订阅的新 topic，并记下 **Topic Name**。

**2\.** 配置一个[服务账号](http://docs.cloud.google.com/iam/docs/keys-create-delete)，授予允许 ClickPipes 列出并读取指定 bucket 中对象、以及消费和监控 Pub/Sub 订阅通知所需的最小权限集合。

![](https://clickhouse.com/uploads/gcs_unordered_mar2026_image1_5969bf8711.png)

**3\.** 配置 GCS bucket，在有新对象落入时向 Pub/Sub 发送通知。这一步无法在 Google Cloud Console 中完成，必须使用 `gcloud` 或你惯用的编程接口。

**3.1.** 使用 `gcloud` 为 GCS bucket 添加通知配置，针对 `OBJECT_FINALIZE` [事件类型](https://docs.cloud.google.com/storage/docs/pubsub-notifications#events)触发通知：

```bash
# Create a Pub/Sub notification for new objects in the bucket
gcloud storage buckets notifications create "gs://${YOUR_BUCKET_NAME}" \
--topic="projects/${YOUR_PROJECT_ID}/topics/${YOUR_TOPIC_NAME}" \
--event-types="OBJECT_FINALIZE" \
--payload-format="json"

# List the Pub/Sub notifications in the bucket
gcloud storage buckets notifications describe
```

我们强烈建议同时配置一个 [**Dead-Letter topic**](https://docs.cloud.google.com/pubsub/docs/dead-letter-topics)，这样失败的通知更容易调试和重试。到此为止——你已经可以创建一个 ClickPipe，在任何新文件落入 bucket 时持续摄取数据了！

### 创建一个 ClickPipe {#create-a-clickpipe}

**1\.** 在 ClickHouse Cloud 控制台中，进入 **Data Sources > Create ClickPipe**，然后选择 **Google Cloud Storage**。填写连接 GCS bucket 的详细信息，认证方式选择 **Service account**，并提供 `.json` 格式的服务账号密钥。

**2\.** 打开 **Continuous ingestion**，然后选择新增的 **Any order** 摄取模式以启用 unordered 模式。填入你的 Pub/Sub 订阅路径。

![](https://clickhouse.com/uploads/gcs_unordered_mar2026_image5_01fc577707.png)

**3\.** 点击 **Incoming data**。为目标表定义 **Sorting key**（非常重要），并按需调整映射后的 schema。最后为 ClickPipes 数据库用户配置角色。

![配置 Any order 模式与 Sorting key](https://clickhouse.com/uploads/cp_gcs_unordered_26a91e8d0f.gif)

**4\.** **坐下放松。** ClickPipes 现在会对 bucket 做一次初始扫描，然后在新的通知事件到达时开始处理文件。🚀

如果觉得点击太多，好消息是 ClickPipes 在 [ClickHouse Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs) 中有完整支持，所以你可以从头到尾用代码配置这套方案。

## 下一步是什么？ {#whats-next}

我们很高兴通过 GCS ClickPipes 新增的 unordered 模式，把更复杂的对象存储摄取模式带入 ClickHouse Cloud——你依然得到完全托管、全速的体验，只是多了些灵活性！该功能同样适用于 Amazon S3 数据源。我们计划在不久的将来把支持扩展到 Azure Blob Storage，以确保**所有**对象存储 ClickPipes 的功能对齐。

如果你有任何反馈，或在配置 ClickPipes 时遇到问题，请联系我们的团队！分步说明、常见问题与坑点请参阅 [GCS ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/object-storage/gcs/get-started)。

*准备好消除 ETL 的复杂度、降低数据搬运成本了吗？[今天就用 GCS ClickPipe 连接器试试](https://clickhouse.com/cloud/clickpipes)，体验与 ClickHouse Cloud——世界上最快的分析数据库——完全托管、原生的集成。*

---

## 准备好消除 ETL 的复杂度、降低数据搬运成本了吗？

今天就用 GCS ClickPipe 连接器试试，体验与 ClickHouse Cloud——世界上最快的分析数据库——完全托管、原生的集成。

[今天就用 GCS ClickPipe 连接器试试](https://clickhouse.com/cloud/clickpipes?loc=blog-cta-102-ready-to-eliminate-your-etl-complexity-and-reduce-your-data-movement-costs-try-the-gcs-clickpipe-connector-today&utm_blogctaid=102)

---

## 总结

- **顺序依赖是被显式取消的**：unordered 模式不再用文件名做游标，而是用 metadata store 记录每个文件的处理状态，因此乱序落地的文件（尤其是回填文件）不会再被跳过。
- **代价是一条 Pub/Sub 依赖**：需要创建 topic、配最小权限 service account、用 `gcloud` 注册 `OBJECT_FINALIZE` 通知，Console 里做不了通知注册这一步。
- **重试是安全的**：链路跨系统、无单一事务，失败会自动重跑批次；exactly-once 由状态跟踪 + 去重保证，不必担心重复行。
- **Dead-Letter topic 强烈建议配上**：失败通知没有地方可查时排查会非常困难，这一步省不得。
- **Sorting key 仍需认真选**：摄取顺序自由了，但目标表的排序键依旧决定后续查询和合并的效率，建表时不能随手填。
- **适用范围**：GCS 与 S3 已支持，Azure Blob Storage 尚未支持，跨云统一方案时要留意这个差异。
