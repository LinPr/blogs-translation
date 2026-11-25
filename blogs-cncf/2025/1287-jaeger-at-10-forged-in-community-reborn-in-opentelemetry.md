# Jaeger 十周年：在社区中锻造，在 OpenTelemetry 中重生

> 原文标题：Jaeger at 10: Forged in Community, Reborn in OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2025/09/01/jaeger-at-10-forged-in-community-reborn-in-opentelemetry/
> 发布日期：2025-09-01

---

## 核心要点

- Jaeger 迎来十周年，v2 已基于 OpenTelemetry Collector 完成重新架构：多个二进制合并为一个，原生理解 OTLP，端到端不再需要翻译层。
- 分布式追踪最难的部分从来不是后端而是插桩，OpenTelemetry 用单一厂商中立标准统一了手动与自动插桩，这是 Jaeger 全面押注 OTel 的根本原因。
- 社区规模从五年前的 302 家公司贡献 4.3K commits 增长到 **1,359 位贡献者、597 家公司**，主仓库超过 **6.5K commits、5.1K PRs**。
- Jaeger v1 将不再维护：2025 年 12 月发布最后一个 v1 版本，2026 年 1 月正式弃用。
- 存储后端保持可选性：Cassandra、Elasticsearch 继续支持，ClickHouse 即将成为官方存储后端。
- LFX Mentorship 与 Google Summer of Code 是 v2 的主要人力来源，Kafka 架构、SPM、Kubernetes Operator、Helm Chart、UI 升级均由学员主导。

## 导读

这是一篇项目里程碑式的回顾文章，但它真正的信息量不在「十年」这件事上，而在于解释了一个架构决策的来龙去脉：为什么一个成熟的追踪后端愿意放弃自研客户端、把整个数据处理层换成 OpenTelemetry Collector。文章的价值在于它把「最难的是插桩而非后端」这个判断讲清楚了，并给出了 v2 重写带来的具体收益，以及一份明确的 v1 弃用时间表。如果你还在跑 Jaeger v1，这篇里的日期就是你的迁移 deadline。

---

