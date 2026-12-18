# Grafana 12.3 发布：交互式学习体验、全新改进的日志可视化，以及更多

> 原文标题：Grafana 12.3 release: Interactive learning experiences, new and improved logs visualizations, and more
> 原文链接：https://grafana.com/blog/grafana-12-3-release-all-the-latest-features/
> 发布日期：2025-11-19

---


## 核心要点

- 该数据源使用 Piped Processing Language（PPL），并且还支持对 Amazon OpenSearch Service 使用 AWS Sigv4 认证
- 今天就下载 Grafana 12.3，或者注册 Grafana Cloud 体验全部最新特性——它提供真正有用的永久免费额度和适配各种场景的套餐
- PPL 查询编辑器现在包含一个多行输入框，支持语法高亮、PPL 关键字与命令建议，以及索引字段补全
- 要为本地部署环境添加原始查询（raw query）支持，请启用 honeycombEnableRawQuery feature flag
- 如果你是 Grafana Cloud 用户，请联系支持团队申请访问权限，并把你的想法告诉我们！

## 导读

要为本地部署环境添加原始查询（raw query）支持，请启用 `honeycombEnableRawQuery` feature flag。如果你是 Grafana Cloud 用户，请联系支持团队申请访问权限，并把你的想法告诉我们！（全文分 4 个小节展开。）

---

### OpenSearch 数据源中写查询更快了

*在 Grafana 所有版本中均 generally available*

[Grafana 的 OpenSearch 数据源](https://grafana.com/docs/plugins/grafana-opensearch-datasource/latest//?pg=blog&plcmt=body-txt)让你可以可视化存储在 OpenSearch 中的日志或指标——OpenSearch 是社区驱动、采用 Apache 2.0 许可的开源搜索与分析套件。该数据源使用 Piped Processing Language（PPL），并且还支持对 [Amazon OpenSearch Service](https://aws.amazon.com/opensearch-service/) 使用 AWS Sigv4 认证。

现在，得益于[语法高亮、补全建议与示例查询](https://grafana.com/whats-new/2025-11-04-opensearch-ppl-language-support-and-sample-queries//?pg=blog&plcmt=body-txt)，在 OpenSearch 数据源中编写 PPL 查询比以往更容易。

PPL 查询编辑器现在包含一个多行输入框，支持语法高亮、PPL 关键字与命令建议，以及索引字段补全。想看看这些新特性实际效果，在查询编辑器的 `Query type` 下拉框中选择 PPL，然后开始输入即可。

下图示意这次发布中 PPL 查询编辑器的增强点：

```
   ┌─────────────────────────────────────────────┐
   │ Query type: [ PPL ▼ ]                       │
   ├─────────────────────────────────────────────┤
   │ source = logs-*                             │
   │ | where status >= 500       ← 语法高亮      │
   │ | stats count() by host     ← 命令建议      │
   │                             ← 字段补全      │
   └─────────────────────────────────────────────┘
                    │
                    ▼
            OpenSearch（PPL / Sigv4）
```

编辑器从"纯文本框"升级为带语义提示的补全环境，减少了查文档与试错的往返。

## 深入了解 Grafana

想获得 Grafana 全部新特性的详细清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-3/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你对新特性的使用体验，讨论最佳实践，探索把这些更新融入工作流的创意方式。你的见解与用例对丰富 Grafana 生态极具价值。

## 升级到 Grafana 12.3

今天就下载 [Grafana 12.3](https://grafana.com/grafana/download/12.3.0?pg=blog&plcmt=body-txt)，或者注册 Grafana Cloud 体验全部最新特性——它提供真正有用的永久免费额度和适配各种场景的套餐。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号吧。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从早期版本升级的用户提供了分步说明，确保平滑过渡。

## 特别感谢我们的社区

我们衷心感谢 [Grafana 社区](https://grafana.com/categories/community/?pg=grafana-12-3-release-all-the-latest-features&plcmt=in-text)！

从 pull request 到宝贵的反馈，你们的贡献对持续改进 Grafana 至关重要。你们的热情与投入，激励着 Grafana Labs 不断创新并提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboards 等能力最简便的方式。我们提供慷慨的永久免费额度和适配各种场景的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：这里提到的 `honeycombEnableRawQuery` 是 Grafana 的 feature toggle，用于在 OSS 版本中打开 Honeycomb 数据源的原始查询模式；Grafana Cloud 上则由服务端按账户灰度开启，所以需要联系支持团队。

---

## 总结

**关键结论**

- 该数据源使用 Piped Processing Language（PPL），并且还支持对 Amazon OpenSearch Service 使用 AWS Sigv4 认证
- 今天就下载 Grafana 12.3，或者注册 Grafana Cloud 体验全部最新特性——它提供真正有用的永久免费额度和适配各种场景的套餐
- PPL 查询编辑器现在包含一个多行输入框，支持语法高亮、PPL 关键字与命令建议，以及索引字段补全

**行文脉络**

- 深入了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 12.3
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
