# 认识 Grafana Labs 团队：Joe Elliott

> 原文标题：Meet the Grafana Labs Team: Joe Elliott
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-joe-elliott/
> 发布日期：2020-01-25

---

## 核心要点

- Joe Elliott 是 Grafana Labs 的资深软件工程师（Senior Software Engineer），负责后端，具体是管理公司的 Jaeger trace 基础设施，并与各个开源 tracing 社区协作。
- 他贡献的开源项目包括 OpenTelemetry（Collector）、Loki，以及 Kubernetes 生态的 `kubernetes-diff-logger` 和 .NET Core on Linux/Kubernetes 调试技巧。
- 他在 GitHub 上是 `joe-elliott`，Twitter 是 `@actually_chores`，自认「不算爱发推的人」。
- 工作习惯上他不挑环境：有 3 个兄弟、从小住小房子，任何噪音下都能进入专注状态；进入心流的方式是「先开始打字」，写完再回来改。

## 导读

这是 Grafana Labs 周五团队介绍系列的一篇，回答的是「这家公司里做你正在用的东西的人是谁」。内容是一份简短的问答式人物档案：Joe Elliott 在做 trace 基础设施与开源 tracing 生态，业余生活以读书、带孩子为主，对电子产品没有兴趣。读完你能知道他在 2020 年初负责什么、在哪些仓库里出现，以及一个后端工程师对「专注」这件事的朴素看法——信息量不大，但能对上 GitHub handle。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在做你所用东西的团队成员。以下是本周五团队档案的最新一期。

## 认识 Joe！

**姓名：** Joe Elliott

**当前位置/时区：** 美国肯塔基州路易斯维尔（Louisville, Kentucky），美国东部时间。

**你在 Grafana Labs 做什么？** 后端工程师。管理我们的 Jaeger trace 基础设施，并与各个开源 tracing 社区协作。

**你为哪些开源项目做贡献？** [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-collector)、[Loki](https://github.com/grafana/loki/)，以及 Kubernetes——[kubernetes-diff-logger](https://github.com/grafana/kubernetes-diff-logger) 和[在 Linux/Kubernetes 上调试 .NET Core 的技巧](https://github.com/joe-elliott/netcore-kubernetes-profiling)。

> 💡 **译注**：这份档案的时间点是 2020 年 1 月，所以 OpenTelemetry 的链接指向 `opentelemetry-collector` 仓库——那时 Collector 还没拆成 `opentelemetry-collector-contrib` 与核心仓库两个，trace 也还是 OTel 唯一进入稳定阶段的 signal。把他同时挂在 Jaeger（Grafana Labs 当时提供的托管 trace 后端）和 OpenTelemetry（采集侧标准）上，正好说明 2020 年前后可观测性厂商的典型位置：协议与 SDK 交给社区，后端与查询体验自己做。

**你的 GitHub 和 Twitter 账号是什么？** GitHub 是 [joe-elliott](https://github.com/joe-elliott)，Twitter 是 [@actually\_chores](https://twitter.com/actually_chores)，不过我其实不怎么发推。

**空闲时间你喜欢做什么？** 读书。带孩子。假装自己还有时间打电子游戏。

**你最喜欢的新玩意儿或科技产品是什么？** 嗯……我不是个玩 gadget 的人。我更喜欢简单。我能容忍一部现代手机，唯一的原因是它让我随身带着一台计算机。

**你喜欢在安静中写代码、戴耳机听音乐或环境音，还是周围有人在说话？** 都可以。我有 3 个兄弟，从小住在小房子里，任何程度的噪音/干扰下我都能专注。

**写代码时你怎么进入「心流」？** 直接开始打字。写作也一样。得让它先流出来。不过一定要回来改！

---

## 总结

- **这是一份人物档案，不是技术文**：里面没有架构、没有数据流，价值在于把名字对上 GitHub handle，方便日后在 OTel/Loki 的 PR 与 issue 里认人。
- **岗位描述点出了 2020 年的分工**：Jaeger 基础设施 + 开源 tracing 社区，对应的是「后端自建、采集侧用社区标准」这一当时的常见组合。
- **两个仓库值得留意**：`kubernetes-diff-logger` 解决的是 K8s 对象变更审计，`netcore-kubernetes-profiling` 是 .NET Core 在容器里做性能剖析的实操笔记，都属于「排障时才会想起、但很难自己从零写」的工具。
- **别把问答里的自述当技术结论**：关于噪音、心流的回答是个人偏好，没有普适性；这类文章的正确读法是当索引，不当方法论。
- 一句话：一篇轻量的人物介绍，读完记住 handle 就够了。