在软件世界这个快节奏的领域里，能走到十年，本身就是对一个项目的韧性、实用性和社区力量的证明。五年前，我们庆祝过 [Jaeger 的五周年](https://medium.com/jaegertracing/jaeger-turns-five-a-tribute-to-project-contributors-8f2f4c15405)，惊叹于它从一个初生的想法成长为可观测性栈里的关键组件。今天，当我们迎来十周年，我们庆祝的不只是长寿，而是一次深刻的演化。Jaeger 已经重生，拥抱一个建立在协作、标准化以及 OpenTelemetry 巨大势能之上的未来。

### 追踪最难的部分

多年来，采用分布式追踪最大的障碍从来不是后端，而是插桩（instrumentation）。从应用里把遥测数据取出来，是一个复杂、往往私有、且费时费力的过程。每套追踪系统都有自己的 SDK、自己的 agent、自己的做事方式。这种碎片化造成了厂商锁定和陡峭的学习曲线，阻碍了广泛采纳。

这正是 OpenTelemetry 改变一切的地方。它不只是提供了又一套 SDK，它推进了整个插桩实践。通过提供一个单一的、厂商中立的标准，OpenTelemetry 统一了手动插桩（SDK）和自动插桩（agent）。这解决了追踪难题中最难的那一块。它为遥测创造了统一的语言和一致的方法论，让开发者只插桩一次——在自动插桩的情况下甚至不用动手——就能把数据发往任何兼容的后端。

对 Jaeger 项目而言，OpenTelemetry 的崛起是一个分水岭。它带来了一个机会：卸掉维护自家客户端的负担，专注于自己最擅长的事——提供一个强大、可扩展、直观的追踪产品。于是我们做出了全面押注 OpenTelemetry 的决定，这一举措定义了 Jaeger 近期的演化，也巩固了它在现代可观测性格局中的位置。

### 走向 v2 的旅程

走向 Jaeger v2、全面拥抱 OpenTelemetry 的旅程是一项巨大的工程。这次战略转向的成果，是对 Jaeger 后端的一次根本性重构。Jaeger v2 构建在 OpenTelemetry Collector 之上，利用其灵活、可扩展的管线来处理和路由遥测数据。

这套新架构带来了一系列好处：

- **统一且简化：** Jaeger v1 的多个二进制被一个精简的单一二进制取代。这简化了部署，并提供了一致的配置体验。
- **原生支持 OpenTelemetry：** Jaeger v2 端到端原生理解 OpenTelemetry Protocol（OTLP），消除了对翻译层的需求，也提升了性能。
- **前所未有的灵活性：** 借助 OpenTelemetry Collector，Jaeger 继承了其丰富的 receiver、processor、exporter 生态。这支持从 tail-based sampling 到 PII 过滤的高级数据处理，并能与其他可观测性工具无缝集成。
- **面向未来：** 与 OpenTelemetry 的紧密对齐确保 Jaeger 会持续跟随行业标准演进，受益于整个可观测性社区的集体创新。

下图是 v2 之后的数据路径：

{{< figure src="/images/posts/cncf/1287-jaeger-at-10-forged-in-community-reborn-in-opentelemetry/01-jaeger-v2-pipeline.svg"
    caption="jaeger-v2 单一二进制内部就是一条 OTel Collector 管线：OTLP 进来直接由 receiver 接收，processor 处理后再由 exporter 写进存储，查询层通过 TraceQL 读回来。" >}}

> 💡 **译注**：把后端建立在 Collector 之上并不是「复用代码」这么简单，它改变的是扩展方式。Jaeger v1 里想加一个采样策略或脱敏规则，得改 Jaeger 自己的 processing 代码；v2 里这些是 Collector 的 processor，社区里已经有几十个现成实现，配置一段 YAML 即可。代价是 Jaeger 从此与 Collector 的发布节奏、配置模型绑定——所以这不是纯粹的技术优化，而是一次「把控制权交出去换取生态」的取舍。

### 为未来供能：导师计划管线

这次转型之所以可能，靠的是项目维护者的投入和围绕它的活跃社区。我们要特别衷心感谢 **LFX Mentorship 计划**和 **Google Summer of Code** 的参与者。这些计划已经成为人才与创新的关键管线，直接为 Jaeger 的演化供能。

重大的、可触达的进展正是由[这些学员](https://www.jaegertracing.io/mentorship/)推动的。我们看到 [Harshvir Potpose](https://github.com/akagami-harsh)、[James Ryans](https://github.com/james-ryans) 和 [Pushkar Mishra](https://github.com/Pushkarm029) 在 Jaeger v2 上做出了基础性工作。Jaeger v2 的 Kubernetes Operator 与 Helm Chart 由 [Ankit Kurmi](https://github.com/Ankit152) 和 [Mehul Gautam](https://github.com/hellspawn679) 推进。Kafka 架构和 Service Performance Monitoring 这类关键架构组件由 [Harshith Mente](https://github.com/joeyyy09) 和 [Raghuram Kannan](https://github.com/FlamingSaint) 攻克。UI 经历了大幅升级：[Ansh Goyal](https://github.com/anshgoyalevil) 和 [Vishvamsinh Vaghela](https://github.com/vishvamsinh28) 把它更新到了最新的 React.js，[Prathamesh Mutkure](https://github.com/prathamesh-mutkure) 统一了图视图，[Hariom Gupta](https://github.com/hari45678) 升级了图表。我们还扩展了后端支持：[Yashwanth Reddy](https://github.com/pmuls99) 构建了 Elasticsearch 8 支持，[Minh Nguyen](https://github.com/pipiland2612) 在做原生 SPM 支持。这只是所有学员所做出色工作中的一小部分，他们还包括 [Chahat Sagar](https://github.com/chahatsagarmain)、[Manik Mehta](https://github.com/Manik2708)、[Saransh Shankar](https://github.com/Wise-Wizard)、[Afzal Ansari](https://github.com/afzal442)、[GLVS Kiriti](https://github.com/GLVSKiriti) 和 [Ha Anh Vu](https://github.com/haanhvu)。

他们带来的新鲜视角、勤奋工作和代码贡献不只是「有帮助」，而是起到了关键作用。我们为他们取得的成就深感自豪，也很期待看到他们成长为常规贡献者乃至项目未来的维护者。

### 追踪生态的成熟

转向 OpenTelemetry 和 Jaeger v2 的发布，标志着 Jaeger 项目的一次重要成熟。重心已经从「构建一个自成一体的系统」转向「在更大的协作生态中成为一个核心组件」。

这种统一延伸到整条追踪管线。当 OpenTelemetry 负责插桩、OpenTelemetry Collector 提供标准化的数据处理层之后，Jaeger 终于可以专注于自己的核心使命：为追踪数据提供一个健壮、可扩展、可插拔的存储与查询引擎。对 Cassandra 和 Elasticsearch 等主流后端的持续支持，以及即将把 ClickHouse 作为官方存储后端纳入，都印证了这份对灵活性与选择自由的坚持。

### 对社区的致意

当我们回顾 Jaeger 的十年，有一件事始终不变：那个构建、维护并支持着这个项目的非凡社区。从 Uber 的早期日子，到在 CNCF 中毕业，再到世界各地个人与组织数不清的贡献，Jaeger 是开源协作力量的一个证明。

这种协作的规模令人震惊。五年前，项目令人印象深刻的势头已经很明显了：**302 家公司**贡献了 **4.3K 次代码提交**和 **3.2K 个 pull request**。这份势头不但延续了下来，还加速了。今天，社区已经增长到来自 **597 家公司**的 **1,359 位贡献者**。Jaeger 核心仓库的提交数已超过 **6.5K**，pull request 超过 **5.1K**。这种惊人的增长——从初创公司到科技巨头，形形色色的组织都在为 Jaeger 的未来投入——直接反映了项目的重要性，以及社区毫不动摇的投入。

Jaeger 的未来在于继续这个平台的演化。我们不再维护 Jaeger v1：在 2025 年 12 月发布最后一个 v1 版本之后，它将于 2026 年 1 月被彻底弃用。路线图的其他部分包括支持更多后端，而最重要的是，为新用户创造更简便的方式来演示项目并快速获得价值。通过降低入门门槛，我们可以把追踪的强大能力带给更广泛的受众。敬过去十年，也敬一个比以往更开放、更统一、更易触达的未来。

---

## 总结

- **插桩才是分布式追踪的真正门槛。** Jaeger 放弃自研客户端、全面转向 OTel，本质是承认「让用户发出数据」这件事需要一个跨厂商的标准来解决，单个项目做不到。
- **v2 是一次架构收权与放权的交换。** 单一二进制、OTLP 直通换来了部署简化和性能提升；代价是数据处理层不再由 Jaeger 自己掌控，而要跟随 Collector 的生态与发版节奏。
- **社区数字的增长比技术演进更值得关注。** 从 302 家公司到 597 家、贡献者从数百到 1,359，这个曲线说明 OTel 标准化没有削弱追踪后端项目，反而扩大了参与面。
- **v1 的 deadline 是明确的。** 2025 年 12 月最后一个 v1 版本，2026 年 1 月彻底弃用——还在跑 v1 的团队需要按这个时间表规划迁移，重点检查 Collector 配置能否覆盖原有的采样与处理逻辑。
- **存储层的可插拔是保留下来的核心资产。** Cassandra、Elasticsearch 继续支持、ClickHouse 即将官方化，意味着 Jaeger 在「后端选型」上仍是开放的，这正是它与 OTel 分工之后的定位。
- 一句话：Jaeger 的十年讲的不是长寿，而是一个项目如何主动放弃自己不再具备优势的那一层，去换取整个生态的势能。
