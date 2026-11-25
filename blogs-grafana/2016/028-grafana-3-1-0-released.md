# Grafana 3.1.0 发布

> 原文标题：Grafana 3.1.0 Released
> 原文链接：https://grafana.com/blog/grafana-3-1-0-released/
> 发布日期：2016-07-13

---

## 核心要点

- v3.1.0 稳定版的最大变化是把 dashboard 变成可移植文件：导出时把数据源名字与指标前缀抽出来，导入时再指定，同一份 JSON 能装进另一套 Grafana 实例。
- 新增 **Constant** 类型的 template variable，专门承载指标前缀这种「分享时才知道取值」的字符串，让导出文件不必写死环境信息。
- 时间范围与 template variable 取值始终同步进 URL，复制地址栏即可复现同一视图，不再依赖 Share 弹窗。
- 服务端开始把自身运行指标按配置文件里的 interval 写入 Graphite，配套的 Internal Grafana Stats dashboard 覆盖数据代理耗时分位、请求速率、搜索与加载/保存耗时、登录次数。
- 三处 breaking change：日志格式变更、Graph panel 移除 Graphite PNG 渲染、不能再从 ES 或 Influx 0.8 里迁入 1.x 的 dashboard。

## 导读

这篇是 Grafana 3.1.0 的发布公告，回答的是「这一版解决了什么样的日常摩擦」。答案集中在两件事上：dashboard 的搬运和 dashboard 的复现——前者靠可移植导出格式加 Constant 变量，后者靠时间范围与变量值与 URL 的强制同步。同时它还开了个新口子：Grafana 开始上报关于自己的指标，于是「看板的看板」第一次成为官方能力。读完你会清楚升级能换来什么、三处 breaking change 分别踩在哪，以及为什么这一版之后分享一份 dashboard 才真正等于分享一个链接。

---

Grafana 3.1.0 稳定版现在可以下载了！

## 发布亮点

