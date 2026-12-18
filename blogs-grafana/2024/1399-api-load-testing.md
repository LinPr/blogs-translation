# API 负载测试：新手指南

> 原文标题：API load testing: A beginner's guide
> 原文链接：https://grafana.com/blog/api-load-testing/
> 发布日期：2024-01-31

---


## 核心要点

- 返回产品信息的 API 中有 99% 在 600ms 内响应
- 失败的登录请求中有 99.99% 在 1000ms 内响应
- 负载提升到每秒 300 个请求后，结果返回了 8,811 次成功请求与 7 次失败
- 在下面的测试中，50 个并发用户连续运行 default 流程 30 秒
- 要在前面那个例子中达到每秒 50 个请求的目标

## 导读

API 负载测试通常从对隔离组件施加小负载开始。随着测试逐渐成熟，你的策略可以扩展到如何更完整地测试 API。你会用更多请求、更长时长、更广的测试范围来测试 API —— 从隔离组件一直到完整的端到端工作流。（全文分 9 个小节展开。）

---

设计 API 测试时，先想一想你**为什么**要测试这个 API：

- 你想测试哪些流程或组件？
- 你将如何运行测试？
- 什么标准决定性能是否可接受？

一旦你能回答这些问题，你的 API 负载测试策略大概会遵循这样一套流程：

1. **编写测试脚本。** 编写用户流程、设置参数测试数据、对 URL 分组。
2. **断言性能与正确性。** 用 checks 断言系统响应，用 thresholds 确保系统性能落在你的服务级别目标（SLO）之内。
3. **建模并生成负载。** 选择合适的 executor，正确模拟适合测试目标的工作负载。确保负载生成器位于它们该在的位置。
4. **迭代你的测试套件。** 随着时间推移，你将能复用脚本逻辑（例如用户登录流程或吞吐量配置）。你也能以更大的范围运行测试，或把它作为自动化测试套件的一部分。

以下各节会对这个流程中的各步骤给出具体说明与示例。

## 确定要对 API 做负载测试的组件

