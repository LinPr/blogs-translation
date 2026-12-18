# Grafana k6 新动态：v0.48.0 的最新 OSS 特性，以及 Grafana Cloud k6 的用户自定义项目限额

> 原文标题：New in Grafana k6: The latest OSS features in v0.48.0 and user-defined project limits in Grafana Cloud k6
> 原文链接：https://grafana.com/blog/new-in-grafana-k6-the-latest-oss-features-in-v0-48-0-and-user-defined-project-limits-in-grafana-cloud-k6/
> 发布日期：2023-12-15

---


## 核心要点

- Mistyrain520/xk6-zap：提供结构化日志输出支持
- Grafana k6 v0.48.0 已发布，支持在测试中内存高效地处理大文件，并为 Grafana k6 OSS 带来大量其他改进
- 随着 k6 0.48.0 发布，k6 browser 现在支持 CPU 与网络限速！
- 修复 linter 问题、改进代码库，来自 Hacktoberfest 贡献者 @u5surf
- MATRIXXSoftware/xk6-diameter：增加对 Diameter 协议的支持

## 导读

Grafana k6 v0.48.0 已发布，支持在测试中内存高效地处理大文件，并为 [Grafana k6 OSS](https://k6.io/open-source/) 带来大量其他改进。（全文分 5 个小节展开。）

---

下面快速概览 Grafana k6 v0.48.0 的最新特性，以及 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 与 k6 社区相关的一些其他激动人心的更新。

## 🙌 Grafana k6 v0.48.0 发布

最新版本包含：

**一个用于生成测试脚本的 `k6 new` 子命令**。这对想快速上手的新用户很有用，对想节省创建测试脚本时间的资深用户也有用。要使用该子命令，打开终端输入：


```
k6 new [filename]
```

**一个用于文件交互的 `k6/experimental/fs` 模块**。这个新模块提供了一种内存高效的方式，在测试脚本中进行文件交互。它目前支持打开文件、读取内容、搜索内容，以及获取文件元数据。

与传统的 [`open()`](https://grafana.com/docs/k6/latest/javascript-api/init-context/open/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-48-0-and-user-defined-project-limits-in-grafana-cloud-k6&plcmt=in-text) 函数不同 —— 后者会把文件多次加载进内存 —— 文件系统模块通过尽可能少地加载文件、并在虚拟用户（VU）之间共享同一块内存空间，来降低内存占用。这种方式显著降低了测试脚本的内存足迹，让你能加载并处理大文件而不耗尽内存。你可以查看我们的[文档](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/fs/?pg=blog&plcmt=body-txt)了解新功能的更多信息与示例。

v0.48.0 还包含来自 k6 团队与社区的更多内部改进、小幅改动与修复。完整列表请查看 [k6 发布说明](https://github.com/grafana/k6/releases/tag/v0.48.0)。

## 🌐 k6 browser 更新

[k6 browser](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=blog&plcmt=body-txt) 让你为 k6 测试自动化浏览器操作并采集 Web 性能指标。随着 k6 0.48.0 发布，k6 browser 现在支持 CPU 与网络限速！🥳

有了这个新特性，你可以用 `page.throttleNetwork` 限制网络带宽，模拟慢速网络连接的用户。例如，如果你想模拟用户通过 Slow 3G 连接你的应用，可以用下面的代码片段。


```
import { browser, networkProfiles } from 'k6/experimental/browser';

...

const context = browser.newContext();
const page = context.newPage();

page.throttleNetwork(networkProfiles['Slow 3G']);

...
```

你现在还可以用 `page.throttleCPU` 降低机器性能，模拟使用更慢设备的用户。例如，下面的代码片段会把机器性能降低四倍。


```
const context = browser.newContext();
const page = context.newPage();

page.throttleCPU({ rate: 4 });
```

一如既往，请务必阅读 [k6 0.48.0 完整发布说明](https://github.com/grafana/k6/releases/tag/v0.48.0)获取全部信息，如果需要帮助，请在[社区论坛](https://community.grafana.com/c/grafana-k6/k6-browser/79/?pg=blog&plcmt=body-txt)提问！

## ☁️ Grafana Cloud k6 新动态

今年我们宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 正式可用 —— 它是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中我们全托管的性能测试解决方案。如果你想试试，Grafana Cloud 有永久免费方案，每月 500 虚拟用户小时等等。[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！

*注：现有 k6 Cloud 客户将在之后某个时间迁移到 Grafana Cloud k6。*

我们持续为 Grafana Cloud k6 添加更多特性。最近新增的包括：

- **[用户自定义的项目限额与配额](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/limits-and-quotas/?pg=blog&plcmt=body-txt)**：在 Grafana Cloud k6 中创建性能测试时，你必须定义若干参数，例如 VU 与测试时长。这个新特性让管理员可以为单个项目设置参数限额与配额，避免计费周期末出现意外账单。

%3Aquality(90)%2F&w=3840&q=75)

- **[Grafana Cloud k6 分布式追踪](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)的改进**：包括新的 trace 树视图、trace 对比视图，以及 Query Editor 与 Explore 中的 trace 支持。
- **[Performance Insights 中的浏览器支持](https://grafana.com/docs/grafana-cloud/k6/analyze-results/get-performance-insights/?pg=new-in-grafana-k6-the-latest-oss-features-in-v0-48-0-and-user-defined-project-limits-in-grafana-cloud-k6&plcmt=in-text#web-vitals-alerts)**：现在在测试中运行浏览器时，你可以获得与 web vitals 相关的洞察。

**我们正在积极寻找客户试用 Private Load Zones v2，它目前处于 Public Preview 阶段。** 这一 [k6-operator](https://grafana.com/docs/k6/latest/testing-guides/running-distributed-tests/?pg=blog&plcmt=body-txt) 的增强让用户更容易在自己的 K8s 集群里创建「负载生成器」来测试内部服务。进一步了解如何设置 Private Load Zones，请看我们的[文档](https://grafana.com/docs/grafana-cloud/k6/author-run/private-load-zone-v2/?pg=blog&plcmt=body-txt)。

## 🔧 k6-operator

本周期内我们发布了 k6-operator [v0.0.12](https://github.com/grafana/k6-operator/releases/tag/v0.0.12)。

这个版本主要改进了上一版本引入的 `PrivateLoadZone` 工作流。

其他更新包括：

- 期待已久的 DNS 限制移除，改用 `ClusterIP`，感谢 [@CarlJi](https://github.com/CarlJi)。
- 支持使用 `topologySpreadConstraints` 控制负载测试任务在集群中的分布，以及文档更新，感谢 [@aslafy-z](https://github.com/aslafy-z)。
- 基于 [@MarkDPierce](https://github.com/MarkDPierce)、[@josh-ferrell](https://github.com/josh-ferrell)、[@illrill](https://github.com/illrill)、[@edwintye](https://github.com/edwintye) 贡献的若干 Helm chart 改进。
- 修复 linter 问题、改进代码库，来自 Hacktoberfest 贡献者 [@u5surf](https://github.com/u5surf)。

感谢本版本的所有贡献者！💗

## ⚙️ k6 扩展最新动态

一如既往，本发布周期内扩展生态也发生了一些激动人心的变化！

以下是对官方扩展的更新：

- [xk6-dashboard](https://github.com/grafana/xk6-dashboard) v0.6.1：正在积极开发，我们希望将来把它纳入 k6 核心功能。
- [xk6-sql](https://github.com/grafana/xk6-sql) v0.3.0：现在使用微软官方的 SQL Server JDBC Driver。
- [xk6](https://github.com/grafana/xk6) v0.10.0：更新基础 Docker 镜像，以处理漏洞扫描发现的问题。

我们已弃用并归档 [xk6-amqp](https://github.com/grafana/xk6-amqp) 与 [xk6-docker](https://github.com/grafana/xk6-docker) 扩展。社区成员之后可能会接手 AMQP 支持，我们后续会了解更多情况。

来自社区，我们看到若干扩展的更新与修复：

- [golioth/xk6-coap](https://github.com/golioth/xk6-coap)
- [thotasrinath/xk6-couchbase](https://github.com/thotasrinath/xk6-couchbase)
- [oleiade/xk6-encoding](https://github.com/oleiade/xk6-encoding)
- [mostafa/xk6-kafka](https://github.com/mostafa/xk6-kafka)
- [pmalhaire/xk6-mqtt](https://github.com/pmalhaire/xk6-mqtt)
- [elastic/xk6-output-elasticsearch](https://github.com/elastic/xk6-output-elasticsearch)
- [leonyork/xk6-output-timestream](https://github.com/leonyork/xk6-output-timestream)
- [Juandavi1/xk6-prompt](https://github.com/Juandavi1/xk6-prompt)
- [walterwanderley/xk6-stomp](https://github.com/walterwanderley/xk6-stomp)
- [kubeshop/xk6-tracetest](https://github.com/kubeshop/xk6-tracetest)

此外，至少**七个新扩展**在野外被发现：

- [Mistyrain520/xk6-zap](https://github.com/Mistyrain520/xk6-zap)：提供结构化日志输出支持。
- [MATRIXXSoftware/xk6-diameter](https://github.com/MATRIXXSoftware/xk6-diameter)：增加对 *Diameter* 协议的支持。
- [akiomik/xk6-nostr](https://github.com/akiomik/xk6-nostr)：让你用 *Nostr* 协议测试 relay 服务器。
- [fernandoescolar/xk6-azservicebus](https://github.com/fernandoescolar/xk6-azservicebus)：让你从 Azure Service Bus 收发消息。
- [kelseyaubrecht/xk6-webtransport](https://github.com/kelseyaubrecht/xk6-webtransport)：支持使用 *WebTransport* 协议的双向流。
- [nikosn/xk6-ocsp](https://github.com/nikosn/xk6-ocsp)：让你测试 *Online Certificate Status Protocol (OCSP)* 响应方。
- [szkiba/tygor](https://github.com/szkiba/tygor)：Ivan Szkiba 的实验性工具，通过 TypeScript 声明文件以 API-first 方式创建新扩展。

下图对比 `open()` 与 `k6/experimental/fs` 在 VU 间的内存模型：

```
  使用 open()
  ┌───────────────────────────────────────────────────────┐
  │  VU 1 ──▶ [ 文件副本 A  ]  100 MB                     │
  │  VU 2 ──▶ [ 文件副本 B  ]  100 MB                     │
  │  VU 3 ──▶ [ 文件副本 C  ]  100 MB                     │
  │  ...                                                  │
  │  VU N ──▶ [ 文件副本 N  ]  100 MB                     │
  │                                                       │
  │  峰值内存 ≈ N × 100 MB  → 大文件容易 OOM               │
  └───────────────────────────────────────────────────────┘

  使用 k6/experimental/fs
  ┌───────────────────────────────────────────────────────┐
  │  VU 1 ──┐                                             │
  │  VU 2 ──┤                                             │
  │  VU 3 ──┼──▶ [ 共享内存中的同一份文件 ]  100 MB         │
  │  ...    │                                             │
  │  VU N ──┘                                             │
  │                                                       │
  │  峰值内存 ≈ 100 MB（与 VU 数无关）                      │
  └───────────────────────────────────────────────────────┘
```

差异的关键在于：`open()` 在 init context 中为每个 VU 各自复制一份内容，而 fs 模块把文件句柄放在共享内存里，各 VU 按需读取相同的内存页。

> 💡 **译注**：k6 的 init context 是每个 VU 独立执行的 —— 脚本顶层的 `open()` 调用会在每个 VU 初始化时各跑一遍，因此一个 100 MB 的测试数据文件在 500 VU 的场景下会占用约 50 GB 内存。`k6/experimental/fs` 之所以能打破这个规律，是因为它把文件内容放在 VU 之间共享的只读内存里，VU 只持有指向它的句柄。需要注意该模块仍标注为 experimental，API 可能在后续版本变动。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- Mistyrain520/xk6-zap：提供结构化日志输出支持
- Grafana k6 v0.48.0 已发布，支持在测试中内存高效地处理大文件，并为 Grafana k6 OSS 带来大量其他改进
- 随着 k6 0.48.0 发布，k6 browser 现在支持 CPU 与网络限速！

**行文脉络**

- 🙌 Grafana k6 v0.48.0 发布
- 🌐 k6 browser 更新
- ☁️ Grafana Cloud k6 新动态
- 🔧 k6-operator
- ⚙️ k6 扩展最新动态

*（本段由正文结构与核心要点自动整理。）*
