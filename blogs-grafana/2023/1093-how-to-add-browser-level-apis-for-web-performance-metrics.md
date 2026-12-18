# 如何为 Web 性能指标引入浏览器层 API

> 原文标题：How to add browser-level APIs for web performance metrics
> 原文链接：https://grafana.com/blog/how-to-add-browser-level-apis-for-web-performance-metrics/
> 发布日期：2023-01-09

---

## 核心要点

- k6 browser 是 k6 的**实验性模块**，把浏览器级别 API 引入 k6，让协议层与浏览器层测试能写在同一份脚本里；从 **k6 0.43.0** 起已内置，无需单独编译 `xk6-browser` 二进制。
- 协议层测试打的是 API 端点，浏览器层测试打的是用户真实看到的页面，两者缺一补半；只做其中一种都会得到失真的性能结论。
- 推荐做法是**混合测试**：用协议层撑起绝大部分流量，同时开 1–2 个浏览器层 VU 观察前端——因为每个浏览器 VU 的资源开销远高于协议 VU。
- 浏览器测试跑完会额外输出 `browser_web_vital_*` 系列指标（LCP、FCP、INP、TTFB、CLS、FID）以及 `browser_http_req_*`，这是协议层测试看不到的。
- API 目标是尽量贴近 Playwright，但当前 k6 仍是同步模型；`page.goto()`、`page.waitForNavigation()`、`Locator.click()` 已返回 Promise，仍在往全异步迁移。

## 导读

这篇是 k6 browser 的入门与定位说明，核心要回答的是「已经有 k6 打 HTTP 了，为什么还要开浏览器」。答案有两个：一是用户交互发生的地方在浏览器，FCP / LCP / INP 这类 Web Vitals 只能从页面侧拿到；二是纯前端测试成本太高，浏览器 VU 比协议 VU 重得多。文章给出的解法是混合：一份脚本里用 `scenarios` 同时声明浏览器场景和协议场景，前者 1 个 VU 长跑观察，后者几十个 VU 压后端。文中两段完整脚本和对应的输出都能直接照抄运行，是本篇最实用的部分。

---

