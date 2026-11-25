# 编写更好的浏览器测试的 5 个建议（面向性能测试与合成监控）

> 原文标题：5 tips to write better browser tests for performance testing and synthetic monitoring
> 原文链接：https://grafana.com/blog/5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring/
> 发布日期：2024-11-22

---


## 核心要点

- 每一次迭代都会等待默认的 30 秒后才超时并抛出失败
- 这对我们的测试可能是个问题，因为它会把一个 VU「阻塞」30 秒，才结束迭代并重新开始
- 如果你手动跟着做（或按建议 1 关掉 headless 模式），你会注意到每个阶段都必须等某些东西渲染出来才能继续
- k6 随时间长演进，浏览器 check 有两个重要里程碑：引入 event loop，以及把所有 browser API 实现为异步方法
- 在本机安装 Grafana k6

## 导读

考虑到现代网站的复杂度，浏览器测试对保障良好的用户体验至关重要。借助 [Grafana k6 browser 模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)，你可以与真实的 Web 浏览器交互、模拟用户操作（点击、输入、页面跳转），从而采集前端指标、提升站点可靠性，并在性能问题影响到用户之前把它修好。（全文分 6 个小节展开。）

---

k6 browser 模块是 [Grafana k6 OSS](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt) 的一部分，同时也兼容我们全托管的 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 方案，以及 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)，可开箱获得监控能力。这意味着你可以按测试需求，在三种环境中复用同一份浏览器测试脚本。

