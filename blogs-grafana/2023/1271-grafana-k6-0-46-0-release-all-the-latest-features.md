# Grafana k6 v0.46.0 发布：每个 gRPC 连接独立配置 TLS、Grafana Cloud k6 新增用量报告等

> 原文标题：Grafana k6 v0.46.0 release: TLS per gRPC connection support, new usage reports in Grafana Cloud k6, and more!
> 原文链接：https://grafana.com/blog/grafana-k6-0-46-0-release-all-the-latest-features/
> 发布日期：2023-08-25

---


## 核心要点

- k6 现在可以配置为向 Loki 日志输出发送自定义 header。通过新增的 header 配置项实现，用法类似 label
- xk6-amqp 提供了额外的消息属性，并允许每个虚拟用户使用独立连接，感谢 @swantzter
- szkiba/xk6-output-plugin 允许你用 Python、JavaScript 或 Go 等语言创建自定义输出扩展，并在运行时动态加载
- Maksimall89/xk6-output-clickhouse 支持把测试指标实时输出到 Clickhouse 分析数据库
- v0.46.0 版本还包含更多内部改进、小改动，以及来自 k6 团队与社区的修复

## 导读

k6 现在可以配置为向 Loki 日志输出发送自定义 header。通过新增的 header 配置项实现，用法类似 label；xk6-amqp 提供了额外的消息属性，并允许每个虚拟用户使用独立连接，感谢 @swantzter；szkiba/xk6-output-plugin 允许你用 Python、JavaScript 或 Go 等语言创建自定义输出扩展，并在运行时动态加载。全文分 6 个小节展开。

---

Grafana k6 v0.46.0 来了！

