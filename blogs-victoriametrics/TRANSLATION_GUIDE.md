# blogs-victoriametrics/ 翻译规范

面向翻译 subagent 与自动化脚本。**动手前请先读 `/AGENTS.md` 第 2、3 节**，本文件只补充本站点特有约定。

---

## 1. 站点特征

| 项目 | 值 |
|------|-----|
| 站点 | https://victoriametrics.com/blog/ |
| 文章总数 | 199 篇（2022-01 ~ 2026-11） |
| URL 形式 | `https://victoriametrics.com/blog/<slug>/` |
| 目录形式 | 扁平，**不含日期**；日期只能从页面 meta 取 |
| 正文容器 | `article .ds-blog-post__content` |
| 日期来源 | `<meta property="article:published_time">`，格式 `2025-11-07T00:00:00+00:00` |
| 备用日期 | `<meta data-pagefind-meta="date[content]" content="Nov 7, 2025">` |
| 全文 RSS | 无（`/index.xml` 是全站混合流，description 只有摘要） |
| `index.md` | 无（404） |

---

## 2. 文件命名：**必须带三位编号**

这是本仓库唯一与 `blogs-otel/` 不同的硬性要求。

```
blogs-victoriametrics/
├── 2022/  001-slug.md  … 017-slug.md
├── 2023/  018-slug.md  … 044-slug.md
├── 2024/  045-slug.md  … 086-slug.md
├── 2025/  087-slug.md  … 144-slug.md
└── 2026/  145-slug.md  … 199-slug.md
```

规则：

- **编号全局连续，从 001 开始，按原始发布日期从旧到新递增**。
  编号 199 = 最新一篇。用户靠编号判断新旧，**编号错乱等于文件不可用**。
- 同一日期多篇时，按 slug 字典序决定先后。
- 文件名格式：`<NNN>-<slug>.md`，三位补零，不省略。
- 编号与日期**一旦分配不得更改**——后续新增文章只能追加 200、201……
- 权威编号表在 `_manifest.json` 的 `articles[].no` / `articles[].filename`，**不要自己排序**。

> ⚠️ 历史文章（2022）添加到新文章之前时，会导致编号整体后移。这种情况一律**只在末尾追加**，
> 并在 README 中注明「补录」，不要让既有编号漂移。

---

## 3. 译文文件格式

```markdown
# <中文标题>

> 原文标题：<English Title>
> 原文链接：https://victoriametrics.com/blog/<slug>/
> 发布日期：<YYYY-MM-DD>

---

<正文>
```

四要素缺一不可，**发布日期必须是原文的真实发布日期**，不是抓取日期。

---

## 4. 术语处理

### 保留英文（不译）

产品与项目：VictoriaMetrics、VictoriaLogs、VictoriaTraces、VictoriaMetrics Cloud、
VictoriaMetrics Enterprise、vmagent、vmalert、vmauth、vmbackup、vmrestore、vmctl、
vmalert-tool、vmselect、vminsert、vmstorage、vmui、Grafana、Prometheus、Grafana Mimir、
Thanos、InfluxDB、Loki、Jaeger、OpenTelemetry、OTLP、Kubernetes、Docker、Helm。

技术概念：time series、cardinality、high cardinality、scrape、scraper、exporter、
relabeling、downsampling、retention、staleness、staleness marker、metric name、
label、label set、series、sample、ingestion、query、rollup、recording rule、
alerting rule、tenant、cluster、single-node、enterprise、open source、
PromQL、MetricsQL、LogsQL、LogQL、TraceQL、OTTL。

配置与代码：`-flag`、`--flag`、环境变量、YAML、JSON、`scrape_config`、
`remote_write`、`vmagent` 配置片段等一律原样保留。

### 需要译注的高频难点

- **MetricsQL**：VictoriaMetrics 对 PromQL 的扩展方言，向后兼容 PromQL 并增加
  `rollup_*`、`rate` 的自动处理、`WITH` 表达式等。（首次出现处补译注）
- **high cardinality**：标签组合爆炸导致时间序列数量激增，是 TSDB 的核心成本来源。
- **downsampling**：把高精度历史数据降采样为低精度，用于降低长期存储成本。
- **relabeling**：在 scrape 或 remote_write 阶段改写/丢弃标签的机制。
- **staleness**：目标消失后，其时间序列如何被标记为「不再更新」。
- **retention**：数据保留期，与 `-retentionPeriod` 标志相关。
- **vmagent vs Prometheus**：vmagent 是轻量抓取代理，资源占用低、支持
  remote_write 到多后端。
- **cluster vs single-node**：VictoriaMetrics 两种部署形态，架构完全不同。

---

## 5. ASCII 图要求

延续 `AGENTS.md` 第 3 节，用 `┌ ┬ ┐ ├ ┼ ┤ └ ┴ ┘ ─ │ ▶ ◀ ▼ ▲ → ← ↑ ↓` 绘制。

本站点**特别适合画图**的主题：

| 主题类型 | 建议画什么 |
|---------|-----------|
| cluster 架构 | `vminsert` / `vmselect` / `vmstorage` 三者关系与数据流 |
| 写入链路 | `vmagent` → `remote_write` → `vminsert` → `vmstorage` |
| 查询链路 | `vmselect` 聚合多个 `vmstorage` 的结果 |
| 数据生命周期 | 内存 buffer → 磁盘 part → merge → downsampling → retention 删除 |
| 组件选型 | vmagent / Prometheus / OTel Collector 能力对比（并排） |
| cardinality 问题 | 标签组合爆炸示意图、`/api/v1/status/tsdb` 定位路径 |
| 性能优化 | 索引结构（如 `go-sync-map-hash-trie`）、内存布局 |

每篇至少 1 个，架构类文章 2–3 个。

---

## 6. 翻译质量红线

- 完整翻译全文，**不摘要、不跳段**。
- 代码块语言标记保留，代码内容一字不改。
- 链接 URL 不变，链接文字可译。
- 表格保留表头与对齐方式。
- 版本号、benchmark 数字、时间、人名、公司名与原文完全一致。
- 原文的 `Note` / `Tip` / `Warning` 提示块要保留并译出。
- 若原文有「Related posts」「Subscribe」等模板化尾块，可省略，但正文里的
  「Conclusion」「References」必须保留。

---

## 7. 抓取与校验脚本

```bash
cd blogs-victoriametrics

# 枚举全部文章（重写 _manifest.json）
python3 scripts/fetch.py --enumerate

# 抓取正文到 .staging/（译文源文件）
python3 scripts/fetch.py --stage

# 查看进度
python3 scripts/fetch.py --status
```

`scripts/fetch.py` 已处理三个坑：

1. **编码**：响应头缺 charset 时必须强制 `r.encoding = 'utf-8'`，否则出现 `â€`。
2. **标题锚点**：站点在每个标题后插 `<h2 class="hash">#</h2>`，
   且标题本身被 `<a href="#anchor">` 包裹，转换后变成
   `[## Title](#anchor)`，需正则还原。
3. **尾部噪声**：tag 列表、Disqus 评论区需截断。

---

## 8. 交付检查清单

- [ ] 文件名符合 `<NNN>-<slug>.md`，编号与 `_manifest.json` 一致
- [ ] 头部四要素齐全，发布日期为原文真实日期
- [ ] 正文完整，代码块与表格未被破坏
- [ ] 至少 1 个 `> 💡 **译注**：`
- [ ] 至少 1 个 ASCII 图，框线对齐
- [ ] 术语保留英文，未被误译成中文
- [ ] 没有把 `MetricsQL` 写成 `PromQL`、把 `vmagent` 写成 `VM Agent`
