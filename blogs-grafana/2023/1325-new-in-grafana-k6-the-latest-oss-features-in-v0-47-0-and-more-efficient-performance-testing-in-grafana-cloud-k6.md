# Grafana k6 新动向：v0.47.0 的 OSS 新特性，以及 Grafana Cloud k6 中更高效的性能测试

> 原文标题：New in Grafana k6: The latest OSS features in v0.47.0 and more efficient performance testing in Grafana Cloud k6
> 原文链接：https://grafana.com/blog/new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6/
> 发布日期：2023-10-20

---


## 核心要点

- oleiade/xk6-kv：提供持久化键值存储，以便在 VU 之间共享状态。该实现现在是推荐的扩展，取代已废弃的 dgzlopes/xk6-kv
- Grafana k6 v0.47.0 已发布，带来了 gRPC 二进制元数据支持、新的认证方式，以及大量针对 Grafana k6 OSS 的其他改进
- ARM64 架构的 Docker 镜像： k6 发布流程现在会为 ARM64 构建并推送专门的 Docker 镜像。详情见 Docker Hub 上 k6 的标签页
- 在 k6 0.47.0 中，除了一些 bug 修复与内部改进，团队还引入了一项特性，改进并稳定了 browser 模块的 Cookie API
- xk6-kubernetes v0.8.0：包含对集群内配置（in-cluster configuration）的修复，感谢 @JorTurFer

## 导读

