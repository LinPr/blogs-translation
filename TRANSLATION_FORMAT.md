# 译文格式规范（总分总 + SVG 架构图）

本文件是**所有 `blogs-*` 站点**译文的唯一格式权威，取代各目录 `TRANSLATION_GUIDE.md`
里冲突的部分（那些文件仍保留站点专属术语表）。

> 设计目标：读者打开文章，先花 20 秒看完「核心要点 + 导读」建立预期，
> 读完正文后用「总结」收束认知。即 **总 → 分 → 总**。

---

## 1. 文件骨架

```markdown
# <中文标题>

> 原文标题：<English Title 逐字照抄>
> 原文链接：<完整 URL>
> 发布日期：<YYYY-MM-DD>

---

## 核心要点

- 结论式要点一（带具体数字 / 版本号 / 结论）
- 结论式要点二
- 结论式要点三

## 导读

一段 3–5 句的总述：这篇文章在回答什么问题、结论是什么、读者读完能拿到什么。
不写「本文介绍了……」，直接讲内容。

---

<正文：完整翻译，保留标题层级 / 代码块 / 表格 / 图片 / 链接>

---

## 总结

分 3–6 点收束，可以用小标题或列表，回答「所以呢」：
关键结论、适用边界、容易踩的坑、与相邻概念的区分。
最后可加一句一句话概括。
```

### 硬性要求

| 项 | 要求 |
|----|------|
| 四要素头部 | 顺序固定、一字不差，`# ` 后是**中文标题** |
| `## 核心要点` | 紧跟第一条 `---`，**3–6 条**，每条一句话，带数字/结论 |
| `## 导读` | 紧跟核心要点，一段 3–5 句 |
| 要点块后 | 一条 `---` 分隔线，然后正文 |
| `## 总结` | 正文末尾，**必须有**，3–6 点 |
| 正文 | **完整翻译**，不许摘要式删减 |
| 译注 | 至少 1 条 `> 💡 **译注**：…` |
| 插图 | 有架构 / 数据流 / 状态机 / 决策分支时**必须**配 SVG 图（见 §3） |

### 禁止

- 编造原文没有的事实、数字、日期、引语
- 正文里重复「核心要点」的内容
- 把 `复制` / `Copy` / `Posted on ...` / `CNCF projects highlighted in this post`
  这类抓取残留写进译文
- 翻译代码、配置、命令、URL、产品名

---

## 2. 语言与术语

- 简体中文，忠实原意，避免翻译腔；技术文档的克制语气。
- **保留原文不译**：代码块、命令行、配置（YAML/JSON/TOML/HCL）、URL、包名、
  类名/函数名/字段名、CLI 参数、环境变量。
- **产品与项目名一律英文**：Grafana、Loki、Tempo、Mimir、Pyroscope、Alloy、Beyla、
  k6、Grafana Cloud、Prometheus、OpenTelemetry、OTel、OTLP、Kubernetes、Kyverno、
  Envoy、Istio、eBPF、CNCF、SPIFFE、SPIRE、Flux、Argo、Thanos、VictoriaMetrics 等。
- **查询语言原样保留**：PromQL、LogQL、TraceQL、SQL、OTTL、CEL。
- 术语首次出现可在括号内补中文释义，之后统一用英文。
- 第 9 节的高频概念，首次出现处补 `> 💡 **译注**：…`，讲清「为什么」而非「是什么」。

### staging 原文里的噪声，必须丢掉

staging 是从官网页面转的，正文开头常有这几类非正文内容，**不要翻译进译文**：

```
This article is more than one year old. Older articles may contain outdated content...
Posted on August 23, 2016
by <作者名>
CNCF projects highlighted in this post
[](/projects/kubernetes "Go to Kubernetes")
*Community post originally published on [GitHub](...) by ...*
```

作者信息如果有价值，可以放一行 `> 原文作者：<名字>`（`build.py` 支持该字段）。

---

## 3. SVG 架构图（本仓库核心风格）

### 3.1 什么时候画

满足任一条件就画，**不画装饰图**：

