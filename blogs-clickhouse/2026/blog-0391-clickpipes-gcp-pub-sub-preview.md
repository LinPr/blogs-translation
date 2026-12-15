# ClickPipes 的 GCP Pub/Sub 连接器进入 Private Preview

> 原文标题：GCP Pub/Sub connector for ClickPipes is now in Private Preview
> 原文链接：https://clickhouse.com/blog/clickpipes-gcp-pub-sub-preview
> 发布日期：2026-06-17
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 新增 **GCP Pub/Sub 连接器**，处于 Private Preview 阶段，可把 Pub/Sub 的消息实时写入 ClickHouse Cloud，**不需要**再绕经 GCS 或自建 Dataflow 管道。
- 支持 **JSON、Avro、Protobuf** 三种常见格式，并与 **Pub/Sub Schema Registry** 原生集成，schema 和字段类型自动推断并映射到 ClickHouse 原生类型；压缩 payload 会自动识别并解压。
- 起始位置沿用 Pub/Sub 原生的 **seek** 能力，可选 latest、earliest 或指定时间戳，用于回填与故障后的点位重放。
- 可在创建 ClickPipe 时配置基于消息 **attribute 的订阅过滤**，在消息被拉取前就丢弃，直接降低摄取量与相应成本。
- 支持**按 key 有序投递**、可配置副本与自动重试；可通过 OpenAPI 以及 ClickHouse Terraform Provider **3.16.0+**（新增 `pubsub` source 类型）以 IaC 方式管理。
- Private Preview 期间按申请开通，**免费**使用。

## 导读

Pub/Sub 是 GCP 上大量服务的默认消息层——Cloud Logging、Cloud Monitoring、GKE 工作负载以及各种自定义事件生产者都会往里投数据。要把这些数据接进 ClickHouse，过去得先落 GCS 或者搭一条 Dataflow 管道，中间的运维成本和延迟都不小。这次 ClickPipes 直接把 Pub/Sub 当作一类 source，用户只需指向 topic、配置目标表，剩下订阅生命周期、schema 推断、消息投递都由连接器负责。这篇文章除了列功能点，还给了一段 Terraform 配置示例，可以看出 IaC 视角下这条管道长什么样。如果你正在评估「GCP 日志能不能不搬家就查到」，这篇值得一读。

---

## ClickPipes 的 GCP Pub/Sub 连接器

只需几次点击，就能把 Pub/Sub 里的数据流式接入，对 GCP 的基础设施日志、应用事件和运维信号做极快的分析。**无需**再经由 GCS 或 Dataflow 中转。

Pub/Sub 是 GCP 上大量服务的主要消息层：Cloud Logging、Cloud Monitoring、GKE 工作负载，以及整个 GCP 技术栈里各种自定义事件生产者。随着越来越多团队把 GCP 的基础设施日志、应用事件和运维信号送往 ClickHouse Cloud，我们希望把「把这些数据接进来」的门槛降下来。

