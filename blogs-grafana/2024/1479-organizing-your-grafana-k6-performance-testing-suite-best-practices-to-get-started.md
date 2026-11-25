# 组织你的 Grafana k6 性能测试套件：入门最佳实践

> 原文标题：Organizing your Grafana k6 performance testing suite: Best practices to get started
> 原文链接：https://grafana.com/blog/organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started/
> 发布日期：2024-05-01

---


## 核心要点

- 于是，我们用一个测试面向三种 workload、四个环境——单个测试产生 12 种组合
- 2017 年，我们开源了 Grafana k6，并把它第一个 beta 版本提供给所有人
- 我们提供一些Grafana k6 入门指南，然后分享一份组织性能测试套件的最佳实践清单
- 用 k6 做性能测试时，你可以采用同样的策略与原则
- k6 OSS 的 Grafana Dashboard

## 导读

2017 年，我们开源了 Grafana k6，并把它第一个 beta 版本提供给所有人。这并非我们第一次做这件事——k6 是我们团队十年来开发的第三款负载测试工具。我们既看到了既有方案的缺口，也看到了阻碍开发者社区采用的那些障碍。（全文分 4 个小节展开。）

---

计划简单而雄心勃勃：让我们造一个开发者*真正喜欢用*、并且能帮工程团队构建更可靠软件的工具。k6 是我们团队第一款用 JavaScript 编写脚本的工具。

从那些早期日子到现在，我们走过很长的路，但我们依然从新用户那里听到同一个常见问题：*「我应该如何组织用 k6 做的性能测试项目？」*

