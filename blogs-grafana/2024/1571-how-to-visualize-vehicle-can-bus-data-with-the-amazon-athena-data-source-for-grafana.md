# 如何用 Grafana 的 Amazon Athena 数据源可视化车辆 CAN bus 数据

> 原文标题：How to visualize vehicle CAN bus data with the Amazon Athena data source for Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana/
> 发布日期：2024-09-14

---


## 核心要点

- 这套配置可在 15 分钟内自动部署完成——无需编写任何代码
- 使用 Grafana 和 Athena，一台拥有 100 GB 可查询数据的 CANedge 设备，成本大约为 3 USD/设备/月，非常划算
- .MF4）的二进制文件格式记录原始 CAN bus 数据
- 一台接入卡车等设备的 CANedge IoT 设备，每月轻松就能产生 50+ GB 数据
- 一条典型的 CAN bus 上可能有 10–100 条不同的 CAN 消息，各自以不同频率广播

## 导读

*Martin Falch 是 CSS Electronics 的合伙人兼销售与市场负责人，也是* *[CAN bus 数据](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial)* *方面的专家。Martin 与各类行业的终端用户紧密合作，这些用户通常是 OEM 工程师，覆盖汽车、海事与工业领域。他对数据可视化充满热情，一直在推动通过多种数据源把 CANedge 与 Grafana telematics 仪表盘集成起来。*（全文分 3 个小节展开。）

---

