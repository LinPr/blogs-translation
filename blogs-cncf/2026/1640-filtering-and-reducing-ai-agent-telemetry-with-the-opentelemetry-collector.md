# 用 OpenTelemetry Collector 过滤与削减 AI agent 遥测

> 原文标题：Filtering and reducing AI agent telemetry with the OpenTelemetry Collector
> 原文链接：https://www.cncf.io/blog/2026/10/22/filtering-and-reducing-ai-agent-telemetry-with-the-opentelemetry-collector/
> 发布日期：2026-10-22
> 原文作者：Adnan Rahic，Bindplane by Dynatrace

---

## 核心要点

- 打开 Claude Code 的全部内容采集开关后，一次小任务（修两个测试、补几个边界测试）产出 **181 条遥测记录、289 KB JSON**，而真正需要的只是六个问题的答案。
- 治理手段全部落在 Collector 侧、用标准组件完成：`filter` 丢事件、`transform` 删字段/哈希/截断、`groupbyattrs` + 聚合把 **300 条时序压到 12 条**；日志与 trace 字节数各约减半，指标字节降幅最大。
- 日志：丢掉占约四分之一记录的 `api_request` 事件，删 6 个属性，对 `session.id` / `user.id` 做 SHA256 后只留 **16 位十六进制**（留满 64 位反而让日志变大）。
- 指标：靠 `batch/metrics_window`（2s）+ `groupbyattrs/compact` + 统一时间戳 + `aggregate_on_attributes("sum")`，在 `delta_to_cumulative` **之前**把多会话合并成同一组时序，优化后总量与原始路径误差 **< 0.5%**。
- Traces：不采样，只裁剪——丢掉成功的 `tool.execution` 子 span（省约 **1/5** 字节）、把 `content` / `output` / `diff` 截到 **512 字符**，span 一条不少，整体字节约减半。
- 用 raw / optimized 双管线跑同一份输入，靠 Collector 自监控的 `otelcol_exporter_enqueue_size_bytes` 把「省下多少」变成看板上两条可对比的曲线，而不是口头承诺。

## 导读

AI coding agent 的遥测一旦全开，就是一面文字墙：贵、且难以解读。这篇文章的立场是「不是少收，而是只留能回答问题的字段」——作者先列出六个必须回答的问题（成本、token、工具失败率、人工拒绝率、延迟、报错），再逐个信号演示怎么在 Collector 里删字段、压基数、截断内容。最值得学的是三个反直觉的结论：哈希比原文更占空间、指标降基数必须在 `delta_to_cumulative` 之前做时间窗合并、以及不采样也能让 traces 减半。文末用双管线对照看板把「省了多少」量化出来，读完整套配置可以直接抄。

---

打开 AI coding agent 的遥测，它就会甩给你一面文字墙。存储很贵，更糟的是你根本读不懂。

不过这一切都是 OpenTelemetry 原生的，所以可以在 Collector 里先把它塑形，再送到遥测后端。于是只剩一个问题：你到底需要什么？

## 需求不是「少收一点」，而是「留下能回答问题的那部分」

我给 Claude Code 派了个小任务：修两个失败的测试，再补几个边界测试。它做到了。把每个内容开关都打开，这一次运行就产出了 181 条遥测记录、289 KB 的 JSON。

而我需要的是这六个问题的答案：

| 问题 | 谁来回答 |
| --- | --- |
| 按模型算，这件事花了多少钱？ | `claude_code.cost.usage` |
| 每个会话消耗多少 token，其中多少命中缓存？ | `claude_code.token.usage` 按 `type` 分组 |
| 哪些工具会失败，频率多高？ | `tool_result` 事件、`success` 字段 |
| 有人在拒绝 agent 的改动吗？ | `tool_decision` 事件 |
| 延迟出在哪一段？ | `llm_request` span、`ttft_ms` |
| 到底什么坏了？ | `api_error` 事件、`error_class` |

每个答案要么是一个计数器，要么是一个短属性。我不需要 prompt、文件正文或 diff。**如果没有看板、告警或查询会读某个字段，那它就不是可观测性，而是你付钱让它建索引的存储。**

