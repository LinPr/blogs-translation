# Tyk API Gateway 的原生 OpenTelemetry 集成

> 原文标题：Tyk API Gateway's Native OpenTelemetry Integration
> 原文链接：<https://opentelemetry.io/blog/2023/tyk-api-gateway/>
> 发布日期：2023 年

---

## 核心要点

- 这为开发者和 API 平台团队提供了端到端的 API 流量可观测性，加速故障排查和问题解决
- 许多关键操作发生在网关层，包括速率限制、认证、缓存等导致请求未到达上游服务的情况
- Tyk 已弃用 OpenTracing 转而支持 OpenTelemetry，并计划未来利用 OTel 简化指标和日志的导出
- API 网关作为 API 的前线代理，在流量管理和安全方面扮演关键角色
- 在网关收集遥测数据提供了清晰的入口点和完整的 API 消费者旅程视图

## 导读

<a role="button" href="/blog/2023/integrations/" class="ot-integration-badge" title="Click to learn more" data-bs-toggle="tooltip" data-bs-title="Click to learn more"> <span class="ot-integration-badge__text">OTel integration!</span> <span class="ot-integration-badge__info"> <i class="fa-solid fa-circle-info"></i> </span> </a>（全文分 3 个小节展开。）

---

<a role="button"
  href="/blog/2023/integrations/"
  class="ot-integration-badge"
  title="Click to learn more"
  data-bs-toggle="tooltip" data-bs-title="Click to learn more">
  <span class="ot-integration-badge__text">OTel integration!</span>
  <span class="ot-integration-badge__info">
    <i class="fa-solid fa-circle-info"></i>
  </span>
</a>


