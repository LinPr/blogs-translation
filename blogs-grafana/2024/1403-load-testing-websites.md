# 如何对网站做负载测试：全面指南

> 原文标题：How to load test a website: A comprehensive guide
> 原文链接：https://grafana.com/blog/load-testing-websites/
> 发布日期：2024-01-31

---


## 核心要点

- 不过 k6 现在有一个名为 k6 browser的实验性模块，允许在协议级脚本之外同时创建基于浏览器的测试脚本
- 用 k6 browser 做浏览器测试
- 所有负载测试都试图模拟真实用户流量，以预防故障、提升可靠性，并让你有底气发布新代码
- 减少了所需负载生成器数量，因为协议级测试用更少机器就能产生同等负载
- 在结束时提供单一来源的聚合输出

## 导读

这篇[负载测试](https://grafana.com/load-testing/?pg=load-testing-websites&plcmt=in-text)指南讲解对网站做负载测试的一些关键概念，包括：（全文分 8 个小节展开。）

---

- 后端性能测试与前端性能测试的区别
- 何时选择基于协议的、基于浏览器的或混合的脚本
- 对网站做负载测试的推荐最佳实践

所有负载测试都试图模拟真实用户流量，以预防故障、提升可靠性，并让你有底气发布新代码。但你做负载测试的方法必须适配你要测的应用类型。

在本指南中，你会学到测试网站的策略，包括针对复杂场景脚本编写与测试执行的具体建议。

## 负载测试的切入角度

着手负载测试时，先考虑以下几个视角：

- 后端性能 vs. 前端性能
- 基于协议、基于浏览器还是混合负载测试
- 组件测试 vs. 端到端测试

## 后端性能 vs. 前端性能

性能对网站的用户体验有显著影响。

例如，当用户想查看某些信息或与之交互时，他们期望网站快速响应。

为了衡量性能，测试人员常常看响应时间，而响应时间受两个主要因素影响：

- 前端性能
- 后端性能

### 前端性能

前端性能测试在界面层面验证应用性能，衡量那些考虑页面元素如何、何时出现在屏幕上的往返指标。它关注应用的最终用户体验，通常涉及浏览器。

浏览器上网页元素渲染随时间变化的快照

前端性能测试擅长在微观层面识别问题，但不会暴露系统底层架构中的问题。

由于它主要衡量单个用户对系统的体验，前端性能测试在小规模上通常更容易运行。前端性能测试有一些与后端性能测试不同的指标。前端性能测试关注：

- 应用页面是否经过优化，能在用户屏幕上快速渲染。
- 用户与应用 UI 元素交互需要多久。

做这类性能测试时的一些顾虑是：它依赖于完全集成的环境，且扩展成本高。只有在应用代码与基础设施已与用户界面集成之后，你才能测前端性能。而自动化前端测试的工具本身就更加资源密集，因此大规模运行时成本高，不适合高负载测试。

### 后端性能

后端性能测试针对底层的应用服务器，看它们在生产般条件下的行为。对网站而言，前端性能涉及页面中所含资源如何被渲染，而后端性能则聚焦这些资源如何被应用服务器处理、如何送达用户、如何被浏览器下载。

后端组件

后端测试的范围比前端性能测试更广。API 测试可以被用于针对特定组件或集成后的组件，这意味着应用团队有更大灵活性，也更有机会更早发现性能问题。后端测试比前端性能测试资源密集度更低，因此更适合制造高负载。

### 前端 vs. 后端性能：该测哪个？

视情况而定！理想情况下，两个都测。

前端测试工具在客户端执行，范围有限：它们不能提供足够的后端组件信息，让你在用户界面之外做细调。

这个局限会导致：当打到应用的流量增加时，你对整体应用性能产生虚假的信心。响应时间中的前端部分基本保持不变，而后端部分会随并发用户数呈指数上升：

后端性能往往对整体用户体验有显著贡献

*只*测前端性能会忽略应用的一大块 —— 而这部分在高负载下更容易出现失败与性能瓶颈。

另一方面，*只*测后端性能会忽略用户体验的「第一英里」与广度。后端测试在协议层面进行消息收发，而不是像真实用户那样与页面元素交互。它验证的是应用的地基，而非用户最终看到的最高层。

同时测前端与后端性能，能为你的应用带来最佳的整体性能与用户体验。忽略任何一边，都会让你暴露在显著降低用户满意度的性能瓶颈之下。

不过，如果你的测试范围较小，可以选择先聚焦前端或后端，目标最终是构建一套覆盖两者的测试套件。

## 组件测试 vs. 端到端测试

测试 web 应用时，你可能好奇如何组织测试脚本。考虑以下两种方法：

### 组件测试

对 web 应用做负载测试的一种方式是测它的组件。也许你因为之前的生产问题知道某个特定功能有问题，也许你想针对业务关键的组件以降低风险敞口。

在这些情况下，你写的测试可能：

- 基于协议
- 只调用那些相关的 API endpoint
- 有更短甚至没有 sleep/思考时间
- 聚焦于最终对该组件或服务做压力测试，或找出其断裂点

这样测试更灵活。用协议测试，你可以指定想打的 endpoint 或服务器，从而收窄测试目标。你可以测特定功能而跳过那些在标准用户流程中按时间顺序会先发生的功能。你可以更精细地控制产生的流量类型。如果你要复现某种特定的请求配比，可以把这些请求脚本化并以可重复的方式重现。

做负载的组件测试并不总要求脚本表现得像终端用户。事实上，可能需要人为放大流量以更快复现问题，或压低流量以减少日志中的噪音。按这类测试的性质，脚本不包含你在生产环境中会看到的完整请求流程，因此真实性不是优先项。

### 端到端测试

你也可以对 web 应用做端到端测试。端到端测试试图复现真实用户行为，并追踪其在整个栈上的影响。做端到端测试时，你可能：

- 做协议级、浏览器级或混合负载测试
- 复现典型用户流程中的动作
- 既考虑整个工作流的性能，也考虑每个组件处理一个请求用了多久
- 写出像用户那样访问应用的脚本，例如先浏览首页，再找到通往网站其他部分的路径

这类负载测试范围比组件测试更广，但深度更浅。用端到端测试，你能更好地了解应用整体的完整用户体验。但它的排障也可能更复杂，因为你要监控更多组件，发现问题后要查的地方也更多。

端到端测试基于真实用户行为，因此端到端测试脚本的真实性往往也很重要。

## 基于协议、基于浏览器还是混合负载测试

测前端、后端还是两者都测，这个决定也会影响你应开展的负载测试类型与应编写的脚本类型。

### 基于协议的负载测试

基于协议的负载测试通过模拟用户动作背后的请求，来验证应用的后端性能。对网站而言，这通常涉及绕过应用用户界面、直接发往服务器或应用组件的 HTTP 请求。

例如，基于协议的负载测试脚本可能从应用服务器请求网页上的所有资源，但这些资源只是被下载而已。纯协议脚本报告的响应时间不包含前端指标，例如图片在浏览器上渲染所需时间。负载是通过模拟大量发往应用服务器的请求产生的。

虽然基于协议的负载测试看起来更适合组件测试，你也可以用协议级脚本做端到端网站测试。

#### 基于协议的示例测试脚本

下面是一个 k6 中基于协议的负载测试脚本示例，它获取首页以及嵌入页面的资源。


```
import http from 'k6/http';
import { sleep, check } from 'k6';

export function Homepage() {
  const params = {
    'sec-ch-ua': '"Chromium";v="94", "Google Chrome";v="94", ";Not A Brand";v="99"',
    'accept-encoding': 'gzip, deflate, br',
    'accept-language': 'en-GB,en;q=0.9',
  };

  // 01. Go to the homepage
  let responses = http.batch([
    ['GET', 'https://mywebsite.com/', params],
    ['GET', 'https://mywebsite.com/style.min.css', params],
    ['GET', 'https://website.com/header.png', params],
    ['GET', 'https://website.com/polyfill.min.js', params],
  ]);
  check(responses, {
    'Homepage loaded': (r) => JSON.stringify(r).includes('Welcome to my site'),
  });

  sleep(4);

  // 02. View products
  responses = http.batch([
    ['GET', 'https://mywebsite.com/products', params],
    ['GET', 'https://mywebsite.com/style.css', params],
    ['GET', 'https://website.com/product1.jpg', params],
    ['GET', 'https://website.com/product2.jpg', params],
    ['GET', 'https://website.com/displaylist.js', params],
  ]);
  check(responses, {
    'Products loaded': (r) => JSON.stringify(r).includes('Add to Cart'),
  });

  sleep(1);
}
```

[录制浏览器流量](https://grafana.com/docs/k6/latest/using-k6/test-authoring/create-tests-from-recordings/using-the-browser-recorder?pg=load-testing-websites&plcmt=in-text)有助于你做原型，以便在协议层面测试网站。

### 基于浏览器的负载测试

基于浏览器的负载测试通过模拟真实用户使用浏览器访问你的网站，来验证应用的前端性能。

例如，基于浏览器的脚本可能包含导航到某页、点击按钮、在表单上输入文本的指令。这些用户动作随后会在协议层触发底层请求，但在基于浏览器的测试中只有用户动作被脚本化。

与基于协议的负载测试不同，基于浏览器的负载测试脚本通过启动多个浏览器实例、像真实用户那样与应用交互来产生负载。对大量应用逻辑由客户端脚本执行的单页应用来说，浏览器级测试也可能是唯一选择。

浏览器级脚本编写通常需要使用与协议级测试不同的工具。不过 k6 现在有一个名为 [k6 browser](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=load-testing-websites&plcmt=in-text)的实验性模块，允许在协议级脚本之外同时创建基于浏览器的测试脚本。

#### 基于浏览器的示例测试脚本

下面是一个在 k6 中使用 browser 模块、对 dummy 网站做基于浏览器的负载测试脚本示例。它不发 HTTP 请求，而是访问首页，然后寻找并点击前往产品页的链接。


```
import { browser } from 'k6/experimental/browser';
import { sleep } from 'k6';

export default async function () {
  const page = browser.newPage();

  // 01. Go to the homepage
  try {
    await page.goto('https://mywebsite.com');

    page.waitForSelector('p[class="woocommerce-result-count"]"]');
    page.screenshot({ path: 'screenshots/01_homepage.png' });

    sleep(4);

    // 02. View products
    const element = page.locator(
      'a[class="woocommerce-LoopProduct-link woocommerce-loop-product__link"]'
    );
    await element.click();
    page.waitForSelector('button[name="add-to-cart"]');
    page.screenshot({ path: 'screenshots/02_view-product.png' });

    sleep(1);
  } finally {
    page.close();
  }
}
```

#### 编写浏览器级脚本的技巧

以下四步可以帮你上手浏览器级测试脚本。

**1. 脚本化用户动作，而不是请求。** 确定用户为完成某项任务可能做什么，并在浏览器层面脚本化与元素的交互。例如，脚本化用户点击哪些按钮。

**2. 识别唯一的选择器。** 一旦确定用户与哪些页面元素交互，就用浏览器的 DevTools 元素检查器找到一个唯一、静态且简单的方式来标识每个元素。脚本需要选择器来找到正确的元素进行交互。

**3. 用元素验证响应。** 每个动作之后，用 [locators](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/locator?pg=load-testing-websites&plcmt=in-text)在页面上查找你预期能找到的元素。这个验证有助于确保脚本到达了预期页面。

**4. 调试时为每个动作截图。** 基于浏览器测试的优势之一就是能截图。脚本模拟的每次用户交互之后，用 [page.screenshot](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/browser/page?pg=load-testing-websites&plcmt=in-text)保存脚本所遇界面的视觉图像，供后续排障使用。

### 混合负载测试

混合负载测试是基于协议与基于浏览器两种负载测试的结合。虽然你可以用两个工具或两个脚本来执行不同的[负载测试类型](https://grafana.com/load-testing/types-of-load-testing/?pg=load-testing-websites&plcmt=in-text)（一个基于协议、一个基于浏览器），但理想情况是由同一个脚本、同一个[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=load-testing-websites&plcmt=in-text)执行两类测试。跨工具聚合结果，往好了说很难，往坏了说结果不一致。

前端与后端性能测试的混合

混合负载测试的一条最佳实践是：用协议级测试产生大部分负载，然后运行少量浏览器级测试脚本。这种做法：

- 减少了所需负载生成器数量，因为协议级测试用更少机器就能产生同等负载。
- 在同一次测试执行中同时衡量后端与前端性能。
- 在结束时提供单一来源的聚合输出。
- 降低了脚本创建与维护的复杂度。

下图把三种脚本形态的覆盖面差异画出来：

```
  ┌──────────────────────────────────────────────────────────────┐
  │  用户真实体验                                                  │
  │  导航 / 点击 / 输入 / 渲染 / 首屏 …                            │
  └───────────┬───────────────────────────┬──────────────────────┘
              │                           │
     ┌────────▼─────────┐        ┌────────▼─────────┐
     │  浏览器级脚本      │        │  协议级脚本       │
     │  启动真实浏览器    │        │  只发 HTTP 请求   │
     │  覆盖渲染与交互    │        │  绕过 UI          │
     │  资源开销大        │        │  单机可压很高     │
     └────────┬─────────┘        └────────┬─────────┘
              │                           │
              └─────────────┬─────────────┘
                            ▼
              ┌───────────────────────────────┐
              │  混合：少量浏览器 VU 打头        │
              │       + 大量协议 VU 打主体       │
              │  一次执行、一份聚合结果          │
              └───────────────────────────────┘
```

混合的关键不是「两样都写」，而是把两者放进同一个脚本、同一次执行里，避免事后拼装两份结果。

## 网站的负载测试脚本：需要考量的点

为网站编写测试脚本时，考虑以下建议。

### 考虑影响脚本真实性的因素

**录制你的用户旅程。** 用浏览器录制器可以捕获网页上所有嵌入资源，从而便利初始测试脚本的创建。想进一步了解如何从用户会话自动生成负载测试，请看[会话录制指南](https://grafana.com/docs/k6/latest/using-k6/test-authoring/create-tests-from-recordings/?pg=load-testing-websites&plcmt=in-text)。

**做数据关联。** 录制往往不会考虑每次请求时重新生成的动态值。过一遍录下来的请求，判断你是否需要[从之前的响应中提取值](https://grafana.com/docs/k6/latest/examples/correlation-and-dynamic-data?pg=load-testing-websites&plcmt=in-text)，并在后续请求中使用参数。这个做法确保你的 VU 行为更像真实用户。

**包含或排除静态资源。** 确定你应包含还是排除页面上的静态资源，例如图片、JavaScript 等。如果你想衡量整体用户体验，考虑包含它们。如果你使用的是处于单独服务级别协议（SLA）之下的内容分发网络（CDN），考虑排除它们。

**排除第三方请求。** 不要对你并不拥有的服务器做负载测试。许多应用会为认证、社交分享与营销分析调用第三方提供商。除非你获准把这些请求纳入测试，否则请禁用它们。

**使用并发请求。** 要模仿现代浏览器并行下载某些请求的方式，使用 [batching](https://grafana.com/docs/k6/latest/javascript-api/k6-http/batch?pg=load-testing-websites&plcmt=in-text)。

**确定缓存与 cookie 行为。** k6 在迭代之间会自动重置 cookie，但如果保持 cookie 更真实，你也可以[改变这一行为](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=load-testing-websites&plcmt=in-text#no-cookies-reset)。

**使用动态思考时间与 pacing。** 考虑加入变化的[延迟](https://grafana.com/docs/k6/latest/javascript-api/k6/sleep?pg=load-testing-websites&plcmt=in-text)，免得脚本被人为地用完全均匀的延迟错开。

**使用测试数据。** 真实用户通常不会反复搜索或提交同样的数据。考虑加入[测试数据文件](https://grafana.com/docs/k6/latest/examples/data-parameterization?pg=load-testing-websites&plcmt=in-text)让脚本遍历。

**按生产环境建模测试参数与负载曲线。** 在 k6 中，你可以用[测试 options](https://grafana.com/docs/k6/latest/using-k6/k6-options/how-to?pg=load-testing-websites&plcmt=in-text)确定负载测试脚本的确切形状与曲线。为任务选择合适的 [executors](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors?pg=load-testing-websites&plcmt=in-text)。

### 创建可复用的框架

**使用 tags 与 groups。** 通过[打 tag 与分组](https://grafana.com/docs/k6/laetst/using-k6/tags-and-groups?pg=load-testing-websites&plcmt=in-text)组织请求，有助于合并同类指标，也让别人更容易理解你的测试脚本。

**使用 scenarios。** 组合协议级与浏览器级测试时，用 [scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios?pg=load-testing-websites&plcmt=in-text)独立控制它们的测试参数与 [executors](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors?pg=load-testing-websites&plcmt=in-text)。

**模块化脚本。** 用[模块](https://grafana.com/docs/k6/latest/using-k6/modules?pg=load-testing-websites&plcmt=in-text)把协议级测试与浏览器级测试的函数分开并组织好，再用一个 test runner 脚本执行它们。这种做法意味着不同脚本可以各自版本化、互不影响地变更。

**把测试集成进 CI 流水线。** 采纳「测试即代码」的方式，让你能把负载测试更紧密地接入项目现有的 CI/CD 流程，从而从每次测试中获得最大价值。

### 带着 thresholds 的思路测试

**为两类测试分别创建 thresholds。** 某些浏览器级指标与协议级指标无法合并，因为它们衡量的不是同一件事。为浏览器级脚本与协议级脚本中的相关指标分别设置 [thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds?pg=load-testing-websites&plcmt=in-text)。

### 尽可能使用混合负载测试

**用协议级脚本产生大部分负载。** 编写测试场景时，用协议级请求模拟大部分流量，并为浏览器级请求使用更少的 VU。依赖协议级流量有助于压低负载生成器上的资源占用。

## 执行时的考量

运行测试时，考虑测试环境与负载生成器的位置。

### 在合适的环境里运行测试

在生产前环境与生产环境中测试都有价值。

**在生产前环境测试**（staging、test、系统集成测试、用户验收测试与生产副本环境）让你能尽早发现性能缺陷，从而在之后省下大量时间、精力（以及声誉）。在测试环境运行也意味着你往往可以更激进地测试。不过，这也让你的负载曲线必须更准确，而且得到的测试结果未必适用于生产。

**在生产环境测试**产出最准确的结果，但风险也更高。很多时候，测生产是唯一可行的选择。你可以用以下方式降低在生产测试时对真实客户的影响风险：在高峰时段运行负载测试时用较低的负载水平、把测试安排到非高峰时段、选择风险更低的负载测试类型、使用合成监控这类产生更少流量的技术、用真实用户监控工具获取负载下用户性能的快照，并确保你的可观测性栈以峰值效率运行。

### 在客户所在的地方运行测试

负载生成器的位置 —— 流量从*哪里*来 —— 也会影响测试结果。问题在于：你的终端用户在哪里？

**本地部署的负载测试**在网站开发早期、或有机器可改作负载生成器时可能很理想。然而，完全从企业网络内部测试也可能产生虚假的通过结果，因为报告的响应时间会显著低于从全国另一端访问同样应用服务器的情况。

**在云上做负载测试**是许多面向公众网站测试策略中的重要部分。使用云上的负载生成器让你能在不同状态与地理国家测试，并按用户所在地比例组合负载生成器。与本地部署的负载生成器相比，云负载生成器更容易获得，长期维护成本更低。在云上做负载测试能帮你在测试中纳入网络延迟的影响，产出更真实的结果。

## 网站负载测试：最佳实践

以下建议帮你为网站规划、编写并执行负载测试。

如果你要**测试网站的最后一英里用户体验**：

- 聚焦前端性能，
- 编写基于浏览器的测试脚本，
- 并考虑对用户流程做更真实的端到端测试。

如果你要**测试网站的底层基础设施**：

- 聚焦后端性能，
- 编写基于协议的测试脚本，
- 并考虑从组件测试开始，然后逐步扩大范围。

如果你的网站**供内部使用或访问受限**：

- 使用位于大多数用户访问该网站所用网络内部的本地负载生成器。

如果你的网站**对外公开使用**：

- 在用户所在的负载区（load zone）使用云负载生成器。

尽可能在**生产前环境**测试，但也考虑以有限规模**在生产环境测试**。

由于可行测试方式众多、性能测试范围广、以及发布未经充分测试的代码可能带来的影响，网站负载测试可能相当复杂。遵循我们在此提出的建议，你可以让测试更贴合自己的目标。

## 进一步了解如何对网站做负载测试

- [用 k6 browser 做浏览器测试](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=load-testing-websites&plcmt=in-text)
- [负载测试类型](https://grafana.com/docs/k6/latest/testing-guides/test-types/?pg=load-testing-websites&plcmt=in-text)
- [会话录制指南](https://grafana.com/docs/k6/latest/using-k6/test-authoring/create-tests-from-recordings/?pg=load-testing-websites&plcmt=in-text)
- [确定负载测试中的并发用户数](https://k6.io/blog/monthly-visits-concurrent-users)
- [测试脚本中的数据关联](https://grafana.com/docs/k6/latest/examples/correlation-and-dynamic-data?pg=load-testing-websites&plcmt=in-text)

> 💡 **译注**：前端与后端响应时间随并发变化的不同趋势，是这篇指南最该记住的一句话。前端部分主要由浏览器渲染决定，单用户压测和千并发压测下差别不大；后端部分则随并发数快速增长。所以「用浏览器脚本压出 200ms、以为系统很好」是常见误判 —— 浏览器脚本本身跑不了高并发，恰恰压不出后端瓶颈。这也是混合测试里「协议级打主体、浏览器级打头」的原因。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。**[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 不过 k6 现在有一个名为 k6 browser的实验性模块，允许在协议级脚本之外同时创建基于浏览器的测试脚本
- 用 k6 browser 做浏览器测试
- 所有负载测试都试图模拟真实用户流量，以预防故障、提升可靠性，并让你有底气发布新代码

**行文脉络**

- 负载测试的切入角度
- 后端性能 vs. 前端性能
- 组件测试 vs. 端到端测试
- 基于协议、基于浏览器还是混合负载测试
- 网站的负载测试脚本：需要考量的点
- 执行时的考量
- 网站负载测试：最佳实践
- 进一步了解如何对网站做负载测试

*（本段由正文结构与核心要点自动整理。）*
