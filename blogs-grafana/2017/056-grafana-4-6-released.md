# Grafana 4.6 发布

> 原文标题：Grafana 4.6 Released
> 原文链接：https://grafana.com/blog/grafana-4-6-released/
> 发布日期：2017-10-27
> 原文作者：Daniel Lee

---

## 核心要点

- v4.6 内置了 **Postgres 数据源**：Postgres 里的日志或指标可以直接画图，并像其他数据源一样配置告警规则。
- Graph 面板支持**就地创建 Annotation**：CTRL/CMD + click 打一个事件点，拖拽出一段区间，不用再跳出面板去填表。
- **CloudWatch 支持告警**：任意 CloudWatch metric 都能建告警规则，补上了 AWS 监控在 Grafana 里只能看不能报的短板。
- **Prometheus 查询编辑器**新增 instant query 与 label 名/值的自动补全，`__interval` 也与查询的 step 参数对齐。
- 一项容易被忽略但影响升级的改动：数据源的 HTTP 请求**默认校验 TLS 证书**，自签证书的内网数据源会直接查询失败。
- 底层从 SystemJS 切换到 Webpack，插件仍由 SystemJS 加载，但只能 import 一组受限的依赖。

## 导读

这是 2017 年 10 月 Grafana 4.6 的发布公告，回答的是「这一版把 Grafana 往哪个方向推了一步」。结论是三条线同时推进：数据源向「什么库都能接」走（新增内置 Postgres 插件）、告警向「什么数据源都能报」走（CloudWatch 补齐）、交互向「少跳页面」走（面板内直接打标注）。对已经跑着 Grafana 的团队来说，最需要提前知道的反而是 changelog 里那条不起眼的 TLS 默认校验，它会让一批用自签证书的内网数据源在升级后突然报错。读完你会知道这四个亮点各自的边界，以及升级前该先检查什么。

---

## 发布亮点

