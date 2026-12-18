# 我们如何用 Grafana、Prometheus、Grafana Loki 和 Drone CI 减少 flaky 测试

> 原文标题：How we reduced flaky tests using Grafana, Prometheus, Grafana Loki, and Drone CI
> 原文链接：https://grafana.com/blog/how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci/
> 发布日期：2023-02-10

---

## 核心要点

- flaky 测试指不改任何代码却在通过和失败之间摇摆的测试；它比没有测试更糟，因为失败的随机性会污染整个团队的判断。
- Grafana Labs 的方案是给 CI 本身做可观测性：Drone server 把构建事件以 webhook 推给一个 listener，listener 用自研 Prometheus exporter 转成指标写进 Grafana Mimir。
- 核心指标有两个：`drone_webhook_build_count`（按 repo / target_branch / event / status 计数构建）与 `drone_webhook_stage_count`（按 stage 计数），用 PromQL 的 `increase()` 相除得到成功率。
- 日志侧用 Loki + LogQL：Drone 每步跑在 Docker 容器里，日志存进 GCS 桶，用 `| json` 解析后按 `pipeline` 求各 stage 的平均耗时，定位「哪个 PR 之后变慢了」。
- 定位手法很直接：用 cronjob 每 15 分钟对同一个 commit 触发一次构建，跑一天得到 96 次构建，用成功率与失败 step 列表锁定可疑测试。
- 修完之后用 Grafana Alerting 守住成功率阈值——新 flaky 测试引入时成功率会掉，掉下阈值就告警并派单。

## 导读

flaky 测试最麻烦的地方不是它失败，而是它「有时失败」：你无法区分一次红灯是真 bug 还是噪声，于是开始习惯性重跑，而重跑在发布日是不可接受的。Grafana Labs 的做法不是逐个去猜哪个测试不稳，而是先把 CI 变成可观测对象——构建成功率、stage 成功率、stage 耗时都变成指标与日志。这篇文章给出了从 Drone webhook 到 Mimir 再到 dashboard 告警的完整链路，以及一个很聪明的实验设计：同一个 commit 反复构建 96 次。读完你可以把同样的套路套到自己团队的 CI 上。

---

flaky 测试几乎在每个代码库里都存在。按定义，flaky 测试就是**不改动代码**却既能成功又能失败的测试。比如，有人在本地跑它通过了，到了持续集成（CI）上却失败；再比如，它在 CI 上通过，但别人推了一个跟这个 flaky 测试毫无关系的 commit，它却失败了。最糟的情况是：在同样的基础设施上反复构建同一个 commit，测试时而通过、时而失败。

## 为什么 flaky 测试是坏的？

flaky 测试会削弱系统的健壮性与效率。事实上，代码库里存在一个 flaky 测试，比完全没有这个测试还要糟——因为测试会随机失败，而失败的性质还可能各不相同。它带来困惑，尤其是对刚接触代码库、还没完全建立「一处改动会如何影响全局」直觉的开发者：他们要花大量宝贵时间，去弄清自己到底是怎么弄坏了一个毫不相关的测试。

随机失败、给预期结果引入模糊性的东西，其实不能被当作测试。测试评估的是程序的功能，意味着只要真实代码没被改动，我们每次都期待同样的输出。如果测试行为在连续两次运行之间发生变化，那它就不该被算作测试，而应该立刻修掉。

另一个「与其反复重启直到通过、不如直接禁用」的理由是发布流程。设想你有一个 flaky 测试在 CI 的发布流程中失败了。通常你没有时间退后一步、好好分诊这个失败、然后再重新触发 CI 构建。即使这次发布不赶时间，要求开发者立刻修掉问题也会增加压力。这种场景下常见的做法是不断重启构建直到它通过——这当然也不是最优解。它要么需要人工介入，要么需要围绕「重启 CI 构建的某些部分」做自动化，而后者是一种反模式。

> 💡 **译注**：这里说「禁用比重跑好」，本质是在保护信号的可信度。一次红灯只有在「红灯必然意味着代码有问题」时才有信息量；一旦团队习惯了「红了就重跑」，红灯就退化成了抛硬币，真正的问题反而会被淹没在噪声里。所以正确顺序是：先把 flaky 测试从门禁里摘出来（或标记跳过），同时用数据把「谁引入的、哪个测试」定位出来，而不是让红灯继续消耗所有人的注意力。

## 使用 Drone CI

