# 公司为什么选择 Grafana Cloud 作为其托管可观测性平台

> 原文标题：Why companies choose Grafana Cloud for their hosted observability platform
> 原文链接：https://grafana.com/blog/why-companies-choose-grafana-cloud-for-their-hosted-observability-platform/
> 发布日期：2024-04-12

---


## 核心要点

- 在应用 Adaptive Metrics 的聚合建议几个月内，加上工程团队的内部努力，SailPoint 把指标量减少了 33%
- （他们立刻把 API 响应时间缩短了 3 秒
- %3Aquality(90)%2F&w=3840&q=75)
- 电力灵活性方案的先驱 Flexcity，在 2022 年冬天遇到一个巨大的挑战：在欧洲大范围能源危机中稳定法国国家电网
- 但他们从迁移到 Grafana Cloud 以及与 Grafana Labs 合作中得到的远不止这些

## 导读

三家不同的企业，一个共同的问题：SailPoint、Kushki 与 Flexcity 都在寻找一个托管方案，帮他们优化遥测存储、从可观测性策略中获得更多洞察，并让成本保持可控。（全文分 2 个小节展开。）

---

但他们从迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 以及与 Grafana Labs 合作中得到的远不止这些。「工程团队非常敏锐。他们是专家。这是最顶尖的那一批，」SailPoint 可观测性团队负责人 Omar Lopez 说。「这体现在产品本身，也体现在我们有问题或需要方案时得到的支持上。」

Kushki 的 IT 架构经理 Javier Valencia 在把公司现有的可观测性平台迁到 Grafana Cloud 时，感受到了同等程度的支持。「有了 Grafana Cloud，我们有一个在整过程中帮助我们的供应商，」Valencia 说。「这是双赢。」

本文中，三家全球公司讲述了他们在规模化的关键时刻迁到 Grafana Cloud 之后获得的收益 —— 以及 Grafana Labs 团队在达成目标中所起的重要作用。

## 1. 强大、统一的视图

对 Kushki 来说，快速响应至关重要。作为拉丁美洲领先的数字支付服务商，他们为该地区数百家客户管理安全的电子交易。为了全面监控这些交易与任何失败，他们转向了 Grafana Cloud。

「我们有一个工具看技术问题，另一个工具看业务问题，而它们又都和我们做可视化的工具分开，」Valencia 说。「所以我们最主要的目标，是找到一个能让我们完整看清系统的单一工具。我们还想更好地理解一笔交易为什么没成功 —— 是技术原因？业务原因？还是开发团队的某个改动？」

借助 Grafana Cloud 超过 100 个数据源插件的广泛网络，Kushki 无缝集成了来自 [MongoDB](https://grafana.com/solutions/mongodb/monitor/?pg=blog&plcmt=body-txt)、[Prometheus](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-prometheus/?pg=blog&plcmt=body-txt)、[AWS XRay](https://grafana.com/grafana/plugins/grafana-x-ray-datasource/?pg=why-companies-choose-grafana-cloud-for-their-hosted-observability-platform&plcmt=in-text) 与 [Amazon CloudWatch](https://grafana.com/docs/grafana/latest/datasources/aws-cloudwatch/?pg=blog&plcmt=body-txt) 的数据，构建成一个统一的监控方案。

%3Aquality(90)%2F&w=3840&q=75)

现在，他们能「在一个地方以可视化方式理解交易流转」，Kushki 云基础设施经理 Giacomo Orizzonte 说。此外，他们用 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 配置多维告警，优化响应时间。（他们立刻把 API 响应时间缩短了 3 秒。）

除了可观测性上的收益，Kushki 团队也看重 Grafana Labs 团队带来的透明度。「Grafana Labs 对他们的开发过程很诚实，」Valencia 说。「路线图里有哪些功能、说得清清楚楚，这对我们非常重要。」

他们也喜欢自己看到的一切。Orizzonte 说：「有 Grafana，未来很棒。」

想了解 Kushki 与 Grafana Cloud 的更多故事，[阅读他们的成功案例](https://grafana.com/success/kushki/?pg=blog&plcmt=body-txt)。

## 2. 为你的系统提供支持系统

电力灵活性方案的先驱 Flexcity，在 2022 年冬天遇到一个巨大的挑战：在欧洲大范围能源危机中稳定法国国家电网。为了应对这个前所未有的任务，Flexcity 转向 Grafana Cloud，利用其动态仪表盘监控客户群中实时的能源与电力消耗及生产水平。

Flexcity 的 CTO Mathias Deshayes 强调了 Grafana Cloud 托管服务的好处 —— 定期的安全更新、无需维护服务器，相比他们原来的 OSS 栈是显著改进。他们还用上了平台的白标（white-labeling）能力，为客户定制仪表盘。此外，Google 单点登录的集成简化了用户管理。

%3Aquality(90)%2F&w=3840&q=75)

除了技术上的优势，Flexcity 对 Grafana Labs 提供的出色支持印象深刻。「我们在巴黎有一位专属的客户支持联系人，」Deshayes 说。「我们每两周和他开一次会，这非常有帮助。」这份额外的资源也让 Flexcity 能轻松探索新功能，Deshayes 说：「现在用 Grafana 做上线活动时，压力更小，整体上信心更足。」