今天我们宣布 **[ClickPipes](https://clickhouse.com/cloud/clickpipes) 的全新 GCP Pub/Sub 连接器**，现已进入 Private Preview！你可以只用几次点击，**实时**把 GCP Pub/Sub 的数据流式写入 ClickHouse Cloud，且**无需额外基础设施**。该连接器支持所有**常见格式**（JSON、Avro、Protobuf）以及 **schema registry 集成**，具备基于 attribute 的消息过滤、灵活的 seek 选项和按 key 的有序投递。与所有 ClickPipes 连接器一样，它也可以通过 OpenAPI 和 ClickHouse Terraform provider 以编程方式管理。

---

## ClickPipes 的 GCP Pub/Sub 连接器

今天加入 waitlist，试用 ClickPipes 的 GCP Pub/Sub 连接器！

[加入 waitlist](https://clickhouse.com/cloud/clickpipes?loc=blog-cta-925-gcp-pub-sub-connector-for-clickpipes-join-the-waitlist&utm_blogctaid=925#pubsub-private-preview)

---

演示视频：[在控制台中创建 GCP Pub/Sub ClickPipe](https://clickhouse.com/uploads/pubsub_compressed_23960bbecb.mp4)

## 为什么要做一个 ClickPipe？

**比自己搭管道简单。** 过去要把数据从 Pub/Sub 送进 ClickHouse，意味着绕经 GCS 或者部署一条 Dataflow 管道。Pub/Sub ClickPipe 把这些都自动处理了：指向你的 topic、配置目标表，连接器就会替你管理订阅生命周期、schema 推断和消息投递。

**为持续摄取而设计。** ClickPipes 实时消费消息，开箱即优化摄取性能，消除新鲜度与成本之间的取舍。连接器可横向与纵向扩容以应对高吞吐 topic，针对 ClickHouse Cloud 的架构做过优化，并通过可配置副本和自动重试优雅地处理失败。

**全托管，且原生属于 ClickHouse Cloud。** 内置指标、监控和详细日志让你无需额外搭建外部工具就能看清管道状态。你可以在原地编辑 ClickPipe（*例如*新增列、调整摄取设置），而不必从头重建。

## 主要特性

### 与 schema registry 集成

支持所有常见序列化格式：**JSON**、**Avro** 和 **Protobuf**；并原生集成 **Pub/Sub Schema Registry**。schema 与字段类型会被自动推断，并映射到使用 ClickHouse 原生数据类型的目标表。压缩 payload 会被**自动识别并解压**，无需额外配置。

### 可配置起始位置

起始位置支持 Pub/Sub 原生的 [seek 功能](https://docs.cloud.google.com/pubsub/docs/replay-overview)，让你精确**控制摄取从哪里开始**：latest、earliest，或指定时间戳，用于回填与故障场景下的点位重放。

### 消息过滤

在创建 ClickPipe 时，你可以基于消息 attribute 配置 Pub/Sub [订阅过滤器](https://docs.cloud.google.com/pubsub/docs/subscription-message-filter)，让消息在被订阅拉取之前就被丢弃，从而降低摄取量和相应成本。

### Terraform 与 Open API 支持

对于使用工作流自动化和基础设施即代码（IaC）的成熟 ClickPipes 部署，[ClickPipes OpenAPI 规范](https://clickhouse.com/docs/cloud/manage/api/swagger#tag/ClickPipes)以及 ClickHouse Terraform Provider（[3.16.0+](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.16.0)）中新增了 `pubsub` source 类型。下面是一个在 Terraform 中配置 GCP Pub/Sub ClickPipe 资源的例子：

```
resource "clickhouse_clickpipe" "pubsub" {
  service_id = var.service_id
  name       = var.pipe_name

  source = {
    pubsub = {
      format         = "JSONEachRow"
      project_id     = var.gcp_project_id
      topic          = var.pubsub_topic
      authentication = "SERVICE_ACCOUNT"
      seek_type      = "latest"

      service_account_key = {
        service_account_file = var.gcp_service_account_b64
      }
    }
  }

  destination = {
    table         = var.table
    managed_table = true

    table_definition = {
      engine = {
        type = "MergeTree"
      }
    }

    columns = [
      {
        name = "my_field1"
        type = "String"
      },
      {
        name = "my_field2"
        type = "UInt64"
      },
    ]
  }

  field_mappings = [
    {
      source_field      = "my_field"
      destination_field = "my_field1"
    }
  ]
}

output "clickpipe_id" {
  value = clickhouse_clickpipe.pubsub.id
}
```

> 💡 **译注**：注意 `seek_type` 和订阅过滤器解决的是两个不同层面的问题。`seek_type` 决定「从哪里开始读」，属于一次性的起点选择；订阅过滤器则在服务端就把不符合 attribute 条件的消息丢掉，属于持续生效的收窄。把过滤放在订阅端而不是写进 ClickHouse 再过滤，省的不只是查询开销，还有跨网络的传输费和 ClickPipes 按 GB 计的摄取费——被过滤掉的消息根本不会进入计费口径。

## 如何申请 Private Preview？

GCP Pub/Sub 连接器按需开通，Private Preview 期间**免费**使用。填写[这张表单](https://clickhouse.com/cloud/clickpipes#pubsub-private-preview)加入 waitlist，或联系你的 ClickHouse Cloud 客户经理。要按步骤上手，请查阅 [GCP Pub/Sub ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/pubsub)。

---

## 准备好用自己的 Pub/Sub 数据测试 ClickHouse 了吗？

准备好用自己的 Pub/Sub 数据测试 ClickHouse 了吗？

在我们的基准测试中，ClickHouse 的查询性能最高快 4 倍，并为交互式分析带来显著的成本节省。今天加入 waitlist，亲自用 ClickPipes 全新的 GCP Pub/Sub 连接器试一试。

[加入 waitlist](https://clickhouse.com/cloud/clickpipes?loc=blog-cta-926-ready-to-test-clickhouse-with-your-pub-sub-data-join-the-waitlist&utm_blogctaid=926#pubsub-private-preview)

---

## 总结

- **省掉中转层**：Pub/Sub → ClickHouse 直连，不再需要 GCS 落地或 Dataflow 管道，接入延迟和运维面同时下降。
- **功能面已比较完整**：JSON / Avro / Protobuf 三种格式、Schema Registry 集成、seek 回填、attribute 过滤、按 key 有序投递都已具备，不是只跑通 demo 的雏形。
- **IaC 可用**：Terraform Provider 3.16.0+ 与 OpenAPI 都支持 `pubsub` source 类型，可纳入现有的自动化部署流程。
- **成本杠杆在订阅过滤器**：在服务端过滤掉不需要的消息，既减少摄取量也减少 $/GB 的摄取费用，比事后在 ClickHouse 里 WHERE 过滤划算得多。
- **仍是 Preview**：需要申请开通，Private Preview 期间免费；生产环境采用前应确认后续 GA 时间与定价，不要据此做长期容量承诺。
