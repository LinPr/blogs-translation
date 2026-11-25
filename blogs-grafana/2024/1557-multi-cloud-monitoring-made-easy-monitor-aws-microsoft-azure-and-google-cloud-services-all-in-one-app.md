# 多云监控一键搞定：在一个应用里监控 AWS、Microsoft Azure 与 Google Cloud 服务

> 原文标题：Multi-cloud monitoring made easy: monitor AWS, Microsoft Azure, and Google Cloud services all in one app
> 原文链接：https://grafana.com/blog/multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app/
> 发布日期：2024-08-23

---


## 核心要点

- 1. 设置与配置：按照我们易用的抓取指引，开始从你的云厂商接入遥测数据
- 2. 服务发现：利用应用的自动服务检测，确保从第一天起就获得全面监控
- 3. 导航：通过 Grafana Cloud 中新的 Cloud provider 导航项访问你所有的云监控工具，简化用户体验
- 4. 监控与排障：利用预配置仪表盘高效排障，并使用专用日志视图快速定位与解决问题
- Cloud Provider Observability 应用（目前处于公开预览阶段）是我们 AWS Observability 应用的扩展，提供对多云环境的扩展支持

## 导读

1. 设置与配置：按照我们易用的抓取指引，开始从你的云厂商接入遥测数据；2. 服务发现：利用应用的自动服务检测，确保从第一天起就获得全面监控；3. 导航：通过 Grafana Cloud 中新的 Cloud provider 导航项访问你所有的云监控工具，简化用户体验。全文分 6 个小节展开。

---

> 在 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/keynote/?pg=blog&plcmt=body-txt) 上宣布：Cloud Provider Observability 现已正式可用（Generally Available）。

管理多云环境往往意味着要为每家云厂商分别折腾一套监控工具，导致复杂度与运维开销上升。为解决这个问题，我们很高兴推出 **Cloud Provider Observability**——一个用于监控 AWS、Microsoft Azure 与 Google Cloud 服务的应用，全部在 Grafana Cloud 中完成。

