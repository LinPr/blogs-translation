# timeShift(GrafanaBuzz, 1w) 第 21 期：官方 Azure 数据源插件、Grafana 4.6.1 与 GrafanaCon EU 新讲者

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 21
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-21/
> 发布日期：2017-11-11

---

## 核心要点

- Grafana Labs 与 Microsoft 的 Azure 团队合作，为 Grafana 打造**官方 Azure 数据源插件**，本周双方各发一篇文章，从各自视角讲这次协作。
- **Grafana 4.6.1** 是一次纯 bug 修复版本：Singlestat 在「save dashboard as」后丢失阈值、Graph 的序列覆盖取色器、改用 Go 1.9.2 构建、auth proxy 后面插件 js 文件加载失败、Graphite annotation tooltip 未定义时应渲染空串。
- Stockholm 团队本周在瑞典 Malmö 参加 Øredev——北欧最大的开发者会议之一，其余同事只能靠 Twitter 围观；Carl Bergquist 的演讲「Monitoring for Everyone」视频在会议结束一天后即上线。
- **GrafanaCon EU 公布第二批讲者**：Bloomberg、Tinder、CERN、Automattic、Fastly 的人陆续加入，大会定于 2018 年 3 月 1–2 日在阿姆斯特丹举行。
- 社区侧值得一看的是 grada——一个把任意 Go 代码的时间序列喂进 Grafana 面板的概念验证；此外 Go 语言八周年一文里也提到了 Grafana Labs。
- 本期推文来自 Kubernetes 联合创始人 Brendan Burns，转的是「用 Grafana 监控 Azure 应用与服务」这条消息。

## 导读

这一期周报的主线是 Azure：一周之内，Grafana Labs 与 Microsoft 同时宣布官方 Azure 数据源插件，一家讲「我们为什么敬重 Microsoft 拥抱开源」，一家讲「这个插件怎么上手」，两条叙事合起来才是这次合作的全貌。产品侧只有 Grafana 4.6.1 这个补丁版，五条修复全是回归问题，其中「auth proxy 后面插件 js 加载失败」最值得注意，因为它牵涉的是 Grafana 部署在反向代理/SSO 之后时的一条真实故障路径。剩下的是周报的固定栏目：六篇社区文章、GrafanaCon EU 的第二批讲者与门票、11 月两场活动，以及一条来自 Brendan Burns 的推文。读完你能知道这一周该升级什么、该报名什么、以及社区又拿 Grafana 去画了什么奇怪的东西。

---

本周 Stockholm 团队去了瑞典 Malmö 参加 Øredev——斯堪的纳维亚最大的开发者会议之一，而 Grafana Labs 的其余同事只能靠 Twitter 上的帖子间接感受现场。我们还宣布了与 Microsoft Azure 团队的合作：为 Grafana 打造官方 Azure 数据源插件。同时，GrafanaCon 的下一批讲者也已公布。很棒的一周！

## 最新版本

Grafana 4.6.1 包含若干 bug 修复：

- Singlestat：使用 save dashboard as 后阈值丢失 #96816
- Graph：修复序列覆盖（series override）的颜色选择器 #97151
- Go：改用 golang 1.9.2 构建 #97134
- Plugins：修复在 auth proxy 后面加载插件 js 文件的问题 #95092
- Graphite：annotation 的 tooltip 在值为 undefined 时应渲染为空字符串 #9707

**立即下载 Grafana 4.6.1**

> 💡 **译注**：这五条里只有第四条不是「面板上的小毛病」，而是部署形态带来的真故障。Grafana 放在 nginx、oauth2-proxy 这类鉴权代理后面是常见做法，问题在于插件的前端资源（`/public/plugins/<id>/module.js` 之类的文件）是由浏览器按普通静态请求去取的，一旦代理把这类请求当成「未登录」拦掉或改写，插件面板就会整块白屏，而 Grafana 自己的日志看起来一切正常。修好它意味着插件机制终于承认了「Grafana 不总是直接面对浏览器」这个事实——这条经验后来在 Grafana 的 sub-path 部署、iframe 嵌入场景里被反复验证。

## 来自博客圈

