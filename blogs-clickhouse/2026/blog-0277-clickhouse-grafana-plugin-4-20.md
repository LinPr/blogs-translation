# ClickHouse Grafana 插件的新变化

> 原文标题：What’s new in the ClickHouse Grafana plugin
> 原文链接：https://clickhouse.com/blog/clickhouse-grafana-plugin-4-20
> 发布日期：2026-08-13
> 原文作者：Alex Fedotyev

---

## 核心要点

- **单表模式**（PR #1832）让数据源只需指向一张表、确认列，编辑器就自动简化；在此基础上**紧凑查询模式**（PR #1841）把完整构建器换成一个搜索框 + 类型感知过滤器 + 实时 SQL 预览。
- 展开的日志行按 OpenTelemetry 语义把属性分成 **Resource / Scope / Log** 三段可折叠区块（PR #1829），可对任意值"过滤此项/排除此项"，也可选中日志文本中的子串直接过滤（PR #1738）。
- 插件内置 **3 个 OTel 仪表盘**（PR #1869）：Logs Explorer、Traces Explorer，以及把日志与链路串起来的 per-service 深潜面板。
- 新增**引导式注解编辑器**（PR #1922）与**引导式变量编辑器**（PR #1868）：选一列（含 Map 列里的 key）即自动生成变更检测 SQL 或去重取值 SQL，生成结果始终可编辑。
- 附录列出 20 多条小改动：时间列合并为单个 `ORDER BY` 以改善主键利用、schema 内省按数据源缓存、SQL 校验改用 ClickHouse 官方 lexer 的移植版、后端自身也用 OpenTelemetry 埋点。
- 版本要求：**ClickHouse 数据源 4.20 及以上**；紧凑模式目前只覆盖单表数据源，官方表示要先从真实使用中学习再扩展。

## 导读

这是一篇功能盘点，作者兑现了春天那篇「插件路线图」文章里的大部分承诺。主线很清晰：把"找一条日志、收敛到一个服务、识别一次发布"这类高频动作变得不用写 SQL 就能完成，同时保证完整 SQL 永远只差一次点击。文章按单表模式、点选式调查、开箱仪表盘、少写 SQL 搭仪表盘四条主线展开，末尾附录列了所有不上头条的改进。读完你能判断该不该升级到 4.20、紧凑模式适合什么场景，以及哪些以前必须手写 SQL 的活现在可以交给编辑器生成。

---

