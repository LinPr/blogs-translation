# 用 Prometheus 和 Linkerd 在 Kubernetes 上设置服务等级目标（SLO）指南

> 原文标题：A guide to setting up Kubernetes Service Level Objectives (SLOs) with Prometheus and Linkerd
> 原文链接：https://www.cncf.io/blog/2020/11/13/a-guide-to-setting-up-kubernetes-service-level-objectives-slos-with-prometheus-and-linkerd/
> 发布日期：2020-11-13
> 原文作者：Kevin Leimkuhler

---

## 核心要点

- SLO 最难的部分不是算公式，而是**拿到一致、统一的指标**；服务网格恰好免费提供这一层，Linkerd 无需配置就给出成功率、延迟、请求量这三类 golden metrics。
- 一个 SLO 由三要素构成：SLI（指标）、objective（阈值）、time window（时间窗口）；「7 天内成功率 80%」意味着这 7 天里有 20% 的请求可以失败。
- 错误预算公式是 `1 - [(1 - compliance) / (1 - objective)]`，其中 compliance 是时间窗口内实测的 SLI；示例中 84.61% 的实测成功率、80% 的目标，对应剩余预算 23.12%。
- 计算链路完全用 PromQL 完成：`increase()` 取窗口增量、`sum() by (...)` 做聚合、用 `ignoring(classification)` 让成功数除以总数得到 compliance。
- 把最终表达式直接贴进 Grafana 面板即可得到「7 天错误预算」曲线；再去掉 `deployment="voting"` 标签就能覆盖整个命名空间，但前提是这些服务的 objective 相同。
- 算出一个服务很容易，把 SLO 变成可行动的运维能力才是真正的工作量：要一致地覆盖全平台、要把结果送到需要它的人手上、要在预算快速消耗时真的采取动作。

## 导读

这篇教程回答的是「在 Kubernetes 上怎么从零做出一个可用的服务健康 SLO」。作者先论证为什么 SLO 与 Kubernetes、服务网格天然契合，然后以 Emojivoto 的 voting 服务为例，把 SLI → compliance → error budget 的计算过程拆成一条条可直接复制的 PromQL，最后接到 Grafana 面板上。真正值得带走的不只是那条错误预算公式，而是「指标一致性决定了 SLO 可不可行」这个判断：网格给的统一 golden metrics 省掉了最贵的一步。读完之后你应该能判断自己的环境里 SLO 卡在哪一环——是指标、是覆盖范围，还是「算出来之后没人动」。

---

## 有了服务网格，SLO 简单得多

