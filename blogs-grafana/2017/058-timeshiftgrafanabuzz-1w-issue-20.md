# timeShift(GrafanaBuzz, 1w) 第 20 期：Grafana 4.6.1 修掉五个 bug，GrafanaCon EU 征稿截止

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 20
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-20/
> 发布日期：2017-11-04

---

## 核心要点

- **Grafana 4.6.1 发布**，只含五个 bug 修复，没有新功能；其中最值得看的是「认证代理后面的插件 JS 加载」这条（[#9509](https://github.com/grafana/grafana/issues/9509)），它决定你部署在 nginx / oauth2-proxy 后面时插件面板是不是空白。
- 其余四条修复：Singlestat 用「save dashboard as」时丢失阈值、Graph 的 series override 取色器、Go 改用 1.9.2 构建、Graphite 注解 tooltip 在值为 undefined 时渲染成空串。
- **GrafanaCon EU 的 CFP 本周截止**，投稿数量「非常多」，接下来几周做筛选；演讲者确认后会陆续加到官网。
- **GrafanaCon 普通票开售**：早鸟票已售完，2018 年 3 月 1–2 日在阿姆斯特丹，两天议程围绕 Grafana 及 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes。
- 本期 5 篇社区文章都属「把非标准数据源接进 Grafana」：PRTG、InterSystems Caché/Ensemble/HealthShare、XIV 存储、InfluxDB，共同手法是先落成一种可查询的时序数据再画。
- 本周贡献者是 **@akshaychhajed**，把仓库里一批用极老版本 docker-compose 写的内部测试文件全部升级到最新版本。

## 导读

这是 2017 年 11 月第一周的 timeShift 周报，回答的是「4.6.1 到底修了什么，以及接下来两个月 Grafana 的人在哪」。版本层面很轻——五个 bug 修复，没有功能，但其中一条修的是认证代理下插件 JS 被登录页 HTML 顶掉的问题，这个故障症状（面板空白）和病因（代理把 302 当 200 透传）之间离得很远，所以值得单独画一遍。活动层面很密：Øredev、InfluxDays、一场 Weaveworks 的线上会、FOSDEM 2018 的 CFP 截稿，再加隔年 3 月的 GrafanaCon EU。读完你能拿到三件事：4.6.1 该不该升、插件空白这类问题该往哪查、以及 11 月这几个时间点分别卡在什么日子。

---

这一周除了推出 Grafana 4.6.1，我们还在忙着准备接下来的活动。在欧洲，我们会去瑞典马尔默演讲并赞助已经售罄的 Øredev 大会（11 月 7–11 日）；在西海岸，我们会去旧金山演讲并赞助 11 月 14 日的 InfluxDays。希望能在其中某场活动上跟你打个招呼。

我们本周还关闭了 GrafanaCon EU 的演讲征稿窗口。我们收到了数量惊人的优秀投稿，接下来几周会做筛选。演讲者确认后我们会把他们加到网站上，记得关注。社区如此热衷于分享 Grafana 与开源监控方面的知识，我们非常高兴。

#### 最新发布

Grafana 4.6.1 增加了一些 bug 修复：

- Singlestat：使用「save dashboard as」时丢失阈值 #96816
- Graph：修复 series override 取色器 #97151
- Go：改用 golang 1.9.2 构建 #97134
- Plugins：修复认证代理（auth proxy）后面加载插件 js 文件的问题 #95092
- Graphite：注解 tooltip 在值为 undefined 时应渲染成空字符串 #9707

立即下载 Grafana 4.6.1

（译注：原文这几行的编号疑似把 issue 号与评论数粘在了一起，例如 `#96816` 应读作 issue #9681，`#95092` 应读作 #9509。这里保留原文写法，方便你回原文核对。）
这五条里，只有插件那条会被普通用户直接看见——症状是 dashboard 上某块面板全白，而其他面板都正常。它的请求路径值得单独看一下，因为出问题的环节不在 Grafana 里：

{{< figure src="/images/posts/grafana/058-timeshiftgrafanabuzz-1w-issue-20/01-plugin-js-behind-proxy.svg" caption="插件的前端 JS 是一次独立静态资源请求，要穿过认证代理；代理若返回登录页 HTML，浏览器会把它当 JS 解析并失败，插件因此未注册，面板空白。" >}}

> 💡 **译注**：为什么这条修复值得从「一堆 bug fix」里单拎出来？因为它的排查方向是反直觉的——Grafana 日志正常、dashboard 其他面板正常、浏览器网络面板里那条请求甚至可能显示 200，唯一异常是「内容是 HTML 不是 JS」。凡是在 Grafana 前面架了 nginx auth_request 或 oauth2-proxy 的部署，插件的 `module.js` 都是独立请求，跟主应用走不同的 URL 前缀，鉴权规则漏掉这个前缀时，请求被重定向到登录页，而重定向被当成 200 透传回来，浏览器就得把一段 HTML 当 JavaScript 执行——报的是语法错误，看起来却像是插件本身坏了。升级能修，但更根本的是把插件静态资源路径也纳入鉴权白名单。

#### 博客圈

[**FOSDEM 2018 Monitoring & Cloud Devroom 征稿**](https://docs.google.com/document/d/1X2ntRpmY58r4iwAxfjk0yhxfVYcK9Xu56qhwR4uD6Og)：FOSDEM 2018 的 Monitoring & Cloud Devroom 现已开放征稿，大会于 2018 年 2 月 3–4 日在比利时布鲁塞尔举行。FOSDEM 是欧洲首屈一指的开源大会，覆盖面很广。Monitoring and Cloud devroom 去年是人气很高的一个 devroom，务必在 11 月 26 日截止前提交你的演讲！

[**PRTG 加 Grafana，爽！**](https://blog.paessler.com/prtg-plus-grafana-ftw)：@neuralfraud 为 PRTG 写了一个插件，让你能直接在 Grafana 里看 PRTG 的数据。这篇文章讲了插件的功能、漂亮的 dashboard 与可视化选项，以及怎么上手。

[**为 mgstat 做一个基于 Grafana 的 GUI——mgstat 是 InterSystems Caché、Ensemble 或 HealthShare 的系统监控工具**](https://community.intersystems.com/post/grafana-based-gui-mgstat-system-monitoring-tool-intersystems-cach%C3%A9-ensemble-or-healthshare)：这是上一篇文章[《为 InterSystems Caché 搭建 Prometheus 监控》](https://community.intersystems.com/post/making-prometheus-monitoring-intersystems-cach%C3%A9)的续篇，讲的是如何把 mgstat 工具的结果可视化。文章拆成两部分：采集哪些统计项，以及这些统计项是怎么采集的。

[**用 Grafana 和 InfluxDB 查看 XIV 主机性能指标**](https://allanmcaleavyblog.wordpress.com/2017/11/03/using-grafana-inlfuxdb-to-view-xiv-host-performance-metrics/)：Allan 想对主机正在做什么有一个统一视图，但 XIV 的 GUI 一次只允许显示 12 台主机——限制极大。这是一个系列文章的第一篇，讲如何收集和解析主机数据，并在 Grafana 里可视化。

[**用 Grafana 和 InfluxDB 做服务遥测 - 第一部分：简介**](https://ruimarques.io/blog/service-telemetry-with-grafana-and-influxdb-part-i-introduction/)：这是一个新系列的第一篇，会带你走完搭建一套可用于生产环境的方案的全过程——监控任意应用或服务的实时指标，并配套实用又好看的 dashboard。

#### GrafanaCon 普通票现已开售！

早鸟票已经没有了，但你仍然可以锁定 GrafanaCon 的座位！2018 年 3 月 1–2 日在阿姆斯特丹与我们相聚，两天演讲围绕 Grafana 及周边监控生态，包括 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等。

立即购票

#### Grafana 插件

保持插件更新很重要。插件作者经常加新功能、修 bug，这会让你的插件表现更好。我们把升级做得很简单：自建 Grafana 用 `grafana-cli` 工具，用 Hosted Grafana 的话点一下就能更新。

**Piechart Panel** —— 最新版本的 Piechart Panel 包含以下修复：

- 饼图数值为 0 时新增「No data points」说明
- Donut 现在可以在透明面板下工作
- 可以切换为从饼图中隐藏某条序列
- 在 graph legend 上可以显示值，并可选择小数位数
- 饼图扇区随图例条目一起排序
- 修复 Grafana 4.6 的取色器问题

更新

#### 本周贡献

每周我们都会介绍开源社区做出的一些重要贡献。感谢你们让 Grafana 变得更好！

**@akshaychhajed**

这一周我们收到一个非常棒的 PR。Grafana 里有大量用于内部测试的 docker-compose 文件，它们是用一个非常老版本的 docker-compose 创建的。@akshaychhajed 发来一个 PR，把它们全部转换到最新版本的 docker-compose。Grafana 团队非常感谢！

> 💡 **译注**：这类「把基础设施文件批量升级」的 PR 在统计上看不出价值——它不加功能、不做修复，diff 还很长，但它消掉的是「新人克隆仓库后跑不起测试」这种持续存在的摩擦。docker-compose 的文件格式有几个不兼容的版本节点（1.x 里 `version` 字段的语义、`links` / `depends_on` 的行为都变过），老文件在新版 compose 里启动时经常是「起得来但网络不对」，症状分散、很难归因。所以这类 PR 的收益是「让本地测试环境重新可复现」，而不是文件本身的正确性。

#### 即将到来的活动

在两次代码推送之间，我们喜欢去各类会议和 meetup 演讲、赞助和参加。这个 11 月我们安排了几场很棒的演讲，希望能在其中某场见到你！

**11.7.17 - 11.10.17 | 瑞典马尔默 - Øredev**

Carl Bergquist - Monitoring for Everyone | 当你的产品开始产生价值，你可能想确认系统是否按预期运行、性能是否符合期待。这时候你就开始找一个能验证「一切正常」的东西，也就是监控。但监控是什么？有哪些监控工具？它们最近是怎么演进的？

更多信息

**11.14.17 | 加州旧金山 - InfluxDays**

Dan Cech - Data Visualization & Alerting with Grafana | 用 Grafana 配合 InfluxDB 做出有说服力的数据可视化，并基于被可视化的数据轻松接入告警与通知。

立即注册

**11.15.17 | 美东时间下午 1 点 - 为什么可观测性在现在和将来都重要**

Carl Bergquist | 在理想世界里，应用开发团队对跑在 Kubernetes 上的服务有完整的可观测性。一块完美的 dashboard 能让你发现趋势、快速提升对系统的理解和验证，并给出缓解问题的建议。听起来好得不真实？

欢迎和 Grafana 的首席工程师 Carl Bergquist、Weaveworks 的产品总监 Neil Gehani 一起，了解如何同时开始监控应用与基础设施的最佳实践。

免费报名

{{< figure src="/images/posts/grafana/058-timeshiftgrafanabuzz-1w-issue-20/02-event-timeline.svg" caption="本期出现的五个时间点：11 月连排三场演讲 + 一个 CFP 截止，GrafanaCon EU 落在隔年 3 月。" >}}

顺带说一句 11 月这四场活动的分工：Øredev 和 InfluxDays 是线下大会，讲的是「监控怎么做」和「Grafana 配 InfluxDB 怎么画」；11 月 15 日那场是线上 webinar，主题是 Kubernetes 上的可观测性，和 Grafana 本体无关，讲的是使用场景；FOSDEM 那条是征稿截止，不是活动日期（活动在隔年 2 月）。周报把四件事排在一起，很容易看成一串活动。

#### 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

亲爱的 @grafana 社区，我们必须为后代保存我们的艺术！我们需要一座博物馆，就像 Twitter 上那件史诗级作品 @momv #monitoringLove [pic.twitter.com/dpk3XskTgn](http://pic.twitter.com/dpk3XskTgn)

—— Stephan Erb (@ErbStephan) 2017 年 10 月 30 日

漂亮——我想用一块木头、几颗钉子和彩色线做一件实物版……或者把它十字绣到枕头上 :)

#### Grafana Labs 正在招人！

我们热爱开源软件，也享受解决复杂挑战、构建未来的过程。我们的代码来自全球各个角落，我们喜欢和社区一起工作。如果这让你兴奋，那你走运了——我们正在招人！

看看我们的开放职位

#### 我们做得怎么样？

又一个星期结束了！我们做得怎么样？在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_20&pg=timeshiftgrafanabuzz-1w-issue-20&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_20&pg=timeshiftgrafanabuzz-1w-issue-20&plcmt=in-text)。

---

## 总结

- **4.6.1 是纯修复版本，值得升但要挑时机**：五条都是 bug fix，其中三条（Singlestat 阈值丢失、series override 取色器、Graphite 注解 tooltip）属于「配置悄悄坏掉/显示不对」类问题，不会报错，只会让人怀疑自己的配置。
- **插件在认证代理后加载失败，先查代理再查插件**：症状是单个面板空白、日志干净、请求可能返回 200，实际内容是登录页 HTML；插件 JS 走独立 URL 前缀，鉴权规则最容易漏掉它。
- **CFP 截止不代表活动结束**：GrafanaCon EU 收稿窗口本周关闭，但普通票刚开售；11 月这四个「活动」里混着一个征稿 deadline 和一个隔年 3 月的会议，排期时别混。
- **社区文章的固定套路还是「先落数据再画」**：PRTG、Caché、XIV、InfluxDB 四个来源，做法都是把原始指标写进一个 Grafana 能查询的存储，Grafana 负责的始终是最后一段。
- **低价值 PR 未必没有价值**：@akshaychhajed 批量升级 docker-compose 文件，交上去的是可复现的本地测试环境，这类改动的回报在别人踩坑次数上，而不在 changelog 里。
