# Grafana Cloud k6 中的浏览器测试：如何优化前端 Web 性能

> 原文标题：Browser testing in Grafana Cloud k6: how to optimize frontend web performance
> 原文链接：https://grafana.com/blog/browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance/
> 发布日期：2024-10-25

---


## 核心要点

- 现在，我们很高兴地告诉你，你也可以用 Grafana Cloud k6 新增的浏览器测试能力来验证网站的前端性能
- 理解应用在测试执行期间的行为至关重要，因此 Grafana Cloud k6 中的浏览器测试提供了完整的追踪能力
- 过去，Grafana Cloud k6 只帮你覆盖了其中一项：用协议测试检查网站的后端 API
- 这项能力由 k6 browser 模块驱动，让你在 Grafana Cloud k6 中运行浏览器测试，确保终端用户体验尽可能好
- 继续往下读，了解 Grafana Cloud k6 中的浏览器测试（现已 GA）以及今天就能怎么开始写测试

## 导读

现代网站通常有一个后端 API 和一个前端用户界面。要交付可靠的用户体验并优化参与度，两边都得测。（全文分 4 个小节展开。）

---

过去，[Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/testing/k6/?pg=blog&plcmt=body-txt) 只帮你覆盖了其中一项：用协议测试检查网站的后端 API。现在，我们很高兴地告诉你，你也可以用 Grafana Cloud k6 新增的浏览器测试能力来验证网站的前端性能。

