# CI/CD 可观测性：从 CD 流水线中提取 DORA 指标

> 原文标题：CI/CD observability: Extracting DORA metrics from a CD pipeline
> 原文链接：https://grafana.com/blog/ci-cd-observability-extracting-dora-metrics-from-a-cd-pipeline/
> 发布日期：2024-03-27

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 至于变更前置时间，我们在仪表盘里展示均值，同时加一个 0.9 分位数，以便更好地发现离群值
- 这意味着我们想让测试用例保持简单：单个服务，带一条 CI 流水线，当默认分支上有新提交时产出一个 Docker 镜像
- 它通过提供开放的指南与工具来度量、收集和搬运遥测信号的关键部分 —— 指标、链路与日志 —— 从而帮助实现可观测性
- 创建一个 Grafana Incident 指标采集器，它监听 Grafana Incident 针对特定事件发出的 webhook

## 导读

去年 11 月，Dimitris 与 Giordano Ricci 写了一篇关于 [CI/CD 可观测性](https://grafana.com/blog/2023/11/20/ci-cd-observability-via-opentelemetry-at-grafana-labs/?pg=blog&plcmt=body-txt)的博客，探讨了如何提取 trace 与 metric，以便更好地理解 CI/CD 系统内部可能存在的问题。那篇文章聚焦于从持续集成（CI）系统取数据，在社区里引起了很大共鸣。（全文分 5 个小节展开。）

---

基于这项工作，Dimitris、Horst 与 Zack Zehring 在 [Grafana Labs 最近一次黑客松](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=blog&plcmt=body-txt)中，着手探索如何把这种方法从 CI 领域扩展到持续交付（CD）的世界。我们的重点是找出办法，从我们一些内部服务的 CD 工作流中提取 DevOps Research and Assessment（DORA）指标。

## 被观测的系统

为了把背景讲清楚，我们先快速看看想监控的那套部署。我们的主要目标是探索各种方案、为获取 DORA 指标做出一个概念验证（proof-of-concept）。这意味着我们想让测试用例保持简单：单个服务，带一条 CI 流水线，当默认分支上有新提交时产出一个 Docker 镜像。镜像构建完成后，会在 [Argo Workflows](https://argoproj.github.io/workflows/?pg=blog&plcmt=body-txt) 里创建一个工作流，把镜像推到一个 staging 环境。相关测试执行完之后，需要人工审批，该工作流才会继续把同一个 Docker 镜像推到生产环境。

虽然这个工作流会做一些基本的健康检查，但部署始终有引发故障的风险。因此，我们也通过 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt) 跟踪这类事件 —— 人们可以在那里协作把服务恢复上线。

## 为什么 DORA 指标值得关注？

如果你在运营 CI/CD 流水线（比如上面提到的工作流），你会想知道它们的表现如何。变更到生产要花多久？我们怎么应对故障？我们多久引入一次会导致失败的变更？DORA 指标已经演变成一套行业标准，用来帮助回答这些问题，并在总体上判断一个组织内软件交付的有效性。它们大致分为三个关注领域：

### 速度（Velocity）

- **部署频率（Deployment frequency）：**这更像一个宏观指标，让我们衡量部署的频率。如果我们部署得频繁，说明我们能快速把新功能或修复带给终端用户。通常认为部署频率高是件好事，因为这往往意味着交付物更小，而更小的交付物应该包含更少的问题。
- **变更平均前置时间（Mean lead time for changes）：**与部署频率类似，我们希望把新功能与修复快速交付给终端用户。这个指标帮我们判断：一项具体的变更（或提交）平均要花多久才能穿过各个流程、一路走到生产环境。这里的目标是前置时间要短。

### 稳定性（Stability）

- **变更失败率（Change failure rate）：**指的是部署到生产环境中导致「失败」的部署所占的百分比。简单说，它告诉我们更新多久会造成真正的问题。变更失败率高意味着更不快乐的用户。这个指标帮我们找出部署中的薄弱环节，从而能在它们变成真正的问题之前主动行动。变更失败率低意味着团队在部署前的验证做得不错，既带来更顺畅的用户体验，也促进了平台/产品的持续改进。
- **平均恢复时间（Mean time to recovery）：**与变更失败率类似，它衡量团队从生产故障中恢复的速度。这很重要，因为问题修得越快，烧掉的钱越少，对客户的影响也越小。同时，没人喜欢干等自己的服务恢复上线。这个指标数值小能让用户开心，但意义不止于此：它也让 IC（事故指挥官）与管理者安心，知道抑制问题比以往更容易。当然，这一切都取决于良好的文档，以及主动在问题影响用户之前就着手处理。

第三个关注领域是*可靠性（reliability）*，它大致涵盖服务的各种运营层面，超出了部署本身。这些指标与服务等级目标（[service level objectives](https://grafana.com/blog/2022/04/18/service-level-objectives-how-slos-have-changed-the-business-of-observability/?pg=blog&plcmt=body-txt)，SLO）紧密相关，确保系统持续满足既定性能预期。因此，我们宣布它不在这次黑客松项目的范围内。

## 我们是怎么拿到数据的

为了得到这些指标，我们搭了一条数据管道，从 Argo Workflows 与 Grafana Incident 一直通到 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)（存储 trace）和 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)（存储 metric）：

