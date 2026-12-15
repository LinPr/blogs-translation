# ClickPipes 的演进：全新 UI/UX、ClickPipes API 与 Terraform Provider、Prometheus 指标等

> 原文标题：The Evolution of ClickPipes: Revamped UI/UX, ClickPipes API and Terraform Provider, Prometheus metrics, and more!
> 原文链接：https://clickhouse.com/blog/evolution-of-clickpipes
> 发布日期：2025-05-20
> 原文作者：The ClickPipes Team

---

## 核心要点

- ClickPipes 迄今已向 ClickHouse Cloud 搬运超过 **20 万亿行**数据，接入源覆盖 Kafka、Amazon S3、Google Cloud Storage、Amazon Kinesis、PostgreSQL，并新增 **MySQL**。
- UI 全面重做，并支持**直接编辑运行中的 ClickPipes**（名称、schema 映射、连接设置），不必删除重建，服务不中断。
- 新增 **ClickPipes API**（属于 ClickHouse Cloud OpenAPI）与 **Terraform Provider**（`clickhouse_clickpipe` 资源，写作时随 3.2.0-alpha1 版本发布），可把摄取管道纳入 CI/CD 与 IaC。
- **AWS PrivateLink 自助开通**：可创建私有端点让 AWS VPC 直连 ClickHouse Cloud，也支持反向私有端点，覆盖 Amazon RDS、Amazon MSK 等 VPC 内资源。
- 内置**通知系统**（邮件、Cloud UI、Slack）与 **Prometheus 指标导出**（摄取字节量、行数、错误计数），可按 Grafana / Datadog 建看板。
- 集中化的**系统表**把 ClickPipes 日志汇总到单一 SQL 接口，当前为私有预览，随后向 Kafka/Kinesis/S3 用户开放。

## 导读

这是一篇功能发布公告，回答的是「ClickPipes 从一个点几下就能配好的摄取向导，怎么长成一个能进生产流水线的平台组件」。文章按可用性、自动化、安全、可观测四条线组织：UI 重做与在线编辑解决日常操作，API 与 Terraform 解决一致性和版本化，PrivateLink 解决私有网络接入，通知与 Prometheus 指标解决运维盲区。文中的 API/Terraform 示例与「CDC 暂不支持 Terraform」的限制值得留意，那决定了你现在能自动化到什么程度。如果你正在规划从 Kafka 或 Postgres 持续灌数据进 ClickHouse，这篇可以当作能力边界清单来读。

---

自诞生以来，ClickPipes 简化了为 ClickHouse Cloud 搭建健壮持续数据管道的流程，用户只要点几下就能接上 Apache Kafka、Amazon S3、Google Cloud Storage、Amazon Kinesis、PostgreSQL 等数据源，现在还支持 MySQL。

这让组织可以把精力更多放在从数据中获取洞察，而不是管理复杂的摄取流程。到今天为止，ClickPipes 已成功把超过 **20 万亿行**数据搬进 ClickHouse Cloud。