我们很高兴地宣布，[Tyk API Gateway](https://github.com/TykTechnologies/tyk) 现已为 OpenTelemetry 提供一等支持，原生插桩直接内置于网关之中。借助 Tyk 的原生 OpenTelemetry 支持，开发者和 API 平台团队能够获得 API 流量的端到端可观测性，从而更快地进行问题排查和解决。

## 为什么选择 OpenTelemetry

API 网关作为 API 的前端代理，在 API 流量的管理和安全方面扮演着关键角色。在 API 网关层会发生大量关键操作。监控所有请求至关重要，包括那些因限流规则、认证问题或缓存机制而从未到达上游服务的请求。在 API 网关层收集遥测数据，提供了一个清晰的入口点和关于所有 API 消费者访问旅程的完整图景。

```
┌──────────┐      ┌────────────┐      ┌──────────┐      ┌────────────┐
│  客户端   │ ───▶ │ Tyk Gateway │ ───▶ │ 上游服务  │ ───▶ │  数据库等   │
└──────────┘      │  (限流/认证 │      └──────────┘      └────────────┘
                  │   /缓存)    │
                  └─────┬──────┘
                        │  OTLP (gRPC, 默认 localhost:4317)
                        ▼
                  ┌────────────┐
                  │  OTel       │
                  │ Collector   │
                  └─────┬──────┘
                        ▼
                  ┌────────────┐
                  │  Jaeger    │
                  │ /Tempo 等   │
                  └────────────┘
```

> 💡 **译注**：OTLP（OpenTelemetry Protocol）默认通过 gRPC 发送至 `localhost:4317`，也可使用 HTTP 协议发送至 `localhost:4318`。OTel Collector 负责接收、处理并导出遥测数据到后端（如 Jaeger、Tempo）。

在 OpenTelemetry 之前，Tyk Gateway 已经支持了 10 多种不同的 metrics、logs 和 traces 导出格式。维护这些支持需要大量工程资源。OpenTelemetry 简化了这一过程，提供了一种更高效、更标准化的遥测数据采集与导出方式。因此，我们的用户获得了将遥测数据传输到更广泛的[可观测性工具和厂商](https://opentelemetry.io/ecosystem/vendors/)的灵活性。

我们现已弃用对 OpenTracing 的支持，转而采用 OpenTelemetry 做分布式追踪，并计划在未来利用 OpenTelemetry 简化 metrics 和 logs 的导出。

## 如何将 Tyk 与 OpenTelemetry 集成

从 5.2 版本开始，[Tyk API Gateway 原生支持 OpenTelemetry 分布式追踪](https://tyk.io/docs/product-stack/tyk-gateway/advanced-configurations/distributed-tracing/open-telemetry/open-telemetry-overview/)。下面介绍如何配置、为单个 API 启用详细追踪，以及为自定义插件插桩。

### 在网关层启用 OpenTelemetry

编辑 Tyk Gateway 配置文件以启用 OpenTelemetry 支持，如下所示：

```json
{
  "opentelemetry": {
    "enabled": true
  }
}
```

你也可以通过设置对应环境变量来启用 OpenTelemetry：`TYK_GW_OPENTELEMETRY_ENABLED=TRUE`。

默认情况下，OpenTelemetry span 通过 gRPC 协议导出到 `localhost:4317`。更多配置选项和默认值请参阅[文档](https://tyk.io/docs/tyk-oss-gateway/configuration/#opentelemetry)。

Tyk 会导出两个 span：一个用于 API 调用的总耗时，另一个用于对上游服务的调用，如下面 Jaeger 的截图所示。

![Typ API Gateway distributed trace](<https://opentelemetry.io/blog/2023/tyk-api-gateway/tyk-api-gateway-opentelemetry-trace.png)

### 为单个 API 启用详细追踪

在网关层启用 OpenTelemetry 后，你可以灵活地为特定 API 激活详细追踪。只需调整对应的 API 定义，将 `detailed_tracing` 选项设为 `true` 或 `false` 即可。该设置的默认值为 `false`。使用此配置后，Tyk 将为 API 请求/响应生命周期中执行的每个中间件操作生成一个 span。这包括 API 版本校验、认证、授权、限流以及请求和响应转换等操作。

你可以在这里快速发现限流中间件报告的问题：

![Typ API Gateway distributed trace with middleware details](<https://opentelemetry.io/blog/2023/tyk-api-gateway/tyk-api-gateway-opentelemetry-trace-detail.png)

### 用 OpenTelemetry 为自定义插件插桩

Tyk 支持使用自定义插件（也称为自定义中间件）来扩展功能，使其成为一个高度灵活且可定制的 API 网关方案。这种可扩展性让开发者能够根据自己的特定需求定制 Tyk，无论是增强安全性、添加新的认证方式、集成第三方服务，还是实现自定义的请求/响应转换。

通过 OpenTelemetry SDK 或 Tyk 的 OpenTelemetry 库实现（Tyk 所有组件共享的 OpenTelemetry SDK 封装，方便复用）为自定义插件插桩，Tyk 用户可以获得更多关于自定义插件行为的洞察，从而更好地监控和更快地排查问题。更多信息请参阅 Tyk 文档：[OpenTelemetry Instrumentation in Go Plugins](https://tyk.io/docs/product-stack/tyk-gateway/advanced-configurations/plugins/otel-plugins/)。

## 下一步？

随着 [OTel Go metrics SDK 首个稳定版本发布](https://opentelemetry.io/blog/2023/otel-go-metrics-sdk-stable/)，我们将研究对 OpenTelemetry metrics 的支持。敬请关注更新，也欢迎随时[在 Tyk 社区分享反馈](https://community.tyk.io/)。

---

## 总结

**关键结论**

- 这为开发者和 API 平台团队提供了端到端的 API 流量可观测性，加速故障排查和问题解决
- 许多关键操作发生在网关层，包括速率限制、认证、缓存等导致请求未到达上游服务的情况
- Tyk 已弃用 OpenTracing 转而支持 OpenTelemetry，并计划未来利用 OTel 简化指标和日志的导出

**行文脉络**

- 为什么选择 OpenTelemetry
- 如何将 Tyk 与 OpenTelemetry 集成
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
