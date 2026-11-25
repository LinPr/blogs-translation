# OpenTelemetry 博客翻译指南（供翻译 subagent 使用）

本文件定义所有翻译 subagent 必须遵循的统一规范。开始翻译前请先读完本文件。

## 目标
把 OpenTelemetry 官方博客文章翻译为**简体中文**，面向中文读者，保留技术准确性，并对难懂概念补充注释与 ASCII 示意图。

## 输出位置
- 每篇文章写入：`/home/lin/ucloud/observerbility/blogs-otel/<年份>/<slug>.md`
- `<年份>` 与 `<slug>` 由任务清单给出，**不要自行改名**。
- 目录已存在，直接写文件即可。

## 文件格式（严格遵守）
```markdown
# <中文标题>

> 原文标题：<English Title>
> 原文链接：<https://opentelemetry.io/blog/.../>
> 发布日期：<YYYY-MM-DD 或“文中未注明”>

---

<翻译后的正文>
```
- 第一行是中文标题。
- 紧随其后的引用块给出原文标题、原文链接、发布日期（日期若能从文中确定则填，否则写“文中未注明”）。
- 之后用 `---` 分隔，再写正文。

## 翻译规范
1. **忠实通顺**：准确传达原意，语句符合中文习惯，避免翻译腔。
2. **保留原文不译**的内容：
   - 代码块、命令行、配置（YAML/JSON/TOML 等）
   - URL、包名、类名/函数名/方法名/字段名、CLI 参数
   - 专有名词：OpenTelemetry、OTLP、OTel、Prometheus、Jaeger、Kubernetes、CNCF、SDK、API、Collector、SDK、gRPC、eBPF、Apache Arrow 等（首次出现可在括号内补一句中文释义）
   - 产品/公司名：Skyscanner、Adobe、Alibaba、eBay 等
3. **链接**：保留 Markdown 链接，链接地址不变；链接文字可译为中文。
4. **结构**：保留原文的标题层级、列表、表格、引用块。
5. **图片**：保留图片 Markdown（`![alt](url)`），alt 文字可译。

## 译者注释（用于难懂概念）
- 对读者可能不熟悉的术语或概念，用 callout 形式补充：
  ```
  > 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议，……
  ```
- 简短的行内补充可用：`（译注：……）`。
- 注释要点到为止，帮助理解即可，不要长篇大论。
- 重点为以下概念补注（如文中出现）：OTLP、Signal（信号：traces/metrics/logs/profiles）、Span/SpanContext、Context Propagation（上下文传播）、Baggage、Sampler/Tail Sampling/Head Sampling、Processor/Exporter/Receiver（Collector 组件）、Resource/Detector、Semantic Conventions（语义约定 / SemConv）、Instrumentation Library / Auto-Instrumentation、Cardinality（基数）、Exponential Histogram、OTTL、Collector pipeline、Profiling、GenAI/LLM 可观测性、eBPF。

## ASCII 示意图
- 当原文描述**架构、数据流、组件关系、协议分层、采样决策**等，且原文没有清晰图示时，**主动补充 ASCII 图**，放在 fenced code block 中，前面加一句引导，如“下图示意数据流向：”。
- ASCII 图风格示例：
  ```
        应用(被插桩)            Collector                    后端
        ┌──────────┐   OTLP   ┌──────────────┐   OTLP   ┌────────┐
        │ SDK/Agent│──────────▶│ receiver     │─────────▶│Jaeger/ │
        │ traces   │           │ → processor   │          │Tempo   │
        │ metrics  │           │ → exporter    │          └────────┘
        └──────────┘           └──────────────┘
  ```
- 用 `┌ ─ ┐ │ ▶ ◀ ▼ ▲` 等字符保持整齐；确保框对齐。
- 不必每篇都画，只在确实有助于理解时画。

## 工作流程（每篇文章）
1. 用 `curl -sL --max-time 40 "<markdown_url>"` 抓取原文 Markdown（任务清单已把 URL 指向 `.../index.md`）。
2. 若抓取失败，重试 1 次；仍失败则在文件里写明“抓取失败：<url>”并继续下一篇，不要中断。
3. 翻译并写文件（用 Write 工具写绝对路径）。
4. 不要重复翻译同一篇；不要修改其他年份目录。

## 完成报告
全部处理完后，简短报告：成功 N 篇、失败 N 篇（列出失败的 slug 与原因）。不要把译文内容贴在报告里。