## 数据量到底堆在哪里

agent 跑的是一个循环：Prompt、模型调用、工具调用、结果、决策、再循环。一次交互是一个 `claude_code.interaction` span，每个模型轮次挂一个 `llm_request` 子 span，每次工具调用挂一个 `tool` 子 span。打开 `OTEL_LOG_TOOL_CONTENT` 后，每个工具 span 都会带一个 `tool.output` 事件，装着工具返回的任何东西。

那可能就是一次目录列表。但当工具是 Read 时，这个事件就是整个文件——一个 40 KB 的文件变成一个 40 KB 的 span 事件。

日志是同样的形状。`tool_result` 和 `tool_decision` 事件携带 `tool_parameters`，也就是工具的完整入参。对 Write 来说那就是整个文件。和 span 事件内容完全相同，却存了两遍。

指标携带的是身份信息。每个数据点都带 `session.id`、`user.id`、`user.email` 和两个 account id。每个新会话都会拉出一整套永不消失的时序。25 个会话、8 个指标，就给了我 300 条序列。

**默认插桩是为「调试某一次 agent 运行」写的，不是为「运行一支 agent 舰队」写的。** 工具内容同时落进 traces 和 logs；metrics 则把本该放在 resource 上（或者干脆不该存在）的属性做成了键。对单个开发者盯单个会话，这些都没错；但一天 200 个会话时就错了。agent 不会替你改默认值，所以必须由管线来改。

## 我们搭的是什么

一个 OTLP receiver，负责接入 Claude Code 的内部遥测。每种信号都扇出成两条管线——一条 raw、一条 optimized，各自带自己的 exporter，六条管线全部落到同一个 Grafana LGTM 容器里。

raw 管线是对照组：只带 `service.name` 和 batch processor，别的什么都没有。optimized 管线带的是本文要加的处理器。同一个 receiver 同时喂两边，所以两条路径看到的输入逐字节相同。

这才让对比是诚实的：两份数据都进 Grafana，同一个看板同时读两边、并排画——红色是 raw，绿色是 optimized。基数、每分钟字节数、记录数。两条线之间的差距，就是你不再付钱的那部分存储。

生产环境里你会把 raw 的 exporter 指向对象存储，或者干脆删掉。这里指向 Grafana，只是为了让你看到差别。

```
# docker-compose.yaml
services:
  lgtm:
    image: grafana/otel-lgtm:0.33.1
    ports:
      - "3000:3000"
  collector:
    image: otel/opentelemetry-collector-contrib:0.161.0
    depends_on: [lgtm]
    volumes:
      - ./config.yaml:/etc/otelcol-contrib/config.yaml:ro
    ports:
      - "4317:4317"
      - "4318:4318"
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  otlp/lgtm_raw_logs:
    endpoint: lgtm:4317
    tls:
      insecure: true
    sending_queue:
      enabled: true
  otlp/lgtm_opt_logs:
    endpoint: lgtm:4317
    tls:
      insecure: true
    sending_queue:
      enabled: true
  # four more exactly like this:
  # otlp/lgtm_raw_metrics, otlp/lgtm_raw_traces,
  # otlp/lgtm_opt_metrics, otlp/lgtm_opt_traces

service:
  pipelines:
    logs/raw:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp/lgtm_raw_logs]
    logs/optimized:
      receivers: [otlp]
      processors: [batch]          # the reduction goes here
      exporters: [otlp/lgtm_opt_logs]
    # four more exactly like this:
    # metrics/raw, metrics/optimized, traces/raw, traces/optimized
```

```
export CLAUDE_CODE_ENABLE_TELEMETRY=1
export CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp
export OTEL_TRACES_EXPORTER=otlp
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
export OTEL_LOG_USER_PROMPTS=1
export OTEL_LOG_ASSISTANT_RESPONSES=1
export OTEL_LOG_TOOL_DETAILS=1
export OTEL_LOG_TOOL_CONTENT=1
```

下面这张图是这套双管线的骨架：同一个 receiver 同时喂 raw 和 optimized，唯一的区别在中间那排处理器上。

