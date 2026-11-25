# Grafana 11.4 发布：AWS CloudWatch 数据源插件新增对 OpenSearch PPL 与 OpenSearch SQL 的支持

> 原文标题：Grafana 11.4 release: Introducing support for OpenSearch PPL and OpenSearch SQL in the AWS CloudWatch data source plugin
> 原文链接：https://grafana.com/blog/grafana-11-4-release-all-the-latest-features/
> 发布日期：2024-12-06

---


## 核心要点

- AWS 用户的节日提前到了：Grafana 11.4 在 AWS CloudWatch 数据源插件中引入了对两种新查询语言的支持
- 在 Grafana 11.4 中，AWS CloudWatch 数据源插件也做了相应更新，提供同样的功能——以及同样的灵活性
- 1. 语法高亮，提升复杂查询的可读性
- 2. 带建议的实时代码补全，根据你正在输入的内容给出特定语言的命令与函数建议，其中包含基于你所选 log group 发现的字段
- 今天就可以下载 Grafana 11.4，或者注册 Grafana Cloud 体验全部最新功能——它提供真正有用的永久免费层，以及面向各种用例的套餐

## 导读

AWS 用户的节日提前到了：Grafana 11.4 在 AWS CloudWatch 数据源插件中引入了对两种新查询语言的支持。（全文分 4 个小节展开。）

---

[Grafana 11.4：立即下载](https://grafana.com/grafana/download/11.4.0/?pg=blog&plcmt=body-txt)

在 [AWS re:Invent](https://aws.amazon.com/blogs/aws/new-amazon-cloudwatch-and-amazon-opensearch-service-launch-an-integrated-analytics-experience/) 上宣布，AWS CloudWatch Logs 通过加入 OpenSearch Piped Processing Language（PPL）与 OpenSearch SQL 扩展了查询能力。在 Grafana 11.4 中，AWS CloudWatch 数据源插件也做了相应更新，提供同样的功能——以及同样的灵活性。如果你是 AWS 用户，现在可以选择自己最熟悉的查询语言来过滤和聚合 CloudWatch 日志；而 OpenSearch 用户则可以在不复制数据的前提下查询自己的日志。

除了原本就支持的 **Logs Insights QL** 选项，你可以在新的 **Query language** 下拉菜单中找到新增的查询语言选项。

AWS CloudWatch 数据源插件对 OpenSearch PPL 与 OpenSearch SQL 都支持以下特性：

1. **语法高亮**，提升复杂查询的可读性。
2. **带建议的实时代码补全**，根据你正在输入的内容给出特定语言的命令与函数建议，其中包含基于你所选 log group 发现的字段。
3. **Logs Cheat Sheet 中的示例查询**，内含多篇示例查询，点选即可粘贴到查询框中。

下图示意 Grafana 中日志查询从数据源到多种查询语言的路径：

```
┌────────────────────────────────────────────────────────────┐
│  Grafana 11.4                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ AWS CloudWatch 数据源插件                            │  │
│  │                                                      │  │
│  │  Query language ▼                                    │  │
│  │   ┌─────────────────┐                                │  │
│  │   │ Logs Insights QL│ ──┐                            │  │
│  │   │ OpenSearch PPL  │ ──┼──▶ CloudWatch Logs        │  │
│  │   │ OpenSearch SQL  │ ──┘     （成绩单/日志组）      │  │
│  │   └─────────────────┘                                │  │
│  │          ▲                                           │  │
│  │          │ 语法高亮 + 实时补全 + Cheat Sheet 示例    │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────┘
```

OpenSearch PPL 与 OpenSearch SQL 支持的完整命令列表，请参阅 [AWS CloudWatch Logs Insights 文档](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_AnalyzeLogData_Languages.html)。

> 💡 **译注**：PPL（Piped Processing Language）是「管道式」查询语言，语法形态类似 Unix 管道，例如 `fields @timestamp, @message | filter @message like /ERROR/ | stats count() by bin(5m)`，与 Elasticsearch 的 DSL 或 PromQL 的思路都不太一样，但对熟悉 LogQL 的读者会很亲切——都是「先选数据，再串一串算子」。文中说「OpenSearch 用户可以在不复制数据的前提下查询自己的日志」，指的是过去要把 CloudWatch 日志再导入 OpenSearch 才能用熟悉的查询语法，现在两种语言直接下推到 CloudWatch Logs 执行，省掉了双写和存储成本。

## 了解更多 Grafana

想深入了解 Grafana 的全部新功能，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或者我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-4/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新功能的经验、讨论最佳实践，并探索把这些更新融入你工作流的创意方式。你的洞见和用例对丰富 Grafana 生态非常宝贵。

## 升级到 Grafana 11.4

今天就可以下载 [Grafana 11.4](https://grafana.com/grafana/download/11.4.0?pg=grafana-11-4-release-all-the-latest-features&plcmt=in-text)，或者注册 Grafana Cloud 体验全部最新功能——它提供真正有用的永久免费层，以及面向各种用例的套餐。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为想从旧版本升级的用户提供了分步说明，确保平稳过渡。

## 特别感谢我们的社区

我们衷心感谢 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-4-release-all-the-latest-features&plcmt=in-text)！

你们的贡献——从 pull request 到宝贵的反馈——对持续改进 Grafana 至关重要。你们的热情与投入激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

我们很想听听你对可观测性现状的看法。点击下面的按钮，参加我们今年的 Observability Survey！

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！

---

## 总结

**关键结论**

- AWS 用户的节日提前到了：Grafana 11.4 在 AWS CloudWatch 数据源插件中引入了对两种新查询语言的支持
- 在 Grafana 11.4 中，AWS CloudWatch 数据源插件也做了相应更新，提供同样的功能——以及同样的灵活性
- 1. 语法高亮，提升复杂查询的可读性

**行文脉络**

- 了解更多 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 11.4
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
