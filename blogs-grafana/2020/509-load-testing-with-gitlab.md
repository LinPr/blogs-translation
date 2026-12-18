# 用 GitLab 做负载测试

> 原文标题：Load testing with GitLab
> 原文链接：https://grafana.com/blog/load-testing-with-gitlab/
> 发布日期：2020-09-28

---

## 核心要点

- 把 k6 接进 GitLab CI，性能测试就从「上线前手工跑一次」变成每次 push 都会执行的 stage。
- 卡点是 threshold：k6 结束时自己判定 SLO，不达标就以非零退出码结束，GitLab 直接把该 job 标红。
- 示例脚本用 50 个 VU 连续压 1 分钟，实测产生 1000 次迭代、约 16 req/s。
- 加一条 `http_req_duration: ['p(95)<500']` 就能把「95% 响应时间低于 500ms」写成 pass/fail 条件。
- 本地跑用 `k6 run`，需要多地域发压或压到 CI 机器扛不住时改成 `k6 cloud`，靠 `K6_CLOUD_TOKEN` 与 `K6_CLOUD_PROJECT_ID` 两个 CI 变量认证。
- 夜间压测用 GitLab 的 pipeline schedules，cron 值 `0 0 * * *` 表示每天零点触发，时间按 UTC 算。

## 导读

这篇教程回答的是「性能测试怎么才能不靠人自觉」。做法是把 k6 脚本、阈值和 `.gitlab-ci.yml` 一起放进仓库，让 push 触发流水线，让 threshold 决定这一步是红是绿——性能回归因此和单元测试失败一样在合并前暴露。读完你能拿到一份可直接套用的 `.gitlab-ci.yml`、一段加好阈值的 k6 脚本，以及从本地执行切到 Grafana Cloud k6 需要改的几行配置。文末还给了夜间定时压测的配置路径。

---

把性能测试集成进 CI 流水线，你就能更早发现性能问题，向生产环境交付更稳定、更高性能的应用。本教程将带你走一遍如何用 Grafana k6 把性能测试接进 GitLab 环境。

