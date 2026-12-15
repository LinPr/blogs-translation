# Uken Games 如何用 ClickHouse 把可观测性成本降低 87%

> 原文标题：How Uken Games reduces observability costs by 87% with ClickHouse
> 原文链接：https://clickhouse.com/blog/uken-games-clickhouse-observability-stack
> 发布日期：2026-09-01
> 原文作者：ClickHouse

---

## 核心要点

- Uken Games 用 ClickHouse 作为可观测性平台的链路存储，监控支撑数百万玩家的手游后端。
- 用「开源 + ClickHouse」的栈替换 Datadog 后，年度可观测性成本下降 **87%**，新栈每年运行成本约 **1.2 万美元**。
- 全部链路装在一个 ClickHouse 节点上，磁盘占用约 **170 GB**；上游是 OpenTelemetry collector，配合 SigNoz、Prometheus 和 Grafana。
- 新栈覆盖 **300 个容器、50 台以上 EC2、100 块以上磁盘、100 多个服务部署**，迁移全过程零停机。
- 因为省下的钱太多，工程投入**不到两年**就回本；团队同时拿回了基础设施控制权，摆脱供应商锁定。
- 省钱的一半功劳在「删数据」：团队砍掉了 95% 采集了却没人用的指标与属性，链路只保留错误与高延迟等关键样本，其余取 5–10% 代表性采样，数据保留期压到两周。

## 导读

这是一篇客户案例，讲的是多伦多独立游戏工作室 Uken Games 如何把可观测性从 Datadog 整体搬到开源栈。它的价值不在于「又一家公司省了钱」，而在于三条可复用的经验：采集层用两层 OTel collector 拆分「便宜的本地交接」和「昂贵的批量缓冲」；告警本身用 CloudFormation 做成代码，几百条告警一次点击就能建好；以及最反直觉的一点——迁移是砍数据的契机，「你根本用不到那么多」。读完你能拿到一套中等规模（300 容器）团队的替换方案与成本结构。

---

当你做的是面向数百万玩家的游戏、还和全球最大的品牌合作时，有一个问题比其他所有问题都重要：你怎么知道玩家玩得开心？

