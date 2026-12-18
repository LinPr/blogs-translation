# 一篇（略微涉及技术细节的）Loki 入门：这个受 Prometheus 启发的开源日志系统

> 原文标题：An (only slightly technical) introduction to Loki, the Prometheus-inspired open source logging system
> 原文链接：https://grafana.com/blog/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/
> 发布日期：2020-05-13

---

## 核心要点

- 日志管理是一个规模超 20 亿美元、年增长约 14% 的市场，Loki 由 Grafana Labs 产品副总裁 Tom Wilkie 于 2018 年初创建，100% 开源。
- 传统日志方案（Elasticsearch、Splunk 等）的三大痛点是：PB 级规模难运维、资源开销推高 TCO、与 Prometheus 指标关联性差。
- Loki 的核心取舍是**只索引少量元数据**（label），同一行日志它只索引 `Timestamp`、`Method`、`HTTPStatus` 这样的低基数字段，索引远小于 Elasticsearch。
- 查询方式是先按时间范围和 label 过滤，再对剩余日志行做子串或正则扫描；日志正文压缩存放，适合「大海捞针」式排障。
- 这种设计让 Loki 的运营成本比传统方案低几个数量级，并可横向扩展到 PB 级；Grafana Cloud 的 Hosted Logs 定价为 0.50 美元/GB、保留 1 个月。
- 数据模型与查询语言都刻意对齐 Prometheus，因此在 Grafana 里指标和日志可以用同一套 label 语境做关联。

## 导读

这篇文章回答的是一个在 2020 年被反复追问的问题：已经有了 Elasticsearch，为什么还需要 Loki？结论不是「Loki 功能更强」，而是「两者的索引策略对应两种不同的读取模式」——Elasticsearch 为低写高读的全文检索而设计，日志却是高写低读，把每个字段都塞进倒排索引会让索引体积膨胀到超过原始数据本身。Loki 反过来只索引少量低基数 label，剩下的交给压缩块加暴力扫描，用「查得稍慢一点」换「便宜几个数量级」。读完你会拿到一组具体的对比（同一行 Apache 日志，两边各索引哪些字段）、三种典型落地场景的判断依据，以及什么情况下 Loki 并不合适。

---