想了解更多，请看看 [Flexcity 可观测性旅程背后的完整故事](https://grafana.com/blog/2023/10/20/how-flexcity-used-grafana-cloud-to-help-balance-the-national-power-grid-in-france/?pg=blog&plcmt=body-txt)。

### 3. 在持续扩展的同时降低 TCO

身份管理方案的领导者 SailPoint，苦于管理一套不断扩张的 Prometheus 部署 —— 这需要大量人工投入，账单也一路上涨。

随着 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 的出现，这一切都变了 —— 那是 Grafana Cloud 里的指标管理功能，它让团队能把未被使用或部分使用的指标聚合为基数更低的版本，从而降低成本。在应用 Adaptive Metrics 的聚合建议几个月内，加上工程团队的内部努力，SailPoint 把指标量减少了 33%。

%3Aquality(90)%2F&w=3840&q=75)

「[Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=why-companies-choose-grafana-cloud-for-their-hosted-observability-platform&plcmt=in-text) 真的帮我们从此高效地增长，而不是让指标和成本一路爆炸，」SailPoint 可观测性负责人 Omar Lopez 说。「我们把数字算清楚后发现，Grafana Labs 愿意以更低的成本替我们运行这一切，还能减轻工程团队的负担。那就是我们的『啊哈』时刻。」

在 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt) 上尝到甜头后，他们决定把可视化与监控从 [Grafana OSS](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 迁到 Grafana Cloud。而且他们很渴望往自己的 Grafana Cloud 栈里加更多东西。Lopez 称 Grafana Labs 工程团队「简直非凡」，他说：「当他们发布新工具，或者做日志、链路以及可观测性的其他方面时，背后一定有扎实的工程思考，值得看一看、考虑一下。」

而这正是他的团队现在有更多时间去做的事。「我们在越来越多地探索 Grafana Cloud 的功能与服务，」Lopez 说。「就像小孩进了糖果店 —— 我们什么都想看看。」

想进一步了解 [Sailpoint 的可观测性栈](https://grafana.com/success/sailpoint/?pg=blog&plcmt=body-txt)。

下图把三家公司的处境、所用能力与结果并列出来：

```
 ┌──────────┬──────────────────┬────────────────────┬──────────────────┐
 │ 公司      │ 原有痛点           │ 用到的能力           │ 结果              │
 ├──────────┼──────────────────┼────────────────────┼──────────────────┤
 │ Kushki   │ 技术问题、业务问题、 │ 100+ 数据源插件      │ 一处看清交易流转    │
 │ 数字支付  │ 可视化三套工具分离  │ MongoDB/Prometheus │ API 响应时间       │
 │ (拉美)   │ 不知交易失败根因    │ AWS XRay/CloudWatch│  快 3 秒           │
 │          │                  │ Grafana Alerting   │                  │
 ├──────────┼──────────────────┼────────────────────┼──────────────────┤
 │ Flexcity │ 2022 冬季欧洲能源   │ 动态仪表盘           │ 实时监控电力供需    │
 │ 电力灵活性│ 危机下稳定法国电网  │ 托管服务（免运维）    │ 白标交付给客户      │
 │ (法国)   │ OSS 栈需自己维护    │ 白标 + Google SSO  │ 双周专属支持会      │
 ├──────────┼──────────────────┼────────────────────┼──────────────────┤
 │ SailPoint│ Prometheus 持续扩张 │ Adaptive Metrics   │ 指标量 -33%        │
 │ 身份管理  │ 人工投入大、账单涨  │ Grafana Cloud      │ TCO 下降           │
 │          │                  │  Metrics           │ 工程团队减负        │
 └──────────┴──────────────────┴────────────────────┴──────────────────┘
```

三家的共同点：**瓶颈都不在「能不能看」，而在「看得贵、看得散、看得累」** —— 所以解决方案也集中在存储成本、统一入口与运维负担三点上。

> 💡 **译注**：几个要点。第一，**Adaptive Metrics 的原理值得说清**：它统计指标的实际使用情况（哪些 label 被查询过、哪些从没被查），把「部分未使用」的 label 维度聚合掉，生成低基数版本，同时保留原始指标一段时间以便回滚 —— 所以文中 SailPoint 是「应用聚合建议」而不是「删指标」，减量 33% 是可逆操作的结果。第二，**TCO（Total Cost of Ownership）在这里的关键不是单价**：Lopez 说的「算清数字后发现更便宜」，算的是单价 + 自建 Prometheus 的人力 + 存储扩容 + 值班成本，托管把这个换算关系颠倒了。第三，**白标（white-labeling）是 Flexcity 这类 to-B 业务的刚需**：他们要把电力数据以自家品牌交付给客户，所以「Grafana 长什么样」反而不重要。第四，**「多维告警」在这里的作用**：Kushki 要区分技术失败与业务失败，单条指标告警做不到，得靠多 label 组合的规则（这就是第 1456 篇讲的 notification policy + label 路由那套），运营上才有意义。第五，**注意本文标题层级有出入**：第 3 节在原文里是 `###` 而非 `##`，这里按原样保留。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与仪表盘最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 在应用 Adaptive Metrics 的聚合建议几个月内，加上工程团队的内部努力，SailPoint 把指标量减少了 33%
- （他们立刻把 API 响应时间缩短了 3 秒
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 1. 强大、统一的视图
- 2. 为你的系统提供支持系统

*（本段由正文结构与核心要点自动整理。）*