{{< figure src="/images/posts/cncf/1640-filtering-and-reducing-ai-agent-telemetry-with-the-opentelemetry-collector/01-dual-pipeline.svg"
    caption="同一份 OTLP 输入扇出成 raw / optimized 两条管线：raw 只做 batch（对照组），optimized 串联 filter、transform、groupbyattrs 做削减，两条线最终都写进同一个 Grafana LGTM，用于对比字节数与基数。" >}}

## 步骤 2：日志——丢弃、删除、裁剪、哈希

**过滤。** `api_request` 只带一个模型名和一个请求 id，它上面其余的信息都活在别的信号里。整个事件丢掉。这大约占日志记录的四分之一。

```
processors:
  filter/drop_api_request:
    error_mode: ignore
    logs:
      log_record:
        - 'attributes["event.name"] == "api_request"'
```

**删除。** 每条记录删掉六个属性。`tool_parameters` 是最大的那个。`prompt_length` 和 `response_length` 保留，这样不看文本也能看到体量趋势。

```
transform/logs_delete_fields:
    error_mode: ignore
    log_statements:
      - context: log
        statements:
          - delete_key(log.attributes, "prompt")
          - delete_key(log.attributes, "response")
          - delete_key(log.attributes, "tool_parameters")
          - delete_key(log.attributes, "workspace.host_paths")
          - delete_key(log.attributes, "user.email")
          - delete_key(log.attributes, "terminal.type")
```

**哈希与裁剪。** 对 `session.id` 和 `user.id` 做哈希，把 `error` 截到 256 字符。

```
 transform/logs_hash_and_trim:
    error_mode: ignore
    log_statements:
      - context: log
        statements:
          - set(log.attributes["session.id"], Substring(SHA256(log.attributes["session.id"]), 0, 16)) where log.attributes["session.id"] != nil
          - set(log.attributes["user.id"], Substring(SHA256(log.attributes["user.id"]), 0, 16)) where log.attributes["user.id"] != nil
          - set(log.attributes["error"], Substring(log.attributes["error"], 0, 256)) where log.attributes["error"] != nil and Len(log.attributes["error"]) > 256
```

**把摘要截短。** 完整 SHA256 是 64 个字符，用来替换一个 36 字符的 UUID，而且每条记录要做两次。我第一次跑这段时，日志字节数反而涨了。十六个十六进制字符完全够用。

```
    logs/optimized:
      receivers: [otlp]
      processors: [filter/drop_api_request, transform/logs_delete_fields, transform/logs_hash_and_trim, batch]
      exporters: [otlp/lgtm_opt_logs]
```

日志字节数大致减半。

> 💡 **译注**：这里踩的坑是「安全处理也会让数据变大」。哈希的直觉是「短、匿名、安全」，但 UUID 只有 36 字符，SHA256 十六进制表达是 64 字符，一次替换就净增 28 字符——在百万级日志记录上这就是可观的膨胀。所以哈希之后必须再截断（`Substring(..., 0, 16)`），16 位十六进制仍有 64 bit 空间，会话级去重足够，碰撞在日志场景中不构成问题。

## 步骤 3：指标——删掉那个维度

这里的问题不是字节，而是基数。从每个数据点上删掉六个属性，300 条序列就会变成 12 条，不管内容开关是开是关。

```
 transform/metrics_delete_fields:
    error_mode: ignore
    metric_statements:
      - context: datapoint
        statements:
          - delete_key(datapoint.attributes, "session.id")
          - delete_key(datapoint.attributes, "user.account_uuid")
          - delete_key(datapoint.attributes, "user.account_id")
          - delete_key(datapoint.attributes, "user.id")
          - delete_key(datapoint.attributes, "user.email")
          - delete_key(datapoint.attributes, "terminal.type")
```

**先把会话加总，再转换。** Claude Code 导出的是 delta temporality，而 Prometheus 要 cumulative，所以 `delta_to_cumulative` 必须放在这条管线的最后。`session.id` 一旦删掉，所有在跑的会话都会写进同一组 12 条序列，而转换器只接受按时间戳顺序到达的数据点。所以要按时间窗先把会话加总起来。