每个应用都会产生日志。Web 服务器、防火墙、Kubernetes 集群上的服务、公有云服务，等等。对企业来说，能收集并分析这些日志至关重要。而微服务、IoT、网络安全和云计算的日益流行，带来了新类型日志数据的爆发式增长。这也是为什么日志管理是一个[规模超 20 亿美元](https://www.marketsandmarkets.com/PressReleases/log-management.asp)、年同比增长 14% 的巨大市场。

## 日志分析的主要场景

企业对日志有很多重要的问题想问。这些问题大致可以归为 5 个主要场景。

**调试与排障。** 帮助开发、DevOps 和 SRE 团队快速回答这类问题：

- 我的应用为什么崩了？
- 客户为什么访问不了我的服务？
- 我的 Kubernetes pod 为什么在不停重启？

**监控。** 很多人用 [Prometheus](https://grafana.com/oss/prometheus/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text) 和 Graphite 的指标做监控，但你也可以从日志里生成指标——比如统计网站的 error rate，并在它超过阈值时告警。

**网络安全。** 几乎每天都有大型数据泄露的新闻。实时日志分析可以检测正在进行的入侵，日志在事后取证中也能帮你弄清哪些服务器被攻陷了。

**合规。** 受监管行业需要保存审计日志 3–5 年以满足行业法规。此外，当地执法机构也可能要求保留并允许访问公司日志。

**商业智能。** 从业务数据中提炼可执行的洞察是一个永恒的场景。例如，日志可以帮你理解从广告渠道到公司网站的转化率。

## 当前的日志管理方案

在这个 20 亿美元以上的巨大市场里，厂商很多。最流行的是 Splunk（闭源，开箱即用功能极多）和 Elasticsearch（以开源为主，功能丰富，但需要一些组装工作）。公有云方案如 AWS Cloudwatch 和 Google Stackdriver 是云厂商提供的合理默认选项。此外还有很多其他玩家，比如 Graylog、Sumologic 和 Loggly。

但已有玩家众多，并不意味着日志管理已经是个被解决的问题。

## 传统日志管理工具的三大挑战

### 1. 规模化之后难以运维

随着企业存储的日志量越来越大，那些最初并非为 PB 级规模设计的传统方案，在这样的高数据量下往往变得难以运维。Elasticsearch 是个好例子：它最初是作为全文搜索索引出现的，目标是支撑亚秒级的复杂查询结果。尽管多年来它有很多改进，但对大多数公司而言，在规模化场景下运维它依然不轻松。这会负面影响 TCO，因为你需要更大的运维团队来保证系统平稳运行。

### 2. 昂贵

除了人力成本，传统日志管理工具通常还很吃资源。想象一下：高性能 CPU、大量 RAM、充足 SSD。这些都会推高 TCO。更糟的是，Splunk 这类专有方案的许可费用可以高得让人瞠目结舌。

### 3. 与 Prometheus 指标关联性不好

传统方案诞生于 Prometheus 成为云原生与 Kubernetes 标准开源指标监控方案之前。由于 Prometheus 的查询语言和数据模型与 Elasticsearch、Splunk 的查询语言差异很大，把指标和日志关联起来就更困难。很多 Prometheus 用户用 Grafana 做可视化和探索，而这些差异导致他们每次都要重新构建查询语境。

## Loki 不一样

传统日志聚合方案的这些核心挑战，促使 Grafana Labs 产品副总裁 Tom Wilkie 在 2018 年初创建了 [Grafana Loki](https://grafana.com/oss/loki/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text)。这个 100% 开源的日志聚合工具在日志管理上采取了独特路线：它**只索引每条日志行中的一小部分元数据**。在设计上，[Loki 的数据模型和查询语言也极其接近 Prometheus](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text)。这些特点给用户带来以下好处：

- 运营与运行成本比传统方案低（好几个）数量级。（在 Grafana Labs，我们[由 Loki 驱动的托管日志方案](https://grafana.com/products/cloud/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text)定价为 0.50 美元/GB，保留 1 个月。）
- 可横向扩展——可以想象 PB 级。
- 与 Kubernetes、Prometheus 以及在 Grafana 内的可视化非常契合。

这些特性让它非常适合调试与排障场景。而这在开源社区里引起了共鸣。自首个版本发布以来，Loki 获得了极大的关注，也有大量生产环境部署涌入。

## Loki 真的只索引元数据吗？

那么「只索引元数据」到底是什么意思？我们来对比一下 Elasticsearch 和 Loki 通常如何索引一条来自 Web 服务器的日志行。这是我们的示例日志行：

```
10.185.248.71 - - [09/Jan/2015:19:12:06 +0000] 808840 "GET /inventoryService/purchaseItem?userId=20253471&itemId=23434300 HTTP/1.1" 500 17 "-" "Apache-HttpClient/4.2.6 (java 1.5)"
```

Elasticsearch 会解析整个字符串，包括 `order_id` 或 `user_id` 这类高基数字段，并把所有字段值存进一个大索引里。这种做法的好处是复杂查询可以执行得非常快，但坏处是索引有时甚至比原始数据还大。这是 Elasticsearch 架构的固有属性：它构建在 [Lucene 搜索引擎项目](https://lucene.apache.org)之上，而 Lucene 是为「低写高读」场景设计的。也就是说：在写入上投入大量精力，让读取变得高效。然而日志恰恰是完全相反的场景——通常是高写低读。让 Elasticsearch 为高吞吐的日志聚合扩展是可行的，但需要大量昂贵的计算资源和高度的运维复杂度。

下面是 Elasticsearch 通常如何索引该日志行的示例：

```
Timestamp     = 09/Jan/2015:19:12:06 +0000
Client_ip     = 10.185.248.71
URI           = /inventoryService/purchaseItem
UserId        = 20253471
itemId        = 23434300
Method        = GET
Size          = 808840
Duration      = 17
HTTPStatus    = 500
Protocol      = HTTP/1.1
Agent         = Apache-HttpClient/4.2.6 (java 1.5)
Msg           = “10.185.248.71 - - [09/Jan/2015:19:12:06 +0000] 808840 "GET /inventoryService/purchaseItem?userId=20253471&itemId=23434300 HTTP/1.1" 500 17 "-" "Apache-HttpClient/4.2.6 (java 1.5)”
```

下面是 Loki 会如何索引同一条日志行的示例：

```
Timestamp     = 09/Jan/2015:19:12:06 +0000
Method        = GET
HTTPStatus    = 500
```

Loki 只预先索引少数几个低基数字段，因此 Loki 的索引非常小。我们可以按时间范围和已被索引的字段（在 Loki 里称为 label；可以看看最近这篇关于 [Loki label 最佳实践](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text)的博客）来过滤日志，然后对剩下的日志行用子串搜索或正则表达式做扫描。事实证明，从长远看这更高效，而且完美契合调试排障场景——你要做的正是在浩如烟海的日志里找那根针，并把自己的 Prometheus 指标和日志关联起来。

下图是两种索引策略在同一行日志上的差异：

![同一行 Apache 访问日志，Elasticsearch 把每个字段都写进倒排索引，Loki 只索引时间戳与少量低基数 label，正文压缩成 chunk 留给查询时扫描。](/images/posts/grafana/411-an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/01-index-compare.svg)

> 💡 **译注**：这里的关键不是「索引少所以快」，而是「索引少所以写入便宜」，代价被转移到了读取上。查一条日志时 Loki 必须把命中的 chunk 解压、逐行扫一遍做正则匹配，所以它的延迟随扫描量线性增长——这也是为什么 Loki 强调「label 要选低基数、查询要先缩小时间范围」。反过来说，如果你需要一个能对任意字段做聚合、排序、join 的分析型日志系统，Loki 的暴力扫描会成为瓶颈；而如果你 90% 的查询都是「某个服务最近 15 分钟报了什么错」，那么牺牲那部分能力换取数量级的成本下降是划算的。

## 开始使用 Grafana Loki

你可以在几分钟内通过 [Grafana Cloud](https://grafana.com/products/cloud/?pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text) 上手 Loki。我们新的免费和付费 Grafana Cloud 方案可以适配各种场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

如果你对 Loki 的日志聚合思路感兴趣，可以看看我录的（稍微更技术一些的）入门视频：

**Getting started with Grafana Loki** - 不到 4 分钟

**Getting started with Grafana Loki on Google Kubernetes Engine** - 不到 5 分钟

**How to ship logs to Grafana Loki with Promtail, FluentD & Fluent-bit**

**A closer look at the new Grafana Metrics and Logs correlations features**

如果想更深入了解 Loki 的架构决策，我推荐[我们最近关于 Loki 的 webinar](https://grafana.com/go/webinar-intro-to-loki-like-prometheus-but-for-logs/?isource=blog&pg=an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system&plcmt=in-text)。

---

特别感谢 Christine Wang、Dave Russell、Julie Dam、Malcolm Holmes、Marcus Olsson、Peter Štibraný 和 David Dorman 对本文的帮助。

---

## 总结

- **Loki 卖的是成本模型，不是查询能力**：它把成本从写入端（建全量倒排索引）挪到读取端（解压 + 扫描），所以便宜的是存储和运维，贵的是每次查询的 CPU 时间。
- **label 选择直接决定性能上限**：低基数 label 让索引保持很小的同时过滤性够强；把 `user_id` 这种高基数字段设成 label，会同时毁掉索引体积和查询性能。
- **三类场景优先用 Loki**：Kubernetes 环境下的容器日志、与 Prometheus 指标联查的排障、需要长期保留但查询频率不高的审计类日志。
- **不要把它当分析型日志仓库**：需要在大范围时间上做字段级聚合、排序、join 的 BI 类查询，Elasticsearch 或数据仓库仍然更合适。
- **关联性是被低估的收益**：数据模型和 label 语义与 Prometheus 一致，意味着同一个 `job`、`namespace`、`pod` 可以在指标面板和日志面板之间直接平移，省掉每次重建查询语境的工作。
