# 用 Grafana Loki 与 Grafana Tempo 降低 MTTR：Houzz 可观测性改造实录

> 原文标题：How to reduce MTTR with Grafana Loki and Grafana Tempo: Inside the Houzz observability renovation
> 原文链接：https://grafana.com/blog/how-to-reduce-mttr-with-grafana-loki-and-grafana-tempo-inside-the-houzz-observability-renovation/
> 发布日期：2022-09-03

---

## 核心要点

- Houzz 在单体拆微服务之后，日志检索成了瓶颈：DevOps 与研发花大量时间翻日志定位生产问题，直接拖慢 MTTR 与 MTTI。
- 选型标准是「keep-it-simple」——最终选了 Grafana Loki；用 **Helm chart 部署到 Kubernetes 集群只花了 5 分钟**。
- Loki 的价值不在单一检索，而在**与 Grafana 里已有的 workload / 基础设施 metrics 交叉对照**，把「找日志」变成「按时间窗对齐指标看日志」。
- 微服务化带来网络侧可观测性缺口，Houzz 从长期使用的 Zipkin server 转向 **Grafana Tempo**，理由之一是 Loki 的表现让人愿意试这个新开源方案。
- Tempo 的关键成本优势是**只需要对象存储**即可运行，并在 Houzz 全公司范围推开，且与 Loki 深度集成：同一屏上从 log 跳到 trace。
- 结果是可用性上升、MTTR 与 MTTI 下降，同时研发满意度提升——因为不用在多个系统之间来回了。

## 导读

这是一篇客户案例，回答的问题是：一个已经规模化的电商平台，在单体拆成微服务之后，为什么愿意把日志和链路追踪的栈整体换成 Grafana 系？答案不是某个功能更强，而是三件事同时成立——部署足够快（Helm 五分钟）、存储成本足够低（Tempo 只依赖对象存储）、以及日志与链路能在同一屏上互相跳转。文中的技术含量集中在「取舍」上：从 Zipkin 换到 Tempo 付出了什么、留下的是什么。如果你正在评估日志与追踪方案，这篇可以当作用户侧的决策参照来读。

---

Houzz 是数百万房主与家装专业人士寻找灵感、采购装修材料的地方。但要想继续作为家装与设计领域的领先平台，随着公司规模扩张，[Houzz](https://www.houzz.com/) 的技术栈本身也需要一次翻新。为此，Houzz 团队从把单体应用改造为微服务开始。

随着 Houzz 持续增长、越来越多的数据流入，DevOps 团队意识到他们还需要彻底改造遗留的可观测性工具，以提升日志的可见性与检索能力。DevOps 与研发团队的生产力正在下滑，因为他们花了太多时间在日志里翻找生产系统问题的根因，而这些问题需要他们立刻处理。

Houzz 的 DevOps 负责人 Yoram Kruvi 着手寻找新的可观测性工具，一个能「把简单放在第一位」的工具。这就是 Houzz 选择 [Grafana Loki](https://grafana.com/oss/loki/) 的原因。

「在开始用 Loki 之前，检索日志是个挑战，」Kruvi 说。「Grafana 的一站式体验让我们能把数据与应用负载、基础设施指标交叉对照，这既省时间，也让我们更容易找到相关日志。」

对团队来说，从 Helm chart 部署 Grafana Loki 到 Kubernetes 集群、跑起来只花了五分钟。另外，因为有庞大且活跃的 Grafana 社区，Kruvi 知道他一旦遇到上手问题，很快就能找到答案。

「如果我的问题能被 Google 搜索回答，那这件事就值了，」Kruvi 说。

## 用 Grafana Tempo 打开链路追踪这扇窗

随着微服务进入技术栈，网络层面的可观测性问题很快浮现。于是在 Grafana Loki 打下的基础上，他们把 [Grafana Tempo](https://grafana.com/oss/tempo/) 作为首选的链路追踪工具，以更好地理解这些新服务之间是如何通信的。

传统上，Houzz 使用 Zipkin server 承载链路数据与分析。但当 [Grafana Tempo 发布](https://grafana.com/blog/2021/12/30/grafana-tempo-2021-year-in-review/)后，DevOps 团队基于 Grafana Loki 的表现，决定试一试这个新的开源方案。

「能把 Grafana Loki 里找到的日志直接关联到 Grafana Tempo 里的 trace，而且都在同一个屏幕上，这简化了调试过程，」Houzz 的 DevOps 工程师 Roman Vogman 说。

Vogman 还指出，Grafana Tempo 已在 Houzz 全公司范围采用，它的成本效率来自「只需要对象存储就能运行」。最棒的是，它与 Grafana Loki 深度集成。

「你可以轻松地从 metrics 到 logs 再到 traces，然后再返回，」Vogman 说。

> 💡 **译注**：这里的「只需对象存储」是 Tempo 与传统链路后端最本质的分歧点。Jaeger、Zipkin 这类系统通常需要 Elasticsearch 或 Cassandra 来支撑按 tag 的索引与检索，索引本身就是成本和运维负担；Tempo 只把 trace 块写进 S3/GCS 之类的对象存储，靠 trace ID 直查，再用 TraceQL / 指标生成器（metrics-generator）从 trace 里派生出可检索的聚合。代价是「不知道 trace ID 就没法查」，所以它必须和 Loki 的日志、Prometheus 的 exemplar 配合使用——文中反复强调「同一屏上互相跳」，正是在补这块短板。

## 通往成功未来的积木

通过采用 Grafana 工具、把可观测性策略收在同一个屋檐下，Houzz 的可用性提升了，MTTR 与 MTTI 下降了。

「我们不需要依赖多个系统。用 Grafana，所有数据和指标都在同一个系统、同一批视图里摆在我们眼前，」Kruvi 说。

这反过来提升了研发满意度——更不用说客户满意度的提升。Kruvi 说：「借助 Prometheus、Tempo 与 Loki 数据的关联，我们能揪出系统里的真实问题，端到端地跟踪它们、修好它们，并立刻看到恢复与改进。」

想进一步了解 Houzz 的可观测性蓝图，请阅读他们的完整[成功案例](https://grafana.com/success/houzz)。

*[Grafana Cloud](https://grafana.com/products/cloud/)* *是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费层，以及适配各种用例的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user)**！*

---

## 总结

- **拆微服务会把问题从「代码」搬到「网络」**：Houzz 的日志检索瓶颈与随后的追踪需求，都是微服务化的直接副作用，不是工具选错。
- **选型的决定性因素往往是「上手成本」而非功能表**：Helm 五分钟跑起来、社区能搜到答案，这类因素在真实决策中的权重比想象的高。
- **日志与链路的价值在关联，不在单独存在**：Loki 提供的日志、Tempo 提供的 trace、Prometheus 提供的 metrics 在同一屏上互相跳转，才让「端到端跟踪一个问题」变得可行。
- **Tempo 的成本模型要配着用法理解**：只依赖对象存储确实便宜，但代价是检索依赖 trace ID 或派生索引，所以它天然需要和日志、指标配套使用。
- **MTTR 与 MTTI 是一对指标**：前者衡量修多快，后者衡量多快发现问题。Houzz 说两者都下降，说明改进发生在「发现」和「定位」两个环节，而不只是修复动作变快。
- **换栈是有成本的**：从 Zipkin server 迁到 Tempo 意味着放弃原有的按 tag 检索习惯，用「日志/指标反查 trace」的路径替代。这一点在案例里被轻描淡写，但它是实际迁移中最容易低估的部分。
