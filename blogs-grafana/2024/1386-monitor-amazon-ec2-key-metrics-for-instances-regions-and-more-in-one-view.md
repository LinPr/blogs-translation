# 监控 Amazon EC2：在一处查看实例、区域等关键指标

> 原文标题：Monitor Amazon EC2: key metrics for instances, regions, and more in one view
> 原文链接：https://grafana.com/blog/monitor-amazon-ec2-key-metrics-for-instances-regions-and-more-in-one-view/
> 发布日期：2024-01-10

---


## 核心要点

- Amazon EC2 是 AWS 上最早提供的服务之一，它推动了云平台进入 IT 的主流
- 这个聚焦 EC2 的新方案是用 Grafana Scenes 构建的，它提供更多「有主见」的体验，帮你
- 虽然 EC2 实例有各种规格与类型来应对各类场景，但持续盯住这些实例并不总是容易的事
- 这就是为什么我们很兴奋在 Grafana Cloud 中推出新的 EC2 监控方案
- 借助最新的 AWS 集成，你可以更快、更容易地开始观测 EC2 实例，而不需要管理和配置本地 agent

## 导读

Amazon EC2 是 AWS 上最早提供的服务之一，它推动了云平台进入 IT 的主流。虽然 EC2 实例有各种规格与类型来应对各类场景，但持续盯住这些实例并不总是容易的事。（全文分 3 个小节展开。）

---

这就是为什么我们很兴奋在 Grafana Cloud 中推出新的 [EC2 监控方案](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/monitor-svcs/amazon-ec2/?pg=blog&plcmt=body-txt)。借助最新的 AWS 集成，你可以更快、更容易地开始观测 EC2 实例，而不需要管理和配置本地 agent。

本文我们会展示这个新方案的好处 —— 它提供的应用内体验与我们广受欢迎的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 应用类似。我们还会演示如何在几个快速步骤内上手，让你今天就能在 Grafana Cloud 里开始监控 AWS 计算实例。

## 为什么应该用新的 EC2 监控方案

这个聚焦 EC2 的新方案是用 [Grafana Scenes](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=blog&plcmt=body-txt) 构建的，它提供更多「有主见」的体验，帮你：

- 聚焦不同场景下的优先指标（并屏蔽那些对你的目标不那么重要的指标噪声）
- 以更易消化的方式查看几十到几千个实例
- 通过按 AWS account ID、region、scrape job 或 tag 过滤，把实例列表收窄到你关心的那些
- 按基于行业最佳实践阈值的指标对实例排序
- 快速高效地定位需要额外关注的具体实例
- 下钻到实例详情视图，弄清正在发生什么以及为什么

我们快速看一些功能，看看它如何让盯住 EC2 变得前所未有地容易。

### 跨账户、跨区域查看所有实例

Overview 标签给你所有账户、所有区域中全部实例的鸟瞰视图，这对治理很有帮助。

你还可以过滤视图，把焦点收窄到你和团队关心的实例上，具体取决于你如何使用 AWS tags。例如，如果你用 tags 把实例与所承载的服务关联起来，就可以把视图收窄到只包含你团队所拥有服务的实例。

这个视图也有助于在隐忧变成事故之前识别它们。例如，它可以把 CPU 高于正常水平的实例、或者即将突发或触及 I/O 限制的实例浮现出来。

在下面的截图中，你会看到在 Overview 标签中排序和自定义视图的几种方式中的一部分。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

### 下钻到实例详情

假设你在 Overview 标签注意到某个实例 CPU 异常高。你可以下钻查看这个实例所有可用指标的综合视图，这可能帮你诊断问题。实例详情还提供你可能需要的访问实例的元数据，以及实例与 AWS 控制台之间的智能链接。

%3Aquality(90)%2F&w=3840&q=75)

### 基于区域与 tags 监控规模

在 regions 标签中，你可以获得实例在某区域内、或基于某个 tag 的规模概览。

%3Aquality(90)%2F&w=3840&q=75)

### 优化资源、降低成本

这个视图是给那些负责资源优化、寻找降低成本机会的人设计的。按指标列出的 top / bottom 实例列表，帮你看到哪里可以分配更多或更少资源，或者重新打包实例。

%3Aquality(90)%2F&w=3840&q=75)

