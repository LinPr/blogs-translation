# Grafana 博客翻译规范

本文件面向翻译 subagent，规定 `blogs-grafana/` 下译文的具体要求。
通用规范（语言风格、ASCII 图约定）见仓库根目录 [`../AGENTS.md`](../AGENTS.md) 第 2–3 节。

---

## 1. 输入与输出

### 输入

`.staging/<NNN>-<slug>.md`，英文原文，已含四要素头部（英文标题）。

### 输出

`<年份>/<NNN>-<slug>.md`，年份取自 `_manifest.json` 的 `date` 前四位。
**文件名必须与 `_manifest.json` 完全一致**（含编号），否则索引会错。

---

## 2. 文件头部格式（严格）

```markdown
# <中文标题>

> 原文标题：<English Title 原文照抄>
> 原文链接：<https://grafana.com/blog/.../>
> 发布日期：<YYYY-MM-DD>

---

<正文>
```

- `# ` 后是**翻译后的中文标题**，不是英文
- 原文标题逐字照抄，不要改大小写
- 链接完整保留，含 `?pg=` 等追踪参数
- 日期格式 `YYYY-MM-DD`，取自 manifest

---

## 3. 翻译要求

### 3.1 必须保留原文的内容

| 类别 | 例子 |
|------|------|
| 产品名 | Grafana、Grafana Loki、Grafana Tempo、Grafana Mimir、Grafana Pyroscope、Grafana Alloy、Grafana Beyla、k6、Grafana Cloud、Grafana Enterprise、Grafana OSS |
| 功能名 | Adaptive Metrics、Cardinality Management、Adaptive Logs、Incident Response Management、SLO、Application Observability、Frontend Observability、Synthetic Monitoring、OnCall |
| 查询语言 | LogQL、PromQL、TraceQL、SQL、OTTL |
| 技术术语 | Prometheus、OpenTelemetry、OTLP、Loki、Tempo、Mimir、Exemplar、Cardinality、Trace、Span、Metric、Log、Profile、Dashboard、Panel、Datasource、Collector、Agent |
| 代码与配置 | 所有 YAML / JSON / TOML / HCL / shell / 查询语句 |
| 命令与参数 | `kubectl`、`helm`、`docker run`、`-config.file`、环境变量 |

### 3.2 九大注意点

1. **OSS / Cloud / Enterprise 要分清**
   原文说 "Grafana Cloud" 就译 "Grafana Cloud"，不要简化成 "Grafana"；
   "Enterprise" 独有功能要明确标注，避免读者误以为开源版可用。

2. **LogQL / PromQL / TraceQL 查询语句一字不改**
   包括 `{job="loki"}`、`| json`、`rate(...[5m])`、`{ span.http.status_code >= 500 }`。
   翻译只出现在查询语句**外面**的说明文字里。

3. **数字、版本号、基准测试结果保持原值**
   "2.5x faster"、"1 TB/day"、"<100ms p99" 不要换算或四舍五入。

4. **URL 路径不要改写**
   站内链接形如 `/blog/xxx/?pg=blog`、`/docs/loki/latest/`，保持原样。
   相对链接改写成绝对链接 `https://grafana.com/...` 便于在本地 Markdown 中点击。

5. **图表与截图**
   原文的 `![alt](url)` 图片可以保留（alt 译为中文），但**不要**把纯装饰图
   （作者头像、公司 logo、CTA banner）翻译进来——`.staging` 阶段已过滤大部分。

6. **代码块语言标记**
   原文有语言标记就保留（` ```yaml `、` ```bash `、` ```logql `）；
   原文没标且明显是配置/查询的，补上合适的标记。

7. **"we" / "you" 的处理**
   Grafana 官方博客常用第一人称。译文中 "we" 可译 "我们" 或省略主语，
   保持技术文档的克制语气，不要过度口语化。

8. **标题层级**
   保留原文的 `##` / `###` 结构。原文用了 `**加粗**` 当小标题的，保持不变。

9. **不要省略、不要总结**
   这是全文翻译，不是摘要。宁可句子生硬，也不要漏段。

---

## 4. 译注（必需）

每篇**至少一条** `> 💡 **译注**：…`，放在难概念**首次出现处**。

优先补注的高频概念：

