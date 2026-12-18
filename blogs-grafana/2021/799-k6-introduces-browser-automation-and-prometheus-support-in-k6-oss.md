# k6 OSS 引入浏览器自动化与 Prometheus 支持

> 原文标题：k6 introduces browser automation and Prometheus support in k6 OSS
> 原文链接：https://grafana.com/blog/k6-introduces-browser-automation-and-prometheus-support-in-k6-oss/
> 发布日期：2021-11-25

---

## 核心要点

- k6 推出 [xk6-browser](https://github.com/grafana/xk6-browser) 扩展，用浏览器级 API 写端到端测试，底层通过 Chrome DevTools Protocol（CDP）驱动浏览器，API 目标是与 Playwright 的 NodeJS 版本大致兼容。
- 同一个 test run 可以混用浏览器级与协议级 API：主体流量照旧用 HTTP/WebSocket 场景压，同时让少数 Virtual User 用真实浏览器采集 DOM content loaded、load、first contentful paint 等前端指标。
- k6 OSS 通过 `xk6-output-prometheus-remote` 首次支持 Prometheus，指标以 remote write 送出，Prometheus 之外任何兼容 remote-write 的后端同样可用。
- 每次 test run 默认会生成最多 25 个内置指标，其中耗时类多为 Trend 类型，一条指标会展开成多个值。
- 输出扩展默认按 label 采集指标，因此在 Grafana 里可以直接给面板加 label 值过滤，把 RPS、错误、总请求数按 URL、scenario、HTTP method 拆开看。

## 导读

可观测性的三大支柱负责看清生产环境的现状，负载测试则是同一件事的另一个方向：在改动进入生产之前就把性能问题找出来。这篇文章记录了 k6 团队在 ObservabilityCON 2021 上发布的两项能力——用 xk6-browser 做浏览器级端到端测试，以及 k6 OSS 终于能把指标写进 Prometheus。读完之后你会知道这两块能力各自解决什么问题、为什么「一个脚本同时覆盖协议级与浏览器级」是重点，以及在 Grafana 里能从这批指标里拆出哪些维度。

---

关于可观测性的[三大支柱](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=k6-introduces-browser-automation-and-prometheus-support-in-k6-oss&plcmt=in-text)，大家谈的多数是如何看清生产环境里的应用表现；而负载测试是可观测性故事的另一面。

借助开源负载测试工具 [k6](https://k6.io/)——Grafana Labs [于今年早些时候收购](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=k6-introduces-browser-automation-and-prometheus-support-in-k6-oss&plcmt=in-text)了它——开发者可以模拟真实世界的流量，验证软件改动与新功能的可靠性和性能，更能在影响终端用户*之前*就发现性能问题。

在 [ObservabilityCON 2021](https://grafana.com/go/observabilitycon/2021/k6-load-testing/?pg=blog&plcmt=in-text) 上，k6 团队发布了两个新特性，它们展示了这个工具的灵活性，以及它如何有效提升应用的性能、可靠性和稳定性。

![ObservabilityCON 2021 上的 k6 专场](https://a-us.storyblok.com/f/1022730/f905af3acd/obscon21_tuesday9_session7_ondemand.png)

## 推出 k6 浏览器自动化

随着 [xk6-browser](https://github.com/grafana/xk6-browser) 扩展发布，k6 团队交付了社区呼声最高的功能。

有了 xk6-browser，你可以与浏览器交互，端到端地测试 Web 应用，同时仍然能用上 k6 的全部核心能力，包括协议级 API 和其他 [k6 扩展](https://k6.io/docs/extensions/)。

从测试编写与脚本化的角度看，这意味着你可以按用户动作来写脚本（导航、鼠标与键盘操作、截图等），而不必按发起 HTTP 请求、WebSocket 消息等方式来写。在那些用协议级 API 编写脚本既笨重又脆弱、难以维护的场景里，这带来了明显优势，也改善了开发者体验。

xk6-browser 的 API 目标是与 [Playwright 的 NodeJS API](https://playwright.dev/docs/api/class-playwright) 大致兼容，通过 Chrome Devtools Protocol（CDP）实现浏览器自动化。

> 💡 **译注**：为什么偏偏选 CDP 而不是自己写一套浏览器自动化？因为 CDP 是 Chrome 对外的调试协议，浏览器能做的动作（导航、点按、截图、读取渲染时序）全都在它上面；而 Playwright 的 API 是社区最熟悉的心智模型。k6 用 Go 写内核、用 JavaScript 写脚本，对齐 Playwright 的 API 形状意味着用户已有的知识可以平移，同时底层只需要维护一条 CDP 通道。代价也很现实：浏览器级 VU 每个都挂着一个真实 Chromium 进程，内存与 CPU 开销远高于一个协议级 VU，所以它适合「少量 VU 采前端指标」，不适合当成主力压测手段。

xk6-browser 也允许混用浏览器级与协议级 API。你现在可以照常用协议级场景模拟绝大部分流量，同时让一个 Virtual User 用真实浏览器与你的网站或应用交互，采集前端指标（DOM content loaded、load、first contentful paint 等）。

这是第一次有一个工具同时覆盖协议级与浏览器级测试。不用再重构，不用再想办法把两个工具接起来，也不用再让团队交叉学习多套脚本语言。现在我们可以写一套测试、甚至一个脚本，同时用于协议级和浏览器级测试。

想进一步了解 k6 浏览器自动化，请查阅[文档](https://k6.io/docs/javascript-api/k6-x-browser/)和 [GitHub 仓库](https://github.com/grafana/xk6-browser)。

## k6 OSS 推出 Prometheus 支持

[k6 OSS](https://k6.io/open-source/) 支持把 k6 指标发送到[多种输出](https://k6.io/docs/results-visualization/)，例如 InfluxDB、New Relic、StatsD 等等。但 Prometheus 一直不在这份名单里，尽管它已经是云原生监控的事实标准。

现在不同了。k6 OSS 通过 [xk6-output-prometheus-remote](https://k6.io/blog/k6-loves-prometheus/) 支持 Prometheus，终于可以把 k6 指标存进 Prometheus。而除了 Prometheus，任何兼容 remote-write 的方案也可以配这个输出扩展使用。

下图是这个输出扩展所在的位置：

![k6 在一个 test run 内同时跑协议级与浏览器级 VU，指标在进程内汇聚后由 xk6-output-prometheus-remote 以 remote write 推给 Prometheus 兼容后端，再由 Grafana 用 PromQL 查询。](/images/posts/grafana/799-k6-introduces-browser-automation-and-prometheus-support-in-k6-oss/01-metrics-pipeline.svg)

> 💡 **译注**：为什么这里必须走 remote write，而不是让 Prometheus 直接 scrape？因为 Prometheus 是拉模型，它只认长期存活、能被定时抓取的端点；而 k6 是一个跑完就退出的短命进程，压测期间地址还会随容器调度变化。remote write 把「谁被动」这件事翻转了过来：由 k6 主动把样本推给接收端，进程消失也不影响已经落库的数据。这也是为什么文中强调「任何兼容 remote-write 的后端都能用」——协议对了，后端是 Prometheus、Mimir 还是别的实现都无所谓。

### 用 Grafana 可视化 k6 指标

一旦[配置好 Prometheus 输出扩展](https://k6.io/blog/k6-loves-prometheus/#getting-started)，k6 OSS 就能与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text) 直接配合。

k6 每次 test run 默认会产生最多 25 个[内置指标](https://k6.io/docs/using-k6/metrics/#built-in-metrics)，例如虚拟用户数、迭代次数及其时长，以及数据流量相关的测量值：

![k6 的全局内置指标：虚拟用户、迭代次数与迭代时长](https://a-us.storyblok.com/f/1022730/623cba9583/k6-prometheus-global-metrics.png)

![按 scenario 拆开的同一批内置指标](https://a-us.storyblok.com/f/1022730/3db37c5920/k6-prometheus-scenario-level-metrics.png)

k6 中大多数耗时类指标属于 Trend 类型，每一条都由多个值组成，就像上面迭代时长所展示的那样。

由于 HTTP 目前仍是最常见的协议，k6 会生成相当多描述 HTTP 请求的基础数据。取决于具体场景和你自己的想象，它们可以用不同的可视化方式、数据阈值、告警等来呈现。下面是 k6 test run 中的 RPS、响应率、总请求数和错误数在 Grafana Cloud 里的几种呈现方式：

![k6 压测的 RPS、响应率、总请求数与错误数面板](https://a-us.storyblok.com/f/1022730/4002d6c3f3/k6-prometheus-http-requests.png)

由于 Prometheus Remote Write 扩展默认按 label 采集指标，还有一条捷径可以给 Grafana 面板加上「按 label 值过滤」的能力：

![用 label 变量过滤面板](https://a-us.storyblok.com/f/1022730/5bf48d94a2/k6-prometheus-filter-labels.png)

现在图与表也可以按 URL、scenario 和 HTTP method 过滤了：

![按 URL、scenario、HTTP method 过滤后的图与表](https://a-us.storyblok.com/f/1022730/043e02cfd3/k6-prometheus-http-filters.png)

## 欢迎反馈

你觉得 `xk6-output-prometheus-remote` 扩展怎么样？`xk6-browser` 呢？

我们一直在收集反馈，以便更好地理解社区的需求。欢迎在 [GitHub 仓库的 issues 区](https://github.com/grafana/xk6-output-prometheus-remote/issues)分享你的改进想法，或者来[社区论坛](https://community.k6.io/)和 [Slack](https://k6.io/slack) 找我们。

如果你卡住了，或者有问题要问团队，也请通过 [k6 Forum](https://community.k6.io/c/xk6-browser/14)、[GitHub](https://github.com/grafana/xk6-browser/issues) 或 [Slack](http://k6.io/slack) 联系我们。

*上手 k6 最简单的方式是通过 Grafana Cloud k6。免费套餐包含每月 500 虚拟用户小时的 k6 测试时长以及更多。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **两个特性的定位完全不同**：xk6-browser 补的是「测什么层面」（真实浏览器里的用户体验与前端时序），Prometheus 输出补的是「结果落在哪」（云原生监控的存储与查询栈）。前者改测试写法，后者改数据去向。
- **混跑是这套方案的关键约束**：浏览器级 VU 成本高，正确用法是少而准——用协议级场景制造压力，用一两个浏览器 VU 采前端指标，而不是把所有 VU 都换成浏览器。
- **xk6-browser 是扩展而非内核**：`xk6-` 前缀意味着它要随 k6 一起编译进自定义二进制（或用 k6 的扩展机制加载），不要假设官方 k6 二进制里开箱就有。
- **Trend 指标会膨胀成多条序列**：一条耗时指标背后是 min/med/max/p90/p95 等多个值，接 Prometheus 时序列数与 label 基数都会成倍增长，压测规模大时要留意远端存储的写入量。
- **label 是这个输出扩展的隐形红利**：默认带 label 意味着无需改造就能按 URL、scenario、HTTP method 切分面板，反过来也意味着这些维度会直接决定序列基数。
- 一句话：k6 从「只会发请求的工具」变成了「能同时看协议表现与浏览器表现的单一测试入口」，并且结果终于能汇进 Prometheus 生态。
