# 别错过这三场网络研讨会：Grafana Tempo、Grafana Enterprise Traces 与全新的 Sentry 插件

> 原文标题：Don’t miss our webinars on Grafana Tempo, Grafana Enterprise Traces, and the new Sentry plugin
> 原文链接：https://grafana.com/blog/dont-miss-our-webinars-on-grafana-tempo-grafana-enterprise-traces-and-the-new-sentry-plugin/
> 发布日期：2022-01-06

---

## 核心要点

- 2022 年 1 月两场直播：1 月 13 日讲 Sentry 插件做代码可观测性，1 月 27 日讲从 Tempo OSS 到 Grafana Enterprise Traces（GET）的分布式追踪路径，均为太平洋时间 9:30 开播。
- 1 月 13 日这场由 Grafana Labs 产品经理 Jay Goodson 与 Sentry 高级软件工程师 Nisanthan Nanthakumar 主讲，现场演示怎么配 Sentry 数据源插件、怎么搭一块有效的看板。
- 1 月 27 日这场由 Grafana Labs 产品经理 Jen Villa 主讲，先讲 Tempo 的基础——它支持 Jaeger、Zipkin、OpenTelemetry 等开源协议生成的 trace 存储与查询。
- 面向企业的部分讲 GET 的增量能力：访问控制、责任赔偿（indemnification）与支持保障，参会者还能拿到 GET 的试用权限。
- 两场都免费注册，会后录像统一归档在 Grafana 的 videos 页面。

## 导读

这是一则研讨会预告，但内容本身透露了一个有用的判断：2022 年初 Grafana 把「追踪」拆成了两层卖——开源的 Tempo 负责低成本存储与查询，企业版 GET 负责权限、法务与支持这些落地阻力。而 Sentry 插件那场则代表了另一条线：把代码层的错误与业务指标并到同一块看板里。两场都偏实操演示，不是产品宣讲。

---

新年新气象，也是新的网络研讨会！来看看这个月 Grafana Labs 的专家们要聊些什么。

## [用 Grafana 的 Sentry 插件做代码可观测性：打破孤岛，安心发布](https://grafana.com/go/webinar/code-observability-with-sentry-plugin/?pg=blog&plcmt=in-text)

**1 月 13 日，星期四 | 太平洋时间 9:30、东部时间 12:30、UTC 17:30**

有些工具用于基础设施监控，有些用于代码可观测性，还有一些用于追踪用户体验。因为不同团队偏好不同，工具在组织内部通常并不统一。

Grafana Labs 的产品经理 Jay Goodson 与 Sentry 的高级软件工程师 Nisanthan Nanthakumar 将一起出镜，演示[全新的 Sentry 数据源插件](https://grafana.com/blog/2021/12/16/introducing-the-sentry-data-source-plugin-for-grafana/?pg=dont-miss-our-webinars-on-grafana-tempo-grafana-enterprise-traces-and-the-new-sentry-plugin&plcmt=in-text)如何帮助研发团队把来自不同来源的关键业务指标汇聚到同一个视图里。

Jay 和 Nisanthan 会做一场分步的现场演示：从配置 Sentry 插件，到搭出一块有效的 Grafana 看板，全程还会随时回答你的提问。

[点此注册这场研讨会。](https://grafana.com/go/webinar/code-observability-with-sentry-plugin/?pg=blog&plcmt=in-text)

## [用 Grafana 做分布式追踪：从 Tempo OSS 到企业版](https://grafana.com/go/webinar/distributed-tracing-with-grafana/?pg=blog&plcmt=in-text)

**1 月 27 日，星期四 | 太平洋时间 9:30、东部时间 12:30、UTC 17:30**

[分布式追踪](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/?pg=dont-miss-our-webinars-on-grafana-tempo-grafana-enterprise-traces-and-the-new-sentry-plugin&plcmt=in-text)让开发者能看清请求是如何在系统里穿行的，正在迅速成为现代可观测性方案中不可或缺的一环。

Grafana Labs 的产品经理 Jen Villa 会带大家过一遍我们这套开源追踪工具 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的基础——它是一个可扩展、成本友好的方案，用来存储和查询由各种开源追踪协议（包括 Jaeger、Zipkin 和 OpenTelemetry）生成的分布式 trace。

对于身处企业、可能需要[额外功能](https://grafana.com/blog/2021/08/26/whats-new-in-grafana-enterprise-metrics-1.5-per-tenant-usage-metrics-and-a-wildcard-tenant-for-queries/?pg=dont-miss-our-webinars-on-grafana-tempo-grafana-enterprise-traces-and-the-new-sentry-plugin&plcmt=in-text)来推动内部更广泛采用的同学——比如访问控制、责任赔偿和支持保障——Jen 还会重点介绍 [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=dont-miss-our-webinars-on-grafana-tempo-grafana-enterprise-traces-and-the-new-sentry-plugin&plcmt=in-text)（GET）的所有最新特性，它让企业能够安全地扩展分布式追踪。

参会者不只是能拿到 GET 的访问权限、亲手试一试，还会更有信心、更有把握把追踪纳入自己的可观测性策略。

[点此注册这场研讨会。](https://grafana.com/go/webinar/distributed-tracing-with-grafana/?pg=blog&plcmt=in-text)

> 💡 **译注**：这里把 Tempo 与 GET 并列讲，反映的是开源项目进入企业采购流程后的典型断层。Tempo 本身只解决「trace 存得下、查得快、成本可控」，但企业真正卡住的往往是另外三件事：谁能看哪些 trace（访问控制）、用了出问题谁担责（indemnification）、以及出故障时有没有厂商兜底（支持保障）。GET 卖的就是这三块，而不是更强的存储引擎。理解这一点，才能判断自己需要的到底是换工具还是补治理。

*想了解更多深度对谈、实用问答和大会场次，可以浏览我们所有的* *[研讨会演示与点播视频](https://grafana.com/videos/?pg=blog&plcmt=in-text)**！*

---

## 总结

- **两场直播各有明确受众**：1 月 13 日面向研发团队，解决「错误与代码层数据散落在 Sentry 和 Grafana 两处」的问题；1 月 27 日面向平台/运维团队，解决「追踪能不能在公司内规模化落地」的问题。
- **Sentry 那场的实质是数据源插件**：它不是把 Sentry 搬到 Grafana，而是让 Sentry 成为一个可查询的数据源，从而能和其余指标放在同一块看板里做关联。
- **Tempo 的定位要说清**：它存储的是任何开源追踪协议产生的 trace（Jaeger、Zipkin、OpenTelemetry），所以并不是绑定 OpenTelemetry 才能用。
- **GET 的增量在治理而不在性能**：访问控制、责任赔偿、支持保障三项，都是采购与合规部门关心的事，这也是开源版与企业版真正的分界线。
- **这类预告别当纯广告读**：两场都承诺现场演示与实时答疑，实际价值在于能不能看到别人怎么把插件/追踪接到生产里，而不是看功能列表。