这项能力由 [k6 browser](https://grafana.com/docs/k6/latest/javascript-api/k6-browser/?pg=blog&plcmt=body-txt) 模块驱动，让你在 Grafana Cloud k6 中运行浏览器测试，确保终端用户体验尽可能好。它的原理是提供[浏览器级 API](https://grafana.com/docs/k6/latest/javascript-api/k6-browser/?pg=blog&plcmt=body-txt)，让你能与真实浏览器交互，模拟点击、输入、页面跳转等用户行为。在此之上，你可以采集前端指标，提升站点可靠性，并找出和修复性能问题。

继续往下读，了解 Grafana Cloud k6 中的浏览器测试（现已 GA）以及今天就能怎么开始写测试。

## 为什么要写浏览器测试、怎么写

浏览器测试非常适合功能测试与 UI 测试（它也能支撑其他测试类型，稍后讲到）。如上所述，浏览器测试让你模拟真实用户操作，从而获得关于前端功能的细致洞察。比如你可以验证按钮响应是否正确、表单是否按预期提交、页面渲染是否没有异常。

在 Grafana Cloud k6 中，你可以为网站编写端到端测试，并在 Grafana Cloud 上一批自动管理的 Chromium 浏览器上运行它们。与 [k6 协议测试](https://grafana.com/docs/grafana-cloud/testing/k6/?pg=browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance&plcmt=in-text)一样，浏览器测试可以用 JavaScript 或 TypeScript 编写。此外，k6 browser API 与 [Playwright](https://playwright.dev/) API 相似，熟悉 Playwright Web 测试平台的人能很快上手。

下面是一段浏览器测试示例：它自动连接 Grafana Cloud 管理的浏览器，在浏览器中打开一个空白页，访问 [test.k6.io](https://test.k6.io/)，对页面截屏，最后关闭页面。

```
import { browser } from "k6/browser";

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
	const page = await browser.newPage();
	await page.goto("https://test.k6.io/");
	await page.screenshot({
		path: "screenshot.png",
	});
	await page.close();
}
```

关于如何编写测试的更多信息，请参考 [k6 browser API](https://grafana.com/docs/k6/latest/javascript-api/k6-browser/?pg=blog&plcmt=body-txt) 文档。

## 可视化与分析浏览器测试结果

有了 Grafana Cloud k6 的浏览器测试，你能获得网站健康状况的整体视图，更容易为更快更顺畅的用户体验做优化。

一次浏览器测试跑完后，测试结果包含以下组成部分：

- Performance Overview
- Cloud Insights
- Browser Timeline
- Screenshots

我们逐个细看。

### Performance Overview

Grafana Cloud k6 浏览器测试最出彩的能力之一，是能采集详细的 [Web Vital 指标](https://web.dev/articles/vitals#core-web-vitals)。这些指标帮你更深入理解用户如何感知网站性能，从而精确定位需要优化的部分。

更多信息请参考我们的[浏览器指标](https://grafana.com/docs/k6/latest/using-k6-browser/metrics/?pg=blog&plcmt=body-txt)文档。

### Cloud Insights

[Cloud Insights](https://grafana.com/docs/grafana-cloud/testing/k6/analyze-results/get-cloud-insights/?pg=blog&plcmt=body-txt)会自动分析 metrics、logs、traces 这类遥测数据，找出被测系统内部或你的 k6 测试脚本中的潜在问题。Cloud Insights 还会分析底层 Grafana Cloud k6 基础设施，以理解它可能对测试运行造成的影响。

更多信息请参考我们的 [Cloud Insights](https://grafana.com/docs/grafana-cloud/testing/k6/analyze-results/get-cloud-insights/reference/?pg=browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance&plcmt=in-text) 文档。

### Browser Timeline

理解应用在测试执行期间的行为至关重要，因此 Grafana Cloud k6 中的浏览器测试提供了完整的追踪能力。Browser Timeline 区块展示一个独立视图，你可以在其中检视测试运行中每个页面各自的 Web Vital 指标，以及每个页面调用的每个方法。

它记录了一条详细的事件时间轴，精确展示测试的每一步如何推进。这条时间轴对识别性能问题极为宝贵——比如加载缓慢的资源、低效的代码执行，或有问题的第三方服务。

### Screenshots

要完整理解终端用户体验，截图至关重要。在 Grafana Cloud k6 的浏览器测试中，你可以在测试运行期间截屏，从视觉上检查页面状态。这样你就能在测试任意时刻从视觉上评估应用的外观与行为，更容易发现 UI 小故障、渲染问题或意外行为。

这种视觉反馈与性能数据结合，给出应用状态的完整画面，让调试更高效。

更多信息请参考 [Browser Timeline 与 Screenshots](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-03-browser-timeline-and-screenshots-in-grafana-cloud-k6/?pg=blog&plcmt=body-txt) 以及[浏览器测试结果](https://grafana.com/docs/grafana-cloud/testing/k6/analyze-results/inspect-browser-test-results/?pg=blog&plcmt=body-txt)文档。

## 不同类型的浏览器测试

除了纯粹的浏览器测试，Grafana Cloud k6 中的浏览器测试还能与其他测试方式组合，包括：

- **混合测试（Hybrid testing）**：这种方式结合了协议级测试与浏览器级交互的优势。比如你可以一边验证后端 API endpoint 工作正常，一边测试前端的响应性与 UI 元素。这提供了完整覆盖，确保后端逻辑与前端行为完全对齐。更多信息请参考[这份文档](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance&plcmt=in-text#run-both-browser-level-and-protocol-level-tests-in-a-single-script)。
- **负载测试**：用 Grafana Cloud k6 的浏览器测试，你可以模拟高流量场景，测试应用在多个用户同时操作时的表现。这帮你把潜在的性能瓶颈暴露在影响用户之前。更多信息请参考[这些技术文档](https://grafana.com/docs/k6/latest/testing-guides/load-testing-websites?pg=browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance&plcmt=in-text)。

把这些方式组合起来，你就能构建一套健壮的测试策略，映照现代 Web 应用的复杂性，同时在 Grafana Cloud 中追踪结果。

## 带浏览器检查的 Synthetic Monitoring

浏览器测试也在 [Grafana Cloud Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中提供 Public Preview。这项能力帮你持续验证最关键的用户旅程，进一步评估网站性能与可用性。

你写的任何 k6 脚本都可以在 Synthetic Monitoring 与 Grafana Cloud k6 之间直接复用，因为它们由同一套浏览器测试引擎支撑。这让你能把监控脚本复用于性能测试，反之亦然。在整个软件开发生命周期中使用同一套脚本框架，你能打破开发、测试与运维之间的壁垒，显著提升效率。

下图示意同一份 k6 脚本如何贯穿整个生命周期：

```
                  ┌──────────────────────────────┐
                  │   同一份 k6 浏览器脚本        │
                  │   （JS / TS，k6/browser API） │
                  └───────────────┬──────────────┘
                                  │
            ┌─────────────────────┴─────────────────────┐
            ▼                                           ▼
   ┌──────────────────────┐                   ┌──────────────────────┐
   │ Grafana Cloud k6     │                   │ Synthetic Monitoring │
   │ 按需跑负载测试        │                   │ 按计划持续跑探测      │
   │  · 多 VU 并发         │                   │  · 全球探针位置       │
   │  · Cloud Insights    │                   │  · 浏览器检查        │
   │  · Browser Timeline  │                   │  · 告警联动          │
   └──────────┬───────────┘                   └──────────┬───────────┘
              │                                          │
              └──────────────┬───────────────────────────┘
                             ▼
   ┌──────────────────────────────────────────────────────────┐
   │ 同一套结果分析：Web Vitals / 截图 / 时间轴 / traces       │
   │  → Grafana 仪表盘 + 告警                                 │
   └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：协议测试与浏览器测试的关键差别在「保真度 vs 成本」。协议测试（k6 默认模式）只发 HTTP 请求，一个实例能轻松压出几万 VU；浏览器测试要真跑 Chromium、解析 HTML、执行 JS、渲染布局，单个实例可能只承载几个并发浏览器。所以实践中常见组合是：用协议测试压后端容量，用少量浏览器 VU 验证前端在压力下是否退化——也就是文中所说的 hybrid testing。

更多信息请参考我们关于 [Synthetic Monitoring 中的浏览器检查](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=browser-testing-in-grafana-cloud-k6-how-to-optimize-frontend-web-performance&plcmt=in-text)的文档。

---

## 总结

**关键结论**

- 现在，我们很高兴地告诉你，你也可以用 Grafana Cloud k6 新增的浏览器测试能力来验证网站的前端性能
- 理解应用在测试执行期间的行为至关重要，因此 Grafana Cloud k6 中的浏览器测试提供了完整的追踪能力
- 过去，Grafana Cloud k6 只帮你覆盖了其中一项：用协议测试检查网站的后端 API

**行文脉络**

- 为什么要写浏览器测试、怎么写
- 可视化与分析浏览器测试结果
- 不同类型的浏览器测试
- 带浏览器检查的 Synthetic Monitoring

*（本段由正文结构与核心要点自动整理。）*