在本教程中，你将学会如何用 [Prometheus](https://prometheus.io/)（开源时序数据库）和 [Linkerd](https://linkerd.io/)（开源超轻量服务网格）在 Kubernetes 上轻松创建服务健康 SLO。你会看到服务网格如何解决 SLO 中最难的部分之一：为你想要度量的对象拿到一致的指标。

但在开始之前，我们先弄清为什么 SLO 与 Kubernetes 是天生一对。

## 为什么 Kubernetes 与服务网格需要 SLO

SLO（service level objective，服务等级目标）近来成为刻画应用可靠性的热门工具。正如[Google SRE 书](https://landing.google.com/sre/sre-book/toc/)所述，SLO 是应用开发者与 SRE 团队显式表达应用风险容忍度的方式：先定义什么程度的失败是可接受的，再据此做风险与收益的权衡决策。

对于平台所有者——他们关注的不是某个应用，而是底层平台——SLO 还有另一种用法：它提供了一种在不了解服务运维历史的前提下理解平台之上服务健康状况的方式。这在 Kubernetes 中特别有用，因为你可能在几十个集群里跑着成百上千个服务。与其去理解每个服务的运维上下文，不如用 SLO 获得「与上下文无关」的判断。（参见 [SLOs vs metrics for Kubernetes](https://buoyant.io/2020/09/24/service-level-objectives-for-kubernetes/)。）

幸运的是，在 Kubernetes 上获得服务健康 SLO 比你想的要容易得多。这是因为 SLO 最难的部分之一就是拿到一致、统一的指标，而这恰恰正是服务网格所做的事！例如 Linkerd 为你的所有服务提供统一且一致的 **golden metrics** 层——成功率、延迟、请求量——且零配置。有了 Linkerd 的指标，做出基本的服务健康 SLO 就只剩下一点算术。

（当然，服务网格并不是 SLO 的完整答案，它捕获不到应用特有的指标。但至少对于成功率和延迟这类通用的服务健康度量，你可以通过取用网格数据轻松构建服务健康 SLO。）

我们用一个演示用例动手实践。

## 用 Linkerd 和 Prometheus 计算 SLO

本教程中，我们将为一个运行在 Kubernetes 上的 gRPC 服务设置一个带滚动窗口的基本成功率 SLO。当然，这里用的技术同样适用于其他类型的指标与 SLO。

首先回顾 Linkerd 如何捕获 golden metrics。当 Linkerd 被加入一个服务后，它会自动对进出该服务 Pod 的所有 HTTP 与 gRPC 调用进行插桩。它记录这些调用的响应分类与延迟，并聚合到一个内部的 Prometheus 实例中。这个 Prometheus 实例为 Linkerd 的仪表盘与 CLI 提供数据，包含所有被纳入网格的服务的 golden metrics 观测值。

因此，要达到我们的目标，就需要把存放在 Linkerd 的 Prometheus 中的成功率指标变成一个 SLO。

下图展示这条链路中各角色的分工——指标由网格产生，PromQL 负责归一化，最后才成为面板上可读的预算数字：

{{< figure src="/images/posts/cncf/099-a-guide-to-setting-up-kubernetes-service-level-objectives-slos-with-prometheus-and-linkerd/01-flow.svg" caption="从 golden metrics 到错误预算：sidecar 记录响应分类，PromQL 计算 compliance，再按公式折算成剩余错误预算。" >}}

### 准备：连接 Kubernetes 集群并安装 Linkerd CLI

从最基础的开始。我们假设你有一个可用的 Kubernetes 集群，以及指向它的 `kubectl` 命令。本节会带你走一遍[Linkerd 入门指南](https://linkerd.io/2/getting-started/)的精简版，在这个集群上安装 Linkerd 与一个演示应用。

首先安装 Linkerd CLI：

```
curl -sL https://run.linkerd.io/install | sh

export PATH=$PATH:$HOME/.linkerd2/bin
```

（也可以直接从 [Linkerd releases 页面](https://github.com/linkerd/linkerd2/releases/)下载。）

校验你的 Kubernetes 集群能承载 Linkerd；安装 Linkerd；再校验安装结果：

```
linkerd check --pre

linkerd install | kubectl apply -f -

linkerd check
```

最后安装我们要使用的 “Emojivoto” 演示应用：

```
curl -sL https://run.linkerd.io/emojivoto.yml \
  | linkerd inject - \
  | kubectl apply -f -
```

到这里我们就准备好获取真实指标了。不过先聊一聊 SLO 中最重要的那个数字：错误预算。

### 错误预算

错误预算可以说是 SLO 中最重要的部分。但它究竟是什么，我们又如何得到一个错误预算？

从一个例子开始。假设你认定自己的服务必须满足**「以最近 7 天为度量窗口，成功率 80%」**。这就是我们的 SLO。我们可以把这句话拆成三个基本组成部分：*service level indicator（SLI）*，也就是指标；*objective*，也就是阈值；以及*时间窗口*。本例中：

**SLI**：服务的成功率

**Objective**：80%

**Time window**：7 天

这个 SLO 意味着，在 7 天滚动窗口内，所有请求中有 20% 失败也不算问题。那么，错误预算就是衡量在时间窗口内我们「消耗」了这 20% 中的多少。

举例来说，如果过去 7 天里我们 100% 的响应都成功，那么错误预算还剩 100%——没有任何响应失败。反过来，如果过去 7 天成功率是 80%，那么错误预算就只剩 0%。而如果这段时间的成功率**低于** 80%，错误预算就是**负数**，我们也就违反了 SLO。

错误预算按下面这个公式计算：

**Error budget = 1-[(1-compliance)/(1-objective)]**

其中 *compliance* 就是在时间窗口内实测的 SLI。因此，要计算错误预算，我们在时间窗口内测量 SLI（得到 compliance），再与 objective 比较。

> 💡 **译注**：这个公式的直觉是「把实际失败率折算成允许失败率的比例」。分母 `1-objective` 是预算总量（本例 20%），分子 `1-compliance` 是实际失败率（本例 15.39%），两者相除得到「已消耗比例」，用 1 减去就是「剩余比例」。这也解释了为什么 compliance 低于 objective 时预算是负数：消耗超过 100%，是负债而不是结余。

### 用 Prometheus 计算错误预算

好，回到键盘前。我们先通过 port-forward 访问上一步安装的 Linkerd 控制面里的 Prometheus 实例：

```
# Get the name of the prometheus pod
$ kubectl -n linkerd get pods
NAME                                      READY   STATUS    RESTARTS   AGE
..
linkerd-prometheus-54dd7dd977-zrgqw       2/2     Running   0          16h
```

把这个 Pod 的名字记为 PODNAME，现在可以执行：

```
kubectl -n linkerd port-forward linkerd-prometheus-PODNAME 9090:9090
```

现在可以打开 `localhost:9090`，开始试用 Prometheus 的查询语言 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)。

（Prometheus 仪表盘截图）

本教程不需要完整掌握语法，但浏览一遍[示例](https://prometheus.io/docs/prometheus/latest/querying/examples/)建立熟悉度肯定有帮助！

### 构建我们的 Prometheus 查询

上面的例子里，100% 和 80% 的响应是成功的——这就是该时间段内的 *compliance* 数字。我们先用一个 Prometheus 查询把它算出来。服务方面，我们使用 Emojivoto 的 voting 服务，它作为 Deployment 资源存在于 emojivoto 命名空间中。

首先，弄清 voting Deployment 一共有多少响应：

*查询*：

```
response_total{deployment="voting", direction="inbound", namespace="emojivoto"}
```

*结果*：

```
response_total{classification="success",deployment="voting",direction="inbound",namespace="emojivoto",..} 46499
response_total{classification="failure",deployment="voting",direction="inbound",namespace="emojivoto",..} 8652
```

这里看到两条结果，是因为指标按它们唯一不同的那个标签值 `classification` 被分开了。我们有 46499 个成功响应和 8652 个失败响应。

在此基础上，加上 `classification="success"` 标签和 `[7d]` 时间范围，就能看到过去 7 天每个时间点上的成功响应数：

*查询*：

```
response_total{deployment="voting", classification="success", direction="inbound", namespace="emojivoto"}[7d]
```

这个查询的响应很大，但我们可以用 `increase()` 和 `sum()` 两个 PromQL 函数简化它，并通过按标签分组来区分不同取值：

*查询*：

```
sum(increase(response_total{deployment="voting", classification="success", direction="inbound", namespace="emojivoto"}[7d])) by (namespace, deployment, classification, tls)
```

*结果*：

```
{classification="success",deployment="voting",namespace="emojivoto",tls="true"} 26445.68142198795
```

这意味着过去 7 天里 voting Deployment 大约有 26445 个成功响应（小数来自 `increase()` 计算机制）。

据此，我们可以把这个数字除以总响应数来算出 compliance——只需去掉 `classification="success"` 标签：

*查询*：

```
sum(increase(response_total{deployment="voting", classification="success", direction="inbound", namespace="emojivoto"}[7d])) by (namespace, deployment, classification, tls) / ignoring(classification) sum(increase(response_total{deployment="voting", direction="inbound", namespace="emojivoto"}[7d])) by (namespace, deployment, tls)
```

*结果*：

```
{deployment="voting",namespace="emojivoto",tls="true"} 0.846113068695625
```

可以看到过去 7 天有 84.61% 的响应是成功的。

### 计算错误预算

我们已经拿到了计算剩余错误预算所需的核心查询。现在只需把它们代入上面的公式：

**Error budget = 1-[(1-compliance)/(1-objective)]**

代入我们 80%（0.8）的 objective：

*查询*：

```
1 - ((1 - (sum(increase(response_total{deployment="voting", classification="success", direction="inbound", namespace="emojivoto"}[7d])) by (namespace, deployment, classification, tls)) / ignoring(classification) sum(increase(response_total{deployment="voting", direction="inbound", namespace="emojivoto"}[7d])) by (namespace, deployment, tls)) / (1 - .80))
```

*结果*：

```
{deployment="voting",namespace="emojivoto",tls="true"} 0.2312188519042635
```

在我们的例子中，voting Deployment 还剩 23.12% 的错误预算。

恭喜，你已经成功算出了第一个错误预算！

### 用 Grafana 呈现结果

数字很好，但漂亮的图表呢？你运气不错。Linkerd 安装了一个 Grafana 实例，我们可以通过 Linkerd 的仪表盘在本地访问它。

首先，运行 `linkerd dashboard` 命令加载 Linkerd 仪表盘。

现在点击对应的 Grafana logo，查看 emojivoto 命名空间的 Grafana 面板。

（带 Grafana 集成的 Linkerd 仪表盘）

向下滚动到 `deploy/voting`，可以看到 golden metrics 的面板：成功率、请求速率和延迟。我们来加一个剩余错误预算的面板。

（Grafana 上的 Linkerd 面板）

保持简单，我们把面板标题设为 **7-day error budget (success rate)**，并在 PromQL 查询框中填入上面最终的那条查询。

应用结果后，你现在应该有一个跟踪 voting Deployment 剩余错误预算的面板了。

（使用 Linkerd 指标在 Grafana 上展示的错误预算）

### 更进一步

有很多方式可以调整上面的查询以适配具体用例。

现在我们已经有了一张跟踪服务错误预算的图，可以使用 `rate()` 等额外的 PromQL 函数来跟踪服务的错误预算消耗速率（burn rate）。

如果你想换一种方式看待预算，可以试着改变数据的可视化形式。这里我选择了 Gauge，并加了阈值来指示是否需要担心。

（用 Gauge 展示的 7 天错误预算）

要跟踪 emojivoto 命名空间内所有服务的剩余错误预算，只需去掉 `deployment="voting"` 标签。请记住，这会假设该命名空间内所有服务都有相同的 80% objective。

（所有服务的 7 天错误预算）

## 从 SLO 到可行动的观测能力

你已经基于 Linkerd 的 golden metrics 为服务健康制定了 SLO、计算了错误预算，并用 Grafana 画出了它们。恭喜，你在用 SLO 了！

然后呢？

令人遗憾的是，即便做到了这些，要真正让 SLO 发挥作用仍有大量工作。你需要在平台内为每一个相关服务一致且统一地计算它们；你需要把结果送到组织里所有需要知道它的人手上；你还需要在错误预算快速下降时能够**采取行动**。没有这些配套，你的 SLO 只是一堆空数字。

在 Buoyant，我们深信 SLO，尤其是在 Kubernetes 场景下。这也是我们做 [Dive](http://dive.co/) 的部分原因——它让你点一下按钮就能设置 SLO。Dive 构建在 Linkerd 之上，用同样的指标自动跟踪集群中运行的所有服务。Dive 还提供出色的可分享仪表盘，可以发给团队其他人，能**预测**你什么时候会违反 SLO，以及许多其他有趣的功能。

（Dive 仪表盘展示 7 天窗口内的 SLO 合规度与错误预算）

无论最终你用 Dive 来管理 Linkerd 的服务健康 SLO，还是沿用我们上面讲的 Prometheus + Grafana 方案，都祝你在 SLO 之路上好运！

---

## 总结

- SLO 的瓶颈在指标一致性，不在公式；服务网格把「成功率/延迟/请求量」统一成一层 golden metrics，才让按服务逐个定义 SLO 变得可行。
- 三要素必须写清楚：SLI 是什么、objective 是多少、窗口多长。窗口一变，同一个服务的合规度与预算结论都会变。
- 错误预算的本质是「已消耗比例」的补数，因此 compliance 低于 objective 时会出现负预算，这不是计算错误而是负债信号。
- PromQL 的关键技巧是 `increase()` 取窗口增量加 `ignoring(classification)` 对齐两侧标签——忘记 `ignoring` 会导致除法的标签不匹配而结果为空。
- 服务网格的边界要承认：它看不到应用特有指标，所以业务级 SLO 仍需应用自身的指标埋点。
- 最容易踩的坑是「只算不用」：没有覆盖全平台、没有分享渠道、没有 burn rate 告警，SLO 就只是仪表盘上的一个数字。