[**Grafana 推出 Microsoft Azure 数据源**](https://grafana.com/blog/2017/11/10/grafana-and-microsoft-azure/)：在这篇文章里，Grafana Labs 联合创始人兼 CEO Raj Dutt 谈了这个新的 Azure 数据源、两个团队之间的协作，以及他有多欣赏 Microsoft 对开源软件的拥抱。

[**用 Grafana 监控 Azure 服务与应用**](https://azure.microsoft.com/en-us/blog/monitor-azure-services-and-applications-using-grafana/)：延续 Azure 这个话题，Azure 团队也发了一篇文章讲这次协作以及由此产生的插件。Ashwin 讲了这个项目因何而起，并给出了一些可以深入阅读、快速上手的链接。

[**Monitoring for Everyone**](https://vimeo.com/241968477)：Øredev 大会的组织者只用一天就把演讲视频放了出来，Bravo！Carl Bergquist 这场演讲是对监控「为什么做、做什么、怎么做」的一次很好的概览。

[**Go 的八年**](https://blog.golang.org/8years)：这篇文章是为 Go 诞生八周年而写，讨论了这门语言的成长与流行程度。在文中「Go 对开源的影响」一节里看到我们自己，实在令人激动。祝贺 Go，也祝它未来更多年继续成功！

[**用 Grafana 做一个 DIY dashboard**](https://appliedgo.net/diydashboard/)：Christoph 想试试如何把自己代码里的时间序列送进 Grafana dashboard。他写了一个叫 [grada](https://github.com/christophberger/grada) 的概念验证，用来把任意 Go 代码接到 Grafana 的面板上。

[**用开源 Grafana 与 InfluxDB 可视化时序数据**](https://thenewstack.io/visualize-time-series-data-open-source-grafana-influxdata/)：我们的 Carl Bergquist 与 InfluxData 的 Gunnar Aasen 合写了一篇文章，讲如何把 Grafana 和 InfluxDB 一起用。这是两人今年早些时候参与的[网络研讨会](https://vimeo.com/216078695)的后续。

> 💡 **译注**：grada 这条值得多想一层。Grafana 的数据源插件都要求后端能被查询——Prometheus、InfluxDB、Graphite 各有一套查询协议；而 grada 反过来做：让 Go 程序自己去实现一个「能被 Grafana 查」的端点，等于把「先落库、再出图」的两段式改成了「进程内直接供数」。这类思路适合调试期的临时指标（比如一次压测里的内部计数器），代价是没有历史数据、没有降采样，进程一停图就空了——它补的是「快速看一眼」的空位，不是时序数据库的替代品。

## GrafanaCon EU

GrafanaCon EU 的筹备正在推进，我们很高兴公布新一批讲者！我们会持续确认讲者，请留意 [grafanacon.org](https://grafanacon.org)。以下是本次新增的讲者：

- **Stig Sorensen** —— HEAD OF TELEMETRY，BLOOMBERG
- **Sean Hanson** —— SOFTWARE DEVELOPER，BLOOMBERG
- **Utkarsh Bhatnagar** —— SR. SOFTWARE ENGINEER，TINDER
- **Borja Garrido** —— PROJECT ASSOCIATE，CERN
- **Abhishek Gahlot** —— SOFTWARE ENGINEER，Automattic
- **Anna MacLachlan** —— CONTENT MARKETING MANAGER，Fastly
- **Gerlando Piro** —— FRONT END DEVELOPER，Fastly

**GrafanaCon 门票现已开售！**

既然已经看到一部分讲者阵容，今天就为自己锁定 GrafanaCon EU 的席位吧！2018 年 3 月 1–2 日，来阿姆斯特丹参加为期两天的演讲，内容围绕 Grafana 以及它周边的监控生态，包括 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。

**立即购票**

## 即将举行的活动

在写代码之余，我们喜欢去各种会议和 meetup 演讲、赞助和参会。今年 11 月我们排了几场很棒的演讲，希望能在其中一场见到你！

**11.14.17 | San Francisco, CA - InfluxDays**

Dan Cech —— Data Visualization & Alerting with Grafana：用 Grafana 搭配 InfluxDB 做出有说服力的数据可视化，并基于正在可视化的数据轻松接入告警与通知。

**立即注册**

**11.15.17 | 1PM EST - Why observability matters—now and in the future**

Carl Bergquist：在理想世界里，应用开发团队对自己跑在 Kubernetes 上的服务拥有完整的可观测性。一块完美的 dashboard 能让你发现趋势、快速加深对系统的理解与验证，并就如何缓解问题给出建议。听起来好得不像真的？

来听 Grafana 首席工程师 Carl Bergquist 与 Weaveworks 产品总监 Neil Gehani 讲讲，如何同时开始监控你的应用与基础设施，以及有哪些最佳实践。

**免费报名**

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

现已可用：用 Grafana 监控 Azure 应用与服务！<https://t.co/qGtQ9V7HXs>

> 来自 Azure 监控团队的超棒作品，Azure 容器集成即将到来！—— brendandburns (@brendandburns) 2017 年 11 月 10 日

能让 Kubernetes 的联合创始人发推聊 Grafana，感觉相当棒！

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

又一周过去了！我们做得如何？在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user)。

---

![4.6.1 修的那条插件加载路径：浏览器经鉴权反向代理访问 Grafana，插件的 js 资源是独立静态请求，代理一旦拦掉就只剩白屏面板。](/images/posts/grafana/060-timeshiftgrafanabuzz-1w-issue-21/01-auth-proxy-plugin-loading.svg)

## 总结

- **Azure 官方数据源是这一周真正的新闻**：它意味着 Grafana 的数据源清单里多了一个由云厂商自己维护的一等公民，此后 Azure Monitor 的指标不再需要中间导出器转一道手。
- **4.6.1 是补丁版，不是升级目标本身**：五条修复里只有 auth proxy 那条会影响可用性，其余是面板显示问题；如果你把 Grafana 藏在 SSO 代理后面，这一版值得跟。
- **插件加载失败这类问题最难查**，因为它同时跨了「浏览器静态资源」和「服务端鉴权」两个域：面板白屏、Grafana 日志无异常、后端数据源健康，排查时要先看代理的访问日志。
- **周报的价值在拼图**：单看一条「Azure 数据源发布」只是公告，把官方博客、Azure 博客、社区文章和推文放在一起，才能看出这次合作是两个团队同时在推。
- 一句话：这一周 Grafana 拿到了一个云厂商的官方背书，同时用一个补丁提醒大家——它经常不是直接面对浏览器的。