在开始[负载测试](https://grafana.com/load-testing/?pg=api-load-testing&plcmt=in-text)之前，先确定你想测试哪些组件。你想测单个 endpoint，还是整条流程？

下面的脚本使用 [k6 HTTP 模块](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=api-load-testing&plcmt=in-text)来**测试单个 endpoint**。


```
import http from 'k6/http';

export default function () {
  const payload = JSON.stringify({
    name: 'lorem',
    surname: 'ipsum',
  });
  const headers = { 'Content-Type': 'application/json' };
  http.post('https://httpbin.test.k6.io/post', payload, { headers });
}
```

这是一个最小测试，只对一个组件发起一次调用。通常，你的测试套件会从这样的脚本逐步走向更复杂、更完整的工作流。在这个过程中，你的测试套件会按如下方式沿着[测试金字塔](https://martinfowler.com/articles/practical-test-pyramid.html)推进：

- **测试隔离的 API**。像 [ab](https://httpd.apache.org/docs/2.4/programs/ab.html) 那样猛击某个 API endpoint，以测试基线性能、断裂点或可用性。如果某个组件不满足性能要求，它就是瓶颈。通常负载以每秒请求数来设定。
- **测试集成后的 API**。测试与其他内部或外部 API 交互的一个或多个 API。你的重点可能是测一个系统，也可能是多个系统。
- **测试端到端 API 流程**。模拟 API 之间真实的交互，以测试整个系统。重点通常在于高频且关键的用户场景。

你的负载测试套件应包含范围广泛的测试。但起步时要小而简单，先测单个 API 与不复杂的集成测试。

## 确定 API 负载测试的目的

在配置测试负载之前，你应当知道想针对这个 API 测什么流量模式。API 负载测试通常意在达到下面两个目标之一：

- 验证预期流量下的可靠性。
- 在异常流量下发现问题与系统极限。

例如，你的团队可能为平均流量下的高频用户流程创建一组测试，另建一组来找到 API 的断裂点。即使测试逻辑不变，负载也可能变。

测试目标决定测试类型，测试类型又决定测试负载。看看下面这些[负载测试类型](https://grafana.com/load-testing/types-of-load-testing/?pg=api-load-testing&plcmt=in-text)，它们对应不同的目标与负载曲线：

- [Smoke test（冒烟测试）](https://grafana.com/blog/2024/01/30/smoke-testing/?pg=api-load-testing&plcmt=in-text)。用最小负载验证系统功能。
- [Average-load test（平均负载测试）](https://grafana.com/docs/k6/latest/testing-guides/test-types/load-testing/?pg=api-load-testing&plcmt=in-text)。了解系统在典型流量下的表现。
- [Stress test（压力测试）](https://grafana.com/blog/2024/01/30/stress-testing/?pg=api-load-testing&plcmt=in-text)。了解系统在峰值流量负载下的表现。
- [Spike test（尖峰测试）](https://grafana.com/docs/k6/latest/testing-guides/test-types/spike-testing/?pg=api-load-testing&plcmt=in-text)。了解系统在流量突然大幅上升时的表现。
- [Breakpoint test（断裂点测试）](https://grafana.com/blog/2024/01/30/breakpoint-testing/?pg=api-load-testing&plcmt=in-text)。逐步抬升流量，找出系统的断裂点。
- [Soak test（浸泡测试）](https://grafana.com/blog/2024/01/30/soak-testing/?pg=api-load-testing&plcmt=in-text)。了解系统在更长时长负载下是否、以及何时退化。

你选择的测试类型会影响你如何规划与组织测试。但每个应用、组织与测试项目都不相同。

我们的建议始终是：

> **从简单开始，频繁测试。迭代并扩展测试套件。**

一旦确定了负载曲线，你就可以用 Grafana k6 的 options 把它排布出来。

## 建模工作负载

要配置工作负载，使用测试 options。测试负载决定了测试产生的流量。Grafana k6 提供两大类建模负载的方式：

- 用*虚拟用户*（VUs）模拟并发用户
- 用*每秒请求数*模拟真实的原始吞吐量

> ### 什么是 sleep time？
>
> sleep time 有助于控制负载生成器，并在负载测试中更好地模拟人类用户的流量模式。一般来说，你的负载测试应始终加入 [sleep time](https://grafana.com/docs/k6/latest/javascript-api/k6/sleep?pg=api-load-testing&plcmt=in-text)。
>
> 不过，说到 API 负载测试，这些关于 sleep 的建议要加几条限定。如果测的是隔离组件，你可能只关心在预定吞吐量下的性能。但即便如此，sleep 也能帮你避免把负载生成器压垮，加入几毫秒的随机 sleep 还能避免意外的并发。
>
> 当针对正常的、由人操作的流程测试 API 时，就像普通测试那样加 sleep。

### 虚拟用户

当你按 VU 建模负载时，基础的负载 options 是：

- [`vus`](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=api-load-testing&plcmt=in-text#vus)
- [`duration`](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=api-load-testing&plcmt=in-text#duration)
- [`iterations`](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=api-load-testing&plcmt=in-text#iterations)

你可以在测试脚本中定义这些 options。在下面的测试中，50 个并发用户连续运行 `default` 流程 30 秒。


```
import http from 'k6/http';

export const options = {
  vus: 50,
  duration: '30s',
};

export default function () {
  const payload = JSON.stringify({
    name: 'lorem',
    surname: 'ipsum',
  });
  const headers = { 'Content-Type': 'application/json' };
  http.post('https://httpbin.test.k6.io/post', payload, { headers });
}
```

### 请求速率

分析 API endpoint 性能时，负载通常以请求速率来表述 —— 要么是每秒请求数，要么是每分钟请求数。

要按目标请求速率配置工作负载，使用 [constant arrival rate executor](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/constant-arrival-rate?pg=api-load-testing&plcmt=in-text)。

`constant-arrival-rate` 设定一个恒定的迭代速率来执行脚本函数。每次迭代可以产生一个或多个请求。

要达到某个请求速率目标（`RequestsRate`），遵循以下方法：

1. 把速率的时间单位设为目标的时间单位，即每秒或每分钟。
2. 取得每次迭代的请求数（`RequestsPerIteration`）。
3. 把迭代速率设为每秒请求数目标除以每次迭代的请求数。`rate` = `RequestsRate ÷ RequestsPerIteration`。

要在前面那个例子中达到每秒 50 个请求的目标：

1. 把 `timeUnit` option 设为 `1s`。
2. 每次迭代的请求数是 1。
3. 把 `rate` option 设为 50/1（即等于 50）。


```
import http from 'k6/http';

export const options = {
  scenarios: {
    my_scenario1: {
      executor: 'constant-arrival-rate',
      duration: '30s', // total duration
      preAllocatedVUs: 50, // to allocate runtime resources     preAll

      rate: 50, // number of constant iterations given `timeUnit`
      timeUnit: '1s',
    },
  },
};

export default function () {
  const payload = JSON.stringify({
    name: 'lorem',
    surname: 'ipsum',
  });
  const headers = { 'Content-Type': 'application/json' };
  http.post('https://httpbin.test.k6.io/post', payload, { headers });
}
```

这个测试会在 `http_reqs` 指标上输出 HTTP 请求总数与 RPS：


```
# the reported value is close to the 50 RPS target
 http_reqs......................: 1501   49.84156/s

# the iteration rate is the same as rps, because each iteration runs only one request
iterations.....................: 1501   49.84156/s
```

使用 `constant-arrival-rate` executor 时，整场测试的负载是恒定的。要让请求速率上升或下降，请改用 [`ramping-arrival-rate`](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/ramping-arrival-rate?pg=api-load-testing&plcmt=in-text) executor。

关于在 k6 中建模负载的所有方式，请参考 [Scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/?pg=api-load-testing&plcmt=in-text)。

## 用 checks 验证功能

传统上，性能测试最关心：

- **延迟（Latency）**：系统响应有多快
- **可用性（Availability）**：系统返回错误的频率

`http_req_duration` 指标报告延迟，`http_req_failed` 报告 HTTP 请求的错误率。前面那次测试运行给出了如下结果：


```
http_req_duration..............: avg=106.14ms min=102.54ms med=104.66ms max=198.93ms p(90)=113.78ms p(95)=114.58ms
    { expected_response:true }...: avg=106.14ms min=102.54ms med=104.66ms max=198.93ms p(90)=113.78ms p(95)=114.58ms
http_req_failed................: 0.00% ✓ 0    ✗ 1501
```

你的测试分析可能需要超出默认指标所能提供的内容。为了让结果分析更有意义，你可能还想验证功能并报告错误。

有些应用失败只在特定负载条件下发生，例如高流量。这类错误很难发现。为了更快找到失败原因，请给 API 加上插桩，并验证请求得到了预期响应。要在 k6 中验证应用逻辑，你可以使用 *checks*。

[Checks](https://grafana.com/docs/k6/latest/using-k6/checks?pg=api-load-testing&plcmt=in-text)在测试执行期间验证条件。例如，你可以用 checks 验证并追踪 API 响应。借助 checks，你可以确认预期的 API 响应，例如 HTTP 状态或任何返回数据。

现在我们的脚本验证 HTTP 响应状态、headers 与 payload。


```
import { check } from 'k6';
import http from 'k6/http';

export const options = {
  scenarios: {
    my_scenario1: {
      executor: 'constant-arrival-rate',
      duration: '30s', // total duration
      preAllocatedVUs: 50, // to allocate runtime resources

      rate: 50, // number of constant iterations given `timeUnit`
      timeUnit: '1s',
    },
  },
};

export default function () {
  const payload = JSON.stringify({
    name: 'lorem',
    surname: 'ipsum',
  });
  const headers = { 'Content-Type': 'application/json' };
  const res = http.post('https://httpbin.test.k6.io/post', payload, { headers });

  check(res, {
    'Post status is 200': (r) => res.status === 200,
    'Post Content-Type header': (r) => res.headers['Content-Type'] === 'application/json',
    'Post response name': (r) => res.status === 200 && res.json().json.name === 'lorem',
  });
}
```

在这个片段中，所有 check 都成功了：


```
my_scenario1 ✓ [======================================] 00/50 VUs  30s  50.00 iters/s
     ✓ Post status is 200
     ✓ Post Content-Type header
     ✓ Post response name
```

负载提升到每秒 300 个请求后，结果返回了 8,811 次成功请求与 7 次失败：


```
my_scenario1 ✓ [======================================] 000/300 VUs  30s  300.00 iters/s
     ✗ Post status is 200
      ↳  99% — ✓ 8811 / ✗ 7
     ✗ Post Content-Type header
      ↳  99% — ✓ 8811 / ✗ 7
     ✗ Post response name
      ↳  99% — ✓ 8811 / ✗ 7
```

默认情况下，check 失败不会让测试失败或中止。在这一点上，check 与其他类型测试中断言的运作方式不同。一场负载测试可能运行数千乃至数百万次脚本迭代，每次迭代有几十个断言。

**一定比例的失败是可以接受的**，这由你的 SLO 中「几个 9」或组织的错误预算决定。

## 用 thresholds 测试你的 SLO

每场测试都应有目标。工程组织用 [SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt)设定可靠性目标，以验证可用性、性能或任何性能要求。

SLO 可以在不同范围上定义，例如基础设施组件层面、API 层面或整个应用层面。一些 SLO 示例：

- 返回产品信息的 API 中有 99% 在 600ms 内响应。
- 失败的登录请求中有 99.99% 在 1000ms 内响应。

你应当为负载测试设计通过/失败判据，以验证 SLO、可靠性目标或其他重要指标。为确保系统达到 SLO，请在生产前与生产环境中频繁测试它们。

在 k6 中，你可以用 [thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds?pg=api-load-testing&plcmt=in-text)设定测试的通过/失败判据。这个脚本在 `thresholds` 对象中把两个 SLO 代码化，一个关于错误率（可用性），一个关于请求耗时（延迟）。


```
export const options = {
  thresholds: {
    http_req_failed: ['rate<0.01'], // http errors should be less than 1%
    http_req_duration: ['p(95)<200'], // 95% of requests should be below 200ms
  },
  scenarios: {
    my_scenario1: {
      executor: 'constant-arrival-rate',
      duration: '30s', // total duration
      preAllocatedVUs: 50, // to allocate runtime resources

      rate: 50, // number of constant iterations given `timeUnit`
      timeUnit: '1s',
    },
  },
};
```

k6 运行测试时，输出会标明指标是否落在 thresholds 之内（✅）或越过了它们（❌）。

在这个输出中，测试同时满足了两个 threshold。


```
✓ http_req_duration..............: avg=104.7ms  min=101.87ms med=103.92ms max=120.68ms p(90)=107.2ms  p(95)=111.38ms
    { expected_response:true }...: avg=104.7ms  min=101.87ms med=103.92ms max=120.68ms p(90)=107.2ms  p(95)=111.38ms
✓ http_req_failed................: 0.00%   ✓ 0         ✗ 1501
```

测试失败时，k6 CLI 会返回非零退出码 —— 这是测试自动化的必要条件。

作为失败测试的例子，下面这个测试的 threshold 要求 95% 的请求在 50ms 内完成，即 `http_req_duration:["p(95)<50"]`：


```
running (0m30.1s), 00/50 VUs, 1501 complete and 0 interrupted iterations
my_scenario1 ✓ [======================================] 00/50 VUs  30s  50.00 iters/s

     ✓ Post status is 200
     ✓ Post Content-Type header
     ✓ Post response name

     checks.........................: 100.00% ✓ 4503      ✗ 0
     data_received..................: 1.3 MB  45 kB/s
     data_sent......................: 313 kB  10 kB/s
     http_req_blocked...............: avg=9.26ms   min=2µs      med=14µs     max=557.32ms p(90)=25µs     p(95)=46µs
     http_req_connecting............: avg=3.5ms    min=0s       med=0s       max=113.46ms p(90)=0s       p(95)=0s
   ✗ http_req_duration..............: avg=105.14ms min=102.01ms med=103.86ms max=171.56ms p(90)=112.4ms  p(95)=113.18ms
       { expected_response:true }...: avg=105.14ms min=102.01ms med=103.86ms max=171.56ms p(90)=112.4ms  p(95)=113.18ms
   ✓ http_req_failed................: 0.00%   ✓ 0         ✗ 1501
     http_req_receiving.............: avg=202.86µs min=17µs     med=170µs    max=4.69ms   p(90)=264µs    p(95)=341µs
     http_req_sending...............: avg=97.56µs  min=11µs     med=63µs     max=5.56ms   p(90)=98µs     p(95)=133µs
     http_req_tls_handshaking.......: avg=4.14ms   min=0s       med=0s       max=169.35ms p(90)=0s       p(95)=0s
     http_req_waiting...............: avg=104.84ms min=101.88ms med=103.6ms  max=171.52ms p(90)=112.18ms p(95)=112.85ms
     http_reqs......................: 1501    49.834813/s
     iteration_duration.............: avg=115.18ms min=102.51ms med=104.66ms max=704.99ms p(90)=113.68ms p(95)=115.54ms
     iterations.....................: 1501    49.834813/s
     vus............................: 50      min=50      max=50
     vus_max........................: 50      min=50      max=50

ERRO[0030] some thresholds have failed
```

## 负载测试脚本：需要考量的点

如果你以前写过脚本测试，实现 k6 脚本应该看起来很熟悉。k6 测试用 JavaScript 编写，k6 API 的设计与其他测试框架有相似之处。

但与其它测试不同，负载测试会执行脚本数百、数千乃至数百万次。负载的存在带来了一些特别的关注点。用 k6 对 API 做负载测试时，请考虑脚本设计的以下几个方面。

### 数据参数化

*数据参数化*指用动态值替换硬编码的测试数据。参数化让你更容易管理涉及不同用户与不同 API 调用的负载测试。一个常见场景是：你希望为每个虚拟用户或每次迭代使用不同的 `userID` 与 `password`。

例如，考虑一个包含用户信息列表的 JSON 文件：


```
{
  "users": [
    { "username": "lorem", "surname": "ipsum" },
    { "username": "dolorem", "surname": "ipsum" }
  ]
}
```

你可以用 [`SharedArray`](https://grafana.com/docs/k6/latest/javascript-api/k6-data/sharedarray?pg=api-load-testing&plcmt=in-text)对象把用户参数化，如下所示：


```
import { check } from 'k6';
import http from 'k6/http';
import { SharedArray } from 'k6/data';

const users = new SharedArray('users.json', function () {
  return JSON.parse(open('./users.json')).users;
});

export const options = {};

export default function () {
  // now, user data is not the same for all the iterations
  const user = users[Math.floor(Math.random() * users.length)];
  const payload = JSON.stringify({
    name: user.username,
    surname: user.surname,
  });

  const headers = { 'Content-Type': 'application/json' };
  const res = http.post('https://httpbin.test.k6.io/post', payload, {
    headers,
  });

  check(res, {
    'Post status is 200': (r) => res.status === 200,
    'Post Content-Type header': (r) => res.headers['Content-Type'] === 'application/json',
    'Post response name': (r) => res.status === 200 && res.json().json.name === user.username,
  });
}
```

想进一步了解数据参数化，请看[参数化示例](https://grafana.com/docs/k6/latest/examples/data-parameterization/?pg=api-load-testing&plcmt=in-text)与[执行上下文变量](https://grafana.com/docs/k6/latest/using-k6/execution-context-variables/?pg=api-load-testing&plcmt=in-text)。

### 错误处理与接受失败

记住在测试逻辑中实现错误处理。在足够重的负载下，被测系统（SUT）会失败并开始返回错误。虽然测试可能就是设计来诱发失败的，但有时我们只关注最佳场景，忘了考虑错误的重要性。

测试脚本必须处理 API 错误，以避免运行时异常，并确保它按测试目标测出 SUT 在饱和状态下的行为。例如，我们可以扩展脚本，让它执行某种依赖上一次请求结果的操作：


```
import { check } from 'k6';
import http from 'k6/http';
import { SharedArray } from 'k6/data';

const users = new SharedArray('users.json', function () {
  return JSON.parse(open('./users.json')).users;
});

export const options = {};

export default function () {
  const user = users[Math.floor(Math.random() * users.length)];
  const payload = JSON.stringify({
    name: user.username,
    surname: user.surname,
  });
  const headers = { 'Content-Type': 'application/json' };
  const res = http.post('https://httpbin.test.k6.io/post', payload, {
    headers,
  });

  check(res, {
    'Post status is 200': (r) => res.status === 200,
    'Post Content-Type header': (r) => res.headers['Content-Type'] === 'application/json',
    'Post response name': (r) => res.status === 200 && res.json().json.name === user.username,
  });

  if (res.status === 200) {
    // enters only successful responses
    // otherwise, it triggers an exception
    const delPayload = JSON.stringify({ name: res.json().json.name });
    http.patch('https://httpbin.test.k6.io/patch', delPayload, { headers });
  }
}
```

### 测试复用与模块化

负载测试范围可以非常广，可能涉及不同类型的测试。通常，团队从简单或关键的负载测试开始，然后为新用例、用户流程、流量模式、特性、系统等不断增加测试。

在这个过程中，负载测试套件会随时间增长。为把重复工作降到最少，尽量**尽早复用测试脚本**，并**把测试函数与逻辑模块化**。

如果把常见场景写成可复用模块，创建不同类型的负载测试会更容易。创建新负载测试的过程通常是这样：

1. 新建一个测试文件。
2. 配置具体的负载与其他 options。
3. 导入场景。

随着测试成熟，考虑创建[组合多个场景](https://grafana.com/docs/k6/latest/using-k6/scenarios/advanced-examples/?pg=api-load-testing&plcmt=in-text#combine-scenarios)的测试，以模拟更多样的流量。

### 单 endpoint 的动态 URL

默认情况下，当你用不同 URL 访问同一个 API endpoint 时 —— 例如 `http://example.com/posts/${id}` —— k6 会把该 endpoint 的结果分别报告。这可能产生不必要的指标数量。

要对这个 endpoint 的结果分组，使用 [URL grouping](https://grafana.com/docs/k6/latest/using-k6/http-requests/?pg=api-load-testing&plcmt=in-text#url-grouping)。

## 负载生成器的位置

规划测试时，考虑*负载生成器*的位置 —— 即运行测试的那些机器。有时，从特定位置运行测试是测试本身的要求；其他时候，你可能只是基于方便或实用而选择位置。

无论哪种情况，设定负载生成器位置时请记住以下几点：

- **必需的位置。** 为了对比性能或确保结果准确，有些负载测试需要测量来自特定位置的延迟。这类测试会从与用户所在区域匹配的位置启动负载生成器。
- **可选的位置。** 其他测试试图对照某个性能基线来测量 —— 即系统性能相对某个性能状态或时间点的变化。为避免延迟结果失真，确保负载生成器的位置在各次测试运行间保持一致，并避免从离 SUT 太近的位置运行测试。

### 内部 API

端到端 API 测试试图复制真实世界中的用户流程，这些流程会从外部系统访问公开 API。另一些 API 是内部的，从外部不可达。在测试 API 集成与隔离 endpoint 时，内部测试的需求很常见。

如果 API 处于内部或受限环境，你可以用几种不同方式通过 k6 测试它：

- 用 `k6 run` 命令或 [Kubernetes operator](https://github.com/grafana/k6-operator)从你的私有网络运行测试。你也可以选择把测试结果存进 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 或其他[外部服务](https://grafana.com/docs/k6/latest/results-output/real-time/?pg=api-load-testing&plcmt=in-text)。
- 对云端测试而言：

  - 为云端测试流量[开放你的防火墙](https://grafana.com/docs/grafana-cloud/k6/reference/cloud-ips/?pg=api-load-testing&plcmt=in-text)。
  - 从你的 [Kubernetes 集群](https://grafana.com/docs/grafana-cloud/k6/author-run/private-load-zone-v2/?pg=api-load-testing&plcmt=in-text)运行云端测试。

## 辅助工具

你可能想把 k6 与其他 API 工具配合使用。

### 与 API 工具集成

围绕 REST API 的工具生态很庞大，但对其性能测试的关注并不多。k6 提供了若干转换器，帮你把更广的 API 工具生态纳入负载测试：

- [Postman-to-k6 转换器](https://github.com/apideck-libraries/postman-to-k6)：从 Postman collection 生成 k6 测试。
- OpenAPI k6 生成器：从 Open API（原 Swagger）定义生成 k6 测试。

这些工具会生成一个 k6 测试，你可以像平常那样编辑并运行：


```
k6 run k6-script.js
```

取决于测试类型，转换器可以帮助你快速创建最初的测试，或帮新用户上手 k6。即便如此，我们仍建议你熟悉 [k6 JavaScript API](https://grafana.com/docs/k6/latest/javascript-api/?pg=api-load-testing&plcmt=in-text)并自己编写测试脚本。

### 使用代理录制器

另一个选择是从录制下来的会话自动生成 k6 测试。这类脚本可能帮你开始构建更复杂的端到端与集成测试。

[har-to-k6 转换器](https://github.com/grafana/har-to-k6)会从以 HAR 格式录制（可采集 HTTP 流量）的会话生成 k6 测试。


```
har-to-k6 archive.tar -o k6-script.js
```

生成的 k6 测试可以照常编辑并运行：


```
k6 run k6-script.js
```

要把录制的会话导出为 HAR 格式，可以使用代理录制器，例如 [Fiddler proxy](https://www.telerik.com/fiddler/fiddler-everywhere) 或 [GitLab HAR recorder](https://gitlab.com/gitlab-org/security-products/har-recorder/)。

和前面的转换器一样，录制器可以帮助做测试原型。同样，我们建议学会自己写测试脚本。

## 超越 HTTP API

由于 web 与 REST API 的流行，本指南聚焦于 HTTP API。但 API 并不限于 HTTP 协议。

默认情况下，k6 支持测试以下协议：

- [HTTP/1.1、HTTP/2](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=api-load-testing&plcmt=in-text)
- [WebSockets](https://grafana.com/docs/k6/latest/javascript-api/k6-ws/?pg=api-load-testing&plcmt=in-text)
- [Redis（实验性）](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/?pg=api-load-testing&plcmt=in-text)
- [gRPC](https://grafana.com/docs/k6/latest/javascript-api/k6-net-grpc/?pg=api-load-testing&plcmt=in-text)


```
import grpc from 'k6/net/grpc';
import { check, sleep } from 'k6';

const client = new grpc.Client();
client.load(['definitions'], 'hello.proto');

export default () => {
  client.connect('grpcbin.test.k6.io:9001');

  const data = { greeting: 'Bert' };
  const response = client.invoke('hello.HelloService/SayHello', data);

  check(response, {
    'status is OK': (r) => r && r.status === grpc.StatusOK,
  });

  client.close();
  sleep(1);
};
```

但现代软件并不只建立在这些协议之上。现代基础设施与应用依赖其他 API 协议来提供新能力，或改进性能、吞吐量与可靠性。

要测试这些系统的性能与容量，测试工具应能针对它们的 API 生成特定协议的请求。

如果 k6 不支持你需要的协议，你可以使用（或创建）[扩展](https://grafana.com/docs/k6/latest/extensions/?pg=api-load-testing&plcmt=in-text)。k6 扩展列表很长，包括：

- Avro
- ZeroMQ
- Ethereum
- STOMP
- MLLP
- NATS

你可以在[我们的文档](https://grafana.com/docs/k6/latest/extensions/explore/?pg=api-load-testing&plcmt=in-text)中看到 k6 扩展的完整列表。

下图把这份指南的测试设计流程串起来：

```
  ┌──────────────────────────────────────────────────────────────┐
  │  1. 确定测什么                                                │
  │     隔离 endpoint → 集成 API → 端到端流程（测试金字塔）        │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  2. 确定为什么测（决定测试类型）                                │
  │     smoke / average / stress / spike / breakpoint / soak      │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  3. 建模负载                                                   │
  │     VUs + duration / iterations   ← executor →   arrival rate │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  4. 断言：checks（功能） + thresholds（SLO，非零退出码）        │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  5. 迭代：参数化 → 错误处理 → 模块化复用 → URL 分组             │
  └──────────────────────────────────────────────────────────────┘
```

每一步都在收紧上一部的范围：先确定对象，再确定意图，然后才落到具体的负载配置与判据上。

> 💡 **译注**：VU（virtual user）与 arrival rate 是两种不同的负载模型。VU 模式控制「同时有多少人在跑脚本」，实际产生的 RPS 取决于每次迭代耗时 —— 服务变慢时 VU 模式的 RPS 会自动下降（closed model）；arrival rate 模式控制「每秒发起多少次迭代」，与服务响应快慢无关，服务变慢只会堆积等待（open model）。想验证「在固定 50 RPS 下系统是否撑得住」，必须用 `constant-arrival-rate`，否则压不出真实的过载形态。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 返回产品信息的 API 中有 99% 在 600ms 内响应
- 失败的登录请求中有 99.99% 在 1000ms 内响应
- 负载提升到每秒 300 个请求后，结果返回了 8,811 次成功请求与 7 次失败

**行文脉络**

- 确定要对 API 做负载测试的组件
- 确定 API 负载测试的目的
- 建模工作负载
- 用 checks 验证功能
- 用 thresholds 测试你的 SLO
- 负载测试脚本：需要考量的点
- 负载生成器的位置
- 辅助工具

*（本段由正文结构与核心要点自动整理。）*
