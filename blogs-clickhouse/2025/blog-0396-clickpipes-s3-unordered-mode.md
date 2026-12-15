# S3 ClickPipes 的无序模式现已可用

> 原文标题：Unordered mode for S3 ClickPipes is now available
> 原文链接：https://clickhouse.com/blog/clickpipes-s3-unordered-mode
> 发布日期：2025-12-09
> 原文作者：Marta Paes

---

## 核心要点

- S3 ClickPipe 新增**无序模式**：通过 [Amazon SQS](https://aws.amazon.com/sqs/) 接收 S3 Event Notifications，文件以**任意顺序**入桶都能被摄取，不再要求字典序。
- 旧模式的硬约束是「新文件必须字典序大于上一个已处理文件」：`events_2024-12-01.parquet` → `events_2024-12-02.parquet` 能按序入库，但后到的回填文件 `events_2024-11-30.parquet` 会被直接忽略。
- 无序模式把「每 30 秒轮询桶」换成「等事件通知唤醒」，避免了每次同步都列举全部对象——后者在百万级对象时扩展性差且成本快速上升。
- 失败与重复都被兜住：任一步骤失败会自动重处理，即使同一文件被处理多次，**exactly-once** 语义保证目标表不出现重复。
- 当前仅支持 **Amazon S3**，Google Cloud Storage（GCS）与 Azure Blob Storage（ABS）的支持计划在近期跟上，以保持各 Object Storage ClickPipes 的功能对齐。
- 全流程可用 [ClickHouse Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs) 以代码方式配置，包括 SQS 队列与 IAM 角色。

## 导读

对象存储摄取有个长期存在的尴尬：绝大多数工具靠「文件名有序」这个隐含假设来增量识别新文件，于是回填、重传、迟到数据这类真实世界的常态全都变成漏数据。这篇文章介绍 ClickPipes 给出的另一条路——用 SQS 事件通知代替定时轮询，让文件到达顺序彻底无关，并用元数据存储 + exactly-once 写入兜住失败与重复。文中给出了一条完整的配置路径：建 SQS 队列、改信任策略、建 IAM 角色与内联策略、在控制台勾选 Any order。读完你能照着把这条链路从零搭起来，并知道为什么它比「每次列举全部对象」更划算。

---

## 概要

以**任意顺序**把 Amazon S3 的数据摄取进 ClickHouse Cloud，实现事件驱动的极速分析。文件不再需要遵循字典序。

当你处在一个数据集成管道的接收端，很快就会明白真实世界的数据是不讲规矩的。有时候它来了，有时候它没来。然后它来了两次，也可能是乱序到达的。对对象存储来说尤其如此，这就引出一个有意思的问题：怎样才能高效地追踪「哪些是新的」，同时又不至于一直在扫描过多的对象？

和市面上大多数工具一样，[ClickPipes](https://clickhouse.com/cloud/clickpipes?utm_source=google.com&utm_medium=paid_search&utm_campaign=21862172336_181837693625&utm_content=764403839926&utm_term=clickpipes_g_c&gad_source=1&gad_campaignid=21862172336&gclid=CjwKCAjwisnGBhAXEiwA0zEOR3kM4ZBQO0_NpfRPpYU2YWG5onZqwF-Kf8m845Ol2IJeyN96r0k8DxoCit4QAvD_BwE) 过去对这个问题的答案并不好——它只是期望你保证有*某种*规则，让文件以字典序落进桶里。**现在不用了！**

![image6.png](https://clickhouse.com/uploads/image6_b5104fce2a.png)

我们给 S3 ClickPipe 增加了一个新模式，通过 [Amazon SQS](https://aws.amazon.com/sqs/) 接收 S3 Event Notifications，从而支持以任意顺序摄取文件。无论你面对的是回填、重试、迟到数据，还是别的不确定性来源——我们都处理。

## 为什么这很重要？

默认情况下，S3 ClickPipe 假定文件是以字典序加入桶的，并依赖这个隐含顺序来顺序摄取文件。除了念起来不顺口之外，字典序还意味着任何新文件在字典序上*必须*大于上一个已摄取的文件。举例来说，名为 `events_2024-12-01.parquet`、`events_2024-12-02.parquet`、`events_2024-12-03.parquet` 的文件会按序被摄取；但如果一个名为 `events_2024-11-30.parquet` 的回填文件稍后才落到桶里，它就会被忽略。

这不太妙。

> 💡 **译注**：为什么「字典序」这种看似无害的约定会变成架构缺陷？因为它把**数据正确性**绑定在了**文件名的生成方式**上。上游只要有一次回填了更早的日期、一次重传了旧批次、甚至一次换了命名规范，对象存储就会静默地不告而取——不报错、不告警，数据就是少了。真正的修复不是在文档里加粗「请按顺序写入」，而是把「发现新文件」的机制从「按顺序扫描」换成「由事件通知驱动」，让正确性不再依赖上游的自律。

有了无序模式，这个限制就不再适用了：ClickPipe 不再每 30 秒轮询你的桶去找下一个要处理的文件，而是等待「有新文件落地」的通知。通知到达时，ClickPipes 就去处理那个文件，不管它相对之前已处理的文件处于什么位置。虽然这要求你配置事件通知，但相比另一种常见做法——每次同步都列举范围内全部对象——它更健壮、性能也更好，因为列举在你有数百万个对象时扩展性很差，成本也会快速上涨。

## 它是怎么工作的？

要把一个 S3 ClickPipe 配置成摄取没有隐含顺序的文件，你需要建立一个连接到该桶的 [Amazon Simple Queue System（SQS）](https://aws.amazon.com/sqs/)队列。ClickPipes 之后就能监听队列中与指定路径匹配的 `ObjectCreated` 事件。

![ClickPipes S3 Blog Banner.jpg](https://clickhouse.com/uploads/Click_Pipes_S3_Blog_Banner_08474993cb.jpg)

**无序模式：** 文件以**任意顺序**落到 S3（A），并触发 SQS 通知（B-C）。ClickPipes 轮询并处理指定路径下的文件，用一个元数据存储追踪状态（1-5）。数据以 exactly-once 保证插入目标表（6）。

***「那失败怎么办？」*** 由于上面这些步骤横跨多个系统、而且不是在一个大事务里完成的，失败可能发生在任何一步——从 S3 读取、把文件标记为已处理、把数据插入 ClickHouse，等等。一旦发生失败，ClickPipes 会自动重新处理这一批。*「**那重复怎么办？**」* 即使文件被多次重新处理，S3 ClickPipe 仍保证 exactly-once 语义，所以不会有重复进入你的目标表。

下面来看它实际运行。

{{< figure src="/images/posts/clickhouse/blog-0396-clickpipes-s3-unordered-mode/01-flow.svg" caption="无序模式的数据流：S3 的 ObjectCreated 事件经 SQS 唤醒 ClickPipe，ClickPipe 按路径取文件、用元数据存储记录处理状态，最后以 exactly-once 写入目标表——顺序不再是链路的前提。" >}}

### 创建一个 Amazon SQS 队列

*以下步骤假定你已有一个存有数据的 S3 桶，以及在 AWS 账户中管理 IAM 角色、创建新资源的足够权限。*

**1.** 在 AWS 控制台中进入 **Simple Queue Service > Create queue**，使用默认值创建一个新队列。

**2.** 编辑队列的信任策略，允许你 AWS 账户（`<aws-account-id>`）下的桶（`<bucket-arn>`）向该 SQS 队列（`<queue-arn>`）发送消息。

```
{
    "Version":"2012-10-17",
    "Id": "example-ID",
    "Statement": [
        {
            "Sid": "AllowS3ToSendMessage",
            "Effect": "Allow",
            "Principal": {
                "Service": "s3.amazonaws.com"
            },
            "Action": [
                "SQS:SendMessage"
            ],
            "Resource": "<sqs-queue-arn>",
            "Condition": {
                "ArnLike": {
                    "aws:SourceArn": "<bucket-arn>"
                },
                "StringEquals": {
                    "aws:SourceAccount": "<aws-account-id>"
                }
            }
        }
    ]
}
```

**3.** 在 ClickHouse Cloud 控制台中进入 **Settings > Network security information**，复制你服务的 IAM role ARN。

![image2.png](https://clickhouse.com/uploads/image2_2accfed654.png)

**4.** 回到 AWS 控制台，进入 **IAM > Roles > Create role**。选择 **Custom trust policy**，粘贴你 ClickHouse Cloud 服务的 IAM role ARN。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowAssumeRole",
      "Effect": "Allow",
      "Principal": {
        "AWS": "<ch-cloud-arn>"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**5.** 为该 IAM 角色创建一个内联策略，授予扫描与获取 S3 桶对象、以及管理 SQS 队列消息所需的权限。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "S3BucketMetadataAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketLocation",
        "s3:ListBucket"
      ],
      "Resource": "<bucket-arn>"
    },
    {
      "Sid": "AllowGetListObjects",
      "Effect": "Allow",
      "Action": [
        "s3:Get*",
        "s3:List*"
      ],
      "Resource": "<bucket-arn>/*"
    },
    {
      "Sid": "SQSNotificationsAccess",
      "Effect": "Allow",
      "Action": [
        "sqs:DeleteMessage",
        "sqs:ListQueues",
        "sqs:ReceiveMessage",
        "sqs:GetQueueAttributes"
      ],
    "Resource": "<sqs-queue-arn>"
    }
  ]
}
```

IAM 配置确实不少，但你现在已经准备好创建一个 ClickPipe，在新文件落地时持续从桶中摄取数据了！

### 创建一个 ClickPipe

**1.** 在 ClickHouse Cloud 控制台中进入 **Data Sources > Create ClickPipe**，然后选择 **Amazon S3**。填写连接你 S3 桶所需的信息，认证方式选 **IAM role**，使用上一节创建的角色 ARN。

![image5.png](https://clickhouse.com/uploads/image5_19483129ab.png)

**2.** 点击 **Incoming data**。打开 **Continuous ingestion** 开关，你会看到新的 **Any order** 摄取选项。

![image3.png](https://clickhouse.com/uploads/image3_40f8b8de3b.png)

**3.** 点击 **Parse information**。为目标表定义一个 **Sorting key**（非常重要），并对映射后的 schema 做必要调整。最后为 ClickPipes 数据库用户配置一个角色。

![image1.gif](https://clickhouse.com/uploads/image1_f958d131c1.gif)

**4. 剩下的就是等着。** ClickPipes 现在会先对你的桶做一次初始扫描，然后在新的通知事件到达时开始处理文件。🚀

如果你觉得点击次数有点多，好消息是 ClickPipes 在 [ClickHouse Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs) 中得到完整支持，所以你可以把整套配置从头到尾都写成代码。

## 接下来是什么？

我们很高兴通过 S3 ClickPipes 新的无序模式，支持更复杂的对象存储到 ClickHouse Cloud 的摄取模式——你依然得到同样的全托管、全速体验，只是多了一点灵活度。目前这个特性仅支持 Amazon S3 作为数据源。我们计划在近期把支持扩展到 Google Cloud Storage（GCS）与 Azure Blob Storage（ABS），以确保所有 Object Storage ClickPipes 的功能对齐。

如果你有任何反馈，或在配置 ClickPipes 时遇到障碍，欢迎联系我们的团队。分步说明、常见问题与踩坑提示见 [S3 ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/object-storage/s3/overview#continuous-ingestion-any-order)。

## 总结

- **无序模式换掉的是「发现新文件」的机制**：从定时列举/轮询改成 SQS 事件通知，于是文件顺序、回填、迟到都不再是问题。
- **字典序约束的实际代价是静默丢数据**：旧模式下后到的 `events_2024-11-30.parquet` 不会报错，只是永远不被摄取——这是比报错更难发现的一类故障。
- **成本判断的关键在对象数量**：每次同步列举范围内全部对象，在百万级对象时既慢又贵；事件驱动的开销与对象数基本无关。
- **失败与重复是两个不同的问题**：失败由自动重处理兜住，重复由 exactly-once 语义兜住；不要因为「有重试」就假设「可能有重复」。
- **配置工作量主要在 IAM 而非 ClickPipes**：SQS 队列信任策略 + 角色 AssumeRole + 内联策略三件套，之后控制台只需三步。
- **边界**：当前只支持 S3，GCS 与 ABS 尚未支持；不走控制台可以用 Terraform provider 全量声明。
