# Fluentd 新版入门视频发布

> 原文标题：Announcing a new getting started with Fluentd video
> 原文链接：https://www.cncf.io/blog/2021/02/09/announcing-a-new-getting-started-with-fluentd-video/
> 发布日期：2021-02-09
> 原文作者：Fluentd Project

---

## 核心要点

- Fluentd 项目发布了一支由 Nana Janashia 出镜的新手入门视频，覆盖日志采集的挑战、典型用例以及 Fluentd 的工作方式。
- 立项依据是 CNCF 2020 年度报告的数据：约 **95%** 的 CNCF 调研受访者在使用日志工具，日志与可观测性仍是组织的核心需求。
- Fluentd 已是 CNCF **毕业**项目，诞生近 10 年，定位是「可扩展、轻量、可插拔、厂商中立」的日志采集与发送方案。
- 已经被 Google、Microsoft、AWS、Oracle Cloud Infrastructure 等厂商的托管服务采用，但同样适合自建数据中心与公有/私有云。
- 视频覆盖的三类起步用例是合规与审计、安全日志、应用调试；并浅层介绍了错误处理、可靠缓冲（reliability buffering）与高级日志路由等企业级能力。

## 导读

这是一则发布公告，不是教程，它回答的问题是「想学 Fluentd 该从哪儿开始」——答案是这支 2021 年初的新视频，而不是散落在各处的文档页。公告本身的价值主要在三个信息：CNCF 2020 年报里 95% 的受访者都在用日志工具这个需求侧数字、Fluentd 的四个定位关键词（可扩展 / 轻量 / 可插拔 / 厂商中立），以及视频会讲到的三类起步场景。读完之后你知道要不要花时间看视频、以及看完之后接着该读哪份培训课程或去哪个社区提问。

---

我们很高兴地宣布，[Nana Janashia](https://www.youtube.com/channel/UCdngmbVKX1Tgre699-XLlUA) 为 Fluentd 拍摄了一支新的入门视频，很好地概述了日志采集面临的挑战、典型用例以及 Fluentd 的工作原理。现在就去看吧！

可观测性与日志采集持续成为组织的主要需求：CNCF 的[调研](https://www.cncf.io/wp-content/uploads/2021/01/CNCF-Annual-Report-2020.pdf)受访者中，几乎有 **95%** 在使用日志工具。用户应对这些日志需求与挑战的方式之一，就是采用 CNCF 毕业项目 [Fluentd](https://www.fluentd.org/)。Fluentd 诞生于近 10 年前，其设计目标是为日志数据的收集与发送提供一种可扩展、轻量、可插拔且厂商中立的方案。

Fluentd 不仅是 [Google](https://cloud.google.com/logging/docs/agent)、[Microsoft](http://github.com/Microsoft/oms-agent-for-linux)、[Amazon Web Services](https://www.fluentd.org/testimonials#amazonwebservices)、[Oracle Cloud Infrastructure](https://docs.oracle.com/en/cloud/paas/management-cloud/logcs/use-fluentd-log-collection.html) 等头部云厂商及其大规模部署中的标配——它同样是你可以在自己的数据中心、公有云和私有云里立刻用起来的好工具。通过这支新视频，你会得到一份关于日志采集与起步用例的很好的入门介绍，包括：

- 合规与审计
- 安全日志
- 应用调试

你还会得到一份对 Fluentd 部分企业级特性与功能的轻量介绍，例如错误处理、可靠缓冲（reliability buffering）与高级日志路由。

> 💡 **译注**：为什么公告要把「可扩展、轻量、可插拔、厂商中立」这四个词连着说？因为日志采集这个位置天生容易变成单点：数据从应用侧产生、到落盘之前必须经过采集器，一旦采集器只支持某一家后端，或者升级它就要重启整条链路，迁移成本就锁死在这里了。Fluentd 的应对方式是把「输入 → 缓冲 → 路由 → 输出」全部做成插件（input/filter/buffer/output plugin），核心只负责调度与背压。这也解释了下文为什么会特意提「可靠缓冲」和「高级日志路由」——它们是插件架构真正拉开差距的地方：后端不可用时数据不能丢，多路目的地时不能靠复制管道硬拼。

**我还想了解更多 Fluentd 的内容！**

如果你有兴趣进一步了解 Fluentd，欢迎加入我们的 [Fluentd Slack 社区](https://slack.fluentd.org)、看看我们的[《Cloud Native Logging with Fluentd》(LFS242)](https://training.linuxfoundation.org/training/cloud-native-logging-with-fluentd-lfs242/) 课程，并报名参加我们即将与 KubeCon Europe 同场举办的 FluentCon 活动。

## 总结

- **这则公告的实际信息量在于需求侧数字**：约 95% 的 CNCF 调研受访者使用日志工具，说明日志采集不是可选项，而是每个云原生部署都要过的一关——这也是 Fluentd 立项近 10 年仍然活跃的原因。
- **视频定位是「入门 + 场景」**：合规审计、安全日志、应用调试三类用例是选型时最常见的入口；错误处理、可靠缓冲、高级路由属于需要动手之后才会真正理解的部分，视频只做浅层介绍。
- **别把公告当技术文档**：文中没有给出配置示例、插件清单或性能数据。要真正上手，路径是视频建立心智模型 → LFS242 课程补体系 → Slack 社区问具体问题。
- **边界**：Fluentd 是 CNCF 毕业项目，但它不是唯一选项；文中提到的厂商采用（Google、Microsoft、AWS、OCI）指的是这些厂商的托管日志服务内置了 Fluentd 兼容的采集能力，不代表你必须自己运维一套。
- **容易踩的坑**：看到「厂商中立」就以为可以直接换后端。中立性来自插件生态，实际迁移成本取决于你用了哪些 filter 和 buffer 配置——这部分通常比 output 插件本身更难搬。
