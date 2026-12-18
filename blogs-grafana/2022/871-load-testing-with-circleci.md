# 用 CircleCI 做负载测试

> 原文标题：Load testing with CircleCI
> 原文链接：https://grafana.com/blog/load-testing-with-circleci/
> 发布日期：2022-03-07

---

## 核心要点

- 把 k6 负载测试接进 CircleCI 流水线，性能回归会在合并前就被拦住，而不是等到上线后由用户发现。
- 一个可用的 k6 脚本不到 20 行：50 个 VU 持续跑 1 分钟，每个 VU 发一个请求、`sleep(3)` 后重来。
- 把 SLO 写成 `thresholds`（如 `p(95)<500`、`rate<0.01`），阈值不达标时 k6 以非零退出码结束，CI 就自动判定该步骤失败——这是整个集成能"卡住"坏代码的机制。
- CircleCI 侧只需 `grafana/k6@1.1.3` orb 加 6 行 YAML；再加 `cloud: true` 和 `K6_CLOUD_TOKEN`，同一份配置就切到 Grafana Cloud k6 的多地域压测。
- `--out json=full.json` 能留下全部原始指标点但体积可能极大；日常更推荐用 `handleSummary` 回调输出 `summary.json` 存成 artifact。
- 夜间构建用 cron `0 0 * * *` 挂在 workflow 上；需要 xk6 扩展时，自由用 Docker 镜像带上自定义 k6 二进制再在 CI 中执行。

## 导读

CI 里跑单元测试已经是默认动作，但「这次改动会不会让接口慢一倍」通常没人自动检查。这篇教程把 k6 的负载测试塞进 CircleCI：先写脚本、再用 threshold 把 SLO 变成 pass/fail 判据、然后用 orb 把执行封装成几行 YAML，最后分别覆盖本地执行、Grafana Cloud 云端压测、夜间定时构建、结果归档和 xk6 扩展五条支路。读完之后你能拿到一套可以直接抄进自己仓库的 `.circleci/config.yml`，以及一条重要的设计原则——测试的「失败」必须表达成非零退出码，否则 CI 不会帮你拦人。

---

把负载测试集成进 CI 流水线，你就能更早发现性能问题，把可靠的应用程序交付到生产环境。

在这个负载测试示例中，我们来看如何把 Grafana k6 测试集成到 CircleCI。

## 前置条件

