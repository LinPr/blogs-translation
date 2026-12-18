# OBI 为事件响应提供所需的请求上下文

> 原文标题：OBI Gives Incident Response the Request Context It Needs
> 原文链接：<https://opentelemetry.io/blog/2026/obi-http-header-enrichment/>
> 发布日期：文中未注明

---

## 核心要点

- 事件响应中，Trace 通常能告诉你"出了问题"，但难点在于快速弄清"谁受影响"和"为什么"
- 核心配置基于策略（policy）：默认排除所有 Header，显式包含需要的 Header，显式混淆敏感 Header
- 最佳之处：这是 OBI 自身的配置变更，无需重新构建或重新部署应用
- 启用或禁用此功能只需更新 OBI 配置并重新部署 OBI，应用无需改动

## 导读

当事件进行时，trace 通常能告诉你出了问题。更难的是快速弄清谁受影响、为什么受影响。（全文分 4 个小节展开。）

---

[OpenTelemetry eBPF Instrumentation (OBI)](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation)
[v0.7.0](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.7.0)
新增了 HTTP header 富化功能，使 span 能携带租户或用户细分等请求上下文。这类上下文往往恰好能帮你从
"错误率上升"缩小到"这仅限于一个客户群体"。

最棒的是：这只是 OBI 自身的配置变更。你无需重新构建或重新部署现有应用。

> 💡 **译注**：OBI（OpenTelemetry eBPF Instrumentation）基于 eBPF 技术，在内核层面对网络请求
> 进行零代码插桩；eBPF 允许在无需修改应用代码或重启进程的前提下动态注入探针，因此 header
> 富化只需改 OBI 配置即可生效。

## 为什么这在实践中重要

多数团队都经历过这种痛：trace 显示了延迟和失败，但没有足够的请求上下文在分诊时缩小范围。
Header 富化填补了这一空白，且无需改动应用代码。

本演示中，我们包含：

- `x-tenant-id`
- `x-user-segment`

并有意遮蔽：

- `authorization`

这既给响应者有用的调试上下文，又仍遮蔽敏感值。

## 配置变更

这是演示中使用的核心策略：

```yaml
ebpf:
  # 需要，以便捕获 header 用于富化。
  track_request_headers: true
  payload_extraction:
    http:
      enrichment:
        enabled: true
        policy:
          # 仅发出规则明确匹配的 header。
          default_action: exclude
          # 被遮蔽 header 的替换值。
          obfuscation_string: '***'
        rules:
          - action: include
            type: headers
            scope: all
            match:
              patterns: ['x-tenant-id', 'x-user-segment']
              case_sensitive: false
          - action: obfuscate
            type: headers
            scope: all
            match:
              patterns: ['authorization']
              case_sensitive: false
```

有两个小细节值得说明：`scope: all` 表示规则同时应用于请求和响应 header，
`case_sensitive: false` 避免因大小写差异而遗漏 header。

开启或关闭此功能只需更新 OBI 配置并重新部署 OBI。无需重新构建应用。

## 可视化演示

基线 trace（富化前）：span 中没有 header 属性。

![Jaeger 基线 trace，无富化 header](<https://opentelemetry.io/blog/2026/obi-http-header-enrichment/v0-6-0-baseline.png)

在 OBI v0.7.0 中开启富化后：span 现在包含请求 header 上下文。

![Jaeger trace，含富化的请求 header 属性](<https://opentelemetry.io/blog/2026/obi-http-header-enrichment/v0-7-0-header-enrichment.png)

注意，`authorization` 现在存在但已被遮蔽，而 `x-tenant-id` 和 `x-user-segment` 保持可见。

![Jaeger span 标签，展示被遮蔽的 authorization 和被包含的 tenant、segment header](<https://opentelemetry.io/blog/2026/obi-http-header-enrichment/v0-7-0-obfuscated-closeup.png)

现在可按富化属性（例如 `http.request.header.x-tenant-id`）过滤 trace，聚焦受影响群体。

![Jaeger trace 搜索，按富化的 header 属性过滤以用于租户分诊](<https://opentelemetry.io/blog/2026/obi-http-header-enrichment/v0-7-0-triage.png)

## 要点

OBI
[v0.7.0](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.7.0)
的 header 富化是一个实用的调试功能：它改善事件响应信号、保持策略显式，且只需更改 OBI 配置即可
上线（或回滚）。

已经在用 OBI？升级到 v0.7.0 并试试
[header 富化](https://opentelemetry.io/docs/zero-code/obi/configure/metrics-traces-attributes/#http-header-enrichment-for-spans)。

刚接触 OBI？从
[本文使用的演示](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/tree/b1f159092a3743464e53e78b16f0c4d817c47e02/examples/http-header-enrichment-demo)
开始，了解端到端示例。然后务必查看如何为你的应用
[开始使用 OBI](https://opentelemetry.io/docs/zero-code/obi/setup/)。

已经试过 header 富化了？告诉我们效果如何。在
[`#otel-ebpf-instrumentation` CNCF Slack 频道](https://cloud-native.slack.com/archives/C06DQ7S2YEP)
找到我们，或
[发起讨论](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/discussions)
分享有助于塑造未来版本的反馈。

---

## 总结

**关键结论**

- 事件响应中，Trace 通常能告诉你"出了问题"，但难点在于快速弄清"谁受影响"和"为什么"
- 核心配置基于策略（policy）：默认排除所有 Header，显式包含需要的 Header，显式混淆敏感 Header
- 最佳之处：这是 OBI 自身的配置变更，无需重新构建或重新部署应用

**行文脉络**

- 为什么这在实践中重要
- 配置变更
- 可视化演示
- 要点

*（本段由正文结构与核心要点自动整理。）*
