# Grafana k6 v0.45.0 发布：支持 gRPC 流式传输、无需运行测试即可更新云端脚本，以及更多

> 原文标题：Grafana k6 v0.45.0 release: gRPC streaming support, cloud script updates without running tests and more!
> 原文链接：https://grafana.com/blog/grafana-k6-v0-45-0-release-grpc-streaming-support-cloud-script-updates-without-running-tests-and-more/
> 发布日期：2023-06-28

---


## 核心要点

- mostafa/xk6-kafka 提供了一些缺陷修复，并新增支持以字符串形式传入 PEM 证书
- 浏览器录制器让你基于一次浏览器会话生成 k6 脚本。它以扩展形式提供，支持 Chrome 与 Firefox
- 此外，新增了 xk6-grpc 作为实验模块，为脚本提供 GRPC 协议支持
- 本次发布包含一个新的实验模块以支持 gRPC 流式传输：k6/experimental/grpc
- martymarron/xk6-output-prometheus-pushgateway 已更新，支持为指标名添加前缀

## 导读

Grafana k6 v0.45.0 已发布，带来了用于支持 gRPC 流式传输的新实验模块、面向 Firefox 与 Chrome 的新浏览器录制器扩展，以及对 [Grafana k6 OSS](https://github.com/grafana/k6) 与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 的大量改进。（全文分 6 个小节展开。）

---

下面是[最新 k6 版本](https://github.com/grafana/k6/releases/tag/v0.45.0/)的快速概览，以及来自社区的全部消息：

## Grafana k6 v0.45.0 发布

本次发布包含一个新的实验模块以支持 gRPC 流式传输：`k6/experimental/grpc`。它是 `k6/net/grpc` 模块的副本，并额外增加了流（stream）支持。你只需把 `k6/net/grpc` 的 import 换成 `k6/experimental/grpc`，就能使用新功能。想了解更多，请查看 [grpc 模块文档](https://k6.io/docs/javascript-api/k6-experimental/grpc/)。

本次发布还让用户可以只上传测试到云端而不运行它。只需在调用 `k6 cloud` 时加上 `--upload-only`，例如 `k6 cloud --upload-only script.js`。这大概在测试脚本项目的 CI 中最有用：CI 可以在「发布」时执行 `k6 cloud --upload-only new-version-of-script.js`，之后由[定时运行](https://k6.io/docs/cloud/manage/scheduled-tests/)等方式使用更新的版本。

最后，现在可以用与 tags 类似的 API 为整个虚拟用户设置或删除 metadata。这也为 `vu` 对象引入了子对象 `metrics`。示例见下。

> 💡 **译注**：这三项改动分别指向 k6 使用方式上的三个层面。
> - `k6/experimental/grpc` 之所以是「实验模块」而不是直接改 `k6/net/grpc`，是因为 k6 的稳定模块遵循语义化版本兼容承诺：一旦流式 API 定稿后需要调整签名，会破坏现有脚本。把它放在 `experimental/` 下，就可以在不违反兼容承诺的前提下迭代。**实践含义**：用实验模块的脚本要准备好随版本升级而改代码。
> - `--upload-only` 解决的是「脚本的版本」与「测试的执行」解耦。以前要让云端用上新脚本，必须先跑一次测试；现在 CI 只负责「发布脚本新版本」，真正的施压留给定时任务或手工触发，两者互不干扰。
> - 给 VU 设置 metadata，是把「标签」从单次请求级别上升到「整个虚拟用户」级别的上下文。区别在于：tags 每次请求都要带上、会进入每条指标，cardinality 开销大；而 VU 级 metadata 只是脚本运行期的附加信息，适合放 run id、测试场景名这类**不需要成为指标标签**的东西。

## k6 browser 更新

[k6 browser](https://k6.io/docs/using-k6-browser/overview/) 让你自动化浏览器操作并采集 Web 性能指标。在 k6 0.45.0 中，团队继续加入缺陷修复与改进，包括：

- 移除既有的 `browser_*` 指标，改用 Google Web Vital 指标。
- 修复 `Locator.WaitFor` 在指定状态为 `hidden` 或 `detached` 时的超时错误。
- 修复子类型（subtype）为 `null` 时的远程对象解析。

作为对下个版本的准备，场景定义中新增了 `browser` 选项，用于配置浏览器测试。在未来的版本中，浏览器生命周期将被自动管理，无需再显式启动与关闭浏览器。更多信息请查看 [k6 issue #3022](https://github.com/grafana/k6/issues/3022)。

> 💡 **译注**：Google Web Vitals 是 Google 提出的一组「以用户体验为中心」的 Web 性能指标——LCP（最大内容绘制）、FID/INP（首次输入延迟/交互到下次绘制）、CLS（累积布局偏移）等。k6 browser 用它们替掉自定义的 `browser_*` 指标，好处是**你采集到的数字可以直接和 Lighthouse、Chrome UX Report、真实用户监控（RUM）的数据对齐**，不必再自己换算。这也意味着如果你有依赖旧 `browser_*` 指标名的仪表盘或阈值，升级时需要同步迁移。

## Grafana Cloud k6 新特性

三月份，我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-k6-v0-45-0-release-grpc-streaming-support-cloud-script-updates-without-running-tests-and-more&plcmt=in-text) 正式可用（GA）——这是我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的托管性能测试方案。想试一试的话，Grafana Cloud 有永久免费方案，包含每月 500 虚拟用户小时等额度。（[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

*注：既有的 k6 Cloud 客户不会受影响——他们将在稍后日期迁移到新体验。*

我们持续为 Grafana Cloud k6 增加更多特性。近期新增的内容包括：

- [浏览器录制器](https://grafana.com/docs/grafana-cloud/k6/author-run/browser-recorder/?pg=blog&plcmt=body-txt)让你基于一次浏览器会话生成 k6 脚本。它以扩展形式提供，支持 [Chrome](https://chrome.google.com/webstore/detail/k6-browser-recorder/phjdhndljphphehjpgbmpocddnnmdbda?hl=en) 与 [Firefox](https://addons.mozilla.org/en-US/firefox/addon/grafana-k6-browser-recorder/)。
- [项目活动视图](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/projects/?pg=blog&plcmt=body-txt#project-activity)帮你快速概览项目中正在发生什么。
- 你可以通过多种方式[发送通知](https://grafana.com/docs/grafana-cloud/k6/author-run/send-notifications/?pg=blog&plcmt=body-txt)，包括发送到 Slack、Microsoft Teams 等第三方平台，以及通过自定义 webhook 与邮件。
- [Audit Trail](https://grafana.com/docs/grafana-cloud/k6/reference/audit-trails/?pg=blog&plcmt=body-txt) 让管理员用户监控安全事件。
- 你现在可以[保存测试](https://grafana.com/docs/grafana-cloud/k6/analyze-results/manage-test-results/?pg=blog&plcmt=body-txt)，以便在需要时持久化数据。

## k6 扩展的最新进展

就扩展而言，这是一个高产的发布周期。

随着我们持续稳定特性，[xk6-output-prometheus-remote](https://github.com/grafana/xk6-output-prometheus-remote) 与 [xk6-webcrypto](https://github.com/grafana/xk6-webcrypto) 实验模块获得了一些小幅更新。此外，新增了 [xk6-grpc](https://github.com/grafana/xk6-grpc) 作为实验模块，为脚本提供 GRPC 协议支持。

感谢 [@kempsterc](https://github.com/kempsterc)，最新的 Golang 安全补丁已应用到 [xk6](https://github.com/grafana/xk6) docker 镜像。

感谢 [@ynovytskyy](https://github.com/ynovytskyy)，[xk6-sql](https://github.com/grafana/xk6-sql) 应用了一处缺陷修复。

当然，社区也在持续带来有影响力的更新：

- [mostafa/xk6-kafka](https://github.com/mostafa/xk6-kafka) 提供了一些缺陷修复，并新增支持以字符串形式传入 PEM 证书。
- [@szkiba](https://github.com/szkiba) 为他的 [szkiba/xk6-dashboard](https://github.com/szkiba/xk6-dashboard)、[szkiba/xk6-prometheus](https://github.com/szkiba/xk6-prometheus)、[szkiba/xk6-mock](https://github.com/szkiba/xk6-mock) 与 [szkiba/xk6-cache](https://github.com/szkiba/xk6-cache) 扩展提供了更多更新。除这些更新外，他还创建了 [szkiba/xk6-g0](https://github.com/szkiba/xk6-g0) 扩展。
- [martymarron/xk6-output-prometheus-pushgateway](https://github.com/martymarron/xk6-output-prometheus-pushgateway) 已更新，支持为指标名添加前缀。
- 新增扩展 [SYM01/xk6-proxy](https://github.com/SYM01/xk6-proxy)，可让你的 HTTP 请求通过代理服务器路由。

在 GitHub workflow 中使用 k6？请务必升级到最新版 [k6-action](https://github.com/grafana/k6-action)，其中包含对基础 k6 镜像的若干更新。

## 介绍更多 k6 Champions

[k6 Champions 计划](https://grafana.com/blog/2022/12/23/introducing-the-grafana-k6-champions-program/?pg=grafana-k6-v0-45-0-release-grpc-streaming-support-cloud-script-updates-without-running-tests-and-more&plcmt=in-text)旨在认可社区中的专家，放大他们的贡献，并与 k6 团队合作。

先来个好消息！我们已在该计划中接纳四位新贡献者：

- [Rafał Krzapa](https://www.linkedin.com/in/rafal-krzapa/)
- [Sarah Zipkin](https://www.linkedin.com/in/sarah-zipkin-791573117/)
- [Ziv Kalderon](https://www.linkedin.com/in/ziv-k-58939b18/)
- [Sahani Perera](https://www.linkedin.com/in/sahani-perera-3a7606122/)

我们期待看到新 champions 如何参与并融入社区！

既有的 k6 champions 也一直忙于分享 k6 与负载测试：

- [John Hill](https://www.linkedin.com/in/linkedjohnhill/) 与 [Jose Luis Latorre](https://www.linkedin.com/in/joslat/) 在 GrafanaCON 2023 上做了演讲。John 讲的是[用 NASA Open MCT、Grafana Cloud 与 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)，Jose 演示了 [Grafana k6 如何帮你「弄坏」API 让它更强壮](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)。
- [Enes Kühn](https://www.linkedin.com/in/eneskuhn/) 在 Tuzla 的一次本地 meetup 上讲了[负载测试策略](https://www.linkedin.com/posts/eneskuhn_techmeetup-activity-7061747043345571840-rjR3/?utm_source=share&utm_medium=member_desktop)。
- [Yusuf Tayman](https://www.linkedin.com/in/yusuftayman/) 写了一篇关于[用 k6 做故障注入测试](https://yusuf-tayman.medium.com/chaos-as-an-art-fault-injection-in-grafana-k6-8f11a1908fe1)的优秀文章。

如果你热爱使用 k6，并为该项目做过布道与教育工作，可以填写这份 [k6 Champions 申请表](https://go2.grafana.com/k6-champions-program.html?pg=grafana-k6-v0-45-0-release-grpc-streaming-support-cloud-script-updates-without-running-tests-and-more&plcmt=in-text)，申请加入我们这个不断壮大的计划。

## 负载测试必读与资源

- [用 NASA Open MCT、Grafana Cloud 与 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)（GrafanaCON 2023）
- [在 DHL Express 用 Grafana、k6 与 Prometheus 改造 IT 与业务流](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=blog&plcmt=body-txt)（GrafanaCON 2023）
- [Grafana k6 如何帮你「弄坏」API 让它更强壮](https://grafana.com/about/events/grafanacon/2023/session/performance-testing-with-grafana-k6-at-swisslife-ag/?pg=blog&plcmt=body-txt)（GrafanaCON 2023）
- [Web 性能测试：Grafana k6 browser 与 Google Lighthouse 对比](https://grafana.com/blog/2023/06/01/web-performance-testing-compare-grafana-k6-browser-vs.-google-lighthouse/?pg=blog&plcmt=body-txt)（Grafana 博客）
- [AI 驱动的 K6 测试：无代码、无烦扰，只需 ChatGPT！](https://www.youtube.com/watch?v=RYyPduBqGM4)（YouTube）
- [我的 SLO 是什么，我该怎么测试它？](https://medium.com/@sazipkin/what-is-my-slo-and-how-do-i-test-it-bd3d1ac38d88)（Sarah Zipkin 的 Medium 文章）
- [SLO 数学揭秘：如何为小白设置 SLO 以及针对这些 SLO 的告警](https://medium.com/@sazipkin/slo-math-demystified-a1f5360f4d77)（Sarah Zipkin 的 Medium 文章）

你还可以观看以下 k6 Office Hours 剧集：

- [用 k6 测试 Kubernetes 网络 - Roberto Santalla（k6 Office Hours #91）](https://www.youtube.com/watch?v=DryiirlkKIo)
- [如何把 k6 用于 SRE（k6 Office Hours #90）](https://www.youtube.com/watch?v=yBXzUUGRCMQ)
- [测试类型（k6 Office Hours #88）](https://www.youtube.com/watch?v=JkMXLJrTNrQ&list=PLJdv3RhAQXNE1TFXn2pp9h_Ul1q_kJrEZ&index=3&t=17s)

如果你对即将到来的 k6 消息感兴趣，或想与 k6 社区交流，请在 [Slack](https://k6.io/slack)、[Twitter](https://twitter.com/k6_io)、[LinkedIn](https://www.linkedin.com/company/k6io) 或 [YouTube](https://www.youtube.com/@k6io) 上加入我们。测试愉快！

*今天就去下载最新版 [k6 OSS](https://k6.io/docs/)，或者在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上开始性能测试——它有慷慨的永久免费额度，包含 500 k6 虚拟用户小时（VUh），以及适合各种使用场景的方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- mostafa/xk6-kafka 提供了一些缺陷修复，并新增支持以字符串形式传入 PEM 证书
- 浏览器录制器让你基于一次浏览器会话生成 k6 脚本。它以扩展形式提供，支持 Chrome 与 Firefox
- 此外，新增了 xk6-grpc 作为实验模块，为脚本提供 GRPC 协议支持

**行文脉络**

- Grafana k6 v0.45.0 发布
- k6 browser 更新
- Grafana Cloud k6 新特性
- k6 扩展的最新进展
- 介绍更多 k6 Champions
- 负载测试必读与资源

*（本段由正文结构与核心要点自动整理。）*
