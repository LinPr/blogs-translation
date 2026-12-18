# 使用 OpenTelemetry 实现可移植的合成式 HTTP 测试

> 原文标题：Portable Synthetic HTTP Testing with OpenTelemetry
> 原文链接：https://opentelemetry.io/blog/2023/synthetic-testing/
> 发布日期：2023-10

---

## 核心要点

- 合成测试是可观测性工具箱的重要组成部分，可用于测量应用 SLA、监控不同地理位置的端点、模拟用户浏览网页或在客户遇到问题前发现部署后的错误
- 验证服务可用性和响应时间
- 在真实用户受影响前发现问题
- 监控全球不同地理位置的服务性能
- 测试私有端点（无需在防火墙中白名单 IP）

## 导读

合成测试是可观测性工具箱中不可或缺的一部分。它可用于测量应用 SLA、监控不同地域的端点、像用户一样浏览网页，或在客户遇到部署后错误之前就把它们识别出来。（全文分 3 个小节展开。）

---

本博客将聚焦于基于 HTTP 的合成可用性测试。许多厂商为可用性测试提供各种选项和慷慨的免费额度，但在企业规模下监控端点可能很快会膨胀到数千个测试，而当你在可观测性厂商之间迁移时这些测试又难以迁移。OpenTelemetry（OTel）致力于遥测数据的可移植性，帮助用户最大化对服务的可见性，并充分发挥可观测性投入的价值，而无需不断重新创建相同的能力。

社区在不断改进项目能力，新功能有时容易被忽视。在 [v0.63.0 版本](https://github.com/open-telemetry/opentelemetry-collector/releases/tag/v0.63.0)中，[OTel Collector](https://opentelemetry.io/docs/collector/) 通过一个名为 [HTTP Check Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/httpcheckreceiver?from_branch=main) 的 receiver 增加了对合成 HTTP 检查的支持。该组件通过 HTTP 或 HTTPS 发送请求，并产生指标来记录请求耗时和返回的状态码。现在你可以在你偏好的环境中部署 agent 来测试公共或私有端点，无需在防火墙中放行 IP 白名单，并可以像其他 OTel 数据一样在偏好的目标之间迁移这些测试。

## 部署你的首个 OTel 合成 ping 测试

开始使用 OTel 合成测试很简单。像往常一样配置 Collector，并添加 HTTP Check receiver，指定你选择的端点、HTTP 方法和采集间隔。下面是一份基础的 Collector 配置，供你入门。目前尚不支持发送请求体，但你仍可在各类请求中发送自定义 header。

```yaml
receivers:
  httpcheck:
    targets:
      - endpoint: https://api.restful-api.dev/objects
        method: GET
      - endpoint: https://httpbin.org/delete
        method: DELETE
      - endpoint: https://httpbin.org/post
        method: POST
        headers:
          test-key: 'test-123'
    collection_interval: 10s

exporters:
  #你选择的 exporter

processors:
  batch:

service:
  pipelines:
    metrics:
      receivers: [httpcheck]
      processors: [batch]
      #exporters: [your-exporter]
```

> 💡 **译注**：上述配置体现了 Collector pipeline 的典型结构——`receivers` 负责接收/拉取数据，`processors` 负责批处理/转换，`exporters` 负责将数据发送到后端，再由 `service.pipelines` 把这些组件串联成一条数据流水线。

## 合成测试输出

该 receiver 默认生成 3 个指标：`httpcheck.duration`、`httpcheck.status` 和 `httpcheck.error`。这些指标可用于可视化或定义告警。如果没有错误发生，`httpcheck.error` 图表将不会被填充。下面是 `httpcheck.duration` 和 `httpcheck.status` 指标的一些示例截图。

### 时延检查

![合成时延检查结果](httpcheck-duration.png '合成时延检查结果')

### 状态检查

![合成状态检查结果](httpcheck-status.png '合成状态检查结果')

## 接下来？

合成测试是 OTel 一项令人兴奋的新能力，社区希望随时间不断演进它。如果你对新的合成能力有任何具体需求，欢迎在 [opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/) 仓库为 HTTP Check receiver 开 issue，或者直接开 PR 自行添加能力。所有贡献和反馈都欢迎并令人感激。

对于更复杂的基于浏览器的测试，[Selenium 项目](https://www.selenium.dev/documentation/grid/advanced_features/observability/)提供了原生的 OpenTelemetry 集成。我希望随后能写一篇关于如何利用这些数据的后续博客。

未来我希望看到我们增加对自定义请求体的支持，或摄入来自其他复杂浏览器测试框架（例如 [Playwright](https://playwright.dev/)）的结果。祝测试愉快！

---

## 总结

**关键结论**

- 合成测试是可观测性工具箱的重要组成部分，可用于测量应用 SLA、监控不同地理位置的端点、模拟用户浏览网页或在客户遇到问题前发现部署后的错误
- 验证服务可用性和响应时间
- 在真实用户受影响前发现问题

**行文脉络**

- 部署你的首个 OTel 合成 ping 测试
- 合成测试输出
- 接下来？

*（本段由正文结构与核心要点自动整理。）*