- **[Grafana.net](https://grafana.net) 上的 dashboard 仓库**：现在可以在这里发现和上传 dashboard。
- **Dashboard** 的时间范围和变量取值现在始终与 URL 同步。
- **Constant template variable** 已加入，让 dashboard 分享更容易（可用作指标前缀）。
- **Singlestat** 现在可以把数值区间映射成文本。
- **Metrics**：Grafana 现在支持上报关于自身的指标。
- [完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)

下载 Grafana 3.1。Dashboard 见 [Grafana.net](http://Grafana.net)。

### 发现并分享 dashboard

本次发布的主要新特性，是能把 dashboard 导出成更便于携带的格式，这样你就能分享给别人，或者导入到另一个 Grafana 实例，而不必手工去改数据源名字或指标前缀。导入过程现在会要求你指定这份 dashboard 所需要的数据源和指标前缀。

你可以到 [Grafana.net](https://grafana.net) 上发现和分享 dashboard。那里已经有相当数量的 dashboard 了。

你可以按自己使用的数据源或 collector 来过滤。目前已经有 Graphite、Collectd、Prometheus、node exporter、AWS CloudWatch、Memcached 和 Nginx 的 dashboard。

任何人都可以在 [Grafana.net](http://Grafana.net) 上分享 dashboard：登录后进个人资料页，点侧边导航里的 dashboards 链接，然后按 `Upload dashboard` 按钮。记得在 dashboard 的 markdown readme 部分写得非常详细——描述这份 dashboard，以及你所用 collector 的每一项相关细节与配置。

> 💡 **译注**：在 3.1 之前，一份 dashboard 的 JSON 里到处是写死的东西——每条 query 的 target 里都带着数据源名字和指标前缀（比如 `collectd.<host>.cpu` 里的 `collectd`）。换一套环境导入，要么全文替换，要么一条条 query 手工改。3.1 的做法是把这两类字符串从「查询内容」提升为「导入参数」：导出时记下它们，导入时问一次，由 Grafana 回填到所有 query。Constant 变量是配套的一环——把前缀写成一个常量变量（如 `$prefix`），全篇 query 引用它，导入时只需要改这一处。代价也随之转移到 readme 上：导入的人如果不知道原环境的前缀是什么，流程再顺也填不对，这正是原文反复强调 readme 要「非常详细」的原因。

{{< figure src="/images/posts/grafana/028-grafana-3-1-0-released/01-portable-dashboard.svg" caption="可移植导出的三段：导出时把数据源名与指标前缀参数化，中间经 Grafana.net 仓库分发，导入时再指定取值并重写 query。" >}}

### Dashboard 的 URL

在 Grafana 3.1 里，当前时间范围和 template variable 取值始终同步到 URL。这使得你随时可以把当前的 Grafana URL 复制给同事，而不必使用 Share 弹窗。

> 💡 **译注**：上一节解决的是「跨实例搬运」，这一节解决的是「在同一实例里复现现场」。时间范围和变量值一旦进了 URL，dashboard 就从「一个需要手动调到某个状态的页面」变成「一个状态可寻址的资源」：贴链接、存书签、浏览器前进后退都成立，排障时把出事那一刻的地址发到群里，对方看到的就和你看到的是同一张图。原文特意点出「不必再用 Share 弹窗」，是因为弹窗生成的是另一套链接，只有点过它才存在；而 URL 同步是默认行为，不需要任何额外动作。

{{< figure src="/images/posts/grafana/028-grafana-3-1-0-released/02-url-state.svg" caption="时间范围与各 template variable 的取值都成为查询参数，因此凡是「重新加载地址」的动作都能还原同一现场。" >}}

### 内部指标

想要关于「看指标」这件事的指标吗？你当然想！在这个版本里，我们加上了把 Grafana 自身指标发送到 graphite 的支持。发送间隔和服务器可以在配置文件里配置。Grafana.net 上已经有一份名叫 [Internal Grafana Stats](https://grafana.net/dashboards/55) 的内部指标 dashboard，play 站点上还有这份 [dashboard 的在线 demo](https://play.grafana.org/dashboard/db/internal-grafana-stats)。这份 dashboard 包含以下几张图：

- 数据代理请求耗时，以分位数表示
- 数据代理请求数 / 秒
- dashboard 搜索耗时、加载 / 保存
- 登录次数

> 💡 **译注**：Grafana 本身不存指标，它只是查询前端，所以「让 Grafana 汇报自己」必须借一个外部 TSDB——这一版选的是 Graphite，配置里给出 interval 和 server 即可。这条回路的价值在于把 Grafana 自己也变成被监控对象：数据代理的分位耗时能区分「后端数据源慢」还是「前端慢」，dashboard 搜索与加载耗时能看出元数据规模是不是已经拖累体验，登录次数则是最粗的活跃度信号。但要注意方向是「推出去、再读回来」，所以一旦 Graphite 不可用，你既看不到业务图，也看不到 Grafana 自己的健康度——监控系统自己失明，是这套设计绕不开的边界。

{{< figure src="/images/posts/grafana/028-grafana-3-1-0-released/03-self-metrics.svg" caption="Grafana 按配置的 interval 把自身指标推给 Graphite，再由 Internal Grafana Stats 这份 dashboard 读回来，形成「监控者监控自己」的闭环。" >}}

### 破坏性变更

- **Logging**：日志格式已更改，以改进日志过滤。
- **Graphite PNG**：Graph panel 不再支持 Graphite PNG（请改用 Grafana 原生的 PNG）。
- **Migration**：不再能够从存储在 ES 或 Influx 0.8 里的 1.x dashboard 迁移。

> 💡 **译注**：Graphite PNG 指的是让 Graph panel 把图「外包」给 graphite-web 的 `/render` 接口去画，浏览器拿回一张现成的图片。这条路径在早期是为了复用 Graphite 的绘图能力，但它同时绕过了 Grafana 自己的渲染管线——阈值、颜色覆盖、图例、注释这些配置在服务端画出来的图上一律不生效。移除它，等于宣布所有渲染都归 Grafana 客户端负责，行为才可能一致。反过来说，升级后仍依赖 Graphite PNG 的旧面板需要逐个换回原生渲染，这是这一版最容易被忽略的迁移动作。

### 感谢

非常感谢所有通过提交 PR、bug 报告和反馈来贡献的 Grafana 用户！

下载 Grafana 3.1。Dashboard 见 [Grafana.net](http://Grafana.net)。

---

## 总结

- **这一版的主题是「dashboard 作为可交换资产」**：可移植导出格式 + Constant 变量解决跨实例搬运，URL 同步解决同实例复现，两者合起来才让「分享一份 dashboard」变成可交付的动作而不是口头描述。
- **导入体验的上限取决于分享者的 readme**：数据源和前缀能在导入时填，但填什么只有原作者知道；写得含糊，导入者拿到的就是一堆空图。
- **自身指标只写到 Graphite**：2016 年的 Grafana 没有内置指标存储，想监控它就得先有一个 Graphite；解析后端和前端性能瓶颈的思路是看数据代理耗时的分位数。
- **升级前先盘一遍三处 breaking change**：日志格式变更会影响任何按固定格式匹配日志的采集规则，Graphite PNG 面板需要改回原生渲染，1.x 时代存在 ES / Influx 0.8 里的老 dashboard 必须在升级前导出迁移。
- 一句话：3.1 把 Grafana 从「画图的页面」往「可分享、可回溯、可自监控的看板平台」推了一步。
