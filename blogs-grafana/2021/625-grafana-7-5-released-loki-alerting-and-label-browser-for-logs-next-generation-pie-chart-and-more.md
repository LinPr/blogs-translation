# Grafana 7.5 发布：Loki 告警与日志 label 浏览器、新一代饼图等

> 原文标题：Grafana 7.5 released: Loki alerting and label browser for logs, next-generation pie chart, and more!
> 原文链接：https://grafana.com/blog/grafana-7-5-released-loki-alerting-and-label-browser-for-logs-next-generation-pie-chart-and-more/
> 发布日期：2021-03-26

---

## 核心要点

- Grafana v7.5 是 Grafana 8.0（2021 年 6 月 GrafanaCONline 发布）之前的最后一个稳定版，属于小版本，但塞进了几个等了很久的功能。
- 饼图从「多年前的简易面板」重写为一等公民（beta）：标准配色、legend、overrides、field 选项全部对齐其它内置可视化。
- 7.5 起 Grafana 可以直接对 Loki 告警：LogQL 能把日志转成 metric query，这些查询现在可以像普通时序查询一样配置告警规则。
- Loki 新增 Logs browser（label 浏览器），不用再在越长越离谱的 label 下拉列表里翻找，可以按 label 和值逐步构建查询。
- Tempo 转为 backend data source，不再支持 tempo-query 的 Jaeger 响应格式，改为直接指向 Tempo 配置里的端口。
- Grafana Enterprise 的 query caching 现在覆盖所有 backend data source；报表可以按模板变量选择每份报告渲染的具体取值。

## 导读

这是一篇版本发布公告，回答的是「7.5 值不值得升级」。结论是：作为 8.0 前的过渡版本，它没有架构级变化，但两个功能值得专门升一次——Loki 告警和 Loki label 浏览器，前者让日志真正接入告警体系，后者解决了 Loki label 基数变大后查询编辑器不可用的问题。读完你会知道饼图重写了什么、Tempo 数据源配置方式为什么变了、以及 Enterprise 侧 query caching 与报表模板变量这两个付费功能的边界在哪。

---

Grafana v7.5 发布了！

