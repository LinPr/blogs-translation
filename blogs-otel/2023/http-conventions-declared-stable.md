# HTTP 语义约定宣布稳定

> 原文标题：HTTP semantic conventions declared stable
> 原文链接：<https://opentelemetry.io/blog/2023/http-conventions-declared-stable/>
> 发布日期：2023 年

---

## 核心要点

- 这是从早期版本的重大进步，主要特性包括
- 互操作性：不同工具能理解相同数据
- 恶意或错误配置可导致基数爆炸
- 可移植性：更换后端无需修改仪器化代码
- 查询一致性：统一的属性名便于分析

## 导读

<!-- markdownlint-disable table-pipe-style table-column-count -->（全文分 4 个小节展开。）

---

今年早些时候，我们启动了一项使 HTTP 语义约定（semantic conventions）稳定化的工作。今天，我们自豪地宣布：HTTP 语义约定是**第一批**被宣布为**[稳定](https://opentelemetry.io/docs/specs/otel/document-status/)**的 OpenTelemetry 语义约定！首个稳定版本 [v1.23.0](https://github.com/open-telemetry/semantic-conventions/releases/tag/v1.23.0) 标志着相比早期版本的实质性进步，主要特性包括：

> 💡 **译注**：Semantic Conventions（语义约定）是 OpenTelemetry 为各类属性、指标定义的标准化命名与取值规范，使不同语言、不同库产生的遥测数据可互通可比。"稳定"（stable）意味着 API/约定已最终定稿，后续不会有破坏性变更，可安全用于生产。

- 源于[与 Elastic Common Schema 的融合](https://opentelemetry.io/blog/2023/ecs-otel-semconv-convergence/)的增强，例如：
  - `url.*` 命名空间，未来可被非 HTTP 语义约定复用
  - 用 `client.*` 和 `server.*` 替换 `net.peer.*` 和 `net.host.*` 命名空间，其优势在于：
    - 对 logs 更友好，因为 logs 没有 span kind 来指示哪一端是 peer、哪一端是 host
    - 简化了客户端与服务端遥测之间的关联（例如可以直接在 `server.address` 上做 join，而不必在 `net.peer.addr` == `net.host.addr` 处做 join）
    - 与 `network.*` 命名空间实现了清晰分离，后者现在仅用于底层网络属性
  - 在使用 `http.request.*` 和 `http.response.*` 命名空间方面更加一致
- 通过将指标单位标准化为秒，提高了与 Prometheus 的一致性。
- 通过省略不太有用的属性，简化了属性采集，降低了遥测采集、处理和存储成本。
- 澄清了默认值的定义，消除了属性缺失时的歧义。
- HTTP 指标不再容易受到基数爆炸（cardinality explosion）的影响
  - `http.request.method` 被限制为一组（可配置的）已知方法
  - `server.address` 和 `server.port`（受 `Host` 头影响）现在在 HTTP 指标上为 Opt-In（可选启用）

> 💡 **译注**：Cardity Explosion（基数爆炸）指指标标签组合数失控增长，会导致存储与查询成本飙升。Opt-In 表示该属性默认不采集，需用户显式开启。

## 迁移计划

由于修改数量众多且受影响的用户群体庞大，我们要求 OpenTelemetry 发布的现有 HTTP 插桩实现一套迁移计划，帮助用户过渡到稳定的 HTTP 语义约定。我们打算在稳定其他语义约定时采用类似策略。

具体来说，当 OpenTelemetry 发布的现有 HTTP 插桩更新到稳定的 HTTP 语义约定时，它们：

- 需要在现有主版本中引入环境变量 `OTEL_SEMCONV_STABILITY_OPT_IN`，该变量接受：
  - `http` —— 发射稳定的 HTTP 和网络约定，并停止发射该插桩之前发射的旧版 HTTP 和网络约定。
  - `http/dup` —— 同时发射旧版和稳定的 HTTP 和网络约定，允许稳定语义约定的分阶段推出。
  - 默认行为（即未设置上述任一值时）是继续发射该插桩之前发射的旧版 HTTP 和网络约定。
- 需要在开始同时发射两套约定后，至少维护（最低限度地打安全补丁）现有主版本六个月。
- 可以在下一个主版本中移除该环境变量，仅发射稳定的 HTTP 和网络约定。

## 变更摘要

本节总结 HTTP 语义约定从 [v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/trace/semantic_conventions/http.md) 到 [v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/)的变更。

### HTTP 客户端和服务端 span 的通用属性

<!-- prettier-ignore-start -->
| 变更 | 说明 |
| --- | --- |
| `http.method` &rarr; `http.request.method` | 默认仅捕获 9 种常见 HTTP 方法（可配置）外加 `_OTHER` |
| `http.status_code` &rarr; `http.response.status_code` |  |
| `http.request.header.<key>` | &bullet; `<key>` 中连字符（`"-"`）到下划线（`"_"`）的归一化已被移除<br>&bullet; 在 HTTP 服务端 span 上：现在必须提供给采样器 |
| `http.response.header.<key>` | `<key>` 中连字符（`"-"`）到下划线（`"_"`）的归一化已被移除 |
| `http.request_content_length` &rarr; `http.request.body.size` | &bullet; Recommended &rarr; Opt-In<br>&bullet; _尚未标记为稳定_ |
| `http.response_content_length` &rarr; `http.response.body.size` | &bullet; Recommended &rarr; Opt-In<br>&bullet; _尚未标记为稳定_ |
| `user_agent.original` | &bullet; 在 HTTP 客户端 span 上：Recommended &rarr; Opt-In<br>&bullet; 在 HTTP 服务端 span 上：现在必须提供给采样器<br>&bullet; 若从 <= v1.18.0 迁移请参见说明 |
| `net.protocol.name` &rarr; `network.protocol.name` | Recommended &rarr; 当不为 `http` 且设置了 `network.protocol.version` 时 Conditionally required |
| `net.protocol.version` &rarr; `network.protocol.version` | &bullet; 示例修正：`2.0` &rarr; `2`、`3.0` &rarr; `3`<br>&bullet; 若从 <= v1.19.0 迁移请参见说明 |
| `net.sock.family` | 已移除 |
| `net.sock.peer.addr` &rarr; `network.peer.address` | 在 HTTP 服务端 span 上：若 `http.client_ip` 未知，则同时 `net.sock.peer.addr` &rarr; `client.address`；`client.address` 必须提供给采样器 |
| `net.sock.peer.port` &rarr; `network.peer.port` | 即使与 `server.port` 相同也会捕获 |
| `net.sock.peer.name` | 已移除 |
| 新增：`http.request.method_original` | 仅在 `http.request.method` 为 `_OTHER` 时捕获 |
| 新增：`error.type` | 新增 |
<!-- prettier-ignore-end -->

参考：

- [通用属性 v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/trace/semantic_conventions/http.md#common-attributes)
- [通用属性 v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/http-spans.md#common-attributes)

### HTTP 客户端 span 属性

<style>
.ot-table-first-col-50 th:first-child { width: 50%; }
</style>

<!-- prettier-ignore-start -->
| 变更 | 说明 |
| --- | --- |
| `http.url` &rarr; `url.full` | |
| `http.resend_count` &rarr; `http.request.resend_count` | |
| `net.peer.name` &rarr; `server.address` | |
| `net.peer.port` &rarr; `server.port` | 即使与 scheme 的默认端口相同也会捕获 |
<!-- prettier-ignore-end -->

参考：

- [HTTP 客户端 span 属性 v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/trace/semantic_conventions/http.md#http-client)
- [HTTP 客户端 span 属性 v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/http-spans.md#http-client)

### HTTP 服务端 span 属性

<!-- prettier-ignore-start -->
| 变更 | 说明 |
| --- | --- |
| `http.route` | 无变更 |
| `http.target` &rarr; `url.path` 和 `url.query` | 拆分为两个独立属性 |
| `http.scheme` &rarr; `url.scheme` | 现在考虑 [X-Forwarded-Proto][]、[Forwarded#proto][] 头 |
| `http.client_ip` &rarr; `client.address` | 若 `http.client_ip` 未知（即没有 [X-Forwarded-For][]、[Forwarded#for][] 头），则 `net.sock.peer.addr` &rarr; `client.address`；现在必须提供给采样器 |
| `net.host.name` &rarr; `server.address` | 现在仅基于 [Host][Host header]、[:authority][HTTP/2 authority]、[X-Forwarded-Host][]、[Forwarded#host][] 头 |
| `net.host.port` &rarr; `server.port` | 现在仅基于 [Host][Host header]、[:authority][HTTP/2 authority]、[X-Forwarded-Host][X-Forwarded-Host]、[Forwarded#host][] 头 |
{.ot-table-first-col-50}
<!-- prettier-ignore-end -->

参考：

- [HTTP 服务端 span 属性 v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/trace/semantic_conventions/http.md#http-server)
- [HTTP 服务端 span 属性 v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/http-spans.md#http-server)

### HTTP 客户端和服务端 span 名称

当 `{http.method}` 为 `_OTHER` 时，span 名称中的 `{http.method}` 部分被替换为 `HTTP`。

若从 `<= v1.17.0` 迁移请参见说明。

参考：

- [HTTP 客户端和服务端 span 名称 v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/trace/semantic_conventions/http.md#name)
- [HTTP 客户端和服务端 span 名称 v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/http-spans.md#name)

### HTTP 客户端耗时指标

指标变更：

- **名称**：`http.client.duration` &rarr; `http.client.request.duration`
- **单位**：`ms` &rarr; `s`
- **描述**：`Measures the duration of inbound HTTP requests.` &rarr; `Duration of HTTP server requests.`
- **直方图桶边界**：边界更新以反映从毫秒到秒的变化，并移除了零桶边界
- **属性**：见下表

<!-- prettier-ignore-start -->
| 属性变更 | 说明 |
| --- | --- |
| `http.method` &rarr; `http.request.method` | 默认仅捕获 9 种常见 HTTP 方法外加 `_OTHER` |
| `http.status_code` &rarr; `http.response.status_code` |  |
| `net.peer.name` &rarr; `server.address` |  |
| `net.peer.port` &rarr; `server.port` | 即使与 scheme 的默认端口相同也会捕获 |
| `net.sock.peer.addr` | 已移除 |
| `net.protocol.name` &rarr; `network.protocol.name` | Recommended &rarr; 当不为 `http` 且设置了 `network.protocol.version` 时 Conditionally required |
| `net.protocol.version` &rarr; `network.protocol.version` | 示例修正：`2.0` &rarr; `2`、`3.0` &rarr; `3`；若从 `<= v1.19.0` 迁移请参见说明 |
| 新增：`error.type` | 新增 |
<!-- prettier-ignore-end -->

参考：

- [指标 `http.client.duration` v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/metrics/semantic_conventions/http-metrics.md#metric-httpclientduration)
- [指标 `http.client.request.duration` v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.23.0/docs/http/http-metrics.md#metric-httpclientrequestduration)

### HTTP 服务端耗时指标

指标变更：

- **名称**：`http.server.duration` &rarr; `http.server.request.duration`
- **单位**：`ms` &rarr; `s`
- **描述**：`Measures the duration of inbound HTTP requests.` &rarr; `Duration of HTTP server requests.`
- **直方图桶边界**：边界更新以反映从毫秒到秒的变化，并移除了零桶边界
- **属性**：见下表

<!-- prettier-ignore-start -->
| 属性变更 | 说明 |
| --- | --- |
| `http.route` | 无变更 |
| `http.method` → `http.request.method` | 默认仅捕获 9 种常见 HTTP 方法外加 `_OTHER` |
| `http.status_code` → `http.response.status_code` |  |
| `http.scheme` → `url.scheme` | 现在考虑 [`X-Forwarded-Proto` span][X-Forwarded-Proto]、[`Forwarded#proto` span][Forwarded#proto] 头 |
| `net.protocol.name` → `network.protocol.name` | Recommended → 当不为 `http` 且设置了 `network.protocol.version` 时 Conditionally required |
| `net.protocol.version` → `network.protocol.version` | 示例修正：`2.0` → `2`、`3.0` → `3`；若从 `<= v1.19.0` 迁移请参见说明 |
| `net.host.name` → `server.address` | &bullet; Recommended → Opt-In（因基于 HTTP 头存在高基数风险）<br>&bullet; 现在仅基于 [`Host` span][Host header]、[`:authority` span][HTTP/2 authority]、[`X-Forwarded-Host` span][X-Forwarded-Host]、[`Forwarded#host` span][Forwarded#host] 头 |
| `net.host.port` → `server.port` | &bullet; Recommended → Opt-In（因基于 HTTP 头存在高基数风险）<br>&bullet; 现在仅基于 [`Host` span][Host header]、[`:authority` span][HTTP/2 authority]、[`X-Forwarded-Host` span][X-Forwarded-Host]、[`Forwarded#host` span][Forwarded#host] 头 |
| 新增：`error.type` | 新增 |
{.ot-table-first-col-50}
<!-- prettier-ignore-end -->

参考：

- [指标 `http.server.duration` v1.20.0](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.20.0/specification/metrics/semantic_conventions/http-metrics.md#metric-httpserverduration)
- [指标 `http.server.request.duration` v1.23.0（稳定）](https://github.com/open-telemetry/semantic-conventions/blob/v1.22.0/docs/http/http-metrics.md#metric-httpserverrequestduration)

## 从早于 v1.20.0 的版本迁移？

### 从 `<= v1.19.0` 迁移

- `http.flavor` &rarr; `network.protocol.version`
  - 示例修正：`2.0` &rarr; `2`、`3.0` &rarr; `3`

### 从 `<= v1.18.0` 迁移

- `http.user_agent` &rarr; `user_agent.original`

### 从 `<= v1.17.0` 迁移

#### HTTP 服务端 span 名称

- 当 `http.route` 可用时：<br> `{http.route}` &rarr;
  `{summary} {http.route}`
- 当 `http.route` 不可用时：<br> `HTTP {http.method}` &rarr;
  `{summary}`

其中 `{summary}` 为 `{http.method}`，但当 `{http.method}` 为 `_OTHER` 时，`{summary}` 为 `HTTP`。

#### HTTP 客户端 span 名称

- `HTTP {http.method}` &rarr; `{summary}`

其中 `{summary}` 为 `{http.method}`，但当 `{http.method}` 为 `_OTHER` 时，`{summary}` 为 `HTTP`。

[Host header]: https://tools.ietf.org/html/rfc7230#section-5.4
[HTTP/2 authority]: https://tools.ietf.org/html/rfc9113#section-8.3.1
[Forwarded#for]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/Forwarded#for
[Forwarded#proto]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/Forwarded#proto
[Forwarded#host]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/Forwarded#host
[X-Forwarded-For]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/X-Forwarded-For
[X-Forwarded-Proto]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/X-Forwarded-Proto
[X-Forwarded-Host]:
  https://developer.mozilla.org/docs/Web/HTTP/Headers/X-Forwarded-Host

## 社区致谢

这是一项庞大的社区协作成果：感谢所有参与的人！特别感谢 [Liudmila Molkova](https://github.com/lmolkova) 分享她在 HTTP 领域的专业知识，在整个过程中推动了这项工作的每一步。

---

## 总结

**关键结论**

- 这是从早期版本的重大进步，主要特性包括
- 互操作性：不同工具能理解相同数据
- 恶意或错误配置可导致基数爆炸

**行文脉络**

- 迁移计划
- 变更摘要
- 从早于 v1.20.0 的版本迁移？
- 社区致谢

*（本段由正文结构与核心要点自动整理。）*
