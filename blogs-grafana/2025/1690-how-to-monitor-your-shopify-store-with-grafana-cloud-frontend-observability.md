# 如何用 Grafana Cloud Frontend Observability 监控你的 Shopify 商店

> 原文标题：How to monitor your Shopify store with Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability/
> 发布日期：2025-03-05

---


## 核心要点

- 在这个例子中，我把它放在第 10 行，然后点击 Save
- Shopify 是一个极好的工具，适合那些想卖产品但不想自己构建或维护电商平台的组织
- 就连一些过去自建电商平台的最大品牌，也看到了用 Shopify 加速业务的价值
- 然而，随着 Shopify 站点规模扩大与增长，你可能需要对商店性能有更多洞察
- 你也可能希望有能力把网站性能与 Shopify 业务数据以及其他分析系统关联到同一个地方

## 导读

[Shopify](https://www.shopify.com/) 是一个极好的工具，适合那些想卖产品但不想自己构建或维护电商平台的组织。就连一些过去自建电商平台的[最大品牌](https://www.sitebuilderreport.com/biggest-companies-using-shopify)，也看到了用 Shopify 加速业务的价值。（全文分 2 个小节展开。）

---

然而，随着 Shopify 站点规模扩大与增长，你可能需要对商店性能有更多洞察。你也可能希望有能力把网站性能与 Shopify 业务数据以及其他分析系统关联到同一个地方。

本文中，我将说明如何用 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 做到这一点——这是我们托管的真实用户监控（RUM）服务，为 Web 应用终端用户体验提供即时、可执行的洞察。Frontend Observability 由 [Grafana Faro](https://github.com/grafana/faro-web-sdk) 驱动，这是一个用于给基于 JavaScript 的浏览器应用插桩的开源 Web SDK。

我们将走一遍如何用 Frontend Observability 从 Shopify（或任何模板化 SaaS 建站工具）获取终端用户洞察，并把页面性能数据与 Shopify API 的一些业务指标关联起来。

## 在 Shopify 主题中接入 Grafana Faro SDK

开始之前，我们需要按[这些步骤创建一个 Frontend Observability 应用](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/quickstart/javascript/?pg=how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability&plcmt=in-text#create-an-frontend-observability-application/?pg=blog&plcmt=body-txt)。首先，指定应用名称以及 Shopify 网站的域名。然后点击 **Next**。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们把包类型选为 **CDN**，因为在本例中我们无法用包管理器把 Faro SDK 加到预构建的 [Shopify 主题](https://help.shopify.com/en/manual/online-store/themes)中。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

接下来，我们要复制 Faro Web SDK 配置中预配置好的代码片段，放进 Shopify 主题。Shopify 的模板语言叫 [Liquid](https://www.shopify.com/partners/blog/115244038-an-overview-of-liquid-shopifys-templating-language)，所以更新 Shopify 主题就是修改 `.liquid` 文件。

点击 **Continue**，再点 **Complete** 完成 Web 应用的创建。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

很好！现在我们只需要把这个代码片段放进 Shopify 主题。

在 Shopify 管理后台，进入 **Sales channel** 并点击 **Themes**。然后在当前主题上选择 **Customize**。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在顶部下拉菜单中选择 **Edit code**。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这一步可能因你使用的主题而异，但一般来说，下一步是把先前复制的 JavaScript 代码片段放到 **theme.liquid** 中的 `<head>` HTML 元素里。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在这个例子中，我把它放在第 10 行，然后点击 **Save**。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

就这样！保存改动后，你可以进入 Grafana Cloud Frontend Observability 预览 Shopify 商店并开始监控流量。我们能看到来自在线商店的 pageview、[web vitals](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability&plcmt=in-text) 与会话信息进入 Frontend Observability。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

> 💡 **译注**：Faro Web SDK 运行在浏览器里，通过 OTLP/HTTP 把 pageview、异常、web vitals 等"前端信号"发给 Grafana Cloud 的 collector endpoint。数据最终落在 Loki/Tempo/Prometheus 兼容存储中，因此在 Dashboard 里可以和其余遥测数据一起关联。

## 把性能数据与 Shopify 业务指标关联起来

现在我们有了网站性能的信息，那这些数据与销售表现有何关系？或者与我们最近跑的营销活动有何关系？

我们可以给 [Faro SDK 插桩发送自定义业务指标](https://grafana.com/blog/2023/09/07/how-to-use-the-grafana-faro-web-sdk-with-grafana-cloud-frontend-observability-to-gain-additional-app-insights/?pg=how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability&plcmt=in-text)，但本文中我们探讨如何让 Shopify 帮我们收集其中大量信息。具体来说，我们会用 [Shopify Admin API](https://shopify.dev/docs/api/admin-graphql) 与 [Grafana 的 Infinity 数据源](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability&plcmt=in-text)——它让你无缝查询并可视化来自 JSON、CSV、XML 与 GraphQL 端点的数据——来获取并展示这些信息。

首先，选出你经常查看、或经常与其他工具/系统交叉对照的 Shopify 指标——例如订单数、总销售额或营销活动表现。这些就是你要在自定义 Dashboard 上优先呈现的，省得在工具和标签页之间来回跳。

我们可以把每个 Admin API 查询放进一个使用 Infinity 数据源的 panel，就放在 Frontend Observability 中使用的性能指标查询旁边。想了解用 Infinity 可视化 Shopify 数据的深入示例与讲解，请查看这个 [GitHub 仓库](https://github.com/grafana/grafana-infinity-datasource/discussions/1162)。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

加上几个 panel 之后，我们就能看到页面性能数据与其他数据（例如订单数）并列展示。

![](https://grafana.com/media/blog/2025/03/shopify-fo/shopify-fo-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

就是这样！想了解更多 Grafana Cloud Frontend Observability 的内容，以及如何用它优化网站与应用性能，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=how-to-monitor-your-shopify-store-with-grafana-cloud-frontend-observability&plcmt=in-text)。

下图示意两条数据路径如何在一个 Dashboard 中汇合：

```
   访客浏览器（Shopify 店面）
   ┌───────────────────────────┐
   │ theme.liquid <head>        │
   │  └ Faro Web SDK            │
   └─────────────┬─────────────┘
                 │ OTLP/HTTP（pageview、web vitals、错误）
                 ▼
        Grafana Cloud Frontend Observability
                 │
                 ├──────────┐
                 ▼          ▼
       pageview/LCP 等指标   Loki（日志/异常）
                 │          │
                 └────┬─────┘
                      ▼
              Grafana Dashboard  ◀──── Infinity 数据源
                                        ▲
                                        │ GraphQL/JSON
                                 Shopify Admin API
                                 （订单数、销售额…）
```

左半边是"用户真实体验"，右半边是"业务结果"，把两者放在同一时间轴上，才能判断性能下滑是否真的伤了生意。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手前端可观测性最简便的方式。我们提供慷慨的永久免费套餐，包含每月 50,000 个用户会话等。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=frontend-observability&plcmt=hero-btn-1)**！*

---

## 总结

**关键结论**

- 在这个例子中，我把它放在第 10 行，然后点击 Save
- Shopify 是一个极好的工具，适合那些想卖产品但不想自己构建或维护电商平台的组织
- 就连一些过去自建电商平台的最大品牌，也看到了用 Shopify 加速业务的价值

**行文脉络**

- 在 Shopify 主题中接入 Grafana Faro SDK
- 把性能数据与 Shopify 业务指标关联起来

*（本段由正文结构与核心要点自动整理。）*
