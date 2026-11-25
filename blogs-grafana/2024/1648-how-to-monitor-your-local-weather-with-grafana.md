# 如何用 Grafana 监控你本地的天气

> 原文标题：How to monitor your local weather with Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-your-local-weather-with-grafana/
> 发布日期：2024-12-27

---


## 核心要点

- 整个过程大约需要 30 分钟；完成后你会得到一个实用的天气预报 dashboard，可以直接在手机上查看
- 1. 注册 Grafana Cloud：你可以使用我们支持的任何登录方式，或用邮箱和密码注册
- 3. 导入一个预配置的天气 dashboard：Grafana Cloud 允许你导入其他用户创建的 dashboard
- Grafana 于 2013 年作为开源项目问世，如今已成长为一个拥有全球 2500 多万用户的繁荣社区
- 2. 安装 Infinity 数据源插件

## 导读

你是否曾经盯着一大堆原始数据，心想：「这玩意儿我该怎么看懂？」这正是 Grafana 的用武之地——把你的数据变成漂亮的 dashboard，里面有各种图形和其他可视化类型的 panel。（全文分 3 个小节展开。）

---

这篇面向 Grafana 新手的博客将带你走一个示例，演示 Grafana 究竟如何把你的数据变成抓人眼球的 dashboard。为此，我们会用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 做一个免费的天气 dashboard。（还没有 Grafana Cloud 账号？没关系，我们有慷慨的永久免费层，[今天就可以注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）

## Grafana 与 Grafana Cloud 速览

Grafana 是一个开源方案，让你能够采集、关联和可视化数据，无论数据存在哪里。这是因为 Grafana 支持大量数据源，适配广泛的用例——无论是监控服务器健康状况，还是[监控孩子有没有做完家务](https://grafana.com/blog/2024/04/01/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/?pg=how-to-monitor-your-local-weather-with-grafana&plcmt=in-text)。

Grafana 于 2013 年作为开源项目问世，如今已成长为一个拥有全球 2500 多万用户的繁荣社区。（*注：如果你想了解 Grafana 的起源与演进，可以看看[《The Story of Grafana》纪录片](https://grafana.com/blog/2024/02/12/the-story-of-grafana-documentary-from-one-developers-dream-to-20-million-users-worldwide/?pg=how-to-monitor-your-local-weather-with-grafana&plcmt=in-text)。*）

而 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是我们全托管、云端部署的可观测性平台，由 Grafana LGTM Stack 驱动（[Loki](https://grafana.com/oss/loki/?pg=how-to-monitor-your-local-weather-with-grafana&plcmt=in-text) 负责日志，[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化，[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace，[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责 metrics）。我们就用 Grafana Cloud 来做这个免费天气 dashboard。

## 如何用 Grafana Cloud 构建自定义天气 dashboard

下面我们走一个实例，演示如何把原始 JSON 数据变成一个天气预报 dashboard，使用 Grafana Cloud。整个过程大约需要 30 分钟；完成后你会得到一个实用的天气预报 dashboard，可以直接在手机上查看。

我们会使用[美国国家气象局（U.S. National Weather Service）](https://www.weather.gov/)提供的[免费公共 API](http://api.weather.gov)，它给出美国所有地区的详细预报信息。如果你不在美国，可以改用 [OpenMeteo](https://open-meteo.com/en/docs)（欧洲）或 [OpenWeatherMap](https://openweathermap.org/api)（全球）来获取本地天气数据。

下面是天气 API 以 JSON 格式返回的响应示例：

里面塞满了有用信息，但大多数人不想为了看天气去读 JSON。这就是 Grafana Cloud dashboard 登场的地方。

我们还会用到 Grafana 的 [Infinity 数据源](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)插件，它能让你查询并可视化来自 JSON、CSV、XML 和 GraphQL 端点的数据（可以把它理解成从几乎任何地方摄入数据的通用插件）。我们正是用它拿到驱动 dashboard 的原始天气数据。

每次你加载 dashboard，Grafana Cloud 都会连接 [weather.gov](http://weather.gov) API，并把结果渲染成一张表。

下图示意这条数据链路：

```
   ┌────────────────────┐
   │ weather.gov API    │  JSON 响应
   │ (NWS 公共接口)     │  periods[] / temperature / ...
   └─────────┬──────────┘
             │ HTTPS GET（按经纬度查 grid point）
             ▼
   ┌────────────────────┐
   │ Grafana Cloud      │
   │ ┌────────────────┐ │
   │ │ Infinity 数据源│ │  解析 JSON，抽取字段
   │ └───────┬────────┘ │
   │         ▼          │
   │ ┌────────────────┐ │
   │ │ Dashboard      │ │  Table / Time series / Stat panel
   │ │ （移动端优化） │ │
   │ └────────────────┘ │
   └─────────┬──────────┘
             ▼
      ┌──────────────┐
      │ 手机浏览器   │  收藏即可随时查看
      └──────────────┘
```

下面是创建天气 dashboard 的步骤简述。更详细的说明请看 [GitHub 上的这个教程](https://github.com/scarolan/grafana-cloud-tutorial/tree/main/01-the-journey-begins)。

1. [**注册 Grafana Cloud**](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)：你可以使用我们支持的任何登录方式，或用邮箱和密码注册。
2. **[安装 Infinity 数据源插件](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt&tab=installation)**。
3. **导入一个预配置的天气 dashboard**：Grafana Cloud 允许你导入其他用户创建的 dashboard。只要你会复制粘贴文本，你就能导入 dashboard！
4. **用国家气象局 API 接入你本地的天气数据**：要找到你本地的气象站，你需要根据所选城市的经纬度，使用国家气象局的 grid point。
5. **定制 dashboard**，填上你的城市名，并加书签以便日后使用。它的布局针对移动设备显示做了优化。

## 你的 Grafana Cloud 之旅在等你

这个练习只是你能用 Grafana Cloud 做到的事情中的一个小例子。

想了解更多，请看这些 [Grafana Cloud 资源](https://grafana.com/products/cloud/resources/?pg=blog&plcmt=body-txt)，包括博客、技术文档、网络研讨会和快速入门指南。如有任何问题，欢迎在我们的[社区论坛](https://community.grafana.com/?pg=how-to-monitor-your-local-weather-with-grafana&plcmt=in-text)或 [Slack](https://slack.grafana.com/?pg=how-to-monitor-your-local-weather-with-grafana&plcmt=in-text) 上联系我们。

> 💡 **译注**：这个示例的真正教学点其实不在天气，而在「Infinity 插件」这类通用数据源的价值：Grafana 的常规数据源（Prometheus、Loki 等）都要求后端是时间序列或日志系统，而 Infinity 把任意 HTTP/JSON 端点变成可查询源，于是 Grafana 的 panel 类型（Table、Stat、Time series）都能作用在非时序数据上。反过来说，也正因为数据不是时序的，「每次加载 dashboard 才去请求 API」这种模式在这里完全可行——如果换成每秒都在抓取的指标，就需要 Prometheus 那类专门的抓取与存储层了。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 整个过程大约需要 30 分钟；完成后你会得到一个实用的天气预报 dashboard，可以直接在手机上查看
- 1. 注册 Grafana Cloud：你可以使用我们支持的任何登录方式，或用邮箱和密码注册
- 3. 导入一个预配置的天气 dashboard：Grafana Cloud 允许你导入其他用户创建的 dashboard

**行文脉络**

- Grafana 与 Grafana Cloud 速览
- 如何用 Grafana Cloud 构建自定义天气 dashboard
- 你的 Grafana Cloud 之旅在等你

*（本段由正文结构与核心要点自动整理。）*