[获取 7.5](https://grafana.com/get/)

这是[我们 6 月在 GrafanaCONline 上发布 Grafana 8.0](https://grafana.com/blog/2021/03/16/save-the-dates-grafanaconline-returns-june-7-17-cfp-is-open-now/) 之前的最后一个稳定版。[现在就免费注册](https://grafana.com/about/events/grafanacon/2021/)，别错过我们围绕 Grafana 生态准备的那些精彩议题。如果你在用 Grafana 做一些特别的事、想和社区分享，[GrafanaCONline 的 CFP 仍然开放](https://grafana-labs.typeform.com/to/j4cDsPwi#src=launch-blog)，截止时间是 4 月 10 日 06:59 UTC。

现在回到 7.5。虽然是个小版本，但有几个你该知道的好功能。

## 饼图

饼图[几乎是项目一开始就有的热门需求](https://github.com/grafana/grafana/issues/568)。（它也[时不时被吐槽](https://grafana.com/blog/2015/12/04/friends-dont-let-friends-abuse-pie-charts/)——几年前我们做过一个基础饼图面板，但它从来不是 Grafana 的内置可视化选项。）

7.5 里我们推出了重写过的饼图面板（beta），它现在是 Grafana 可视化库中的一等公民。这个面板完全重写，样式、legend、overrides 和 fields 都和其它内置可视化保持一致。

你可以在[文档里读到饼图面板的更多细节](https://grafana.com/docs/grafana/latest/panels/visualizations/pie-chart-panel/)。

## Loki 告警支持

如果你是 [Loki](https://grafana.com/oss/loki/) 用户，Grafana 7.5 带来一个好消息：Loki 现在支持告警了！LogQL 是 Loki 的查询语言，它允许你把日志变成 metrics，而 7.5 让你可以基于这些 Loki metric 查询创建告警。

> 💡 **译注**：这一步的意义在于把「日志」接进了 Grafana 的统一告警链路。在此之前，Loki 只能靠 ruler 组件在服务端做 recording rules 和 alerting rules，Grafana 侧的可视化告警（alert rule + notification channel）碰不到日志数据。7.5 之后，LogQL 的 metric query（比如 `rate({app="api"} |= "error" [5m])`）会被当作普通时序查询交给 Grafana 的告警引擎求值，日志告警因此复用了已有的通知渠道、静默和状态历史——不需要另建一套告警基础设施。

## Loki label 浏览器

以前，要在查询编辑器里找到你的日志流，你得在一个 label 下拉列表里滚。随着 Loki 部署变大，label 和子 label 的列表会越来越难导航。为了让你更容易找到 Loki 日志，我们做了新的 Logs browser，可以用你选的 label 和值来构造查询。

## Tempo 成为 backend data source

[Tempo](https://grafana.com/oss/tempo) 被改成了 backend data source，这意味着不再支持 tempo-query 的 Jaeger 响应。配置数据源时，直接指向 Tempo 配置文件里设置的那个端口即可。

## trace 数据的格式定义更明确

从 7.5 起，trace 视图所需的数据由数据源以清晰的格式发送，与 Grafana 表示其它数据的方式一致。这样插件开发者就能更容易地在自己的数据源里利用 trace 视图。你可以读[trace data API 文档](https://grafana.com/docs/grafana/latest/explore/trace-integration/#data-api)了解更多。

## Elasticsearch 关键词高亮

在 Elasticsearch 日志里搜索文本时，查询返回的日志行中匹配到的词现在会高亮显示。

## 配置 Postgres 数据源时可以直接粘贴 SSL 证书

你不必再把证书放到服务器上、然后在数据源里填文件路径；现在配置 Postgres 数据源时，可以在 UI 里直接粘贴 SSL 证书内容。这个功能让 Postgres 数据源与 MySQL 对齐了。

## Cloudwatch 数据源增强

Cloudwatch 数据源做了不少改进——非常感谢社区贡献者 [relvira](https://github.com/relvira)、[ilyastoli](https://github.com/ilyastoli) 和 [rubycut](https://github.com/rubycut)！新增内容包括：

- 支持 `eu-south-1` region。
- 为 AWS/Timestream、AWS/RDS（RDS Proxy 指标）、AWS/NetworkFirewall、AWS/GroundStation 和 AWS/DDoSProtection 命名空间增加新指标。
- 给 List Metrics API 调用加上[分页上限](https://grafana.com/docs/grafana/latest/administration/configuration/#list-metrics-page-limit)，以提升速度并降低内存消耗。
- 可以在 Grafana 配置文件里修改 [allowed\_auth\_providers](https://grafana.com/docs/grafana/latest/administration/configuration/#allowed-auth-providers) 和 [assume\_role\_enabled](https://grafana.com/docs/grafana/latest/administration/configuration/#assume-role-enabled) 选项，从而启用或禁用认证提供方、以及扮演非默认角色。
- 可以在配置页面指定自定义 endpoint，从而降低请求延迟。

在 [AWS Cloudwatch 数据源文档](https://grafana.com/docs/grafana/latest/datasources/cloudwatch/#endpoint)里可以读到这些改动的更多细节。

## Grafana Enterprise 的查询缓存

让 Grafana 临时缓存数据源查询结果，可以加快 dashboard 加载、降低 API 成本、并减少被 API 限流或节流的概率。这个呼声很高的功能现在对所有 backend data source 生效。你可以[在文档里读到更多](https://grafana.com/docs/grafana/latest/enterprise/query-caching/)。

## Grafana Enterprise 报表支持模板变量

如果你要从一个使用模板变量的 dashboard 生成报表，现在可以为每份报表选择要渲染的具体取值。这让定制报表更容易，也能从同一个 dashboard 生成多个版本。你可以[在报表文档里读到这个 7.5 功能](https://grafana.com/docs/grafana/latest/enterprise/reporting/#choose-template-variables)。

## Grafana Enterprise 活跃用户上限

如果你超过了 Grafana Enterprise 许可允许的活跃用户数，新用户或非活跃用户将无法登录你的实例。（活跃用户的定义是过去 30 天内登录过 Grafana 的用户。）你应该已经从客户成功经理那里收到了详细信息，也可以[在许可文档里读到这些限制](https://grafana.com/docs/grafana/latest/enterprise/license-restrictions/)。

## 变更日志

完整的新功能、变更和 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 升级 Grafana

[今天就可以下载 Grafana 7.5，或在云端试用](https://grafana.com/get/)。

上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus)、[日志用 Loki](https://grafana.com/oss/loki/) 和[追踪用 Tempo](https://grafana.com/oss/tempo) 最省事的方式是 Grafana Cloud，而且[我们最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/)。如果你还没在用 Grafana Cloud，[今天免费注册](https://grafana.com/auth/sign-up/create-user)，看看哪个套餐适合你的用例。

升级 Grafana 安装的更多信息见[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/)。

想开始用 Grafana？[看这个 webinar](https://grafana.com/go/getting-started-with-grafana/)，里面有 UI 和配置的演示。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈参与贡献的 Grafana 用户！

## 总结

- **7.5 的定位是 8.0 前的最后一站**：小版本、无破坏性架构变更，适合当作常规升级；真正的大改动留给 6 月的 8.0。
- **Loki 告警是这次最有分量的功能**：日志到告警的链路打通，但求值仍走 Grafana 的告警引擎，规则写法和 Prometheus 风格告警一致，别期待 Loki 侧的 ruler 语义。
- **饼图是重写而非修修补补**：配色、legend、overrides、field 选项全部对齐内置可视化，且仍标着 beta，生产 dashboard 上要留意行为变化。
- **Tempo 数据源配置方式变了**：不再走 tempo-query 的 Jaeger 响应，升级后要改成直连 Tempo 配置里的端口，老配置文件需要同步改。
- **付费功能边界要分清**：query caching（现已覆盖全部 backend data source）、报表模板变量、活跃用户上限都是 Grafana Enterprise 能力，OSS 版没有。
