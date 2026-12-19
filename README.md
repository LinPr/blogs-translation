# 中文翻译文档库

> **在线阅读：http://8.154.17.184/**

把多个技术项目的官方博客**全文翻译**成简体中文，按来源与年份归档。
纯 Markdown + 图片引用，不需要构建，直接用任意 Markdown 渲染器打开。

## 各来源

| 来源 | 官网 | 篇数 | 目录 |
|------|------|-----:|------|
| Grafana | grafana.com/blog | 2046 | [blogs-grafana/](blogs-grafana/) |
| CNCF | cncf.io/blog | 1671 | [blogs-cncf/](blogs-cncf/) |
| Kubernetes | kubernetes.io/blog | 778 | [blogs-kubernetes/](blogs-kubernetes/) |
| OpenTelemetry | opentelemetry.io/blog | 287 | [blogs-otel/](blogs-otel/) |
| VictoriaMetrics | victoriametrics.com/blog | 200 | [blogs-victoriametrics/](blogs-victoriametrics/) |
| ClickHouse | clickhouse.com/blog | 907 | [blogs-clickhouse/](blogs-clickhouse/) |

合计 **5889** 篇译文。

## 按来源与年份浏览

### Grafana

[2026（158）](blogs-grafana/2026/) · [2025（249）](blogs-grafana/2025/) · [2024（271）](blogs-grafana/2024/) · [2023（289）](blogs-grafana/2023/) · [2022（259）](blogs-grafana/2022/) · [2021（255）](blogs-grafana/2021/) · [2020（245）](blogs-grafana/2020/) · [2019（181）](blogs-grafana/2019/) · [2018（71）](blogs-grafana/2018/) · [2017（36）](blogs-grafana/2017/) · [2016（13）](blogs-grafana/2016/) · [2015（11）](blogs-grafana/2015/) · [2014（8）](blogs-grafana/2014/)

### CNCF

[2026（292）](blogs-cncf/2026/) · [2025（302）](blogs-cncf/2025/) · [2024（420）](blogs-cncf/2024/) · [2023（372）](blogs-cncf/2023/) · [2022（111）](blogs-cncf/2022/) · [2021（72）](blogs-cncf/2021/) · [2020（50）](blogs-cncf/2020/) · [2019（15）](blogs-cncf/2019/) · [2018（22）](blogs-cncf/2018/) · [2017（13）](blogs-cncf/2017/) · [2016（2）](blogs-cncf/2016/)

### Kubernetes

[2026（83）](blogs-kubernetes/2026/) · [2025（78）](blogs-kubernetes/2025/) · [2024（54）](blogs-kubernetes/2024/) · [2023（78）](blogs-kubernetes/2023/) · [2022（67）](blogs-kubernetes/2022/) · [2021（53）](blogs-kubernetes/2021/) · [2020（56）](blogs-kubernetes/2020/) · [2019（52）](blogs-kubernetes/2019/) · [2018（70）](blogs-kubernetes/2018/) · [2017（53）](blogs-kubernetes/2017/) · [2016（90）](blogs-kubernetes/2016/) · [2015（44）](blogs-kubernetes/2015/)

### OpenTelemetry

[2026（75）](blogs-otel/2026/) · [2025（62）](blogs-otel/2025/) · [2024（43）](blogs-otel/2024/) · [2023（61）](blogs-otel/2023/) · [2022（36）](blogs-otel/2022/) · [2021（9）](blogs-otel/2021/) · [2019（1）](blogs-otel/2019/)

### VictoriaMetrics

[2026（56）](blogs-victoriametrics/2026/) · [2025（58）](blogs-victoriametrics/2025/) · [2024（42）](blogs-victoriametrics/2024/) · [2023（27）](blogs-victoriametrics/2023/) · [2022（17）](blogs-victoriametrics/2022/)

### ClickHouse

[2026（412）](blogs-clickhouse/2026/) · [2025（153）](blogs-clickhouse/2025/) · [2024（121）](blogs-clickhouse/2024/) · [2023（123）](blogs-clickhouse/2023/) · [2022（98）](blogs-clickhouse/2022/)

## 专题（原创整理）

- [OpenTelemetry Logs 完整技术文档](notes/otel-logs.md)
- [OpenTelemetry Logs Q&A](notes/otel-qa.md)
- [VictoriaLogs Q&A](notes/victorialogs-qa.md)
- [VictoriaLogs 全面技术报告](notes/victorialogs-report.md)
- [VictoriaMetrics 完整技术栈](notes/victoriametrics-stack.md)

## DDIA 读书笔记

《Designing Data-Intensive Applications》第 2 版逐章解读，共 14 章。

- [系列目录](designing_data_intensive_applications/index.md)
- [术语对照表](designing_data_intensive_applications/glossary.md)

## 每篇译文的结构

统一采用**总—分—总**：

```
# 中文标题

> 原文标题：<English Title>
> 原文链接：<URL>
> 发布日期：<YYYY-MM-DD>

## 核心要点     ← 3–6 条结论，20 秒建立预期
## 导读         ← 这段在回答什么问题
---
<正文全文翻译>
## 总结         ← 结论、边界、易踩的坑
```

## 约定

- 专业术语保留英文，首次出现时用 `English（中文）` 标注，后续只用英文
- 难懂处配 `> 💡 **译注**：…`，讲「为什么」而不是「是什么」
- 架构 / 数据流类文章配 SVG 示意图（`images/posts/<来源>/<slug>/`）
- 编号永不重排：官网下架或改期不会让已有链接失效

## 目录结构

```
blogs-<来源>/<年份>/<编号>-<slug>.md   译文
notes/                                原创专题与读书笔记
images/posts/<来源>/<slug>/           示意图（SVG）
tools/                                同步、校验、画图脚本
```

## 怎么读

**直接打开 http://8.154.17.184/** 即可在线阅读（服务端用 go-grip 渲染 Markdown）。

本地也可以：任意 Markdown 渲染器打开本文件，链接都是相对路径。
也可以用 `go-grip`（或 `markdown` 命令）把整个仓库作为站点跑起来：

```bash
go-grip -H 0.0.0.0 ./
```

图片用的是 `/images/...` 绝对路径，所以**必须从仓库根目录**起服务。