%3Aquality(90)%2F&w=3840&q=75)

为了拿到工作流维度的指标，我们写了一个小小的 Kubernetes controller/informer，叫「Argo Workflows OTEL exporter」，它监控 Argo Workflows 所管理资源的变化，并提取 metric 与 trace 数据。

为了拿到与事故相关的数据，我们为 Grafana Incident 写了一个 webhook 接收器，它也会把指标推出去。

随后这两路数据流都被收进一个 [otel-collector](https://github.com/open-telemetry/opentelemetry-collector-contrib) 实例，这样我们就能从收集到的 trace 里再提取更多指标，而不必把过多逻辑塞进 Argo Workflows OTEL exporter。

最后，otel-collector 把指标与 trace 分别送进 Mimir 与 Tempo，这样就可以在一个 Grafana 实例里做可视化。

下面几节我们会进一步讲清楚这些组件具体是怎么帮我们得到特定指标的。

### DORA 指标：速度

速度类指标全都关于部署过程，关注某段代码到达生产环境所需的时间。为此，我们实现了一个很小的 Kubernetes informer，它监视 Argo Workflows 创建的 Workflow 资源，并在它们完成时生成 OTEL 指标与 trace。

这一类里的两个指标中，**部署频率**更容易提取：我们只需要找出哪些 Workflow 资源直接参与把产物推到生产，然后统计在特定时间窗口里跑了多少个。下面这条 PromQL 查询基本就能做到：


```
sum(cd_argoworkflows_count_total{workflow_group="backstage"}) - min(cd_argoworkflows_count_total{workflow_group="backstage"} offset $__range)
```

**变更平均前置时间**就稍微麻烦一点。部署流水线通常对具体的变更一无所知。它只关心：拿一个产物（例如一个 Docker 镜像）、更新生产环境的配置去用这个镜像、然后等这次 rollout 成功。为了绕开这一点，我们把来自 GitHub 的额外元数据（其中包含相关提交的日期等）带进部署工作流。然后我们计算从该提交创建到工作流结束之间的时间，把结果推进一个按项目维度记录前置时间的 histogram，并用类似下面这样查询它：


```
cd_argoworkflows_leadtime_sum{workflow_group="backstage"} / cd_argoworkflows_leadtime_count{workflow_group="backstage"}
```

这两个都是纯指标，但我们也希望有一套更细的数据集可供后处理。为此，这个 Kubernetes informer 还会为每个完成的 Workflow 资源生成一条 trace，其中不仅包含工作流的信息，也包含每一步执行的时间信息。与指标类似，这些 trace 被转发到我们中心的 otel-collector 实例，在那里被处理，并用 [spanmetrics connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/connector/spanmetricsconnector/README.md) 生成一些额外的指标。最后，otel-collector 把原始 trace、原始指标和派生指标发送到我们的 Tempo 与 Mimir 实例，以便在仪表盘里渲染：

%3Aquality(90)%2F&w=3840&q=75)