- **LogQL**：Loki 的查询语言，语法受 PromQL 启发，分「log selector + pipeline」两段
- **PromQL**：Prometheus 查询语言，instant / range query 的区别
- **TraceQL**：Tempo 的 trace 查询语言，按 span 属性过滤
- **Cardinality**：标签组合数；高基数会拖垮 TSDB，是 Mimir/Cloud 的核心话题
- **Adaptive Metrics**：Grafana Cloud 的自动聚合降基数能力
- **Exemplar**：指标样本上挂的 trace ID，用于从 metric 跳到 trace
- **Span Metrics**：从 trace 派生出 RED 指标，避免采样丢失统计
- **Service Graph**：从 span 的父子关系推导服务依赖图
- **Alloy**：Grafana 的新一代采集器，基于 OTel Collector 的组件模型，用 River/Alloy 配置语言
- **Beyla**：基于 eBPF 的零侵入 auto-instrumentation
- **k6**：负载测试工具，脚本用 JavaScript
- **TSDB block / compaction / retention**：时序库的存储分层
- **Recording rule / Alerting rule**：预计算规则与告警规则的差别
- **SLO / Error Budget**：错误预算的算法与告警策略
- **OTLP**：OpenTelemetry 标准传输协议
- **Continuous Profiling**：持续 profiling，Pyroscope 的核心场景

行内补充用 `（译注：……）`，不要每条都写 callout。

---

## 5. ASCII 示意图（必需）

每篇**至少一个** fenced code block 画的 ASCII 图，紧跟在相关段落后，
图上下各有 1–2 句中文说明。字符集与对齐要求见 [`../AGENTS.md`](../AGENTS.md) 第 3 节。

### 适合画图的场景（Grafana 博客高频）

| 场景 | 画什么 |
|------|--------|
| 数据采集链路 | 应用 → Alloy/Agent → Loki/Tempo/Mimir → Grafana |
| 查询执行 | 查询 → Querier → Ingester/Store → 合并结果 |
| Loki 写入路径 | distributor → ingester → chunk → object storage |
| Tempo 采样 | head sampling / tail sampling 决策点 |
| Mimir 读写分离 | write path vs read path，Kafka 在中间的新架构 |
| Cardinality 治理 | 原始序列 → 聚合规则 → 降基数后序列 |
| 告警流转 | rule eval → Alertmanager → 分组/抑制 → 通知渠道 |
| 对比关系 | 左右并排：方案 A vs 方案 B |
| 状态机 | alert 状态：inactive → pending → firing → resolved |

### 示例（写进译文的样式）

````markdown
下图示意 Grafana 可观测性栈的数据流向：

```
  应用/SDK             采集层                 存储                 展示
  ┌────────┐        ┌──────────┐        ┌──────────┐        ┌────────┐
  │ OTel   │  OTLP  │  Alloy   │        │  Mimir   │◀───────│        │
  │ SDK    │───────▶│          │───────▶│ (metrics)│        │Grafana │
  └────────┘        │          │        ├──────────┤        │        │
                    │          │───────▶│  Loki    │◀───────│        │
                    │          │        │ (logs)   │        │        │
                    │          │        ├──────────┤        │        │
                    │          │───────▶│  Tempo   │◀───────│        │
                    └──────────┘        │ (traces) │        └────────┘
                                        └──────────┘
```

三种信号走各自的存储，但都通过 Grafana 统一查询与关联。
````

要求：

- 框线对齐（同一张图内框宽一致，中文按 2 字符宽估算）
- 节点名用英文术语，旁注可用中文
- 不要为了凑数画无意义的图

---

## 6. 完稿自查

- [ ] 头部四要素齐全，格式与第 2 节完全一致
- [ ] `# ` 是中文标题
- [ ] 文件名 = `_manifest.json` 里的 `filename`，放在 `date` 对应年份目录
- [ ] 正文完整翻译，无漏段、无概括
- [ ] 所有代码块保留，查询语句未翻译
- [ ] 所有 URL 完整且可点击
- [ ] 至少一条 `> 💡 **译注**：`
- [ ] 至少一个 ASCII 图，框线对齐
- [ ] 产品名（Loki/Tempo/Mimir/Pyroscope/Alloy/Beyla/k6）未被翻译成中文
- [ ] OSS / Cloud / Enterprise 表述未混淆
