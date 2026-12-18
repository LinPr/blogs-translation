# 我们如何用 k6 压测工具开发 Grafana

> 原文标题：How we use the k6 load-testing tool for developing Grafana
> 原文链接：https://grafana.com/blog/how-we-use-the-k6-load-testing-tool-for-developing-grafana/
> 发布日期：2021-08-24

---

## 核心要点

- 2019 年初为了让 Grafana 6.0 的短期 token 方案在重负载和多实例场景下可验证，团队选了 k6，并在发版前就定位到瓶颈与错误。
- k6 用 JavaScript（ES2015/ES6）写脚本、以 Go 单二进制运行、不在浏览器里渲染页面，因此资源消耗显著低于浏览器类压测工具，代价是只能压 HTTP API 或返回 JSON 这类非可视化响应。
- 压测代码抽出了共享的 `client.js` 模块，外层用 `run.sh` 封装 k6 Docker 镜像，默认参数合理、本地与横向扩容场景可覆盖。
- 配合 Docker Compose 的 Grafana HA 测试环境（MySQL/Postgres + Prometheus + Loki），可以在压测同时观察 Grafana、Docker 与数据库的指标和日志。
- 后续用 k6 复现并修复了 Grafana v6.2 搭配 auth proxy 时大量 500 错误的问题，并用于数据库慢查询调优与图片渲染的 DDoS 防护研究。

## 导读

这篇讲的是 Grafana Labs 内部怎么用压测工具：起因是 2019 年要把「remember me」cookie 换成短期 token，需要验证 token 刷新在重负载和横向扩容下是否可靠。作者试过 Locust，最终选了 k6——因为它是 Go 单二进制、脚本用 JavaScript 写，和 Grafana 前后端的技术栈都对得上。读完之后你能知道一套「压测脚本 + HA 测试环境 + Prometheus/Loki 观测」的组合拳具体怎么搭，以及它实际抓到过哪些线上问题。

---

