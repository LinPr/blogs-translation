# 可视化 Atlassian Statuspage、Cloudflare 与 Netlify 数据：Grafana Enterprise 数据源插件新进展

> 原文标题：Visualize Atlassian Statuspage, Cloudflare, and Netlify data: what's new in Grafana Enterprise data source plugins
> 原文链接：https://grafana.com/blog/visualize-atlassian-statuspage-cloudflare-and-netlify-data-whats-new-in-grafana-enterprise-data-source-plugins/
> 发布日期：2024-10-16

---


## 核心要点

- All incidents: 获取最近 50 个事件的列表，包括上述所有未解决事件，以及已解决或处于 postmortem 的事件
- All scheduled maintenances: 获取最近 50 个计划维护的列表，包括上面两条所述以及已完成的维护
- 1. DNS analytics：借助 Cloudflare DNS analytics，你可以访问关于域名系统的关键数据
- 2. Radar：Cloudflare Radar 是一个由 Cloudflare 全球网络数据驱动的服务，是展示全球互联网流量、攻击与技术趋势的枢纽
- Sites：查看 Netlify 账号内所有站点的相关信息，包括唯一标识符、名称、域名、构建设置以及其他配置细节

## 导读

作为 Grafana Labs「大帐篷（big tent）」理念的一部分，我们相信无论数据存放在哪里，你都应该能够访问它并从中得出有意义的洞见。（全文分 4 个小节展开。）

---

