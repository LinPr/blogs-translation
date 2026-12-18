# 用 AWS CodeBuild 和 k6 把负载测试接进 CI/CD

> 原文标题：How to integrate load testing with CI/CD with AWS CodeBuild and k6
> 原文链接：https://grafana.com/blog/cd-with-aws-codebuild-and-k6/
> 发布日期：2021-09-13

---

## 核心要点

- 把 k6 接进 CI 的全部「协议」只有一个：阈值不通过时 k6 以非零退出码结束，构建因此失败；所以负载测试必须在 `buildspec.yml` 的 build 阶段前台执行。
- 具体命令就一行：`docker run -i grafana/k6 run - <scripts/test.js`，连同 `docker pull grafana/k6` 放进 CodeBuild 即可，无需安装 k6。
- 示例负载是 50 个虚拟用户跑 1 分钟，脚本每次迭代后 `sleep(1)`，因此约 50 次交互/秒、总计约 2,900 次迭代。
- 阈值 `http_req_duration: ["p(95)<500"]` 把 SLO 写成 Pass/Fail 判据：95 分位响应时间必须低于 500ms，同一次运行里还能叠加 99 分位、错误率、内容校验等多条判据。
- 要跨地域或超出 runner 算力时改走 Grafana Cloud k6：脚本加 `options.ext.loadimpact.name`，构建命令换成 `k6 cloud`，并通过 `env.exported-variables` 把 `K6_CLOUD_TOKEN` 传进容器。
- 夜间压测由 Amazon EventBridge 规则触发 CodeBuild 项目，cron 用 AWS 的六段格式（示例 `0 12 * * ? *`），务必确认时区再上线。

## 导读

这篇教程回答的是一个很实际的问题：k6 写好了，怎么让它从「我本机跑一下」变成「每次提交都自动跑、不达标就拦下合并」。答案是两条：一是在 CodeBuild 里用 Docker 镜像执行 k6，让它的退出码直接变成构建状态；二是把 SLO 写成 threshold，让「性能不达标」和「测试失败」在 CI 里是同一件事。文章还给了云端执行的改造方式——同一份脚本加几行配置就能在多个地理位置压测，以及用 EventBridge 定时任务在深夜自动跑。读完你能照着 `buildspec.yml` 一步步搭起整条链路。

---