仪表盘用简单的 value panel 呈现这些数据，突出显示给定时间段内被跟踪的工作流数量。此外，我们觉得给出指向实际工作流 trace 的链接会很有用，下面可以看到一个示例。至于变更前置时间，我们在仪表盘里展示均值，同时加一个 0.9 分位数，以便更好地发现离群值。请注意，截图里的数值只是从多次测试运行中收集的示例。

%3Aquality(90)%2F&w=3840&q=75)

### DORA 指标：稳定性

为了计算稳定性指标，我们集成了 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt)。这让我们有能力基于真实事故计算指标，而这些事故由生产环境中实时发生的故障引发。我们的实现方式如下：

- 创建一个 Grafana Incident 指标采集器，它监听 Grafana Incident 针对特定事件发出的 webhook。
- 收到 webhook 时，生成指标并通过一个 GRPC 服务推送到 OpenTelemetry receiver。
- OpenTelemetry receiver 随后用 [Grafana Agent](https://grafana.com/oss/agent/?pg=blog&plcmt=body-txt) 把指标推给 Prometheus Remote-Write，于是这些指标就能在我们的 Grafana 仪表盘里展示。

下面通过几张图给出一个小演示：

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

对于**变更失败率**指标，我们用了下面这条查询：


```
sum(cd_incidents_count_total{service_name="argo-workflows-otel-exporter", repo="enghub", status="active"}) / sum(cd_argoworkflows_count_total{service_name="argo-workflows-otel-exporter", workflow_group="enghub"})
```

它被解读为：在特定时间窗口内，事故总数除以部署总数。

对于**恢复服务时间**指标，我们用 [Grafana Incident 数据源](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/visualize-data/?pg=blog&plcmt=body-txt)来查询该服务的指标。这样我们就能依据发起事故时打上的 label 来查询事故。（更多关于如何查询该数据源的内容见[这里](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/visualize-data/?pg=blog&plcmt=body-txt#example-queries)。）所有活动中的事故（即未设置 `time_to_resolve` 变量的事故）都标记为 **Pending**，已解决的事故则显示实际的解决耗时值。

## 为什么用 OpenTelemetry，它如何使能可观测性？

如前所述，这次黑客松项目里我们用了 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。它通过提供开放的指南与工具来度量、收集和搬运遥测信号的关键部分 —— 指标、链路与日志 —— 从而帮助实现可观测性。它还建立了一套跨信号、跨服务共享遥测信息的通用方法，并提出命名规则（语义约定 semantic conventions），以确保来自各种应用的遥测数据能被可观测性工具与厂商轻松关联和分析。（*如果你想进一步了解 OpenTelemetry 的作用，我们推荐* *[Daniel Gomez Blanco 的书](https://www.oreilly.com/library/view/practical-opentelemetry-adopting/9781484290750/)* *。*）

在我们的例子里，我们用 Grafana、Mimir、Tempo 与 Grafana Incident 来提取 DORA 指标，它们都兼容 OpenTelemetry。同样地，我们也可以用其他数据源达到相同目的，或者替换掉 Grafana Incident。例如，我们本可以用 GitLab label 之类的东西来创建事故。

事实上，我们相信 CI/CD 可观测性的广泛采用，很可能需要 OpenTelemetry 标准的更广泛采用。这将涉及创建适配 CD 流程的新命名规则，并调整 CD 的某些方面（尤其是遥测与监控方面）以符合 OpenTelemetry 指南。尽管需要这些调整，但更好的兼容性与贯穿 CD 流水线的标准化遥测流转所带来的收益，会让这份努力值得。

在一个我们关心的指标不论用哪个工具生成事故都具有相同含义与约定的世界里，OpenTelemetry 将是厂商无关的，按需收集数据即可。正如前面所说，你可以从一个服务换到另一个 —— 例如从 GitLab 换到 GitHub —— 也不会有差别，因为进来的数据遵循相同的约定。

下图把整套数据流串起来看：

```
   Argo Workflows                        Grafana Incident
   工作流状态变化                          事故 / 告警事件
        │                                      │
        │  watch（K8s informer）                │  webhook
        ▼                                      ▼
 ┌──────────────────────────┐          ┌──────────────────────┐
 │ Argo Workflows           │          │ Incident metrics     │
 │ OTEL exporter            │          │ collector            │
 │  → OTEL metrics          │          │  → OTEL metrics      │
 │  → trace（每步耗时）      │          │  （经 gRPC）          │
 └────────────┬─────────────┘          └──────────┬───────────┘
              │                                   │
              └───────────────┬───────────────────┘
                              ▼
                   ┌─────────────────────┐
                   │ otel-collector      │
                   │  spanmetrics        │
                   │  connector（派生指标）│
                   └──────┬───────┬──────┘
                          │       │
                    trace │       │ metrics
                          ▼       ▼
                     ┌────────┐ ┌────────┐
                     │ Tempo  │ │ Mimir  │
                     └───┬────┘ └───┬────┘
                         └────┬─────┘
                              ▼
                        ┌──────────┐
                        │ Grafana  │  ← DORA 仪表盘
                        └──────────┘
```

两条数据源（工作流与事故）在 collector 处汇合，再分别落到 Tempo 与 Mimir，最后由 Grafana 统一渲染。也就是说，**DORA 指标不是从流水线里直接导出的，而是顺着遥测链路「顺手」派生出来的**。

> 💡 **译注**：几个关键点。第一，**DORA**（DevOps Research and Assessment）的指标体系经历过多次迭代，这里的四分法（部署频率、变更前置时间、变更失败率、恢复时间）是 2018 年后的主流版本；原文把可靠性列为第三领域并排除在外，实际上可靠性里常包含「可用性」这一项。第二，**`offset $__range`** 是 Grafana 的模板变量技巧：用它取「一个时间范围之前」的值，再与当前值相减，得到的就是所查看时间窗口内的增量 —— 这是在没有 `increase()`（该函数要求 counter 语义完整）时，对 gauge 型累计计数求窗口增量的常见写法。第三，**spanmetrics connector** 属于 Collector 的 connector 类组件（不是 processor），它把 trace 当作输入、把 metric 当作输出，因此位于 pipeline 的交界处。第四，部署频率这类「计数」在 Prometheus 里如果是以 gauge 形式暴露的累计值，语义上并不是真正的 counter，做 `rate()` 会得到错误结果，这也是原文改用相减的原因。

## 展望

目前这个实现还只是一个概念验证。不过我们认为，一旦投入生产，我们能够收集到的数据将帮助我们优化这个服务以及其他内部服务的部署流程。**变更平均前置时间**尤其应该能帮我们优化交付物的粒度，同时也能发现各条流水线里耗时超出必要程度的步骤。稳定性指标则会帮我们更全面地了解服务在部署之后发生了什么，并把这些认知反馈回前面的环节。

从学习的角度来说，这次黑客松帮助更多人了解了 CI/CD 可观测性这个主题，也让我们看到了现有工具链中的一些空白 —— 未来去探索会很有意思！

### 后续步骤的想法

- 把这些贡献回 [CNCF CI/CD Observability 工作组](https://cloud-native.slack.com/archives/C0598R66XAP)。
- 与日志做更多集成。从 Argo Workflows 与 Grafana Incident 取日志，并让它们在仪表盘里可访问。
- 创建一个负责 DORA 指标的 Grafana 应用插件。
- 把 argo-workflows-otel-exporter 变成一个真正的 receiver，并把它开源到[这里](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 至于变更前置时间，我们在仪表盘里展示均值，同时加一个 0.9 分位数，以便更好地发现离群值
- 这意味着我们想让测试用例保持简单：单个服务，带一条 CI 流水线，当默认分支上有新提交时产出一个 Docker 镜像

**行文脉络**

- 被观测的系统
- 为什么 DORA 指标值得关注？
- 我们是怎么拿到数据的
- 为什么用 OpenTelemetry，它如何使能可观测性？
- 展望

*（本段由正文结构与核心要点自动整理。）*