在 Grafana Labs，我们用 [Drone CI](https://www.drone.io/) 作为持续集成工具。Drone CI 是一个高度可定制的 CI 平台，让你能相对轻松地完全掌控自己的流水线。由于 Drone CI 是容器原生的持续集成系统，你可以在容器里构建并运行 CI 流水线，这也让在本地快速跑同样的东西变得容易。

每条 Drone CI 流水线都会暴露一些环境变量，它们是每次构建 / 流水线特有的。[Drone 文档](https://docs.drone.io/pipeline/environment/reference/)里有简要说明。这些环境变量非常有用：你可以据此对构建做出主动决策、根据触发构建的事件（pull request、tag 等）定制流水线，还能在 Drone 日志里打出有意义的日志。剩下那些环境变量还能玩出别的花样！

## 用 Prometheus exporter 导出 Drone 环境变量

flaky 测试成了我们必须解决的问题，因为它们不只在 pull request 和主分支上失败。它们在发布流水线里也会失败，从而可能延误产品发布。发布流水线在预定的发布日运行，只有这样 Grafana 才能被构建、打包并发布到外部世界。所以，如果 flaky 测试在发布过程中失败了，我们就得退后一步、处理并评估这次流水线失败，然后把问题分诊给合适的团队，再重新开始——而这一切都发生在发布日当天。我们需要的是一套机制：能监控构建、检查发布分支的健康度，并针对 CI 相关失败建立有意义的告警。

通过检查 [DRONE_BUILD_STATUS](https://docs.drone.io/pipeline/environment/reference/drone-build-status/)、[DRONE_STAGE_STATUS](https://docs.drone.io/pipeline/environment/reference/drone-stage-status/)、[DRONE_STEP_NAME](https://docs.drone.io/pipeline/environment/reference/drone-step-name/) 这类环境变量，我们能拿到关于构建状态的非常有价值的信息。这些环境变量需要被导出并存储起来，这样我们才能查询它们，并为 CI 构建创建有意义的 dashboard 和告警。

我们把 Drone server 配置成向一个服务发送 webhook，由该服务监听这些 webhook。listener 从 webhook 拿到信息后，用一个我们自研的 Prometheus exporter 把指标导出，并存进 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci&plcmt=in-text)。

![CI 可观测性链路：Drone server 把构建事件 webhook 给 listener，listener 一条路导出 Prometheus 指标到 Mimir，另一条路把日志落到 GCS 供 Loki 查询，两路最终都在 Grafana 里汇合到 dashboard 与告警。](/images/posts/grafana/1116-how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci/01-ci-observability.svg)

## 用 PromQL 查询 Prometheus

我们创建了一个名为 **drone_webhook_build_count** 的指标，用来导出 CI 上构建的信息。每次 Drone CI 构建完成时，不管成功与否，这些指标都会被写入。

在下面的例子里，我们想算出主分支构建的成功率，用的是这个查询：

```
sum(increase(drone_webhook_build_count{repo="grafana/grafana",target_branch="main",event="push",status="success"}[$__range]))
/
sum(increase(drone_webhook_build_count{repo="grafana/grafana",target_branch="main",event="push"}[$__range]))
```

解释一下：我们用成功的 Drone 构建数，除以成功、失败、跳过三类构建的总数。

另一个例子是 **drone_webhook_stage_count**，它统计的是 stage 的数量，而不是构建本身。在 Drone CI 里，一个 build 是一组 stage，一个 stage 是一组 step。

```
sum(increase(drone_webhook_stage_count{stage_status="success", repo="grafana/grafana"}[$__range])) by(stage)
/
sum(increase(drone_webhook_stage_count{stage_status=~"failure|success", repo="grafana/grafana"}[$__range])) by(stage)
```

解释一下：与构建数指标类似，这里我们用成功的 stage 数除以 stage 总数。一次构建可能包含多个 stage，其中既有成功的也有失败的。

![Drone 的三层结构：一个 build 包含若干 stage，一个 stage 包含若干 step，每个 step 跑在自己的 Docker 容器里；两个计数指标分别落在 build 与 stage 这两层。](/images/posts/grafana/1116-how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci/02-hierarchy.svg)

这样，我们就能看清不同类型 stage / 流水线的成功率，并据此采取行动。

## 用 Grafana Loki 查询 Drone 日志

除了用 Prometheus 和 PromQL 导出有价值的指标，我们也用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 和 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci&plcmt=in-text)。与 Prometheus 类似，只是我们不再寻找指标，而是在 Drone CI 产生的日志里检索。我们把每个具体构建的 Drone 日志全部存进 Google Cloud Storage（GCS）桶，之后再查询。

由于每个 Drone CI step 都跑在 Docker 容器里，有些字段可以很容易地查询出来并给出关于构建的信息，它们可以在 [GitHub](https://github.com/drone-runners/drone-runner-docker/blob/master/engine/compiler/compiler.go) 上找到。

此外，Loki 还能检测出可用于查询的字段（参见我们 Grafana 文档里的 [detected fields](https://grafana.com/docs/grafana/latest/explore/logs-integration/?pg=how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci&plcmt=in-text#labels-and-detected-fields)）。

用这条查询可以做出一个面板，展示每个 stage 的构建耗时，这样我们就能看清每个 stage 要跑多久。这给了我们优化时间、把速度提上去的空间。同时，如果发现异常，我们就能知道是合并了某个 PR 之后引入的代码让 stage 变慢了。

生成这个面板的查询是：

```
avg by(pipeline) (avg_over_time({app="drone-webhook-listener"} | json | msg="Pipeline" | repo=~ "grafana/grafana" | status="success" | pipeline=~"$main-" | unwrap duration [1m])) / 60
```

## 识别并修复 flaky 测试

在配好 Prometheus 和 Loki、能够可视化指标与日志之后，下一步就是尝试识别 flaky 测试。我们的做法是：用 cronjob 每 15 分钟对同一个 commit 触发一次构建，持续跑一天。这样得到 96 次构建。我们因此收集到了构建成功率的数据。结合这个比率，我们能用 Loki 或 Prometheus 列出失败的 step，然后用 Loki 基于 Drone 日志查询失败的测试名——这些字段是从 detected fields 导出的。

我们观察到，有几个测试时而通过、时而失败——也就是 flaky。我们通过创建 issue 把所有不同的测试失败分派给不同的团队，请他们修复或移除这些 flaky 测试。在他们处理完所有 issue 之后，我们对同样的 commit 加上 flaky 测试的修复再跑一遍构建，以此确认 CI 里的其他部分没有被改动，且在不必要的情况下真实代码也没有被修改。

这样反复做了几轮之后，构建成功率上升了，我们把它视为一个令人满意的比率。在提升成功率之后，我们用 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=how-we-reduced-flaky-tests-using-grafana-prometheus-grafana-loki-and-drone-ci&plcmt=in-text) 设置了告警：当比率低于我们可接受的构建成功率阈值时通知我们。当 flaky 测试再次出现时，构建成功率极可能又开始下降。一旦低于阈值，我们就会收到告警，然后创建 issue 并分派给合适的团队去修复。

### 再也没有 flaky 测试了！

好吧……并不是。flaky 测试可能到处都是，在大型项目里尤其如此。我们在 CI 构建之上增加的可观测性层，帮助我们识别出这些测试，并在它们每次被引入时发出告警。大多数时候，光靠读代码很难判断一个测试会不会变 flaky，这正是我们需要监控 CI 流程里每一次测试运行的原因。

能够使用 Grafana 及其相关数据源、以及 Drone CI 这样强大的工具，让我们对自己的构建和流程同时拥有高层与底层的视野。把所用 CI 工具的能力发挥到极致，让我们得以百分之百地掌控整个流程，并立即采取行动——这些行动也会牵涉其他团队和部门。这样，我们就能确保流水线始终健康、Grafana 被正确地构建与打包，并把最高质量的产品发布出去！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先量化再修复**：flaky 测试的可怕之处是「不确定」，所以第一步永远是把它变成可度量的数字——构建成功率、stage 成功率、stage 耗时。
- **链路要短**：Drone webhook → listener → Prometheus exporter → Mimir，以及日志 → GCS → Loki。多一跳就多一个出错点，listener 同时产出指标与日志是最省事的架构。
- **build / stage 分层看**：`drone_webhook_build_count` 回答「这个 repo 稳不稳」，`drone_webhook_stage_count` 回答「不稳在哪一段」，后者才是能直接派单的粒度。
- **96 次同样的构建是关键实验设计**：固定 commit、固定基础设施、只重复运行，才能把「代码问题」和「运行环境抖动」分开。
- **告警守门**：修完不是终点。用成功率阈值做告警，才能在下一个 flaky 测试进来时第一时间发现，而不是等发布日被它拦住。
- 一句话：把 CI 当成一个需要被观测的生产系统对待，flaky 测试就从玄学变成了可以告警、可以派单的对象。
