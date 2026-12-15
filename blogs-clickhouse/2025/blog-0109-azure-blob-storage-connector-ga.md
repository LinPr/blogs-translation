# ClickPipes 的 Azure Blob Storage connector 正式 GA

> 原文标题：Azure Blob Storage connector for ClickPipes is now Generally Available
> 原文链接：https://clickhouse.com/blog/azure-blob-storage-connector-ga
> 发布日期：2025-09-24
> 原文作者：Marta Paes

---

## 核心要点

- **Azure Blob Storage connector for ClickPipes** 从 beta 转为 **Generally Available（GA）**，客户可以把 Azure Blob Storage 里的文件持续加载进 ClickHouse Cloud。
- beta 期间客户迁入的数据量从几 GiB 到 **60+ PiB**，大小规模的数据湖分析负载都得到了验证。
- 性能升级：随 ClickHouse **v25.8** 在 ClickHouse Cloud 上铺开，connector 换用自研 HTTP client，表现比原先的 Azure SDK 原生 client 更稳定、更快，与其他云厂商的对象存储 ClickPipes 拉平。
- 新增 IaC 能力：ClickPipes OpenAPI 规范里加入 `azureblobstorage` source 类型，ClickHouse Terraform Provider **3.6.0-alpha1+** 可声明式创建 Azure Blob Storage ClickPipe。
- 可靠性上保证**自动重试**与**exactly-once 语义**；安全上支持私有容器、连接串（含账号凭据或 storage account URL）以及 **SAS（Shared Access Signatures）** 限时访问。
- 定价按数据量计费、额外计算成本极小；官方称比第三方 ETL 工具**便宜 10–25 倍**。

## 导读

这篇公告讲的是 ClickPipes 里 Azure Blob Storage connector 从 beta 走向 GA。真正值得关注的有两处：一是 beta 期间已经跑出 60+ PiB 的数据量，说明这条链路在真实的大规模数据湖场景里被压过；二是随 ClickHouse v25.8 换成自研 HTTP client，把 Azure 这条路径的吞吐和其他云的对象存储 ClickPipes 拉齐了。此外补上了 Terraform 与 OpenAPI 的程序化接入，让「对象存储到 ClickHouse Cloud」的管道可以进 IaC 流程。读完你能知道这个 connector 有哪些保证（重试、exactly-once、SAS、并行度自动调整），以及怎么用 Terraform 声明一个。

---