六月 GrafanaCONline 的最后一天，我们的 CEO Raj Dutt 宣布 [Grafana Labs 收购了 k6](https://grafana.com/about/press/2021-06-17-grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/)——这款开源压测工具背后的公司。其实我们与 k6 的缘分早在两年多前就开始了。

2019 年初，我们正在为 Grafana 6.0 的发布把 Grafana 的「remember me」cookie 方案换成短期 token 方案。开发过程中，我们想验证短期 token 的刷新在系统承受重负载、以及横向扩容并运行多个 Grafana 实例时会表现如何。于是开始寻找一款 OSS 压测工具。

我当时只有一点 [Locust](https://locust.io/) 的使用经验，但它用 Python 实现，压测脚本也得用 Python 写，而我从没用过这门语言。我记得当时还挺喜欢它的一点是：它有 UI 可以控制压测、可视化压测结果。

Grafana 后端和 Grafana Labs 大多数其他软件都是用 Go 实现的。所以我们想找一个能像其他 Go 工具和服务那样简单运行、简单管理的工具，同时又能让我们用一门很多人已经在用的语言来写压测。

## 认识 k6

找了一阵之后，我偶然发现了 [k6](https://k6.io/)，它满足 OSS 和 Go 这两个要求。压测脚本用 JavaScript ES2015/ES6 编写——这很合适，因为 Grafana 前端/UI 已经在用它，包括我在内的一些后端开发者也熟悉它。试用之前，我记得自己就被文档和示例打动了：工具如此简单，上手写、跑一个压测看起来毫无门槛。

k6 是一款高性能压测工具，用 JavaScript 编写脚本。为此它做的一个取舍是不在浏览器里运行，因此它渲染网页的方式与浏览器不同。这种做法的好处是资源消耗显著更低，因而比其他基于浏览器的测试工具更具成本效益。也正因如此，k6 压测最好针对 HTTP API 和/或返回非可视化响应（比如便于机器解析的 JSON）的 HTTP 端点来写。跑 k6 压测时有大量选项，简化来说：你可以用固定时长或固定迭代次数，配合一定数量的虚拟用户（VUs）来模拟负载。此外 k6 支持两种校验压测结果的方式：checks（断言）和 thresholds（通过/失败）。更多信息见 [k6 文档](https://k6.io/docs/using-k6/thresholds/)。

> 💡 **译注**：k6 的「不跑浏览器」不是省钱的小技巧，而是决定了你能测什么。它直接对 HTTP 端点发请求，省掉 JS 引擎与页面渲染的开销，所以单机可模拟的 VU 数远高于 Selenium 一类工具；但反过来说，浏览器端渲染耗时、前端 JS 报错、首屏体验这些它都测不到。这也是为什么脚本里要专门挑返回 JSON 的接口——那种响应机器能解析、能断言，压测结果才有意义。

一个基础的 k6 脚本长这样：

```
import http from 'k6/http';

import { sleep } from 'k6';

export default function () {

  http.get('https://test.k6.io');

  sleep(1);

}
```

我开始写一个压测，模拟用户加载一个每 5 秒刷新一次的 Grafana 面板。场景包含一次初始迭代——称为 [setup function](https://k6.io/docs/using-k6/test-life-cycle/#setup-and-teardown-stages)——用来登录用户，随后每次迭代各发一个 annotation 请求和 20 个数据源请求。每次迭代用 checks 校验，例如用户已通过正确设置的登录 cookie 完成认证。此外 k6 默认会校验每个 HTTP 请求是否返回预期的 200 OK 状态码（该行为[可以修改](https://k6.io/docs/javascript-api/k6-http/setresponsecallback-callback/)）。

为了让压测代码更易读，与 Grafana 登录端点和 HTTP API 交互的 HTTP client 代码以及工具函数被抽到了一个[可复用模块](https://github.com/grafana/grafana/blob/main/devenv/docker/loadtest/modules/client.js)里。目前所有压测都共用它。我们还写了一个 [shell 脚本](https://github.com/grafana/grafana/blob/main/devenv/docker/loadtest/run.sh)，作为 k6 Docker 镜像的便捷封装。它提供了一套带合理默认值的压测运行 API，同时允许我们在本地场景与横向扩容场景之间覆盖某些参数。细节和 readme 见 Grafana GitHub 仓库的 [load test 目录](https://github.com/grafana/grafana/tree/main/devenv/docker/loadtest)。

与我早先使用 Locust 的经历相比，我很享受 k6 把开发工作流为开发者做了优化这一点。能在终端里跑压测、立刻拿到组织良好的输出、而且这种文本形式易于分享，真的很舒服，让我的开发者生活更轻松。

另一件我一开始没意识到的好事是：可以在 k6 压测运行期间监控 Grafana 或你自己的应用。我们有一套基于 Docker Compose 的 [Grafana 高可用（HA）测试环境](https://github.com/grafana/grafana/tree/main/devenv/docker/ha_test)。用这套环境，我们可以扩展 Grafana 实例数量、用 MySQL 或 Postgres 作为后端数据库，并用 [Prometheus](https://grafana.com/oss/prometheus/) 和 [Loki](https://grafana.com/oss/loki/) 摄取 Grafana 与数据库的指标和日志。然后我们针对这套环境跑 k6 压测，在压测结果旁边可视化存在 Prometheus 里的 Grafana、Docker 与数据库指标，tail 存在 Loki 里的日志，从而定位潜在瓶颈和问题，和/或验证某些压测是否按预期表现。

![压测链路：k6 把并发打到 Grafana 的 HTTP API，再落到后端数据库；Prometheus 抓取 Grafana/数据库指标、Loki 收集日志，用于把压测结果和系统指标对照着看。](/images/posts/grafana/730-how-we-use-the-k6-load-testing-tool-for-developing-grafana/01-loadtest-topology.svg)

## Grafana ❤️ k6

用 k6 验证新的短期 token 方案实现是一次巨大的成功。我们在真正发布代码之前就找出了代码里的瓶颈和错误。

几个月后，我们收到反馈：升级到 Grafana v6.2 并同时使用 [Grafana auth proxy](https://grafana.com/docs/grafana/latest/auth/auth-proxy/) 时，加载面板数据会出现大量 500 internal server error。于是我们实现了一个 [auth proxy 压测](https://github.com/grafana/grafana/blob/main/devenv/docker/loadtest/auth_proxy_test.js)来复现问题、开发[解决方案](https://github.com/grafana/grafana/pull/17274)，并通过跑压测对比结果来验证修复。k6 又一次帮我们揪出了一个讨厌的 bug。

以下是我们成功使用 k6 的其他一些例子：

- 短期 token 方案的一个[改进建议](https://github.com/grafana/grafana/pull/21347#pullrequestreview-341545998)，可以通过跑现有压测来验证，从而降低引入新 bug 的风险，并让它快速交付到最终用户手上。
- 通过实现一个 k6 压测来[改善数据库查询性能](https://github.com/grafana/grafana/pull/21915)：针对一条慢查询，用不同的索引并改写原查询，测试并调优它的性能。
- 如[这篇博客](https://grafana.com/blog/2020/05/07/grafana-7.0-preview-new-image-renderer-plugin-to-replace-phantomjs/)所述，我们用 k6 研究如何防御 DDoS 攻击，并优化图片渲染的吞吐。

## 结语

我们已经从 k6 压测中获得了很多价值，现在 k6 成为 Grafana Labs 大家庭的一员，我期待更多地使用这个工具。

对于任何正走在我们在 2019 年那条路上的人，你应该知道 k6 已经[与 CI/CD 工具集成良好](https://k6.io/docs/integrations/#continuous-integration-and-continuous-delivery)，并且 k6 Cloud 可以用来[定时跑压测](https://k6.io/docs/cloud/creating-and-running-a-test/scheduling-tests/)，从而持续观察性能随时间的变化。这应该能让你更主动、更早地发现 bug 和问题。

很高兴地报告，现在也有[官方的 k6 Cloud Grafana 插件](https://grafana.com/grafana/plugins/grafana-k6cloud-datasource/)，你可以在 Grafana 里查看存在 k6 Cloud 的测试结果。另一种方式是用 [k6 的 Prometheus remote_write 功能](https://k6.io/docs/cloud/integrations/cloud-apm/prometheus-remote-write/#grafana-cloud-setup)把指标发送到 [Grafana Cloud](https://grafana.com/products/cloud/)。想了解更多关于 k6 与 Grafana 配合使用的内容，别忘了报名 9 月 16 日的免费 webinar——[「Intro to load testing with Grafana and k6」](https://grafana.com/go/webinar/intro-to-load-testing-with-grafana-and-k6/)。

> 更新：Grafana k6 负载与性能测试现在已在 Grafana Cloud 中原生提供。现有 k6 Cloud 客户不受影响；他们将在稍后迁移到新体验。[开始使用 Grafana Cloud k6 →](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)

---

## 总结

- **选 k6 的决定性理由不是功能，而是「能跑」**：Go 单二进制让它像其他 Go 服务一样起停，JavaScript 让前后端开发者都能改脚本——工具链摩擦低，压测才会被真的用起来。
- **别指望它测前端**：它压的是 HTTP 接口，测得出接口吞吐、错误率和延迟，测不出浏览器渲染与前端 JS 问题。要验证 UI 性能得另找浏览器类工具。
- **压测要和观测一起看才有诊断力**：单看 k6 输出的 P95 只能知道「慢了」，配上 Prometheus 的 Grafana/数据库指标和 Loki 的日志才能回答「慢在哪一层」。
- **适用边界**：这里的 HA 环境是 devenv 里的 Docker Compose 场景，用于开发期回归，不等于线上容量规划；要压生产规模的集群，需要另做容量模型。
- **最容易踩的坑**：脚本只跑一次、默认用 200 判断成功。文章特意强调 checks 会校验登录 cookie 是否被正确设置——状态码正确但会话没建立，是压测最常见的假通过。
