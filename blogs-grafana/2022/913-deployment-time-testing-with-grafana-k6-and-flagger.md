# 用 Grafana k6 和 Flagger 做部署时测试

> 原文标题：Deployment-time testing with Grafana k6 and Flagger
> 原文链接：https://grafana.com/blog/deployment-time-testing-with-grafana-k6-and-flagger/
> 发布日期：2022-04-29

---

## 核心要点

- 问题出在「真实流量到达新版本之前」这一段空窗：微服务很难在投产前被真实场景验证，而 Flagger 自带的 load tester 是 fire-and-forget 客户端，**看一眼响应就丢**，无法据响应体否决一次 canary。
- 解法是一个很薄的 [**flagger-k6-webhook**](https://github.com/grafana/flagger-k6-webhook)：让 Flagger 在 `pre-rollout` 阶段调它，它再去跑任意 k6 脚本，按脚本里的 `thresholds` 决定这次 canary 通过还是失败。
- 配置方式是纯声明式的：把整段 k6 脚本以字符串形式塞进 Canary 资源的 `spec.analysis.webhooks[].metadata.script`，配 `timeout: 5m` 与 `type: pre-rollout`。
- 因为脚本是完整贴进 CR 的，同一份脚本既能被 CI 调用，也能在本地对开发环境跑——测试逻辑因此变成可复用的资产，而不是 UI 里点出来的配置。
- 结果可回传 Grafana k6 Cloud 汇总：注意**测试仍然跑在 loadtester 进程里**，k6 Cloud 只负责存结果和展示跨版本对比，不是用它的 runner。
- 附带收益：手工测试流程被「代码化」，关键 API 端点的预期行为与测试方式一并成为文档，对新人和改代码的人都有用。

## 导读

Grafana Labs 内部用 k6 + Flagger 给「每一次变更」跑部署时集成测试。这篇文章解释了两件工具各自缺什么、为什么必须补一个 webhook 才能闭环，以及怎么把 k6 脚本直接写进 Canary 资源。它想回答的是那个很实际的问题：在没有真实流量之前，你怎么知道新版本是对的？读完你能拿到一份可直接照抄的 Canary 配置，以及一个判断「该不该引入这套东西」的标准。

---

在构建和部署应用这件事上，如今越来越流行的一种做法是在 [Kubernetes](/solutions/kubernetes/?pg=blog&plcmt=body-txt) 里跑微服务。它提供了一种跨组织边界协作的简单方式，也是很好的横向扩展手段。

但它同时带来很多运维挑战。一个大问题是：**在生产流量打到微服务之前，很难在真实场景下测试它们**。

不过总有办法绕过去。本文要聊的就是我们在 Grafana Labs 用来做这件事的工具组合：针对每一个 changeset，在部署时测试各服务之间的集成——用 [Grafana k6](https://k6.io/) 测试服务，用 [Flagger](https://flagger.app/) 处理与 Kubernetes 的交互。

## 拼图的各个部分

[Grafana k6](https://k6.io/) 主要是一个性能测试工具——想了解我们怎么用它做压测，可以看[这篇文章](/blog/2021/08/23/how-we-use-the-k6-load-testing-tool-for-developing-grafana/?pg=blog&plcmt=body-txt)——它非常灵活。你不仅能写面向性能的负载测试，也能写结构化的测试用例、冒烟测试，或者任何会打到服务 HTTP API 的工作流。响应可以用各种断言来校验，响应的属性还能用来构造后续请求。k6 的一个好处是基于 JavaScript，因此有更大的灵活性。

下面是一个简单例子：调用一个 API 并检查请求耗时。

```
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
   duration: '1m',
   vus: 1,
   thresholds: {
       http_req_duration: ['p(95)<500'],
   },
};

export default function () {
   const res = http.get('https://test.k6.io');
   sleep(1);
}
```

来自 Weaveworks 的 [Flagger](https://flagger.app) 用于分析 Kubernetes 部署。它支持 canary 或蓝绿发布、A/B 测试和流量镜像（shadowing）。它支持查询多种指标来源，以在流量从旧版本切走之前、切换过程中和切换之后判断 canary 的健康状况。

单独使用时，Flagger 依赖外部流量和服务暴露的指标来判断新部署是否健康。为了模拟外部流量，它还提供了一个 load tester，可以在把 canary 完全暴露给用户之前产生流量。

Flagger 通过一个名为 Canary 的 Kubernetes 资源来配置。下面是一个简单例子：

```
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: my-app
  namespace: my-app
spec:
  analysis:
    interval: 1m # How long between iterations
    iterations: 1 # How many iterations (increase traffic + analysis)
    threshold: 2 # How many failed analyses before canary fails
    metrics: ... # list of metrics to check at each iteration (not covered in this article)
  service: # description of the service to be created by Flagger
    name: my-app
    port: 80
    targetPort: 80
  targetRef: # reference to the workload managed by Flagger
    apiVersion: apps/v1
    kind: Deployment
    name: my-app
```

这个 Canary 资源创建后，`my-app` 的部署配置会被复制成一个 `my-app-primary` 部署，而 `my-app` 部署会被缩容。当有新版本时，`my-app` 被扩容、测试，然后晋升为 `-primary`。

## 把 Grafana k6 和 Flagger 合起来用

在 Grafana Labs，我们的目标是确保每一次投产部署都正确。我们还希望追踪部署的各种属性，比如各版本随时间变化的平均请求耗时。

Grafana k6 和 Flagger 单独都做不到这些。k6 对部署没有任何控制能力，它只能指向一个 runner 能访问到的、已存在的服务。Flagger 则没有一套适用于所有 HTTP 服务的测试方案：它自带的 load tester 无法根据响应来否决一个 canary——它是一个 fire-and-forget 客户端。这意味着所有被测服务都必须适当地埋好指标，而且复杂测试用例根本写不出来。

但把这两个工具组合起来，就能得到完整方案。

下图是补齐之后的一次 canary 生命周期：

{{< figure src="/images/posts/grafana/913-deployment-time-testing-with-grafana-k6-and-flagger/01-canary-flow.svg"
    caption="部署时测试的链路：新版本扩容后 Flagger 触发 pre-rollout webhook，webhook 调 k6 跑脚本，脚本不过就不切流量。" >}}

要补上 Flagger 与 k6 之间的这层集成，缺的只是一个简单的 Flagger webhook handler，代替 Flagger 去调用 k6。它和 Flagger 一起部署时，[「flagger-k6-webhook」](https://github.com/grafana/flagger-k6-webhook)提供了一个 pre-rollout 检查（在流量发往 canary 之前执行），可以跑任意 k6 脚本、通过 Slack 通知用户，并根据 k6 脚本里定义的 thresholds 让检查通过或失败。

每一个 canary 都可以用 Flagger webhook 单独配置。配置里传的是完整的 k6 脚本，这意味着用于此目的的脚本同样可以在本地开发时运行，或用于其他流程。

下图对比了两者单独使用与组合之后的差异：

{{< figure src="/images/posts/grafana/913-deployment-time-testing-with-grafana-k6-and-flagger/02-why-combine.svg"
    caption="为什么必须组合：Flagger 管流量切换与编排，k6 管「这次改动到底对不对」，两者的空白恰好互补。" >}}

下面是前面两个例子（k6 与 Flagger）合并后的样子：

```
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: my-app
  namespace: my-app
spec:
  analysis:
    interval: 1m
    iterations: 1
    threshold: 2
    metrics: ...
    webhooks:
      - name: k6-load-test
        timeout: 5m
        type: pre-rollout
        url: http://k6-loadtester.flagger/launch-test
        metadata:
          slack_channels: flagger-test
          script: |
            import http from 'k6/http';
            import { sleep } from 'k6';

            export const options = {
                duration: '1m',
                vus: 1,
                thresholds: {
                    http_req_duration: ['p(95)<500'],
                },
            };

            export default function () {
                const res = http.get('https://test.k6.io');
                sleep(1);
            }
  service: ...
  targetRef: ...
```

> 💡 **译注**：注意 `type: pre-rollout` 与 `thresholds` 的分工——Flagger 只负责「在什么时候问」，它甚至不知道 k6 判定的细节；真正的通过/失败标准写在 k6 脚本的 `thresholds` 里（这里是 p95 延迟小于 500ms）。这种设计的好处是判定逻辑跟工具解耦：你可以随时改脚本、加断言（比如检查响应体里的某个字段），而不需要动 Flagger 的任何配置。也正因为判定发生在「切流量之前」，失败时用户完全无感。

目前，测试运行产生的日志和结果最容易通过 Slack 查看。Flagger 和「flagger-k6-webhook」都原生支持 Slack，所以当两者都开启 Slack 集成后，消息会按你预期的顺序出现。

有了这些部件，手工测试流程现在可以被「代码化」并自动化。这也是记录关键 API 端点、它们的预期行为以及测试方式的好办法。无论对刚接手服务的新开发者，还是准备提改动的老手，这都是极有价值的信息。

## 在 Grafana k6 Cloud 中观察结果

> 更新：Grafana k6 的负载与性能测试现在已原生集成在 Grafana Cloud 中。现有 k6 Cloud 客户不受影响，他们会在之后某个时间迁移到新的体验。[开始使用 Grafana Cloud k6 →](/auth/sign-up/create-user?pg=blog&plcmt=body-txt)

这套集成还能再升一级：用 [Grafana k6 Cloud](https://k6.io/cloud/) 接收所有版本测试的结果。需要强调的是，测试仍然跑在 load tester 进程里，而不是用 k6 Cloud 的 runner。（具体配置方式见 [webhook 文档](https://github.com/grafana/flagger-k6-webhook#using-k6-cloud)。）

下面是我们某个服务的截图，可以看到许多次部署随时间变化的结果总览：

![Grafana k6 Cloud 中多次部署的测试结果总览](https://a-us.storyblok.com/f/1022730/357417fc88/k6-cloud.png)

想查看每个不同请求结果的详细视图，只需点击对应的那次运行即可。

## 下一步

「Flagger-k6-webhook」集成已经相当能用了，但我们会随需求继续修复和改进它。不过，真正承担主要工作的是 Grafana k6 和 Flagger——两个极其活跃的项目——而不是这层集成本身。

在 Grafana Labs，我们已经有非常成功的试点项目在内部扩大这项服务的使用范围，各团队也发现了大量潜在用例。比如，我们将会探索如何在服务部署后测试它与 Slack 或邮件的集成。希望这能带来新特性和易用性改进，让社区也从中受益。

如果有任何问题或反馈，欢迎来[仓库的 discussion 区](https://github.com/grafana/flagger-k6-webhook/discussions)找我们！

---

## 总结

- **缺的从来不是工具，而是粘合层**：k6 会测但不会部署，Flagger 会部署但不会按响应判定，一个几百行的 webhook 就把两边接上了。
- **判定时机决定了用户体验**：把测试放在 `pre-rollout`，失败时根本没有用户流量打到坏版本上；如果放在 canary 分析阶段，就只能靠错误率这类指标事后发现。
- **脚本即配置**：整段 k6 脚本进 CR，带来两个好处——变更走 Git review，且同一脚本能在本地复现同样的检查。
- **注意 k6 Cloud 的角色**：它在这里只是「结果汇聚与跨版本对比」，执行者仍是 loadtester 进程，部署环境必须能访问到 `url` 里那个 webhook 地址。
- **适用边界**：这套组合适合「HTTP API 能被脚本化验证」的服务；那些只能靠面板肉眼判断的交互，仍需要人工介入。
- **副作用是文档化**：把关键端点的预期行为写成断言，比写一份容易过期的接口文档更持久。

一句话概括：在真实流量到达之前，用可版本化的脚本替你把新版本「跑一遍」，并让这次运行拥有一票否决权。