本文中，我们提供一些[Grafana k6](https://grafana.com/oss/k6/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 入门指南，然后分享一份**组织性能测试套件的最佳实践**清单。无论你用的是开源 Grafana k6 还是 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)——我们完全托管的性能测试平台——这些实践都能帮你更快地规划并提速。

## k6 入门

对许多团队来说，上手 k6——或者一般意义上的性能测试——是一段新的旅程。我们的总体建议很直白，目标是把这个过程去神秘化：

1. 像对待任何其他类型的测试套件那样对待它。
2. 从简单开始，然后迭代。基本的持续测试胜过完全不测试。

我们逐条深入一点。

### 像对待任何其他类型的测试套件那样对待它

工程团队往往是在经历过严重的可靠性问题之后，才开始做性能测试。但要想更主动、在潜在可靠性问题发生之前就着手解决，你应当像对待其他任何高频测试那样去拥抱性能测试。

也许对其他类型的测试，你会按失败风险、关键业务流或问题发生频率来排优先级。用 k6 做性能测试时，你可以采用同样的策略与原则。（当然，也有几件特定的事需要留意——详见下文。）

### 从简单开始并迭代

一切都从几个测试开始，随着团队积累经验与信心，性能测试套件自然扩张。性能测试成功的关键，和其他类型的测试一样，在于采用持续测试的方法。（本文先不展开「为什么」，想读点有洞见的材料，可以看我同事 Marie Cruz 的[这篇文章](https://dzone.com/articles/a-continuous-testing-approach-to-performance)，它和 [k6 自动化指南](https://grafana.com/docs/k6/latest/testing-guides/automated-performance-testing/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)正好搭配。）

## 它*确实*只是另一种测试套件——但范围通常更广

再次强调，我们希望你把性能测试当作其他任何类型的测试。话虽如此，承认性能测试的特殊性、破除「它很难」这个迷思，非常关键。

我时不时从性能工程专家那里听到「性能测试很难」，但我的看法很不一样。难点往往来自孤岛式（siloed）的运作方式，而不是性能测试这项实践本身。

更具体地说，挑战常常出现在：主导测试工作的人对系统的运行方式或其实现细节并不完全熟悉。在这种情况下，编写测试、理解系统性能、调查潜在问题确实会很艰难。如果你正处于这种处境，请与开发者紧密协作，[「把测试左移」](https://k6.io/modern-load-testing-for-engineering-teams/#work-with-developers-to-shift-testing-left)，采用全员测试的方式。

作为开发者，如果你有一定的测试经验，性能测试这项实践其实相对简单。简单说，它就像自动化的功能测试，只是多了「负载」这个维度。数据参数化虽然可能有点棘手，但完全可以驾驭。

把它看成一个循环：测试、开发、再测试。反复洗练，直到你能验证系统在模拟负载下按预期表现（基于你的关键可靠性指标）。

有几方面让性能测试区别于其他测试类型，这些方面会影响我们测试套件的设计：

- **不同的测试环境。** 我们的系统或应用通常会部署在多个环境中：development、QA、pre-production、production 等。为不同目的在各种环境里运行同一份测试很常见，通常还配以不同的 workload（这就引出下一点……）
- **用不同的 workload 测试。** 被测系统在中等流量、高负载流量与峰值流量下往往表现不同。因此，运行不同的[负载测试类型](https://grafana.com/docs/k6/latest/testing-guides/test-types/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)来验证预期流量模式下的性能，是很常见的做法。
- **可靠性是全团队的共同努力。** 应用的可靠性取决于底层子系统的可靠性。无论组织在可靠性与 QA 上采取什么方式、用什么测试方法，让所有负责这些不同系统与服务的团队参与测试都是至关重要的。

这些方面带来的挑战，要求一种灵活的测试方式。

下图示意「一份测试代码」如何在不同环境与不同 workload 下复用：

```
                  ┌─────────────────────────┐
                  │   测试脚本 (VU logic)   │
                  └───────────┬─────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  ┌───────────┐         ┌───────────┐         ┌───────────┐
  │ dev       │         │ qa        │         │ prod      │
  │ smoke     │         │ avg/stress│         │ nightly   │
  └───────────┘         └───────────┘         └───────────┘
        │                     │                     │
        └──────── 同一份场景，不同目标与负载 ───────┘

  组合数 = 环境数 × workload 数，所以配置必须模块化
```

正因为环境与 workload 是两个正交维度，测试套件的配置才需要拆分与复用，这也正是下面四条实践的由来。

## 性能测试套件的四条最佳实践

多年来，k6 团队在性能测试套件中观察到一些常见模式。下面我们梳理这些通用最佳实践，其中也包含来自 [Grafana k6 Champions](https://k6.io/champions-program/) Grzegorz Piechnik、Krzysztof Widera、Paul Maxwell-Walters 与 Sahani Perera 的建议。感谢他们与社区分享经验！

*说明：以下各节是模式概览，示例仅供参照。每个项目都可能以自己的方式实现这些模式。*

### 1. 把测试配置模块化

要让测试能在不同环境与 workload 间复用，模块化是必不可少的。这种模块化方式带来更大灵活性、更好的测试可维护性，并促进团队成员之间的协作。

入门时，可以用[环境变量](https://grafana.com/docs/k6/latest/using-k6/environment-variables/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)指定不同的 base endpoint：

```
k6 run -e BASE_URL=https://pizza.grafana.fun script.js
```

你的测试脚本随后可以通过 `__ENV` 变量读取该值，从而保证测试代码本身不变：

```javascript
const BASE_URL = __ENV.BASE_URL || "http://localhost:3333";

let res = http.get(`${BASE_URL}/api/pizza`);
```

另一种做法是用一个键值对对象为每个环境保存设置。当每个环境有多个设置项时，这种方式更合适：

```javascript
const EnvConfig = {
  dev: {
    BASE_URL: 'http://localhost:3333',
    MY_FLAG: true
  }
  qa: {
    BASE_URL: 'https://pizza.qa.grafana.fun',
    MY_FLAG: true
  },
  pre: {
    BASE_URL: 'https://pizza.ste.grafana.fun',
    MY_FLAG: false
  },
  prod: {
    BASE_URL: 'https://pizza.grafana.fun',
    MY_FLAG: false
  }
};

const Config = EnvConfig[__ENV.ENVIRONMENT] || EnvConfig['dev'];
const BASE_URL = Config.BASE_URL;
```

*说明：记住不要在配置文件中存放敏感数据。对云端测试，考虑使用* *[cloud environment variables](https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/cloud-environment-variables/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)**。*

我们之前的测试现在可以针对承载该应用的四个环境运行了。例如：

```
k6 run -e ENVIRONMENT=prod script.js
```

我们也可以把同样的做法用于不同 workload（流量）。为简单起见，用同样的方式设置 k6 workload，无论是 [stages](https://grafana.com/docs/k6/latest/get-started/running-k6/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#ramp-vus-up-and-down-in-stages) 还是 [scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)。下面是使用 stages 的示例：

```javascript
const WorkloadConfig = {
	average: [
		{ duration: "1m", target: 100 },
		{ duration: "4m", target: 100 },
		{ duration: "1m", target: 0 },
	],
	stress: [
		{ duration: "1m", target: 700 },
		{ duration: "4m", target: 700 },
		{ duration: "1m", target: 0 },
	],
	smoke: [{ duration: "10s", target: 1 }],
};

const stages = WorkloadConfig[__ENV.WORKLOAD] || WorkloadConfig["smoke"];
export const options = {
	stages: stages,
};
```

现在我们的测试被配置为可用三种不同 workload 运行。于是，我们用一个测试面向三种 workload、四个环境——单个测试产生 12 种组合。

我们还会为各种场景（例如不同 API 或用户流程）创建其他测试。自然，复用 workload 与环境设置的想法看起来很理想，对吧？我们会这么做。但重要的是要记住，并非每个测试与环境都适合所有 workload。

**并非所有用户流程都承受相同的流量。** 有些操作处理的流量比另一些更多。把 workload 细分成 `averageLow`、`averageHigh` 这类子级别，用以对应流量较低或较高的场景，往往更合适。

**并非所有测试都在所有环境执行。** 每个环境配置的基础设施不同、支持的容量也不同。development 或 QA 环境不会像 production 或 pre-production 那样配置相同的资源与扩缩容策略。在没有高可用架构的环境里跑压力测试意义不大。

**关注性能回归。** 预发布环境很少能完整复刻生产环境的基础设施。不要指望两个环境在同样流量下表现一致。我们不应执着于所有环境都用同一套 workload。目标是为一套 workload 建立[性能基线](https://grafana.com/docs/grafana-cloud/k6/analyze-results/test-comparison/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#use-a-test-as-a-baseline)，然后频繁测试以识别性能变化（回归）。

考虑到这些方面，我们的 workload 设置可能演化成下面这样：

```javascript
// config/workload.js

export const WorkloadConfig = {
  smoke: [...],
  stag: {
    averageLow: [...],
    averageMed: [...],
    averageHigh: [...],
    stress: [...],
  },
  pre: {
    averageLow: [...],
    averageMed: [...],
    averageHigh: [...],
    stress: [...],
    peak: [...],
  },
  prod: {...}
};
```

上面的片段只是用于演示的基础示例。不同团队可能有各自不同的配置文件组织方式。有些团队可能把环境与 workload 设置都放在同一个配置文件里，另一些团队则喜欢按数据类型拆分配置文件，如下所示：

```
├── config/
│   ├── workloads.js
│   └── settings.js
├── test1.js
└── test2.js
```

另一种做法是按环境拆分配置文件，并用 Bundler 只加载需要的设置。示例如下，想了解更多可以阅读[我们关于 JavaScript 工具、模块与 TypeScript 的相关博客文章](https://grafana.com/blog/2024/05/02/setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)：

```
├── config/
│   ├── dev.js
│   ├── pre.js
│   └── prod.js
├── test1.js
└── test2.js
```

请随你具体的环境与测试流程，随意组织这些配置文件。你很可能要经历几次迭代、创建更多测试，配置结构才会逐渐稳定。

尽管每个测试环境与场景都是独特的，某些测试分组往往共享作用域与实现细节。因此，这些以及其他许多 [k6 option](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 都可以模块化，以进一步优化你的 k6 测试套件。

[Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 是一个常见而重要的考量项。很可能你已经在所有测试或特定测试分组中定义了某些通用 threshold。作为本节的收尾，这里是一个**模块化 threshold** 的示例：

```javascript
export const ThresholdsConfig = {
	common: {
		http_req_duration: ["p(99)<1000"],
		http_req_failed: ["rate<0.01"],
	},
	pre: {
		instant: {
			http_req_duration: ["p(99)<300"],
		},
	},
	prod: {},
};
```

然后，一个测试可以这样导入并配置它的 threshold：

```javascript
import { ThresholdsConfig } from "./config/thresholds.js";

let thresholds = Object.assign(
	{},
	ThresholdsConfig.common,
	ThresholdsConfig.pre.instant
);

export const options = {
	thresholds: thresholds,
};
```

### 2. 实现可复用的测试场景

我们的应用运行的每个环境通常服务于不同目的。因此，把同一个「测试场景」——也就是同一个 virtual user（VU）与测试逻辑——跑在多个环境中是很常见的，每个环境各有不同目标。

例如，一个 smoke test（最小负载）可能在 QA 环境运行，用于功能测试或检查测试错误。随后，同一测试场景可以在预发布环境执行以验证 SLO 指标，同时 nightly 测试被安排在生产环境评估性能变化。简而言之，**同一个场景在多个环境中为不同目标而测试。**

在这类情况下，或者当你希望让一个场景与既有测试一起运行时，就有必要实现可复用的测试场景（VU 逻辑）。下面是一个组织测试与模块化场景的示例：

```
├── scenarios/
│   ├── e2e/
|   │   ├── checkout.js
│   |   └── read-news.js
│   └── apis/
│       └── account.js
├── tests/
│   ├── smoke-read-news-test.js
│   ├── pre/
|   │   ├── stress-read-news-test.js
│   |   └── avg-read-news-test.js
│   └── prod/
│       └── nightly-read-news-test.js
```

复用场景时，避免把场景逻辑与其他测试概念耦合。参考以下准则：

- 实现可扩展默认行为的模块化场景。
- 让[自定义指标](https://grafana.com/docs/k6/latest/using-k6/metrics/create-custom-metrics/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)的使用变为可选。
- 避免使用 [groups](https://grafana.com/docs/k6/latest/using-k6/tags-and-groups/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#groups)。
- 给请求与 check [打标签](https://grafana.com/docs/k6/latest/using-k6/tags-and-groups/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#user-defined-tags)（在合适时也给自定义指标打标签）。
- 为获得更大灵活性，用 [scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 设置 workload。

不要想太多。一开始就以实现可跨多个测试复用的场景为目标。当你规划一个新测试时，一个常见问题是：该扩展现有测试，还是新建一个测试？

多数情况下，我们建议避免「多用途测试」，而是为每个场景新建一个测试，并且如前述，每个环境中只保留一个主要目的。这样能避免职责混杂，也便于追踪同一测试的历史结果，从而在较长周期内识别性能变化。

如果你已经把测试配置与测试场景模块化，那么创建一个新的基础测试可能只是导入几个模块、调整几处设置而已：

```javascript
// tests/pre/avg-read-news-test.js
import { WorkloadConfig, EnvConfig } from "./config/workload.js";
import ReadNewsScenario from "./scenarios/read-news.js";

const Config = EnvConfig.pre;
const stages = WorkloadConfig.pre.averageMed;

export const options = {
	stages: stages,
};

export default function () {
	ReadNewsScenario(Config.BASE_URL);
}
```

这个例子展示了复用既有模块来创建新测试有多容易。

### 3. 为数据访问创建面向对象的模型

实现一个 API client，是与各类 API（如 RESTful 或 GraphQL）交互的常见模式。API client 把对后端的请求封装起来，隐藏 API 与 k6 的实现细节。

随着请求复杂度上升或测试套件增长，API client 会成为我们的中心点，让与后端的交互更简单。如果 API 发生变化，只需要更新 client，而不必改所有测试。

这个模式也让编写新测试更快、让测试代码更易理解。它对团队协作尤其有用，当团队成员不熟悉 API 规范或 k6 API 时更显重要。

下面这个 client 包含了访问所有 API 资源的方法：

```javascript
export class APIClient {
  constructor(token, baseUrl, addCheck) {...}
  create(type, data, options) {... return {data, res};}
  find(type, id, options) {... return {data, res};}
  update(type, id, data, options) {... return {data, res};}
  remove(type, id, options) {... return {res};}
}
```

上面的示例只是基础参照。取决于 API 的不同，你可能选择一个通用 client，也可能选择多个 client，每个对应一个特定的 API 范围，并从某个 BaseClass 继承。

这个模式的方法应封装获取与操作数据的逻辑，为其他测试者提供直观的 API。这些方法应始终返回响应，使每个测试能按其特定场景管理响应与数据。

作为通用建议，不要在 client 里塞进额外职责，也不要为非通用场景添加自定义行为。有些人喜欢不带额外职责的 client，另一些人则偏好包含通用逻辑，例如：

- 用 [checks](https://grafana.com/docs/k6/latest/using-k6/checks/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 验证预期响应状态
- [处理错误响应的上报](https://grafana.com/blog/2024/04/30/organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#4-create-an-error-handling-wrapper)

一个封装数据交互细节的面向对象模型是常见的软件模式，在性能测试中同样有益。这个模式并不限于 HTTP 请求——对我们测试代码中任何类型的数据或协议交互，它都是一个有用的抽象。例如，这里有一个[使用 k6 Browser 的 page object 示例](https://grafana.com/docs/k6/latest/using-k6-browser/recommended-practices/page-object-model-pattern/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)，用于与 HTML 页面元素交互。

### 4. 创建错误处理 wrapper

如果你已经开始用 k6，可能已经注意到 k6 OSS 默认只上报有限的错误信息。它只输出失败 HTTP 请求的比率，即 [`http_req_failed`](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text#http)：

```
http_req_failed................: 36.36% ✓ 40        ✗ 70
```

因此，用户常常加入 [checks](https://grafana.com/docs/k6/latest/using-k6/checks/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text) 来验证响应状态、弄清每个具体请求发生了什么。

```javascript
check(res, {
	"GET item is 200": (r) => r.status === 200,
});
```

```
✗ GET item is 200
   ↳  63% — ✓ 70 / ✗ 40
```

但要记住，如果你[流式输出 k6 结果](https://grafana.com/docs/k6/latest/results-output/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)（指标数据点），这些数据点会包含响应状态等信息。这种情况下，用户无需实现这些 check 就能找到响应状态：

默认情况下，check 不会让测试失败。因此 k6 的 check API 常被用于「告知性」断言；用户倾向于用 check 提供测试执行的自定义报告。

```
✗ GET item is 200
   ↳  63% — ✓ 70 / ✗ 40

✓ Add item is 201
   ↳  100% — ✓ 110 / ✗ 0
```

然而，这些 check 缺少额外的错误信息，排障时可能需要更详细的信息才更有帮助。

为了在测试期间收集更多错误信息，**我们首先建议通过[可观测性](https://grafana.com/docs/grafana-cloud/introduction/what-is-observability/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)来发现这些错误**，或者使用对被应用做过插桩的监控方案。

传统上，性能测试主要聚焦于在测试工具内部收集结果，常常独立运作。这导致对系统运行层面缺乏可见性。

先从理解系统如何运行及其遥测数据开始，然后把测试结果与可观测性数据连接起来。你应当能在可观测性方案中找到所有错误，这会引导你把错误与其根因关联起来。这正是测试的最终目标。想了解更多关于如何把测试数据与可观测性数据连接起来的内容，请参考：

- [k6 OSS 的 Grafana Dashboard](https://grafana.com/docs/k6/latest/results-output/grafana-dashboards/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)
- [k6/experimental/tracing 模块](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/tracing/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)
- [Grafana Cloud k6：在 Grafana 中关联结果](https://grafana.com/docs/grafana-cloud/k6/analyze-results/correlate-results-in-grafana/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)

不过，把错误数据纳入测试报告仍然有用。在 k6 中，存储额外错误信息有两种常见做法：

- 记录错误数据，并把 [k6 日志输出到 Grafana Loki](https://k6.io/blog/using-loki-to-store-and-query-k6-logs/) 或写入文件，或使用 Grafana Cloud k6。
- 创建一个[自定义 counter 指标](https://grafana.com/docs/k6/latest/using-k6/metrics/create-custom-metrics/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)来追踪错误数据。

先根据你在处理的是通用错误还是特定错误、以及已有的可观测性/遥测数据来决定存哪些数据。

另外要记住，高负载测试可能失败成千上万次甚至上百万次，可能需要你存储海量数据。例如，你可以选择存储 endpoint URL、错误消息、TraceID，或任何相关的请求/响应细节。

作为参照，下面是一个 `ErrorHandler` 示例，它接受一个回调来指示 handler 如何记录错误细节：

```javascript
class ErrorHandler {
        constructor(logErrorDetails) {
                this.logErrorDetails = logErrorDetails;
        }
        logError(isError, res, tags = {}) {
                if (!isError) return;

                const traceparentHeader = res.request.headers["Traceparent"];
                const errorData = Object.assign(
                        {
                                url: res.url,
                                status: res.status,
                                error_code: res.error_code,
                                traceparent: traceparentHeader && traceparentHeader.toString(),
                        },
                        tags
                );
                this.logErrorDetails(errorData);
        }
}
```

接着，实例化 `ErrorHandler` 并传入一个自定义回调，决定如何记录错误细节：

```javascript
const errorHandler = new ErrorHandler((error) => {
        console.error(error);
});

// or

const errors = new CounterMetric("errors");
const errorHandler = new ErrorHandler((error) => {
        errors.add(1, error);
});
```

然后，从场景或 API client 中这样调用它：

```javascript
checkStatus = check(res, { "status is 200": (res) => res.status === 200 });
errorHandler.logError(!checkStatus, res);
```

## 下一步：与社区分享

我们希望你把这些建议用于实现更好、更灵活的性能测试套件。如果你想获得更多指引，务必看看[我们相关的博客文章](https://grafana.com/blog/2024/05/02/setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)，它探讨了如何用 JavaScript 工具、模块、共享库等搭建 k6 性能测试套件。

你也可以参考我们[关于自动化性能测试的指南](https://grafana.com/docs/k6/latest/testing-guides/automated-performance-testing/?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)，其中给出了建立可重复性能测试流程的指引。

再次特别感谢 Grafana k6 Champions，他们分享自己的专业经验，帮助塑造了这篇文章！

如果你有自己的建议或最佳实践想分享，请把它们加到我们的 [awesome k6 示例](https://github.com/grafana/awesome-k6?tab=readme-ov-file#examplestemplates)清单里，也在 [Slack](https://k6io.slack.com/) 与我们的[社区论坛](https://community.grafana.com/c/grafana-k6/70?pg=organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started&plcmt=in-text)分享。你的洞见不仅对同行用户有用，也为 k6 团队考虑未来改进提供了重要信息。

以及，正如我们一直说的：从简单开始，然后迭代。测试愉快！

> 💡 **译注**：k6 的 `options` 是测试的运行参数（VU 数、stages、thresholds 等），而 `export default function` 是每个 VU 迭代时执行的 VU 逻辑。把两者分开设计——`options` 来自配置模块、default function 来自场景模块——正是让「3 种 workload × 4 个环境 = 12 种组合」复用同一份测试代码的关键。

---

## 总结

**关键结论**

- 于是，我们用一个测试面向三种 workload、四个环境——单个测试产生 12 种组合
- 2017 年，我们开源了 Grafana k6，并把它第一个 beta 版本提供给所有人
- 我们提供一些Grafana k6 入门指南，然后分享一份组织性能测试套件的最佳实践清单

**行文脉络**

- k6 入门
- 它*确实*只是另一种测试套件——但范围通常更广
- 性能测试套件的四条最佳实践
- 下一步：与社区分享

*（本段由正文结构与核心要点自动整理。）*