Cloud Provider Observability 应用（目前处于公开预览阶段）是我们 [AWS Observability 应用](https://grafana.com/blog/2024/03/18/aws-observability-in-grafana-cloud-a-simpler-more-intuitive-cloud-monitoring-app/?pg=multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app&plcmt=in-text)的扩展，提供对多云环境的扩展支持。你现在可以用一个开箱即用的方案来统一多云监控工作，并与 AWS、Azure、Google Cloud 无缝集成。

## 上手简单、易于扩展

开始使用 Cloud Provider Observability 快速而直接。该应用提供完整的抓取（scraping）指引，让你无需额外工作就能开始接入云厂商遥测数据。无论你面对的是 AWS 的 Elastic Load Balancing、Azure SQL Databases 还是 Google Cloud Storage，应用都会自动完成配置与扩展以满足你的需求，让你能专注于更关键的任务。

## 即时服务发现

当你连接到上述任一云厂商时，Grafana Cloud 会立即检测出所有受支持的服务。这个特性省去了手工操作，为你节省时间，并确保服务从部署那一刻起就被监控。

以下是当前各云厂商支持服务的完整清单：

### Azure 支持的服务

- Azure SQL Database
- Azure SQL Elastic Pool
- Azure Virtual Network
- Azure Service Bus
- Azure Event Hubs

### Google Cloud 支持的服务

- Google Cloud SQL
- Google Cloud Pub/Sub
- Google Cloud VPC
- Google Cloud Storage

### AWS 支持的服务

- Amazon CloudFront
- Amazon EBS
- Amazon ECS
- AWS ELB Application Load Balancer
- AWS ELB Classic Load Balancer
- AWS Lambda
- AWS NAT Gateways
- Amazon RDS
- Amazon S3
- Amazon SES
- Amazon SQS
- AWS VPN

## 改善多云环境下的 MTTR

Cloud Provider Observability 还提供细致的日志视图，旨在让排障更直观、更有效。日志以清晰、可操作的格式呈现，有助于缩短平均恢复时间（MTTR）——这在可能出现跨厂商问题的多云环境中至关重要。

## GCP 与 Azure 可观测性，由 Grafana Alloy 驱动

对于 Google Cloud 与 Azure 用户，Cloud Provider Observability 应用借助 [Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app&plcmt=in-text)——我们的开源 OpenTelemetry collector，内置 Prometheus pipeline 并支持指标、日志、追踪与 profile——为管理指标与日志提供可操作的洞察。

我们目前正努力与 AWS 侧的能力对齐，很快就会把 AWS 客户所欣赏的那些 serverless 与 agentless 选项带给 GCP 与 Azure。

## 如何开始使用 Cloud Provider Observability

1. **设置与配置**：按照我们易用的抓取指引，开始从你的云厂商接入遥测数据。整个过程设计得尽可能顺畅，并配有开箱即用的仪表盘，可立即提供洞察。
2. **服务发现**：利用应用的自动服务检测，确保从第一天起就获得全面监控。该特性会持续扫描新服务并把它们自动纳入你的监控仪表盘。
3. **导航**：通过 Grafana Cloud 中新的 **Cloud provider** 导航项访问你所有的云监控工具，简化用户体验。
4. **监控与排障**：利用预配置仪表盘高效排障，并使用专用日志视图快速定位与解决问题。

## 进一步了解 Grafana Cloud 中的多云监控

Grafana Cloud 中的 Cloud Provider Observability 简化了多云环境监控，并为你的各项服务提供更全面的洞察。凭借统一的监控能力、简单的设置、自动服务发现与专用日志视图，该方案让你团队能自信、高效地管理复杂的多云环境。

想了解更多，请查看我们的 [Cloud Provider Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 Cloud Provider Observability 的整体架构与接入路径：

```
  ┌──────────────┐   ┌────────────────────┐   ┌──────────────┐
  │  AWS         │   │  Microsoft Azure   │   │ Google Cloud │
  │  ELB / RDS   │   │  SQL DB / Service  │   │  Cloud SQL   │
  │  Lambda / S3 │   │  Bus / Event Hubs  │   │  Pub/Sub /   │
  │  SQS / ECS…  │   │  Virtual Network   │   │  VPC / GCS   │
  └──────┬───────┘   └─────────┬──────────┘   └──────┬───────┘
         │                     │                     │
         │  CloudWatch 等      │  抓取/API           │  抓取/API
         │                     │  （Grafana Alloy）  │  （Grafana Alloy）
         └─────────────────────┼─────────────────────┘
                               ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  Cloud Provider Observability 应用（Grafana Cloud）           │
  ├───────────────────────────────────────────────────────────────┤
  │  ① 自动化 scraping 指引 → 无需额外工作即接入遥测              │
  │  ② 即时服务检测 → 连上就发现全部受支持服务                    │
  │  ③ 开箱即用仪表盘                                             │
  │  ④ 专用日志视图 → 降低 MTTR                                   │
  └───────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  统一导航入口    │
                    │  Cloud provider  │
                    └──────────────────┘

  各厂商当前覆盖服务数：
  ┌──────────────┬────────┬──────────────────────────────────────┐
  │ AWS          │  12 项 │ CloudFront/EBS/ECS/ELB(ALB+CLB)/     │
  │              │        │ Lambda/NAT/RDS/S3/SES/SQS/VPN        │
  ├──────────────┼────────┼──────────────────────────────────────┤
  │ Azure        │   5 项 │ SQL DB/SQL Elastic Pool/VNet/        │
  │              │        │ Service Bus/Event Hubs               │
  ├──────────────┼────────┼──────────────────────────────────────┤
  │ Google Cloud │   4 项 │ Cloud SQL/Pub-Sub/VPC/Storage        │
  └──────────────┴────────┴──────────────────────────────────────┘
                    ▲
                    └── 覆盖度差异：AWS 起步最早、最完整；
                        GCP/Azure 正追赶 feature parity
```

> 💡 **译注**：文中 AWS 12 项 vs Azure 5 项 vs Google Cloud 4 项的覆盖度差异不是偶然——文中明确说这个应用是「AWS Observability 应用的扩展」，AWS 侧的 serverless 与 agentless 采集方式已经成熟，GCP/Azure 侧目前则依赖 Grafana Alloy 主动抓取，所以覆盖范围还在追赶。选型时值得留意这一点：如果主力云是 GCP 或 Azure，要先核对自家用到的服务是否已在清单内，而不是假定三朵云的支持度一样。另外文中「public preview」与顶部「Generally Available」看似矛盾，实际是文章发布后被更新过的痕迹——顶部公告是后加的，正文保留了对当时预览状态的描述。

---

## 总结

**关键结论**

- 1. 设置与配置：按照我们易用的抓取指引，开始从你的云厂商接入遥测数据
- 2. 服务发现：利用应用的自动服务检测，确保从第一天起就获得全面监控
- 3. 导航：通过 Grafana Cloud 中新的 Cloud provider 导航项访问你所有的云监控工具，简化用户体验

**行文脉络**

- 上手简单、易于扩展
- 即时服务发现
- 改善多云环境下的 MTTR
- GCP 与 Azure 可观测性，由 Grafana Alloy 驱动
- 如何开始使用 Cloud Provider Observability
- 进一步了解 Grafana Cloud 中的多云监控

*（本段由正文结构与核心要点自动整理。）*