| 场景 | 画什么 |
|------|--------|
| 架构 / 部署拓扑 | 组件有哪些、谁调用谁、数据落在哪 |
| 数据流 / 处理链路 | 数据从产生到落盘经过哪些阶段 |
| 组件内部分层 | 存储引擎分层、SDK 分层、Collector pipeline |
| 决策流程 | 采样、路由、限流、重试、准入控制 |
| 协议 / 数据结构 | 分层封装、列式布局、请求生命周期 |
| 状态机 / 时序 | alert 状态流转、请求握手、重试退避 |
| 对比关系 | 方案 A vs 方案 B 左右并排 |

新闻类、纯观点类短文可以不画。

### 3.2 怎么做（不要手写坐标）

**不要手写 SVG 坐标**，用 `tools/diagrams/svglib.py` 生成：

```python
import sys; sys.path.insert(0, 'tools/diagrams')
from svglib import Canvas, BLUE, GREEN, VIOLET, TEAL, ORANGE, RED, GRAY, MUTED

c = Canvas(900, 420)
c.title('Loki 写入路径', '数据从 distributor 到对象存储')
# ... 用 c.box / c.arrow / c.chip / c.line 排布，坐标由 tw() 计算
c.save('site/static/images/posts/<site>/<slug>/01-write-path.svg',
       '/tmp/shot.png')
```

- 画布宽 760–1000px，第一个元素铺满白底（站点有深色模式）。
- 文字宽度用 `tw()` 估算、长句用 `wrap()`，方框四周留 12–14px 内边距。
- 配色语义固定：`BLUE` 主流程、`VIOLET` 队列、`GREEN` 成功、`TEAL` 辅助分组、
  `ORANGE` 可恢复失败、`RED` 不可恢复失败。
- **必须截图检查**：`c.save(svg, png)` 后用 `read_image` 看一遍 PNG，
  确认文字没溢出、元素没重叠、箭头指对位置。不看图几乎必出问题。
- 产物路径：`site/static/images/posts/<section>/<slug>/<NN>-<短名>.svg`
  （`section` 取 `grafana` / `kubernetes` / `cncf` / `otel` / `victoriametrics`）。

### 3.3 怎么嵌进正文

在正文对应段落之后，用 Hugo 内置 `figure` shortcode：

```markdown
{{< figure src="/images/posts/grafana/0912-example/01-write-path.svg"
    caption="Loki 写入路径：distributor 分片后并发写 ingester，再由 ingester 刷成 chunk 落到对象存储。" >}}
```

- `src` 用**站内绝对路径**（`/images/...`），不要写本地文件路径。
- `caption` 一句话说清图在表达什么机制，不要写「图 1」。
- 每篇 0–3 张，按内容需要。

> ⚠️ **图必须被正文引用**。`c.save()` 只是把 SVG 写进 `site/static/`，
> 如果正文里没有对应的 `{{< figure >}}`，读者永远看不到它。
> `verify_batch.py` 会把「磁盘上有 SVG 但正文没引用」判为**硬伤**。
> 图放在它解释的那段文字**之后**，不要堆到文末。

---

## 4. 站点专属：编号与路径

| 目录 | 译文路径 | 命名 | 下一个编号 |
|------|----------|------|-----------|
| `blogs-otel/` | `<YYYY>/<slug>.md` | 无编号 = 原文 slug | — |
| `blogs-grafana/` | `<YYYY>/<NNNN>-<slug>.md` | 4 位补零，全局连续 | 2049 |
| `blogs-victoriametrics/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 | 200 |
| `blogs-kubernetes/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 | 011 |
| `blogs-cncf/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 | 001 |

文件名**必须**取 `_manifest.json` 里的 `filename` 字段，放在 `date` 对应的年份目录。
不要自己拼编号。

---

## 5. 完稿自查

- [ ] 四要素头部齐全，中文标题
- [ ] `## 核心要点` 3–6 条，带数字/结论，无「本文介绍」
- [ ] `## 导读` 一段 3–5 句
- [ ] 正文完整，无漏段
- [ ] 代码块 / 表格 / URL / 产品名原样保留
- [ ] 至少 1 条译注
- [ ] 需要图的地方有 SVG，且 `figure` 路径正确、文件真实存在
- [ ] `## 总结` 存在，3–6 点
- [ ] 文件名与 manifest 一致
