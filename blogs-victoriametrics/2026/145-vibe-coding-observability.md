# 用 VictoriaMetrics Stack 与 OpenTelemetry 观测 Vibe Coding 工具

> 原文标题：Vibe coding tools observability with VictoriaMetrics Stack and OpenTelemetry
> 原文链接：https://victoriametrics.com/blog/vibe-coding-observability/
> 发布日期：2026-01-09

---


## 核心要点

- metrics 的默认导出间隔是 60 秒，logs 是 5 秒
- VictoriaMetrics Stack 为所有可观测性信号提供了一套完整、统一的后端
- 这三个组件都通过 OpenTelemetry 协议（OTLP）接收数据， 因此任何支持 OTLP 的工具都可以直接把遥测发过来，无需定制集成
- Anthropic 的 Claude Code 对 metrics 与 events（logs）都提供了完整的 OpenTelemetry 支持
- 但当这些工具成为开发流程中不可或缺的一环之后，一个关键问题浮现出来： 我们如何理解它们内部到底发生了什么？

## 导读

metrics 的默认导出间隔是 60 秒，logs 是 5 秒；VictoriaMetrics Stack 为所有可观测性信号提供了一套完整、统一的后端；这三个组件都通过 OpenTelemetry 协议（OTLP）接收数据， 因此任何支持 OTLP 的工具都可以直接把遥测发过来，无需定制集成。全文分 4 个小节展开。

---

## 引言

AI 驱动的编程助手已经改变了开发者写软件的方式。
Claude Code、OpenAI Codex、Gemini CLI、Qwen Code、OpenCode 这类工具带来了很多人称之为 “vibe coding” 的新范式——
用户只描述意图，具体实现细节交给 AI Agent 处理。

但当这些工具成为开发流程中不可或缺的一环之后，一个关键问题浮现出来：
**我们如何理解它们内部到底发生了什么？**

无论你是关注 token 用量与成本的个人开发者、优化资源使用的团队负责人，还是落实合规与治理策略的企业管理员，可观测性都很重要。

