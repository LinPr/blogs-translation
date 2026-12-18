# Grafana k6 v0.44.0 发布：Web Crypto API、Web Vitals 指标等更多内容

> 原文标题：Grafana k6 v0.44.0 release: web crypto API, Web Vitals metrics, and more!
> 原文链接：https://grafana.com/blog/grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more/
> 发布日期：2023-04-28

---


## 核心要点

- 本次发布优化了虚拟用户（VU）内部缓冲区的管理方式，内存占用最多降低 50%
- 本次发布还包含 k6 团队与社区的更多内部改进、小改动与修复
- xk6-output-influxdb 升级了依赖，并得益于贡献者 @toscott 的改进，提供了更好的 Grafana 仪表盘
- mostafa/xk6-kafka 在 AWS IAM 与 Java Keystores（JKS）支持方面有所更新
- tarantool/xk6-tarantool 迁移到 tarantool 组织下，同时更新到较新的 k6 版本，用于对 Tarantool 数据存储做负载测试

## 导读

[Grafana k6 v0.44.0](https://github.com/grafana/k6/releases/tag/v0.44.0) 已发布，带来新的实验性模块、升级后的 browser 模块，以及大量改进。（全文分 8 个小节展开。）

---

[获取 Grafana k6 0.44.0](https://github.com/grafana/k6/releases/tag/v0.44.0/?pg=blog&plcmt=button)

下面快速概览来自团队与社区的最新 k6 动态：

## Grafana k6 v0.44.0 发布

本次发布包含一个新的实验性 [web crypto 模块](https://k6.io/docs/javascript-api/k6-experimental/webcrypto/)，让你可以在 k6 测试中执行签名、哈希、验证、加密与解密等基础密码学操作。该模块实现了 [Web Crypto API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Crypto_API) 规范，首个版本覆盖了最常见 API 的一个子集。

[tracing 模块](https://k6.io/docs/javascript-api/k6-experimental/tracing/)现在新增概率采样支持。通过采样选项，你可以配置带 tracing 数据的 HTTP 请求百分比，以降低成本。[负载测试](https://grafana.com/blog/2023/02/14/load-testing-grafana-k6-peak-spike-and-soak-tests/?pg=grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more&plcmt=in-text)可能产生海量数据，但分析系统行为、定位根因未必需要对所有请求都做 tracing。

> 💡 **译注**：k6 是 Grafana 的负载测试工具，测试脚本用 JavaScript 编写。虚拟用户（VU，Virtual User）是 k6 的并发执行单元，一个 VU 相当于一个独立的脚本运行实例。tracing 模块负责向被测服务注入 trace context，便于在 Tempo 等后端串起完整调用链。

性能对 k6 同样关键：大规模测试可能在不经意间耗尽内存、扭曲测试结果。**本次发布优化了虚拟用户（VU）内部缓冲区的管理方式，内存占用最多降低 50%。** 当数据量可能导致内存溢出时，我们也会给出告警信息。

本次发布还包含 k6 团队与社区的更多内部改进、小改动与修复。完整列表见[发布说明](https://github.com/grafana/k6/releases/tag/v0.44.0)。

## k6 browser 更新

[k6 browser](https://k6.io/docs/using-k6-browser/overview/)让你自动化浏览器操作并采集 Web 性能指标。本次发布中，团队继续增加新功能与改进，包括：

- `locator.click` API 现在改为异步，并支持 `await` 运算符。
- 新增 API，如 `browserContext.addCookies` 与 `browserType.connect`，分别用于在浏览器上下文中添加 cookie、连接远程浏览器实例。
- [浏览器指标](https://k6.io/docs/using-k6-browser/browser-metrics/)现在支持 Google Web Vitals。
- 多项 UX 改进与缺陷修复。

想进一步了解用 k6 做浏览器性能测试，请查看我们关于[混合网站性能测试](https://k6.io/hybrid-performance-testing/)的页面。

## 隆重推出 Grafana Cloud k6

3 月，我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more&plcmt=in-text) 正式可用——这是我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more&plcmt=in-text) 中提供的托管式性能测试方案。想试用的话，Grafana Cloud 提供永久免费方案，每月含 500 虚拟用户小时。（[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

*注：现有的 k6 Cloud 客户**不会**受到影响——他们将在稍后迁移到新体验。*

我们正持续把 k6 Cloud 的能力移植到 Grafana Cloud k6。最近新增的功能包括：

- 更便捷地在不同测试运行之间导航。
- 支持比较不同测试运行。
- 支持编辑环境变量。
- 支持管理 Grafana API Stack Token。
- 保存并设置基线测试运行。

更多信息请参阅[博客公告](https://grafana.com/blog/2023/03/21/grafana-cloud-k6-performance-testing-announcement/?pg=grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more&plcmt=in-text)与 [Grafana Cloud k6 文档](https://grafana.com/docs/grafana-cloud/k6/?pg=grafana-k6-v0-44-0-release-web-crypto-api-web-vitals-metrics-and-more&plcmt=in-text)，或收看最新一期 [k6 Office Hours](https://www.youtube.com/watch?v=oIBNIsZaN_8)。

## k6-operator 改进

[k6-operator](https://github.com/grafana/k6-operator) 是用于运行分布式 k6 测试的 Kubernetes operator，最新的 [v0.0.9](https://github.com/grafana/k6-operator/releases/tag/v0.0.9) 版本带来若干重要变化：

- 新增 initializer 规约，允许对 Initializer Pod 做独立配置。对于需要对安装安全性做更细粒度控制、或逻辑流程更复杂的场景，这可能会很有用。
- Runner Pod 的 Liveness 与 Readiness 探针有了基础实现，可以用常规运维工具监控测试运行的健康状况。
- 升级 k6、Go 版本与依赖，包括 controller-runtime 的一次重大更新。
- operator 的幂等性大幅改进，整体韧性增强，并允许在云端输出模式（`--out cloud`）下并行运行多个测试。
- 包含预发布版本中的特性。

更多功能正在加入，敬请关注。

## xk6-disruptor 新特性

[xk6-disruptor](https://k6.io/docs/javascript-api/xk6-disruptor/)通过注入应用故障来测试服务的韧性。自上次更新以来，我们新增了对 gRPC 服务注入故障的支持：

- [PodDisruptor.injectGrpcFaults()](https://k6.io/docs/javascript-api/xk6-disruptor/api/poddisruptor/injectgrpcfaults)，用于干扰 Kubernetes Pod。
- [ServiceDisruptor.injectGrpcFaults()](https://k6.io/docs/javascript-api/xk6-disruptor/api/servicedisruptor/injectgrpcfaults/)，用于干扰 Kubernetes Service。

此外，最新版本引入了一项破坏性变更，以与 k6 API 保持一致。现在与 k6 一样，基于时长的参数以字符串类型表示。

## k6 扩展最新动态

[xk6](https://github.com/grafana/xk6) 现在发布 [Docker 镜像](https://hub.docker.com/r/grafana/xk6/)，这样你无需安装 Go 环境即可构建自定义 k6 二进制！操作说明见这个[视频](https://www.youtube.com/shorts/1iuEz7UtY0k)与[指南](https://k6.io/docs/extensions/guides/build-a-k6-binary-using-docker/)。

我们希望让扩展生态更有条理，并确保扩展不会无人维护。为此，我们正推动站点上列出的所有扩展都满足[一组最低要求](https://k6.io/docs/extensions/explanations/about-the-extensions-registry/)。

以下扩展已更新依赖与 CI 工作流：[xk6-docker](https://github.com/grafana/xk6-docker)、[xk6-exec](https://github.com/grafana/xk6-exec)、[xk6-loki](https://github.com/grafana/xk6-loki/)、[xk6-output-kafka](https://github.com/grafana/xk6-output-kafka)、[xk6-sql](https://github.com/grafana/xk6-sql)、[xk6-ssh](https://github.com/grafana/xk6-ssh)。

此外，我们还带来以下改进：

- [xk6-kubernetes](https://github.com/grafana/xk6-kubernetes) 的新通用资源 API 在 v0.4.0 版本中已与较旧的废弃 API 功能对齐。从 v0.5.0 起，这些废弃 API 被完全移除，依赖也升级到最新版本。
- [xk6-output-influxdb](https://github.com/grafana/xk6-output-influxdb) 升级了依赖，并得益于贡献者 [@toscott](https://github.com/toscott) 的改进，提供了更好的 Grafana 仪表盘。

我们也注意到社区带来的以下更新：

- [mostafa/xk6-kafka](https://github.com/mostafa/xk6-kafka) 在 AWS IAM 与 Java Keystores（JKS）支持方面有所更新。
- 特别感谢 [@szkiba](https://github.com/szkiba)，他重做了 [szkiba/xk6-mock](https://github.com/szkiba/xk6-mock)，并持续高产更新了 [szkiba/xk6-dashboard](https://github.com/szkiba/xk6-dashboard)、[szkiba/xk6-prometheus](https://github.com/szkiba/xk6-prometheus)、[szkiba/xk6-faker](https://github.com/szkiba/xk6-faker)、[szkiba/xk6-dotenv](https://github.com/szkiba/xk6-dotenv)、[szkiba/xk6bundler](https://github.com/szkiba/xk6bundler)、[szkiba/xk6-csv](https://github.com/szkiba/xk6-csv)、[szkiba/xk6-yaml](https://github.com/szkiba/xk6-yaml)、[szkiba/xk6-ansible-vault](https://github.com/szkiba/xk6-ansible-vault) 与 [szkiba/xk6-toml](https://github.com/szkiba/xk6-toml)。这让多个热门扩展都跟上了较新的 k6 版本。
- [tarantool/xk6-tarantool](https://github.com/tarantool/xk6-tarantool) 迁移到 tarantool 组织下，同时更新到较新的 k6 版本，用于对 Tarantool 数据存储做负载测试。
- [martymarron/xk6-output-prometheus-pushgateway](https://github.com/martymarron/xk6-output-prometheus-pushgateway) 更新到较新的 k6 版本并带来多项改进。

除上述更新外，我们还发现了以下新扩展：

- [thmshmm/xk6-opentelemetry](https://github.com/thmshmm/xk6-opentelemetry) 是一个新扩展，用于产生 logs、metrics 与 traces，以便对你选用的 OpenTelemetry Collector 做负载测试。
- [aseara/xk6-m3u8](https://github.com/aseara/xk6-m3u8) 支持下载 m3u8 格式的音频或视频流。
- [szkiba/xk6-top](https://github.com/szkiba/xk6-top) 现在可以在测试运行过程中于终端实时刷新 k6 指标摘要。
- [szkiba/xk6-enhanced](https://github.com/szkiba/xk6-enhanced) 为 k6 脚本增加了增强的 JavaScript 兼容性。
- [szkiba/my-k6](https://github.com/szkiba/my-k6) 让你可以通过 GitHub 工作流定义并构建自定义 k6 二进制。

最后，我们希望听到更多来自社区的声音。[扩展用户调研](https://docs.google.com/forms/d/e/1FAIpQLSeL1RdxAyaoznGKLAdlMa5sLmVWoytpxRCZZVzBeFGSyqGI6A/viewform)仍在开放中，它将帮助我们更好地理解你的需求与期望。

## JSLib 升级

[JSLib AWS 模块](https://k6.io/docs/javascript-api/jslib/aws/)是一个自定义 JavaScript 库，用于在 k6 测试中与特定的 Amazon Web Services（AWS）服务交互。

在最新的 v0.72.0 版本中，新增了与 Amazon Simple Queue Service（SQS）交互的客户端。[SQSClient.sendMessage](https://k6.io/docs/javascript-api/jslib/aws/sqsclient/sqsclient-sendmessage/) 与 [SQSClient.listQueues](https://k6.io/docs/javascript-api/jslib/aws/sqsclient/sqsclient-listqueues/) 函数现分别用于向 SQS 队列发送消息与列出可用队列。

## 感谢 k6 社区

对 k6 生态而言，这是一个真正令人惊叹的发布周期！k6 项目本月还越过了 20,000 GitHub star 的里程碑，我们想向每一位为增强 k6、壮大社区做出贡献的人致以最诚挚的感谢。

那么接下来有什么计划？k6 OSS 的发布周期为每两个月一次，因此下一个 k6 版本（[v0.45.0](https://github.com/grafana/k6/milestone/33)）预计将在 6 月到来。与此同时，如果你对 k6 的后续动态感兴趣，或想与 k6 社区交流，欢迎在 [Slack](https://k6.io/slack)、[Twitter](https://twitter.com/k6_io)、[LinkedIn](https://www.linkedin.com/company/k6io) 或 [YouTube](https://www.youtube.com/@k6io) 上加入我们。到时见！

测试愉快！

*Grafana Cloud 是上手性能测试与 Grafana k6 最便捷的方式。我们提供慷慨的永久免费额度，包含 500 k6 虚拟用户小时（VUh），并为各种使用场景提供方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

下图示意一次 k6 测试的指标流向：

```
   k6 脚本            本地/Cloud 执行            输出              存储与展示
  ┌──────────┐      ┌──────────────┐      ┌──────────────┐   ┌────────────┐
  │ JS 测试  │─────▶│ VU × N       │─────▶│ k6 metrics   │──▶│ Prometheus │
  │ + 扩展   │      │ (浏览器/协议)│      │ summary      │   │ / InfluxDB │
  └──────────┘      └──────────────┘      │ --out cloud  │   │ / Kafka    │
                                          └──────────────┘   └─────┬──────┘
                                                                   │
                                                             ┌─────▼──────┐
                                                             │  Grafana   │
                                                             │  dashboard │
                                                             └────────────┘
```

VU 产生的结果既可以在终端汇总，也可以通过各类 output 扩展送入时序库，最终在 Grafana 中可视化。

---

## 总结

**关键结论**

- 本次发布优化了虚拟用户（VU）内部缓冲区的管理方式，内存占用最多降低 50%
- 本次发布还包含 k6 团队与社区的更多内部改进、小改动与修复
- xk6-output-influxdb 升级了依赖，并得益于贡献者 @toscott 的改进，提供了更好的 Grafana 仪表盘

**行文脉络**

- Grafana k6 v0.44.0 发布
- k6 browser 更新
- 隆重推出 Grafana Cloud k6
- k6-operator 改进
- xk6-disruptor 新特性
- k6 扩展最新动态
- JSLib 升级
- 感谢 k6 社区

*（本段由正文结构与核心要点自动整理。）*
