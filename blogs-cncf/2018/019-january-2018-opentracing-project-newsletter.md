# 2018 年 1 月：OpenTracing 项目简报

> 原文标题：January 2018: OpenTracing project newsletter
> 原文链接：https://www.cncf.io/blog/2018/02/16/january-2018-opentracing-project-newsletter/
> 发布日期：2018-02-16
> 原文作者：Kristen Evans（CNCF）

---

## 核心要点

- 这是 OpenTracing 的第一期月度简报：项目成员在 2018 年立下的新年目标是定期、持续地对外通报进展。
- DataDog、New Relic、Instana、Skywalking 四家厂商各派一人加入 OpenTracing Specification Council（OTSC），意味着规范制定的参与面扩大到商业 APM 厂商。
- Java API v0.31 发布：把 `BaseSpan` 与 `ActiveSpan` 合并成单一 `Span`，用 `Scope` 取代 `ActiveSpan`/`Continuation`，用 `ScopeManager` 取代 `ActiveSpanSource`，`startManual()` 弃用并统一到 `start()`。
- 版本号只从 v0.30 到 v0.31，但按 pre-1.0 的 semver 传统，这是一次破坏性重构，背后是数月的跨组织协作与测试。
- 为解决 v0.30 与 v0.31 的上下文传播（context propagation）并存问题，官方另建了向后兼容层 `opentracing-java-v030`；生态侧 Spring Messaging 埋点落地、Spring Cloud Sleuth 宣布支持 OpenTracing，Typeform 工程师 José Carlos Chávez 用 PHP 实现了 Zipkin tracer。
- 西雅图分布式追踪工作坊的关键议题是 W3C Trace-Context 规范接近共识、Correlation Context 的安全隐患，以及「100% 追踪」与服务网格集成的兴趣。

## 导读

这是一期项目简报，回答的问题是「OpenTracing 在 2018 年 1 月这个时间点上，把力气花在了哪里」。答案有三条主线：治理上向商业 APM 厂商开放规范委员会；API 上完成一次以「统一类型」为目标的破坏性收敛；生态上把重心从「再多一种语言」转向「Spring 生态 + 跨语言一致性」。其中 v0.31 的改动清单值得逐条读——它记录的正是分布式追踪 API 设计里最纠缠的部分：当前 span 的归属（Scope）、跨线程传递（Continuation 被移除）以及手动创建 span 的入口如何收敛。读完你能理解为什么这个版本「听起来只是小版本」却需要数月协作，也能看到 W3C Trace-Context 与 Correlation Context 之间那条至今仍在的安全边界。

---

OpenTracing 的成员们在 2018 年立下了一个新年目标：定期、持续地通报项目的进展。为此，这是未来许多篇中的第一篇。往下读，了解 2018 年 1 月里 OpenTracing 及其周边发生了什么。

#### OpenTracing 项目更新

***DataDog、New Relic、Instana 与 Skywalking 加入 OpenTracing Specification Council***

以下个人与项目最近加入了 OTSC：