```
  # 1. Collect two seconds of exports. The size is out of reach on purpose,
  #    so the timeout is always what flushes.
  batch/metrics_window:
    send_batch_size: 1000000
    send_batch_max_size: 0
    timeout: 2s
# 2. Put every metric of the same name under one resource.
  groupbyattrs/compact: {}
# 3. Give every point in the window the same timestamp, then sum the points
  #    whose attributes are now identical.
  transform/metrics_merge_sessions:
    error_mode: ignore
    metric_statements:
      - context: datapoint
        statements:
          - set(datapoint.time, TruncateTime(Now(), Duration("1s")))
          - set(datapoint.start_time, datapoint.time)
      - context: metric
        statements:
          - aggregate_on_attributes("sum")

  # 4. Only now convert. On the raw pipeline too, or the raw side never
  #    reaches Prometheus and there is nothing to compare against.
  delta_to_cumulative:
    max_stale: 5m
    metrics/optimized:
      receivers: [otlp]
      processors: [transform/metrics_delete_fields, batch/metrics_window, groupbyattrs/compact, transform/metrics_merge_sessions, delta_to_cumulative, batch]
      exporters: [otlp/lgtm_opt_metrics]
```

批处理等两秒、给所有点打上同一个时间戳、把点加起来，然后再转换。优化后的总量与 raw 路径的偏差在半个百分点以内。

*注意：这只有在「一个 Collector 能看到所有会话」时才成立，所以放在负载均衡后面时，它必须落在单个网关上。*

指标字节数的降幅比其他任何信号都大。每个点上的六个属性本来就是载荷的大头。而且删掉 `session.id` 之后，基数也被控制住了。

下面这张图解释为什么顺序不能颠倒——窗口合并必须发生在 `delta_to_cumulative` 之前：

{{< figure src="/images/posts/cncf/1640-filtering-and-reducing-ai-agent-telemetry-with-the-opentelemetry-collector/02-metrics-window.svg"
    caption="指标管线的四步时序：先按 2 秒窗口攒批（batch/metrics_window），再用 groupbyattrs/compact 把同名指标收拢到同一个 resource，然后统一时间戳并按属性求和，最后才做 delta→cumulative 转换。" >}}

## 步骤 4：Traces——裁剪，而不是采样

Traces 是最大的数据流，也是人们第一个想采样的信号。我改用了一个 filter 加两个 transform。

**过滤。** 工具成功时丢掉 `tool.execution`。父 span 上已经有 `tool_name`、`duration_ms` 和 `result_tokens`。子 span 只在失败时才有价值。仅这一条就削掉了五分之一的 trace 字节。

```
filter/drop_successful_tool_execution:
    error_mode: ignore
    traces:
      span:
        - 'name == "claude_code.tool.execution" and attributes["success"] == true and attributes["error_class"] == nil'
```

**Span 上下文。** 重复的删掉，标识性的哈希掉。

```
transform/traces_span:
    error_mode: ignore
    trace_statements:
      - context: span
        statements:
          - delete_key(span.attributes, "user_prompt") where span.name == "claude_code.interaction"
          - delete_key(span.attributes, "user.email")
          - delete_key(span.attributes, "terminal.type")
          - delete_key(span.attributes, "user.account_uuid")
          - delete_key(span.attributes, "user.account_id")
          - delete_key(span.attributes, "organization.id")
          - delete_key(span.attributes, "span.type")
          - delete_key(span.attributes, "tool_use_id")
          - delete_key(span.attributes, "request_id")
          - delete_key(span.attributes, "model")
          - delete_key(span.attributes, "stop_reason")
          - delete_key(span.attributes, "full_command") where span.attributes["full_command"] != nil and IsMatch(span.attributes["full_command"], "(sk-ant-|gh[pousr]_|AKIA[0-9A-Z]{16}|(?i)(password|secret|token)\\s*=)")
          - set(span.attributes["user.id"], Substring(SHA256(span.attributes["user.id"]), 0, 16)) where span.attributes["user.id"] != nil
          - set(span.attributes["session.id"], Substring(SHA256(span.attributes["session.id"]), 0, 16)) where span.attributes["session.id"] != nil
```

