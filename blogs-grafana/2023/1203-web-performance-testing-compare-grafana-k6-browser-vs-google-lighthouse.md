# Web 性能测试：Grafana k6 browser 与 Google Lighthouse 对比

> 原文标题：Web performance testing: Compare Grafana k6 browser vs. Google Lighthouse
> 原文链接：https://grafana.com/blog/web-performance-testing-compare-grafana-k6-browser-vs-google-lighthouse/
> 发布日期：2023-06-02

---


## 核心要点

- 要测量网站性能，k6 browser 提供了类似 Playwright 的 API，便于上手
- 不过，让 k6 browser 成为 Grafana Cloud k6 一部分的工作正在进行中
- 而 k6 browser 通过复用 k6 已有的能力，天然支持混合方式
- Grafana k6 browser 模块用于模拟用户与浏览器页面的交互，并采集与该交互相关的 Web 性能指标
- 自 2021 年推出该模块以来，我们经常被问到：作为一个测量网页性能的工具，它与 Google Lighthouse 相比如何？

## 导读

[Grafana k6 browser](https://k6.io/docs/using-k6-browser/overview/?pg=blog&plcmt=body-txt) 模块用于模拟用户与浏览器页面的交互，并采集与该交互相关的 Web 性能指标。自 2021 年推出该模块以来，我们经常被问到：作为一个测量网页性能的工具，它与 [Google Lighthouse](https://developer.chrome.com/docs/lighthouse/overview/) 相比如何？（全文分 3 个小节展开。）

---

本篇博客从多个角度对比 k6 browser 与 Google Lighthouse，包括：

- 这两个工具如何帮助做性能测试
- 这两个工具如何运行测试
- 这两个工具采集哪些指标
- 这两个工具如何互补

*注：k6 browser 是 Grafana k6 OSS 的一部分。本文的目标是把 k6 browser 模块——而不是整个 k6 生态——与 Google Lighthouse 做对比。*

> 💡 **译注**：k6 browser 是 k6 在原有**协议级**压测能力（直接发 HTTP 请求，不渲染页面）之上叠加的一层**真实浏览器**驱动。协议级脚本擅长造高并发、量后端容量；浏览器级脚本擅长验证用户可见的体验（渲染、交互、前端指标）。两者能写在同一个脚本里同时跑，这种同时从协议层和浏览器层施压的方式就叫**混合性能测试（hybrid performance testing）**。理解这个二分是读懂后文所有对比的前提。

## k6 browser 与 Google Lighthouse 概览

在开发 Web 应用时，从前端或浏览器的视角测试性能至关重要——我们在[网站负载测试指南](https://k6.io/docs/testing-guides/load-testing-websites/?pg=blog&plcmt=body-txt)中对此做了详尽阐述。k6 browser 与 Google Lighthouse 都能测量 Web 应用的性能，但两者之间存在关键差异。

### k6 browser：用 k6 做前端测试

k6 browser 把浏览器操作自动化，并作为你现有 k6 测试的一部分来采集前端性能指标。借助 k6 browser，你可以在网站上模拟特定的用户旅程，并找出与用户体验相关的错误。一个 k6 browser 测试结束后，它会报告浏览器指标，你可以把这些指标当作网站性能的参考基线。借助 k6 browser，你还可以把浏览器级脚本与现有的协议级脚本混用，实现[混合性能测试方法](https://k6.io/hybrid-performance-testing/?pg=blog&plcmt=body-txt)。

### Google Lighthouse：测量网站整体质量

Google Lighthouse 是一个开源工具，可用于提升网站的整体质量。除了测量性能，Google Lighthouse 还会执行可访问性（accessibility）、SEO 等方面的审计。这些审计会给出评分，并生成一份带有改进建议的报告。

## Web 性能工具对比

再次强调，虽然 k6 browser 与 Google Lighthouse 都测量 Web 应用性能，但它们在多个方面有所不同。

下表总结了 k6 browser 与 Lighthouse 之间的关键对比点：

| 对比维度 | k6 browser | Google Lighthouse |
|---------|-----------|-------------------|
| 主要目标 | 前端性能 + 用户旅程的功能验证 | 网站整体质量（性能、可访问性、SEO） |
| 运行方式 | k6 脚本（Playwright 风格 API） | Chrome DevTools / Lighthouse 库 / PageSpeed Insights |
| 后端压测 | 可复用 k6 协议级脚本，支持混合测试 | 不支持，仅前端 |
| 指标 | Google Web Vitals，含 FID（可脚本化交互） | Google Web Vitals（不含 FID）+ Speed Index + TBT |
| 数据来源 | Lab data（受控环境） | Lab data（受控环境） |
| 报告产物 | 指标数据，可推送至后端/可视化 | 评分 + 带建议的报告 |

### 运行一次 Web 性能测试

要测量网站性能，k6 browser 提供了[类似 Playwright 的 API](https://k6.io/docs/javascript-api/k6-experimental/browser/#browser-level-apis)，便于上手。下面是一段示例代码：

```javascript
import { chromium } from "k6/experimental/browser";
import { check } from "k6";

export default async function () {
        const browser = chromium.launch({ headless: false });
        const page = browser.newPage();

        // Navigate to the demo page and login
        await page.goto("https://test.k6.io/my_messages.php");
        page.locator('input[name="login"]').type("admin");
        page.locator('input[name="password"]').type("123");

        const submitButton = page.locator('input[type="submit"]');

        await Promise.all([page.waitForNavigation(), submitButton.click()]);

        check(page, {
                header: page.locator("h2").textContent() == "Welcome, admin!",
        });

        page.close();
        browser.close();
}
```

k6 browser 测试只能通过 [k6 OSS](https://k6.io/open-source/?pg=blog&plcmt=body-txt) 运行。不过，让 k6 browser 成为 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/k6?pg=blog&plcmt=body-txt) 一部分的工作正在进行中。

另一方面，Lighthouse 测试可以通过多种方式生成，包括：

- Chrome DevTools
- 通过 Google Lighthouse 库以编程方式运行
- PageSpeed Insights

*注：这不是完整清单。你还可以使用 [WebPageTest](https://www.webpagetest.org/) 这类工具，以及 [Playwright](https://www.npmjs.com/package/playwright-lighthouse)、[Cypress](https://www.npmjs.com/package/cypress-audit) 这类测试框架来执行 Lighthouse 审计。*

下面简单看下这些选项。

#### Chrome DevTools

运行 Lighthouse 测试最方便的方式是使用 Chrome DevTools：

1. 下载 Google Chrome
2. 打开你要审计的 URL
3. 打开 DevTools 并使用 Lighthouse 标签页

#### Google Lighthouse 库

如果需要更多灵活性或更高级的用法，可以用 [Google Lighthouse 库](https://github.com/GoogleChrome/lighthouse)通过命令行或作为 Node 模块以编程方式执行审计。

#### PageSpeed Insights

[PageSpeed Insights](https://pagespeed.web.dev/) 是另一个可以运行 Lighthouse 测试的免费工具。它在 Lighthouse 所用的实验室数据（lab data）之上，还叠加了真实世界的数据（field data）。要运行测试，打开 PageSpeed Insights，输入你想审计的 URL，然后查看网站性能报告。

### Web 性能测试策略

一套完整的性能测试策略必须同时考虑前端与后端性能。推荐的做法是[混合性能测试](https://k6.io/hybrid-performance-testing/?pg=blog&plcmt=body-txt)，即同时结合协议级测试与浏览器级测试。

Lighthouse 只测量应用的前端性能，因此你需要另一个工具来测量后端性能。而 k6 browser 通过复用 k6 已有的能力，天然支持混合方式。

下图示意两种工具在「施压层级」和「数据来源」上的位置差异：

```
                     被测系统
     ┌──────────────────────────────────────────────┐
     │  浏览器渲染 / JS 执行 / 页面交互             │
     │  ─────────────────────────────────────────   │
     │  HTTP / gRPC 接口   ──▶  后端服务   ──▶ DB   │
     └──────────────────────────────────────────────┘
              ▲                        ▲
              │ 浏览器级               │ 协议级
              │                        │
     ┌────────┴────────┐      ┌────────┴─────────┐
     │ k6 browser      │      │ k6 协议级脚本    │
     │ + Lighthouse    │      │ （仅 k6 具备）   │
     └─────────────────┘      └──────────────────┘
              │                        │
              └──────────┬─────────────┘
                         ▼   同一个 k6 测试内混跑
              ┌────────────────────────────┐
              │ 混合性能测试（hybrid）     │
              │ 一次施压，前后端同时观测   │
              └────────────────────────────┘
```

Lighthouse 只覆盖上半层（浏览器），k6 则能上下两层同时施压——这正是「混合」二字的含义。

### Web 性能指标

在浏览器性能指标方面，k6 browser 与 Lighthouse 都会报告 [Google Web Vitals](https://web.dev/vitals/)。Web Vitals 是工程师当前用来衡量网站用户体验的标准。

历史上，k6 browser 只报告少量浏览器指标，例如 `browser_loaded` 和 `browser_dom_content_loaded`。但这些指标已不能像过去那样准确反映用户体验。因此，从 [k6 0.45.0 版本](https://github.com/grafana/k6/releases/tag/v0.45.0)起，这些指标已被移除，改用 Web Vitals。Web Vitals 能更好地衡量页面的性能与用户体验。

尽管 k6 browser 与 Lighthouse 都报告 Web Vitals，但它们报告的内容存在一些差异。

#### Core Web Vitals

论及 Web 性能，[Core Web Vitals](https://web.dev/learn-core-web-vitals/) 是「三位一体」的核心指标。这些指标适用于所有网页，用于衡量页面的加载性能、交互性与视觉稳定性。

Lighthouse 不测量 [FID](https://web.dev/fid/)，因为这需要真实的用户交互，而 Lighthouse 默认只分析页面的首次加载。相反，k6 browser 可以测量 FID，因为它提供了让你用脚本编排用户交互的 API。

#### 其他 Web Vitals

k6 browser 与 Lighthouse 也都跟踪被称为[其他 Web Vitals](https://web.dev/vitals/#other-web-vitals)的指标。这些指标不是强制项，但能为用户体验提供额外洞察。

Lighthouse 还会跟踪一个叫 [Speed Index](https://developer.chrome.com/en/docs/lighthouse/performance/speed-index/) 的指标，它不属于 Google Web Vitals。

### Lab data 与 field data

最后一个对比维度是两个工具所用的数据。Lighthouse 使用 lab data（实验室数据），即从受控环境中、用预定义设备与网络设置采集到的数据。使用 lab data 可以让你更早地测试性能，这也是 Lighthouse 广受欢迎的原因之一。虽然它无法测量需要真实用户交互的指标（如 FID），但 Lighthouse 可以测量 [TBT](https://web.dev/tbt/)，这是一个不错的替代项。

k6 browser 同样属于 lab data 范畴。它报告的指标来自 k6 处理的隔离执行，并配合特定的测试配置。

要准确测量 Core Web Vitals，你需要 field data（现场数据）。与 lab data 不同，field data 采集自真实用户，因此更贴近真实用户体验。PageSpeed Insights 与 [Chrome User Experience Report](https://developer.chrome.com/docs/crux/dashboard/) 这类工具可以提供来自真实用户的洞察。另一个选择是使用真实用户监控类可观测性方案，例如 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，来监控真实用户的前端体验。

## 可以同时使用这两个 Web 性能测试工具吗？

谈到 Web 性能，我们建议尽可能多地使用工具，以提升网站的整体用户体验。

Lighthouse 非常适合快速反馈与诊断，用来迅速解决网站性能上那些「低垂的果实」。但如果你既想测量 Web 性能，又想利用混合性能测试方法，那么 k6 browser 是个很棒的工具。

请记住，Lighthouse 与 k6 browser 提供的都是 lab data。要准确衡量真实用户体验，你还需要用能提供 field data 的其他工具来补充。

> ## 延伸阅读：k6 browser
>
> [k6 browser 上手指南](https://k6.io/blog/get-started-with-k6-browser/?pg=blog&plcmt=body-txt)
>
> [k6 browser 指标](https://k6.io/docs/using-k6-browser/browser-metrics/?pg=blog&plcmt=body-txt)
>
> [视频：用 k6 做浏览器测试](https://www.youtube.com/watch?v=N7VJ9X5yAKo)

---

## 总结

**关键结论**

- 要测量网站性能，k6 browser 提供了类似 Playwright 的 API，便于上手
- 不过，让 k6 browser 成为 Grafana Cloud k6 一部分的工作正在进行中
- 而 k6 browser 通过复用 k6 已有的能力，天然支持混合方式

**行文脉络**

- k6 browser 与 Google Lighthouse 概览
- Web 性能工具对比
- 可以同时使用这两个 Web 性能测试工具吗？

*（本段由正文结构与核心要点自动整理。）*
