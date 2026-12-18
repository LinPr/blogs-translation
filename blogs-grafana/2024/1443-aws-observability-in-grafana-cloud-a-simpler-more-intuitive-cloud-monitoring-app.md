# Grafana Cloud 中的 AWS Observability：一个更简单、更直观的云监控应用

> 原文标题：AWS Observability in Grafana Cloud: A simpler, more intuitive cloud monitoring app
> 原文链接：https://grafana.com/blog/aws-observability-in-grafana-cloud-a-simpler-more-intuitive-cloud-monitoring-app/
> 发布日期：2024-03-19

---


## 核心要点

- AWS S3：追踪 bucket 大小、对象数量与请求指标，用于对象存储管理
- %3Aquality(90)%2F&w=3840&q=75)
- EC2 视图用资源 tag 在 panel 里聚合数据，因此你可以
- RDS 视图将提供资源利用率与查询优化方面的洞察，提升数据库效率并减少运维瓶颈
- 日志流式传输将助力实时数据分析与事故响应，简化故障排查流程并提升系统可靠性

## 导读

我们知道监控你的 AWS 环境可能很困难，所以我们很高兴地告诉你，我们构建了一个新应用，让整个过程更简单、更高效、更直观。（全文分 3 个小节展开。）

---

我们提供 AWS 监控能力已有一段时间，但在 Grafana Cloud 中的 [AWS Observability 应用](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)里，我们把集体的努力凝练成了一个更集成、更有力的方案。这个新应用取代了我们现有的 AWS 监控集成，是一个更以用户为中心的工具，集成无缝、界面直观。

未来我们会用更多博客深入探讨这个应用，但现在先做一次高层回顾，看看 DevOps 团队、云架构师与系统管理员如何用 AWS Observability 满足各种项目的需要 —— 从小规模运行到复杂的分布式系统。

## 我们如何构建一个以用户为中心的 AWS 监控应用

AWS Observability 应用构建在 [Yet Another CloudWatch Exporter](https://github.com/nerdswords/yet-another-cloudwatch-exporter)（YACE）之上 —— 这是一个面向 Amazon CloudWatch 的开源 Prometheus exporter。YACE 有一项独特能力：发现某个 AWS 服务的全部资源，并把这些资源与它们各自的 CloudWatch 指标关联起来。

我们利用这项能力，让你的资源 tag 在查询时可用。资源 tag 与 CloudWatch 指标的结合，相比单用 CloudWatch 指标，带来了灵活得多、强大得多的体验。

以下只是我们在 YACE 之上额外提供的两个好处：

- **无 agent（Agentless）：**既然我们能替你做，何必自己动手？无需额外的基础设施或软件；应用直接与 AWS 交互，并采用 AWS [AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html) 认证的安全最佳实践。
- **简化的跨账号与跨区域监控：**增强的查询能力让跨账号、跨区域监控资源变得更容易。

%3Aquality(90)%2F&w=3840&q=75)

## 帮助可观测性的关键功能

AWS Observability 应用有一系列功能，让监控你的云环境更容易。这包括我们从旧体验中沿用的实用仪表盘，以及新的视图与能力。

首先，我们让这个应用更容易被找到。它现在在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 左侧导航里有专门的位置，你也可以通过搜索栏访问任意 AWS 仪表盘。

我们还加入了从自定义 namespace 拉取指标的能力，以及给指标添加资源 tag 的能力。通过添加自定义 namespace，你可以在一个地方查看与访问你存在 CloudWatch 里的所有数据。

%3Aquality(90)%2F&w=3840&q=75)

指标携带 tag 这个功能，能通过更顺畅的数据过滤与更好的运维对齐，帮你更有效地组织监控数据。例如，如果你知道自己想查询哪些 tag，可以提前把它们加上，从而避免之后做复杂的 PromQL join。结果是，你能把查询从这样：


```
aws_ec2_cpuutilization_maximum + on (name) group_left(tag_aws_eks_cluster_name, tag_eks_nodegroup_name) aws_ec2_info
```

变成这样：


```
aws_ec2_cpuutilization_maximum{tag_aws_eks_cluster_name="example", tag_eks_nodegroup_name="example"}
```

%3Aquality(90)%2F&w=3840&q=75)

我们还加入了[专门的 Amazon EC2 视图](https://grafana.com/blog/2024/01/09/monitor-amazon-ec2-key-metrics-for-instances-regions-and-more-in-one-view/?pg=aws-observability-in-grafana-cloud-a-simpler-more-intuitive-cloud-monitoring-app&plcmt=in-text)，让你能通过一个专用仪表盘深入洞察你的实例，帮助监控关键指标、优化资源并做出数据驱动的决策。

EC2 视图用资源 tag 在 panel 里聚合数据，因此你可以：

- 聚焦不同用例下的优先指标（并屏蔽那些对你的目标不那么重要的指标噪音）
- 以更易消化的方式查看从几十到数千个实例
- 通过按 AWS 账号 ID、区域、scrape job 或 tag 过滤，把实例列表缩减到你关心的那些
- 按基于行业最佳实践的阈值、以指标为依据对实例排序
- 快速高效地找出需要特别关注的实例
- 下钻到实例详情视图，搞清发生了什么以及为什么

%3Aquality(90)%2F&w=3840&q=75)