- [Emanuele Palazzetti](https://github.com/palazzem)，DataDog
- [Erika Arnold](https://github.com/erabug)，New Relic
- [Fabian Lange](https://github.com/CodingFabian)，Instana
- [Wu Sheng](https://github.com/wu-sheng)，Skywalking

想更多了解 OTSC 及其职责，请看[项目组织文档](https://github.com/opentracing/specification/blob/master/project_organization.md)。

***文档与语言 maintainer 两个项目启动***

[Ted Young](https://github.com/tedsuo) 在 OpenTracing 里启动了两个工作组：

- 文档工作组正在把现有的知识库系统化，形成完整的文档，以便通过 OpenTracing 网站轻松访问。[现在就来帮忙](https://github.com/opentracing/specification/pull/100#issuecomment-361796945)！
- 跨语言工作组负责管理 OpenTracing 的 API 与生态。目标是为每种语言配备两名贡献者。[加入进来](https://github.com/opentracing/specification/pull/99#issuecomment-361797910)！

#### Core API 与 OpenTracing 官方贡献

***Java v0.31 发布***

最新版本的 [Java API](https://github.com/opentracing/opentracing-java) 已发布。该版本替换掉了 v0.30 中引入的实验性上下文传播（context propagation）。

虽然 v0.31 相对 v0.30 听上去只是个小改动，但按 pre-1.0 的 semver 传统，这个版本里有重大且影响深远的改进，它涉及数月的跨组织协作与测试。

*变更清单*

- `BaseSpan` 与 `ActiveSpan` 简化为单一的 `Span` 类。
- `Scope` 取代 `ActiveSpan`，同时移除了 `Continuation`。
- `ScopeManager` 取代 `ActiveSpanSource`。
- `Tracer.activeSpan()` 返回 `Tracer.scopeManager().active().span()` 的当前值，作为一个便捷方法。
- `startManual()` 弃用，改用 `start()`。
- 移除了 `log.(Object)` 系列方法。
- 新建了 examples 目录。

为了让 v0.30 与 v0.31 的上下文传播能够共存，官方另建了一个向后兼容层。[了解更多](https://github.com/opentracing/opentracing-java-v030)。

> 💡 **译注**：为什么删掉 `Continuation` 是这里最重的改动？在 v0.30 里，`ActiveSpan` 是「当前活跃的 span」，而 `Continuation` 是把它捕获下来、以便在另一个线程或稍后时刻恢复的对象——本质是一个需要手动管理的线程局部状态句柄。问题在于：一旦把「当前 span」做成可捕获、可传出的对象，就得回答一串无法统一回答的问题——谁负责关闭它、嵌套之后恢复成哪个、异步回调里泄漏了谁负责回收。v0.31 的做法是把这套语义收进 `Scope`：span 只管自己是 span，`Scope` 表达「在某段代码的执行期内它是当前 span」，由 try-with-resources 之类的作用域机制自动关闭。代价是调用方必须把代码结构写成有明确边界的块状（这对 Java 很自然，对其他语言未必），收益是「当前 span」不再是一个可能泄漏的全局状态。

***Java Spring messaging***

作为 OpenTracing 对 Spring 支持不断增强的一部分，[Spring Messaging](https://github.com/opentracing-contrib/java-spring-messaging) 的埋点现已加入。也请看看主要的 [Spring Cloud OpenTracing](https://github.com/opentracing-contrib/java-spring-cloud) 项目。

#### 社区贡献

***Spring Cloud Sleuth 宣布支持 OpenTracing***

Spring Cloud 为最常见的分布式系统模式提供简单易用的编程模型，帮助开发者构建有韧性、可靠且协同的应用。Spring Cloud 构建在 Spring Boot 之上，使开发者容易上手并快速产出。Sleuth 是 Spring Cloud 的分布式追踪系统，他们[宣布支持 OpenTracing](https://github.com/spring-cloud/spring-cloud-sleuth/commit/22d91bac247e8273fa93ffe05f50179182425f72)。

***PHP 版 OpenTracing tracer 的 Zipkin 实现***

这个库由 Typeform 工程师 [José Carlos Chávez](https://github.com/jcchavezs) 构建，让 [PHP 的 OpenTracing API 使用者可以把 Zipkin 用作追踪后端](https://github.com/jcchavezs/zipkin-php-opentracing/)。

#### 来自社区的内容

***Flask 中的 OpenTracing 教程***

“你可能注意到，OpenTracing 和 Jaeger 的标语里都提到了「分布式」。除了提供厂商中立的埋点 API，OpenTracing 还提供了在微服务之间传播 trace context 的标准方式。如果你的应用由多个微服务组成，这对排查问题至关重要。我喜欢把它想成分布式的回溯栈（distributed backtraces）……”

作者：Derek Haynes，[Scout App](https://scoutapp.com/)

[***我的消息去哪了？用 OpenTracing 追踪分布式系统***](https://www.youtube.com/watch?v=hqV4P6Ej7DM)

“这个演讲将展示如何用 OpenTracing 为你的 Java 应用做埋点，追踪消息从 Web 与移动客户端到你的服务、再回到数据系统的全过程，并使用几个兼容 OpenTracing 的工具（Uber 的 Jaeger 与 Zipkin）逐笔事务地可视化消息流。”

作者：Jorge E. Q. Otoya

#### 分布式追踪工作坊更新

追踪社区领袖上周在西雅图组织了一场分布式追踪工作坊。以下是一位与会者 [Ted Young](https://github.com/tedsuo) 的简要回顾。

- [Trace-Context 规范](https://github.com/w3c/distributed-tracing)稳步走向共识，但工作仍在继续。
- 讨论了围绕 Correlation Context 的安全问题。除非头部内容被加密，否则它们有可能被泄露给第三方。
- 对 100% 追踪（100% Tracing）、服务网格集成、通用数据格式的兴趣很大。
- [Wu Sheng](https://twitter.com/wusheng1108) 介绍了 [SkyWalking](https://github.com/apache/skywalking/)，它刚被 Apache 接纳。
- OpenTracing 与 OpenCensus 各自做了项目更新。

#### 参与方式

***社区协作撰写 CFP***

1 月，来自 ScoutApp、LightStep、Scytale、DataDog 和 Prometheus 等公司的 OpenTracing 贡献者、用户与爱好者一起协作准备了会议征稿（CFP）。与 OpenTracing 相关的演讲已投往 KubeCon + CloudNativeCon Europe、Monitorama、Velocity 和 DockerCon。

如果你对我们该参加哪些会议有建议，或希望一起写 CFP，请发信到 [hello@opentracing.io](mailto:hello@opentracing.io)。

***OpenTracing 在 Testing in Production Meetup***

Priyanka Sharma 将于 2018 年 2 月 20 日在旧金山 Heavybit 的 [Testing in Production](https://www.meetup.com/Test-in-Production/events/246849227/) meetup 上，讲「在生产中测试与调试：用分布式追踪」。如果你在附近，欢迎过来。

***分享你的经验与反馈***

我们很想合作撰写任何展示 OpenTracing 在生产环境使用的案例研究。如果你有兴趣，请发信到 [hello@opentracing.io](mailto:hello@opentracing.io)！

想在简报里分享 OpenTracing 相关的更新？写信到 [hello@opentracing.io](mailto:hello@opentracing.io)。另外，这是我们的第一篇，很想听反馈，别犹豫，随时联系我们。

## 总结

- 这一期最实质的内容是 Java API 的收敛：把 span 类型合并、把「当前 span」的归属收进 `Scope`、把创建入口统一到 `start()`，方向是减少概念而不是增加功能。
- pre-1.0 semver 的读法要改：版本号小不代表改动小，v0.30 → v0.31 是破坏性重构，需要专门的兼容层 `opentracing-java-v030` 才能让两代上下文传播共存。
- 治理层面的信号比代码更重要：DataDog、New Relic、Instana、Skywalking 进入 OTSC，意味着规范不再只由 tracing 厂商推动，而是在向 APM 厂商的共同语言靠拢。
- 安全边界在那时就已点明：Correlation Context 的头部若不加密，就有泄露给第三方的风险——这条至今仍是 baggage 与上下文传播的固有代价。
- 生态策略正在从「覆盖更多语言」转向「进入主流框架」：Spring Messaging 埋点与 Sleuth 的支持，比再多一个独立 SDK 更能决定采用率。
