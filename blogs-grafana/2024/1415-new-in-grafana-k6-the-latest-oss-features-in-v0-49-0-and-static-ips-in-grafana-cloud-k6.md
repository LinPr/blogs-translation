# Grafana k6 新动态：v0.49.0 的 OSS 新特性，以及 Grafana Cloud k6 的静态 IP

> 原文标题：New in Grafana k6: The latest OSS features in v0.49.0 and static IPs in Grafana Cloud k6
> 原文链接：https://grafana.com/blog/new-in-grafana-k6-the-latest-oss-features-in-v0-49-0-and-static-ips-in-grafana-cloud-k6/
> 发布日期：2024-02-08

---


## 核心要点

- domsolutions/xk6-fasthttp：允许使用 fasthttp 客户端库，以在 HTTP/1.1 下获得更高的请求速率
- kelseyaubrecht/xk6-webtransport：通过 WebTransport 协议支持双向流
- Grafana k6 v0.49.0 已发布，内置用于实时结果可视化的 web dashboard，以及大量针对 Grafana k6 OSS 的其他改进
- v0.49.0 还包含 k6 团队与社区贡献的更多改进、小改动与修复
- 随着 k6 v0.49.0 发布，browser 模块现在会生成表示其内部运作的链路，例如执行了哪个 API 方法、页面导航、以及 Web Vitals 测量值

## 导读