k6 browser 模块的 API 与 [Playwright](https://playwright.dev/) 相似，让熟悉 Playwright Web 测试框架的人容易写出第一个浏览器测试。话虽如此，我们知道在编写浏览器测试脚本、并把它集成进工作流时，一些最佳实践能带来很大差别。

本文列出五条你今天就能用上的建议，用于在 Grafana k6、Grafana Cloud k6 和 Grafana Cloud Synthetic Monitoring 中写出更好的浏览器测试。

## 建议 1：在本地运行测试，获得更快的反馈循环

包括 Grafana Cloud k6 和 Synthetic Monitoring 在内的云产品，是可视化脚本输出的最佳方式；但在本机本地运行测试，是更快调试与迭代的好办法。开始时你需要：

- [在本机安装 Grafana k6](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)
- 有可用的 Chrome（或[基于 Chromium 的浏览器](https://alternativeto.net/category/browsers/chromium-based/)）
- 建一个空目录
- 用 `shared-iterations` [executor](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/shared-iterations/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)创建一个脚本

为了在本地调试浏览器脚本，请确保测试场景只跑一个虚拟用户（VU）和一次迭代。`shared-iterations` executor 默认就是这些设置，因此是调试的完美选择。你可以快速跑测试、读日志输出，并在编写过程中缩短反馈循环。

随着测试变长、变复杂，日志可能变得太嘈杂而不好用，或者缺少定位潜在问题的关键信息。以这个测试 [grafana.com](https://grafana.com/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text) 联合登录（federated login）流程的脚本为例：

**federated-login-test.js**

```javascript
import { browser } from "k6/browser";
import { check } from "https://jslib.k6.io/k6-utils/1.6.0/index.js";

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
	const context = await browser.newContext();
	const page = await context.newPage();

	await page.goto(`https://grafana.com/`);
	await page.locator(`#menu__login-link`).click();
	await page.waitForNavigation();

	await page.locator(`button[aria-label="Login using Google"]`).click();
	await page.waitForNavigation();

	// You will have to add or replace the __ENV variables as appropriate.
	await page
		.locator(`input[aria-label="Email or phone"]`)
		.fill(__ENV.GRAFANA_STACK_USER_EMAIL);

	await page.locator(`//*[text()="Next"]`).click();

	await check(page.locator(`form h2`), {
		"Form heading text is correct": async (lo) =>
			(await lo.textContent()) === `Grafana Labs`,
	});

	await page.close();
}
```

你可以在终端执行 `k6 run federated-login-test.js` 运行它，但看起来测试提前结束了。check 从未运行，所以不会触发阈值失败；而如果你检查日志，会看到：

```text
Uncaught (in promise) getting text content of "h2": Inspected target navigated or closed
```

这条日志很难懂，尤其是如果你不熟悉底层 API 在做什么。如果你在自己浏览器里一步步点下去，也看不出问题在哪——因为你最终到达的页面上，`document.querySelector('form h2').textContent` 是有效的，并返回预期结果。

用 [k6 browser CLI 选项](https://grafana.com/docs/k6/latest/using-k6-browser/options/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text#environment-variable-options)，你可以关掉 headless 模式，在屏幕上看着 Chromium 实例，跟着机器人一步步执行脚本。

```bash
K6_BROWSER_HEADLESS=false k6 run {{scriptName}}.js
```

这常常能提供无价的洞察，帮你发现日志本身无法充分传达的问题。

在上面的例子里，现在很容易看出问题所在：最后一页从未到达。我们忘了在点击 **next** 按钮后等待导航变化，于是异步的 check 函数无法成功完成——因为它在执行过程中，页面上下文被取消了。

解决办法是在第 36 行加上 `page.waitForNavigation()`，现在测试就通过了。🎉

机器人与浏览器交互时比人快得多。你可能想用 `page.screenshot()` 方法，或用 `page.waitForTimeout()` 人为拉长异步步骤之间的时间，好让自己看清发生了什么。不过，如果你为了调试往脚本里注入了超时，记得事后删掉，因为……

## 建议 2：超时和 sleep 是反模式！

如果你以前见过 k6 脚本，很可能里面包含 `sleep(t)`。在非浏览器、聚焦于协议级 API 测试的脚本里，这常常是[模拟真实用户输入延迟](https://grafana.com/docs/k6/latest/using-k6-browser/recommended-practices/simulate-user-input-delay/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)的必要步骤。然而在处理浏览器时，这会成为测试不稳定、不可靠的源头，并变得难以理清和调试。原因是：k6 脚本暂停了，但浏览器仍以未知速率继续执行它的任务和进程，而这个速率在每次测试之间可能都不同。

如果在 **federated-login-test.js** 脚本里，你不加 `page.waitForNavigation()` 而是加 `sleep(5)`，通常也能让测试通过；但这样一来，每次运行时你都会引入下面两个问题之一：

- 脚本中的一次迭代运行时间超过了必要值（于是要花钱）
- 脚本中的一次迭代运行时间不够长并报告失败（于是也要花钱）

你加的 `sleep(t)` 或 `page.waitForTimeout()` 越多，这些问题就越是叠加、并引出更多问题。如果你把脚本用于 Grafana Cloud Synthetic Monitoring，浏览器 check 目前对[运行时长有限制](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text#public-preview-limitations)，所以你可能会无意中触碰上限。对 k6 浏览器测试而言，你还在不必要地增加内存与 CPU 消耗，这可能不仅让当前迭代失败，还会让整个脚本报告失败。

如果使用 `sleep(t)`，要注意它是 k6 原生的同步函数，会阻塞 JavaScript event loop。如果你使用了 [k6 timeline 功能](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-03-browser-timeline-and-screenshots-in-grafana-cloud-k6/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)，sleep 的时间会被算进 trace，于是你就失去了「服务究竟是何时变慢」这一宝贵洞察。

### 那该怎么做？

在上面的 **federated-login-test.js** 例子里，加 `page.waitForNavigation()` 就是解法。这个方法会等待浏览器窗口的 [load 事件](https://developer.mozilla.org/en-US/docs/Web/API/Window/load_event)触发，从而保证测试可靠，不会等得太短或太久。

如果你等的不是页面导航事件，而是页内某个尚未渲染出来的内容，那你要用 `page.locator()` 及其相关方法。

举个例子，下面这个浏览器脚本检查性能测试插件是否在 Grafana 中显示了预期信息。

**performance-app-renders.js**

```javascript
import { browser } from "k6/browser";
import { check } from "k6";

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
	const context = await browser.newContext();
	const page = await context.newPage();

	// You will have to add or replace the __ENV variables as appropriate.
	await page.goto(__ENV.GRAFANA_APP_URL);

	// login
	await page
		.locator(`[data-testid="data-testid Username input field"]`)
		.fill("admin");
	await page
		.locator(`[data-testid="data-testid Password input field"]`)
		.fill(__ENV.GRAFANA_APP_PASSWORD);
	await page.locator(`[data-testid="data-testid Login button"]`).click();
	await page.waitForNavigation();

	// navigate to Performance page
	await page.locator(`[data-testid="data-testid Toggle menu"]`).click();
	await page
		.locator(`[aria-label="Expand section Testing & synthetics"]`)
		.click();

	await page.locator(`//*[text()="Performance"]`).click();

	const perfH1Text = await page
		.locator(`//h1[text()="Performance"]`)
		.textContent();

	check(perfH1Text, {
		"Performance page heading is correct": (text) => text === "Performance",
	});

	await page.close();
}
```

如果你手动跟着做（或按建议 1 关掉 headless 模式），你会注意到每个阶段都必须等某些东西渲染出来才能继续。通过使用 `page.locator()` 及其[提供的方法](https://grafana.com/docs/k6/latest/javascript-api/k6-browser/locator/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)，脚本会等内容就绪后再继续。

把 `page.waitForNavigation()` 和 `page.locator()` 的方法组合使用，你就能得到可靠的脚本，而无需加入随意且不可靠的超时函数。

## 建议 3：考虑测试的异步执行

编写浏览器测试时，重要的是评估并考虑：

- 下一个函数调用*真正*在做什么？
- 从脚本的视角看，发生了什么？

k6 browser API 有意设计与 [NodeJS 的 Playwright API](https://playwright.dev/docs/api/class-playwright) 兼容。但 Grafana k6 并不运行在 NodeJS 环境中，而是用 [Go](https://go.dev/) 并把脚本通过 [Sobek](https://github.com/grafana/sobek) 转译。为什么这点重要？

k6 随时间长演进，浏览器 check 有两个重要里程碑：引入 [event loop](https://github.com/grafana/k6/pull/2228)，以及把所有 [browser API 实现为异步方法](https://github.com/grafana/k6/releases/tag/v0.52.0)。大多数情况下，编写浏览器测试应当与编写原生 JavaScript 无异，但会有一些不易察觉、难以识别的「坑」。

### 原生 k6/check 不支持传入异步函数

因为所有 k6 browser API 方法都是异步的，很容易顺手这样写 check：

```javascript
import { check } from 'k6'

...

// doesn't work
await check(page.locator(`h1`), {
  'text content is correct': async(lo) => (await lo.textContent()) === 'Expected content'
})
```

然而这不会生效，因为原生 k6 check 是同步的。要解决这个问题，可以把原生 k6 check 换成 [jslib.k6.io](https://jslib.k6.io/) 版本。它兼容，且可以直接替换进任何现有测试。

```javascript
import { check } from "https://jslib.k6.io/k6-utils/1.6.0/index.js"

...

// works!
await check(page.locator(`h1`), {
  'text content is correct': async(lo) => (await lo.textContent()) === 'Expected content'
})
```

### 不要不必要地使用 page.waitForNavigation

编写浏览器测试时，了解网站的底层架构很重要。你用的是单页应用（SPA，例如 React、Angular、Vue），还是传统的多页应用（MPA）？或者两者混用？

你可能会以为浏览器里 URL 一变就会触发页面加载事件——但如果你的应用是 SPA，它用的是浏览器的 [history.pushState](https://developer.mozilla.org/en-US/docs/Web/API/History/pushState) 方法，于是 `page.waitForNavigation()` 这个调用永远不会 resolve，会阻塞脚本后续执行，最终超时。这一点与下面这个「坑」一起特别值得注意。

### k6 在遇到之前不知道脚本里有什么

如果你的脚本执行中途中断了，那么在此之后声明并执行的 check、日志或自定义指标都不会被注册。如果你把脚本设置成「只有达到 check 失败阈值才失败」，你就会在测试结果里得到假阳性。*注：参见下面的额外建议来解决这个问题。*

### 拥有「机器人视角」

如果你拿上面那个 **performance-app-renders.js** 脚本，把 h1 的 locator 改一下，脚本就会失败！

```javascript
const perfH1Text = await page.locator(`#pageContent h1`).textContent();
```

日志里没有任何说明出了什么问题——只有一个失败的 check。如果从人的视角概括步骤：

- 打开你的 Grafana URL
- 填用户名、填密码，点击 **login**
- *等待页面导航*
- 点击 **menu** 开关，展开 **Testing & Synthetics**，点击 **Performance**
- 检查 h1 的文本内容是否为 "Performance"

如果你在自己浏览器里跟着做，打开 devTools 控制台执行 `document.querySelector('#pageContent h1').textContent`——它返回 "Performance!"。那到底怎么回事？

问题在于执行脚本的机器人在「思考」「看」和「评估」事物上比人**快得多**。如果你在脚本开头加上这段[有用的调试片段](https://gist.github.com/ckbedwell/c18142bb8aa20c7ba9133a8a53304e74)并打开 devTools 控制台，执行就会暂停，让你去调查发生了什么。

在等待插件加载的那一瞬间，Grafana 已经渲染出一个空的 h1，它满足了我们正在找的 selector，于是脚本继续执行 check 比较：h1 的文本内容不是 "Performance"，于是 check 和整个测试最终失败。

这就自然引出了我们的第四条建议……

## 建议 4：为 page.locator() 编写唯一且持久的 selector

我们有一份关于[选择元素](https://grafana.com/docs/k6/latest/using-k6-browser/recommended-practices/select-elements/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)最佳实践的指南，核心思想是创建持久的 selector，它们应当：

- 在页面上唯一（尽可能在整个流程中都唯一，正如上面那个 bug 所示！）
- 保证稳定
- 在脚本中传达意图

如果你要写一个浏览器脚本来测试 Grafana 的登录，检查 DOM 时，会看到 用户名 输入框的标记大致如下：

这个 input 元素上有若干属性。要决定该用哪个，你可以给它们各自打分：

- **autocapitalize** 属性可以立即排除。它不能保证页面唯一，与你试图选中的东西无关，而且在审阅测试脚本时很难推断你的意图。
- **class** 属性也许值得考虑。它常被标签管理工具或其他简陋的录制工具用作 selector。但使用这个属性有几个问题：

  - 不能保证页面唯一（本例中就不唯一，因为密码输入框共享相同的 class）
  - 它们常被开发者视为实现细节，容易变动（特别是在本例中，值由构建过程生成）
  - 即使它唯一且稳定，也会让测试脚本可维护性变差。别的读你脚本的人怎么推断出你是在选用户名输入框？
- **id** 属性本应唯一，但本例中它有和 **class** 类似的问题。熟悉 React API 的人会认出这个 ID 是由 `useId` [hook](https://react.dev/reference/react/useId) 生成的，所以如果开发者在页面上更靠前的组件里也用了这个 hook，这个 **id** 值就会变化，因此它不是一个稳定的 selector。本例中，它在读脚本时也不传达任何含义，因此不是好选择。
- **name** 与 **placeholder** 属性权重相近，两者都是稳定且能在测试脚本中传达含义的强候选。但还有一些额外考虑：

  - 如果你想把测试脚本复用于其他语言的页面测试，placeholder 形式的 selector 必须在脚本里更新。
  - 如果你没和开发团队/内容团队沟通过，他们可能并不知道自己刚刚被你拉进了一份「测试契约」。他们未来可能有正当理由修改这两个属性中的任一个，而并不知道你的脚本即将失效。
- 于是这就引出了 **data-testid**。它在 DOM 中唯一，在脚本中传达意图，而且它与其他团队之间有隐含契约：它的唯一用途就是供测试脚本使用，因此会保持稳定。这才是你该用的理想 selector。

```javascript
page.locator(`[data-testid="data-testid Username input field"]`);
```

这个过程对于拥有合适属性、或 ID/class 命名良好的元素非常有效。你还可以加上元素的标签名来加强并进一步明确意图。

但如果你手头没有任何有用的属性可用呢？有两种选择，可以结合使用：

1. 沿节点的父级向上查找一个合适的 selector。如果用这种方法，重要的是不要把 selector 写得与 DOM 结构绑得太紧。与 DOM 紧密耦合的 selector 很脆弱、容易失效，因为它们与开发者的实现绑得太紧，而实现随时可能改变。

```javascript
// good
page.locator(`#product-detail h2`);

// bad
page.locator(`#product-detail > section > div > div.arbitaryClass > h2`);
```

1. 使用带 `text()` 节点测试的 xpath selector。`page.locator()` 支持 xpath selector，[其中很多非常强大](https://devhints.io/xpath)。强烈建议按文本内容定位元素，因为这能让测试脚本与实现细节解耦，并让你像用户在页面上寻找东西那样来写 locator。

```javascript
page.locator(`//h2[text()="Product Title"]`);
```

## 建议 5：用 threshold 选项或 fail() 方法确保拿到正确结果

无论什么时候写测试，你都应该思考「什么样才算成功」这一验收标准。但浏览器测试的通过或失败该如何定义？

k6 提供 [checks API](https://grafana.com/docs/k6/latest/using-k6/checks/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)，让你在脚本执行的任意位置定义某件事是成功还是失败。一个 check 可以简单到确认某次 API 请求返回了成功的状态码、某个元素是否有正确的文本内容，或某段用户旅程耗时是否可接受。

你可能会觉得脚本里任何失败的 check 都应该让整个测试失败，但如果这是默认行为，大多数负载测试都会失败。写 k6 脚本时，你应当先弄清楚它运行在什么上下文（即：是性能测试还是合成监控？），以及用到哪些 scenario、VU 和迭代。

确定这些之后，你才能决定该如何理解成功与失败、该加哪些 check、以及合适的阈值——例如，这个 check 只是一个警告，还是我们测试的关键失败？

下面两个例子——一个用于性能测试、一个用于合成监控——都支持 k6 browser 模块，并演示你如何使用 checks API。

#### 使用 browser 模块的 Grafana k6 性能测试

k6 性能测试是一种通用方式，可以定义任意数量的 scenario、VU 和迭代。下面的例子中，我们有一个演示电商网站，用一个混合测试记录「如果推荐商品 API 意外承受重负载会发生什么」。我们的推荐引擎是应用的重要部分，但不像「保证客户能下单并结账」那样是业务关键。

**recommend-product-spike.js**

```javascript
import { browser } from "k6/browser";
import http from "k6/http";
import { check } from "https://jslib.k6.io/k6-utils/1.6.0/index.js";

const PRODUCT_IDS = __ENV.PRODUCT_IDS;

const HAS_SOME_LEEWAY = `warn`;
const SUPER_IMPORTANT_CHECK = `critical`;
const LESS_IMPORTANT = `info`;

export const options = {
        scenarios: {
                ui: {
                        executor: "constant-vus",
                        duration: "1m",
                        vus: 3,
                        options: {
                                browser: {
                                        type: "chromium",
                                },
                        },
                        exec: "checkoutCompletion",
                },
                "spike-api": {
                        executor: "ramping-vus",
                        startVUs: 0,
                        stages: [
                                { duration: "10s", target: 10 },
                                { duration: "40s", target: 30 },
                                { duration: "10s", target: 10 },
                        ],
                        gracefulRampDown: "10s",
                        exec: "spikeApi",
                },
        },
        thresholds: {
                [`checks{importance:${SUPER_IMPORTANT_CHECK}}`]: ["rate==1.0"],
                [`checks{importance:${HAS_SOME_LEEWAY}}`]: ["rate>=0.95"],
                [`checks{importance:${LESS_IMPORTANT}}`]: ["rate>=0.9"],
        },
};

export function spikeApi() {
        const randomProduct =
                PRODUCT_IDS[Math.floor(Math.random() * PRODUCT_IDS.length)];
        const res = http.get(
                `https://otel-demo.field-eng.grafana.net/api/recommendations?productIds=${randomProduct}`
        );

        check(
                res,
                {
                        "status code is 200": (r) => r.status === 200,
                },
                { importance: HAS_SOME_LEEWAY }
        );
}

export async function checkoutCompletion() {
        const context = await browser.newContext();
        const page = await context.newPage();

        await page.goto(`https://otel-demo.field-eng.grafana.net/`);
        await page.locator(`//*[text()="Go Shopping"]`).click();

        await Promise.all([
                page
                        .locator(`//*[text()="Starsense Explorer Refractor Telescope"]`)
                        .click(),
                page.waitForNavigation(),
        ]);

        // less important check
        await checkForRecommendedProducts(page, `Product page`);

        await Promise.all([
                page.locator(`//*[text()=" Add To Cart"]`).click(),
                page.waitForNavigation(),
        ]);

        // less important check
        await checkForRecommendedProducts(page, `Shipping form`);

        await Promise.all([
                page.locator(`//*[text()="Place Order"]`).click(),
                page.waitForNavigation(),
        ]);

        // Super important check
        await check(
                page.locator(`h1`),
                {
                        "Place order page was reached": async (lo) =>
                                (await lo.textContent()) === "Your order is complete!",
                },
                { important: SUPER_IMPORTANT_CHECK }
        );

        // less important check
        await checkForRecommendedProducts(page, `Order confirmation`);
        await page.close();
}

const TWO_SECONDS = 2000;

async function checkForRecommendedProducts(page, step) {
        try {
                await page
                        .locator(
                                `[data-cy="recommendation-list"] [data-cy="product-card"]:first-of-type`
                        )
                        .waitFor({ timeout: TWO_SECONDS });
        } catch (e) {
                await page.screenshot({ path: `./screenshots/${step}.png` });
        } finally {
                const cards = await page.$$(`[data-cy="product-card"]`);
                console.log(step, cards.length);

                check(
                        cards.length,
                        {
                                "4 recommended products are displayed": (length) =>
                                        length === 4,
                        },
                        {
                                importance: LESS_IMPORTANT,
                        }
                );
        }
}
```

上面的脚本里有两个 scenario，组成一个混合测试：`spike-api` 用 k6 的 `http` [协议](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)模拟流量尖峰；`user-checkout` 是模拟结账流程的浏览器测试。有三个 check 被打上 `importance` 标签，值各不相同，取决于我们对该 check 要求多高的成功率。

在 `options` 对象里，为每个键/值对都设了 threshold，用来决定测试通过还是失败。threshold 中没有使用 `abortOnFail` 选项，因为如果测试提前结束，就会丢失有价值的数据。如果开始出现失败，知道 API 侧的失败范围有多大、浏览器前端在发生什么，会很有用。

#### Synthetic Monitoring check

如果你运行的是 Synthetic Monitoring 浏览器 check，它永远是单个 scenario、单个 VU、单次迭代。Synthetic Monitoring 目前不支持在 options 声明中使用 `thresholds` 对象（不过很快会支持！），所以你必须用显式的 `fail()` [方法](https://grafana.com/docs/k6/latest/javascript-api/k6/fail/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)来通知探针该 check 已失败。

Synthetic Monitoring 浏览器 check 的行为与 k6 check 不同，因为它们主要依据你对「正常运行时间」的定义来评估测试是通过还是失败。对于非脚本化的 Synthetic Monitoring check，你在创建 check 的独立步骤里用一组断言定义正常运行时间；但因为浏览器 check 是以脚本形式写的，所以需要你显式标出哪些内容计入正常运行时间。

如果你拿上面那个 **recommended-product-spike-test.js** 脚本，把结账流程 scenario 抽出来，只需少量修改就能满足 Synthetic Monitoring 浏览器 check 的需求。通过在 check 上添加 `fail()` 方法，确认是否到达订单确认页，Synthetic Monitoring 探针就能理解什么构成正常运行时间的失败，并正确上报。

```javascript
if (
	!(await check(page.locator(`h1`), {
		"Place order page was reached": async (lo) =>
			(await lo.textContent()) === "Your order is complete!",
	}))
) {
	fail(`Order completion page was not reached`);
}
```

那些不那么重要的 check 可以留在脚本里而不加显式 fail，因为它们只是这套安排顺带得到的额外收益。我们甚至可以用 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)加一个自定义告警，以便知道推荐商品是否没有稳定渲染。

Synthetic Monitoring 浏览器 check 里的这种灵活性意味着你可以在一次执行中设置主要与次要断言，既省时又省钱！

## 额外建议：不要只考虑「happy path」

任何类型的测试中，一个臭名昭著的错误就是假定它们永远会成功。然而测试的真正价值在于：当不可避免的失败发生时，测试能多好地告诉我们它遇到的问题？

看看 **recommend-product-spike.js** 里的结账 scenario，里面调用了好几个 `page.locator().click()`。如果我们的应用报错、这些元素没有正确显示、selector 失败，会发生什么？

每一次迭代都会等待[默认的 30 秒](https://grafana.com/docs/k6/latest/javascript-api/k6-browser/locator/click/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text#clickoptions)后才超时并抛出失败。这对我们的测试可能是个问题，因为它会把一个 VU「阻塞」30 秒，才结束迭代并重新开始。问题的第一部分是：这个测试只跑一分钟，所以如果它很早就碰到问题，我们会损失大量潜在迭代以及它们本会产生的额外数据。

有两个办法解决这个问题：

1. 给每个 `page.locator().click()`（以及类似方法）各自设置合适的超时
2. 用 `page.setDefaultTimeout()` 在页面上设置默认超时值

两种方案各有优劣，由你决定哪种最适合自己。

第二个问题正是建议三中提到的：测试执行被中断，确认是否到达订单页的那个 check 从未被执行到，于是这个失败在测试指标里完全没有被上报。解决办法是给 `try / finally` 语句加一个 catch 块：

```javascript
try {
...
} catch (e) {
  console.error(e)
  await page.screenshot({
    path: `./screenshots/${__VU}_${__ITER}-failure.png`,
  })

  check(
    null,
    {
      "Place order page was reached": false,
    },
    { important: SUPER_IMPORTANT_CHECK }
  )
} finally {
  ...
}
```

*注：截图是个好习惯，能让你的调试过程更轻松。*

只要任何一次执行出现未处理异常，Synthetic Monitoring 都会上报一次正常运行时间失败。所以如果你确实加了这个 catch 块，记得重新抛出错误（用你自己的日志，如果你更喜欢这样而不是默认日志），或调用 k6 的 `fail()` 方法。

下图示意这五条建议分别针对测试生命周期的哪个阶段：

```
  ┌─ 编写阶段 ────────────────────────────────────────────┐
  │  建议 4  selector：唯一 / 稳定 / 传达意图             │
  │          data-testid  >  name/placeholder  >  id/class│
  │  建议 3  异步语义：用 jslib 版 check                  │
  │          SPA 下 waitForNavigation 永不 resolve        │
  └───────────────────────┬───────────────────────────────┘
                          ▼
  ┌─ 调试阶段 ────────────────────────────────────────────┐
  │  建议 1  本地 + shared-iterations（1 VU / 1 iter）    │
  │          K6_BROWSER_HEADLESS=false 肉眼看流程         │
  └───────────────────────┬───────────────────────────────┘
                          ▼
  ┌─ 稳定性阶段 ──────────────────────────────────────────┐
  │  建议 2  sleep / waitForTimeout 是反模式              │
  │          改用 waitForNavigation / locator 等待        │
  └───────────────────────┬───────────────────────────────┘
                          ▼
  ┌─ 判定阶段 ────────────────────────────────────────────┐
  │  建议 5  按 importance 分档设 threshold               │
  │          合成监控用显式 fail() 定义 uptime            │
  │  额外     catch 块补齐失败路径，避免漏报              │
  └───────────────────────────────────────────────────────┘
```

## 总结

k6 browser API 是帮助你监控网站性能与可靠性的通用工具。有了上面的建议，你可以在编写测试时保持紧凑的反馈循环，同时让测试保持可适配、无 bug。归根结底，这些最佳实践会让你更容易识别潜在性能问题，并优化终端用户体验。

> 💡 **译注**：建议 1 里那个「空 h1」的 bug 值得单独记住，因为它揭示了浏览器测试与 HTTP 测试的本质差异：HTTP 测试看到的是响应完成后的稳定状态，而浏览器测试是在一个持续变形的 DOM 上采样。`#pageContent h1` 这个 selector 并没有写错，它只是「在正确的时机之前」就匹配到了一个空节点——`locator` 默认的等待语义是「元素存在即可交互」，而不是「内容已填充」。这也是建议 4 强调 `data-testid` 的深层原因：它把「我要等的是这个具体元素」这个意图固化成契约，而按结构或按 class 定位则把「什么时候算渲染完成」交给了巧合。另外建议 3 提到 SPA 下 `waitForNavigation` 永不 resolve，这是各类浏览器自动化脚本最常见的一类静默失败。

*Grafana Cloud 是上手浏览器测试最简单的方式。用* *[Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)**，你可以轻松把前端与后端测试合并到一次基于云的测试中。* *[Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=5-tips-to-write-better-browser-tests-for-performance-testing-and-synthetic-monitoring&plcmt=in-text)* *可对生产环境中的关键用户旅程做持续监控。我们提供慷慨的永久免费层和面向各种用例的套餐。立即免费注册（**[Grafana Cloud k6](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app&redirectPath=synthetic-monitoring)* *或* *[Grafana Cloud Synthetic Monitoring](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)**）！*