你会学到：如何把 k6 的[负载测试](https://grafana.com/load-testing/?pg=load-testing-with-gitlab&plcmt=in-text)集成进 GitLab、如何更早发现性能问题，以及在不同场景下该选哪种实现路径。

## 前置条件

- [k6](https://k6.io/open-source)，一款开源负载测试工具，用于测试 API、微服务和网站的性能。
- [GitLab](https://about.gitlab.com/)，一个完整的 DevOps 平台，包含 CI/CD 工具链以及许多其他功能。

*本教程中的示例可以在[这里](https://gitlab.com/loadimpact/k6-gitlab-example)找到。*

## 编写性能测试脚本

为了演示，我们为[示例 API](http://test.k6.io/)写一个简单的 k6 测试。你可以随意把它换成任何你想测试的 API 端点。

下面的测试会以 50 个 VU（virtual user，虚拟用户）持续运行一分钟。在这段时间里，每个 VU 发起一次请求、休眠 3 秒，然后重新开始。

```javascript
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

你可以用下面的命令在本地运行这个测试。请先确保已经[安装 k6](https://grafana.com/docs/k6/latest/get-started/installation/?pg=load-testing-with-gitlab&plcmt=in-text)。

```bash
k6 run performance-test.js
```

输出如下：

```
          /\      |‾‾|  /‾‾/  /‾/
     /\  /  \     |  |_/  /  / /
    /  \/    \    |      |  /  ‾‾\
   /          \   |  |‾\  \ | (_) |
  / __________ \  |__|  \__\ \___/ .io

  execution: local
     script: performance-test.js
     output: -

  scenarios: (100.00%) 1 executors, 50 max VUs, 1m30s max duration (incl. graceful stop):
           * default: 50 looping VUs for 1m0s (gracefulStop: 30s)

running (1m02.5s), 00/50 VUs, 1000 complete and 0 interrupted iterations
default ✓ [======================================] 50 VUs  1m0s

    data_received..............: 711 kB 11 kB/s
    data_sent..................: 88 kB  1.4 kB/s
    http_req_blocked...........: avg=8.97ms   min=1.37µs   med=2.77µs   max=186.58ms p(90)=9.39µs   p(95)=8.85ms
    http_req_connecting........: avg=5.44ms   min=0s       med=0s       max=115.8ms  p(90)=0s       p(95)=5.16ms
    http_req_duration..........: avg=109.39ms min=100.73ms med=108.59ms max=148.3ms  p(90)=114.59ms p(95)=119.62ms
    http_req_receiving.........: avg=55.89µs  min=16.15µs  med=37.92µs  max=9.67ms   p(90)=80.07µs  p(95)=100.34µs
    http_req_sending...........: avg=15.69µs  min=4.94µs   med=10.05µs  max=109.1µs  p(90)=30.32µs  p(95)=45.83µs
    http_req_tls_handshaking...: avg=0s       min=0s       med=0s       max=0s       p(90)=0s       p(95)=0s
    http_req_waiting...........: avg=109.31ms min=100.69ms med=108.49ms max=148.22ms p(90)=114.54ms p(95)=119.56ms
    http_reqs..................: 1000   15.987698/s
    iteration_duration.........: avg=3.11s    min=3.1s     med=3.1s     max=3.3s     p(90)=3.12s    p(95)=3.15s
    iterations.................: 1000   15.987698/s
    vus........................: 50     min=50 max=50
    vus_max....................: 50     min=50 max=50
```

## 配置阈值

这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=load-testing-with-gitlab&plcmt=in-text)的下一步，是为应用的性能设定**服务等级目标（SLO）**。SLO 是保证系统和应用可靠性的关键一环。如果你目前还没有定义任何 SLA 或 SLO，现在正是开始考虑需求的好时机。

然后你可以在测试脚本里用 [thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=load-testing-with-gitlab&plcmt=in-text) 把 SLO 配成 **pass/fail 判据**。k6 会在测试执行期间评估这些阈值，并把结果告诉你。

如果测试中某条阈值不达标，k6 会以非零退出码结束，这就等于告诉 CI 工具：**这一步失败了**。

现在，我们给前面的脚本加一条阈值，用来校验响应时间的第 95 百分位低于 500ms。改动之后脚本长这样：

```javascript
import { sleep } from 'k6';
import http from 'k6/http';

export const options = {
  duration: '1m',
  vus: 50,
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95 percent of response times must be below 500ms
  },
};

export default function () {
  http.get('http://test.k6.io/contacts.php');
  sleep(3);
}
```

> 💡 **译注**：threshold 是 k6 能被塞进 CI 的根本原因。传统压测工具只负责施加压力和出报告，判断「这次结果算不算通过」要靠人看图表；k6 把这条判断写成脚本里的声明式表达式，在跑完时求值，不满足就让进程以非零码退出。于是 CI 系统不需要任何 k6 专用插件，只要看退出码就能决定流水线红绿——压测因此和单元测试变成同一类东西：可自动判定、可阻断合并。

阈值是一个很强大的特性，它提供一套灵活的 API，让你在同一次测试运行里定义各种 pass/fail 判据。例如：

- 第 99 百分位响应时间必须低于 700 ms。
- 第 95 百分位响应时间必须低于 400 ms。
- 失败请求不超过 1%。
- 响应内容正确率必须高于 95%。
- 你自己定义用于 pass/fail 判据（SLO）的条件。

## 配置 GitLab CI

在你的项目文件夹根目录下，创建一个名为 `.gitlab-ci.yml` 的文件。这个配置文件会让 CI 在检测到向远端仓库 push 时触发构建。想了解更多，可以看这篇教程：[GitLab CI/CD 入门](https://docs.gitlab.com/ee/ci/quick_start/)。

```yaml
stages:
  - build
  - deploy
  - loadtest-local

image:
  name: ubuntu:latest

build:
  stage: build
  script:
    - echo "building my application in ubuntu container..."

deploy:
  stage: deploy
  script:
    - echo "deploying my application in ubuntu container..."

loadtest-local:
  image:
    name: grafana/k6:latest
    entrypoint: ['']
  stage: loadtest-local
  script:
    - echo "executing local k6 in k6 container..."
    - k6 run ./loadtests/performance-test.js
```

注意上面的配置里我们用了 [k6 Docker 镜像](https://hub.docker.com/r/grafana/k6)。想了解其他安装方式，可以看 [k6 安装文档](https://grafana.com/docs/k6/latest/get-started/installation/?pg=load-testing-with-gitlab&plcmt=in-text)。

最终你的仓库结构应该像下面这样。你也可以直接 fork [k6-gitlab-example](https://gitlab.com/loadimpact/k6-gitlab-example) 仓库。

下图是四个 stage 的推进顺序，架构上与 [Jenkins 版教程](https://grafana.com/blog/load-testing-with-jenkins/?pg=load-testing-with-gitlab&plcmt=in-text)完全一致，只是把编排器换成了 GitLab：

![GitLab CI 里的四个 stage：应用构建、部署、本地 k6 压测、云端 k6 压测；压测阶段用 grafana/k6 镜像，脚本与阈值随仓库一起版本化。](/images/posts/grafana/509-load-testing-with-gitlab/01-ci-pipeline.svg)

然后点击侧边栏菜单的 `Build -> Jobs` 部分。

在这个页面上，你会看到已启动的 job 正在运行。点击具体的 job 可以观察测试运行，结束后查看结果。下面是成功执行的 job。

## 运行云端测试

把 k6 测试接入 CI 流程有两种常见方式：

- `k6 run`：在 CI 服务器上本地运行测试。
- `k6 cloud`：从 Grafana Cloud k6 上、从一个或多个地理位置运行测试。

以下这些常见情况，你可能会想触发云端测试：

- 你想从一个或多个地理位置（[load zone](https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/load-zones/?pg=load-testing-with-gitlab&plcmt=in-text)）运行测试。
- 你想跑一个高负载测试，需要的算力超过 CI 服务器能提供的量。

如果其中任何一条符合你的需求，那么云端测试就是你的选择。

> 在开始配置 GitLab 之前，最好先熟悉一下云端执行的工作方式，我们建议你先试试**从自己的机器上触发一次云端测试**。
>
> *参考[从 CLI 运行云端测试](https://grafana.com/docs/grafana-cloud/k6/get-started/run-cloud-tests-from-the-cli/?pg=load-testing-with-gitlab&plcmt=in-text)这份指南，了解如何把测试负载分发到多个地理位置，以及云端执行的更多信息。*

两种方式的分工可以用一张图说清：

![`k6 run` 与 `k6 cloud` 的分工：前者受限于 CI runner 的规格与单点发压，后者把负载交给 Grafana Cloud k6，可跨 load zone 发压，结果页由作业日志里的 URL 给出。](/images/posts/grafana/509-load-testing-with-gitlab/02-local-vs-cloud.svg)

接下来，我们演示如何从 GitLab CI 触发云端测试。如果你还没有 [Grafana Cloud](https://grafana.com/products/cloud/k6/?src=k6io&pg=load-testing-with-gitlab&plcmt=in-text) 账号，可以[现在注册一个免费账号](https://grafana.com/auth/sign-up/create-user?src=k6io&pg=load-testing-with-gitlab&plcmt=in-text)。之后复制你的 [token](https://grafana.com/docs/grafana-cloud/k6/author-run/tokens-and-cli-authentication/?pg=load-testing-with-gitlab&plcmt=in-text)。你还需要把 project ID 设置为环境变量。project ID 会显示在[项目页](https://grafana.com/docs/grafana-cloud/k6/projects-and-users/projects/?pg=load-testing-with-gitlab&plcmt=in-text)的项目名下方。

导航到 GitLab 仓库的 `Settings -> CI/CD` 并展开变量（variables）。GitLab 运行 job 时，`K6_CLOUD_TOKEN` 环境变量会自动帮你完成云端服务的认证。你还需要把 `K6_CLOUD_PROJECT_ID` 设成你的 project ID。具体操作可以参考[在 UI 中定义自定义 CI/CD 变量](https://docs.gitlab.com/ee/ci/variables/#define-a-cicd-variable-in-the-ui)这份指南。

如果你要跑示例的分支没有受保护，记得取消勾选 `Protect variable` 这个标志。

现在你需要更新之前的 `.gitlab-ci.yml`。大致改成这样：

```yaml
stages:
  - build
  - deploy
  - loadtest-local
  - loadtest-cloud

image:
  name: ubuntu:latest

build:
  stage: build
  script:
    - echo "building my application in ubuntu container..."

deploy:
  stage: deploy
  script:
    - echo "deploying my application in ubuntu container..."

loadtest-local:
  image:
    name: grafana/k6:latest
    entrypoint: ['']
  stage: loadtest-local
  script:
    - echo "executing local k6 in k6 container..."
    - k6 run ./loadtests/performance-test.js

loadtest-cloud:
  image:
    name: grafana/k6:latest
    entrypoint: ['']
  stage: loadtest-cloud
  script:
    - echo "executing cloud k6 in k6 container..."
    - k6 cloud ./loadtests/performance-test.js
```

与之前的配置相比，改动是新增了一个 `loadtest-cloud` stage，用 `k6 cloud` 命令触发云端测试。

做完之后，我们就可以把 `.gitlab-ci.yml` 里的改动 push 到 GitLab 仓库。这会触发 GitLab CI 构建新的 job。一切顺利的话，你应该能在 GitLab 的 jobs 页面看到下面这样的界面。

有件事需要知道：GitLab CI 会打印 k6 命令的输出，而在运行云端测试时，k6 会打印出 **Grafana Cloud k6 里测试结果的 URL**。你可以打开这个 URL 查看云端测试的结果。

## 夜间定时触发

在用户不访问被测系统的时段跑一些性能测试是很常见的做法。例如，这有助于把较大的测试与其他类型的测试隔离开，或者定期生成性能报告。

要配置在指定日期或夜间的指定时间运行的定时构建，按下面几步操作：

1. 进入你仓库的 `Build -> Pipeline schedules` 部分。
2. 点击 New schedule 并进行配置。
3. 在希望触发 job 的时间处填入一个 [cron 风格的值](https://www.adminschoice.com/crontab-quick-reference)。
4. 点击 `Save pipeline schedule`。

例如，要每天午夜触发一次构建，cron 值写 `0 0 * * *` 就够了。下面的截图展示了同样的配置，这个例子里用的是 UTC 时区。

这就是你保存好的 job 计划。你可以点击 ▶️ 按钮来测试它。

想进一步了解 GitLab pipeline schedules，推荐阅读 [pipeline schedules](https://docs.gitlab.com/ce/ci/pipelines/schedules.html) 文档。

希望你喜欢这篇文章。我们很乐意听到你的反馈。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费额度和覆盖各种使用场景的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

## 总结

- **CI 里跑压测的收益在「自动判定」，不在「自动执行」**：脚本在任何机器上都能手工跑；只有把 SLO 写成 threshold，失败才会变成退出码，才真正挡住坏代码。
- **本地执行是默认选项，云端执行是算力与地域的补充**：`k6 run` 够用就别引入云端依赖；一旦需要多 load zone 或超过 runner 规格的负载，再切 `k6 cloud`。
- **两个 CI 变量是云端模式的全部认证面**：`K6_CLOUD_TOKEN` 负责身份，`K6_CLOUD_PROJECT_ID` 决定结果落到哪个项目；分支未受保护时必须取消 `Protect variable`，否则变量注入为空。
- **夜间压测靠 pipeline schedules，不是靠人工值守**：cron 值 `0 0 * * *` 即可，但时区按 UTC 算，排期前先确认业务低峰是不是真的对应这个点。
- **容易踩的坑**：示例里两个压测 stage 串行，云端测试会排在本地测试之后；如果只想要其中一种，记得把另一个 stage 从 `stages` 列表里摘掉，否则每次都多跑一遍。
- 一句话：把 k6 脚本和阈值当成单元测试来管，性能问题就会在合并前而不是在大促时出现。
