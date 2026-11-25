# 用 Grafana k6 与 GitHub Actions 做性能测试

> 原文标题：Performance testing with Grafana k6 and GitHub Actions
> 原文链接：https://grafana.com/blog/performance-testing-with-grafana-k6-and-github-actions/
> 发布日期：2024-07-16

---


## 核心要点

- 第 99 百分位响应时间必须低于 700 ms
- 第 95 百分位响应时间必须低于 400 ms
- 响应内容正确的比例高于 95%
- 现在，我们在前面的脚本里加一个 threshold，用于验证第 95 百分位响应时间必须低于 500ms，同时错误率低于 1%
- browser：若设为 true，会在安装 k6 的同时装好一个 chromium 浏览器，使你能够运行 k6 浏览器测试。默认值为 false

## 导读

*说明：本文最初发布于 [k6.io](http://k6.io)。2024 年 7 月由 Grafana Labs 高级软件工程师 Ayush Goyal 更新。*（全文分 7 个小节展开。）

---

通过持续、自动地运行性能测试，你可以在性能回归一出现时就发现并修正它。其中一种做法就是把性能测试集成进你的开发流程。

在这篇手把手的文章里，我们将探讨如何用 **Grafana k6** 与 **GitHub Actions** 做到这一点。

[k6](https://grafana.com/oss/k6/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text) 是一个开源的[负载测试](https://grafana.com/load-testing/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)工具，用于测试 API、微服务与网站的性能。开发者用 k6 测试系统在特定负载下的表现，以捕获性能回归或错误。

[GitHub Actions](https://github.com/features/actions) 让开发者可以直接在自己的 GitHub 仓库里为软件开发生命周期创建自定义工作流。自 2019 年起，GitHub Actions 已支持完整的 CI/CD 流水线。

把 k6 性能测试集成进新建或已有的 GitHub Actions 流水线又快又简单，尤其是使用官方 marketplace 应用时。Grafana k6 有[两个官方 GitHub action 上架在 GitHub marketplace](https://github.com/marketplace?query=k6)，方便你在 GitHub Action 工作流中运行性能测试。第一个是 [setup-k6-action](https://github.com/grafana/setup-k6-action)，用于在工作流流水线中配置 k6；第二个是 [run-k6-action](https://github.com/grafana/run-k6-action)，用于执行 k6 测试。

如果你之前没用过 GitHub Actions，我们建议先看下面这些链接，了解它是如何工作的：

- [GitHub Actions 的工作流语法](https://help.github.com/en/actions/automating-your-workflow-with-github-actions/workflow-syntax-for-github-actions)
- [触发工作流的事件](https://help.github.com/en/actions/automating-your-workflow-with-github-actions/events-that-trigger-workflows)

## 编写你的性能测试

我们先从小处着手，写一个测量单个端点性能的简单测试。和大多数（如果不是全部）开发工作一样，性能测试在增量推进时效果最好——随认知增长不断迭代与扩展。

我们的测试由三部分组成：

1. 针对被测系统（SUT）的一个 HTTP 请求。
2. 一份负载配置，控制测试时长与虚拟用户数量。
3. 一个性能目标，即服务水平目标（SLO），以 threshold 的形式定义。

### 创建测试脚本

执行测试脚本时，每个虚拟用户会尽可能多次地执行 default 函数，直到时长达满。为了不给被测系统造成洪泛，我们让虚拟用户在继续之前先 sleep 一秒。

```javascript
import http from "k6/http";
import { sleep } from "k6";

export default function () {
	const res = http.get("https://quickpizza.grafana.com/");
	sleep(1);
}
```

### 配置负载

我们把测试配置为 50 个虚拟用户连续跑一分钟。由于前面加了 sleep，这会带来略低于每秒 50 次迭代的结果，总计约 2900 次迭代。

```javascript
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	duration: "1m",
	vus: 50,
};

export default function () {
	const res = http.get("https://quickpizza.grafana.com/");
	sleep(1);
}
```

如果你在本地机器上[安装了 k6](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)，可以用 `k6 run test.js` 命令在终端里本地运行测试。

## 配置 threshold

这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)的下一步，是围绕应用性能定义服务水平目标（SLO）。SLO 对保障系统与应用的可靠性至关重要。如果你目前还没有定义任何 SLA 或 SLO，现在正是考虑你的需求的好时机。

你可以在 k6 脚本中用 [threshold](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text) 把 SLO 定义为 Pass/Fail 判据。k6 会在测试执行期间评估它们，并告知 threshold 结果。如果测试中任何一个 threshold 失败，k6 会以非零退出码返回，从而告知 CI 工具该步骤已失败。

现在，我们在前面的脚本里加一个 threshold，用于验证第 95 百分位响应时间必须低于 500ms，同时错误率低于 1%。改动之后，脚本如下所示。

```javascript
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	duration: "1m",
	vus: 50,
	thresholds: {
		http_req_failed: ["rate<0.01"], // http errors should be less than 1%
		http_req_duration: ["p(95)<500"], // 95 percent of response times must be below 500ms
	},
};

export default function () {
	const res = http.get("https://quickpizza.grafana.com/");
	sleep(1);
}
```

threshold 是一个强大的特性，提供灵活的 API 来在同一次测试运行中定义各类 Pass/Fail 判据。例如：

- 第 99 百分位响应时间必须低于 700 ms。
- 第 95 百分位响应时间必须低于 400 ms。
- 失败请求不超过 1%。
- 响应内容正确的比例高于 95%。

更多关于 API 及其用法的细节，见 [threshold 文档](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)。

## 配置 GitHub Actions 工作流

要让 GitHub Actions 接手并执行我们的负载测试，需要创建一份工作流配置并放到 `.github/workflows` 目录下。这个文件一旦推送到仓库，之后每次提交都会触发该工作流运行。

```yaml
name: k6 Load Test

on:
  push:
    branches:
      - '**'

jobs:
  run-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup K6
        uses: grafana/setup-k6-action@v1
      - name: Run local k6 test
        uses: grafana/run-k6-action@v1
        with:
          path: test.js
```

k6 提供官方 GitHub action，让你轻松执行负载测试。它们分为两部分：

1. **[Setup k6 action](https://github.com/grafana/setup-k6-action)**：这个 action 让你在流水线中轻松安装并配置 k6。你可以用它定制想要的 k6 版本，或可选地配置浏览器以便运行 k6 浏览器测试。

你可以用以下选项修改它的行为：

- `k6-version`：指定要使用的 k6 版本——例如 '0.49.0'。若不设置，将使用最新的 k6 版本。
- `browser`：若设为 `true`，会在安装 k6 的同时装好一个 chromium 浏览器，使你能够[运行 k6 浏览器测试](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)。默认值为 `false`。

1. **[Run k6 action](https://github.com/grafana/run-k6-action)****：**这个 action 让你轻松执行 k6 测试。你可以用它并行执行多个测试脚本、发起 cloud 测试运行、自动在 PR 上评论附上测试运行结果的 URL，等等。

该 action 支持下列输入参数：

- `path`：用于选择要运行的一个或多个测试脚本的 glob 模式。
- `cloud-run-locally`：若为 `true`，测试在本地执行，结果上传到 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)——我们由 Grafana k6 驱动的全托管性能测试平台。默认为 `true`。
- `parallel`：若为 `true` 且执行多个测试，则全部并行运行。
- `fail-fast`：若为 `true`，第一个测试失败时整条流水线立即失败。
- `flags`：传给 k6 run 命令的附加 flag，例如 `--vus 10 --duration 20s`
- `cloud-comment-on-pr`：若为 `true`，工作流会在 pull request 上评论一条指向 cloud 测试运行的链接（若存在 PR）。默认为 `true`。
- `only-verify-scripts`：若为 `true`，仅检查测试脚本是否有效，跳过测试执行。

## 运行 cloud 测试

把 k6 测试作为 CI 流程的一部分来运行，有两种常见的执行模式。

- 在 CI 服务器上本地运行。
- 在 Grafana Cloud k6 中，从一或多个地理位置运行。

你也可以先在 CI 服务器上本地运行 k6 测试，然后把结果推送到 Grafana Cloud k6。

> #### ⚠️ 先在本地试一下
>
> 在开始配置之前，最好先熟悉 cloud 执行的工作方式。我们建议你先在自己机器上试着触发一次 cloud 测试。
>
> 查看我们的 [cloud 执行指南](https://grafana.com/docs/grafana-cloud/k6/get-started/run-cloud-tests-from-the-cli/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)，了解如何把测试负载分发到多个地理位置，以及关于 cloud 执行的更多信息。

下面我们演示如何用 GitHub Actions 运行 cloud 测试。如果你还没有 Grafana Cloud 账号，可以[今天就注册一个免费的](https://grafana.com/auth/sign-up/create-user?src=k6io&redirectPath=k6&pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)。

之后获取你的 [account token](https://grafana.com/docs/grafana-cloud/k6/author-run/tokens-and-cli-authentication/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)，并依次进入 **Settings** > **Security** > **Secrets and Variables** > **Actions** > **Secrets**，把它加到 GitHub 项目的 Secrets 页面。

我们还需要指定测试运行要存到哪个 project ID。为此，取得你的 project ID，把它存为 GitHub action secret，或直接在工作流里定义。

我们通过环境变量把 token 与 project ID 传给 k6 action。

```yaml
...
      - name: Run local k6 test
        uses: grafana/run-k6-action@v1
        env:
          K6_CLOUD_TOKEN: ${{ secrets.K6_CLOUD_TOKEN }}
          K6_CLOUD_PROJECT_ID: ${{ secrets.K6_CLOUD_PROJECT_ID }}
        with:
          path: test.js

...
```

### 本地运行测试并把结果推送到 Grafana Cloud k6

一旦把 token 与 project ID 环境变量加到 GitHub action 里，这就是默认的执行模式。此时测试在你流水线中本地执行，让你无需把被测系统部署到任何地方就能测试它，而结果会推送到 Grafana Cloud k6。

下面是一个执行此类测试的示例工作流。

```yaml
name: k6 Cloud Load Test

on:
  push:
    branches:
      - '**'

jobs:
  run-cloud-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup K6
        uses: grafana/setup-k6-action@v1
      - name: Run local k6 test
        uses: grafana/run-k6-action@v1
        env:
          K6_CLOUD_TOKEN: ${{ secrets.K6_CLOUD_TOKEN }}
          K6_CLOUD_PROJECT_ID: ${{ secrets.K6_CLOUD_PROJECT_ID }}
        with:
          path: test.js
```

一旦我们提交并推送这些改动，k6 就会运行 cloud 测试，并在工作流日志中输出指向测试结果的 URL。

如果把这个高亮的 URL 复制到新标签页中打开：

### 在 Grafana Cloud k6 上运行测试

你可能想在以下常见场景中使用 cloud 测试：

- 你打算从多个地理位置（load zone）运行测试。
- 你打算运行高负载测试，所需计算资源超过 runner 可提供的量。

与「本地运行并把结果推到云端」相比，工作流中唯一的改动是把 action 的 `cloud-run-locally` 设为 `false`。这样测试就会在 Grafana Cloud k6 上执行。

```yaml
name: k6 Cloud Load Test

on:
  push:
    branches:
      - '**'

jobs:
  run-cloud-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup K6
        uses: grafana/setup-k6-action@v1
      - name: Run local k6 test
        uses: grafana/run-k6-action@v1
        env:
          K6_CLOUD_TOKEN: ${{ secrets.K6_CLOUD_TOKEN }}
          K6_CLOUD_PROJECT_ID: ${{ secrets.K6_CLOUD_PROJECT_ID }}
        with:
          path: test.js
          cloud-run-locally: false
```

### 在 PR 上评论 cloud 测试运行 URL

在上面讨论的两种 cloud 执行模式中，如果该 commit 关联到一个已打开的 pull request，action 会自动尝试在 PR 上评论一条包含 cloud 测试运行 URL 的留言。

要关闭这一行为，把 action 输入 `cloud-comment-on-pr` 设为 `false`。

如果评论没有自动创建，请确认这个 GitHub action 对仓库有写权限。按 [GitHub 官方文档](https://docs.github.com/en/enterprise-server%403.10/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#configuring-the-default-github_token-permissions)的说明，把 `GITHUB_TOKEN` 的权限更新为读写。

## 运行 k6 扩展

[k6 扩展](https://grafana.com/docs/k6/latest/extensions/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)让用户可以把 k6 的使用范围扩展到原生不支持的场景。借助扩展，用户可以测试新协议、构建在测试期间与其他系统通信的客户端，以及用 Go 编写逻辑并从 JavaScript 测试中调用它，从而提升测试性能。k6 扩展可以作为 JavaScript 模块导入，并在测试脚本中使用。

作为示例，我们用 [xk6-counter](https://github.com/mstoykov/xk6-counter) 执行下面这个测试。

```javascript
import counter from "k6/x/counter";

export const options = {
	vus: 10,
	duration: "5s",
};

export default function () {
	console.log(counter.up(), __VU, __ITER);
}
```

标准 k6 可执行文件无法导入 `k6/x/counter` 模块。在本地机器上，你可以用带 `k6/x/counter` 扩展编译出的自定义 k6 可执行文件来运行这个测试。

```bash
# Install xk6
go install go.k6.io/xk6/cmd/xk6@latest
# Build binary
xk6 build --with github.com/mstoykov/xk6-counter@latest
# Run test using the compiled k6 binary
./k6 run test.js
```

要在 GitHub 上达成同样的效果，只需配置下面这个工作流。

```yaml
name: k6 Cloud Load Test with extension

on:
  push:
    branches:
      - '**'

jobs:
  run-extension-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Go
        uses: actions/setup-go@v5

      - name: Install xk6
        run: go install go.k6.io/xk6/cmd/xk6@latest

      - name: Build xk6-counter binary
        run: xk6 build --with github.com/mstoykov/xk6-counter@latest

      - name: Run k6 extension test
        runs: ./k6 run extension/script.js
```

由于需要 Go 开发环境，我们使用 `setup-go` action 为编译扩展提供合适的环境。安装、构建与运行命令与本地机器上所用的完全一致。

## 各种变体

### 使用不同的 runner

GitHub 提供 Windows 与 macOS 环境来运行你的工作流。你也可以搭建跑在自有场地或自家云基础设施上的自定义 runner。

上面用到的工作流基于通过 GitHub Marketplace 提供的官方 k6 action。不过这个 action 目前只在 Linux 上运行。要在 Windows 或 macOS runner 上运行，我们得在流水线中自行安装 k6。

使用 Windows runner：

```yaml
name: k6 Load Test - windows runner

on:
  push:
    branches:
      - '**'

jobs:
  k6_local_test:
    name: k6 local test run on windows
    runs-on: windows-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Install k6
        run: choco install k6
        shell: bash

      - name: Run k6 test
        run: k6.exe run ./test.js
        shell: bash
```

这里是[k6 Windows 安装](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text#windows)的最新说明。

使用 macOS runner：

```yaml
name: k6 Load Test - macos runner

on:
  push:
    branches:
      - '**'
jobs:
  k6_local_test:
    name: k6 local test on macos
    runs-on: macos-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Install k6 by homebrew
        run: brew install k6

      - name: Run k6 test
        run: k6 run ./test.js
```

`brew` 包管理器是在每次运行工作流时抓取并安装最新版 k6 的最佳工具。

### 夜间构建

在特定时间触发一部分性能测试，是自动化性能测试的一条最佳实践。

常见做法是在夜间用户不访问被测系统时运行一些性能测试。这有助于把较重的测试与其他类型的测试隔离开，或周期性地生成性能报告。

要配置在指定时间运行的定时夜间构建，进入你的 GitHub action 工作流并更新 `on` 部分。下面是一个每 15 分钟触发一次工作流的示例。

```yaml
on:
  schedule:
    # * is a special character in YAML, so you have to quote this string
    - cron: '*/15 * * * *'
```

你需要用 [POSIX cron 语法](https://pubs.opengroup.org/onlinepubs/9699919799/utilities/crontab.html#tag_20_25_07)来安排工作流在特定的 UTC 时间运行。这里有一个[创建 crontab 调度表达式的交互式工具](https://crontab.guru/examples.html)。

保存、提交并推送该文件即可。GitHub 会负责在你指定的时间间隔运行工作流。

### 使用 Docker 镜像

直接使用 k6 Docker 镜像几乎和 marketplace 应用一样简单。下面示例使用了 cloud 服务，但你同样可以轻松地把它用于本地执行。

```yaml
name: k6 Load Test - docker image

on:
  push:
    branches:
      - '**'

jobs:
  run-test:
    runs-on: ubuntu-latest
    container:
      image: grafana/k6:latest
      options: --user root

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Run k6 test
        uses: grafana/run-k6-action@v1
        env:
          K6_CLOUD_TOKEN: ${{ secrets.K6_CLOUD_TOKEN }}
          K6_CLOUD_PROJECT_ID: ${{ secrets.K6_CLOUD_PROJECT_ID }}
        with:
          path: test.js
```

下图示意本文的测试从编写到在 CI 中执行的流转过程：

```
  ┌────────────────┐   ┌──────────────────────┐   ┌──────────────────┐
  │ test.js        │   │ GitHub Actions       │   │ 结果去向         │
  │  http.get()    │   │  .github/workflows/  │   │                  │
  │  options{...}  │──▶│  1 setup-k6-action   │──▶│ ① 本地执行        │
  │  thresholds    │   │  2 run-k6-action     │   │   exit code 非零  │
  └────────────────┘   │     │                │   │   → CI 失败      │
                       │     ▼                │   ├──────────────────┤
                       │  k6 run test.js      │   │ ② cloud 执行      │
                       │  （每个 VU 循环执行   │   │   Grafana Cloud  │
                       │   default 函数）      │   │   k6 多地理位置   │
                       └──────────────────────┘   └──────────────────┘
                                 ▲
                                 │ schedule: cron / push
                                 └── 触发方式（含夜间构建）
```

## 了解更多

想进一步了解 Grafana k6，可以看我们的[技术文档](https://grafana.com/docs/k6/latest/?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)以及[GitHub 仓库](https://github.com/grafana/k6)。如果你需要帮助或想要更多信息，欢迎在我们的[社区论坛](https://community.grafana.com/c/grafana-k6/70?pg=performance-testing-with-grafana-k6-and-github-actions&plcmt=in-text)提问。测试愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手 Grafana k6 与性能测试最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：把 k6 接入 CI 的关键在于 **threshold 会改变进程退出码**——k6 在测试结束时评估 threshold，只要有一个失败就以非零码退出，CI 正是据此判定该步骤失败，这也是「性能测试」能变成「性能门禁」的机制。另一个易被忽略的细节是 `cloud-run-locally` 的默认值是 `true`，也就是说即使结果推到了 Grafana Cloud k6，**压测流量仍来自你的 CI runner**；只有把它设为 `false`，生成压力的机器才换成 Grafana Cloud k6 的 load zone，多地理位置与高负载场景必须走这条路径。

---

## 总结

**关键结论**

- 第 99 百分位响应时间必须低于 700 ms
- 第 95 百分位响应时间必须低于 400 ms
- 响应内容正确的比例高于 95%

**行文脉络**

- 编写你的性能测试
- 配置 threshold
- 配置 GitHub Actions 工作流
- 运行 cloud 测试
- 运行 k6 扩展
- 各种变体
- 了解更多

*（本段由正文结构与核心要点自动整理。）*
