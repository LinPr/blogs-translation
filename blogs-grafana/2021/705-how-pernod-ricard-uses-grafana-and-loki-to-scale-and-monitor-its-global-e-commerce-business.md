# Pernod Ricard 如何用 Grafana 和 Loki 支撑并监控其全球电商业务

> 原文标题：How Pernod Ricard uses Grafana and Loki to scale and monitor its global e-commerce business
> 原文链接：https://grafana.com/blog/how-pernod-ricard-uses-grafana-and-loki-to-scale-and-monitor-its-global-e-commerce-business/
> 发布日期：2021-07-21

---

## 核心要点

- Pernod Ricard 是一家市值 530 亿美元的酒类集团，2019 年电商占其业务的 14%，预计到 2023 年增长到 22% 以上；2020 年 3 月至 4 月中，仅美国市场销售额就跳涨超过 234%。
- 技术底座是「E-commerce Factory」：以 Magento 为核心，加上与外部服务交互的自研模块，部署在 AWS 上横跨 4 个 region，用 ECS 做容器编排。
- 目标是让全球 80 多个分支机构几分钟内自助起站、按需扩容，且开发团队不依赖 DevOps 在场就能部署和排障。
- 目前全球已有 30 多个电商站点，最近几周就有 4 个新站进入生产环境。
- 监控方案是 CloudWatch + Container Insights + Loki 三路数据统一汇聚到 Grafana；其中 CloudFront 日志由团队自研组件从 Kinesis 实时搬运到 Loki。
- 收益是「同一套技术栈」：指标口径在所有站点统一，公司内任何人都能自助取日志定位问题，不必再向运维申请权限。

## 导读

这篇案例回答的是「一个全球化的 D2C 电商体系，怎么在快速复制站点的同时不让可观测性成为瓶颈」。Pernod Ricard 的解法是把电商能力做成一套叫 E-commerce Factory 的模板——Magento 加自研集成模块，跑在 AWS 四个 region 的 ECS 上——然后让分支机构按按钮起站。站点数量一多，问题就变成「80 多个团队、30 多个站点，怎么用同一套语言描述故障」，他们的答案是把 CloudWatch 的指标、Container Insights 的容器指标和 Loki 里的日志全部收进 Grafana。读完你能看到一个真实的多站点架构长什么样、CloudFront 日志到 Loki 这条链路为什么要自研组件、以及「统一技术栈」在组织层面到底省了什么。

---

Pernod Ricard 是葡萄酒与烈酒行业里的敬酒对象，旗下拥有 Jameson、Absolut Vodka、Havana Club 等品牌，组合相当完整。

这家市值 530 亿美元的公司一直靠餐厅、俱乐部、门店和免税店这类传统分销渠道繁荣发展，但近年来 Pernod Ricard 把重心放在了发展直面消费者（D2C）的电商业务上。原因并不意外：2019 年电商占其业务的 14%，预计到 2023 年将增长到 22% 以上。

COVID-19 疫情只是加速了这些预测。2020 年 3 月到 4 月中旬之间，仅美国市场的销售额就跳涨超过 234%。面对涌向线上寻找鸡尾酒和自家吧台补给的消费者数量的指数级增长，Pernod Ricard 数字商务 IT 经理 Tony Khosravi 说：「我们必须在那里，而且必须快速到位。」

