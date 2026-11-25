# 认识 Grafana Labs 团队：Cortex 贡献者、开发者 Annanay Agarwal

> 原文标题：Meet the Grafana Labs Team: Annanay Agarwal, a developer who contributes to Cortex
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-annanay-agarwal-a-developer-who-contributes-to-cortex/
> 发布日期：2020-07-11

---

## 核心要点

- 这是 Grafana Labs「周五团队介绍」系列的一篇，主角是驻印度班加罗尔（GMT+5:30）的开发者 Annanay Agarwal，主要工作是 Cortex 项目，同时兼顾公司内部的 tracing 基础设施。
- 他的开源履历完整：Google Summer of Code 期间在 LLVM Compiler Infrastructure 下用 Polyhedral 编译优化提升 TensorFlow kernel 性能，毕业后转向可观测性领域，参与过 JaegerTracing 与 OpenTelemetry。
- 他目前维护的是 Cortex 及围绕它的运维生态，并明确表示「希望有一天能贡献 Loki」——这句话侧面说明 2020 年年中两个项目的人员分工仍是分开的。
- 全文没有任何版本号、发布信息或产品路线图，属于纯人物问答，想了解 Cortex 架构的读者在这里拿不到技术细节。

## 导读

这篇是 Grafana Labs 团队介绍系列中的人物问答，回答的是「一个长期在编译器与 tracing 领域工作的工程师，是怎么落到 Prometheus 长期存储这件事上的」。结论写在履历里：从 LLVM 的 TensorFlow kernel 优化，到 Jaeger、OpenTelemetry，再到 Cortex 与其运维工具链——路径是沿着「指标与追踪的数据管道」一路走过来的。读完你能拿到的是一份可观测性项目群的贡献者地图：LLVM、Jaeger、OpenTelemetry、Cortex、Loki 在他身上被串成一条线，也能看出 2020 年 Grafana Labs 内部在这几个项目上的人力分配。至于 Cortex 具体怎么用、有什么新特性，这篇一个字都没有。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打造你在用的这些东西的团队成员。来看看最新一期周五团队介绍。

## 认识 Annanay！

**姓名：** Annanay Agarwal

**目前所在地 / 时区：**

班加罗尔，印度南部的一座城市。（GMT +5:30）

**你在 Grafana Labs 做什么？**

在会议之间来回穿梭，同时推进 [Cortex](https://github.com/cortexproject/cortex) 项目。我也帮忙管理公司内部的 tracing 基础设施。

**你为哪些开源项目做贡献？**

我的开源之旅始于 [LLVM Compiler Infrastructure](https://llvm.org/) 下的一个 Google Summer of Code 项目。我在那里做的是用 Polyhedral compilation（多面体编译）改进 TensorFlow kernel 的性能。毕业之后，我对可观测性这个领域产生了兴趣，并为 [JaegerTracing](https://www.jaegertracing.io/) 和 [OpenTelemetry](https://opentelemetry.io/) 项目做过贡献；现在则在折腾 Cortex 以及围绕它运维的那一圈项目。很幸运能和参与这个项目的一批出色工程师共事！

我希望有一天能为 [Loki](https://github.com/grafana/loki) 做贡献，因为我真的很喜欢这个项目。:)

> 💡 **译注**：这段履历的顺序值得留意——LLVM / Polyhedral compilation 是「怎么让生成的代码跑得更快」，Jaeger / OpenTelemetry 是「怎么描述一次请求经过了多少组件」，Cortex 是「怎么把 Prometheus 的指标长期存下来并且仍然可查」。三者表面不相干，底层却是同一件事：数据量大、维度多、还要能按任意标签组合快速检索。这也解释了为什么 2020 年前后的可观测性项目特别偏爱有编译器和存储背景的工程师——瓶颈往往不在采集端，而在索引与压缩。另外，他提到「希望有天能贡献 Loki」而非「正在做 Loki」，也说明当时 Cortex 与 Loki 在团队内部是两条相对独立的人力线。

**你的 GitHub 和 Twitter 账号是？**

GitHub 上是 [annanay25](https://github.com/annanay25)，Twitter 上是 [@mrannanay](https://twitter.com/mrannanay)。

**空闲时间你喜欢做什么？**

读书、听音乐、刷 Netflix。我也喜欢踢足球和打羽毛球！多亏了冠状病毒封城，我现在还在学做饭。

**你希望拥有（或者已经拥有）什么超能力？**

能飞。我一直对飞机着迷，希望有一天能自己驾驶一架！

**你最近一口气刷完的是什么？**

*Brooklyn Nine-Nine*。[大喊 "Nine-nine!"]

**你喜欢在安静中写代码，还是戴耳机听音乐 / 环境音，还是周围有人说话？**

我大多数时候在安静中写代码，但有时会听流行音乐。我真的很喜欢音乐，它能让我心情变好。

**最喜欢的冰淇淋口味？**

Chocolate 和 Cookie 'n' Cream 并列第一。

## 总结

- **这是一篇人物问答，不是技术文档**：全篇没有版本号、没有架构说明、没有发布时间线，唯一可提取的技术信息是他在 Cortex 与内部 tracing 基础设施上的分工。
- **履历比问答本身有信息量**：LLVM → Jaeger → OpenTelemetry → Cortex 的路径，反映的是 2020 年前后可观测性工程师的典型来源——从「让代码变快」转向「让系统可被观测」。
- **别把它当作 Cortex 团队的全貌**：文中只提到他一个人负责 Cortex 相关开发并兼顾内部 tracing，想看 Cortex 的维护者构成、发布节奏，应去看 Cortex 的 release notes 与社区会议记录。
- **「希望有一天能贡献 Loki」是有用的时间坐标**：这句话出现在 2020 年 7 月，说明当时 Loki 与 Cortex 在 Grafana Labs 内部仍是由不同人员推进的两个项目。
- 一句话：这是一份 2020 年可观测性开源生态贡献者路径的简短样本。