*本文原始内容由 Michael Wanyoike 撰写，首发于 [k6.io](http://k6.io)。*

在这篇教程里，我们会看看如何用 **AWS CodeBuild** 和 **Grafana k6** 把性能测试接进你的开发流程。文中的 k6 脚本与 CodeBuild 构建配置都放在[这个 GitHub 教程仓库](https://github.com/grafana/k6-example-aws-codebuild)里。

[k6](https://grafana.com/oss/k6/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text) 是一个开源负载测试工具，用来测试 API、微服务和网站的性能。开发者用 k6 在特定负载下测试系统性能，以捕捉性能回退（performance regression）或错误。

[AWS CodeBuild](https://aws.amazon.com/codebuild/) 是一项全托管的持续集成服务，负责编译源代码、运行测试，并产出可以直接部署的软件包。它采用按用即付的计费模式，AWS 免费套餐每月提供 100 分钟免费构建时长。

AWS CodeBuild 的文档在很大程度上依赖其它 AWS 服务，这让人很难把它当成一个独立产品来理解。说得简单些，AWS 的 CI/CD 产品线包含：

- [AWS CodeBuild](https://aws.amazon.com/codebuild/)：持续集成服务
- [AWS CodeDeploy](https://aws.amazon.com/codedeploy/)：托管部署服务
- [AWS CodePipeline](https://aws.amazon.com/codepipeline/)：持续部署服务
- [AWS CodeCommit](https://aws.amazon.com/codecommit/)：托管源码控制服务

你可以读[这篇 AWS 博客](https://aws.amazon.com/blogs/devops/complete-ci-cd-with-aws-codecommit-aws-codebuild-aws-codedeploy-and-aws-codepipeline/)，了解这些服务如何组合成一条完整的 CI/CD 流水线。幸运的是，我们只需要关心 AWS CodeBuild 和 [Amazon EventBridge](https://aws.amazon.com/eventbridge/)——后者是一个无服务器事件总线，从你自己的应用、SaaS 应用和 AWS 服务里摄取数据并把数据路由到目标——就能把 k6 负载测试自动化起来。建议先看一眼下面两个链接：

- [构建配置文件语法](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [用 AWS CodeBuild 调度自动化构建](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html)

## 如何编写性能测试

为了学会怎么编写性能测试，我们一小步一小步来，随着理解加深不断改进现有脚本。这个测试由三部分组成：

1. 对被测试系统发起一次 HTTP 请求。
2. 一份负载配置，控制测试时长和虚拟用户数。
3. 以阈值（threshold）表达的性能目标，也就是服务等级目标（SLO）。

## 如何创建测试脚本

我们要写的第一个测试脚本会模拟一个虚拟用户访问指定网站。为了不把被测系统压垮，我们让这个虚拟用户在继续之前先 sleep 一秒。

```
// ./test.js
import http from "k6/http";
import { sleep } from "k6";

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

## 如何配置负载

这一步我们看看如何定义参数。在这个例子里，我们让 50 个虚拟用户在整整一分钟内访问指定网站。由于前面加了 `sleep(1)`，脚本每秒会产生 50 次交互，总计大约 2,900 次迭代。

```
// ./test.js
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	duration: "1m",
	vus: 50,
};

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

如果你在本机装了 k6，可以直接在终端里运行这个测试：

`k6 run test.js`

## 如何配置阈值

接下来要定义我们的服务等级目标，也就是 SLO。它本质上是一个度量值，规定在给定负载下期望达到的性能水平。在 k6 里，这是通过 [Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text) 实现的，你可以把 SLO 定义成 **Pass/Fail 判据**。

只要定义的任何一条阈值没有通过，k6 就会中止并返回非零退出码，从而告诉 CI 工具**这一步失败了**。下面看看怎么给前面的脚本加上阈值，我们要求 95 分位（p95）的响应时间保持在 500ms 以下。

```
// ./test.js
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	duration: "1m",
	vus: 50,
	thresholds: {
		http_req_duration: ["p(95)<500"],
	},
};

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

阈值是很强的能力，它允许我们在同一次测试运行里定义多种不同的 Pass/Fail 判据，例如：

- 99 分位响应时间必须低于 700 ms。
- 95 分位响应时间必须低于 400 ms。
- 失败请求不超过 1%。
- 响应内容正确率必须高于 95%。

关于 API 和用法的更多细节，请看我们的 [Thresholds 文档](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text)。

> 💡 **译注**：为什么说「阈值 + 退出码」才是 k6 接进 CI 的关键？因为 CI 系统（CodeBuild、Jenkins、GitHub Actions）没有「性能好坏」这个概念，它只认一件事：这一步是不是干净退出。k6 把 SLO 翻译成布尔判定，判定不过就返回非零退出码，于是「性能不达标」和「单元测试失败」在流水线里走同一条失败路径——构建变红、合并被拦。反过来，如果脚本只是 `echo` 一个「有点慢」的结论却正常退出，CI 永远绿着，负载测试就退化成了没人看的报告。所以阈值不是可选的装饰，而是这套机制里唯一的信号源。

## 如何搭建 CodeBuild 工作流

我们用 Docker 在 AWS CodeBuild 的环境里跑负载测试：

```
docker run -i grafana/k6 run - <scripts/test.js
```

要把构建过程自动化，我们需要创建一个 `buildspec.yml` 文件，配置如下：

```
version: 0.2

phases:
  pre_build:
    commands:
      - echo Pull grafana/k6 image..
      - docker pull grafana/k6
  build:
    commands:
      - echo Run performance test
      - docker run -i grafana/k6 run - <scripts/test.js
  post_build:
    commands:
      - echo Performance test complete
```

下图就是这条链路的全貌——k6 的退出码在这里变成了构建的状态：

![一次 push 触发 CodeBuild，pre_build 拉镜像、build 阶段用 Docker 跑 k6，阈值判定结果由退出码带回给构建。](/images/posts/grafana/743-cd-with-aws-codebuild-and-k6/01-pipeline.svg)

在写这篇文章的时候，AWS CodeBuild 支持托管在 GitHub、BitBucket、[Amazon S3](https://aws.amazon.com/s3/) 和 [AWS CodeCommit](https://aws.amazon.com/codecommit/) 上的仓库。作为示例，本教程使用 GitHub。上述文件都准备好之后，你需要把改动提交并推送到远端仓库。

远端仓库就绪后，就可以在 **AWS 控制台**上操作了。通过 **Services** 菜单找到 **AWS CodeBuild** 并打开页面，点击 **Create project** 按钮，按下面的方式填写表单：

#### 项目配置

- Project name：Load-Test-Example
- Description：Load testing example with k6

#### Source

- Source provider：Github
- Repository：公开仓库选 'Public'，私有仓库选 'Repository in my GitHub account'
- Repository URL：`https://github.com/brandiqa/k6-example-aws-codebuild`
- Service role permissions：把 'Allow AWS CodeBuild to modify this service role so it can be used with this build project' 设为 `true`

#### Environment

- Operating system：Ubuntu
- Runtime：Standard
- Privileged：`true`。如果不开启特权模式，docker 命令拿不到系统级权限，就跑不起来。

- 其余设置全部保持默认值

#### Buildspec

- 选择 **Use a buildspec file**

其余设置保持默认。确保 **CloudWatch logs** 是开启状态，然后点击 **Create build project** 按钮。

下一步是运行这个项目，用 **Start build** 就能启动。完成后你应该会看到下面的结果。

## 运行云测试

把 k6 测试纳入 CI 过程有两种常见的执行方式：

- 在 CI 服务器上本地执行。
- 在 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text) 中执行，从一个或多个地理位置发起。

在下面这些常见场景里，你可能会想用云测试：

- 你需要从多个地理位置（load zone）发起测试。
- 你要跑高负载测试，需要的算力超过 runner 能提供的资源。

如果其中任何一条符合你的需求，那云测试就是该走的路。

![本地执行与云执行的分界：脚本本身不变，改的只是 build 阶段那一条命令，以及算力与地理分布由谁提供。](/images/posts/grafana/743-cd-with-aws-codebuild-and-k6/02-local-vs-cloud.svg)

接下来我们演示如何用 AWS CodeBuild 触发云测试。如果你还没有 Grafana Cloud 账号，可以[到这里](https://grafana.com/auth/sign-up/create-user?tech=target&redirecthPath=k6&src=k6io&redirectPath=k6&adobe_mc_sdid=SDID%3D65E6B265C840512F-0E5D0C6EFB6E8B7F%7CMCORGID%3D13CE764F60CADED00A495CC6%40AdobeOrg%7CTS%3D1737745865&adobe_mc_ref=https%3A%2F%2Fk6.io%2F&pg=cd-with-aws-codebuild-and-k6&plcmt=in-text)注册并开始免费试用，之后拿到你的[账号 token](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/tokens-and-cli-authentication/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text)并临时保存起来。

> ### ⚠️ 先在本地试一次
>
> 在开始配置之前，最好先熟悉云执行是怎么工作的。我们建议你先在自己机器上试一次触发云测试。
>
> 看看[云执行指南](https://grafana.com/docs/grafana-cloud/testing/k6/get-started/run-cloud-tests-from-the-cli/?pg=cd-with-aws-codebuild-and-k6&plcmt=in-text)，了解如何把测试负载分散到多个地理位置，以及云执行的更多信息。

接下来我们创建一个改过的测试脚本，命名为 `cloud-test.js`：

```
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	ext: {
		loadimpact: {
			name: "cloud-test",
		},
	},
	duration: "1m",
	vus: 50,
	thresholds: {
		http_req_duration: ["p(95)<500"],
	},
};

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

`ext` 属性用于传入脚本文件名，云执行需要它。下一步是把 `buildspec.yml` 更新成下面这样：

```
version: 0.2

env:
  exported-variables:
    - K6_CLOUD_TOKEN

phases:
  pre_build:
    commands:
      - echo Pull grafana/k6 image..
      - docker pull grafana/k6
  build:
    commands:
      - echo Run performance test
      - docker run -i -e K6_CLOUD_TOKEN=${K6_CLOUD_TOKEN} grafana/k6 cloud - <scripts/cloud-test.js
  post_build:
    commands:
      - echo Performance test complete
```

你需要把新的改动提交并推送到远端仓库。接着修改当前构建，把 `K6_CLOUD_TOKEN` 指定为一个环境变量。

完成这些改动后运行构建。大约一分钟左右，你应该会看到下面的输出。

然后我们把高亮的那个 URL 复制出来，在新标签页里打开。

## 如何调度构建

强烈建议在大多数用户都不访问系统的时段做负载测试。因为性能测试往往会给基础设施带来相当大的压力，可能造成用户体验问题。

要配置一个在某天某个时刻（白天或夜里）运行的夜间定时构建，请前往 [Amazon EventBridge](https://aws.amazon.com/eventbridge/)。

打开 Amazon EventBridge 控制台，点击 Create rule 按钮，按下面的方式填写表单：

- Name：Schedule-Load-Test-Example
- Description：Nightly build
- Define pattern：Schedule
- Cron Expression：`0 12 \* \* ? *`
- Target：CodeBuild project
- Project ARN：arn:aws:codebuild:region-ID:account-ID:project/project-name

关于 [Project ARN](https://docs.aws.amazon.com/codebuild/latest/userguide/auth-and-access-control-iam-access-control-identity-based.html#arn-formats)，把其中的斜体占位符换成你账号里的实际值，也就是：

- region-ID：在顶部导航栏点击位置下拉菜单，可以看到你的 region id，格式形如 'us-east-1' 或 'us-west-1'
- account-ID：参照[这份指南](https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-identifiers.html)
- project-name：`Load-Test-Example`

拼接完整的 Project ARN 大致长这样：

`arn:aws:codebuild:us-east-2:123456789123:project/Load-Test-Example`

AWS 并不完全识别标准 CRON 格式，因此你需要使用他们 [cron 指南](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-create-rule-schedule.html)里规定的格式。

> 💡 **译注**：示例里的 `0 12 * * ? *` 看起来像「每天中午 12 点」，但 EventBridge 的 cron 默认按 **UTC** 计算，所以对 UTC+8 的团队来说它其实是本地时间晚上 20:00。这也解释了为什么这条规则的字段数与 Linux crontab 不一样：AWS 用的是六段（分、时、日、月、周、年），还额外支持 `?` 和 `L`、`W` 之类的扩展写法，直接用五段式 crontab 粘过去会报错。想按本地时间跑夜间构建，要么把小时数换算成 UTC，要么在规则里显式指定时区。

填完表单后，点击 **Create** 按钮保存改动。`Load-Test-Example` 这个 CodeBuild 项目就会在指定时间运行。

## 小结

一开始在 AWS 平台上搭 CI/CD 流水线可能会让人不知所措。希望这篇指南能减轻这份痛苦——它明确告诉你，要在 AWS 上搭一条自动化的负载测试流水线，究竟需要配置哪些东西。

如文中所示，你可以执行一次 AWS 构建，让 k6 在本地或云端运行。把性能测试自动化进 CI/CD 流水线，能帮你在问题影响到客户之前就发现它们。

---

## 总结

- **接线的本质是退出码**。k6 的 threshold 判定失败 → 非零退出码 → CodeBuild 步骤失败，这条路径是整篇文章的骨架；脚本写得再漂亮，如果构建命令用后台方式执行、吞掉了退出码，CI 就永远是绿的。
- **镜像方式最省事**。`docker pull grafana/k6` 加 `docker run -i ... run - <scripts/test.js`，把脚本从 stdin 喂给容器，构建环境里不需要预装 k6，版本也由镜像标签钉住。
- **阈值要分层写**。p95 卡 500ms 是「用户体验」的底线，p99 卡 700ms 抓长尾，错误率 1% 抓功能回归，内容校验抓「接口通了但返回错了」——四条判据看的是四种不同的故障，只留一条会漏。
- **本地与云端只差一条命令和一个 token**。算力不够或需要多地域时，加 `ext.loadimpact.name`、把 `run` 换成 `cloud`、通过 `exported-variables` 传 `K6_CLOUD_TOKEN`，脚本主体不用动。
- **定时压测别踩时区坑**。EventBridge 的 cron 是六段式且默认 UTC，夜间构建要换算时间；同时它给基础设施带来的压力是真实的，别在工作时段跑。
- 一句话：把「性能不达标」翻译成「构建失败」，负载测试才真正进入 CI/CD，而不是停留在报告里。