好消息是，如今主流的 vibe coding 工具都支持 [OpenTelemetry](https://opentelemetry.io/)——
这个与厂商无关的遥测数据行业标准。
再配合开源的 **VictoriaMetrics Observability Stack**，
你就能搭出一套强大且高性价比的监控方案，
深入洞察 AI 辅助的开发流程。

> 💡 **译注**：OpenTelemetry（简称 OTel）提供了统一的三类信号（signal）：metrics、logs、traces，以及统一的传输协议 OTLP。工具只要支持 OTLP，就能把数据发给任何兼容后端，无需为每个后端单独写集成代码。

在我的上一篇文章
**[《AI Agents Observability with OpenTelemetry and the VictoriaMetrics Stack》](https://victoriametrics.com/blog/ai-agents-observability/)** 中，
我介绍了用自动插桩库监控 AI Agent 的基础知识。
今天我想聚焦在命令行形式的 vibe coding 工具上，看看如何为它们配置可观测性，
以及它们开箱即用提供了哪些丰富的遥测数据。

### 为什么需要可观测性

为 AI Agent 做可观测性是值得投入的，原因如下：

- **成本管理**：
  AI 编程助手每次交互都在消耗 token，成本会迅速累积。
  了解自己的 token 使用模式，有助于优化 prompt、选择合适的模型，避免预算上的“惊喜”。
- **性能洞察**：
  某些类型的任务是否比预期耗时更久？
  API 延迟是否存在影响你工作流的规律？
  理解这些动态能让你工作得更高效。
- **用量分析**：
  开发者最常用哪些功能？工具在项目间的采用情况有何差异？
  这些数据能为团队在培训投入与工作流改进上提供依据。
- **调试与排障**：
  出问题时，详细记录“发生了什么”的日志与 trace 能帮你快速定位根因。
- **合规与治理**：
  企业环境要求对 AI 工具的使用留有审计轨迹，包括发送了哪些 prompt、
  做了哪些修改、以及是谁做的。

### VictoriaMetrics Stack

VictoriaMetrics Stack 为所有可观测性信号提供了一套完整、统一的后端：

- **[VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/)**：
  高性能的时序 metrics 存储与查询，原生支持 OpenTelemetry。
- **[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/)**：
  高效的日志存储与分析，配备强大的[查询语言](https://docs.victoriametrics.com/victorialogs/logsql/)。
- **[VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)**：
  分布式 trace 存储，用于可视化完整的请求链路。

这三个组件都通过 OpenTelemetry 协议（OTLP）接收数据，
因此任何支持 OTLP 的工具都可以直接把遥测发过来，无需定制集成。

下图示意三类信号从 vibe coding 工具到可视化层的完整链路：

```
┌──────────────────────┐          ┌──────────────────────┐          ┌──────────────────────┐
│ Claude Code          │          │ otel-collector       │          │ VictoriaMetrics      │
│ OpenAI Codex         │          │  · receiver          │          │  (metrics)           │
│ Gemini CLI           │          │  · processor         │          │ VictoriaLogs         │
│ Qwen Code            │──OTLP───▶│  · exporter          │──OTLP───▶│  (logs)              │
│ OpenCode             │          │                      │          │ VictoriaTraces       │
│                      │          │                      │          │  (traces)            │
└──────────────────────┘          └──────────────────────┘          └───────────┬──────────┘
                                                                                │
                                                                                │   MetricsQL / LogsQL / TraceQL
                                                                                │
                                                                      ┌─────────┴──────────┐
                                                                      │ Grafana            │
                                                                      └────────────────────┘
```

各工具默认导出哪些信号并不一致，下图对比四款已实测可用的工具（OpenCode 目前尚未跑通）：

```
┌──────────────┬─────────┬────────┬────────┐
│ tool         │ metrics │ logs   │ traces │
├──────────────┼─────────┼────────┼────────┤
│ Claude Code  │    ✓    │   ✓    │   ✗    │
│ OpenAI Codex │    ✗    │   ✓    │   ✓    │
│ Gemini CLI   │    ✓    │   ✓    │   ✗    │
│ Qwen Code    │    ✓    │   ✓    │   ✗    │
└──────────────┴─────────┴────────┴────────┘
```

快速搭建指引（包括 Docker Compose 与 Helm 配置）
请参考我**[上一篇关于 AI Agent 可观测性的文章](https://victoriametrics.com/blog/ai-agents-observability/#environment-setup)**。

最省事的起步方式是在 **[VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)** 中创建部署。
托管版 VictoriaMetrics 现在已经可用，托管版 VictoriaLogs 的支持也即将推出。
如果你想做 PoC，请[联系我们](https://victoriametrics.com/contact-us/)。
否则，你也可以直接[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp) 免费试用（无需信用卡）。

## 逐个工具配置

接下来看看如何把每个 vibe coding 工具的遥测发送到 VictoriaMetrics Stack。

### Claude Code

本节基于 [Claude Code 官方文档](https://code.claude.com/docs/en/monitoring-usage)
（与其他工具不同，Claude Code 在这个主题上的文档写得非常好）。

Anthropic 的 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 对 metrics 与 events（logs）都提供了完整的 OpenTelemetry 支持。
遥测系统是选择性开启的，并且在设计上考虑了隐私——
敏感信息绝不会包含在遥测数据中，用户 prompt 默认被脱敏。

#### 快速开始配置

要在 Claude Code 中启用遥测，设置以下环境变量：

```
# Enable telemetry collection
export CLAUDE_CODE_ENABLE_TELEMETRY=1
# Enable cumulative counters instead of delta counters because VictoriaMetrics does not support delta
export OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=cumulative

# Configure exporters for metrics and logs
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp

# Set the OTEL collector endpoint and protocol
export OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
export OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318 # your OpenTelemetry collector endpoint

# Run Claude Code
claude
```

记得把 collector 端点换成你自己的。例如所有组件都部署在本地时，可以用：

```
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
```

metrics 的默认导出间隔是 60 秒，logs 是 5 秒。
在初次配置和调试阶段，你可能希望缩短间隔：

```
export OTEL_METRIC_EXPORT_INTERVAL=10000  # 10 seconds
export OTEL_LOGS_EXPORT_INTERVAL=5000     # 5 seconds
```

它还按照 [OpenTelemetry 规范](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/protocol/exporter.md#configuration-options)
支持更多高级配置项。

> 💡 **译注**：`OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=cumulative` 指的是 Counter 的累加语义：cumulative 表示上报“从进程启动至今的累计值”，delta 表示上报“本周期内的增量”。VictoriaMetrics 只接受 cumulative，所以这里必须显式切换，否则 SDK 默认的 delta 会导致指标异常。

#### 面向团队的集中管理配置

对于希望集中管控的组织，Claude Code 支持 managed settings 文件。
创建一个配置文件，通过 MDM 或其他设备管理工具分发下去：

```
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "https://otel-collector.company.com:4318",
    "OTEL_EXPORTER_OTLP_HEADERS": "Authorization=Bearer company-token"
  }
}
```

managed settings 中的环境变量优先级很高，个人用户无法覆盖，
从而保证整个组织的遥测采集方式保持一致。

#### 多团队组织支持

拥有多个团队的组织可以添加自定义属性来切分遥测数据：

```
export OTEL_RESOURCE_ATTRIBUTES="env=production,department=engineering,team.id=platform"
```

这些属性会出现在所有 metrics 与 events 上，让你能在仪表盘里按团队、部门或环境过滤。

#### Cardinality 控制

Claude Code 提供了一些环境变量来控制哪些属性会被包含进 metrics：

| 环境变量 | 说明 | 默认值 |
| --- | --- | --- |
| `OTEL_METRICS_INCLUDE_SESSION_ID` | 是否包含 `session.id` 属性 | `true` |
| `OTEL_METRICS_INCLUDE_VERSION` | 是否包含 `app.version` 属性 | `false` |
| `OTEL_METRICS_INCLUDE_ACCOUNT_UUID` | 是否包含 `user.account_uuid` 属性 | `true` |

> 💡 **译注**：cardinality（基数）指某个 metric 在 label/attribute 组合维度上的时间序列数量。像 `session.id`、`user.account_uuid` 这种几乎每个用户、每次会话都不同的属性，会把一条 metric 放大成成千上万条 series，直接推高内存与存储开销。基数越低性能越好、存储越省，但分析时的粒度也越粗。

#### 可用 Metrics

Claude Code 导出的 metric 相当丰富：

| Metric 名称 | 说明 | 属性 |
| --- | --- | --- |
| `claude_code.session.count` | 启动的会话数 | 标准属性 |
| `claude_code.token.usage` | 使用的 token 数 | `type`（`input` / `output` / `cacheRead` / `cacheCreation`）、`model` |
| `claude_code.cost.usage` | 估算成本（USD） | `model` |
| `claude_code.lines_of_code.count` | 修改的代码行数 | `type`（`added` / `removed`） |
| `claude_code.active_time.total` | 活跃时长（秒） | 标准属性 |
| `claude_code.commit.count` | 创建的 Git commit 数 | 标准属性 |
| `claude_code.pull_request.count` | 创建的 PR 数 | 标准属性 |
| `claude_code.code_edit_tool.decision` | 工具权限决策 | `tool`、`decision`、`language` |

#### 可用 Events

除了 metrics，Claude Code 还通过 OpenTelemetry logs 协议导出详细的事件：

| Event 名称 | 说明 | 关键属性 |
| --- | --- | --- |
| `claude_code.user_prompt` | 提交了用户 prompt | `prompt_length`、`prompt`（默认脱敏） |
| `claude_code.tool_result` | 工具执行完成 | `tool_name`、`success`、`error`、`duration_ms`、`decision`（`accept` / `reject`）、`source`（`config` / `user_permanent` / `user_temporary` / `user_abort` / `user_reject`）、`tool_parameters` |
| `claude_code.api_request` | 向 Claude 发起 API 请求 | `model`、`cost_usd`、`duration_ms`、`input_tokens`、`output_tokens`、`cache_read_tokens`、`cache_creation_tokens` |
| `claude_code.api_error` | API 请求失败 | `model`、`error`、`status_code`、`duration_ms`、`attempt` |
| `claude_code.tool_decision` | 做出了工具权限决策 | `tool_name`、`decision`、`source`（`config` / `user_permanent` / `user_temporary` / `user_abort` / `user_reject`） |

要启用用户 prompt 记录（前提是你的合规要求允许）：

```
export OTEL_LOG_USER_PROMPTS=1
```

### OpenAI Codex

本节基于 [OpenAI Codex 官方文档](https://developers.openai.com/codex/config-advanced#observability-and-telemetry)
以及 [Codex CLI 源码](https://github.com/openai/codex)。

[OpenAI Codex](https://github.com/openai/codex) 提供 logs 与 traces 的 OpenTelemetry 导出，用于追踪运行过程，
包括 API 请求、流式事件、prompt、工具审批与结果。
和 Claude Code 一样，遥测默认关闭，需要显式开启。

Codex 使用位于 `~/.codex/config.toml` 的 TOML 配置文件。

添加一个 `[otel]` 段来启用遥测：

```
[otel]
environment = "production"  # defaults to "dev"
log_user_prompt = false     # redact user prompts unless explicitly enabled

# Enable events (logs)
[otel.exporter.otlp-http]
endpoint = "http://otel-collector:4318/v1/logs" # your OpenTelemetry collector endpoint
protocol = "binary"

# Enable traces
[otel.trace_exporter.otlp-http]
endpoint = "http://otel-collector:4318/v1/traces" # your OpenTelemetry collector endpoint
protocol = "binary"
```

记得把 collector 端点替换成你自己的。

Codex 目前导出 logs 与 traces，但不导出 metrics。若需要 metrics，只能从日志数据中自行派生。

你也可以用标准的 OpenTelemetry 环境变量来配置 exporter。
例如，拥有多个团队的组织可以添加自定义属性来切分遥测数据：

```
export OTEL_RESOURCE_ATTRIBUTES="env=production,department=engineering,team.id=platform"
```

#### Event 元数据

Codex 会为每个导出的 OpenTelemetry 日志事件附带一组固定属性：

| 属性 | 说明 |
| --- | --- |
| `service.name` | 来源标识（与 `originator` 头相同）；默认为 `codex_cli_rs` |
| `env` | 来自 `[otel].environment` 的环境标签（默认 `dev`） |
| `event.timestamp` | 事件时间戳 |
| `event.name` | 事件名称（例如 `codex.api_request`） |
| `conversation.id` | 会话/线程标识 |
| `app.version` | Codex CLI 版本 |
| `terminal.type` | 终端类型 |
| `model` | 当前使用的模型名 |
| `slug` | 模型的可读标识 |
| `auth_mode` | 认证方式（可用时） |
| `user.account_id` | 用户账号 ID（可用时） |
| `user.email` | 用户邮箱（可用时） |

#### 可用 Events

启用遥测后，Codex 会发出以下类型的事件（以 OpenTelemetry logs 形式导出）。每个事件都包含上面的公共元数据，外加各自的事件属性：

| Event | 说明 | 附加属性 |
| --- | --- | --- |
| `codex.conversation_starts` | 会话开始 | `provider_name`、`reasoning_effort`（可选）、`reasoning_summary`、`context_window`（可选）、`max_output_tokens`（可选）、`auto_compact_token_limit`（可选）、`approval_policy`、`sandbox_policy`、`mcp_servers`（逗号分隔列表）、`active_profile`（可选） |
| `codex.api_request` | 对外 API 请求 | `attempt`、`duration_ms`、`http.response.status_code`（可选）、`error.message`（失败时） |
| `codex.sse_event` | 流式（SSE）事件 | `event.kind`、`duration_ms`、`error.message`（失败时）、`input_token_count`（仅响应）、`output_token_count`（仅响应）、`cached_token_count`（仅响应，可选）、`reasoning_token_count`（仅响应，可选）、`tool_token_count`（仅响应） |
| `codex.user_prompt` | 提交了用户 prompt | `prompt_length`、`prompt`（除非 `log_user_prompt = true`，否则脱敏） |
| `codex.tool_decision` | 工具审批决策 | `tool_name`、`call_id`、`decision`（`approved`、`approved_execpolicy_amendment`、`approved_for_session`、`denied` 或 `abort`）、`source`（`config` 或 `user`） |
| `codex.tool_result` | 工具调用结果 | `tool_name`、`call_id`（可选）、`arguments`（可选）、`duration_ms`、`success`（`"true"` 或 `"false"`）、`output` |

要为 `codex.user_prompt` 事件启用用户 prompt 记录（前提是你的合规要求允许），
需要在配置中把 `log_user_prompt` 参数设为 `true`。

### Google Gemini CLI

本节基于 [Google Gemini CLI 官方文档](https://geminicli.com/docs/cli/telemetry/#local-telemetry)。

[Gemini CLI](https://github.com/google-gemini/gemini-cli) 在 vibe coding 工具中提供了最完整的
OpenTelemetry 实现之一，
同时支持 metrics 与 logs，并遵循 [OpenTelemetry GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。

所有遥测行为都通过 `.gemini/settings.json` 控制：

```
{
  "telemetry": {
    "enabled": true,
    "target": "local",
    "otlpEndpoint": "http://otel-collector:4318",
    "otlpProtocol": "http",
    "logPrompts": false 
  }
}
```

记得把 collector 端点替换成你自己的。

环境变量可以覆盖这些设置：

| 配置项 | 环境变量 | 说明 | 默认值 |
| --- | --- | --- | --- |
| `enabled` | `GEMINI_TELEMETRY_ENABLED` | 启用/禁用遥测 | `false` |
| `target` | `GEMINI_TELEMETRY_TARGET` | `gcp` 或 `local` | `"local"` |
| `otlpEndpoint` | `GEMINI_TELEMETRY_OTLP_ENDPOINT` | Collector 端点 | `http://localhost:4317` |
| `otlpProtocol` | `GEMINI_TELEMETRY_OTLP_PROTOCOL` | `grpc` 或 `http` | `"grpc"` |
| `outfile` | `GEMINI_TELEMETRY_OUTFILE` | 将遥测写入文件 | - |
| `logPrompts` | `GEMINI_TELEMETRY_LOG_PROMPTS` | 在日志中包含 prompt | `true` |
| `useCollector` | `GEMINI_TELEMETRY_USE_COLLECTOR` | 使用外部 collector | `false` |

要启用用户 prompt 记录（前提是你的合规要求允许），
可以把 `logPrompts` 参数（或 `GEMINI_TELEMETRY_LOG_PROMPTS` 环境变量）设为 `true`。

#### 可用日志 Events

Gemini CLI 提供的遥测细节极为丰富，覆盖多个类别：

| Event | 说明 | 关键属性 |
| --- | --- | --- |
| `gemini_cli.config` | 启动配置 | `model`、`embedding_model`、`sandbox_enabled`、`approval_mode`、`mcp_servers`、`log_user_prompts_enabled`、`extensions`、`mcp_tools` |
| `gemini_cli.user_prompt` | 提交了用户 prompt | `prompt_length`、`prompt_id`、`prompt`、`auth_type` |
| `gemini_cli.tool_call` | 工具执行 | `function_name`、`duration_ms`、`success`、`decision`（`accept` / `reject` / `auto_accept` / `modify`）、`tool_type`、`error`、`error_type`、`prompt_id`、`mcp_server_name`、`extension_name`、`content_length` |
| `gemini_cli.tool_output_truncated` | 工具调用被截断 | `tool_name`、`original_content_length`、`truncated_content_length`、`threshold`、`lines`、`prompt_id` |
| `gemini_cli.smart_edit_strategy` | 选择了 Smart Edit 策略 | `strategy` |
| `gemini_cli.smart_edit_correction` | Smart Edit 修正结果 | `correction`（`success` / `failure`） |
| `gemini_cli.file_operation` | 文件操作 | `tool_name`、`operation`、`lines`、`mimetype`、`extension`、`programming_language` |
| `gemini_cli.api_request` | API 请求 | `model`、`prompt_id`、`request_text` |
| `gemini_cli.api_response` | API 响应 | `model`、`duration_ms`、`status_code`、`input_token_count`、`output_token_count`、`cached_content_token_count`、`thoughts_token_count`、`tool_token_count`、`total_token_count`、`prompt_id` |
| `gemini_cli.api_error` | API 错误 | `model`、`error`、`error_type`、`status_code`、`duration_ms`、`prompt_id` |
| `gemini_cli.slash_command` | 斜杠命令执行 | `command`、`subcommand`、`status`（`success` / `error`） |
| `gemini_cli.model_routing` | 模型路由决策 | `decision_model`、`routing_latency_ms`、`reasoning` |
| `gemini_cli.chat_compression` | 聊天上下文压缩 | `tokens_before`、`tokens_after` |
| `gemini_cli.conversation_finished` | 会话结束 | `approvalMode`、`turnCount` |
| `gemini_cli.next_speaker_check` | 判定下一个发言者 | `prompt_id`、`finish_reason`、`result` |
| `gemini_cli.flash_fallback` | 回退到 flash 模型 |  |
| `gemini_cli.ripgrep_fallback` | 文件搜索回退到 grep | `error` |
| `gemini_cli.web_fetch_fallback_attempt` | 尝试 web-fetch 回退 | `reason`（`private_ip`、`primary_failed`） |
| `gemini_cli.extension_install` | 安装了扩展 | `extension_name`、`extension_version`、`extension_source`、`status` |
| `gemini_cli.extension_uninstall` | 卸载了扩展 | `extension_name`、`status` |
| `gemini_cli.extension_enable` | 启用了扩展 | `extension_name`、`setting_scope` |
| `gemini_cli.extension_disable` | 禁用了扩展 | `extension_name`、`setting_scope` |
| `gemini_cli.extension_update` | 更新了扩展 | `extension_name`、`extension_version`、`extension_previous_version`、`extension_source`、`status` |
| `gemini_cli.agent.start` | Agent 运行开始 | `agent_id`、`agent_name` |
| `gemini_cli.agent.finish` | Agent 运行结束 | `agent_id`、`agent_name`、`duration_ms`、`turn_count`、`terminate_reason` |
| `gemini_cli.ide_connection` | IDE 伴随程序连接 | `connection_type` |

Gemini CLI 还会按 [OpenTelemetry GenAI 事件语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-events/)导出事件：

| Event | 说明 | 关键属性 |
| --- | --- | --- |
| `gen_ai.client.inference.operation.details` | 该事件提供关于 GenAI 操作的详细信息，与 OpenTelemetry GenAI 事件语义约定保持一致。 | `gen_ai.request.model`、`gen_ai.provider.name`、`gen_ai.operation.name`、`gen_ai.input.messages`、`gen_ai.output.messages`、`gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens`、`gen_ai.request.temperature`、`server.address`、`server.port` |

#### 可用 Metrics

| Metric | 类型 | 说明 | 关键属性 |
| --- | --- | --- | --- |
| `gemini_cli.session.count` | Counter | 启动的 CLI 会话数 |  |
| `gemini_cli.tool.call.count` | Counter | 按函数与成功与否统计的工具调用 | `function_name`、`success`、`decision`（`accept` / `reject` / `modify` / `auto_accept`）、`tool_type`（`mcp` / `native`） |
| `gemini_cli.tool.call.latency` | Histogram | 工具调用延迟 | `function_name` |
| `gemini_cli.api.request.count` | Counter | 按模型与状态统计的 API 请求 | `model`、`status_code`、`error_type` |
| `gemini_cli.api.request.latency` | Histogram | API 请求延迟 | `model` |
| `gemini_cli.token.usage` | Counter | 按模型与类型统计的 token | `model`、`type`（`input` / `output` / `thought` / `cache` / `tool`） |
| `gemini_cli.file.operation.count` | Counter | 文件操作 | `operation`（`create` / `read` / `update`）、`lines`、`mimetype`、`extension`、`programming_language` |
| `gemini_cli.lines.changed` | Counter | 新增/删除的代码行数 | `function_name`、`type`（`added` / `removed`） |
| `gemini_cli.chat_compression` | Counter | 统计聊天压缩操作次数 | `tokens_before`、`tokens_after` |
| `gemini_cli.chat.invalid_chunk.count` | Counter | 统计流中的无效 chunk 数 |  |
| `gemini_cli.chat.content_retry.count` | Counter | 统计因内容错误发生的重试 |  |
| `gemini_cli.chat.content_retry_failure.count` | Counter | 统计所有内容重试均失败的请求数 |  |
| `gemini_cli.slash_command.model.call_count` | Counter | 统计通过斜杠命令进行的模型选择 | `slash_command.model.model_name` |
| `gemini_cli.model_routing.latency` | Histogram | 模型路由决策延迟 | `routing.decision_model`、`routing.decision_source` |
| `gemini_cli.model_routing.failure.count` | Counter | 统计模型路由失败数 | `routing.decision_source`、`routing.error_message` |
| `gemini_cli.agent.run.count` | Counter | 统计 Agent 运行次数 | `agent_name`、`terminate_reason` |
| `gemini_cli.agent.duration` | Histogram | Agent 运行时长 | `agent_name` |
| `gemini_cli.agent.turns` | Histogram | 每次 Agent 运行的轮次 | `agent_name` |
| `gemini_cli.ui.flicker.count` | Counter | 统计发生闪烁的 UI 帧（渲染高度超过终端） |  |
| `gemini_cli.startup.duration` | Histogram | 按阶段统计的 CLI 启动时间 | `phase`、`details` |
| `gemini_cli.memory.usage` | Histogram | 内存使用 | `memory_type`（`heap_used` / `heap_total` / `external` / `rss`）、`component` |
| `gemini_cli.cpu.usage` | Histogram | CPU 使用率百分比 | `component` |
| `gemini_cli.tool.queue.depth` | Histogram | 执行队列中的工具数量 |  |
| `gemini_cli.tool.execution.breakdown` | Histogram | 按阶段拆分的工具耗时 | `function_name`、`phase`（`validation` / `preparation` / `execution` / `result_processing`） |
| `gemini_cli.api.request.breakdown` | Histogram | 按阶段拆分的 API 请求耗时 | `model`、`phase`（`request_preparation` / `network_latency` / `response_processing` / `token_processing`） |
| `gemini_cli.token.efficiency` | Histogram | token 效率指标 | `model`、`metric`、`context` |
| `gemini_cli.performance.score` | Histogram | 综合性能评分 | `category`、`baseline` |
| `gemini_cli.performance.regression` | Counter | 性能回归检测事件 | `metric`、`severity`（`low` / `medium` / `high`）、`current_value`、`baseline_value` |
| `gemini_cli.performance.regression.percentage_change` | Histogram | 检测到回归时相对基线的百分比变化 | `metric`、`severity`（`low` / `medium` / `high`）、`current_value`、`baseline_value` |
| `gemini_cli.performance.baseline.comparison` | Histogram | 与基线的比较 | `metric`、`severity`（`low` / `medium` / `high`）、`current_value`、`baseline_value` |

Gemini CLI 还会按 [OpenTelemetry GenAI 指标语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/)导出 metrics：

| Metric | 类型 | 说明 | 关键属性 |
| --- | --- | --- | --- |
| `gen_ai.client.token.usage` | Histogram | 每次操作使用的输入与输出 token 数 | `gen_ai.operation.name`、`gen_ai.provider.name`、`gen_ai.token.type`（`input` / `output`）、`gen_ai.request.model`、`gen_ai.response.model`、`server.address`、`server.port` |
| `gen_ai.client.operation.duration` | Histogram | GenAI 操作耗时（秒） | `gen_ai.operation.name`、`gen_ai.provider.name`、`gen_ai.request.model`、`gen_ai.response.model`、`server.address`、`server.port`、`error.type` |

### Qwen Code

本节基于 [Qwen Code 官方文档](https://github.com/QwenLM/qwen-code/blob/main/docs/developers/development/telemetry.md#local-telemetry)。

[Qwen Code](https://github.com/QwenLM/qwen-code) 的架构与 Gemini CLI 类似，
提供的 OpenTelemetry 支持也相当。

在 `~/.qwen/settings.json` 中配置遥测：

```
{
  "telemetry": {
    "enabled": true,
    "target": "local",
    "otlpEndpoint": "http://localhost:4318",
    "otlpProtocol": "http",
    "logPrompts": false
  }
}
```

记得把 collector 端点替换成你自己的。

Qwen Code 也支持通过 CLI 参数快速调整配置：

```
qwen-code \
  --telemetry \
  --telemetry-target local \
  --telemetry-otlp-endpoint http://otel-collector:4318 \
  --telemetry-otlp-protocol grpc
```

环境变量可以覆盖配置文件中的设置：

| 配置项 | 环境变量 | CLI 参数 | 默认值 |
| --- | --- | --- | --- |
| `enabled` | `QWEN_TELEMETRY_ENABLED` | `--telemetry` / `--no-telemetry` | `false` |
| `target` | `QWEN_TELEMETRY_TARGET` | `--telemetry-target` | `"local"` |
| `otlpEndpoint` | `QWEN_TELEMETRY_OTLP_ENDPOINT` | `--telemetry-otlp-endpoint` | `http://localhost:4317` |
| `otlpProtocol` | `QWEN_TELEMETRY_OTLP_PROTOCOL` | `--telemetry-otlp-protocol` | `"grpc"` |
| `outfile` | `QWEN_TELEMETRY_OUTFILE` | `--telemetry-outfile` | - |
| `logPrompts` | `QWEN_TELEMETRY_LOG_PROMPTS` | `--telemetry-log-prompts` | `false` |

要启用用户 prompt 记录（前提是你的合规要求允许），可以把 `logPrompts` 参数（或 `QWEN_TELEMETRY_LOG_PROMPTS` 环境变量）设为 `true`。

#### 可用日志 Events

Qwen Code 导出的事件带 `qwen-code.*` 前缀：

| Event | 说明 | 关键属性 |
| --- | --- | --- |
| `qwen-code.config` | 启动配置 | `model`、`embedding_model`、`sandbox_enabled`、`approval_mode`、`log_prompts_enabled`、`mcp_servers`、`core_tools_enabled` |
| `qwen-code.user_prompt` | 用户 prompt | `prompt`、`prompt_length`、`prompt_id`、`auth_type` |
| `qwen-code.tool_call` | 工具执行 | `function_name`、`duration_ms`、`success`、`decision`（`accept` / `reject` / `auto_accept` / `modify`）、`error`、`error_type`、`content_length` |
| `qwen-code.file_operation` | 文件操作 | `tool_name`、`operation`、`lines`、`programming_language`、`diff_stat`（`ai_added_lines` / `ai_removed_lines` / `user_added_lines` / `user_removed_lines`） |
| `qwen-code.api_request` | API 请求 | `model`、`request_text` |
| `qwen-code.api_error` | API 错误 | `model`、`error`、`error_type`、`status_code`、`duration_ms`、`auth_type` |
| `qwen-code.api_response` | API 响应 | `model`、`status_code`、`duration_ms`、`error`、`input_token_count`、`output_token_count`、`cached_content_token_count`、`thoughts_token_count`、`tool_token_count`、`response_text` |
| `qwen-code.tool_output_truncated` | 工具调用结果过大被截断 | `tool_name`、`original_content_length`、`truncated_content_length`、`threshold`、`lines`、`prompt_id` |
| `qwen-code.slash_command` | 斜杠命令执行 | `command`、`subcommand` |
| `qwen-code.extension_enable` | 启用了扩展 |  |
| `qwen-code.extension_install` | 安装了扩展 | `extension_name`、`extension_version`、`extension_source`、`status` |
| `qwen-code.extension_uninstall` | 卸载了扩展 |  |

#### 可用 Metrics

| Metric | 类型 | 说明 | 关键属性 |
| --- | --- | --- | --- |
| `qwen-code.session.count` | Counter | 启动的会话数 |  |
| `qwen-code.tool.call.count` | Counter | 工具调用 | `function_name`、`success`、`decision`（`accept` / `reject` / `modify`）、`tool_type`（`mcp` / `native`） |
| `qwen-code.tool.call.latency` | Histogram | 工具调用延迟 | `function_name`、`decision`（`accept` / `reject` / `modify`） |
| `qwen-code.api.request.count` | Counter | API 请求 | `model`、`status_code`、`error_type` |
| `qwen-code.api.request.latency` | Histogram | API 延迟 | `model` |
| `qwen-code.token.usage` | Counter | token 用量 | `model`、`type`（`input` / `output` / `thought` / `cache` / `tool`） |
| `qwen-code.file.operation.count` | Counter | 文件操作 | `operation`（`create` / `read` / `update`）、`lines`、`mimetype`、`extension`、`model_added_lines`、`model_removed_lines`、`user_added_lines`、`user_removed_lines`、`programming_language` |
| `qwen-code.chat_compression` | Counter | 聊天压缩事件 | `tokens_before`、`tokens_after` |

Qwen Code 的一个独特之处是文件操作中带有详细的 diff 统计，
包括 `ai_added_lines` / `model_added_lines`、`ai_removed_lines` / `model_removed_lines`、`user_added_lines` 以及 `user_removed_lines`。
这有助于你了解 AI 生成的代码有多少最终通过了人工评审。

### OpenCode

[OpenCode 的 release](https://github.com/anomalyco/opencode/releases/tag/v1.0.134) 宣布支持 OpenTelemetry，但遗憾的是，
我没能成功让 OpenCode 发出遥测。
这一点没有文档，而我能找到的方法对我都没生效。

尽管如此，OpenCode 依然是一款出色的工具，希望这项功能在未来能完整实现。

## 你能获得的洞察

当遥测数据流入 VictoriaMetrics Stack 之后，你就可以依靠 [MetricsQL](https://docs.victoriametrics.com/metricsql/) 处理 metrics、
用 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 处理 logs 与 traces，
构建有洞察力的仪表盘与查询，回答关于 AI 辅助开发流程的重要问题。

> 💡 **译注**：MetricsQL 是 VictoriaMetrics 对 PromQL 的向后兼容超集，补上了 PromQL 缺失的 rollup 函数与更灵活的查询能力；LogsQL 是 VictoriaLogs 的查询语言，语法风格与 MetricsQL 相近，支持对结构化字段做过滤与统计。VictoriaTraces 也提供兼容 Jaeger 与 TraceQL 的查询接口。

综观各类 vibe coding 工具，通常可以获得以下几类信息：

- **Token 用量与成本分析：**
  - 按模型、类型（input/output/cache）以及时间维度统计的 token 总消耗
  - 成本追踪（目前只有 Claude 直接暴露成本指标）
  - 缓存命中效率指标，用于优化 prompt 工程
- **生产力与效率：**
  - 会话数、用户数以及活跃时长追踪
  - 用户 prompt 分析（长度、频率）
  - 配置与策略使用情况（审批模式、沙箱设置）
  - 对话接近上限时的上下文压缩事件
- **工具使用与性能：**
  - 哪些工具被使用得最频繁
  - 工具执行的成功/失败率
  - 工具延迟
  - 权限决策模式（accept/reject/auto-accept）
  - MCP server 使用情况
- **API 健康度与排障：**
  - API 调用延迟与错误率
  - 带上下文的详细错误日志
  - 用于调试的请求/响应分析
- **团队用量切分：**
  - 按部门/团队的用量
  - 单个用户的分析
  - 多环境支持

### Grafana 仪表盘

我没有找到好用的公开仪表盘，于是决定自己做一套。

这些仪表盘发布在 [VictoriaMetrics-Community/vibe-coding-dashboards](https://github.com/VictoriaMetrics-Community/vibe-coding-dashboards) GitHub 仓库，以及 [Grafana dashboards](https://grafana.com/grafana/dashboards) 站点上。

- **Claude Code**
  - [仪表盘文件](https://github.com/VictoriaMetrics-Community/vibe-coding-dashboards/blob/main/claude_code_victoriastack.json)
  - [Grafana dashboards 页面](https://grafana.com/grafana/dashboards/24640-claude-code-victoriastack/)
- **OpenAI Codex**
  - [仪表盘文件](https://github.com/VictoriaMetrics-Community/vibe-coding-dashboards/blob/main/openai_codex_victoriastack.json)
  - [Grafana dashboards 页面](https://grafana.com/grafana/dashboards/24641-openai-codex-victoriastack/)
- **Google Gemini**
  - [仪表盘文件](https://github.com/VictoriaMetrics-Community/vibe-coding-dashboards/blob/main/gemini_cli_victoriastack.json)
  - [Grafana dashboards 页面](https://grafana.com/grafana/dashboards/24639-gemini-cli-victoriastack/)
- **Qwen Code**
  - [仪表盘文件](https://github.com/VictoriaMetrics-Community/vibe-coding-dashboards/blob/main/qwen_code_victoriastack.json)
  - [Grafana dashboards 页面](https://grafana.com/grafana/dashboards/24642-qwen-code-victoriastack/)

这些仪表盘包含大量信息，但当然无法覆盖所有需求。
如果你缺少某些信息或发现了错误，欢迎提交 pull request。
你也可以把仪表盘作为基础，按自己的具体需求与场景定制。

## 结语

AI 编程工具与现代可观测性标准的汇合，
为理解并优化我们的开发流程带来了令人兴奋的机会。
如今主流的 vibe coding 工具都会说 OpenTelemetry，而 VictoriaMetrics Stack
为存储与分析由此产生的遥测数据提供了高性价比、高性能的后端。

无论是追踪个人的 token 用量、管理团队成本，还是落实企业治理，
OpenTelemetry 与 VictoriaMetrics 的组合都能给你所需的可见性：

- 近实时的用量分析
- 性能与可靠性仪表盘
- 成本与 token 消耗监控
- 通过结构化的工具事件与 trace 做深度调试
- 高性价比、可扩展的可观测性后端
- 以及更多！

先从基础的 token 与成本追踪做起，再随着需求演进扩展到工具使用分析、
性能监控与生产力指标。
随着 AI 编程工具在软件开发中越来越核心，
你今天搭建的可观测性基础设施会持续为你带来回报。

Happy vibe coding!

---

## 总结

**关键结论**

- metrics 的默认导出间隔是 60 秒，logs 是 5 秒
- VictoriaMetrics Stack 为所有可观测性信号提供了一套完整、统一的后端
- 这三个组件都通过 OpenTelemetry 协议（OTLP）接收数据， 因此任何支持 OTLP 的工具都可以直接把遥测发过来，无需定制集成

**行文脉络**

- 引言
- 逐个工具配置
- 你能获得的洞察
- 结语

*（本段由正文结构与核心要点自动整理。）*