新版本带来了配置 TLS 的能力、[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中新的用量报告与 PDF 报告，以及对 [Grafana k6 OSS](https://k6.io/open-source/) 和 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 的大量改进。

下面是 Grafana k6 v0.46.0 的概览，以及 k6 团队与社区的其他重要更新。

## Grafana k6 v0.46.0 发布

新版本包括：

- **可对每个 gRPC 连接单独配置 TLS：** `k6/net/grpc` 与 `k6/experimental/grpc` 模块现在支持通过 [ConnectParams](https://k6.io/docs/javascript-api/k6-net-grpc/client/client-connect/#connectparams) 按连接配置 TLS。这在连接到单个 gRPC 服务器、为每个虚拟用户（VU）使用不同 TLS 设置时很有用，从同一个 VU 连接多个 gRPC 服务器时也同样适用。
- **支持 [k6 x Tempo](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)：** Grafana Cloud k6 与 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=grafana-k6-0-46-0-release-all-the-latest-features&plcmt=in-text) 的客户将能够使用现有的 [k6/experimental/tracing](https://k6.io/docs/javascript-api/k6-experimental/tracing/) 模块在 k6 中发起追踪，从而用追踪数据带来的指标与聚合信息丰富他们的测试运行分析页。新的 cloud traces 对 `k6 cloud` 运行将开箱即用。而在 `k6 run` 执行的情形下，需要把环境变量 `K6_CLOUD_TRACES_ENABLED` 设为 `true`。
- **Cloud output v2：** 我们刷新了 cloud output，引入了一套更高效的端到端方案，用于摄入测试产生的指标。主要变化在于刷写指标所用的协议，现在是基于二进制载荷的 HTTP。用户体验上没有显著差别。
- **xk6-browser 扩展**版本升到 v1.0.2，其中包含破坏性变更。详见下文 "k6 browser 更新"。
- k6 现在可以配置为**向 Loki 日志输出发送自定义 header**。通过新增的 `header` 配置项实现，用法类似 `label`：

```bash
k6 --log-output=loki=http://example.org,header.X-My-Header=123,header.Authorization=mytoken ...
```

v0.46.0 版本还包含更多内部改进、小改动，以及来自 k6 团队与社区的修复。完整清单请见 [k6 release notes](https://github.com/grafana/k6/releases/tag/v0.46.0)。

## k6 browser 更新

[k6 browser](https://k6.io/docs/using-k6-browser/overview/)让你能自动化浏览器操作并采集 Web 性能指标。它目前仍是实验性模块，而且有很充分的理由！

在 k6 0.46.0 版本中，团队引入了自动处理浏览器生命周期的能力，以及在场景 options 中指定浏览器类型的必填字段。以前用户需要自己创建并关闭浏览器实例。现在 `browser` 与 `browserType` 已在 API 中被抽象掉，`chromium` 实体也不再能从 `k6/experimental/browser` 导入。

带上这项破坏性变更，一个简单的浏览器测试现在长这样：

```js
import { browser } from "k6/experimental/browser";

export const options = {
        scenarios: {
                ui: {
                        executor: "shared-iterations",
                        options: {
                                browser: {
                                        type: "chromium",
                                },
                        },
                },
        },
};

export default async function () {
        const page = browser.newPage();
        await page.goto("https://test.k6.io");

        page.close();
}
```

运行这个测试时，也不再需要把环境变量 `K6_BROWSER_ENABLED` 设为 true。

作为这项破坏性变更的一部分，我们还给浏览器实现加了限制：只持有一个 `browserContext`。任何需要并发执行的操作都必须定义为不同的场景。

最后，本次发布还有 Web Vital 指标命名的调整、`browser` 选项的重构、若干 bug 修复、UX 改进、反映新变更的文档更新，以及新指南，比如 [k6 browser 的 page object model](https://k6.io/docs/using-k6-browser/examples/page-object-model/) 和[如何在 Docker 容器中运行 k6 browser 测试](https://k6.io/docs/using-k6-browser/running-browser-tests/#run-a-test)。

务必阅读 [k6 0.46.0 完整 release notes](https://github.com/grafana/k6/releases/tag/v0.46.0) 获取全部信息，观看 [k6 Office Hours #98](https://www.youtube.com/watch?v=fK6Hpvt0pY0)（我们讨论了 k6 browser 的最新变化），以及一如既往地，如果需要帮助就在[社区论坛](https://community.grafana.com/c/grafana-k6/k6-browser/79?pg=grafana-k6-0-46-0-release-all-the-latest-features&plcmt=in-text)提问！

## Grafana Cloud k6 新特性

今年我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 正式可用（GA），这是我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的托管性能测试方案。如果你想试试，Grafana Cloud 有永久免费套餐，每月 500 虚拟用户小时等。[今天就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。*注意：现有 k6 Cloud 客户不会受到影响——他们将在稍后日期迁移到新体验。*

我们持续为 Grafana Cloud k6 增加更多特性。最近的一些新增包括：

- 你可以**[调度测试](https://grafana.com/docs/grafana-cloud/k6/author-run/schedule-a-test/?pg=blog&plcmt=body-txt)**，让它在固定时间与固定间隔运行。
- **活动面板（activity panel）**列出当前活跃的测试运行，便于快速跳转、提供便利与全局感知。
- **用量报告（usage reports）**帮助跟踪团队性能测试项目上发生的一切。
- 你可以**[自定义并导出测试结果的 PDF](https://grafana.com/docs/grafana-cloud/k6/analyze-results/export-results/?pg=blog&plcmt=body-txt)**，用于跟踪与和团队成员分享数据。

## k6-operator

在本次发布周期内，[k6-operator](https://github.com/grafana/k6-operator) 发布了一个预发布候选版本 [v0.0.10rc3](https://github.com/grafana/k6-operator/releases/tag/v0.0.10rc3)。

这个早期版本提供了 Private Load Zones（PLZ）API 的核心实现。这是激动人心的第一步，它让 k6 测试可以在 Grafana Cloud k6 客户自己的云基础设施上执行。进度可关注 [GitHub issue #236](https://github.com/grafana/k6-operator/issues/236)。

此外，k6-operator 的安装变得更加简单！用我们新的安装包，你可以仅用 `kubectl` 就把资源直接应用到 Kubernetes 集群。安装该 operator 不再需要开发工具。

其他更新包括：

- 容器镜像从通用的 `grafana/operator` 重命名为 `grafana/k6-operator`。
- 文档与示例更新，感谢 [@agilgur5](https://github.com/agilgur5)。
- [@vukor](https://github.com/vukor) 修复了使用持久卷时 initializer pod 的问题。

务必阅读新的[运行分布式测试](https://k6.io/docs/testing-guides/running-distributed-tests/)指南来上手这个 operator。

## k6 扩展的最新动态

扩展生态里活动非常多！

在本次发布周期内，有一轮推动工作，确保各扩展使用较新的 k6 版本以及其他[注册表要求](https://k6.io/docs/extensions/explanations/about-the-extensions-registry/#registry-requirements)。针对不符合这些标准的扩展开出了 40 多个 GitHub issue；其中许多已被处理，我们感谢那些贡献者。我们的意图是：在使用 k6 及其扩展时保证一致性与**最佳的开发者体验**。

k6 与所有扩展都受到了某个第三方构建注册表移除 Protobuf 与 gRPC 传递依赖的影响。因此 k6 发布了一个修补版本 [v0.45.1](https://github.com/grafana/k6/releases/tag/v0.45.1) 来修正这个问题。这确实要求所有扩展升级到 v0.45.1 或以上。k6 开发团队随后向已登记的扩展创建了 merge request，以升级依赖并解决构建问题。这是一起 k6 团队无法控制的不幸事件。

贡献者提供了一些更新：

- [xk6-client-prometheus-remote](https://github.com/grafana/xk6-client-prometheus-remote) 已升级，感谢 [@fgouteroux](https://github.com/fgouteroux)。
- [xk6-amqp](https://github.com/grafana/xk6-amqp) 提供了额外的消息属性，并允许每个虚拟用户使用独立连接，感谢 [@swantzter](https://github.com/swantzter)。
- [xk6-sql](https://github.com/grafana/xk6-sql) 的 Microsoft SQL Server 示例由 [@leandrodotec](https://github.com/leandrodotec) 修正，并由 [@dotdak](https://github.com/dotdak) 处理了一个高危漏洞。同样的问题也已在 [xk6-docker](https://github.com/grafana/xk6-docker) 中处理。

当然，扩展社区还在继续成长！以下**新**扩展已加入注册表：

- [szkiba/xk6-output-plugin](https://github.com/szkiba/xk6-output-plugin) 允许你用 Python、JavaScript 或 Go 等语言创建自定义输出扩展，并在运行时动态加载。
- [deejiw/xk6-gcp](https://github.com/deejiw/xk6-gcp) 让你能在测试脚本中直接查询 Google Cloud Platform。
- [gpiechnik2/xk6-anomaly](https://github.com/gpiechnik2/xk6-anomaly) 由新晋 k6 Champion [Grzegorz Piechnik](https://k6.io/blog/champion-highlight-grzegorz/) 贡献，能在大型数据集中发现异常。
- [acuenca-facephi/xk6-read](https://github.com/acuenca-facephi/xk6-read) 简化了从文件与目录读取的任务。
- [Maksimall89/xk6-output-clickhouse](https://github.com/Maksimall89/xk6-output-clickhouse) 支持把测试指标实时输出到 Clickhouse 分析数据库。
- [LeonAdato/xk6-output-statsd](https://github.com/LeonAdato/xk6-output-statsd) 将是支持实时输出到 StatsD 的后续实现。这是把既有 k6 功能移植为扩展，从而使该功能可以从 k6 核心中弃用并最终移除。感谢 Leon 接过 StatsD 的火炬！
- [golioth/xk6-coap](https://github.com/golioth/xk6-coap) 刚由 Golioth 开源。[k6 Office Hours #97](https://youtube.com/live/Dm-QCcnNAs8) 中 [Daniel Mangum](https://github.com/hasheddan) 讨论了该扩展如何用于受限设备与物联网（IoT）。

[xk6-notification](https://github.com/grafana/xk6-notification) 现在是官方支持的扩展！感谢我们自己的 [Daniel González Lopes](https://github.com/dgzlopes) 把这个仓库捐赠给 Grafana 组织。我的意思是，谁不需要更多 Slack 通知呢？！

再次向我们的社区致以巨大感谢！这正体现了开源软件的力量与 Grafana 的"大帐篷"理念。

> 💡 **译注**：这篇发布说明里最值得展开的，是 k6 browser 那个「破坏性变更」——把 `browser` 的创建与关闭从用户代码里抽走。看起来只是少写两行，实际是把一个**生命周期责任**从脚本转移到了执行器：
>
> ```
>   变更前：浏览器生命周期 = 用户代码的责任
>
>   ┌──────────────────────────────────────────┐
>   │ VU 迭代                                   │
>   │                                          │
>   │   launch()      ──▶ 我起一个浏览器        │
>   │   newContext()  ──▶ 我建上下文            │
>   │   newPage()     ──▶ 我开页面              │
>   │   ... 测试 ...                            │
>   │   page.close()  ──▶ 我关页面              │
>   │   context.close()                                 │
>   │   browser.close()  ← 忘了这句 = 进程泄漏   │
>   └──────────────────────────────────────────┘
>      ↑ 每个 VU、每次迭代都重来一遍；
>        泄漏了不会报错，只会越来越慢/越来越吃内存
>
>
>   变更后：浏览器生命周期 = 执行器的责任
>
>   ┌──────────────────────────────────────────┐
>   │ 场景 options.browser.type = "chromium"    │
>   │         │                                │
>   │         ▼                                │
>   │   ┌──────────────────────────────────┐   │
>   │   │ 执行器（k6 runtime）              │   │
>   │   │  · 起浏览器                        │   │
>   │   │  · 维护唯一一个 browserContext     │   │
>   │   │  · 每轮迭代只给一个 page           │   │
>   │   │  · 结束时统一回收                  │   │
>   │   └──────────────┬───────────────────┘   │
>   │                  │                        │
>   │   用户代码只剩：  ▼                        │
>   │     const page = browser.newPage()        │
>   │     ... 测试 ...                          │
>   │     page.close()                          │
>   └──────────────────────────────────────────┘
> ```
>
> 为什么这是「实验性」模块的正确演进方向，可以看这个取舍：
>
> | 维度 | 用户管生命周期 | 执行器管生命周期 |
> |------|--------------|----------------|
> | 泄漏风险 | 高（忘写 close 就泄漏，且难察觉） | 低（统一回收） |
> | 并发能力 | 理论上可多上下文并存 | **被限制为单 context**，并发要靠多场景 |
> | 脚本可移植性 | 各人写法不一 | 统一契约 |
> | 学习成本 | 要先懂 launch/context/page 三层 | 只剩 page 一层 |
>
> 注意那个「只允许一个 browserContext」的限制不是偷懒，而是有意的：浏览器上下文本身就共享大量进程与内存，在压测场景里放开多上下文，很容易让「VU 数量」和「真实浏览器进程数」脱钩，测出来的数据就不再有可比性。**把并发表达为「更多场景」而不是「更多上下文」，是为了让资源消耗对得上测试配置。**
>
> 顺带说一句 Cloud output v2 的改动方向也很典型：协议从 JSON 换成「基于二进制的 HTTP 载荷」，用户体验不变。压测工具自身的上报开销必须远小于被测系统的开销，否则测出来的延迟里就掺进了测试工具的税。这类「观测者不能扰动被测系统」的约束，是所有 agent/collector 类组件共同的功课。

## k6 Champions

[Grafana k6 Champions 计划](https://grafana.com/blog/2022/12/23/introducing-the-grafana-k6-champions-program/?pg=grafana-k6-0-46-0-release-all-the-latest-features&plcmt=in-text)旨在表彰社区内的专家，放大他们的贡献，并与 k6 团队合作。

我们又有好消息：我们已经接受了三位贡献者加入该计划。你可以查看他们各自的 k6 Champion 专访：

- [Donald Le](https://k6.io/blog/champion-highlight-donald-le/)
- [Marlo Henrique](https://k6.io/blog/champion-highlight-marlo/)
- [Grzegorz Piechnik](https://k6.io/blog/champion-highlight-grzegorz/)

我们期待看到新 Champions 如何参与并融入社区！

我们现有的 k6 Champions 在社区里也很活跃：

- [Ioannis Papadakis](https://www.linkedin.com/in/ioannis-papadakis-64862257/) 邀请 [Yusuf Tayman](https://www.linkedin.com/in/yusuftayman/) 上了一档直播，讨论他们[作为 k6 Champions 的经历](https://www.youtube.com/watch?v=wEsF3pJM5nc)。Ioannis 还在 TestGuild DevOps Toolchain 播客上分享了他对 [DevOps 性能与 k6](https://testguild.com/podcast/performance/p122-giannis/) 的整体看法。
- [Carlos Gauto](https://www.youtube.com/redirect?event=video_description&redir_token=QUFFLUhqa1RyckpPcmJhZW1rcmhWRV82ZHc1aXFscmZCQXxBQ3Jtc0tuYUU3TjZkUDk5TWxHRENwbzlVOUF6bHRIX09kTWlXQVhhT1lsbmdqR19UTEEwYldWcnpQMHk0S3ZvY1F0LWV4TFJSNWQxeWZtanJjamRuWXVtRHA2dldsTGloY2JqbTdib2xOYVFHUmFMR3Mtblc0RQ&q=https%3A%2F%2Fwww.linkedin.com%2Fin%2Fgautocarlos%2F&v=yNsjiaZ7ZVw) 在一个线上 meetup 上演讲了[用 JavaScript 与 k6 走向持续性能](https://www.youtube.com/watch?v=yNsjiaZ7ZVw)。
- 想学[如何在 Bitbucket 中运行 k6 测试](https://www.dlatesterow.pl/testy-wydajnosciowe-k6-uruchamianie-na-bitbucketcie/)？[Rafał Krząpa](https://www.linkedin.com/in/rafal-krzapa/) 写了一篇专门讲这个的文章。
- [Sahani Perera](https://www.linkedin.com/in/sahani-perera-3a7606122/) 也写了一篇关于[用 k6 做自动化性能测试](https://medium.com/@sahaniperera995/unraveling-the-magic-of-k6-for-automated-performance-testing-b1483f277369)的文章。

如果你热爱使用 k6，并为该项目做过倡导与教育工作，可以填写这份 [Grafana k6 Champions 申请表](https://go2.grafana.com/k6-champions-program.html?pg=grafana-k6-0-46-0-release-all-the-latest-features&plcmt=in-text)，申请加入我们这个成长中的计划。

如果你对即将发布的 k6 消息感兴趣，或想与 k6 社区交流，请在 [Slack](https://k6.io/slack)、[Twitter](https://twitter.com/k6_io)、[LinkedIn](https://www.linkedin.com/company/k6io) 或 [YouTube](https://www.youtube.com/@k6io) 上找我们。测试愉快！

*今天就下载最新版* *[k6 OSS](https://k6.io/docs/)*，或在 Grafana Cloud 上开始性能测试——它有慷慨的永久免费额度，包含 500 虚拟用户小时（VUh），并为各种用例提供套餐。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- k6 现在可以配置为向 Loki 日志输出发送自定义 header。通过新增的 header 配置项实现，用法类似 label
- xk6-amqp 提供了额外的消息属性，并允许每个虚拟用户使用独立连接，感谢 @swantzter
- szkiba/xk6-output-plugin 允许你用 Python、JavaScript 或 Go 等语言创建自定义输出扩展，并在运行时动态加载

**行文脉络**

- Grafana k6 v0.46.0 发布
- k6 browser 更新
- Grafana Cloud k6 新特性
- k6-operator
- k6 扩展的最新动态
- k6 Champions

*（本段由正文结构与核心要点自动整理。）*
