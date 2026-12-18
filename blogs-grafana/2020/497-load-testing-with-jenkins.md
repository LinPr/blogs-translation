# 用 Jenkins 做负载测试

> 原文标题：Load testing with Jenkins
> 原文链接：https://grafana.com/blog/load-testing-with-jenkins/
> 发布日期：2020-09-14

---

## 核心要点

- 把 k6 接进 Jenkins Pipeline，性能测试就从「上线前找个人跑一次」变成每次 push 都会执行的一道 CI 卡点。
- 关键在于 threshold：k6 在测试结束时自己判定 SLO，不达标就以非零退出码结束，Jenkins 直接把这一步标红。
- 示例脚本是 50 个 VU 连续压 1 分钟，实测产生 1000 次迭代、约 16 req/s；加上 `p(95)<500` 这条阈值就能卡住响应时间。
- 本地跑用 `k6 run`，要多地域发压或压到 CI 机器扛不住时改用 `k6 cloud run`，只需换命令并注入 `K6_API_TOKEN` 与 `K6_CLOUD_PROJECT_ID`。
- 夜间压测靠 Jenkins 的 `build periodically`，`H H * * *` 表示每天零点触发，时区跟随 Jenkins 虚拟机而非业务所在时区。

## 导读

这篇教程回答的是「性能测试怎么才能不靠人自觉」。做法是把 k6 脚本、阈值和 Jenkinsfile 一起放进仓库，让 GitHub webhook 触发流水线，让 threshold 决定这一步是红是绿——性能回归因此和单元测试失败一样，在合并前就暴露。读完你能拿到一份可直接套用的 `Jenkinsfile`、一段装 k6 的 shell、以及从本地执行切到 Grafana Cloud k6 的具体改动点。文末还补了夜间定时压测的配置路径，适合把重负载测试挪到业务低峰。

---

本教程将介绍如何把基于 k6 的性能测试集成进 Jenkins Pipeline。把性能测试接进 CI 流水线，你就能更早发现性能问题，向生产环境交付更稳定、更高性能的应用。

## 前置条件