十二条删除。`tool_use_id`、`request_id`、`model` 和 `stop_reason` 各自在 `gen_ai.tool.call.id`、`gen_ai.response.id`、`gen_ai.request.model` 和 `gen_ai.response.finish_reasons` 里都有一个孪生兄弟。保留 `gen_ai.*` 这套 semconv 名字——一个从没听过 Claude Code 的看板也能看懂它们。`full_command` 那条语句是唯一的密钥防护，作用在唯一可能携带密钥的字段上。

**Span 事件上下文。** 把 `content`、`output` 和 `diff` 截到 512 字符，搬到 span 上，并加上 `content_truncated_by_pipeline`，免得有人把被截断的正文误当成短正文。

```
  transform/traces_spanevent:
    error_mode: ignore
    trace_statements:
      - context: spanevent
        statements:
          - set(span.attributes["content_truncated_by_pipeline"], true) where spanevent.attributes["content"] != nil and Len(spanevent.attributes["content"]) > 512
          - set(span.attributes["content"], Substring(spanevent.attributes["content"], 0, 512)) where spanevent.attributes["content"] != nil and Len(spanevent.attributes["content"]) > 512
          - delete_key(spanevent.attributes, "content")
          # the same three statements for "output" and for "diff"
```

每一个 span 都活下来了。`ls -la` 的输出照样可读。读一个 40 KB 文件的那种内容活不下来，而这正是重点。

```
traces/optimized:
      receivers: [otlp]
      processors: [filter/drop_successful_tool_execution, transform/traces_span, transform/traces_spanevent, batch]
      exporters: [otlp/lgtm_opt_traces]
```

不采样，trace 字节数也大致减半。

采样能砍得更多。我把它留在了外面，因为它要拿 traces 唯一的用途去交换——翻出某个人正在问的那一次具体运行。另外 agent 交互会跑上几分钟，而 `tail_sampling` 在 `decision_wait` 之后才做决定，所以一个在第 3 分钟才失败的工具有可能在判决之后才到达。如果截断还不够，这就是下一步。下面这段保住错误、慢 trace，以及其余的 10%。

```
tail_sampling:
    decision_wait: 120s
    num_traces: 50000
    decision_cache:
      sampled_cache_size: 100000
      non_sampled_cache_size: 100000
    policies:
      - name: errors
        type: status_code
        status_code:
          status_codes: [ERROR]
      - name: slow
        type: latency
        latency:
          threshold_ms: 60000
      - name: baseline
        type: probabilistic
        probabilistic:
          sampling_percentage: 10
```

## 步骤 5：证明你没丢掉需要的东西

反对意见永远是同一句：

*「我们会丢数据。」*

那就来查。Collector 会统计自己的字节数。打开详细自监控遥测，把它也送到同一个 Grafana。

```
service:
  telemetry:
    metrics:
      level: detailed
      readers:
        - periodic:
            interval: 10000
            exporter:
              otlp:
                protocol: grpc
                endpoint: http://lgtm:4317
                insecure: true
```

给两条路径分别命名，并给指标点打上标签，这样查询才能区分它们。定义四个 processor，然后每条管线取自己需要的那几个。

```
resource/name_raw:
    attributes:
      - {key: service.name, value: claude-code-raw, action: upsert}
  resource/name_optimized:
    attributes:
      - {key: service.name, value: claude-code-optimized, action: upsert}

  transform/tag_raw:
    error_mode: ignore
    metric_statements:
      - context: datapoint
        statements:
          - set(datapoint.attributes["pipeline"], "raw")
  transform/tag_optimized:
    error_mode: ignore
    metric_statements:
      - context: datapoint
        statements:
          - set(datapoint.attributes["pipeline"], "optimized")
service:
  pipelines:
    logs/raw:
      receivers: [otlp]
      processors: [resource/name_raw, batch]
      exporters: [otlp/lgtm_raw_logs]
    logs/optimized:
      receivers: [otlp]
      processors: [filter/drop_api_request, transform/logs_delete_fields, transform/logs_hash_and_trim, resource/name_optimized, batch]
      exporters: [otlp/lgtm_opt_logs]

    metrics/raw:
      receivers: [otlp]
      processors: [transform/tag_raw, resource/name_raw, delta_to_cumulative, batch]
      exporters: [otlp/lgtm_raw_metrics]
    metrics/optimized:
      receivers: [otlp]
      processors: [transform/metrics_delete_fields, transform/tag_optimized, resource/name_optimized, batch/metrics_window, groupbyattrs/compact, transform/metrics_merge_sessions, delta_to_cumulative, batch]
      exporters: [otlp/lgtm_opt_metrics]

    traces/raw:
      receivers: [otlp]
      processors: [resource/name_raw, batch]
      exporters: [otlp/lgtm_raw_traces]
    traces/optimized:
      receivers: [otlp]
      processors: [filter/drop_successful_tool_execution, transform/traces_span, transform/traces_spanevent, resource/name_optimized, batch]
      exporters: [otlp/lgtm_opt_traces]
```