![0_clickpipes.png](https://clickhouse.com/uploads/0_clickpipes_8ccd16e87f.png)

今天，我们推出一组新功能，目标是让 ClickPipes 成为每个开发者工具箱里的一等公民。这些能力面向现代数据架构中的规模、自动化、安全与可观测性而构建。

不过，先从可用性改进说起：

## 全新 UI

ClickPipes 的用户界面经过重新设计，更清晰、更高效。从配置数据源到监控管道健康状况，每个任务的路径都更直观、更容易被发现，还配了打磨过的动画与过渡效果。

![1_clickpipes.gif](https://clickhouse.com/uploads/1_clickpipes_3969a2a564.gif)

## ClickPipes 编辑

现在支持编辑，用户可以直接修改运行中的 ClickPipes 管道，不必先删除再重建。可改的内容包括 ClickPipes 名称、schema 映射和连接设置，让团队快速迭代的同时保持服务连续。

![2_clickpipes.gif](https://clickhouse.com/uploads/2_clickpipes_9f72aebfd0.gif)

## ClickPipes API 与 Terraform Provider

ClickPipes 现在有了专用的 API 端点（属于 [ClickHouse Cloud OpenAPI](https://clickhouse.com/docs/cloud/manage/api/api-overview) 的一部分），以及一个 Terraform provider。
这些工具支持对管道配置做自动化管理，并简化接入 CI/CD 流水线的工作。

```json
{
  "name": "???? I was created using API!",
  "source": {
    "kafka": {
      "type": "confluent",
      "format": "JSONEachRow",
      "authentication": "PLAIN",
      "credentials": {
        "username": "xxx",
        "password": "xxx"
      },
      "brokers": "{{kafka_broker_url_and_port}}",
      "topics": "cell_towers"
    }
  },
  "destination": {
    "database": "default",
    "table": "my_table",
    "managedTable": true,
    "tableDefinition": {
      "engine": {
        "type": "MergeTree"
      }
    },
    "columns": [
      {
        "name": "area",
        "type": "Int64"
      },
      {
        "name": "averageSignal",
        "type": "Int64"
      }
    ]
  }
}
```

有了基础设施即代码，团队可以在不同环境间一致地部署和管理摄取工作流，也能对管道做版本管理，改善协作与自动化。
ClickPipes Terraform provider 已收录在官方 Terraform [registry 条目](https://registry.terraform.io/providers/ClickHouse/clickhouse/3.2.0-alpha1/docs/resources/clickpipe)里（写作时属于 3.2.0-alpha1 版本）。

```hcl
resource "clickhouse_clickpipe" "kafka_clickpipe" {
  name           = "My Kafka ClickPipe"
  description    = "Data pipeline from Kafka to ClickHouse"

  service_id     = "e9465b4b-f7e5-4937-8e21-8d508b02843d"

  scaling {
    replicas = 1
  }

  state = "Running"

  source {
    kafka {
      type = "confluent"
      format = "JSONEachRow"
      brokers = "my-kafka-broker:9092"
      topics = "my_topic"

      consumer_group = "clickpipe-test"

      credentials {
        username = "user"
        password = "***"
      }
    }
  }

  destination {
    table    = "my_table"
    managed_table = true

    tableDefinition {
      engine {
        type = "MergeTree"
      }
    }

    columns {
      name = "my_field1"
      type = "String"
    }

    columns {
      name = "my_field2"
      type = "UInt64"
    }
  }

  field_mappings = [
    {
      source_field = "my_field"
      destination_field = "my_field1"
    }
  ]
}
```

> **Note**：Terraform Provider 目前还不支持 Postgres 与 MySQL CDC 类型的 ClickPipes。
> 不过这类 ClickPipes 可以通过 [OpenAPI](https://clickhouse.com/docs/integrations/clickpipes/postgres/faq#can-clickpipe-creation-be-automated-or-done-via-api-or-cli) 管理，该能力目前处于 Beta。
> 对 CDC ClickPipes 的 Terraform 支持计划在 2025 年下半年推出。

> 💡 **译注**：把「编辑」和「声明式 API」放在一起看，意义比单看任一功能更大。可编辑意味着管道从「一次性创建的资源」变成「有状态的对象」；而一旦它是有状态对象，就能被 Terraform 的 plan/apply 描述和收敛。没有前者，IaC 每改一个字段就得销毁重建、重放历史数据；没有后者，编辑只能靠人手点，环境之间就永远对不齐。这也是为什么 CDC 场景暂缺 Terraform 支持值得单独标注——它恰恰是最需要版本化的那类管道。

## AWS PrivateLink 自助开通

我们在 ClickPipes 中引入了对 AWS PrivateLink 的支持，让客户可以通过私有网络路径把数据安全地摄取到 ClickHouse Cloud。
借助这组能力，用户可以创建私有端点，在自己 AWS VPC 与 ClickHouse Cloud 之间建立直接通信。
此外，ClickPipes 现在还支持反向私有端点，允许 ClickHouse Cloud 安全地主动连接客户的私有资源。

![3_clickpipes.png](https://clickhouse.com/uploads/3_clickpipes_810c9f5005.png)

![4_clickpipes.png](https://clickhouse.com/uploads/4_clickpipes_7d6644e2b3.png)

这套集成支持包括 Amazon RDS、Amazon MSK 在内的常用 AWS 服务，以及其他基于 VPC 的资源。配置过程设计得很直接，文档里提供了完整的设置指引。想了解更多或开始使用，请参考 [ClickPipes 的 AWS PrivateLink](https://clickhouse.com/docs/integrations/clickpipes/aws-privatelink) 完整指南。

## 通知

内置通知系统会就管道活动提供实时告警。
用户可以持续掌握摄取健康状况、失败事件和运维变更。

![5_clickpipes.png](https://clickhouse.com/uploads/5_clickpipes_d4bd32b519.png)

这个功能减少了运维盲区，让问题可以被主动解决。我们支持通过邮件、ClickHouse Cloud UI 和 Slack 接收通知，更多细节见通知[文档页](https://clickhouse.com/docs/cloud/notifications)。

![6_clickpipes.png](https://clickhouse.com/uploads/6_clickpipes_d207817c7b.png)

## 面向可观测性的 Prometheus Exporter

ClickPipes 现在会产出 Prometheus 指标，属于 [ClickHouse Cloud Prometheus 集成](https://clickhouse.com/docs/integrations/prometheus)的一部分，摄取指标可以直接用到 Grafana、Datadog 等可观测性工具的看板里。

![7_clickpipes.png](https://clickhouse.com/uploads/7_clickpipes_7acf55e924.png)

指标包括摄取量（字节数或行数）和错误计数，让工程团队拿到维持性能所需的洞察。文档里提供了 [Grafana](https://clickhouse.com/docs/integrations/prometheus#integrating-with-grafana) 和 [Datadog](https://clickhouse.com/docs/integrations/prometheus#integrating-with-datadog) 的集成指南。

## 系统表集中化

最后，一张集中化的系统表汇总了 ClickPipes 相关日志，让用户可以通过单一的 SQL 接口监控 Kafka/Kinesis/S3 管道，方式和监控 ClickHouse 服务自身的 merge、query 等活动一样。

![8_clickpipes.png](https://clickhouse.com/uploads/8_clickpipes_7ef2bbaec6.png)

这个设计让用户可以用熟悉的 SQL 语法查询管道状态与健康状况，构建看板，并用第三方工具创建自定义告警。该功能目前处于私有预览，很快会向 Kafka/Kinesis/S3 ClickPipes 用户普遍开放。

## 为什么这些很重要？

这些新能力补齐了 ClickPipes 的功能版图，向着 ClickHouse Cloud 的完整摄取平台迈进了好几步。它们合在一起提供：

* 全新 UI 带来的顺畅体验
* 可编辑管道带来的灵活性
* 通过 ClickPipes API 与 Terraform 实现的自动化
* 通过 AWS PrivateLink 实现的安全私有连接
* 通过通知获得的可见性与告警
* 通过 Prometheus 与即将推出的集中化系统表获得的可观测性

我们期待听到你的反馈，也期待继续演进 ClickPipes 来满足你的需求。
这次发布是朝着更自动化、更可观测、对开发者更友好的摄取体验迈出的一大步。

## 总结

- **规模已经是既成事实**：20 万亿行搬进 ClickHouse Cloud，说明 ClickPipes 不再是「尝鲜功能」，而是很多生产管道的实际数据入口。
- **四条能力线各有分工**：UI 重做与在线编辑解决日常操作与迭代；API + Terraform 解决环境一致性与版本化；PrivateLink 解决私有网络内的安全接入；通知 + Prometheus + 系统表解决运维可见性。
- **自动化要看清限制**：Terraform Provider 目前只覆盖非 CDC 的管道，Postgres / MySQL CDC 只能走 OpenAPI（Beta），Terraform 对 CDC 的支持要到 2025 年下半年。
- **可观测性分两层**：Prometheus 指标面向已有监控体系（Grafana、Datadog），集中化系统表面向「用 SQL 查管道状态」的人；后者还在私有预览。
- 一句话：ClickPipes 这次补的不是摄取能力本身，而是把一个好用的向导变成可运维、可自动化、可审计的平台组件所需的那几块拼图。