- [k6](https://k6.io/open-source)：一款开源的[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=load-testing-with-circleci&plcmt=in-text)，用来测试网站、API、微服务与系统基础设施的性能和可靠性。
- [CircleCI](https://circleci.com/)：一款持续集成与交付工具，用来把你的开发流程自动化。

本教程里的示例都能在[这里](https://github.com/grafana/k6-example-circleci-orb)找到。为了获得最好的体验，你可以把仓库克隆下来并执行这些测试。

## 编写你的性能测试脚本

为了本教程，我们会为[演示 API](http://test.k6.io/) 写一个简单的 k6 测试。你可以随意把它换成任何你想测试的 API 端点。

下面的测试会以 50 个 VU（virtual user，虚拟用户）连续运行一分钟。在这段时间里，每个 VU 会生成一个请求、sleep 3 秒，然后重新开始。

```js
import { sleep } from 'k6';
import http from 'k6/http';

export const options = {
  duration: '1m',
  vus: 50,
};

export default function () {
  http.get('http://test.k6.io/contacts.php');
  sleep(3);
}
```

你可以用下面的命令在本地运行这个测试。只是记得先[安装 k6](https://grafana.com/docs/k6/latest/get-started/installation/?pg=load-testing-with-circleci&plcmt=in-text)。

```
k6 run loadtests/performance-test.js
```

它会产生如下输出：

```
          /\      |‾‾|  /‾‾/  /‾/
     /\  /  \     |  |_/  /  / /
    /  \/    \    |      |  /  ‾‾\
   /          \   |  |‾\  \ | (_) |
  / __________ \  |__|  \__\ \___/ .io

 execution: local
     script: loadtests/performance-test.js
     output: -

  scenarios: (100.00%) 1 scenario, 5 max VUs, 1m0s max duration (incl. graceful stop):
           * default: 10 iterations shared among 5 VUs (maxDuration: 30s, gracefulStop: 30s)

running (0m08.3s), 0/5 VUs, 10 complete and 0 interrupted iterations
default ✓ [======================================] 5 VUs  08.3s/30s  10/10 shared iters

     data_received..................: 38 kB  4.5 kB/s
     data_sent......................: 4.5 kB 539 B/s
     http_req_blocked...............: avg=324.38ms min=2µs      med=262.65ms max=778.11ms p(90)=774.24ms p(95)=774.82ms
     http_req_connecting............: avg=128.05ms min=0s       med=126.67ms max=260.87ms p(90)=257.26ms p(95)=260.71ms
     http_req_duration..............: avg=256.13ms min=254.08ms med=255.47ms max=259.89ms p(90)=259ms    p(95)=259.66ms
       { expected_response:true }...: avg=256.13ms min=254.08ms med=255.47ms max=259.89ms p(90)=259ms    p(95)=259.66ms
     http_req_failed................: 0.00%  ✓ 0        ✗ 20
     http_req_receiving.............: avg=63µs     min=23µs     med=51µs     max=127µs    p(90)=106.8µs  p(95)=114.65µs
     http_req_sending...............: avg=34.4µs   min=9µs      med=27µs     max=106µs    p(90)=76.4µs   p(95)=81.3µs
     http_req_tls_handshaking.......: avg=128.65ms min=0s       med=0s       max=523.58ms p(90)=514.07ms p(95)=517.57ms
     http_req_waiting...............: avg=256.03ms min=253.93ms med=255.37ms max=259.8ms  p(90)=258.87ms p(95)=259.59ms
     http_reqs......................: 20     2.401546/s
     iteration_duration.............: avg=4.16s    min=3.51s    med=4.15s    max=4.81s    p(90)=4.81s    p(95)=4.81s
     iterations.....................: 10     1.200773/s
     vus............................: 5      min=5      max=5
     vus_max........................: 5      min=5      max=5
```

## 配置阈值

下一步是为你的应用性能加上服务等级目标（SLO）。SLO 是确保系统与应用可靠性的关键一环。如果你目前还没有定义任何 SLA 或 SLO，现在正是开始考虑你的需求的好时机。

然后你就可以在测试脚本里用 [thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=load-testing-with-circleci&plcmt=in-text) 把你的 SLO 配成通过/失败判据。k6 会在测试执行过程中评估这些阈值，并把结果告诉你。

如果测试里的某个阈值没有达标，k6 会以非零退出码结束，这就把「该步骤失败」传达给了 CI 工具。

现在给之前的脚本加上两个阈值，用来验证 95 分位响应时间低于 500ms、错误率低于 1%。改完之后脚本如下：

```js
import { sleep } from 'k6';
import http from 'k6/http';

export const options = {
  duration: '1m',
  vus: 50,
  thresholds: {
    http_req_failed: ['rate<0.01'], // http errors should be less than 1%
    http_req_duration: ['p(95)<500'], // 95 percent of response times must be below 500ms
  },
};

export default function () {
  http.get('http://test.k6.io/contacts.php');
  sleep(3);
}
```

阈值是个很强的能力，它提供一套灵活的 API，让你在同一次测试运行里定义各种类型的通过/失败判据。例如：

- 99 分位响应时间必须低于 700 ms。
- 95 分位响应时间必须低于 400 ms。
- 失败请求不超过 1%。
- 响应内容在 95% 以上的时间里必须是正确的。
- 你自己定义的通过/失败判据（SLO）。

> 💡 **译注**：这里的关键不是「k6 能算 p95」，而是它把**判定结果**编码进了进程退出码。CI 天生只认两件事：命令有没有成功退出、产物落在哪里。把 SLO 写成 threshold 之后，性能回归就和编译错误一样，变成一个能让流水线变红的信号——如果只把指标推到 dashboard 上等人去看，它永远拦不住任何一次合并。

## CircleCI 流水线配置

配置一个 CircleCI 流水线去拉取仓库的变更，分两步：

1. 建一个仓库，里面放 `.circleci/config.yml` 配置、k6 负载测试脚本和相关文件。
2. 把这个项目（仓库）加到 CircleCI，让它拉取仓库的最新变更并执行你的测试。

整条路径上没有额外的调度层：一次 push 触发流水线，流水线读配置文件，配置里指定的 orb 负责把 k6 拉起来，而 k6 的退出码就是流水线这一步的结论。

![一次 push 到一次测试判定的完整路径：CircleCI 读 .circleci/config.yml，由 grafana/k6 orb 执行脚本；加 cloud: true 即改为在 Grafana Cloud k6 上发压。](/images/posts/grafana/871-load-testing-with-circleci/01-pipeline.svg)

### 搭建仓库

在项目根目录下建一个名为 `.circleci` 的文件夹，在这个文件夹里建一个名为 `config.yml` 的配置文件。只要检测到向远端仓库的推送，这个文件就会触发 CI 构建。想了解更多，可以看这些链接：

- [示例 config.yml 文件](https://circleci.com/docs/2.0/sample-config/)
- [配置 CircleCI](https://circleci.com/docs/2.0/configuration-reference/)

接着把下面这段 YAML 加进你的 `config.yml`。这个配置文件做的是：

- 使用 [grafana/k6 orb](https://circleci.com/developer/orbs/orb/grafana/k6)，它把全部测试执行逻辑都封装好了。
- 用你传给这个 job 里 `script` 的性能测试脚本运行 k6。

```yaml
version: 2.1
orbs:
  grafana: grafana/k6@1.1.3
workflows:
  load_test:
    jobs:
      - grafana/k6:
          script: loadtests/performance-test.js
```

> 💡 **译注**：原文这段配置在页面上是以行内文本形式挤在一行里显示的（排版问题），这里按 YAML 的层级把它还原成缩进块，字段内容与原文一致。`workflows.load_test.jobs` 下的 `- grafana/k6:` 就是 orb 提供的 job 类型，`script:` 是传给它的参数——这也是后面加 `cloud: true` 时不用改结构的原因。

> 注意：CircleCI 的 orb 是一个可复用的 YAML 配置包，它把重复出现的配置片段压缩成一行代码。在上面的例子里，orb 是 `grafana/k6@1.1.3`，这个 orb 会规定我们的配置文件要按哪些测试步骤执行负载测试。请使用最新的 orb 版本。

### 添加项目并运行测试

要为你的仓库启用 CircleCI 构建，点 **[「Add Project」](https://circleci.com/docs/2.0/project-build/#adding-projects)** 按钮。一切就绪之后，到[控制台](https://app.circleci.com/dashboard)看刚才那次由推送变更到 GitHub 所触发的构建。你可能会在 pipeline 页面顶部看到它：

![CircleCI 成功执行一次性能测试](https://a-us.storyblok.com/f/1022730/b64a7ee3ab/circleci-successful-execution.png)

在这个页面上你的构建正在运行。点一下具体的构建步骤，也就是高亮显示的 `grafana/k6`，就能看到测试在跑，并在结束后看到结果。下面是一个成功构建的构建页面：

![CircleCI 成功构建，其中包含性能测试](https://a-us.storyblok.com/f/1022730/9f47572e5e/successful-build.png)

## 运行 Grafana Cloud 测试

在 CI 流程中运行 k6 测试，常见的有两种方式：

- `k6 run`：在 CI 服务器上本地跑一个测试。
- `k6 cloud`：在一个或多个地理位置，用 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=load-testing-with-circleci&plcmt=in-text) 跑一个测试。

下面这些常见情况，你可能会想触发云端测试：

- 你想从一个或多个地理位置（[load zone](https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/load-zones/?pg=load-testing-with-circleci&plcmt=in-text)）运行测试。
- 你想跑一个高负载测试，而它需要的算力超过了 CI 服务器能提供的资源。

只要其中任一条符合你的需求，那跑云端测试就是你的正确选择。

> 在开始配置 CircleCI 之前，先熟悉一下云端执行是怎么工作的比较好——我们建议你先在自己机器上试着触发一次**云端测试**。看看[从 CLI 运行云端测试](https://grafana.com/docs/grafana-cloud/k6/get-started/run-cloud-tests-from-the-cli/?pg=load-testing-with-circleci&plcmt=in-text)这份指南，了解如何把测试负载分散到多个地理位置，以及云端执行的更多信息。

现在我们演示怎么从 CircleCI 触发云端测试。如果你还没有 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=load-testing-with-circleci&plcmt=in-text) 账号，先[注册一个试用账号](https://grafana.com/auth/sign-up/create-user?src=k6io&pg=load-testing-with-circleci&plcmt=in-text)。之后打开 [token 页面](https://grafana.com/docs/grafana-cloud/k6/author-run/tokens-and-cli-authentication/?pg=load-testing-with-circleci&plcmt=in-text)，复制你的 API token。

接着在 CircleCI 里进到项目设置，选 `Environment Variables` 页面，新增一个环境变量：

- `K6_CLOUD_TOKEN`：它的值就是我们从 Grafana Cloud k6 拿到的 API token。

![CircleCI 环境变量：k6 API token 与 k6 项目 ID](https://a-us.storyblok.com/f/1022730/3b2e048ddf/circleci-environment-variable.png)

> 如果你要在一个指定的项目里跑云端测试，需要把项目 ID 设成环境变量，或者写在 k6 脚本里。项目 ID 显示在[项目页面](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/projects/?pg=load-testing-with-circleci&plcmt=in-text)的项目名下方。

然后 `.circleci/config.yml` 应该长这样：

```yaml
version: 2.1
orbs:
  grafana: grafana/k6@1.1.3
workflows:
  load_test:
    jobs:
     - grafana/k6:
          cloud: true
          script: loadtests/performance-test.js
          arguments: --quiet
```

再强调一次，多亏了 orb 的威力，既然我们已经有一份写好的配置，只需要传入配置项 `cloud: true`，CircleCI 就会用我们在环境变量里配好的 `K6_CLOUD_TOKEN`，把 k6 的运行输出发送到 Grafana Cloud k6。

> 注意：要让 k6 orb 在 CircleCI 上跑云端配置，必须设置 `K6_CLOUD_TOKEN`。这是因为一旦配置里出现 `cloud: true`，CircleCI 就期望同时有一个有效 token，用来在 Grafana Cloud k6 上运行你的测试。

做完这些，就可以把 `.circleci/config.yml` 里的改动推送到 GitHub 仓库了。这会触发 CircleCI 用新的配置文件构建新的流水线。提醒一句：为了让仓库保持整洁，我们建了一个名为 `cloud-example` 的目录，放在克隆下来的仓库里，里面装着跑云端测试的 CircleCI 配置文件。

![CircleCI job 正在运行 k6 云端测试](https://a-us.storyblok.com/f/1022730/ea326b4c10/cloud-execution.png)

有一点很重要：CircleCI 会打印 k6 命令的输出，而跑云端测试时，k6 会打印 Grafana Cloud k6 里测试结果的 URL，也就是上面截图里高亮出来的那行。你可以打开这个 URL，看云端测试的结果。

我们建议你在前面那一步就把性能阈值定义在 k6 测试里。如果你的阈值配得得当、测试也通过了，那就没什么可担心的。但测试失败的时候，你会想知道为什么。这种情况下，打开云端测试的 URL 去分析测试结果，云端服务的结果能帮你快速找到失败的原因。

![Grafana Cloud k6 的结果](https://a-us.storyblok.com/f/1022730/772703b125/screenshot-grafana-cloud-results-performance-overview.png)

## 夜间构建

在用户不访问被测系统的时候，把一些性能测试安排在夜间跑是常见做法。比如你可能是想把更大的测试与其他类型的测试隔离开，或者想周期性地生成性能报告。下面是配置一个每天 UTC 零点执行的定时夜间构建的第一个例子。

```yaml
version: 2.1
orbs:
grafana: grafana/k6@1.1.3
workflows:
 load_test:
  jobs:
    - k6io/test:
        script: loadtests/performance-test.js
 nightly:
   triggers:
     - schedule:
         cron: "0 0 * * *"
         filters:
           branches:
             only:
               - master
   jobs:
     - k6io/test
```

这个例子用 [crontab 语法](https://www.adminschoice.com/crontab-quick-reference)来安排执行。想了解更多，推荐读一下[「调度一个 CircleCI workflow」](https://circleci.com/docs/2.0/workflows/#scheduling-a-workflow)这份指南。

## 把测试结果存成 artifact

### 用 JSON 输出保存时间序列数据

我们可以把 k6 的结果作为 [artifact](https://circleci.com/docs/2.0/artifacts/) 存进 CircleCI，方便日后查看。

这段 CircleCI 配置演示了怎么配合 [JSON 输出](https://grafana.com/docs/k6/latest/results-output/real-time/json/?pg=load-testing-with-circleci&plcmt=in-text)和 [k6 Docker 镜像](https://hub.docker.com/r/grafana/k6/)来做这件事。

```yaml
version: 2.1
orbs:
grafana: grafana/k6@1.1.3
workflows:
load_test:
  jobs:
   - grafana/k6:
        script: loadtests/performance-test.js --out json=full.json > /tmp/artifacts
```

在上面的片段里，我们用 `> /tmp/artifacts` 把输出定义到 CircleCI artifact，CircleCI 会把它理解为 orb 里用来存放 artifact 的卷。

`full.json` 会提供 k6 采集到的所有指标点，文件体积可能非常大。如果你不需要处理原始数据，可以把 [k6 测试结束总结](https://grafana.com/docs/k6/latest/results-output/end-of-test/?pg=load-testing-with-circleci&plcmt=in-text)存成 CircleCI artifact。

### 用 handleSummary 回调生成测试总结

k6 也能把测试结果的总体概览（测试结束总结）写进一个自定义文件。为此我们需要导出一个 [`handleSummary`](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/?pg=load-testing-with-circleci&plcmt=in-text) 函数，如下面这段 `performance-test.js` 脚本的代码：

```js
import { sleep } from 'k6';
import http from 'k6/http';
import { textSummary } from 'https://jslib.k6.io/k6-summary/0.0.1/index.js';

export const options = {
  duration: '.5m',
  vus: 5,
  iterations: 10,
  thresholds: {
    http_req_failed: ['rate<0.01'], // http errors should be less than 1%
    http_req_duration: ['p(95)<500'], // 95 percent of response times must be below 500ms
  },
};

export default function () {
  http.get('http://test.k6.io/contacts.php');
  sleep(3);
}

export function handleSummary(data) {
  console.log('Finished executing performance tests');

  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }), // Show the text summary to stdout...
    'summary.json': JSON.stringify(data), // and a JSON with all the details...
  };
}
```

在 `handleSummary` 回调里，我们指定了 `summary.json` 文件来保存结果。要把总结结果存成 CircleCI artifact，用的命令与测试命令相同，只是定义一个输出路径，让 CircleCI 把输出文件存下来，如下所示：

```yaml
version: 2.1
orbs:
grafana: grafana/k6@1.1.3
workflows:
load_test:
  jobs:
   - grafana/k6:
        script: loadtests/performance-test.js > /tmp/artifacts
```

看执行过程，可以看到我们的 console 语句以 INFO 消息的形式出现了。我们也能验证测试执行完之后确实生成了一个 `summary.json` 文件，如下所示。更多信息可以读一读 `handleSummary` 回调函数的[文档](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/?pg=load-testing-with-circleci&plcmt=in-text)。

```
          /\      |‾‾| /‾‾/   /‾‾/
     /\  /  \     |  |/  /   /  /
    /  \/    \    |     (   /   ‾‾\
   /          \   |  |\  \ |  (‾)  |
  / __________ \  |__| \__\ \_____/ .io

  execution: local
     script: loadtests/performance-test.js
     output: -

  scenarios: (100.00%) 1 scenario, 5 max VUs, 1m0s max duration (incl. graceful stop):
           * default: 10 iterations shared among 5 VUs (maxDuration: 30s, gracefulStop: 30s)

running (0m08.3s), 0/5 VUs, 10 complete and 0 interrupted iterations
default ✓ [======================================] 5 VUs  08.3s/30s  10/10 shared iters
INFO[0009] Finished executing performance test           source=console
     data_received..................: 38 kB  4.6 kB/s
     data_sent......................: 4.5 kB 541 B/s
     http_req_blocked...............: avg=303.5ms  min=3µs      med=217.48ms max=789.17ms p(90)=774.53ms p(95)=775.94ms
     http_req_connecting............: avg=133.91ms min=0s       med=126.93ms max=280.27ms p(90)=279.69ms p(95)=279.84ms
   ✓ http_req_duration..............: avg=260.9ms  min=255.94ms med=259.92ms max=277.9ms  p(90)=262.79ms p(95)=265.19ms
       { expected_response:true }...: avg=260.9ms  min=255.94ms med=259.92ms max=277.9ms  p(90)=262.79ms p(95)=265.19ms
   ✓ http_req_failed................: 0.00%  ✓ 0       ✗ 20
     http_req_receiving.............: avg=76.65µs  min=36µs     med=68.5µs   max=144µs    p(90)=108.6µs  p(95)=115.5µs
     http_req_sending...............: avg=85.49µs  min=12µs     med=46µs     max=890µs    p(90)=87.8µs   p(95)=143.3µs
     http_req_tls_handshaking.......: avg=129.8ms  min=0s       med=0s       max=527.32ms p(90)=517.96ms p(95)=521.56ms
     http_req_waiting...............: avg=260.74ms min=255.79ms med=259.8ms  max=277.79ms p(90)=262.72ms p(95)=265.03ms
     http_reqs......................: 20     2.40916/s
     iteration_duration.............: avg=4.13s    min=3.51s    med=4.13s    max=4.75s    p(90)=4.73s    p(95)=4.74s
     iterations.....................: 10     1.20458/s
     vus............................: 5      min=5     max=5
     vus_max........................: 5      min=5     max=5
```

![CircleCI 集成，带性能测试报告](https://a-us.storyblok.com/f/1022730/1267172e05/handle-summary-function.png)

观察一下，可以验证 `summary.json` 是 k6 用来生成测试结束总结报告的所有数据的概览，包括采集到的指标、测试执行状态，以及测试配置。

## 运行 k6 扩展

[k6 扩展](https://grafana.com/docs/k6/latest/extensions/?pg=load-testing-with-circleci&plcmt=in-text)让用户能用基于 Go 的 k6 扩展来拓展 k6 的用法，这些扩展随后可以作为 js 模块被 import 进来。有了扩展，我们不仅能在 k6 之上构建功能，还为把 k6 拓展到自定义需求打开了无限可能。

这一节里，我们会搭一个 Docker 环境来运行我们的 k6 扩展。我们这里用一个简单的扩展 `xk6-counter`，用下面的片段在 Docker 里把它搭起来。

```dockerfile
FROM golang:1.17-alpine as builder
WORKDIR $GOPATH/src/go.k6.io/k6
ADD . .
RUN apk --no-cache add git
RUN go install go.k6.io/xk6/cmd/xk6@latest
RUN xk6 build --with github.com/mstoykov/xk6-counter=. --output /tmp/k6

FROM alpine:3.14
RUN apk add --no-cache ca-certificates && \
    adduser -D -u 12345 -g 12345 k6
COPY --from=builder /tmp/k6 /usr/bin/k6

USER 12345
WORKDIR /home/k6
ENTRYPOINT ["k6"]
```

我们还会在根目录放一个 `counter.js` 文件，用它演示我们如何通过扩展来拓展 k6。

要用扩展执行测试，我们会写一个 docker-compose 文件——因为上面那段只会构建镜像，不会执行测试。为了本教程，我们把镜像构建为 `xk6-counter:latest`。做完之后，就可以在 docker-compose 文件里用这个镜像，运行根目录下 loadtests 文件夹里的 `counter.js`，如下所示：

```yaml
version: '3.4'
services:
 k6:
   build: .
   image: k6-example-circleci-orb
   command: run /loadtests/counter.js
   volumes:
     - ./loadtests:/loadtests
```

上面的片段也能在克隆下来的仓库里的 `docker-compose.yml` 中找到，用下面的命令执行：

```
docker-compose run k6
```

这个命令应该会执行 `counter.js`，它会用到 [xk6 counter 扩展](https://github.com/mstoykov/xk6-counter)。上面的 Dockerfile 与 docker-compose 文件可以用来执行其他扩展，而且只应该作为模板使用。

要在 CircleCI 上用扩展执行测试，我们会先把自己的 Docker 镜像推到 [Docker Hub](https://docs.docker.com/engine/reference/commandline/push/)，然后在 CircleCI 里执行测试时用那个镜像。之后就能用这个镜像执行测试，如下面的片段所示：

```yaml
version: 2
jobs:
  test:
    docker:
      - image: your_org/your_image_name  # You can rebuild this image and push it to your docker hub account
    steps:
      - checkout
      - setup_remote_docker:
          version: 19.03.13
      - run:
        name: Execute tests on the docker image
        command: k6 run loadtests/counter.js
workflows:
  build-master:
    jobs:
      - test
```

## 结论

这篇教程里，我们学会了如何执行一个基础的 k6 测试、如何把 k6 与 CircleCI 集成并在 CI 平台上执行测试、如何执行云端测试，以及如何用 xk6 执行 k6 扩展。我们还学会了怎么使用其他工作流，比如夜间构建，以及用 summary flag 或新的 k6 `handleSummary` 回调选项来输出结果。以上都覆盖到了，希望你喜欢读这篇文章，就像我们喜欢写它一样。我们也很乐意听到你的反馈。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)** 是上手 Grafana k6 与性能测试最省事的方式。我们有一个慷慨的永久免费套餐，以及适合每种用例的方案。**[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

## 总结

- 整条链路的接缝只有一个：`thresholds` 不达标 → 非零退出码 → CI 步骤失败。所有 YAML 配置都是为了让这个信号能顺利传出去。
- orb 把「装 k6、跑脚本、判定阈值」封进 `grafana/k6@1.1.3`，本地执行、云端执行、存 artifact 都只是往同一个 job 上加参数（`cloud: true`、`> /tmp/artifacts`）。
- 本地 `k6 run` 与云端 `k6 cloud` 的差别只在压测发起点：前者受 CI 机器算力与单点网络限制，后者能跨 load zone 施压，但要配 `K6_CLOUD_TOKEN`，令牌缺失会直接失败。
- 结果归档要在「全量」与「可读」之间取舍：`full.json` 保留每个指标点、体积可能失控；`summary.json` 只留汇总，足够做趋势对比。
- 需要协议级扩展（自定义指标、私有协议）时才动 xk6：用 Dockerfile 里 `xk6 build` 出带扩展的二进制，推镜像后在 CI 里 `k6 run`，别指望 orb 帮你编译。
- 容易踩的坑：夜间构建的 cron 跑在默认分支过滤（`master`）上，分支改名后定时任务会静默不触发。