## 如何访问这个体验

要开始监控你的 EC2 实例，你需要配置 AWS 集成。

做法是遵循以下步骤：

1. 登录你的 Grafana Cloud 账号。如果你还没有，可以[今天注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 导航到 Connections 页面，然后点击 **Add new connection**
3. 搜索「AWS」并点击 AWS 卡片
4. 选择 CloudWatch metrics 选项
5. 选择自动还是手动配置连接 AWS 的 IAM 授权角色。自动方式给你使用 AWS CloudFormation 或 Terraform 创建角色的选项。如果你选择手动路线，就需要自己创建角色。角色创建后，把它的 Amazon Resource Name（ARN）填进连接设置，并勾选包含 tags 的复选框（Include your AWS resource tags）。
6. 选择 EC2 服务。
7. 点击 **Create scrape job** 按钮。
8. 安装开箱即用的 Grafana dashboard。
9. 点击页面底部的 **Explore EC2 data**，查看 EC2 可用的 dashboard。

%3Aquality(90)%2F&w=3840&q=75)

另一种方式：如果 EC2 已配置，你可以点击 scrape job 列表上方的 **View EC2 data** 按钮来访问这个视图。

%3Aquality(90)%2F&w=3840&q=75)

## 今天就用 Grafana Cloud 开始监控你的 EC2 实例

新的 EC2 方案现已面向 Grafana Cloud 提供，今天就来试试！也请告诉我们你的想法；到我们的 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道分享你的看法。

如果你想监控其他环境，可以看看我们的[方案页面](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，那里列出了我们能用 Grafana Cloud 帮你可视化与监控的其他工具与平台，包括更多监控几十种 AWS 服务的方式。在 Grafana Labs，我们有「大帐篷」哲学 —— 在尽可能多的数据源与环境之间提供一致的体验，我们也会持续扩展方案以满足社区需求。

下图示意这套方案的数据采集路径与应用内视图的关系：

```
  ┌─ AWS 账户 A ─────────────┐   ┌─ AWS 账户 B ─────────────┐
  │  EC2 实例                 │   │  EC2 实例                 │
  │  tag: service=checkout    │   │  tag: service=search      │
  └──────────┬────────────────┘   └──────────┬────────────────┘
             │ CloudWatch metrics            │
             └───────────────┬───────────────┘
                             │ scrape job（按 region 拉取）
                             ▼
                 ┌───────────────────────────┐
                 │  Grafana Cloud Metrics     │
                 │  (Mimir)                   │
                 └─────────────┬─────────────┘
                               │ PromQL
                               ▼
  ┌─ EC2 应用（Grafana Scenes）─────────────────────────────┐
  │  Overview    │ Regions    │ 实例详情    │ 成本优化      │
  │  跨账户鸟瞰   │ 按 tag 规模 │ 单实例全指标 │ top/bottom 列表│
  │  按 tag 过滤  │ 按区域聚合  │ 跳转 AWS 控制台│ 打包建议    │
  └────────────────────────────────────────────────────────┘
```

关键在于不需要在每台实例上装 agent —— 指标直接来自 CloudWatch，应用层只是把原始指标组织成有主张的视图。

> 💡 **译注**：文中反复出现 opinionated 一词，在 Grafana 语境里指「官方已经替你决定好查询、面板布局和阈值」的预置体验，相对于「给你一个空白 dashboard 自己搭」。这类视图的好处是开箱即用，代价是灵活性受限，所以文末提到仍可下钻查看全部可用指标。另外 scrape job 是 Grafana Cloud 中「一组按固定间隔从数据源拉取指标的配置」的说法，与 Prometheus 的 scrape config 概念一致。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Amazon EC2 是 AWS 上最早提供的服务之一，它推动了云平台进入 IT 的主流
- 这个聚焦 EC2 的新方案是用 Grafana Scenes 构建的，它提供更多「有主见」的体验，帮你
- 虽然 EC2 实例有各种规格与类型来应对各类场景，但持续盯住这些实例并不总是容易的事

**行文脉络**

- 为什么应该用新的 EC2 监控方案
- 如何访问这个体验
- 今天就用 Grafana Cloud 开始监控你的 EC2 实例

*（本段由正文结构与核心要点自动整理。）*
