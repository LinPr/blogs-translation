# 如何用 Grafana k6 的新 scenarios API 产生恒定请求速率

> 原文标题：How to generate a constant request rate in Grafana k6 with the new scenarios API
> 原文链接：https://grafana.com/blog/how-to-generate-a-constant-request-rate-in-grafana-k6-with-the-new-scenarios-api/
> 发布日期：2020-08-11

---

## 核心要点

- k6 v0.27.0 带来新的执行引擎与一批 executor，以及新的 [scenarios](https://k6.io/docs/using-k6/scenarios) API，这是那个著名的 [#1007](https://github.com/loadimpact/k6/pull/1007) PR 攒了 1.5 年的成果。
- 恒定请求速率对应 `constant-arrival-rate` executor：它按固定速率发起 iteration，并在运行中动态增减 VU 数量去逼近目标，而不是把 VU 数钉死。
- 速率由 `rate` + `timeUnit` 定义，例如 `rate: 1000, timeUnit: '1s'` 就是 1000 iterations/s；`duration` 不含 `gracefulStop`。
- 测试中途初始化 VU 是 CPU 密集型操作，会污染结果，所以 `preAllocatedVUs` 要一次给足；不够时 k6 会一直扩到 `maxVUs` 为止。
- 结果里出现 `dropped_iterations` 就说明 VU 池仍不够或 SUT 太慢；文中示例 1000 RPS 跑 30 秒，实际 `http_reqs` 只有 29111，并产生 889 次 dropped iterations。
- `duration`、`vus`、`stages` 这三个全局选项在 scenarios API 下已被废弃，且不能与 `scenarios` 同时使用。

## 导读

这篇文章回答的是「怎么让 k6 打出稳定的 RPS，而不是一上来就几百并发把被测系统打懵」。在 v0.27.0 之前，这个需求得靠一段计算 VU 数与 sleep 时间的 JavaScript 变通代码来实现；现在只要选对 executor、把 `rate` 和 `timeUnit` 填对。读完你会拿到一份可直接跑的配置、一张把「速率—VU 池—丢弃」串起来的机制图，以及六条在写脚本时真正会踩的坑，尤其是 `dropped_iterations` 该往哪个方向排查。

---

这个 v0.27.0 版本包含了新的执行引擎和大量为特定需求量身定制的 executor。它还带来了新的 [scenarios](https://k6.io/docs/using-k6/scenarios) API，提供各种选项用来配置并建模被测系统（system under test，SUT）上的负载。这是那个著名的 [#1007](https://github.com/loadimpact/k6/pull/1007) PR 干了 1.5 年的成果 😂。

要产生恒定请求速率，我们可以用 `constant-arrival-rate` executor。这个 executor 在指定的持续时间内以固定速率启动 iteration。这样一来，k6 就能在测试运行过程中动态改变活跃 VU 的数量，目标是达到每时间单位指定的 iteration 数。本文会解释如何用这个 scenario 产生恒定请求速率。

## 用 constant-arrival-rate executor 配置 scenario

先看 k6 在描述一个使用 `constant-arrival-rate` executor 的 scenario 测试配置时会用到的几个术语：

### executor

[Executors](https://k6.io/docs/using-k6/scenarios#executors) 是 k6 执行引擎里的干活主力。每一个都以不同方式调度 VU 与 iteration，你根据想建模的流量类型挑一个来测你的服务。

### rate 与 timeUnit

k6 会尝试每隔 `timeUnit` 启动 `rate` 个 iteration。例如：

- `rate: 1, timeUnit: '1s'` 意思是「尝试每秒启动 1 个 iteration」
- `rate: 1, timeUnit: '1m'` 意思是「尝试每分钟启动 1 个 iteration」
- `rate: 90, timeUnit: '1m'` 意思是「尝试每分钟启动 90 个 iteration」，即 1.5 iterations/s，也就是每 667ms 尝试启动一个新 iteration
- `rate: 50, timeUnit: '1s'` 意思是「尝试每秒启动 50 个 iteration」，如果我们的 iteration 里只有一个请求，那就是 50 RPS，也就是每 20ms 尝试启动一个新 iteration

### duration

scenario 的总持续时间，不包含 [`gracefulStop`](https://grafana.com/docs/k6/latest/using-k6/scenarios/?pg=how-to-generate-a-constant-request-rate-in-grafana-k6-with-the-new-scenarios-api&plcmt=in-text#graceful-stop-and-ramp-down)。

### preAllocatedVUs

测试开始前预分配的 VU 数量。

### maxVUs

测试运行期间允许使用的最大 VU 数量。

这些术语合起来构成一个 [scenario](https://k6.io/docs/using-k6/scenarios)，它是测试配置 [options](https://k6.io/docs/using-k6/options) 的一部分。下面的代码片段是一个 constant-arrival-rate scenario 的例子。

在这份配置里，我们有一个名为 `constant_request_rate` 的 scenario，这个名字是唯一标识符，用来当这个 scenario 的标签。该 scenario 使用 `constant-arrival-rate` executor，执行 1 分钟。每秒（`timeUnit`）会发起 1 个 iteration（`rate`）。预分配的虚拟用户池有 20 个实例，最多可涨到 100 个，视请求数和 iteration 数而定。

请记住，测试中途初始化 VU 可能是 CPU 密集型任务，会歪曲你的测试结果。一般来说，最好让 `preAllocatedVUs` 足够跑完整个负载测试。所以，请根据测试里的请求数量和你想跑到的速率，分配更多的 VU。

```
export const options = {
  scenarios: {
    constant_request_rate: {
      executor: 'constant-arrival-rate',
      rate: 1,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
  },
};
```

## 用 constant-arrival-rate 产生恒定请求速率

在之前的一篇教程里，我们演示过如何计算恒定请求速率。现在考虑 scenarios 的工作方式，再走一遍这个流程：

假设你期望 SUT 在某个 endpoint 上扛住每秒 1000 个请求。预分配 100 个 VU（最多 200 个），可以让每个 VU 大约发 5~10 个请求（按 100~200 个 VU 算）。如果每个请求需要超过 1 秒才能完成，你最终发出的请求会比预期少（更多 `dropped_iterations`），这要么说明 SUT 有性能问题，要么说明你的期望不现实。所以要修性能问题再测一遍，或者调整 `timeUnit` 把期望降下来。

在这个 scenario 里，每个预分配的 VU 会发 10 个请求（`rate` 除以 `preAllocatedVUs`）。如果这些请求没能在 1 秒内完成——比如响应超过 1 秒才收到，或者 SUT 处理该任务超过 1 秒——k6 会增加 VU 数量来补上缺失的请求。下面这个测试每秒产生 1000 个请求、跑 30 秒，大致产生 30000 个请求，你可以在输出里的 `http_reqs` 和 `iterations` 看到。另外，k6 从 200 个 VU 的池子里只用了 148 个。

```
import http from 'k6/http';

export const options = {
  scenarios: {
    constant_request_rate: {
      executor: 'constant-arrival-rate',
      rate: 1000,
      timeUnit: '1s', // 1000 iterations per second, i.e. 1000 RPS
      duration: '30s',
      preAllocatedVUs: 100, // how large the initial pool of VUs would be
      maxVUs: 200, // if the preAllocatedVUs are not enough, we can initialize more
    },
  },
};

export default function () {
  http.get('http://test.k6.io/contacts.php');
}
```

执行该脚本的结果如下：

```
k6 run test.js

          /\      |‾‾|  /‾‾/  /‾/
     /\  /  \     |  |_/  /  / /
    /  \/    \    |      |  /  ‾‾\
   /          \   |  |‾\  \ | (_) |
  / __________ \  |__|  \__\ \___/ .io

  execution: local
     script: test.js
     output: -

  scenarios: (100.00%) 1 executors, 200 max VUs, 1m0s max duration (incl. graceful stop):
           * constant_request_rate: 1000.00 iterations/s for 30s (maxVUs: 100-200, gracefulStop: 30s)

running (0m30.2s), 000/148 VUs, 29111 complete and 0 interrupted iterations
constant_request_rate ✓ [======================================] 148/148 VUs  30s  1000 iters/s

    data_received..............: 21 MB  686 kB/s
    data_sent..................: 2.6 MB 85 kB/s
    *dropped_iterations.........: 889    29.454563/s
    http_req_blocked...........: avg=597.53µs min=1.64µs  med=7.28µs   max=152.48ms p(90)=9.42µs   p(95)=10.78µs
    http_req_connecting........: avg=561.67µs min=0s      med=0s       max=148.39ms p(90)=0s       p(95)=0s
    http_req_duration..........: avg=107.69ms min=98.75ms med=106.82ms max=156.54ms p(90)=111.73ms p(95)=116.78ms
    http_req_receiving.........: avg=155.12µs min=21.1µs  med=105.52µs max=34.21ms  p(90)=147.69µs p(95)=190.29µs
    http_req_sending...........: avg=46.98µs  min=9.81µs  med=41.19µs  max=5.85ms   p(90)=53.33µs  p(95)=67.3µs
    http_req_tls_handshaking...: avg=0s       min=0s      med=0s       max=0s       p(90)=0s       p(95)=0s
    http_req_waiting...........: avg=107.49ms min=98.62ms med=106.62ms max=156.39ms p(90)=111.52ms p(95)=116.51ms
    *http_reqs..................: 29111  964.512705/s
    iteration_duration.........: avg=108.54ms min=99.1ms  med=107.08ms max=268.68ms p(90)=112.09ms p(95)=118.96ms
    *iterations.................: 29111  964.512705/s
    vus........................: 148    min=108 max=148
    vus_max....................: 148    min=108 max=148
```

这张图把一次调度决策画清楚：

{{< figure src="/images/posts/grafana/474-how-to-generate-a-constant-request-rate-in-grafana-k6-with-the-new-scenarios-api/01-arrival-rate.svg" caption="constant-arrival-rate 的调度机制：到达计时器按 rate/timeUnit 触发，有空闲 VU 就直接复用，没有就向 maxVUs 申请扩容；两者都跟不上时该次 iteration 记为 dropped_iterations，而不是拖慢后续到达。" >}}

关键点在于：**到达速率是自变量，VU 数是因变量**。传统 `constant-vus` executor 固定并发、让速率随响应时间浮动；`constant-arrival-rate` 反过来固定速率、让并发浮动。这就是为什么它能把 SUT 压在一个明确的 RPS 上，也是为什么它更容易暴露出「服务端变慢」——慢下来不会让压力变小，只会让 VU 池被抽干。

## 注意事项

写测试脚本时还有几件事要考虑：

1. 因为 k6 会[跟随重定向](https://k6.io/docs/using-k6/options#max-redirects)，重定向次数会累加到结果输出里的总 RPS 上。如果你不想要这个效果，可以在 options 里设 `maxRedirects: 0` 全局关闭它。你也可以在 `http` 请求本身配置[最大重定向次数](https://k6.io/docs/javascript-api/k6-http/params)，它会覆盖全局的 `maxRedirects`。
2. 复杂度也会掺进来。所以要让你执行的函数保持简单，最好只发几个请求，尽量避免额外的处理或 `sleep()` 调用。
3. 你需要相当数量的 VU 才能达到预期结果，否则会遇到下面这样的警告。这种情况下，加大 `preAllocatedVUs` 和/或 `maxVUs` 即可，但请记住，你迟早会撞上跑测试那台机器的容量上限，到那时 `preAllocatedVUs` 和 `maxVUs` 都无济于事。

   ```
   WARN[0005] Insufficient VUs, reached 100 active VUs and cannot initialize more  executor=constant-arrival-rate scenario=constant_request_rate
   ```
4. 如前文结果所示，出现了 `dropped_iterations`，而 `iterations` 和 `http_reqs` 的数量低于指定速率。出现 `dropped_iterations` 意味着没有足够多的已初始化 VU 来执行部分 iteration。这个问题通常可以通过增加 `preAllocatedVUs` 解决。精确的取值需要一些试错，因为它取决于多种因素，包括 endpoint 的响应时间、网络吞吐以及其他相关延迟。
5. 测试时你可能还会遇到下面这类警告，意味着撞到了操作系统限制。可以考虑[微调操作系统](https://k6.io/docs/misc/fine-tuning-os)：

   ```
   WARN[0008] Request Failed error="Get \"http://test.k6.io/contacts.php\": dial tcp 3.227.130.174:80: socket: too many open files"
   ```
6. 注意，scenarios API 已废弃全局的 `duration`、`vus` 和 `stages` 用法，虽然它们仍然可用。这也意味着你不能把它们与 `scenarios` 一起使用。

> 💡 **译注**：第 1 条容易被忽略——k6 的结果统计里 `http_reqs` 是把重定向的每一跳都算进去的。也就是说，如果被测 endpoint 返回 302、你又在 iteration 里跟了一次跳转，那「1000 RPS」里可能有一半是打到 Location 上的，压测报告会虚高。做恒定速率压测时，通常先把 `maxRedirects` 设为 0，让每一跳都是显式的 `http.get`，这样 RPS 与你的意图才一一对应。

## 结论

在 k6 [v0.27.0](https://github.com/loadimpact/k6/blob/v0.27.0/release%20notes/v0.27.0.md) 发布之前，对产生恒定请求速率的支持是不足的。因此我们当时引入了[一个 JavaScript 变通方案](https://k6.io/blog/ref-how-to-generate-a-constant-request-rate-in-k6)，靠计算请求耗尽脚本每一轮 iteration 所需的时间来凑。到了 v0.27.0，这就不再需要了。

本文解释了 k6 如何借助新的 scenarios API 与 `constant-arrival-rate` executor 实现恒定请求速率。这个 executor 简化了代码，并提供了达成固定 RPS 的手段。这与同一篇文章的旧版本形成对比——旧版描述的是另一种方法，用公式和一些模板化的 JavaScript 代码计算 VU 数、iteration 数与持续时间，能得到几乎相同的结果。幸运的是，这个新方法按预期工作，我们再也不用任何 hack 了。

希望你喜欢这篇文章，也欢迎反馈。

---

## 总结

- **要恒定 RPS，选 executor 比算公式重要**：`constant-arrival-rate` 把「每秒启动多少次 iteration」变成声明式配置，v0.27.0 之后不必再手算 VU 与 sleep。
- **`rate` 与 `timeUnit` 是同一个量的两面**：`rate: 90, timeUnit: '1m'` 与 `rate: 1.5, timeUnit: '1s'` 等价；写成整秒还是整分只影响可读性，不影响调度。
- **`preAllocatedVUs` 是性能预算，不是上限**：中途扩容 VU 会吃 CPU 并干扰结果，所以宁可一开始多给；`maxVUs` 只是兜底，撞到它就开始丢 iteration。
- **`dropped_iterations` 是诊断信号，不是噪声**：它同时可能是「VU 池不够」「SUT 响应变慢」「OS fd 耗尽」三种原因，按这个顺序查，别一上来就狂加 VU。
- **全局 `duration` / `vus` / `stages` 与 scenarios 互斥**：混用会失效，迁移老脚本时要先把这三项从顶层 options 里摘掉。
- 一句话：恒定到达速率的价值在于「服务端变慢时压力不缩水」，而这恰恰是最接近真实用户访问模式的压法。