他们是如何快速、高效地扩展电商平台的？Pernod Ricard 团队在 GrafanaCONline 2021 的场次「[用 Grafana 和 Loki 监控全球 Magento 电商站点](https://grafana.com/go/grafanaconline/2021/ecommerce-grafana-loki/?pg=blog&plcmt=in-text)」里把这些细节开了瓶。

为了跟上全球需求，Pernod Ricard 专注于构建一个以消费者为中心的稳固平台，这个平台不仅要促进盈利，还要提供 7×24 的优质客户服务，因为 Khosravi 说「这是我们业务的核心」。

D2C 基础设施还需要可复制、可扩展，以便全球 80 多个分支机构能在几分钟内完成引导启动，并按需扩容——尤其是在黑色星期五这类大型活动期间。

然而，开发人员需要自主权，用先进的工具来处理问题。Khosravi 说：「我们需要让他们能够随时部署，不管我们的 DevOps 团队在不在。他们也需要能够随时调试。」

解决方案是一套以 Magento 为核心、加上用于与外部服务交互的自研内部模块的电商框架，开发人员可以把这些模块自由组合，拼出符合自己需求的网站「配方」（blend）。基础设施部署在 [AWS](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=blog&plcmt=in-text) 上，横跨四个不同的 region，容器化后用 ECS 编排，并使用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 和 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 做监控与日志。（想开始你自己的 Grafana 和 Loki 之旅？[免费注册 Grafana Cloud](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。）

这套技术栈被称为 E-commerce Factory，以服务的形式提供给 Pernod Ricard 的所有分支机构，缩短了上市时间。Pernod Ricard IT 解决方案架构师 Hakim Rouatbi 说：「我们部署的每个网站都是『电池已装好』的。它包含了我们调用所有 API 所需的全部集成，也包含了一切让你能清楚了解站点运行状况的东西。」他补充说：「它让我们按一下按钮就能部署新网站。」

到目前为止，全球已有 30 多个电商站点。Rouatbi 说：「门店的复杂度和数量增长得非常非常快。最近几周，我们就有四个新网站准备上生产。」

为了驾驭这种激进的增长，并确保所有分支站点的客户体验质量，团队需要监控整个技术栈、访问全部日志，还要能把日志导出给开发团队——其中一些团队没有 AWS 权限，很多人的开发背景也各不相同。

Rouatbi 说：「我们需要和 7×24 团队建立共同的基础。我们需要在日志和监控方面跟他们说同一种语言，这样才能在问题出现时快速定位、快速互相理解。」

最终，他们采用了 CloudWatch、Container Insights 和 Loki，所有数据都集中到 Grafana 里。

Rouatbi 演示了这套有效的监控栈如何产出 Grafana dashboard：既能给出数据库相关指标的全局概览（见上图），也能深入查看 ECS 集群。

随后，Pernod Ricard IT 架构与创新负责人 Laurent Bel 讲解了团队如何通过开发一个自定义组件、把数据直接从 Kinesis 传输到 Loki，解决了把 CloudFront 日志实时送到 Loki 的需求。他还展示了 Grafana dashboard 如何提供日志数据的细粒度视图，从而定位 CloudFront 错误持续增长的原因。

Loki 也被用于监控 ECS 容器日志。（想了解从 Amazon ECS 向 Loki 发送日志的详细教程，可以看 Grafanista Cyril Tovena 写的[这份实用指南](https://grafana.com/blog/2020/08/06/loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki/?pg=how-pernod-ricard-uses-grafana-and-loki-to-scale-and-monitor-its-global-e-commerce-business&plcmt=in-text)。）

下图是这套监控栈的数据流向：

![CloudFront 的访问日志经 Kinesis 由自研组件实时写入 Loki，与 ECS 容器日志合流；CloudWatch 与 Container Insights 的指标同 Loki 的日志最终都汇到 Grafana 的同一批面板里。](/images/posts/grafana/705-how-pernod-ricard-uses-grafana-and-loki-to-scale-and-monitor-its-global-e-commerce-business/01-monitoring-stack.svg)

Bel 说：「结果是，我们的开发人员可以轻松地从 Grafana 访问应用日志。如果 dev、staging 或生产环境出了任何问题，我们可以把日志访问权给到开发人员，让他们自己定位问题。这完全是自助式的。」

总体而言，Bel 说：「Grafana 和 Loki 帮助我们拥有了完全一致的技术栈，让维护一套可扩展的基础设施来支撑业务增长变得更容易。」从技术角度看，「我们把所有方面的指标彻底统一了，公司里任何人都能访问这些数据，这对排障很有帮助。」

最重要的是，Pernod Ricard 团队看重 Grafana Labs 的主要特质之一是「我们喜欢这家公司的心态，」Bel 说，「我们被开源精神所启发。」

*想进一步了解 Pernod Ricard 如何部署 Grafana 和 Loki 来扩展其电商业务，请[在这里观看完整场次](https://grafana.com/go/grafanaconline/2021/ecommerce-grafana-loki/?pg=blog&plcmt=in-text)。GrafanaCONline 2021 的所有场次现在都可以点播。*

> 💡 **译注**：这里自研「Kinesis → Loki」组件的动机值得说清楚。Loki 的写入接口是 push API，天然适合各类 agent（Promtail、Fluent Bit）拉日志再推上去；但 CloudFront 的日志不在你的主机上——它由 AWS 以 Kinesis Data Streams 的形式交付，消费方得自己从流里读记录、拼成 Loki 认的格式和标签。现成的 agent 通常只会读文件或 journald，不会消费 Kinesis 流，所以这里必须写一个中间件。真正要设计的不是「怎么发」，而是**标签**：Loki 靠标签索引，如果把 CloudFront 的请求路径或完整 query string 塞进标签，标签基数会爆掉，查询反而变慢；正确做法是把这类高基数字段留在日志正文里，只给 `distribution`、`status` 这类低基数维度打标签，再用 LogQL 在正文里过滤。

---

## 总结

- **「按按钮起站」的前提是模板化**：E-commerce Factory 把 Magento、集成模块和监控一起打包，新站点天然带可观测性。如果监控要站点建好之后再补，80 个分支机构里必然有大半补不上。
- **多站点体系里，统一比强大更重要**：CloudWatch、Container Insights、Loki 各自都不是最强的工具，但三路数据都落到 Grafana 之后，7×24 团队和开发团队看的是同一批面板、同一套标签，沟通成本才是真正被砍掉的那部分。
- **没有现成 agent 的日志源，就得自己写搬运**：CloudFront 日志以 Kinesis 流的形式交付，标准日志 agent 消费不了，自研组件是必要成本。写的时候重点在标签基数控制，而不是传输逻辑。
- **自助排障是这套架构的核心收益**：把 Grafana 的日志访问权直接开给开发团队，等于把「找运维要权限 → 等人查 → 回传结果」这个串行流程并行化。前提是日志里不能有需要脱敏的内容，否则开权限就是开风险。
- **案例里的数字是 2021 年的快照**：14% → 22% 是当时的电商占比预测，234% 是 2020 年 3–4 月的美国销售增幅。这些数字反映的是疫情期间的异常增长，不宜直接外推。
- **Loki 与 CloudWatch Logs 的分工**：CloudWatch 更适合 AWS 原生服务的短期排查，Loki 更适合跨 region、跨站点的长期聚合与 Grafana 内联查询。两者并存不是冗余，是查询场景不同。
