# Metrics、logs 与文学：走进荷兰国家图书馆的可观测性栈

> 原文标题：Metrics, logs, and literature: Inside The National Library of the Netherlands' observability stack
> 原文链接：https://grafana.com/blog/metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack/
> 发布日期：2025-01-07

---


## 核心要点

- 「我们拥有可追溯到 406 年前的文献，并在网站上 7×24 小时提供访问
- 「这意味着每年减少近 80,000 欧元的支出，从运营开支（OpEx）角度看相当不错，」van Engelen 说
- 「文学为人类增添价值，」荷兰国家图书馆平台工程师 Gerard van Engelen 在 GrafanaCON 2024 的一次演讲中说
- 在实体层面，这座图书馆藏有大量书籍——多到如果把馆藏一本本排开，总长可达令人惊叹的 120 公里
- 「我们存储了 3.5 PB 的数字文献，并且以每年 300 到 400 TB 的速度增长，」van Engelen 解释道

## 导读

即便在数字时代，你也不能否认一本好书的力量。而在荷兰国家图书馆（The National Library of the Netherlands），确保读者顺畅地获取这些书是头等大事。（全文分 4 个小节展开。）

---

「文学为人类增添价值，」荷兰国家图书馆平台工程师 Gerard van Engelen 在 [GrafanaCON 2024 的一次演讲](https://grafana.com/events/grafanacon/2024/data-management-and-monitoring-at-national-library-of-the-netherlands/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text)中说。「我们以数字和实体两种方式让荷兰文学可获取，从而连接世界各地的人——但主要是荷兰人。」

在实体层面，这座图书馆藏有大量书籍——多到如果把馆藏一本本排开，总长可达令人惊叹的 120 公里。但它同时存储了大量数据，帮助热切的读者通过网站以数字化方式访问这些书籍和其他文学资源。

「我们存储了 3.5 PB 的数字文献，并且以每年 300 到 400 TB 的速度增长，」van Engelen 解释道。「我们拥有可追溯到 406 年前的文献，并在网站上 7×24 小时提供访问。」

为了达成这个目标——并确保对数字资产的顺畅、可靠访问——团队求助于 Grafana。

> 想在 GrafanaCON——我们全年最大的社区大会——上讲你自己的故事吗？我们正在[寻找讲者，分享](https://pretalx.com/grafanacon-2025/)他们使用 Grafana、自建插件、精彩 dashboard 等的真实经验。这是一个由社区驱动的会议，聚焦于你最爱的可视化工具、它的数据源插件大帐篷，以及周边的开源生态——Prometheus、Loki、OpenTelemetry、Mimir 等等。

## 编写可观测性战略

荷兰国家图书馆希望把可观测性战略正式化，原因有几个关键点。首先，他们高度重视用户体验，希望深入了解应用性能。

「我认为我们写软件都是为了解决问题。如果问题没被解决，软件就是没在工作，」van Engelen 说。「但如果你不知道自己的软件没在工作，又怎么能采取行动？」

其次，作为政府机构，他们对日志保留时长有严格要求。他们想要一个能提供集中式日志存储、并有清晰明确策略的平台。

最后，团队希望具备基于实时数据做决策的能力。

「就荷兰国家图书馆而言，我们正在大幅扩建存储，」van Engelen 说。「我们希望事先就能为此做规划，而可观测性能帮到我们。」

## 为什么图书馆的「书库」选了 Grafana 这套栈

荷兰国家图书馆以前用过 Splunk，但最终选择落地 Grafana 来推动他们的可观测性战略。据 van Engelen 说，易用性是重要原因之一，尤其因为工程团队希望赋能开发者自己构建用于数据可视化的 dashboard。

「基础设施铺开之后，Grafana 的开发者体验相当轻松，我想大多数用过 Grafana 的人都已经知道这一点，」他说。

选择 Grafana 而非 Splunk 的第二个因素是成本。「这意味着每年减少近 80,000 欧元的支出，从运营开支（OpEx）角度看相当不错，」van Engelen 说。

原生 Prometheus 支持也是决定采用 Grafana 的一大因素。

「最终，我们综合评估了这些特性，认为 Grafana 对我们来说排第一，」van Engelen 对与会者说。

## 赋能开发者、降低 MTTR

荷兰国家图书馆在两台裸金属 VM 上部署了两个 Grafana server，配 PostgreSQL 数据库，另有 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text) 处理 metrics、[Grafana Loki](https://grafana.com/oss/loki/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text) 处理 logs，两者都以[单体模式（monolithic mode）](https://grafana.com/docs/mimir/latest/references/architecture/deployment-modes/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text#monolithic-mode)运行。

对于环境中运行在 VM 上的所有应用，他们安装了 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text)，它抓取日志和 Prometheus 端点，然后把日志与 metrics 分别发送给 Loki 和 Mimir。*（注：在 GrafanaCON 2024 上，我们[推出了 Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text)，这是我们新的开源遥测 collector，100% 兼容 OTLP，并为 OpenTelemetry 与 Prometheus 遥测格式提供原生 pipeline，支持 metrics、logs、traces 和 profiles。Alloy 使用最初在 Grafana Agent Flow 中引入的相同组件、代码与概念。Grafana Agent 现已弃用，处于长期支持阶段。想了解更多，请参阅[这篇博文](https://grafana.com/blog/2024/04/09/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text)。）*

团队还自建了一个 [Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection)，进一步简化开发者体验。

「我们把这些都模板化了，开发者在以代码定义基础设施时，唯一要做的就是定义一个含有应用名和端口号的变量，然后就可以开跑了，」van Engelen 说。「其余一切都自动铺开。」

通过在 Grafana 中可视化应用性能数据，团队实现了任何图书馆员都期盼的东西：一个安静的环境，让团队能更快调试问题、定位根因。

「我们可以用这些 dashboard，以极少的配置就相对快速地钻取到问题所在，」van Engelen 说。

下图示意这套栈的数据流：

```
  VM 上的各类应用（.NET / Java / 前端 …）
        │
        ▼
  ┌──────────────────────────────────────┐
  │ Grafana Agent（每台 VM 一个）        │
  │  ① 抓取日志文件                      │
  │  ② 抓取 Prometheus 端点              │
  └───────┬───────────────────┬──────────┘
          │ 日志              │ 指标
          ▼                   ▼
  ┌──────────────┐    ┌──────────────┐
  │ Grafana Loki │    │ Grafana Mimir│
  │ （单体模式） │    │ （单体模式） │
  └──────┬───────┘    └──────┬───────┘
         └────────┬──────────┘
                  ▼
        ┌──────────────────────┐
        │ Grafana ×2（裸金属） │  PostgreSQL 存配置
        │ 开发者自建 dashboard │
        └──────────────────────┘
                  ▲
         Ansible collection 模板化：
         只需填 app name + port
```

## 下一步

荷兰国家图书馆有宏大的计划，要在他们的图书馆「书库」中扩大 Grafana 栈的使用。

例如，展望未来，他们打算实施 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text) 以更主动地处理性能问题、用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text) 做分布式追踪、用 [Grafana Faro](https://grafana.com/oss/faro/?pg=metrics-logs-and-literature-inside-the-national-library-of-the-netherlands-observability-stack&plcmt=in-text) 做真实用户监控和前端应用可观测性。

「这对我们来说只是冰山一角，」van Engelen 说。

> 💡 **译注**：这个案例里「每年省近 8 万欧元」的数字值得放到上下文里看：他们只部署了两台 Grafana 服务器和 Mimir、Loki 的单体模式，规模并不大——却能在替换商业方案时省下这个量级，说明商业可观测性平台的定价往往与数据量强绑定，而数据量恰恰是「自动插桩 + 全量采集」最容易膨胀的部分。另一个细节是他们在裸金属 VM 上跑**单体模式**：单体模式把所有组件塞进一个进程，牺牲了水平扩展能力，但换来了极低的运维复杂度。对一座图书馆的内部系统来说，「一个人能看懂整个部署」比「能扩展到 1 亿序列」重要得多——选部署形态要看团队规模，而不是看别人的架构图。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 「我们拥有可追溯到 406 年前的文献，并在网站上 7×24 小时提供访问
- 「这意味着每年减少近 80,000 欧元的支出，从运营开支（OpEx）角度看相当不错，」van Engelen 说
- 「文学为人类增添价值，」荷兰国家图书馆平台工程师 Gerard van Engelen 在 GrafanaCON 2024 的一次演讲中说

**行文脉络**

- 编写可观测性战略
- 为什么图书馆的「书库」选了 Grafana 这套栈
- 赋能开发者、降低 MTTR
- 下一步

*（本段由正文结构与核心要点自动整理。）*