今年春天，我写过一篇[关于 ClickHouse Grafana 插件要往哪走](https://clickhouse.com/blog/grafana-plugin-vision)的文章。其中相当一部分现在已经落地。最近的工作与 Grafana Labs 紧密合作完成，聚焦于让找一条日志、收敛到一个服务、识别一次发布这些常见任务变得更快、且不需要 SQL，同时始终确保完整 SQL 距你只有一次点击，以应对更进阶的需求。

## 贡献者 {#contributors}

一如既往，感谢帮助改进这个插件、让所有人受益的开源贡献者和用户。

[aangelisc](https://github.com/aangelisc)、[adamyeats](https://github.com/adamyeats)、[akkikumar72](https://github.com/akkikumar72)、[alyssajoyner](https://github.com/alyssajoyner)、[bossinc](https://github.com/bossinc)、[fabrizio-grafana](https://github.com/fabrizio-grafana)、[fleon](https://github.com/fleon)、[hkrutzer](https://github.com/hkrutzer)、[itsgareth](https://github.com/itsgareth)、[itsmylife](https://github.com/itsmylife)、[iwysiu](https://github.com/iwysiu)、[karl-power](https://github.com/karl-power)、[katebrenner](https://github.com/katebrenner)、[lwandz13](https://github.com/lwandz13)、[MattiasMTS](https://github.com/MattiasMTS)、[mattvella07](https://github.com/mattvella07)、[Orenico10](https://github.com/Orenico10)、[SaiPrasanna9](https://github.com/SaiPrasanna9)、[stackempty](https://github.com/stackempty)、[Tarasusrus](https://github.com/Tarasusrus)

在做用户体验时，我们把精力集中在优化观察到的常见采纳路径上——用 [OpenTelemetry Collector 的 ClickHouse exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter) 把 OpenTelemetry 日志和链路送进 ClickHouse（越来越多地还包括指标），然后再打开 Grafana 做调查。

查询构建器从 v1 起就是插件的一部分，但对新手、或者只想快速过滤事件的用户来说，设计上的低效让手写 ClickHouse SQL 往往更快。最近的工作聚焦于让找一条日志、收敛到一个服务、识别一次发布这些常见任务变得更快、且不需要 SQL，同时始终确保完整 SQL 距你只有一次点击。我们把每个功能对应的 PR 都链了出来，方便你深入查看。

## 搜索优先，SQL 一步之遥 {#search_first_sql_one_click_away}

如果你手头就只有一张存着日志的表，配置数据源不该复杂。单表模式（[#1832](https://github.com/grafana/clickhouse-datasource/pull/1832)）正是为这个场景设计的。把数据源指向你的表，确认列，编辑器就让到一边——给你一个更简单、更聚焦的体验。

![grafana_aug2026_image6.png](https://clickhouse.com/uploads/grafana_aug2026_image6_4cbd16c154.png)

*单表配置模式*

配置好单表模式后，紧凑查询模式（[#1841](https://github.com/grafana/clickhouse-datasource/pull/1841)）会用一个更聚焦的界面取代完整构建器：输入一条日志关键字，插件替你写出查询，而类型感知过滤器、查询历史和实时 SQL 预览帮你细化它。生成的 SQL 始终可以复制或直接编辑。

虽然紧凑编辑器目前只适用于单表配置，但这与 Grafana 的常见用法完美契合——用户会为特定的日志或链路流创建专用数据源。例如，你可以轻松创建 "Logs - Prod"、"Logs - Staging" 等等。这种做法不仅提供聚焦体验；想试试的话，只需为你的特定表创建一个定向数据源，打开 Explore，然后告诉我们它在你的工作流里表现如何。

![grafana_aug2026_image4.png](https://clickhouse.com/uploads/grafana_aug2026_image4_8e21d4030f.png)

*Explore 中的紧凑查询模式，含搜索框、类型感知过滤器、查询历史和实时 SQL 预览*

*注*：早期用户反馈，希望在紧凑模式里能为日志显示自定义字段/列，无论是用 OpenTelemetry 还是自定义 schema（比如 Query 日志）。这已经通过 PR [#2108](https://github.com/grafana/clickhouse-datasource/pull/2108) 中的改进解决，会包含在下一版插件构建中。

## 点着调查，而不是打字 {#investigate_by_clicking_not_typing}

大多数调查都是迭代的：你先搜索，检查结果，然后通过添加或移除过滤器来收窄或放宽范围。最新的插件改进让你能顺着这个流程一路点下去，无需编辑 SQL。

展开的日志行现在把 OpenTelemetry 属性组织成可折叠的 Resource、Scope 和 Log 三个区块（[#1829](https://github.com/grafana/clickhouse-datasource/pull/1829)）。从这里，你可以对任意值做"过滤此项"或"排除此项"；已生效的过滤器会被高亮，再点一次即可移除（[#1824](https://github.com/grafana/clickhouse-datasource/pull/1824)）。你还可以选中一条日志消息中的文本，直接按该子串过滤（[#1738](https://github.com/grafana/clickhouse-datasource/pull/1738)）。

![grafana_aug2026_image3.png](https://clickhouse.com/uploads/grafana_aug2026_image3_3ed6aa15e5.png)

*选中文本高亮即可按该片段过滤*

此外，对于仪表盘，ad hoc 过滤器现在能发现 ClickHouse Map 列内部的 key 和 value，并能跨多张表应用过滤（[#1793](https://github.com/grafana/clickhouse-datasource/pull/1793)、[#1757](https://github.com/grafana/clickhouse-datasource/pull/1757)）。无论你是点选添加过滤器，还是通过查询构建器添加，别名和 OpenTelemetry Map key 的解析都保持一致。

![grafana_aug2026_image5.png](https://clickhouse.com/uploads/grafana_aug2026_image5_a1ac926f0c.png)

## 开箱即用的仪表盘——连上就有用 {#outofthebox_dashboards_useful_the_moment_you_connect}

随着 OpenTelemetry 成为采集和存储日志、链路的事实行业标准，ClickHouse 也针对大规模处理这类数据做了独到的调优。为确保你能立刻从这些数据中获得价值，插件现在开箱即提供三个 OpenTelemetry 仪表盘（[#1869](https://github.com/grafana/clickhouse-datasource/pull/1869)）：Logs Explorer、Traces Explorer，以及把日志与链路串起来的 per-service 深潜。

这些 panel 完全可交互，带有过滤器、注解、每个服务的日志样本 panel，同样的还有链路和服务仪表盘的 KPI 与 top errors。

![grafana_aug2026_image2.png](https://clickhouse.com/uploads/grafana_aug2026_image2_8cae5f8d2c.png)

## 搭仪表盘少写 SQL {#less_sql_for_dashboard_scaffolding}

构建更丰富的仪表盘往往意味着加变量和注解，但在此之前两者都要求用户写底层 SQL。这给"让仪表盘可过滤"或"在图上标出部署"这类常见任务增加了不必要的复杂度。

新的注解编辑器（[#1922](https://github.com/grafana/clickhouse-datasource/pull/1922)）提供引导式体验：选一个要监控的列，比如 `service.version`，插件自动生成变更检测 SQL。这让变更和回滚都能被识别，从而让部署与回滚在图上显示为不同的标记。引导式变量编辑器（[#1868](https://github.com/grafana/clickhouse-datasource/pull/1868)）工作方式类似：选一列（包括 Map 列中的一个 key），它生成取该列去重值所需的 SQL。两个编辑器里，生成的 SQL 都保持可见、可编辑，且你的改动优先生效。

![grafana_aug2026_image7.png](https://clickhouse.com/uploads/grafana_aug2026_image7_25d8a06d13.png)

*注解编辑器的变更检测预设，以及引导式变量编辑器*

---

## 今天就上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1537-get-started-today-sign-up&utm_blogctaid=1537)

---

## 试一试 {#try_it}

想试用插件，请确保你使用的 [ClickHouse 数据源](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)是 4.20 或更高版本（从 Grafana 插件目录安装或更新），然后把数据源指向你的 OpenTelemetry 表。

所有这些改进背后的原则，就是我们在春天定下的那条：常见任务不该需要 SQL，但当你需要时，SQL 应该永远只差一次点击。如果你在用 ClickHouse + Grafana，你能给我们的最有价值的反馈，就是体验在哪些地方仍然挡着你的路。紧凑查询模式有意从单表数据源起步，这样我们可以在推向更多场景前先从真实使用中学习。

> 💡 **译注**：为什么"紧凑模式只支持单表"不是偷懒，而是一种降低风险的顺序？因为 SQL 自动生成的质量取决于插件对 schema 的了解程度——单表模式下列类型、时间列、级别列都是确定的，生成的查询边界清晰、容易验证；一旦放开到 join 或跨表，插件就得猜测表关系，生成的 SQL 出错时用户很难判断是插件猜错了还是数据本身有问题。先收窄范围拿到真实反馈，再放开，比一上线就覆盖所有场景更容易收敛。

## 附录：其他所有已发布的内容 {#appendix_everything_else_that_shipped}

并非每一项改进都值得一个大标题。这些变化单独看很多都很小，但合在一起让插件更快、更可靠、更好用。

1. **更聪明的构建器。** 常规日志列会被自动识别（[#1791](https://github.com/grafana/clickhouse-datasource/pull/1791)）；tooltip 直接链到相关文档（[#1790](https://github.com/grafana/clickhouse-datasource/pull/1790)）；一个共享的 schema 选择器现在同时支撑构建器、变量编辑器和注解编辑器（[#1828](https://github.com/grafana/clickhouse-datasource/pull/1828)）。时间列也被合并进单个 `ORDER BY`（[#1695](https://github.com/grafana/clickhouse-datasource/pull/1695)），以更好地利用主键。Explore 可以在指标图下方展示原始日志样本（[#1744](https://github.com/grafana/clickhouse-datasource/pull/1744)），属性列除了 Map 还可以用 JSON 类型（[#1866](https://github.com/grafana/clickhouse-datasource/pull/1866)）。
2. **更好的性能。** schema 内省按数据源缓存（[#1787](https://github.com/grafana/clickhouse-datasource/pull/1787)）；快速 trace ID 查表不再绑定 OpenTelemetry 模式（[#1786](https://github.com/grafana/clickhouse-datasource/pull/1786)）。
3. **为 Grafana 13 做好准备。** 兼容性工作为 Grafana 13 清出了道路，同时不改变在 Grafana 11.6 或 12.x 上的行为（[#1861](https://github.com/grafana/clickhouse-datasource/pull/1861)、[#1863](https://github.com/grafana/clickhouse-datasource/pull/1863)）。
4. **更高的可靠性。** span link 会打开正确的关联链路（[#1890](https://github.com/grafana/clickhouse-datasource/pull/1890)），SQL 校验现在使用 ClickHouse 自家 lexer 的移植版（[#1778](https://github.com/grafana/clickhouse-datasource/pull/1778)）。
5. **自我可观测性。** 插件后端已用 OpenTelemetry 埋点，并为其 span 定义了机器可读的契约（[#1734](https://github.com/grafana/clickhouse-datasource/pull/1734)、[#1735](https://github.com/grafana/clickhouse-datasource/pull/1735)）。
6. **归属与身份。** 开启 header 转发后，查询可以把 Grafana 用户的身份带进 ClickHouse，用于行策略、配额和查询日志归属（[#1797](https://github.com/grafana/clickhouse-datasource/pull/1797)）。本次发布还为 Grafana 的 SQL 抽象添加了基础支持（[#1756](https://github.com/grafana/clickhouse-datasource/pull/1756)）。

---

## 总结

- **升级门槛是 4.20**：低于这个版本，单表模式、紧凑查询模式、开箱仪表盘、引导式变量/注解编辑器都不存在；升级只需在 Grafana 插件目录更新数据源。
- **紧凑模式的价值在"少点几下"而非"少写 SQL"**：输入关键字即生成查询，类型感知过滤器与实时 SQL 预览让用户随时能看到自己被生成的 SQL 长什么样，避免黑盒感。
- **点选式调查是这版最实用的部分**：Resource/Scope/Log 分段 + 过滤此项/排除此项 + 高亮文本过滤，把"加一个条件、看结果、再删掉"的循环完全变成鼠标操作。
- **Map 列的 ad hoc 过滤是仪表盘场景的关键补齐**：以前 Map 里的 key 无法被过滤器发现，现在 key/value 都能枚举，且别名与 OTel key 的解析保持一致。
- **干净的主键利用来自细节**：多个时间列合并成单个 `ORDER BY`、schema 内省缓存，这类改动不会出现在发布说明的主线上，却直接影响查询延迟。
- **单表限制意味着适用边界清晰**：跨表 join 的日志场景仍需退回 SQL 编辑器，或者先把数据整理成单表 / view 再用紧凑模式。