[Uken Games](https://uken.com/) 是一家位于多伦多的独立游戏工作室，成立于 2009 年，合作过 Sony Pictures、Apple 这样的名字，做过一款嵌在 Tim Hortons app 里的手游，还以 1 亿美元把一款游戏卖给了开发商 Jam City。

这家工作室的成败，不只取决于它能否留住玩家，也取决于它能否**观测并理解**玩家行为。否则玩家会流失，转投竞品。在 [2026 年 6 月多伦多的一场 ClickHouse meetup](https://clickhouse.com/videos/meetuptorjun0201) 上，当时还是 Uken 软件开发者的 Alexei Zenin 讲了他们如何回答这个问题、如何决定采集什么。

<iframe width="768" height="432" src="https://www.youtube.com/embed/FiK5ZGE8GNY" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>

Alexei 把可观测性分成两层。上层是产品分析，用来揭示一款游戏是否好玩：日活、通关关卡数、内购、会话时长和留存。下层是他称之为「技术可观测性」的地基：CPU、内存、延迟和错误信号，用来确认整套机器至少还在正常运转。

在底层，Uken 跑着从云存档、道具库存到推送通知和排行榜的各种服务。「大家拼命争排行榜第一，」Alexei 说。「他们会 7×24×365 地发『工单』说『有人作弊，第一名应该是我』。而且最关键的是，这些人更可能是付费用户。」在这种场景下，有遥测数据能佐证、能证明谁对谁错，价值无可替代。

但监控这种规模的业务是有代价的。我们和 Alexei 聊了聊他们为什么把 Uken 从 Datadog 上搬走，以及为什么在 ClickHouse 上重建可观测性栈帮公司把年度成本降了 87%。

## 供应商锁定带来的挑战 {#challenges_with_vendor_lock_in}

多年来，Uken 用 Datadog 监控自己的基础设施——300 个容器、50 台以上 EC2 机器、100 块以上磁盘、几十个数据库、100 多个服务部署。Alexei 说：「它运行得不错，但即便我们做到最好的降本努力，账单还是会一路涨回不可持续的水平。」

![](https://clickhouse.com/uploads/uken_games_sep2026_image1_efa0e210ae.jpg)

*Uken 的旧架构：日志送 CloudWatch，链路和指标经由 Datadog agent 转发。*

作为其复杂定价的一个例子，他提到 Datadog 的容器定价：每容器每小时额外 0.002 美元，或者可以选择按每容器每月 1 美元预购容器。与此同时，Alexei 说，专有的 Datadog agent 已经深深织进 Uken 的系统，所有筹码都在供应商手里。比如 Datadog 的定价模型开始渗进架构决策——监控不同技术的价格差异巨大，serverless 和 EC2 就是两种价。

## 围绕 ClickHouse 搭建新栈 {#a_new_stack_built_around_clickhouse}

Uken Games 团队定下的方案是：「Datadog 出去，开源进来。」新系统有三个目标：更低的成本；偏开源但保持灵活的架构；以及在可观测性三大支柱——指标、链路、日志——上做到**务实的**功能对等。

新系统的数据面是 OpenTelemetry，Alexei 称之为可观测性「新的事实标准」。「本质上，你能以标准、与供应商无关的方式采集各类信号并定义它们，」他说。「标准是 OpenTelemetry，我们不必把它写进某个特定数据库。写到哪儿是管道下游才做的决定，而且由你掌控。供应商锁定不再存在。ClickHouse 的开源基因与这一理念高度契合。」

采集通过 OTel collector 完成——那是以 YAML 配置的独立 Go 进程——分两层部署。一个轻量 agent 跑在每个 ECS 实例上、与微服务并列；应用通过一次快速的 localhost 调用把每条链路交给它，agent 在转发前可做预过滤，然后发往网关层，由网关层自动扩缩容、批量合并并缓冲写入 ClickHouse。这种拆分让边缘侧的埋点保持廉价——快速的本地交接几乎不碰正在运行的应用——同时把扩缩容和缓冲这些更重的工作集中到一处，团队可以独立调优。

链路则经由 SigNoz 写入 ClickHouse，那是一个构建在 ClickHouse 之上的开源 APM 工具。「我们能拿到和 Datadog 完全一样的手感和味道，」Alexei 说。「你不需要进 SigNoz 里指定『这是支付服务，给我看这些图』。错误率、P90、每秒请求数这些套路化指标，都是从遥测数据里自动推断出来的。」

![](https://clickhouse.com/uploads/uken_games_sep2026_image2_4ff180e233.jpg)

*Uken 的链路管道：每个 ECS 实例上的 agent collector 汇入负载均衡的 OTel 网关层，再写入单个 ClickHouse 节点，SigNoz 坐在这套之上。*

真正让 Alexei 印象深刻的是底下那个数据库。单个 ClickHouse 节点就吃下了公司产生的全部链路。「我做的只是把 ClickHouse 打开，它就跑起来了，我很喜欢这一点，」Alexei 说。「我有太多别的东西要重新工程化、要重建。它这么简单，恰好证明了它的性能和背后的工程水平。」

指标走同样的 collector 模式进入 AWS 托管的 Prometheus——这是有意的选择，因为不管建了什么，Uken 都要自己 on-call，而开放的 Prometheus 标准意味着一旦 AWS 涨价，团队随时可以走。日志仍留在 CloudWatch；按 Alexei 的说法：「我们发现它并不是最大的成本黑洞，重新工程化它的投入不值当。」最后，Grafana 充当粘合剂，查询指标，并向 Slack 和 PagerDuty 告警，闭合整个回路。

Uken 团队还把告警本身也自动化了：他们写了一个自定义的 CloudFormation resource，让告警完全通过代码来开通。工程师不是在 Grafana 里手点，而是在 YAML 里定义一条告警、开一个 pull request，合并后由 Jenkins 部署 CloudFormation 栈，栈再通过 API 在 Grafana 里开通这条告警。「我点一下按钮就能实例化几百条告警，」Alexei 说。Grafana 现在每分钟对 ClickHouse、CloudWatch 和 Prometheus 发出约 600 次查询，警告升级到 Slack，凌晨三点的紧急情况升级到 PagerDuty。

![](https://clickhouse.com/uploads/uken_games_sep2026_image3_028b343352.jpg)

*Uken 的告警层：Grafana 查询 ClickHouse、CloudWatch 与托管 Prometheus，告警通过 CloudFormation 以代码定义，再升级到 Slack 和 PagerDuty。*

> 💡 **译注**：为什么要把 collector 拆成「边缘 agent + 网关」两层，而不是让每个应用直连后端？关键在于两类成本的性质不同：本地交接是**同步、低延迟、按请求计**的，必须便宜；而批量、压缩、重试、扩缩容是**异步、可缓冲、按吞吐计**的，集中起来才好调。拆开之后，边缘侧不随后端规模扩张而变贵，网关侧也能独立横向扩容——这也是几乎所有大规模 OTel 部署的标准形状。

## 一路走来的经验 {#lessons_learned_along_the_way}

对 Uken 团队来说，这次迁移也成了一个砍浪费的强制触发器。Alexei 说，团队采集的指标和属性里有 95% 是没人用的，并补充：「如果要总结我们所有的经验，就是：你根本用不到它。尽量多删。」

链路也做了类似的重新思考。「你真的需要采集每一条成功的链路吗，」Alexei 问，「还是只要一个统计上有代表性的样本，比如 5–10%？」他们最后采用的做法是：保留重要的链路——比如出错的、高延迟的请求——其余取代表性样本，扔掉噪声。为避免出现盲区，他们的告警基于**不采样**计算出的聚合指标，所以裁剪数据永远不会削弱信号。

他们还刻意避免过度工程。「如果你只是一个人想排查问题，看板加载真的不需要毫秒级响应，」Alexei 说。而且没有任何监管要求让数据保留数年，于是他们把保留期压到两周。「这对降本有帮助，」他补充道。

## 结果：一个 ClickHouse 节点，便宜 87% {#the_results_one_clickhouse_node_87_cheaper}

今天，Uken 的全部链路跑在一个 ClickHouse 节点上，用掉约 170 GB 磁盘，由若干 OTel collector 喂入。新系统上线过程中零停机——对一个面向全球数百万玩家的在线服务来说，这是相当不容易的成就。

「我们做到了务实的功能够用：能探查、能可视化、能采集所有这些指标和链路，同时游戏还在正常运转，」Alexei 说。「我很自豪地说，我们搭建的开源方案每年运行成本只有约 1.2 万美元，」他说。「几乎是一个数量级的成本下降。」由于省下的钱如此之多——接近 87%——工程投入不到两年就回本了。除了以零头价格达到与 Datadog 务实对等的能力，Uken 现在还完全掌控基础设施，能避开供应商锁定，也能按未来的需要演进系统。

## 为什么值得选开源可观测性 {#the_case_for_open_source_observability}

Alexei 在演讲最后指出，具体用什么栈其实不如「往哪个方向走」重要。他说，ClickHouse 是「任何时候你有大量数据又想快速分析时的首选工具」——无论是像 Uken 这样的混合架构，还是通过 [ClickStack](https://clickhouse.com/clickstack) 这类一体化开源项目使用，后者被他称作「真的很容易部署和运行」。

他更宏观的观点是：开源可观测性工具已经成熟到可以当作严肃的**默认选项**，而不是妥协。「作为整个行业，是时候开始想怎么从供应商手里把杠杆拿回来了，」他说，「并且开始更多地拥抱开源工具，帮我们对自己写的代码建立信心与信任。」

---

## 开始用 ClickHouse 做可观测性

在 ClickHouse 上构建快速、低成本的可观测性，原生支持 OpenTelemetry 的日志、指标和链路。

[了解 ClickStack](https://clickhouse.com/clickstack?loc=blog-cta-1695-get-started-with-clickhouse-for-observability-explore-clickstack&utm_blogctaid=1695)

---

## 总结

- **87% 的降幅来自两头同时用力**：一头是换成开源栈（ClickHouse + OTel + SigNoz + Grafana），另一头是砍掉 95% 没人用的指标、把链路改成「重要全留 + 其余 5–10% 采样」、保留期压到两周。
- **迁移是最好的砍数据时机**：平时没人敢动的采集项，在换栈时天然有正当理由重新审视；「你根本用不到它」这条经验比任何技术选型都更容易复现。
- **采样不能污染告警**：告警基于不采样的聚合指标计算，链路才做代表性采样——这是「省数据但不省信号」的关键分界。
- **两层 collector 是规模化的关键形状**：边缘 agent 保证交接廉价，网关层集中做批量与缓冲，两侧可以独立扩缩容。
- **告警也要 IaC**：用 YAML 定义 + CloudFormation + Jenkins 实现「几百条告警一次点击建好」，避免了手点 Grafana 带来的漂移。
- **规模参考值**：300 个容器、50 台以上 EC2、100 多个服务部署，全量链路约 170 GB、单节点承载、约 1.2 万美元/年——这套数字对同规模团队很有参考意义。

一句话概括：Uken 省下的 87% 里，一半是换引擎，另一半是终于敢删数据。
