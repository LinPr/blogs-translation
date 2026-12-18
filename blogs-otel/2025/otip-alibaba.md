# OTel 实践：阿里巴巴的 OpenTelemetry 之旅

> 原文标题：OTel in Practice: Alibaba's OpenTelemetry Journey
> 原文链接：<https://opentelemetry.io/blog/2025/otip-alibaba/>
> 发布日期：文中未注明

---

## 核心要点

- 阿里巴巴工程师分享了其在生产环境中大规模采用 OpenTelemetry 的实践经验
- 阿里巴巴最初使用基于 Pinpoint 的自研方案，但在框架支持和异步上下文传播方面遇到瓶颈，因此决定迁移到 OpenTelemetry 以利用其强大的生态系统和行业标准地位
- OpenTelemetry 现已在阿里巴巴广泛使用，为云服务和现代应用提供端到端可观测性，团队持续将增强功能回馈给上游项目

## 导读

在最新一期的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 中，工程师 [Huxing Zhang](https://github.com/ralf0131) 和 [Steve Rao](https://github.com/steverao) 分享了阿里巴巴在其服务中采用 OpenTelemetry 的历程。

---

在最新一期的
[OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 中，工程师
[Huxing Zhang](https://github.com/ralf0131) 和
[Steve Rao](https://github.com/steverao) 分享了阿里巴巴在其服务中采用
OpenTelemetry 的历程。

讨论的话题范围很广，从 Java agent 到 Go 编译期插桩，当然还有生成式 AI（Gen-AI）可观测性！

以 Java 为重点，阿里巴巴最初使用基于 Pinpoint 的自研方案，但在框架支持和异步上下文传播（Context Propagation）方面遇到了限制。于是他们决定迁移到 OpenTelemetry，以利用其强大的生态系统和作为行业标准的地位。

> 💡 **译注**：异步上下文传播会成为迁移的硬理由，是因为自研方案通常只在同步调用链上传递 traceId——请求一旦进入线程池、`CompletableFuture` 或消息队列，上下文就断了，一条 trace 会在异步边界处被切成互不相连的几段，链路图看起来「中间少了一截」。OTel 把这件事标准化为 Context + Propagator 一整套机制（含跨进程的 W3C `traceparent`），任何遵循规范的库都能自动续接——而这恰恰是自研 agent 每接一个新框架就得重写一遍的部分。

他们向我们介绍了迁移过程：最初如何 fork OTel Java agent，以便快速添加所需的自定义功能，例如 profiling 能力以及对中国流行框架的支持；以及他们现在如何转向一种更易于维护的模式——直接依赖官方/上游 agent，并将其与自定义扩展打包在一起。

他们分享的另一项关键创新是 Go 编译期插桩（compile-time instrumentation）方案，它能为 Go 应用提供自动插桩，而无需修改任何代码。该项目已捐赠给 OTel 社区，现在是一个
[由阿里巴巴、Datadog 和 Quesma 协作推进的项目](https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/)。

OpenTelemetry 如今在阿里巴巴得到广泛应用，为云服务和现代应用提供端到端可观测性，团队也持续致力于将增强功能回馈给上游项目。

感谢 Huxing 和 Steve 的参与。可以在下方观看录像回放！

<div class="td-max-width-on-larger-screens">
<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/fgbB0HhVBq8?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>

</div>

---

## 总结

**关键结论**

- 阿里巴巴工程师分享了其在生产环境中大规模采用 OpenTelemetry 的实践经验
- 阿里巴巴最初使用基于 Pinpoint 的自研方案，但在框架支持和异步上下文传播方面遇到瓶颈，因此决定迁移到 OpenTelemetry 以利用其强大的生态系统和行业标准地位
- OpenTelemetry 现已在阿里巴巴广泛使用，为云服务和现代应用提供端到端可观测性，团队持续将增强功能回馈给上游项目

*（本段由正文结构与核心要点自动整理。）*
