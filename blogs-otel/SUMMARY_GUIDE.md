# OpenTelemetry 博客内容提炼指南（供总结 subagent 使用）

本文件定义所有博客总结 subagent 必须遵循的统一规范。开始前请先读完本文件。

## 目标
从 OpenTelemetry 官方博客原文中提炼出**结构化的核心内容**，去除冗余信息，补充关键概念的扩展说明，用 ASCII 图表辅助理解。

## 输出位置
- 每篇总结写入：`/home/lin/ucloud/observerbility/blogs-otel/blog-summary/<年份>/<序号>-<slug>.md`
- `<年份>` `<序号>` `<slug>` 由任务清单给出，序号用 3 位补零（如 `001`、`042`）
- 目录已存在，直接写文件即可

## 文件格式（严格遵守）

```markdown
# <原文标题>

**发布日期**：<YYYY-MM-DD>  
**原文链接**：<https://opentelemetry.io/blog/.../> 
**关键词**：`关键词1` `关键词2` `关键词3`

---

## 核心内容

<用 2-3 段话概括本文的核心要点，不要逐句翻译，要提炼>

## 关键概念

### 概念1
<对文中提到的重要概念进行扩展说明，如果引用了其他文档（如 /docs/...），需要抓取该文档内容进行补充>

### 概念2
<同上>

## 技术细节

<如果文中有具体的技术实现、配置、代码示例，用结构化方式整理>

- **问题背景**：...
- **解决方案**：...
- **实现要点**：...

## 架构/流程图

<如果文中描述了架构、数据流、决策流程等，用 ASCII 图表示>

```
示例：
     应用                Collector              后端
   ┌──────┐   OTLP    ┌──────────┐  OTLP   ┌────────┐
   │ SDK  │─────────▶│ Receiver │────────▶│ Jaeger │
   └──────┘           │Processor │         └────────┘
                      │ Exporter │
                      └──────────┘
```

## 最佳实践/建议

<如果文中给出了最佳实践、注意事项、常见陷阱等，列举出来>

## 参考资源

<列出文中引用的重要链接、相关文档>

---

**总结完成时间**：<YYYY-MM-DD>
```

## 提炼要求

1. **结构化**：按固定结构组织内容，便于快速查阅
2. **去冗余**：
   - 跳过致谢、作者介绍、会议邀请等非技术内容
   - 跳过纯宣传性质的内容（如"欢迎使用"）
   - 跳过过期的时效性信息（如"下周将..."）
3. **提炼核心**：
   - 抓住文章的技术主线
   - 提取关键概念、技术方案、最佳实践
   - 对复杂概念用简洁语言重新阐述
4. **扩展关键概念**：
   - 如果文中引用了其他文档链接（如 `/docs/concepts/...`），用 `curl` 抓取该文档内容并补充说明
   - 对 OpenTelemetry 核心概念（OTLP、Span、Trace、Metric、Log、Collector、Sampling、SemConv、OTTL、Profiling、Context Propagation、Baggage、Resource、Instrumentation 等）给出清晰定义
5. **可视化**：
   - 对架构、数据流、组件关系、决策流程等，画 ASCII 图
   - 对比较项、配置项、参数列表等，用表格整理
   - 用 `┌─┐│▶◀▼▲` 等字符保持整齐

## 关键概念扩展方法

当文中提到某个概念并给出了文档链接（如 `[traces](/docs/concepts/signals/traces/)`）：

1. 提取完整 URL：`https://opentelemetry.io/docs/concepts/signals/traces/`
2. 构造 markdown 版 URL：`https://opentelemetry.io/docs/concepts/signals/traces/index.md`
3. 用 `curl -sL --max-time 30 "<url>"` 抓取
4. 提取该文档的核心定义/说明（不要全文照搬，提炼 2-3 段）
5. 在"关键概念"小节中补充

## 工作流程（每篇文章）

1. 用 `curl -sL --max-time 40 "<markdown_url>"` 抓取原文
2. 分析文章结构，识别核心技术内容
3. 提取关键概念，如有引用文档则抓取并补充
4. 结构化整理为总结文件
5. 若抓取失败，重试 1 次；仍失败则在文件里写明"原文抓取失败：<url>"并继续下一篇
6. 用 Write 工具写到 `/home/lin/ucloud/observerbility/blogs-otel/blog-summary/<年份>/<序号>-<slug>.md`

## 文件命名
- 序号用 3 位补零：`001`、`023`、`156`
- 格式：`<序号>-<slug>.md`
- 示例：`001-opentelemetry-governance-committee-explained.md`

## 完成报告
全部处理完后，简短报告：成功 N 篇、失败 N 篇（列出失败的 slug 与原因）。