在 CSS Electronics，我们打造专业级、易于使用的 [Controller Area Network (CAN) bus 数据记录仪](https://www.csselectronics.com/pages/can-bus-hardware-products)。简单说，[CAN bus](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial) 是一种用于在车辆与机械内部传输传感器数据的协议，涵盖[卡车](https://www.csselectronics.com/pages/j1939-data-logger-wifi-telematics-fleet-management)、[汽车](https://www.csselectronics.com/pages/obd2-data-logger-sd-memory-convert)、[船舶](https://www.csselectronics.com/pages/marine-telematics-boat-data)与[机器人](https://www.csselectronics.com/pages/canopen-data-logger)。

我们的终端用户包括汽车与工业制造商（OEM）的工程师，他们需要为研发、诊断或[预测性维护](https://www.csselectronics.com/pages/predictive-maintenance-can-bus-iot)而监控现场资产。我们的用户中有很大一部分还通过 Grafana 仪表盘来可视化他们的数据。本文讨论实现这一点的完整工作流，以及我们如何通过 [Grafana 的 Amazon Athena 数据源](https://grafana.com/grafana/plugins/grafana-athena-datasource/?pg=how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana&plcmt=in-text)帮助用户解决各自的独特挑战。

***说明：****CSS Electronics 设备已有 500 多位用户部署了 Grafana 的 Amazon Athena 数据源来可视化 CAN bus 数据。用户把这个数据源作为更完整数据可视化工作流的一部分——具体来说，是通过 AWS Lambda 函数自动处理数据以构建 Parquet 数据湖，以及在 AWS 中运行 Glue jobs 来映射这些数据湖。我们提供* *[分步指南](https://www.csselectronics.com/pages/telematics-dashboard-open-source)* *和技术支持，帮助用户部署这套工作流。*

## 我们想解决的五个集成挑战

在选定 Grafana 的 Athena 数据源来帮助用户可视化 CAN bus 数据之前，我们想解决五个具体挑战。

### 1. 如何解码并准备原始二进制日志文件

我们的 CANedge 数据记录仪以名为 MDF（\*.MF4）的二进制文件格式记录原始 CAN bus 数据。这些数据由带时间戳的「CAN ID」和「databytes」组成。要让用户理解这些数据，需要通过软件或 API 工具以及一个数据库文件（[DBC](https://www.csselectronics.com/pages/can-dbc-file-database-intro)）把它「解码」成人类可读的形式——DBC 文件包含如何解读某个具体应用（例如卡车或汽车中的应用）数据的说明。

### 2. 如何在 TB 级数据上实现低成本的仪表盘可视化

一台接入卡车等设备的 CANedge IoT 设备，每月轻松就能产生 50+ GB 数据。因此用户很容易就需要在 TB 级数据上做可视化，而如果数据存储方式不够优化，成本会迅速膨胀。同时，数据查询应当足够快，用户才能高效地处理数据。

### 3. 如何保留原始消息时间戳

一条典型的 CAN bus 上可能有 10–100 条不同的 CAN 消息，各自以不同频率广播。有些消息每秒广播几次，有些则以 1000+ Hz 广播。我们需要一个能保留这些原始时间戳的集成方案，让用户既能看数月跨度的数据，也能看单秒内的数据。

### 4. 如何让终端用户自己完成全部部署

我们的商业模式比较特殊：我们完全不托管服务器/服务。相反，我们帮助终端用户自行搭建全部内容。这是必要的，因为大多数终端用户对数据敏感性要求极严，但这也要求一切都必须极其易于部署。

### 5. 如何保持技术中立

我们的 CANedge 设备支持中立的数据采集：例如用户可以用 CANedge1 把数据记录到 SD 卡上供离线使用，也可以用 CANedge2/CANedge3 通过 WiFi/LTE 采集数据并传到自己的 Amazon S3 存储桶。后者既可以通过 [MinIO](https://min.io/) 这类方案自托管，也可以是云端托管。我们需要一个用户能轻松部署在这些后端上的方案。

## 我们的方案：Amazon Athena + Grafana

为解决上述问题，我们的许多用户现在把 Amazon Athena——AWS 云中的无服务器交互式分析服务——作为 Grafana 中的数据源使用。

下面反映的是我们用户典型的 Grafana-Athena 配置：

1. CANedge 设备把原始 CAN/LIN 数据上传到 Amazon S3 的 input bucket
2. 日志文件上传后触发一个 AWS Lambda 函数
3. Lambda 函数按 DBC 把数据解码成 Parquet 文件
4. Parquet 文件写入 AWS S3 的 output bucket
5. Grafana 通过 Amazon Athena 数据源插件可视化这个数据湖

这套配置可在 15 分钟内自动部署完成——无需编写任何代码。

下图示意从车辆到仪表盘的数据处理链路：

```
  车辆/机械                AWS 云                          Grafana
  ┌──────────────┐    ┌──────────────────────────┐    ┌──────────────┐
  │  CANedge     │    │  S3 input bucket         │    │              │
  │  (logger)    │───▶│  raw .MF4 files          │    │  Athena      │
  └──────────────┘    └───────────┬──────────────┘    │  data source │
                                  │ S3 event          │  plugin      │
                                  ▼                   │              │
                      ┌──────────────────────────┐    │  dashboards  │
                      │  AWS Lambda              │    │              │
                      │  (DBC decode → Parquet)  │    └──────▲───────┘
                      └───────────┬──────────────┘           │
                                  ▼                          │ SQL
                      ┌──────────────────────────┐           │
                      │  S3 output bucket        │───────────┘
                      │  Parquet data lake       │
                      └──────────────────────────┘
```

Lambda 只在上传时触发一次，仪表盘查询时则由 Athena 直接扫描 Parquet 数据湖。

这套 Grafana-Athena 部署完全由我们的终端用户自行完成，其中还包括从未接触过 Grafana 或 AWS 的用户。为此，我们提供了即插即用的 AWS CloudFormation 模板，终端用户可以按照我们简单的分步指南进行部署。

更多细节见我们的 [Grafana-Athena 页面](https://www.csselectronics.com/pages/telematics-dashboard-open-source)。

### Grafana-Athena 方案的四大核心优势

我们的用户在使用 Grafana 的 Athena 数据源可视化与监控 CAN bus 数据时，获得了许多显著收益，包括：

#### 1. 极低成本下的高查询性能

使用 Grafana 和 Athena，一台拥有 100 GB 可查询数据的 CANedge 设备，成本大约为 3 USD/设备/月，非常划算。部分原因是 Athena 是无服务器、按查询计费的方案（5$/TB），所以这个组合非常适合「数据量很大但查询不频繁」的可视化场景。

#### 2. 易于部署

通过预置中立的 Lambda 函数与 AWS CloudFormation 模板，Grafana-Athena 集成让每个用户都能在几分钟内完成全部部署——无需写一行代码。此外，Grafana 的开源特性让我们团队能够为常见用例准备仪表盘模板。大多数用户只需加载我们某个即插即用的 JSON 仪表盘模板，几秒钟就能上手。我们借此通过[变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana&plcmt=in-text)实现动态仪表盘，用户可以通过自动填充的下拉框在不同设备与参数之间浏览。

#### 3. 无缝分析跨年度（或毫秒级）的数据

上传的日志文件会被自动解码并写入 Amazon S3 上的 Parquet 数据湖。数据湖的组织方式是每条 CAN 消息都放在单独文件夹中，这使用户能够保留每条消息的原始时间戳。在 Grafana 中，用户可以利用标准 SQL 查询定义每个仪表盘 panel，并在查询时无缝重采样数据。实践上，这意味着终端用户既能有效地可视化跨年度、GB 级的数据，也能在几秒后放大查看与 CAN bus 上原始记录时间戳相匹配的秒内观测值。

#### 4. 带 SQL 接口的多用途数据湖

我们这套基于 Athena 数据源的工作流还顺带打开了其他用例。例如，基于 S3 的 Parquet 数据湖可以直接用 [Python](https://www.csselectronics.com/pages/python-can-bus-api)/[MATLAB](https://www.csselectronics.com/pages/matlab-mdf-mf4-can-bus) 查询，而 Athena 集成还可以用于基于 ODBC 的 [Excel 报表/仪表盘](https://www.csselectronics.com/pages/excel-can-bus-parquet-data-lake-s3-athena-duckdb)。换句话说，Parquet 数据湖成了所有数据分析需求的一站式场所。

## 了解更多

总体而言，我们这套 Grafana Amazon Athena 数据源的工作流，为用户提供了一条高性价比、快速的 CAN bus 数据可视化与分析路径。它也为其他希望在低成本下对海量数据做实 Grafana 仪表盘可视化的公司提供了一份蓝图。

你可以在我们的[介绍文章](https://www.csselectronics.com/pages/telematics-dashboard-open-source)中进一步了解用户如何使用 Athena 与 Grafana，那里也提供了分步指南与可供自行测试的示例数据。你也可以看看我们的[公开 Grafana-Athena 仪表盘演练场](https://grafana.csselectronics.stellarhosted.com/d/obd2-gps-car/obd2-gps-car)。

> 💡 **译注**：CAN bus（Controller Area Network）是汽车与工业设备内部的总线协议，报文本身只带「CAN ID + 原始字节」，没有语义。DBC 文件就是那份「翻译字典」，规定某个 CAN ID 的哪几个字节代表转速、水温等信号。文中把二进制 MDF 文件经 DBC 解码成 Parquet，本质上是把「按报文存储」换成「按列存储」，从而让 Athena 能只扫描需要的列，大幅降低扫描量与费用。

---

## 总结

**关键结论**

- 这套配置可在 15 分钟内自动部署完成——无需编写任何代码
- 使用 Grafana 和 Athena，一台拥有 100 GB 可查询数据的 CANedge 设备，成本大约为 3 USD/设备/月，非常划算
- .MF4）的二进制文件格式记录原始 CAN bus 数据

**行文脉络**

- 我们想解决的五个集成挑战
- 我们的方案：Amazon Athena + Grafana
- 了解更多

*（本段由正文结构与核心要点自动整理。）*