- [k6](https://grafana.com/docs/k6/latest/?pg=load-testing-with-jenkins&plcmt=in-text)，一款开源负载测试工具，用于测试 API、微服务和网站的性能。
- [Jenkins](https://www.jenkins.io/)，一个开源、可扩展的自动化服务器，用于持续集成与持续交付（CI/CD）。

*本教程中的示例可以在[这里](https://github.com/grafana/k6-example-jenkins)找到。*

## 编写性能测试脚本

为了演示，我们为[示例 API](http://test.k6.io/)写一个简单的 k6 测试。你可以随意把它换成任何你想测试的 API 端点。

下面的测试会以 50 个 VU（virtual user，虚拟用户）持续运行一分钟。在这段时间里，每个 VU 发起一次请求、休眠三秒，然后重新开始。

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

你可以用下面的命令在本地运行这个测试。请先确保已经[安装 k6](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=load-testing-with-jenkins&plcmt=in-text)。

```bash
$ k6 run performance-test.js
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

下一步是把你的**服务等级目标**（SLO）加进来。SLO 是保证系统与应用可靠性的关键一环。如果你目前还没有定义任何 SLA 或 SLO，现在正是开始考虑需求的好时机。

然后你可以在测试脚本里用 threshold 把 SLO 配置成**通过/失败**的判据。k6 会在测试执行期间评估这些 threshold，并把结果告诉你。

如果某个 threshold 不通过，k6 会以非零退出码结束，从而告诉 CI 工具**这一步失败了**。

现在我们给前面的脚本加一条 threshold，校验第 95 百分位响应时间低于 500ms。改完之后脚本长这样：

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

Threshold 是很强大的功能，它提供一套灵活的 API，让你在同一次测试运行里定义多种通过/失败判据。例如：

- 第 99 百分位响应时间必须低于 700 ms。
- 第 95 百分位响应时间必须低于 400 ms。
- 失败的请求不超过 1%。
- 响应内容的正确率必须超过 95%。
- 你自己定义的通过/失败判据（SLO）。

> 💡 **译注**：threshold 之所以是 CI 集成的支点，是因为它把「性能好坏」这件主观的事压成了一个进程退出码。k6 在测试结束、汇总统计之后才判定阈值，所以判定用的是整场测试的聚合值，而不是某一瞬间的采样——这意味着阈值天然对抖动不敏感，也意味着一次 30 秒的压测无法用来卡 p(99)。另外要留意 `http_req_duration` 默认包含 `waiting`（服务端处理）和 `receiving`（传输），压测目标若是纯服务端耗时，需要自己拆子指标。

## Jenkins Pipeline 配置

把 Jenkins pipeline 配置成从你的仓库拉取变更，共有三个步骤：

1. 创建一个仓库，里面放 `Jenkinsfile`、k6 负载测试脚本以及相关文件。
2. 在 Jenkins 上创建一个新的 pipeline job，从仓库拉取变更。
3. 给 GitHub 添加 webhook，把变更推送给 Jenkins pipeline，触发性能测试流水线。

![k6 接进 Jenkins 的链路：push 经 webhook 触发 pipeline，runner 上用 setup_k6.sh 装 k6，退出码再回流给 Jenkins 决定这一步是红是绿。](/images/posts/grafana/497-load-testing-with-jenkins/01-pipeline.svg)

这条链上唯一的信号是 `k6 run` 的退出码：0 表示所有 threshold 都满足，非 0 表示至少一条不满足，Jenkins 据此把这一步标为成功或失败。

### 配置仓库

在项目根目录下创建一个名为 `Jenkinsfile` 的文件。这个配置文件会在检测到向远端仓库推送时触发 CI 构建。想了解更多，可以参考教程：[Using a Jenkinsfile](https://www.jenkins.io/doc/book/pipeline/jenkinsfile/)。

除了 `Jenkinsfile`，我们还加了脚本 `setup_k6.sh`，用来在 runner 上安装 k6。安装 k6 的其他方式见 [k6 安装文档](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=load-testing-with-jenkins&plcmt=in-text)。

```bash
#!/bin/bash
set -ex

sudo apt-get update
sudo apt-get install dirmngr --install-recommends
sudo apt-key adv --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6
```

然后在 `Jenkinsfile` 里执行这个脚本。下面是把一切串起来的 Jenkins 配置。

```groovy
pipeline {
    agent any
    stages {
        stage('Performance Testing') {
            steps {
                echo 'Installing k6'
                sh 'sudo chmod +x setup_k6.sh'
                sh 'sudo ./setup_k6.sh'
                echo 'Running K6 performance tests...'
                sh 'k6 run loadtests/performance-test.js'
            }
        }
    }
}
```

最终你的仓库结构大致如下。你也可以直接 fork [k6-jenkins-example](https://github.com/grafana/k6-example-jenkins) 仓库。

### 创建 pipeline job

本次演示中，我们在 Google Cloud Platform（GCP）的 Google Compute Engine（GCE）实例上安装了 Jenkins。把它跑起来相当容易，用 [Google Cloud Deployment Manager](https://cloud.google.com/deployment-manager/docs/) 即可。只要在顶部搜索栏里搜 "jenkins"，选择带 "click to deploy" 的 Jenkins 选项，就会把 Jenkins 装到一台作为 GCE 实例的 Debian GNU/Linux 虚拟机上。

GCP 平台会给出后续指引，包括 Jenkins 实例 URL、凭据，以及对这台虚拟机的 SSH 访问方式。

### 配置 webhook

假设你的 GitHub 仓库和 Jenkins pipeline job 都已就绪，接下来需要[把 Jenkins 与 GitHub 集成](https://dzone.com/articles/how-to-integrate-jenkins-with-github)。你需要在 Jenkins 上为该用户[创建一个 token](https://www.jenkins.io/blog/2018/07/02/new-api-token-system/)，然后用这个 token 加上 Jenkins 实例 URL 来创建 webhook。

在 Jenkins 仪表盘里进入你创建的 pipeline，点击 **Build Now**，就能看到 pipeline 从仓库拉取最新变更并运行测试。

## 运行 Grafana Cloud k6 测试

在 CI 流程里运行 k6 测试有两种常见方式：

- `k6 run`：在 CI 服务器本地运行测试。
- `k6 cloud run`：在 Grafana Cloud k6 上从一或多个地理位置运行测试。

以下常见场景你可能想触发云端测试：

- 想从一或多个地理位置（[load zones](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-the-cli/?pg=load-testing-with-jenkins&plcmt=in-text#list-of-supported-load-zones)）运行测试。
- 想跑高负载测试，所需计算资源超过 CI 服务器的供给。

如果其中任一场景符合你的需求，那就该用 Grafana Cloud k6 来跑测试。

> *在开始配置 Jenkins 之前，最好先熟悉云端执行的工作方式，我们建议你先在自己机器上试一次* ***云端测试*** *怎么触发。*
>
> *请参阅[从 CLI 运行云端测试](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-the-cli/?pg=load-testing-with-jenkins&plcmt=in-text)的指南，了解如何把测试负载分散到多个地理位置，以及云端执行的更多信息。*

之后，在 Grafana Cloud k6 里进入 **Testing & synthetics** -> **Performance** -> **Settings** 下的 [Personal API token](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/tokens-and-cli-authentication/?pg=blog&plcmt=body-tx) 页面，复制你的 API token。你还需要把 project ID 设为环境变量。[project ID](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-the-cli/%20?pg=blog&plcmt=body-tx#run-a-cli-test-in-a-specific-project) 显示在 Grafana Cloud k6 项目页面里项目名下方。

进入 `https://<jenkins-instance-url>/credentials/`，把 `K6_API_TOKEN` 以 `secret text` 形式添加到 `global credentials`。

现在需要更新之前的 `Jenkinsfile`。它看起来大致如下：

```groovy
pipeline {
    agent any

    environment {
        K6_API_TOKEN=credentials("K6_API_TOKEN")
        K6_CLOUD_PROJECT_ID=credentials("K6_CLOUD_PROJECT_ID")
    }
    stages {
        stage('Performance Testing') {
            steps {
                echo 'Running K6 performance tests...'
                sh 'sudo chmod +x setup_k6.sh'
                sh 'sudo ./setup_k6.sh'
                sh 'k6 login cloud --token ${K6_API_TOKEN}'
                sh 'k6 cloud run loadtests/performance-test.js'
                echo 'Completed Running K6 performance tests!'
            }
        }
    }
}
```

与上一版配置相比，改动是：

1. 通过环境变量 `K6_API_TOKEN`，在执行 `k6 cloud login --token ${K6_API_TOKEN}` 时认证到 Grafana Cloud k6。
2. 增加 `K6_CLOUD_PROJECT_ID` 环境变量，用来指定 Grafana Cloud k6 的 project ID。
3. 把 `k6 run` 换成 `k6 cloud run`，触发云端测试。

做完这些，就可以把 `cloud-example/Jenkinsfile` 里的改动推送到 GitHub 仓库。Jenkins 随后会构建新的 pipeline。注意，由于 `Jenkinsfile` 的改动在另一个目录，你还需要为它新建一个 pipeline job。

一切顺利的话，Jenkins 构建页面会显示类似这样的结果。

需要知道的一点是，Jenkins 会打印 k6 命令的输出；运行云端测试时，k6 会打印 **测试结果 URL**（位于 Grafana Cloud k6 中）。你可以打开这个 URL 查看云端测试的结果。

我们建议你在前面的步骤里就把性能 threshold 定义好。如果 threshold 配置得当、测试通过，就没有什么可担心的；但测试失败时，你会想知道原因。这时打开云端测试的 URL 去分析结果，云端服务给出的结果能帮你快速定位失败原因。

### 夜间触发

常见的做法是在夜间用户不访问被测系统时跑一些性能测试。比如把大规模测试和其他测试隔离开，或周期性地生成性能报告。

配置在指定日期或夜间某个时刻运行的定时构建，按以下步骤操作：

1. 进入 Jenkins 仪表盘，点击你的 pipeline。
2. 点击 `configure`。
3. 进入 `Build Triggers` 区域，勾选 `build periodically`。
4. 填入 [cron 风格的值](https://adminschoice.com/crontab-quick-reference/)，指定你希望触发流水线执行的时间。
5. 保存 pipeline。

例如，要每天零点触发构建，`H H * * *` 即可。需要注意，时区是相对于 Jenkins 虚拟机所在位置而言的，本例中是 UTC。

希望你读得开心。我们很乐意听到你的反馈。

---

## 总结

- **性能门禁的本质是退出码**：k6 把 threshold 判定结果映射成进程退出码，Jenkins 只认这个信号；只要阈值写对，性能回归就和编译失败一样无法悄悄合入。
- **阈值要建在聚合指标上**：`p(95)<500` 这类判据在整场测试结束时求值，短时间、低迭代次数的压测会让百分位没有统计意义，压测时长和 VU 数要跟阈值一起设计。
- **别在 CI 机器上压重负载**：`k6 run` 消耗的是 Jenkins runner 的 CPU 和带宽，压测机本身成为瓶颈时，测到的延迟会混入发压端的排队；需要多地域或高并发时切 `k6 cloud run`。
- **云端执行多两个前置条件**：`K6_API_TOKEN` 要以 secret text 存进 Jenkins 凭据，`K6_CLOUD_PROJECT_ID` 要单独注入；漏掉任一个，`k6 login cloud` 或 `k6 cloud run` 会直接失败。
- **定时压测注意时区**：`build periodically` 的 cron 按 Jenkins 虚拟机所在时区解释（本例 UTC），不是业务侧时区，配置零点触发前先确认机器时区。