本文介绍如何上手 [k6 browser](https://github.com/grafana/xk6-browser)——这是 [k6 的实验性模块](https://grafana.com/docs/k6/latest/javascript-api/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text#k6experimental)，它加入了浏览器级别的 API，让你在 Grafana k6 测试中与浏览器交互并采集 Web 性能指标。

你可以看下面的补充视频，深入了解用 Grafana k6 做浏览器测试；也可以继续往下读，弄清 k6 browser 是什么、如何编写并运行第一个测试，以及看看 k6 browser API。

## 超越协议层的测试

多年来，Grafana k6 已经作为「开发者体验最好的开源性能测试工具」为人所知。我们的大部分精力都放在提供一个[负载测试](https://grafana.com/load-testing/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)工具，帮助你测试服务器或后端系统。我们的[完整负载测试指南](https://grafana.com/blog/2024/01/30/load-testing-websites/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)——其中梳理了不同的[负载测试类型](https://grafana.com/load-testing/types-of-load-testing/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)——建议始终把用户放在心上，而只做后端性能测试，只覆盖了你性能测试工作中的一半。

假设你要测试网站的用户体验，并确认某个具体用户旅程上不存在性能问题。这种情况下，**你需要把一部分性能测试工作从浏览器视角来做，并考虑对用户流程做更贴近真实的端到端测试。**

大多数[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)专注于测试 API 端点，但用户平时交互的对象并不是 API 端点。用户交互的对象是浏览器，所以测试浏览器性能同样重要，这样才能端到端地理解用户与你的 Web 应用交互时到底发生了什么。

前端与后端性能测试如果各自孤立地做，都各有优劣，我们在下面的视频里做了更详细的讨论。

如果你想开始扩展性能测试的用例、把测试做到协议层之外，**k6 browser 模块**就是为此而来。

## k6 browser 模块是什么？

k6 browser 模块把浏览器自动化和端到端 Web 测试带进 k6，同时保留 k6 的核心特性。它让你在性能测试期间获得前端应用的洞察。

现在你可以用 k6，在单份统一的脚本里混用浏览器层与协议层的测试。这样就能用协议层测试模拟大部分流量，同时在浏览器层运行一两个虚拟用户，模拟用户与网站的交互——也就是用混合的方式做性能测试。

这个浏览器模块提供了一种独特的方案：你不需要用不同工具分别测试前端和后端系统。它还提供了简化的体验和聚合的性能指标视图。

下图是混合测试的流量分配：

![同一份 k6 脚本里的两个 scenario：协议层用几十个 VU 撑起负载，浏览器层只留 1–2 个 VU 驱动 Chromium 观察前端。](/images/posts/grafana/1093-how-to-add-browser-level-apis-for-web-performance-metrics/01-hybrid-vu-mix.svg)

## 编写测试

我们来模拟一个用户访问[测试应用](https://test.k6.io/)并登录的过程。你也可以从 [k6 browser 模块文档](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)里复制一份示例脚本直接开始。

```
import { browser } from 'k6/experimental/browser';
import { check } from 'k6'

export const options = {
  scenarios: {
    ui: {
      executor: 'shared-iterations',
      options: {
        browser: {
          type: 'chromium',
        },
      },
    },
  }
}

export default async function () {
  const page = browser.newPage();

  try {
    await page.goto('https://test.k6.io/my_messages.php');

    page.locator('input[name="login"]').type('admin');
    page.locator('input[name="password"]').type('123');

    const submitButton = page.locator('input[type="submit"]');

    await Promise.all([
      page.waitForNavigation(),
      submitButton.click(),
    ]);

    check(page, {
      'header': page.locator('h2').textContent() == 'Welcome, admin!',
    });
  } finally {
    page.close();
  }
}
```

上面这段代码里发生了不少事，尤其是引入了[异步操作](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text#asynchronous-operations)，我们拆开看：

1. 我们从 `k6/experimental/browser` 模块导入 `browser`。
2. 接着用 [options](https://grafana.com/docs/k6/latest/using-k6/k6-options/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text) 配置测试运行行为。我们还把浏览器场景选项的 type 设为 `chromium`，这是必须的。
3. 要在浏览器实例里新建页面，我们在[默认函数](https://grafana.com/docs/k6/latest/using-k6/test-lifecycle/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text#the-vu-stage)里调用 `browser.newPage()`——默认函数是 k6 已有的机制。
4. 我们用 `page.goto` 并传入测试应用的 URL 来访问页面。`page.goto` 是异步操作，所以需要等它完成，使用 `await` 关键字。
5. 操作完成后，我们用 [`page.locator`](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/locator/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text) 与我们想要的元素交互。例子里创建了两个 locator，一个对应登录名，一个对应登录密码。我们用 [`type`](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/locator/type/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text) 方法把用户名和密码输入字段。
6. 要点击登录按钮，我们用 `click` 方法，这也是一个异步操作。点击提交按钮会引发页面导航，我们需要等它加载完成，所以还需要 `page.waitForNavigation()`——它同样是异步操作，因为导航完成之前页面不会就绪。
7. 因为有两个异步操作，我们需要用 `Promise.all([])` 等这两个 promise 都 resolve 之后再继续，以避免任何竞态条件。
8. 接着我们用 k6 的 [check](https://grafana.com/docs/k6/latest/javascript-api/k6/check/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text) 功能来断言某个元素的文本内容。
9. 最后，我们关闭页面和浏览器。

> 💡 **译注**：第 7 步是这段脚本唯一容易写错的地方，值得解释为什么。`submitButton.click()` 触发了表单提交，页面随之开始导航；如果不先开始等待导航就开始等 click 的 promise，浏览器可能在 `waitForNavigation()` 注册监听之前就已经完成跳转，于是它会一直等到超时。`Promise.all([...])` 的关键不在「并行」，而在于**同时启动这两个异步操作**——`page.waitForNavigation()` 必须在新页面加载之前就被调用。这也是 Playwright 里同样的写法，属于这类 API 的通用坑。

## 运行测试

运行测试，用下面这条命令即可。

```
# K6_BROWSER_HEADLESS needs to be set to false
# if you want to see the browser launching
K6_BROWSER_HEADLESS=false k6 run script.js
```

如果运行命令时遇到问题，请看我们的[运行测试文档](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text#run-a-test)。

浏览器启动之后，你可以更直观地看到用户实际看到的内容，从而发现盲点、抓住那些在协议层检测不到的浏览器相关问题。

### 浏览器指标

测试结束后，k6 的汇总输出里会额外跟踪[浏览器指标](https://grafana.com/docs/k6/latest/using-k6-browser/metrics/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)。由浏览器测试触发的 HTTP 请求也会被报告。

```
  browser_data_received.......: 5.8 kB  2.6 kB/s
  browser_data_sent...........: 2.6 kB  1.2 kB/s
  browser_http_req_duration...: avg=121.97ms min=587µs    med=99.56ms  max=313.01ms p(90)=227.7ms  p(95)=270.35ms
  browser_http_req_failed.....: 0.00%   ✓ 0        ✗ 5
  browser_web_vital_cls.......: avg=0        min=0        med=0        max=0        p(90)=0        p(95)=0
  browser_web_vital_fcp.......: avg=309.94ms min=225.5ms  med=309.94ms max=394.39ms p(90)=377.5ms  p(95)=385.95ms
  browser_web_vital_fid.......: avg=200µs    min=200µs    med=200µs    max=200µs    p(90)=200µs    p(95)=200µs
  browser_web_vital_inp.......: avg=208ms    min=208ms    med=208ms    max=208ms    p(90)=208ms    p(95)=208ms
  browser_web_vital_lcp.......: avg=225.5ms  min=225.5ms  med=225.5ms  max=225.5ms  p(90)=225.5ms  p(95)=225.5ms
  browser_web_vital_ttfb......: avg=255.29ms min=198.09ms med=255.29ms max=312.5ms  p(90)=301.05ms p(95)=306.77ms
  checks......................: 100.00% ✓ 1        ✗ 0
  data_received...............: 0 B     0 B/s
  data_sent...................: 0 B     0 B/s
  iteration_duration..........: avg=1.43s    min=1.43s    med=1.43s    max=1.43s    p(90)=1.43s    p(95)=1.43s
  iterations..................: 1       0.449078/s
  vus.........................: 1       min=1      max=1
  vus_max.....................: 1       min=1      max=1
```

## k6 browser API

[k6 browser API](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)的目标是与 NodeJS 的 [Playwright API](https://playwright.dev/docs/api/class-playwright) 大致兼容，这样 k6 用户不必再学一套全新的 API。

目前 k6 的 API 是同步的。然而，许多浏览器操作本身是异步的，为了更贴近 Playwright API，我们正在把大部分浏览器方法迁移为异步。这意味着：k6 browser 虽然已经可以使用，但要提醒你，我们的 API 仍在经历一些变化。

目前，`page.goto()`、`page.waitForNavigation()` 和 `Locator.click()` 等少数方法会返回 [JavaScript promise](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises)。我们的目标是让所有异步操作都支持 async / await 语法，以获得更好的简洁性。

关于 k6 browser API 的更多用法示例，请看 [k6 browser 示例](https://github.com/grafana/xk6-browser/tree/main/examples)。

## 混合式性能测试

如果你只考虑 Web 性能，那么当应用流量增长时，这可能让你对整体应用性能产生虚假的信心。

我们仍然强烈建议同时测试后端系统，通过协议层获得应用性能的完整图景。

不过，通过协议层测试也有一些问题：

- 它跳过了浏览器，因此离用户体验比较远。
- 随着应用增长，脚本写起来可能很长，维护也困难。
- 浏览器性能指标被忽略。

另一方面，如果你通过启动大量浏览器来做负载测试，那需要显著更多的负载生成资源，成本会变得相当高。

为了弥补两种方式各自的短板，推荐的做法是采用[混合式性能测试](https://grafana.com/blog/2024/01/30/load-testing-websites/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)——即通过协议层与浏览器层同时测试后端和前端系统。在混合方式下，你用协议层撑起绝大部分负载，同时保留一两个浏览器层虚拟用户，这样也能看到前端在发生什么。

k6 browser 模块的好处，正是能为你提供这种混合式性能测试。虽然用多个工具也能做到，但用这个模块的好处在于它构建在 k6 之上——也就是说，你可以在同一份脚本里同时有协议层测试和浏览器层测试。

我们来看一个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)里，这会写成什么代码。

### 编写混合测试

我们推荐的一个常见场景，是把少量浏览器层测试与较大规模的协议层测试混在一起。要让浏览器层测试和协议层测试并发运行，可以使用 [scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)。

```
import { browser } from 'k6/experimental/browser';
import { check } from 'k6';
import http from 'k6/http';

export const options = {
  scenarios: {
    browser: {
      executor: 'constant-vus',
      exec: 'browserTest',
      vus: 1,
      duration: '10s',
      options: {
        browser: {
          type: 'chromium',
        }
      }
    },
    news: {
      executor: 'constant-vus',
      exec: 'news',
      vus: 20,
      duration: '1m',
    },
  },
};

export async function browserTest() {
  const page = browser.newPage();

  try {
    await page.goto('https://test.k6.io/browser.php');

    page.locator('#checkbox1').check();

    check(page, {
      'checkbox is checked': page.locator('#checkbox-info-display').textContent() === 'Thanks for checking the box',
    });
  } finally {
    page.close();
  }
}

export function news() {
  const res = http.get('https://test.k6.io/news.php');

  check(res, {
    'status is 200': (r) => r.status === 200,
  });
}
```

我们把上面这段代码拆开看：

1. 我们用 [options](https://grafana.com/docs/k6/latest/using-k6/k6-options/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text) 配置测试运行行为。在这个脚本里，我们声明了两个 scenario 来配置具体的工作负载：一个叫 `browser` 的浏览器层测试，一个叫 `news` 的协议层测试。
2. `browser` 和 `news` 两个 scenario 都用了 [constant-vu executor](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/constant-vus/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)，它以固定数量的虚拟用户在指定时间内尽可能多地执行迭代。
3. 接着声明了两个 JavaScript 函数 `browserTest()` 和 `news()`。这两个函数包含虚拟用户要执行的代码。`browserTest()` 函数代表浏览器层测试，它只是访问一个测试 URL、勾选一个复选框，然后验证复选框是否被成功勾上；而 `news()` 函数代表协议层测试，它向另一个 URL 发送 GET 请求并检查状态码是否返回 200。
4. 因为我们用了 scenarios，这两个函数彼此独立，因此并行运行。

### 运行测试

用和上面相同的 `k6 run` 命令，你应该会看到类似下面的测试输出：

```
✓ status is 200
✓ checkbox is checked

browser_data_received..........: 49 kB   818 B/s
browser_data_sent..............: 4.2 kB  69 B/s
browser_http_req_duration......: avg=184.57ms min=82.74ms  med=180.91ms max=309.42ms p(90)=294ms    p(95)=302.21ms
browser_http_req_failed........: 50.00%  ✓ 6          ✗ 6
browser_web_vital_cls..........: avg=0.000029 min=0        med=0        max=0.000177 p(90)=0.000088 p(95)=0.000133
browser_web_vital_fcp..........: avg=404.64ms min=362.19ms med=397.84ms max=476.8ms  p(90)=450.4ms  p(95)=463.6ms
browser_web_vital_fid..........: avg=266.66µs min=200µs    med=299.99µs max=300µs    p(90)=300µs    p(95)=300µs
browser_web_vital_inp..........: avg=16ms     min=16ms     med=16ms     max=16ms     p(90)=16ms     p(95)=16ms
browser_web_vital_lcp..........: avg=404.64ms min=362.19ms med=397.84ms max=476.8ms  p(90)=450.4ms  p(95)=463.6ms
browser_web_vital_ttfb.........: avg=279.33ms min=260.9ms  med=271.44ms max=309.09ms p(90)=302.6ms  p(95)=305.85ms
checks.........................: 100.00% ✓ 12653      ✗ 0
data_received..................: 20 MB   334 kB/s
data_sent......................: 1.4 MB  23 kB/s
http_req_blocked...............: avg=2.09ms   min=0s       med=2µs      max=287.89ms p(90)=3µs      p(95)=3µs
http_req_connecting............: avg=1.01ms   min=0s       med=0s       max=197.66ms p(90)=0s       p(95)=0s
http_req_duration..............: avg=92.76ms  min=81.05ms  med=93.14ms  max=425.17ms p(90)=102.79ms p(95)=104.21ms
  { expected_response:true }...: avg=92.76ms  min=81.05ms  med=93.14ms  max=425.17ms p(90)=102.79ms p(95)=104.21ms
http_req_failed................: 0.00%   ✓ 0          ✗ 12647
http_req_receiving.............: avg=62.6µs   min=13µs     med=35µs     max=8.1ms    p(90)=58µs     p(95)=83µs
http_req_sending...............: avg=10.72µs  min=4µs      med=10µs     max=598µs    p(90)=13µs     p(95)=16µs
http_req_tls_handshaking.......: avg=1.05ms   min=0s       med=0s       max=119.52ms p(90)=0s       p(95)=0s
http_req_waiting...............: avg=92.68ms  min=81.01ms  med=93.08ms  max=425.13ms p(90)=102.71ms p(95)=104.11ms
http_reqs......................: 12647   210.435473/s
iteration_duration.............: avg=95.5ms   min=81.14ms  med=93.26ms  max=1.31s    p(90)=103.03ms p(95)=105.15ms
iterations.....................: 12653   210.535308/s
vus............................: 20      min=20       max=21
vus_max........................: 21      min=21       max=21

running (1m00.1s), 00/21 VUs, 12653 complete and 0 interrupted iterations
browser ✓ [======================================] 1 VUs   10s
news    ✓ [======================================] 20 VUs  1m0s
```

因为都在同一份脚本里，这让团队之间更容易协作，也提供了浏览器层与协议层性能指标的统一视图。

## 参与 k6

k6 browser 最初是一个[扩展](https://grafana.com/docs/k6/latest/extensions/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)，而从 [k6 0.43.0 版本](https://github.com/grafana/k6/releases/tag/v0.43.0)开始，它已作为实验性模块打包进 k6，无需单独二进制或编译步骤即可使用！我们还计划把 k6 browser 集成进 k6 cloud，作为私有 beta 的一部分。我们认为浏览器自动化是 Web 应用测试的重要组成部分，对 k6 browser 也有很大的目标。我们的[路线图](https://github.com/grafana/xk6-browser/blob/main/ROADMAP.md)详细列出了关键状态更新以及短期、中期和长期目标。

话虽如此，我们需要你的帮助！k6 browser 还比较新，我们需要社区帮忙试用这个工具并给出反馈。

看看我们的 [GitHub 项目](https://github.com/grafana/xk6-browser)，读读我们的[文档](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)，然后动手玩玩这个工具。如果发现问题，请在 GitHub 项目上提出，或者到我们的[社区论坛](https://community.grafana.com/c/grafana-k6/k6-browser/79?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)寻求额外支持。

## 更多 k6 browser 资源

- [视频：用 k6 做浏览器测试](https://www.youtube.com/watch?v=N7VJ9X5yAKo)
- [k6 的网站负载测试指南](https://grafana.com/blog/2024/01/30/load-testing-websites/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)
- [视频：前端 vs. 后端性能测试](https://www.youtube.com/watch?v=xVACRP5qIJI)
- [k6 browser 文档](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/?pg=how-to-add-browser-level-apis-for-web-performance-metrics&plcmt=in-text)

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手性能测试最省事的方式。我们提供慷慨的永久免费额度，也有适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

- **定位**：k6 browser 是给 k6 补上「浏览器视角」的实验性模块，0.43.0 起内置。它不是替代协议层测试的工具，而是与之并行的另一半。
- **成本是选型的决定因素**：一个浏览器 VU 要起真实 Chromium，开销远高于一个 HTTP VU。所以推荐 1–2 个浏览器 VU 观察前端 + 几十个协议 VU 压后端，而不是用浏览器 VU 去压满负载。
- **能拿到的独有数据**：`browser_web_vital_*`（LCP、FCP、INP、TTFB、CLS、FID）与 `browser_http_req_*`，这些指标在协议层测试里根本不存在，也正是前端性能问题的直接证据。
- **脚本层面的坑**：`page.waitForNavigation()` 必须与触发导航的 `click()` 放在同一个 `Promise.all` 里同时启动，否则可能错过导航事件并超时。
- **API 稳定性提醒**：当前多数浏览器方法仍是同步的，只有 `page.goto()`、`page.waitForNavigation()`、`Locator.click()` 等少数返回 Promise；官方明确说 API 仍在变动，上生产前要锁定 k6 版本。