[Grafana 4.6 版本](https://grafana.com/grafana/download?pg=grafana-4-6-released&plcmt=in-text)包含了一些令人兴奋、也被期待已久的新增能力：

- 全新的 [Postgres 数据源](https://grafana.com/docs/features/datasources/postgres/?pg=grafana-4-6-released&plcmt=in-text)
- 为 Graph 面板创建你自己的 [Annotations](https://grafana.com/docs/reference/annotations?pg=grafana-4-6-released&plcmt=in-text)
- Cloudwatch 告警支持
- [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-4-6-released&plcmt=in-text) 查询编辑器增强

这是个不小的版本，其他功能和修复请见下面的 Changelog 一节。

### Annotations

![在 Graph 面板上拖拽出区间后弹出的 Add Annotation 视图](https://a-us.storyblok.com/f/1022730/b37e330fcf/add_annotation_region.png)

Annotations 提供了一种用丰富的事件在图上标记时间点的方式。现在你可以直接在 Graph 面板上添加 annotation 事件与区间了！只要按住 CTRL/CMD + 点击，或者拖拽出一段区域，就会打开 **Add Annotation** 视图。[Annotations](https://grafana.com/docs/reference/annotations?pg=grafana-4-6-released&plcmt=in-text) 文档已经更新，补充了这个新特性的细节。

> 💡 **译注**：annotation 解决的是「图上的尖峰到底是谁干的」这个问题。监控曲线只能告诉你「2:14 延迟涨了」，说不清原因；annotation 把「2:10 发布了 v1.8.2」这条外部事实钉在同一个时间轴上，两个信号一对齐，因果就出来了。4.6 之前建标注要么走 API、要么在 dashboard 设置里填表单，操作成本高到没人愿意在事故当下用；改成面板内 CTRL/CMD + click 之后，标注才真正变成「随手记一笔」的动作。event 是单个时刻，region 是一段 `[from, to]` 区间——前者适合发布、重启这类瞬时动作，后者适合压测、故障持续期这类有始有终的窗口。

![Annotation 的两种形态：CTRL/CMD + click 打出的 event 是时间轴上一根竖线，拖拽出的 region 是一段带起止时间的色块；两者都只是带时间戳的记录，由面板渲染成标记。](/images/posts/grafana/056-grafana-4-6-released/01-annotation.svg)

### Cloudwatch

CloudWatch 现在支持[告警](https://grafana.com/docs/alerting/rules/?pg=grafana-4-6-released&plcmt=in-text)。你现在可以为任意 CloudWatch metric 设置告警规则！

![CloudWatch 数据源的告警规则配置界面](https://a-us.storyblok.com/f/1022730/ab80011b2d/cloudwatch_alerting.png)

### Postgres

Grafana v4.6 现在内置了 PostgreSQL 的 datasource 插件。日志或指标数据存在 Postgres 里？现在你可以把它们可视化出来，并像我们的其他数据源一样在其上定义告警规则。

![用 Postgres 数据源查询一张表并在 Table 面板中展示](https://a-us.storyblok.com/f/1022730/b9f905bf90/postgres_table_query.png)

> 💡 **译注**：内置 Postgres 插件的意义不在于「多支持了一个数据库」，而在于 Grafana 的定位从「时序库前端」扩到了「任何有 SQL 的地方」。此前想在 Grafana 里看 Postgres 数据，得装第三方插件，而第三方插件不能参与服务端告警评估——只能看、不能报。内置之后它进了核心代码库，告警页面才认它。代价是这类数据源没有 `time` 列的天然语义，查询里必须自己把时间列 `CAST` 成时间戳并按 `$__timeFilter` 过滤，否则面板刷新时拉的是全表。

### Prometheus

新的增强包括支持 [**instant queries**](https://prometheus.io/docs/querying/api/#instant-queries)（取单个时间点的值，而不是一段时间范围），以及查询编辑器方面的改进：label 名与 label 值支持自动补全。

这让探索和筛选 Prometheus 数据变得容易多了。

> 💡 **译注**：range query 返回的是矩阵（matrix），一行一个时间序列、带一串采样点；instant query 返回的是向量（vector），每个序列只有一个值。区别在于「面板要不要画曲线」：Graph 面板要的是矩阵，而 Singlestat、Table、以及告警条件判断只关心「此刻是多少」，用 range query 再取最后一个点纯属浪费——Prometheus 仍要为你根本不会画出来的整个区间求值。切到 instant query 后，这类面板的查询开销会明显下降，这也是它在 Grafana 里先被单值面板用起来的原因。

### Changelog 里的其他亮点

下面只是 [Changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md#460-2017-10-26) 中的一小部分亮点。

## 新特性

- **Annotations**：支持从 Graph 面板创建 annotation [#8197](https://github.com/grafana/grafana/pull/8197)
- **GCS**：新增 Google Cloud Storage 支持 [#8370](https://github.com/grafana/grafana/issues/8370)，感谢 [@chuhlomin](https://github.com/chuhlomin)
- **Prometheus**：新增 `/metrics` 端点，用于暴露 Grafana 自身的指标 [#9187](https://github.com/grafana/grafana/pull/9187)
- **Jaeger**：Grafana 中新增基于 jaeger 的 open tracing 支持 [#9213](https://github.com/grafana/grafana/pull/9213)
- **Unit types**：新增日期与时间单位类型，在 singlestat 里展示日期时间时很有用 [#3678](https://github.com/grafana/grafana/issues/3678)、[#6710](https://github.com/grafana/grafana/issues/6710)、[#2764](https://github.com/grafana/grafana/issues/2764)
- **Prometheus**：新增 instant query 支持 [#5765](https://github.com/grafana/grafana/issues/5765)，感谢 [@mtanda](https://github.com/mtanda)
- **Cloudwatch**：CloudWatch 数据源新增告警支持 [#8050](https://github.com/grafana/grafana/pull/8050)，感谢 [@mtanda](https://github.com/mtanda)
- **Pagerduty**：在 pagerduty 通知中包含触发告警的序列 [#8479](https://github.com/grafana/grafana/issues/8479)，感谢 [@rickymoorhouse](https://github.com/rickymoorhouse)
- **Prometheus**：让 `__interval` 与 step 参数对齐 [#9226](https://github.com/grafana/grafana/pull/9226)，感谢 [@alin-amana](https://github.com/alin-amana)
- **Prometheus**：label 名与 label 值自动补全 [#9208](https://github.com/grafana/grafana/pull/9208)，感谢 [@mtanda](https://github.com/mtanda)
- **Postgres**：新增 Postgres 数据源 [#9209](https://github.com/grafana/grafana/pull/9209)，感谢 [@svenklemm](https://github.com/svenklemm)
- **Datasources**：数据源 HTTP 请求默认校验 TLS，关闭 [#9371](https://github.com/grafana/grafana/issues/9371)、[#5334](https://github.com/grafana/grafana/issues/5334)、[#8812](https://github.com/grafana/grafana/issues/8812)，感谢 [@mattbostock](https://github.com/mattbostock)

下图把这条改动的影响面画清楚：面板查询与后台告警评估走的是同一条代理路径，所以证书一出问题，两边会同时失败。

![4.6 的取数与告警链路：面板请求经 Grafana 后端的 datasource proxy 转发到数据源，告警评估复用同一条路径；因此「默认校验 TLS」这一改动同时影响手动查询与后台告警。](/images/posts/grafana/056-grafana-4-6-released/02-query-path.svg)

## 小改进

- **SMTP**：可以为 smtp 客户端指定 HELO [#9319](https://github.com/grafana/grafana/issues/9319)
- **Alerting**：新增 diff 与 percent diff 两种序列 reducer [#9386](https://github.com/grafana/grafana/pull/9386)，感谢 [@shanhuhai5739](https://github.com/shanhuhai5739)
- **Slack**：配置了 Token 时允许向 slack 上传图片 [#7175](https://github.com/grafana/grafana/issues/7175)，感谢 [@xginn8](https://github.com/xginn8)
- **Table**：支持展示带毫秒的时间戳 [#9429](https://github.com/grafana/grafana/pull/9429)，感谢 [@s1061123](https://github.com/s1061123)
- **Hipchat**：hipchat 通知中增加指标、消息与图片 [#9110](https://github.com/grafana/grafana/issues/9110)，感谢 [@eloo](https://github.com/eloo)
- **Kafka**：支持把告警通知发送到 kafka [#7104](https://github.com/grafana/grafana/issues/7104)，感谢 [@utkarshcmu](https://github.com/utkarshcmu)

## 技术改动

- **Webpack**：构建从 systemjs 切换为 webpack（新的构建方式见 readme 或 from source 构建指南）。插件加载仍然使用 SystemJS，但现在插件只能 import 一组受限的依赖。这会影响部分插件，细节见 [PLUGIN_DEV.md](https://github.com/grafana/grafana/blob/master/PLUGIN_DEV.md)。

## 下载

下载链接与安装说明都在 [v4.6 下载页](https://grafana.com/grafana/download?pg=grafana-4-6-released&plcmt=in-text)。

## GrafanaCon EU 早鸟票即将结束

[早鸟折扣](https://ti.to/grafanacon/grafanacon-eu/with/e1i8kk09ih8)很快就要结束了，但你还剩几天时间可以锁定更低的价格。我们会在 10 月 31 日关闭早鸟票，所以别等到最后一刻才去用这个折扣！

另外，10 月 31 日之前仍然可以提交演讲。我们欢迎各种时长、技术与非技术的演讲。[现在就提交 CFP](https://grafana.com/grafanacon-cfp?pg=grafana-4-6-released&plcmt=in-text)。

现在就抢早鸟票

## 致谢

非常感谢所有通过提交 PR、报告 bug、在我们的[社区站点](https://community.grafana.com/?pg=grafana-4-6-released&plcmt=in-text)提供帮助与反馈来贡献 Grafana 的用户！

---

## 总结

- **这一版的主线是「把数据源接全、把告警铺开」**：内置 Postgres 让 Grafana 能读关系库，CloudWatch 让 AWS 指标从「只能看」变成「能报警」，两者合起来意味着 Grafana 的告警覆盖面基本跟上了它的可视化覆盖面。
- **升级前先查 TLS**：数据源 HTTP 请求默认校验 TLS，是这一版里最容易打断现有部署的改动。用自签证书、内部 CA 或 IP 直连的数据源，升级后会在面板和告警上同时报证书错误，需要显式开启 skip verify 或把 CA 装进容器。
- **instant query 只对单值面板有意义**：Graph 面板仍需要 range query 才能画出曲线，别指望切了 instant query 就让折线图变快；它的收益落在 Singlestat、Table 和告警评估上。
- **annotation 的成本从「填表」降到「点一下」**，但它的价值取决于团队习惯：没有人愿意在故障当下补记录，标注就永远只有发布事件。region 比 event 更适合表达「这段时间都不正常」。
- **Webpack 迁移是给插件作者的信号**：插件仍能跑，但可 import 的依赖被收窄了，自研插件升级到 4.6 前要过一遍 PLUGIN_DEV.md 里的限制清单。
- 一句话：4.6 不是某个单点功能的胜利，而是把「什么数据都能进、什么数据都能报」这件事补到了能用的程度。