除了新功能，我们保留了此前可用的那些广受欢迎的开箱即用仪表盘，为各种 AWS 服务无缝提供即时洞察。它们包括：

- **AWS Cost Dashboard。**深入了解支出模式，帮助优化预算并发现节省成本的机会。
- **AWS CloudFront。**查看请求量、错误率、错误类型与数据传输统计。
- **AWS EBS。**监控卷队列长度与吞吐，这对存储性能至关重要。
- **AWS ECS 与 ELB。**了解容器编排与负载均衡器的健康状况。
- **AWS Lambda。**查看函数调用、错误与请求耗时，这些对 serverless 监控都必不可少。
- **AWS NAT Gateways。**更高效地监控数据流与处理。
- **AWS RDS：**查看 CPU 利用率与连接数等数据库性能指标。
- **AWS S3：**追踪 bucket 大小、对象数量与请求指标，用于对象存储管理。

%3Aquality(90)%2F&w=3840&q=75)

## 下一步：RDS 视图与通过 Firehose 的日志流式传输

随着我们持续演进这个应用，我们计划通过新增功能来应对用户的具体挑战，例如 RDS 视图与通过 Amazon Data Firehose 的日志流式传输。

- RDS 视图将提供资源利用率与查询优化方面的洞察，提升数据库效率并减少运维瓶颈。
- 日志流式传输将助力实时数据分析与事故响应，简化故障排查流程并提升系统可靠性。

我们很兴奋能继续扩展与改进这个应用，但在此期间，它已经足够全面，可以成为你 AWS 监控工作的中心。访问我们[专为一站式方案准备的页面](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)，了解 Grafana Cloud 中全新的 AWS Observability 应用。

下图展示了从 AWS 到 Grafana Cloud 的数据通路：

```
        AWS 账号 A                 AWS 账号 B              AWS 账号 C
   ┌──────────────────┐    ┌──────────────────┐   ┌──────────────────┐
   │ EC2  RDS  S3     │    │ ECS  Lambda      │   │ ELB  NAT Gateway │
   │ CloudFront  EBS  │    │ CloudWatch       │   │ 自定义 namespace  │
   └────────┬─────────┘    └────────┬─────────┘   └────────┬─────────┘
            │  CloudWatch API        │                      │
            │  （AssumeRole，无 agent）│                      │
            └───────────┬────────────┴──────────────────────┘
                        ▼
              ┌─────────────────────┐
              │  YACE               │  资源发现 + 资源→指标关联
              │  （开源 exporter）   │  并把 tag 注入到指标上
              └──────────┬──────────┘
                         │ remote write（Prometheus 格式）
                         ▼
              ┌─────────────────────┐
              │  Grafana Cloud      │
              │  ┌───────────────┐  │
              │  │ AWS Observab. │  │ 左侧导航独立入口
              │  │  App          │  │ 开箱仪表盘 + EC2 深度视图
              │  └───────────────┘  │
              └─────────────────────┘
```

注意整个链路里没有需要你在 EC2 上装的采集进程 —— 拉取动作发生在 Grafana Cloud 侧，你只提供 IAM 角色授权。

> 💡 **译注**：两个容易混淆的概念。**Agentless** 在这里不是「完全不装东西」，而是不需要你维护采集侧的基础设施 —— 但你要在 AWS 侧配置 IAM 角色供 Grafana Cloud 通过 `AssumeRole` 扮演，这仍然是一项需要正确完成的安全配置（最小权限原则）。**资源 tag 注入指标** 解决的是 Prometheus 数据模型的固有弱点：CloudWatch 里 tag 属于「资源」，而指标只是带维度的时序，两者在原始形态下需要靠 `group_left` 这类 PromQL join 才能拼起来 —— 上游示例就是这个 join。把 tag 直接变成指标 label 后，一次 label 选择器就搞定，代价是 label 的 cardinality 会上升，需要留意指标基数。另外，文章标题里的 Cloud Monitoring app 与正文的 AWS Observability 是同一个东西的不同叫法。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- AWS S3：追踪 bucket 大小、对象数量与请求指标，用于对象存储管理
- %3Aquality(90)%2F&w=3840&q=75)
- EC2 视图用资源 tag 在 panel 里聚合数据，因此你可以

**行文脉络**

- 我们如何构建一个以用户为中心的 AWS 监控应用
- 帮助可观测性的关键功能
- 下一步：RDS 视图与通过 Firehose 的日志流式传输

*（本段由正文结构与核心要点自动整理。）*