我们践行这一理念的方式之一，就是 Enterprise 数据源。Enterprise 数据源插件在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的[永久免费层](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）中可用，让你能在 Grafana 内部连接外部系统，从而用你熟悉且喜爱的 Grafana 仪表盘可视化各种来源的数据。

我们目前提供[超过 30 个 Enterprise 数据源](https://grafana.com/grafana/plugins/data-source-plugins/?plcmt=body-txt&enterprise=1&pg=visualize-atlassian-statuspage-cloudflare-and-netlify-data-whats-new-in-grafana-enterprise-data-source-plugins)，并持续扩展这份清单，好让你能连接并可视化所有常用的数据源。

本文重点介绍我们最近推出的三个 Enterprise 数据源——**Atlassian Statuspage**、**Cloudflare** 与 **Netlify**——以及如何立刻开始可视化你的数据。

## Atlassian Statuspage

Atlassian 是一个软件开发平台，帮助敏捷团队规划、跟踪并发布应用，并在此过程中紧密协作。该平台的一部分就是 [Atlassian Statuspage](https://www.atlassian.com/software/statuspage)，一个帮助组织向用户通告服务中断、计划维护或其他事件的工具。

现在，借助 [Atlassian Statuspage Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-atlassianstatuspage-datasource/?plcmt=body-txt&pg=visualize-atlassian-statuspage-cloudflare-and-netlify-data-whats-new-in-grafana-enterprise-data-source-plugins)，你可以快速、轻松地可视化与中断、维护窗口、事件等相关的数据。具体来说，你可以对 Statuspage 数据执行以下查询：

- `Summary:` 获取整页的状态汇总，包括事件指示器（none、minor、major 或 critical），以及「all systems operational」「partial system outage」之类的描述。
- `Status:` 查看该页面的整体运行状态。
- `Components:` 查看页面上所有[组件](https://support.atlassian.com/statuspage/docs/what-is-a-component/)的列表——组件即你服务的各个独立基础设施或功能部件——以及它们的状态，例如 operational、degraded\_performance、partial\_outage 或 major\_outage。
- `Unresolved incidents:` 查看所有未解决事件的列表。该 endpoint 会返回处于 investigating、identified 或 monitoring 状态的事件。
- `All incidents:` 获取最近 50 个事件的列表，包括上述所有未解决事件，以及已解决或处于 postmortem 的事件。
- `Upcoming scheduled maintenances:` 查看即将到来的维护窗口列表（即仍在排期中的）。
- `Active scheduled maintenances:` 查看正在进行的维护工作列表（即进行中或验证中的计划维护）。
- `All scheduled maintenances:` 获取最近 50 个计划维护的列表，包括上面两条所述以及已完成的维护。

想进一步了解目前处于 public preview 的 Atlassian Statuspage 数据源，请查看我们的[技术文档](https://grafana.com/docs/plugins/grafana-atlassianstatuspage-datasource/latest/?pg=blog&plcmt=body-txt)。

## Cloudflare

借助同样处于 public preview 的 [Cloudflare Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-cloudflare-datasource/?pg=blog&plcmt=body-txt)，你可以在 Grafana 仪表盘内查询并可视化 Web 应用安全与性能平台 Cloudflare 的数据。

该数据源目前允许你查询两个 Cloudflare 服务：

1. **DNS analytics**：借助 Cloudflare DNS analytics，你可以访问关于[域名系统](https://www.cloudflare.com/learning/dns/what-is-dns/)的关键数据。查询该服务，你可以获取一段时间内、或按时间间隔分组的聚合[指标](https://developers.cloudflare.com/dns/reference/analytics-api-properties/#metrics)汇总列表，例如平均响应时间。
2. **Radar**：Cloudflare Radar 是一个由 Cloudflare 全球网络数据驱动的服务，是展示全球互联网流量、攻击与技术趋势的枢纽。借助 Grafana Cloudflare 数据源，你可以通过 Radar API 查询多种 Radar 数据集——例如 `Get HTTP Protocols Summary/Time Series` 与 `Get Operating Systems Summary/Time Series`。

你可以在我们的[技术文档](https://grafana.com/docs/plugins/grafana-cloudflare-datasource/latest/?pg=visualize-atlassian-statuspage-cloudflare-and-netlify-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)中进一步了解 Cloudflare Enterprise 数据源。

## Netlify

现在也可以用 [Netlify Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-netlify-datasource/?pg=blog&plcmt=body-txt)在 Grafana 中可视化 Netlify（一个用于构建、部署并扩展现代 Web 应用的平台）的数据了。

查询编辑器允许你执行以下查询：

- `Sites`：查看 Netlify 账号内所有站点的相关信息，包括唯一标识符、名称、域名、构建设置以及其他配置细节。
- `Builds`：查看每次构建的详情，包括构建 ID、状态（例如 building、ready 或 failed）、commit 信息，以及构建开始与结束的时间戳。
- `Deploys`：查看每次部署的数据，包括部署 ID、部署上下文（例如 production 或 staging）、部署状态（例如 ready 或 error），以及已部署站点的 URL。
- `SSL certificates`：获取站点 SSL 证书的详情，包括证书 ID、域名、到期日期与状态，以帮助确保连接安全。
- `List site forms`：查看你在 Netlify 站点上创建的表单信息，包括表单 ID、名称、提交数与设置。
- `Form submissions`：查看每次表单提交的详情，例如提交 ID、表单 ID、提交数据与时间戳。
- `Account build status`：总览整个 Netlify 账号的构建状态，包括与构建配额相关的关键信息，好让你监控账号的构建用量。

Netlify 的 Grafana Enterprise 数据源目前处于 public preview。你可以在我们的[文档](https://grafana.com/docs/plugins/grafana-netlify-datasource/latest/?pg=visualize-atlassian-statuspage-cloudflare-and-netlify-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)中进一步了解。

下图示意这三类外部系统的数据如何经 Enterprise 数据源插件进入 Grafana：

```
   ┌───────────────────┐
   │ Atlassian Status- │──┐
   │ page API          │  │  grafana-atlassianstatuspage-datasource
   └───────────────────┘  │   （status / components / incidents）
                          │
   ┌───────────────────┐  │  grafana-cloudflare-datasource
   │ Cloudflare API    │──┤   （DNS analytics / Radar）
   │（DNS + Radar）     │  │
   └───────────────────┘  │
                          ├──────────▶ ┌────────────────────────┐
   ┌───────────────────┐  │            │ Grafana Enterprise /    │
   │ Netlify API       │──┘            │ Grafana Cloud           │
   │（sites/builds/…）  │               │  ┌──────────────────┐   │
   └───────────────────┘               │  │ Dashboard / Panel│   │
                                        │  └──────────────────┘   │
                                        └────────────────────────┘
   共同点：插件内完成 OAuth/API token 认证与分页，
   前端只看到结构化的 DataFrame，可用任意面板渲染。
```

> 💡 **译注**：这类「外部 SaaS 数据源」与 Prometheus / Loki 那类指标日志数据源有个本质区别：它们返回的是**业务对象清单**（站点、构建、事件），而不是连续的时序。所以在 Grafana 里更适合用 Table、Stat、State timeline 之类的面板，并且往往需要自己做一次「计数/聚合」才能画出趋势线。另外注意，这些插件都标注为 public preview，API 字段和查询能力仍可能变化。

## 我们想听到你的声音

我们最近为 Grafana、合作伙伴与社区共同构建的数据源插件创建了一份新的[公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)。现在所有 Grafana 用户都能看到我们当前的插件开发计划，也能[申请新插件](https://github.com/grafana/grafana/issues/new?assignees=&labels=area%2Fdatasource%2Ctype%2Fnew-plugin-request&projects=&template=3-data_source_request.yaml&title=%5BNew+Data+Source%5D%3A+%3Cname-of-service%3E)、给已有请求投票，或留言提出想法与需求。有想法？今天就联系我们！

*上手 Enterprise 数据源插件最便捷的方式是在* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。我们有一个慷慨的永久免费层，包含 3 个活跃用户的 Enterprise 数据源访问权限。如果你还没注册，* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- All incidents: 获取最近 50 个事件的列表，包括上述所有未解决事件，以及已解决或处于 postmortem 的事件
- All scheduled maintenances: 获取最近 50 个计划维护的列表，包括上面两条所述以及已完成的维护
- 1. DNS analytics：借助 Cloudflare DNS analytics，你可以访问关于域名系统的关键数据

**行文脉络**

- Atlassian Statuspage
- Cloudflare
- Netlify
- 我们想听到你的声音

*（本段由正文结构与核心要点自动整理。）*