看板只涉及三种查询形状。

```
# cardinality, from the data itself
count by (pipeline) ({__name__=~"claude_code_.*", pipeline=~"raw|optimized"})

# bytes per minute, per signal, before and after
sum(increase(otelcol_exporter_enqueue_size_bytes_sum{exporter="otlp/lgtm_raw_logs"}[1m]))
sum(increase(otelcol_exporter_enqueue_size_bytes_sum{exporter="otlp/lgtm_opt_logs"}[1m]))

# record counts, per exporter
sum by (exporter) (otelcol_exporter_sent_log_records_total)
```

`otelcol_exporter_enqueue_size_bytes` 只在 `level: detailed` 且 `sending_queue` 打开时才存在，而且它按 exporter 打标签，不按信号。

第一行是基数：raw 300，optimized 12。在真实舰队里，红线会随每个会话往上爬；绿线是平的，因为已经没有任何按会话的维度可供它生长。中间一行是每种信号的每分钟字节数，两条线之间的间隙就是你不再付的钱。最后一行是记录数：日志少了 `api_request`，traces 少了成功的 `tool.execution`，metrics 是加总好才到的。这些都不是采样。

第二个看板只读 optimized 数据流，回答那六个问题。

按类型分 token、按模型分成本、日志量、新增和删除的行数。12 条序列，每个面板都有数据，我的问题全部有答案。

## 接下来做什么

如果你已经把 agent 遥测判成*「全是 prompt，没什么可上看板的」*，那这个约束其实比看上去窄得多。你不需要把对话记录存进后端，你只需要六个答案。照上面的布局配置处理链，就可以立刻开始砍存储成本。

---

## 总结

- **先定义问题，再决定收什么。** 六个问题对应六个计数器/短属性，凡是没有任何看板、告警或查询会读的字段，都是纯存储开销。
- **日志三件套：丢事件、删字段、哈希后截断。** 丢掉占约 1/4 的 `api_request`，删 6 个属性，对 `session.id` / `user.id` 做 SHA256 后只保留 16 位十六进制——这一步没做，日志反而会变大。
- **指标的关键是基数与顺序。** 用 2 秒窗口 + `groupbyattrs/compact` + 统一时间戳 + `aggregate_on_attributes("sum")` 把 300 条序列压成 12 条，且必须排在 `delta_to_cumulative` 之前，否则转换器无法处理乱序点；同时要求单个 Collector 能看到全部会话。
- **Traces 优先裁剪而非采样。** 丢掉成功的 `tool.execution`、把内容字段截到 512 字符并打上 `content_truncated_by_pipeline` 标记，就能让 span 全量保留、字节数减半；`tail_sampling` 留作下一步，但它的 `decision_wait` 对分钟级 agent 交互天然不利。
- **优化必须有对照组。** raw / optimized 双管线喂同一份输入，用 `otelcol_exporter_enqueue_size_bytes`（需 `level: detailed` + `sending_queue`）在同一个看板上并排画，误差控制在 0.5% 以内，才有资格说「没丢东西」。
- 一句话概括：agent 遥测贵不在 trace 数量，而在把对话记录同时塞进 traces、logs 和指标维度里——在 Collector 里逐层剥掉，比换后端便宜得多。