![azure-blog-banner.png](https://clickhouse.com/uploads/azure_blog_banner_5fda937064.png)

我们非常高兴地宣布，**[ClickPipes](https://clickhouse.com/cloud/clickpipes) 的 Azure Blob Storage connector 现在正式 GA！** 你可以把 Azure Blob Storage 中的文件无缝加载进 ClickHouse Cloud，性能**更好**，并且可以利用新增的**程序化访问**支持（通过 OpenAPI 和 Terraform）放心地管理你的 ClickPipes。

过去几个月里，这个 connector 经历了一个长时间的 beta 阶段，客户向 ClickHouse Cloud 迁入的数据量从几 GiB 到**多达 60+ PiB**，验证了它在小规模与企业级数据湖分析负载上的可靠性与可扩展性。

> 现在就[注册 ClickHouse Cloud](https://console.clickhouse.cloud/signup)，试用 [Azure Blob Storage connector for ClickPipes](https://clickhouse.com/cloud/clickpipes)！

![azure-blog.gif](https://clickhouse.com/uploads/azure_blog_d52244e13f.gif)

## 有哪些新东西？

基于客户反馈，并为了让这个 connector 与其他对象存储 ClickPipes 的产品体验保持一致，Azure Blob Storage connector 做了以下升级：

### 自研 HTTP client，带来更好性能

从 ClickHouse **v25.8** 在 ClickHouse Cloud 上铺开开始，这个 connector 会使用一个全新的自研 HTTP client，相比原先的 Azure SDK 原生 client，它能提供更一致、更好的性能。在性能层面，这让该 connector 与其他云厂商的对象存储 ClickPipes 站到了同一水平线上。

### 支持 Terraform 与 OpenAPI

对于使用工作流自动化和基础设施即代码（IaC）的成熟 ClickPipes 部署，[ClickPipes 的 OpenAPI 规范](https://clickhouse.com/docs/cloud/manage/api/swagger#tag/ClickPipes)里新增了 `azureblobstorage` source 类型，ClickHouse Terraform Provider（[3.6.0-alpha1](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.6.0-alpha1)+）也同步支持。下面是在 Terraform 中配置一个 Azure Blob Storage ClickPipe 资源的示例：

> **注意**：ClickPipes 资源目前只在 ClickHouse Terraform provider 的 [alpha 版本](https://registry.terraform.io/providers/ClickHouse/clickhouse/3.7.0-alpha1/docs/resources/clickpipe)中受支持。不过，对象存储 ClickPipes 的支持本身已被视为**稳定**。

```
resource "clickhouse_clickpipe" "azure_blob" {
  name        = "Azure Blob Storage ClickPipe"
  service_id = var.service_id

  source = {
    object_storage = {
      type    = "azureblobstorage"
      format  = "JSONEachRow"

      path                  = var.azure_path
      azure_container_name  = var.azure_container_name
      connection_string     = var.azure_connection_string

      authentication = "CONNECTION_STRING"
    }
  }

  destination = {
    table         = "my_azure_data_table"
    managed_table = true

    table_definition = {
      engine = {
        type = "MergeTree"
      }
    }

    columns = [
      {
        name = "id"
        type = "UInt64"
      }, {
        name = "name"
        type = "String"
      }, {
        name = "timestamp"
        type = "DateTime"
      }
    ]
  }

  field_mappings = [
    {
      source_field      = "user_id"
      destination_field = "id"
    }, {
      source_field      = "user_name"
      destination_field = "name"
    }, {
      source_field      = "created_at"
      destination_field = "timestamp"
    }
  ]
}
```

除了这些改进，也值得回顾一下 Azure Blob Storage connector 的基础能力：

### 为可靠性而构建

它构建在 [azureBlobStorage](https://clickhouse.com/docs/sql-reference/table-functions/azureBlobStorage) 表函数之上，并额外加了几层可靠性以应对真实世界的规模。connector 能在失败时**优雅地自动重试**，并保证 **exactly-once 投递语义**，因此你不必担心数据一致性或部分加载。

### 默认安全的设计

支持从**私有 bucket** 摄入数据，可使用带账号凭据的连接串，或使用 storage account URL。你也可以在连接串里使用 **Shared Access Signatures（SAS）** 实现安全的、有时效的访问。

### 性能优化

connector 会根据你的云实例规格与工作负载**动态调整摄入并行度**和 **ClickHouse 调优参数**。它天生就是为了快速、高效地搬运 TB 级数据，无需手工调参。

### 完全托管的体验

connector 完整集成进 ClickHouse Cloud 的体验：提供**内置指标与监控、用于错误诊断和调试的详细日志**、**就地编辑 pipe**（例如新增列）等等。

> 💡 **译注**：对象存储到数仓的管道最容易出问题的地方不是「能不能读」，而是「读一半失败之后怎么办」。文件列表可能有成千上万个对象，摄入过程中某个文件下载超时或 ClickHouse 侧写入失败时，如果只是简单重跑，就会出现重复数据或半截数据；所以 connector 明确保证 exactly-once 投递——它需要在内部记录每个文件（甚至文件内偏移）的完成状态，重试时跳过已完成的部分。同样，并行度自动跟随实例规格调整，是因为对象存储的吞吐瓶颈往往在客户端并发与网络，而不是在服务端，手工固定线程数在小实例上会打满、在大实例上又跑不满。

## 定价

对象存储 ClickPipes 采用按数据量计费的可预测定价模型，附加的计算成本极小。Azure Blob Storage connector for ClickPipes 比使用第三方 ETL 工具**便宜 10–25 倍**，这也体现了我们让 ClickPipes 成为连接 ClickHouse Cloud 与各类数据源的无缝且可负担选项的承诺。详情请见 [ClickPipes 计费文档](https://clickhouse.com/docs/cloud/reference/billing/clickpipes/streaming-and-object-storage)。

## 上手 Azure Blob Storage connector

Azure Blob Storage connector 面向所有新老 ClickHouse Cloud 客户开放，覆盖全部 service tier。上手方式是：进入 ClickHouse Cloud 控制台的 Data Sources 标签页，配置存储容器的连接信息，剩下的就可以直接开始了。分步说明、常见问题与坑点请参见[对象存储 ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/object-storage)。

> 想让 ETL 的复杂度消失、把数据搬运成本降下来吗？[现在就试用 Azure Blob Storage connector](https://clickhouse.com/cloud)，体验与 ClickHouse Cloud 这个世界上最快的分析数据库之间的全托管原生集成。

## 总结

- **状态变化**：Azure Blob Storage connector for ClickPipes 从 beta 转为 GA，意味着 API、行为与 SLA 都已稳定，可以用于生产。
- **规模已验证**：beta 期客户迁入量从几 GiB 到 60+ PiB，跨度覆盖了「小团队试水」到「大型数据湖」两类负载。
- **性能来源**：换用自研 HTTP client 是关键一步——它让 Azure 这条链路在稳定性与吞吐上与其他云厂商的对象存储拉平，而不是依赖 Azure SDK 的默认行为。
- **运维方式**：新增的 `azureblobstorage` source 类型与 Terraform Provider 支持，使这条管道可以声明式管理，不必手工点控制台。
- **注意**：Terraform 支持要求 Provider 3.6.0-alpha1 及以上，alpha 版本用于生产前应先在小环境验证。