Grafana k6 v0.47.0 已发布，带来了 gRPC 二进制元数据支持、新的认证方式，以及大量针对 [Grafana k6 OSS](https://k6.io/open-source/) 的其他改进。（全文分 6 个小节展开。）

---

下面是 Grafana k6 v0.47.0 最新特性的快速概览，以及关于 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 与 k6 社区的其他一些令人兴奋的更新。

## Grafana k6 v0.47.0 发布

新版本包括：

- **k6 gRPC 模块支持二进制元数据：** 按照 gRPC 规范，k6 的 gRPC 模块（`k6/net/grpc` 与 `k6/experimental/grpc`）现在支持使用 `-bin` 后缀的二进制元数据。感谢 [@sapphire-janrain](https://github.com/sapphire-janrain) 的贡献！


```javascript
let resp = client.invoke(
	"grpc.testing.TestService/EmptyCall",
	{},
	{ metadata: { "X-Load-Tester-bin": new Uint8Array([2, 200]) } }
);
```

- **k6 gRPC 模块支持反射元数据：** k6 的 gRPC 模块（`k6/net/grpc` 与 `k6/experimental/grpc`）现在可以通过新的连接参数 [`reflectMetadata`](https://k6.io/docs/javascript-api/k6-net-grpc/client/client-connect/#connectparams) 为反射（reflection）请求添加元数据。
- **Grafana Cloud k6 中 Trend 指标精度更高：** Grafana Cloud k6 现在能存储并以最多 3 位小数精度可视化 Trend 指标。
- **ARM64 架构的 Docker 镜像：** k6 发布流程现在会为 ARM64 构建并推送专门的 Docker 镜像。详情见 Docker Hub 上 k6 的[标签页](https://hub.docker.com/r/grafana/k6/tags)。
- **Prometheus remote write 输出支持新的认证方式与 HTTP 头 API：** 实验性的 Prometheus remote write 输出现在支持两种新认证方式：Bearer token 与 TLS 证书。在我们的[文档](https://k6.io/docs/results-output/real-time/prometheus-remote-write/#options)中了解如何定义它们。我们还新增了 `K6_PROMETHEUS_RW_HTTP_HEADERS`，它定义了一种更便捷的方式，为每次 flush 指标请求设置要透传的自定义 HTTP 头。

v0.47.0 还包含 k6 团队与社区带来的更多内部改进、小幅变更与修复。完整列表见 [k6 发布说明](https://github.com/grafana/k6/releases/tag/v0.47.0)。

## k6 browser 更新

[k6 browser](https://k6.io/docs/using-k6-browser/overview/) 让你能自动化浏览器操作，并为 k6 测试采集 Web 性能指标。

在 k6 0.47.0 中，除了一些 bug 修复与内部改进，团队还引入了一项特性，改进并稳定了 browser 模块的 Cookie API。我们新增了 [`Cookie`](https://k6.io/docs/javascript-api/k6-experimental/browser/browsercontext/cookie/) 类，用于在 [BrowserContext](https://k6.io/docs/javascript-api/k6-experimental/browser/browsercontext/) 中表示 cookie。围绕添加与清除 cookie 也做了若干 bug 修复。下面是创建与管理 cookie 的示例代码片段：


```javascript
const context = browser.newContext();
context.addCookies([
	{ name: "foo", value: "bar", url: "https://test.k6.io" },
	{ name: "baz", value: "qux", url: "https://grafana.com" },
]);

const cookies = context.cookies("https://test.k6.io");
console.log(cookies.length); // 1
console.log(cookies[0].name); // foo
console.log(cookies[0].value); // bar

context.clearCookies();
console.log(context.cookies.length); // 0
```

更多与 cookie 相关的示例见我们的 [k6 browser API 文档](https://k6.io/docs/javascript-api/k6-experimental/browser/browsercontext/cookies/#example)。

我们还新增了对 [`page.on('console')`](https://k6.io/docs/javascript-api/k6-experimental/browser/page/on/) 事件的支持，当页面调用 `console.log` 或 `console.error` 等任一 console API 方法时该事件会被触发。例如，如果你需要断言控制台输出中的任何日志或错误，现在可以通过下面的代码片段实现：


```javascript
page.on("console", (msg) => {
	check(msg, {
		assertConsoleMessageType: (msg) => msg.type() == "log",
		assertConsoleMessageText: (msg) =>
			msg.text() == "this is a console.log message 42",
		assertConsoleMessageArgs0: (msg) =>
			msg.args()[0].jsonValue() == "this is a console.log message",
		assertConsoleMessageArgs1: (msg) => msg.args()[1].jsonValue() == 42,
	});
});

page.evaluate(() => console.log("this is a console.log error", 42));
```

最后，现在浏览器测试也[支持 Docker 了](https://hub.docker.com/r/grafana/k6/tags)。我们有了包含基于 Chromium 浏览器的官方镜像，因此你可以不安装浏览器就运行 browser 测试。

务必阅读 [k6 0.47.0 完整发布说明](https://github.com/grafana/k6/releases/tag/v0.47.0)获取全部最新信息；一如既往，如果你需要帮助，请到[社区论坛](https://community.grafana.com/c/grafana-k6/k6-browser/79?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)提问！

## Grafana Cloud k6 新动向

今年我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 正式可用 —— 这是我们托管在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的性能测试方案。如果你想试用，Grafana Cloud 有永久免费套餐，每月 500 虚拟用户小时等。[今天就来免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！

*注意：现有的 k6 Cloud 客户不会受影响 —— 他们将在稍后迁移到新体验。*

我们持续为 Grafana Cloud k6 添加更多特性。最近新增的部分包括：

- **Grafana Cloud k6 中的分布式追踪（正式可用）：** 把性能测试结果与服务端 trace 数据关联起来，比以往更快地调试失败的性能测试。了解更多请参考 [与 Grafana Cloud Traces 集成文档](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)与[Grafana Cloud k6 分布式追踪博客](https://grafana.com/blog/2023/09/19/troubleshoot-failed-performance-tests-faster-with-distributed-tracing-in-grafana-cloud-k6/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

- **Grafana Cloud k6 中的浏览器测试（公开预览）：** 在现有 k6 协议层测试之上运行云端浏览器测试，以度量 Web 性能指标，发现协议层难以捕捉的问题。了解更多请参考我们的[文档](https://grafana.com/docs/grafana-cloud/k6/get-started/run-your-first-browser-tests/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

- **Analysis 标签页（正式可用）：** 轻松查看 k6 测试生成的任何自定义指标，并在 Explore 中打开以做进一步分析与关联。

%3Aquality(90)%2F&w=3840&q=75)

- **测试脚本对比（正式可用）：** 在 Grafana Cloud k6 中比较测试结果时，现在可以对比测试脚本，看看是否存在实质性差异。

%3Aquality(90)%2F&w=3840&q=75)

- **私有负载区 v2（公开预览）：** 这是 [k6-operator](https://k6.io/docs/testing-guides/running-distributed-tests/) 的增强，让客户更容易在自己的 K8s 集群中创建「负载生成器」，用来测试内网服务。了解更多关于如何配置私有负载区的内容见我们的[文档](https://grafana.com/docs/grafana-cloud/k6/author-run/private-load-zone-v2/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)。

## k6-operator

在本发布周期内，[k6-operator](https://github.com/grafana/k6-operator) 发布了一个新的预发布候选版本 [v0.0.11rc3](https://github.com/grafana/k6-operator/releases/tag/v0.0.11rc3)。

这个早期版本提供了大家期待已久的、用于部署 operator 的 Helm chart 选项。非常感谢 [@knmsk](https://github.com/knmsk) 最初的贡献以及坚持更新 —— 因为这项改动确实花了一些时间才并入代码库。

该版本还引入了新的 `TestRun` 资源，用来替代 `K6` 资源，后者将在未来版本中移除。

`K6` API 中引入了一个破坏性变更：`nodeselector` 改为 `nodeSelector`，以统一命名约定、改善用户体验。

其他更新包括：

- 确保运行 `PrivateLoadZone` 之后完成资源清理。
- 为把 Helm chart 发布到 Grafana chart 仓库做准备。

## k6 扩展最新动态

一如往常，扩展生态里活动很多！

特别感谢我们自己的 [Iván Szkiba](https://github.com/szkiba)。在成为 Grafanista 后非常高效的头一个季度里，Iván 打造了新的 [xk6-dashboard](https://github.com/grafana/xk6-dashboard) —— 一个官方支持的扩展，为本地运行的测试提供带实时更新的浏览器端指标 dashboard。它还允许你把测试结果保存为 PDF 文件。

此外还有若干新特性与 bug 修复：

- [xk6-kubernetes](https://github.com/grafana/xk6-kubernetes) v0.8.0：包含对集群内配置（in-cluster configuration）的修复，感谢 [@JorTurFer](https://github.com/JorTurFer)。
- [avitalique/xk6-file](https://github.com/avitalique/xk6-file) v1.4.0：新增在测试脚本内重命名文件的能力。
- [kubeshop/xk6-tracetest](https://github.com/kubeshop/xk6-tracetest) v0.1.6：包含对启动阶段并发问题的修复。
- [deejiw/xk6-gcp](https://github.com/deejiw/xk6-gcp) v0.3.0：支持 Google PubSub 消息。

其他更新也陆续到来，因为扩展作者们正在处理上个版本公告的传递依赖（transitive dependency）问题，并升级其他依赖。更新包括：

- [mostafa/xk6-kafka](https://github.com/mostafa/xk6-kafka)
- [leonyork/xk6-output-timestream](https://github.com/leonyork/xk6-output-timestream)
- [szkiba/xk6bundler](https://github.com/szkiba/xk6bundler)
- [tarantool/xk6-tarantool](https://github.com/tarantool/xk6-tarantool)
- [elastic/xk6-output-elasticsearch](https://github.com/elastic/xk6-output-elasticsearch)
- [b4dc0d3rs/k6-utils](https://github.com/b4dc0d3rs/k6-utils)

当然，扩展社区仍在成长！以下**新**扩展已加入注册表：

- [JorTurFer/xk6-input-prometheus](https://github.com/JorTurFer/xk6-input-prometheus)：允许你从 Prometheus 实例查询指标。
- [oleiade/xk6-kv](https://github.com/oleiade/xk6-kv)：提供持久化键值存储，以便在 VU 之间共享状态。该实现现在是推荐的扩展，取代已废弃的 dgzlopes/xk6-kv。
- [szkiba/k6x](https://github.com/szkiba/k6x)：一个令人兴奋的新工具，可即时运行自定义扩展。有了 k6x，会自动创建你的自定义 k6 二进制，以运行测试脚本所引用的扩展；无需预先构建。

k6 生态的其他变化还包括两个新的 Grafana dashboard，用于可视化基于 Prometheus 的测试结果：[k6 Prometheus dashboard](https://grafana.com/grafana/dashboards/19665-k6-prometheus/?pg=blog&plcmt=body-txt) 与 [k6 Prometheus (Native Histograms) dashboard](https://deploy-preview-16009-zb444pucvq-uc.a.run.app/grafana/dashboards/18030-k6-prometheus-native-histograms/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

使用这两个由 k6 维护者提供的「官方」dashboard 之一，你可以把 k6 测试结果指标流式推送到 Prometheus remote write 端点，再在 Grafana 中可视化。关于把 k6 指标发送到 Prometheus 的更多内容见 [k6 OSS 文档](https://k6.io/docs/results-output/real-time/prometheus-remote-write/)。

一如既往，非常感谢我们的社区！我们期待庆祝更多贡献者的成就！

下图示意 k6 测试结果从脚本到 Grafana 可视化面板的流向：

```
  k6 脚本（协议层 + browser 扩展）
        │  执行并聚合指标
        ▼
  ┌───────────────────────┐
  │ k6 指标（Trend/Counter│
  │ /Gauge/Rate）         │
  └───────────┬───────────┘
              │ remote write
              ▼
  ┌───────────────────────┐      查询      ┌──────────────────────┐
  │ Prometheus / Grafana  │──────────────▶│ k6 Prometheus        │
  │ Cloud Mimir           │               │ dashboard (19665)    │
  └───────────────────────┘               │ 或 Native Histograms │
                                          │ dashboard (18030)    │
                                          └──────────────────────┘
```

不同输出目标决定你能用什么方式分析结果：走 remote write 就能复用 Prometheus 生态与现成 dashboard。

> 💡 **译注**：k6 把指标分为 Counter、Gauge、Rate、Trend 四类，其中 Trend 是聚合型（min/max/avg/p50/p90/p95/p99）。v0.47.0 之前 Grafana Cloud k6 对 Trend 小数只保留较少位数，精度提升对看重 p99 尾延迟的场景意义不小。

## **k6 Champions**

[Grafana k6 Champions 计划](https://grafana.com/blog/2022/12/23/introducing-the-grafana-k6-champions-program/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)旨在认可社区内的专家，放大他们的贡献，并与 k6 团队合作。

我们又有好消息！我们已接纳三位新贡献者加入该计划：

- [Huzaifa Asif](https://www.linkedin.com/in/huzaifaasif8580/)
- [Bartosz Ciach](https://www.linkedin.com/in/bartoszciach/)
- [Monish Correia](https://www.linkedin.com/in/monishcorreia/)

Huzaifa、Bartosz 与 Monish 一直是 k6 的大力倡导者，做出了视频内容、博客文章与线下工作坊等贡献。

我们期待新 Champions 继续参与并投入到社区中！🙌

我们已有的 k6 Champions 在社区里也很活跃：

- [Enes Kühn](https://www.linkedin.com/in/eneskuhn/) 在国际测试者日期间于 [GeoSTQB 大会](https://tkt.ge/event/363430/programuli-uzrunvelyofis-testerta-saertashoriso-dghe)线上分享了混合性能测试。
- [Ziv Kalderon](https://www.linkedin.com/in/ziv-k-58939b18/) 在另一场大会 [Hands-on Testing](https://handsontesting.com/) 线上演讲，分享了如何用 k6 把性能测试左移。
- [Carlos Gauto](https://www.linkedin.com/in/gautocarlos/) 与 [José Wenceslao（「Wen」）Castillo](https://www.linkedin.com/in/jwcastillo/) 参加了 [Nerdearla 2023 大会](https://nerdear.la/en/agenda/)，分别做了一场演讲并主持了一场关于 k6 的工作坊。Wen 还开展了一门 18 小时的免费[性能测试与 k6 课程/工作坊](https://www.linkedin.com/posts/jwcastillo_de-0-a-100-performance-testing-y-k6-a-m%C3%A1xima-activity-7100822597688254465-IoKT/?utm_source=share&utm_medium=member_desktop)！
- [Ioannis Papadakis](https://www.linkedin.com/in/ioannis-papadakis-64862257/) 在 [WeTest Athens](https://www.wetest-athens.gr/) 演讲，讲性能测试如何「从零到 k6 英雄」。他还主持了一场线上活动，讲[用 k6 构建 SLO](https://www.linkedin.com/events/7082600784844009472/)。
- [Donald Le](https://www.linkedin.com/in/%F0%9F%91%8B%F0%9F%91%8Bcuong-le%F0%9F%92%81%E2%80%8D%E2%99%82%EF%B8%8F%F0%9F%92%81%E2%80%8D%E2%99%82%EF%B8%8F-209003b0/) 发表的不止一篇，而是两篇内容详实的文章！第一篇讲[把 k6-browser 与 LambdaTest 集成](https://medium.com/automation-with-donald/integrate-k6-browser-with-lambdatest-8ee11175cfe9)，第二篇讲[为运行在 Kubernetes 中的 Go 应用实现并调试负载测试](https://blog.getambassador.io/implementing-and-debugging-load-tests-for-go-applications-running-in-kubernetes-cf1030d12051)。
- [Yusuf Tayman](https://www.linkedin.com/in/yusuftayman/) 也写了一篇文章，讲[用 xk6-redis 掌握 Redis 性能](https://yusuf-tayman.medium.com/new-achievement-unlocked-mastering-redis-performance-with-xk6-redis-6e1e391200b4)。他还与我们分享了公司如何在[可观测性策略与 k6 的重要作用](https://www.openpayd.com/uk/blog/the-tech-tales-the-beyond-observability-and-the-80-20-rule?utm_source=LinkedIn&utm_medium=post&utm_campaign=TTT_LI_10_10&utm_id=The%20Tech%20Tales)上应用 80/20 法则。此外，Yusuf 成为首位同时也是 [Grafana Champion](https://grafana.com/community/champions/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text) 的 k6 champion！
- [Grzegorz Piechnik](https://www.linkedin.com/in/grpiechnik/) 在 Grafana 博客写了一篇客座文章，讲[用 k6 做异常检测](https://grafana.com/blog/2023/09/25/better-anomaly-detection-in-system-observability-and-performance-testing-with-grafana-k6/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)。他还开始了一个[八篇的博客系列](https://sii.pl/blog/en/search/k6/)讲 k6，并开设了[YouTube 频道](https://www.youtube.com/@bugspace/)聊性能测试。
- Marlo Henrique 开始了一个[三篇的博客系列讲 k6 指标](https://dev.to/marlo2222/entendendo-as-metricas-do-k6-parte-1-4kig)，帮助参加他 [k6 课程](https://www.udemy.com/course/teste-de-performance-com-k6/)的学生更好理解 k6 生成的指标。

我们对 k6 Champions 所有这些了不起的贡献心怀感激！

如果你热爱使用 k6，并为项目做过倡导与教育工作，可以填写这份 [Grafana k6 Champions 申请表](https://go2.grafana.com/k6-champions-program.html?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-47-0-and-more-efficient-performance-testing-in-grafana-cloud-k6&plcmt=in-text)，申请加入我们不断壮大的计划。

如果你对 k6 后续动向感兴趣，或想与 k6 社区建立联系，请在 [Slack](https://k6.io/slack)、[Twitter](https://twitter.com/k6_io)、[LinkedIn](https://www.linkedin.com/company/k6io) 或 [YouTube](https://www.youtube.com/@k6io) 加入我们。测试愉快！

*今天就下载最新版 [k6 OSS](https://k6.io/docs/)，或者在 Grafana Cloud 上开始性能测试 —— 它有慷慨的永久免费套餐，包含 500 虚拟用户小时（VUh），且各种场景都有对应套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- oleiade/xk6-kv：提供持久化键值存储，以便在 VU 之间共享状态。该实现现在是推荐的扩展，取代已废弃的 dgzlopes/xk6-kv
- Grafana k6 v0.47.0 已发布，带来了 gRPC 二进制元数据支持、新的认证方式，以及大量针对 Grafana k6 OSS 的其他改进
- ARM64 架构的 Docker 镜像： k6 发布流程现在会为 ARM64 构建并推送专门的 Docker 镜像。详情见 Docker Hub 上 k6 的标签页

**行文脉络**

- Grafana k6 v0.47.0 发布
- k6 browser 更新
- Grafana Cloud k6 新动向
- k6-operator
- k6 扩展最新动态
- **k6 Champions**

*（本段由正文结构与核心要点自动整理。）*