Grafana k6 v0.49.0 已发布，内置用于实时结果可视化的 web dashboard，以及大量针对 [Grafana k6 OSS](https://k6.io/open-source/) 的其他改进。（全文分 5 个小节展开。）

---

下面简要概览 Grafana k6 v0.49.0 的最新特性，以及与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 和 k6 生态相关的一些其他激动人心的更新。想进一步了解 k6 与性能测试，请浏览 [Grafana Labs 博客](https://grafana.com/tags/k6/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-49-0-and-static-ips-in-grafana-cloud-k6&plcmt=in-text)。

## 🙌 Grafana k6 v0.49.0 发布

最新的 k6 发行版包含：

**内置的[实时展示测试结果的 web dashboard](https://grafana.com/docs/k6/latest/results-output/web-dashboard/?pg=blog&plcmt=body-txt)**：要启用这个特性，使用环境变量 `K6_WEB_DASHBOARD=true`。


```
K6_WEB_DASHBOARD=true k6 run script.js
```

启用并在测试脚本运行后，在浏览器中访问 [http://localhost:5665/](http://localhost5665/) 即可打开 dashboard。想进一步了解如何使用 web dashboard，请看我们的[文档](https://grafana.com/docs/k6/latest/results-output/web-dashboard/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

**核心 gRPC streaming（从实验性提升为核心）**：从这个版本起，gRPC 的 streaming API 成为核心 `k6/net/grpc` 模块的一部分。实验性的 `k6/experimental/grpc` 已被回溯合并进核心。

v0.49.0 还包含 k6 团队与社区贡献的更多改进、小改动与修复。完整列表请看 [k6 发行说明](https://github.com/grafana/k6/releases/tag/v0.49.0)。

## 🌐 k6 browser 更新

[k6 browser](https://k6.io/docs/using-k6-browser/overview/) 让你为 k6 测试自动化浏览器动作并采集 web 性能指标。随着 k6 v0.49.0 发布，browser 模块现在会生成表示其内部运作的链路，例如执行了哪个 API 方法、页面导航、以及 [Web Vitals](https://grafana.com/docs/k6/latest/using-k6-browser/metrics/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-49-0-and-static-ips-in-grafana-cloud-k6&plcmt=in-text#googles-core-web-vitals) 测量值。要启用链路，在 `k6 run` 命令中设置 `--traces-output` 参数，或设置 `K6_TRACES_OUTPUT` 环境变量。想进一步了解链路，请看我们的[文档](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=blog&plcmt=body-txt/#traces-output)。

我们还为 `locator` 类新增了 `clear` 方法，用于清空文本框与输入框中的值。例如，你可以用下面这段代码在填入新值之前先清空文本框或输入框中的现有值。


```
import { browser } from 'k6/experimental/browser';
import { check } from 'k6';

...

const page = browser.newPage();

await page.goto('https://test.k6.io/my_messages.php');

// To mimic an input field with existing text.
page.locator('input[name="login"]').type('admin');

check(page, {
   'not_empty': p => p.locator('input[name="login"]').inputValue() != '',
});

// Clear the text.
page.locator('input[name="login"]').clear();

check(page, {
   'empty': p => p.locator('input[name="login"]').inputValue() == '',
});

page.close();
```

## ☁️ Grafana Cloud k6 新动态

去年我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 正式可用 —— 这是我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的全托管性能测试方案。自 1 月 30 日起，大多数现有的 [app.k6.io](http://app.k6.io/) 用户可以无缝迁移到 Grafana Cloud k6。请留意我们的通知。我们对此非常兴奋，因为这将为这些现有客户解锁大量功能。

与此同时，我们持续为 Grafana Cloud k6 增加功能。最新增加的部分包括：

**[自助式静态 IP](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/manage-static-ips/?pg=blog&plcmt=body-txt)**：静态 IP 是运行性能测试时能提供额外安全性与便利的 IP 地址。借助静态 IP，你可以把来自 Grafana Cloud 公共负载生成器的流量加入 allowlist，并识别你的测试产生的日志与流量。想进一步了解如何启用与管理静态 IP，请看我们的[文档](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/manage-static-ips/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

**[用户自定义项目限额与配额](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/limits-and-quotas/?pg=blog&plcmt=body-txt)的改进**，包括：

- 可将限额快速重置为项目设置
- 在项目页展示 VUh 用量与配额

**[k6 数据源](https://grafana.com/docs/grafana-cloud/k6/analyze-results/correlate-results-in-grafana/?pg=blog&plcmt=body-txt)的增强**，包括：

- 查询测试结果指标时新增 Group By 功能，允许一次查询把多条时间序列画出来。查询体验现在更接近 Prometheus 数据源。
- 查询链路指标时支持 [exemplars](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt)。

## 🔧 k6-operator

k6-operator [v0.0.13](https://github.com/grafana/k6-operator/releases/tag/v0.0.13) 已发布，新特性包括：

- 支持 `containerSecurityContext` —— 在已实施安全策略的 Kubernetes 环境中这是必备项。
- PrivateLoadZone 的测试运行现在只执行一次 `setup` 与 `teardown`，与 Grafana k6 Cloud 中的行为类似。
- 可为 initializer pod 配置 `envFrom`。

在贡献者帮助下，Helm chart 也打磨得更好了一些。我们还做了一些 bug 排查，未来预计会有更多稳定性方面的工作。

最后，我们为 k6-operator 发布了[排障指南](https://github.com/grafana/k6-operator/blob/main/docs/troublehooting.md)。它的内容不仅基于 k6-operator 开发者的经验，还来自社区的观察与排障最佳实践。

## ⚙️ k6 扩展最新动态

看来扩展生态里的许多人在这个周期里终于得到了应得的休息！🫶

官方扩展方面，[xk6-kubernetes](https://github.com/grafana/xk6-kubernetes) v0.9.0 已发布。这个版本升级到了面向 Kubernetes v1.27 集群的最新客户端。感谢 [@davidpst](https://github.com/davidpst)，我们现在有了 token 认证支持。

我们也归档了 [xk6-distributed-tracing](https://github.com/grafana/xk6-distributed-tracing) 扩展。其功能现以实验性扩展的形式内置在 k6 二进制中，不再需要用 xk6 做自定义构建。更多细节请看[文档](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/tracing/?pg=blog&plcmt=body-txt)。

社区方面，我们看到以下扩展有更新：

- [elastic/xk6-output-elasticsearch](https://github.com/elastic/xk6-output-elasticsearch)
- [leonyork/xk6-output-timestream](https://github.com/leonyork/xk6-output-timestream)

我们还欢迎以下新成员加入[扩展注册表](https://grafana.com/docs/k6/latest/extensions/explore/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-49-0-and-static-ips-in-grafana-cloud-k6&plcmt=in-text)：

- [domsolutions/xk6-fasthttp](https://github.com/domsolutions/xk6-fasthttp)：允许使用 [fasthttp](https://pkg.go.dev/github.com/valyala/fasthttp) 客户端库，以在 HTTP/1.1 下获得更高的请求速率。
- [kelseyaubrecht/xk6-webtransport](https://github.com/kelseyaubrecht/xk6-webtransport)：通过 [WebTransport 协议](https://www.w3.org/TR/webtransport/)支持双向流。

一如既往，衷心感谢我们的社区！我们期待庆祝更多贡献者的成就！

如果你对 k6 后续动态感兴趣，或想与 k6 社区交流，请在 [Slack](https://slack.grafana.com/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-49-0-and-static-ips-in-grafana-cloud-k6&plcmt=in-text)、[Twitter](https://twitter.com/grafana)、[LinkedIn](https://www.linkedin.com/company/grafana-labs/) 或 [YouTube](https://www.youtube.com/playlist?list=PLDGkOdUX1UjrZM3lIHvFcKJxVgl2n4J65) 加入我们。测试愉快！

下图把 v0.49.0 的主要变化按「OSS 内核 / browser / Cloud / 生态」四层排布：

```
 ┌───────────────────────── Grafana k6 v0.49.0 ─────────────────────────┐
 │  OSS 内核                                                             │
 │   ├── web dashboard（K6_WEB_DASHBOARD=true → :5665）实时看结果         │
 │   └── gRPC streaming 从 experimental 提升为核心 k6/net/grpc            │
 ├──────────────────────────────────────────────────────────────────────┤
 │  k6 browser                                                          │
 │   ├── 输出自身内部链路（--traces-output / K6_TRACES_OUTPUT）           │
 │   │      API 方法调用 + 页面导航 + Web Vitals                          │
 │   └── locator.clear() 清空输入框再填新值                               │
 ├──────────────────────────────────────────────────────────────────────┤
 │  Grafana Cloud k6                                                    │
 │   ├── 自助静态 IP → 可把负载生成器 IP 加入 allowlist                    │
 │   ├── 项目限额/配额：快速重置、项目页看 VUh 用量                         │
 │   └── k6 数据源：Group By 多序列、链路指标支持 exemplars                │
 ├──────────────────────────────────────────────────────────────────────┤
 │  生态                                                                │
 │   ├── k6-operator v0.0.13（containerSecurityContext、setup 只跑一次）   │
 │   ├── xk6-kubernetes v0.9.0（K8s 1.27 + token 认证）                  │
 │   ├── xk6-distributed-tracing 已归档 → 内置为实验性扩展                 │
 │   └── 新入注册表：xk6-fasthttp、xk6-webtransport                       │
 └──────────────────────────────────────────────────────────────────────┘
```

分层看更清楚：v0.49.0 主要动的是「观测测试自身」（dashboard + 链路），Cloud 侧动的是「治理与安全」（静态 IP、配额），生态侧则是「收编与归档」。

> 💡 **译注**：静态 IP 之所以是 Cloud k6 里被单独强调的功能，是因为压测流量来自云端 —— 被压系统通常有防火墙或 WAF，若不把负载生成器的出口 IP 加入 allowlist，请求会被直接拦掉，测出来的结果毫无意义。静态 IP 让这组地址固定可预期，同时也能在日志里把「压测流量」与「真实用户流量」区分开。另外注意 `VUh`（Virtual User Hours，虚拟用户小时）是 Grafana Cloud k6 的计费单位：1 VUh = 1 个 VU 跑 1 小时，免费档给的 500 VUh 大致相当于「50 VU 跑 10 小时」。

*今天就来下载最新版* *[k6 OSS](https://k6.io/docs/)* *，或者在 Grafana Cloud 上开始性能测试 —— 我们有慷慨的永久免费套餐，包含 500 虚拟用户小时（VUh），以及适配各种场景的方案。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- domsolutions/xk6-fasthttp：允许使用 fasthttp 客户端库，以在 HTTP/1.1 下获得更高的请求速率
- kelseyaubrecht/xk6-webtransport：通过 WebTransport 协议支持双向流
- Grafana k6 v0.49.0 已发布，内置用于实时结果可视化的 web dashboard，以及大量针对 Grafana k6 OSS 的其他改进

**行文脉络**

- 🙌 Grafana k6 v0.49.0 发布
- 🌐 k6 browser 更新
- ☁️ Grafana Cloud k6 新动态
- 🔧 k6-operator
- ⚙️ k6 扩展最新动态

*（本段由正文结构与核心要点自动整理。）*
