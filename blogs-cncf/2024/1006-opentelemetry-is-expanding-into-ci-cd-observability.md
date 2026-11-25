# OpenTelemetry 正在扩展进 CI/CD 可观测性

> 原文标题：OpenTelemetry Is expanding into CI/CD observability
> 原文链接：https://www.cncf.io/blog/2024/11/04/opentelemetry-is-expanding-into-ci-cd-observability/
> 发布日期：2024-11-04

---

## 核心要点

- OpenTelemetry Semantic Conventions **v1.27.0** 首次纳入 `CICD`、`artifacts`、`VCS`、`test`、`deployment` 五个命名空间，CI/CD 流水线第一次有了标准化的上报语言。
- 环境变量式 context / baggage 传播的 OTEP #258 已获批并合入，解决了「跨进程把 trace 串起来」这个前置问题。
- `vcs.repository.ref.revision` 这一个属性就能把一次部署回溯到具体代码版本，同时也是 DORA 指标（Change lead time、Failed deployment recovery time）的关键元数据。
- artifact 命名空间下的 attestation 属性对齐 SLSA 模型，第一次在可观测性与软件供应链安全之间建立了直接连接。
- CI/CD Observability SIG 成立于 2023 年 11 月，2024 年的目标还包括 VCS metric 约定、ArgoCD / GitHub / GitLab / Jenkins 的 tracing 原型，以及对接 CDEvents 与 Eiffel。
- 标准落地靠的是跨公司协作：Tekton、Jenkins、Grafana Labs、Dynatrace、Elastic、Honeycomb、Google、Microsoft 等都有成员持续投入。

## 导读

CI/CD 流水线长期以来是观测盲区：每一步都跑在独立进程里，工具各有一套上报格式，出了问题只能翻日志。这篇文章由 OpenTelemetry CI/CD Observability SIG 的两位负责人撰写，讲述他们如何用两年时间把「流水线可观测」推进成 OpenTelemetry 规范的一部分。核心成果是 SemConv v1.27.0 里的 CI/CD 属性集和 OTEP #258 的 context 传播方案，文章用 VCS 版本追踪和 SLSA 供应链安全两个例子说明了这些属性能做什么。读完之后你会知道：标准长什么样、还缺什么、以及现在就能从哪里参与。

---

*SIG 客座文章，作者 [Dotan Horovits](https://www.linkedin.com/in/horovits/) 与 [Adriel Perkins](https://www.linkedin.com/in/aqperkins/)，OpenTelemetry SIG CI/CD Observability 项目负责人。*

我们已经讨论了很多年：CI/CD 流水线需要一个通用的「语言」来上报和观测。现在，这门语言的头几个「词」终于进入了可观测性的「词典」——OpenTelemetry 开放规范。随着 OpenTelemetry Semantic Conventions v1.27.0 的发布，你可以在其中找到[专门用于上报 CI/CD 流水线的属性](https://opentelemetry.io/docs/specs/semconv/attributes-registry/cicd/)。

这是 [**OpenTelemetry 内的 CI/CD Observability 特别兴趣小组（SIG）**](https://github.com/open-telemetry/community/blob/main/projects/ci-cd.md) 长期努力的结果。第一阶段的核心里程碑已经完成，我们觉得是时候把它分享给全世界了。

> 💡 **译注**：Semantic Conventions（SemConv）是 OpenTelemetry 对「遥测数据该长什么样」的约定，规定了属性名、类型和语义。它不规定怎么采集、怎么传输，只规定采集出来的数据叫什么、值是什么含义。CI/CD 属性进 SemConv 的意义就在于此：以前 Jenkins 报一个 `job_name`、GitHub Actions 报一个 `workflow`，后端无法跨工具聚合；现在大家都用 `cicd.pipeline.name`，看板才可能通用。

## 工程师需要对 CI/CD 流水线有可观测性

[CI/CD 可观测性](https://medium.com/@horovits/fcc6c10c4987)对于确保软件高效、可靠地发布到生产环境至关重要。运转良好的 CI/CD 流水线会缩短 [DORA 指标中的 Lead Time for Changes](https://horovits.medium.com/improving-devops-performance-with-dora-metrics-918b9604f8e2)，并让团队能快速定位和修复损坏或 flaky 的流程，从而直接影响业务结果。把可观测性引入 CI/CD 工作流之后，团队可以实时监控流水线的健康状况和性能，看清瓶颈在哪里、哪些环节需要改进。

复用监控生产环境的那套成熟工具，组织就能把可观测能力延伸到发布周期，形成对软件交付的整体视角。无论开源还是商业工具，为 CI/CD 流水线挑选可观测性工具链时都不必重新造轮子。

## 标准化的必要性

然而，CI/CD 工具生态的多样性给端到端可观测性的一致性带来了挑战。每个工具都有自己的上报方式、格式和语义约定来描述流水线执行状态，工具链内部的碎片化会阻碍无缝监控。在工具之间迁移会非常痛苦，因为需要重新实现已有的看板、报告和告警。

当需要以统一方式监控发布流水线中涉及的多个工具时，情况更加棘手。这正是[开放标准与规范变得关键](https://horovits.medium.com/the-rise-of-open-standards-in-observability-highlights-from-kubecon-13694e732c97)的地方。它们创造了一种通用的、与工具和厂商无关的语言，让跨工具的可观测性得以连贯，并让团队对 CI/CD 流水线性能保持清晰、完整的视图。

标准化的需求不光体现在上面提到的语义约定上——也就是「用什么语言上报流水线里发生了什么」。上报如何在整个系统中传播同样需要标准化，比如流水线执行过程中派生子进程时该如何传递。这促使我们推动另一项标准化：用环境变量在进程之间传播 context 和 baggage。这是最近获批并合入的另一个重要里程碑。

> 💡 **译注**：Context Propagation（上下文传播）是可观测性里最容易被忽视的一环。一个流水线作业往往是 shell 脚本 fork 出 `docker build`、`mvn test` 这样的子进程，父进程里的 trace context 不会自动继承。OTEP #258 的做法是用环境变量承载 W3C Trace Context（类似 `TRACEPARENT`），子进程启动时读取并延续同一个 trace，这样一条流水线才能画成一张完整的调用图，而不是几十个互不相关的 span。

## OpenTelemetry：CI/CD 可观测性规范的自然归宿

这个认识促使我们寻找制定规范的合适途径。OpenTelemetry 已成为遥测生成与采集的标准。OpenTelemetry 规范要解决的正是这个问题：为遥测建立一套通用、与厂商无关的规范。而它隶属于云原生计算基金会（CNCF），可以保证其保持开放与厂商中立。作为 OpenTelemetry 的长期倡导者，把 OpenTelemetry 扩展到覆盖这个重要的 DevOps 用例，是再自然不过的事。

我们从两年前的一份 [OpenTelemetry 扩展提案（OTEP #223）](https://github.com/open-telemetry/oteps/pull/223)开始，提出把 OpenTelemetry 扩展到覆盖 CI/CD 可观测性用例的想法。同时，我们在 CNCF slack 上开了一个频道，把有同样想法的同好聚集起来，一起脑暴这件事该长什么样。频道逐渐壮大，我们很快发现这个问题在许多组织中都普遍存在。

结合技术监督委员会（TOC）以及 CNCF 内其他人的反馈，我们选择了另一条路径：申请在 OpenTelemetry 的 Semantic Conventions SIG（简称 SIG SemConv）下为该主题设立一个专门的工作组。得到他们的支持后，我们[正式成立了 CI/CD Observability SIG](https://github.com/open-telemetry/community/blob/main/projects/ci-cd.md)，把此前 slack 群里的讨论和目标正式化。

## OpenTelemetry 的 CI/CD Observability SIG

自 2023 年 11 月起，该 SIG 一直在与来自多家公司和开源项目的专家合作，制定 CI/CD 可观测性相关的语义标准。成立之初，我们决定 2024 年聚焦几个关键方向：

- 一套跨 CI/CD 系统的初始通用属性集。
- 开发原型，同时覆盖整体性属性和分信号（signal specific）属性。
- 推进把环境变量作为 context 传播器加入 OpenTelemetry 规范的提案（OTEP #258）。
- 制定把 OpenTelemetry 约定与 [CDEvents](https://cdevents.dev/docs/) 和 [Eiffel](https://eiffel-community.github.io/) 桥接的策略。

最初，我们的 SIG 在每周一更大的 Semantic Conventions 工作组会议上碰头。这给了我们很好的机会去摸索方向，研究和讨论如何完成路线图上的目标。这也让我们认识了许多 OpenTelemetry 社区的成员，就设计方案征求反馈，并获得后续推进的指引。OpenTelemetry Semantic Convention 工作组对 CI/CD 计划的支持非同寻常。

在完成并发布首个里程碑（见下文）之后，我们的 SIG 获得了在 [OpenTelemetry 日历](https://github.com/open-telemetry/community?tab=readme-ov-file#calendar)上[专属的会议时段](https://github.com/open-telemetry/community/pull/2293)：每周四太平洋时间 0600。小组在这里讨论当前和未来的工作，然后再带到周一的 Semantic Conventions 大会上。我们非常期待社区持续的支持与参与，一起推进这个关键的标准化领域。

下图示意 CI/CD 遥测从流水线跑到后端的大致路径：

{{< figure src="/images/posts/cncf/1006-opentelemetry-is-expanding-into-ci-cd-observability/01-flow.svg"
    caption="CI/CD 遥测链路：每个 stage 用同一套 SemConv 属性打 span，环境变量把 trace context 传给下一个进程，Collector 统一处理后写入后端。" >}}

## CI/CD 已进入最新的 OpenTelemetry Semantic Conventions

经过数月迭代和反馈，[第一组 Semantic Conventions 已合入](https://github.com/open-telemetry/semantic-conventions/pull/1075)，随 v1.27.0 发布。这次变更带来了 `CICD`、`artifacts`、`VCS`、`test` 和 `deployment` 等命名空间下的第一批基础语义。这对 CI/CD Observability SIG 乃至整个行业都是一个重要里程碑。它打下了基础，让我们小组的其他目标得以成形并走向实现。

下图把这条发布链路和对应的命名空间摆在一起：

{{< figure src="/images/posts/cncf/1006-opentelemetry-is-expanding-into-ci-cd-observability/02-pipeline-semconv.svg"
    caption="source → build → test → deploy 各阶段分别落到 vcs.*、artifacts.*、test.*、deployment.* 命名空间，属性统一之后跨工具追踪才成立。" >}}

但这到底意味着什么？它带来什么价值？我们来看两个命名空间的真实例子。

### 从版本控制系统（VCS）追踪发布的版本

[版本控制系统（VCS）属性](https://opentelemetry.io/docs/specs/semconv/attributes-registry/vcs/)覆盖了 VCS 中常见的多个领域，比如 refs 和 changes（pull/merge request）。`vcs.repository.ref.revision` 属性是一块关键的元数据。当 GitHub、GitLab 这样的版本控制系统发出事件时，它们现在可以带上这个符合语义约定的属性。这意味着在集成代码、发布、部署到环境的过程中，系统都可以携带这个属性，从而更容易跨越边界追踪代码版本。一旦部署失败，你可以快速查看代码版本，并回溯到有 bug 的那次发布。实际上，这个属性也是 [DORA 指标](https://dora.dev/guides/dora-metrics-four-keys/)的关键元数据，用于计算 Change lead time 和 Failed deployment recovery time。

### 面向供应链安全的 artifact，与 SLSA 规范对齐

[artifact 属性命名空间](https://opentelemetry.io/docs/specs/semconv/attributes-registry/artifact/)在首次实现中就有多个属性。其中一组关键属性覆盖 [attestation（证明）](https://slsa.dev/attestation-model)，与 [SLSA](https://slsa.dev/spec/v1.0/about) 模型高度对齐。这是可观测性与软件供应链安全之间第一次建立直接连接。想想 SLSA 定义的[供应链威胁模型](https://slsa.dev/spec/v1.0/threats)：

*（原文此处嵌有一张 SLSA 威胁模型示意图，staging 文本中未保留该图；可在上面的链接里查看完整模型。）*

这些新的 artifact 和 attestation 属性，可以帮助实时观测上述模型中建模的事件序列。实际上，今天已有的约定和未来将加入的约定，让安全与平台工程这类核心软件交付能力之间可以通过可观测性语义实现互操作。

> 💡 **译注**：attestation 指的是「构建过程的可验证声明」，比如「这个镜像确实由这条流水线、从这个 commit、用这个 builder 构建」。它不是自己声明自己，而是由独立的构建平台签名。把它当作 span 属性记录下来，好处是排查线上问题时能顺着 trace 一路问下去：这个容器是谁构建的、构建时用了什么依赖、有没有被篡改。这也是为什么文章说这是可观测性与供应链安全的第一次直接握手——以前这两套系统各存各的数据，对不上号。

## CI/CD 可观测性工作组的下一步

我们上面提到的第一个重大里程碑，是扩展语义约定以加入新属性的 OTEP 合入，它现在已包含在 OpenTelemetry Semantic Conventions 的最新版本中。

另一个重要里程碑是[环境变量 context 传播的 OTEP #258](https://github.com/open-telemetry/oteps/pull/258)，刚刚获批并合入。这份 OTEP 为编写正式规范奠定了基础。

由于初始里程碑已有进展，我们更新了 [CI/CD Observability SIG 2024 年剩余时间的里程碑](https://github.com/open-telemetry/community/blob/main/projects/ci-cd.md)。目标是在年底前尽可能完成已定义的里程碑。当前重点包括：

- 增加[版本控制系统的 metric 约定](https://github.com/open-telemetry/semantic-conventions/pull/1383)。
- 在 CICD 系统中构建 tracing 原型（例如 ArgoCD、GitHub、GitLab、Jenkins）。
- 让 [OTEP #258](https://github.com/open-telemetry/oteps/pull/258) 具备可实施条件，以便加入规范。
- 向注册表补充覆盖更多领域的属性，例如：
  - [软件故障事件（outage incidents）](https://github.com/open-telemetry/semantic-conventions/issues/1185)
  - [CI/CD runner 相关的系统属性](https://github.com/open-telemetry/semantic-conventions/issues/1184)
- 启动 Trace 与 Event（log）信号的细化工作（为与其他规范互操作搭桥）。
- 采纳 [Entity 与 Resource OTEP](https://github.com/open-telemetry/oteps/pull/264) 的变更。
- [支持厂商特定的扩展](https://github.com/open-telemetry/semantic-conventions/issues/1193)。
- 制定面向语义采纳的开源社区触达策略。

以上提到的都只是开始！我们在 [CICD 项目看板](https://github.com/orgs/open-telemetry/projects/79)上定义了大量工作，多项正在进行中。我们会继续迭代为 2024 年剩余时间设定的里程碑。以下是几件值得关注的事：

- [版本控制系统的 metric](https://github.com/open-telemetry/semantic-conventions/pull/1383)——DORA 的领先指标。
- 来自 [GitHub Actions 的 trace](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/27460#issuecomment-2302537838) 与 [审计日志](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/35015#issuecomment-2344121664)
  - 特别感谢以下让这个组件落地的人：
    - Tyler Helmuth – Honeycomb
    - Andrzej Stencel – Elastic
    - Curtis Robert – Splunk
    - Justin Voss
    - Kristof Kowalski – Anz Bank
    - Mike Sarahan – Nvidia
- 对应版本的 GitHub Receiver 组件，但实现在 [GitLab](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/35207) 上

还有更多！

## 扩展 OpenTelemetry 需要整个社区的力量

哇，要做的事真不少！这个 SIG 显然会延续到 2024 年之后，甚至贯穿 2025 年。标准很难做，但不可或缺。而且，SIG 里有一群非常优秀的伙伴在贡献这些标准！都有谁呢？

首先，我们要感谢 OpenTelemetry 领导委员会的关键成员，他们大力支持了我们至今的工作，并将继续支持下去。

在 OpenTelemetry 技术委员会中，我们有两位核心赞助人：来自 Lightstep 的 Carlos Alberto 和来自 Google 的 Josh Suereth。Carlos 和 Josh 对 CICD 工作非常支持，在流程和细节上一路指导我们走向成功。

在 OpenTelemetry 治理委员会中，来自 Microsoft 的 Trask Stalnaker 是非常出色的盟友，来自 Skyscanner 的 Daniel Blanco 现在担任我们的联络人。Trask 和 Daniel 在支持 SIG、让我们在 OpenTelemetry 社区拥有自己的会议方面都发挥了关键作用。

除他们之外，以下关键伙伴也提供了大量反馈、支持与贡献：

- Yuri Shkuro – Jaeger 创建者，OpenTelemetry 联合创始人
- Andrea Frittoli – Tekton CD 维护者，CDEvents 联合创建者，IBM
- Emil Bäckmark – CDEvents 与 Eiffel 维护者，Ericsson
- Magnus Bäck – Eiffel，Axis Communications
- Liudmila Molkova – Microsoft
- Christopher Kamphaus – Jemmic，Jenkins
- Giordano Ricci – Grafana Labs
- Giovanni Liva – Dynatrace，Keptn
- Ivan Calvo – Elastic，Jenkins
- Armin Ruech – Dynatrace
- Michael Safyan – Google
- Robb Kidd – Honeycomb
- Pablo Chacin – Grafana Labs
- Alexandra Konrad – Elastic
- Alexander Wert – Elastic
- Joao Grassi – Dynatrace
- DJ Gregor – Discover

这份名单确实够长！我们非常感谢每一位支持这项计划、帮助它落地的人！构建行业级标准需要大量的思考能力和时间。难题确实难，但这些伙伴迎难而上，让可观测性与 CICD 系统的世界更美好、更可互操作！

## 加入工作组讨论，产生影响

想了解更多？想参与塑造 CI/CD 可观测性？

我们邀请开发者和实践者参与讨论、贡献想法，共同塑造 CI/CD 可观测性与 OpenTelemetry 语义约定的未来。讨论在 CNCF slack 工作区的 `#otel-cicd` 频道进行，你也可以在 GitHub 上发表意见，并参加每周四太平洋时间 0600 的 CICD SIG 例会。

---

## 总结

- **标准先行，工具跟上。** v1.27.0 只是把「词汇」定下来，真正的价值要等 Collector receiver、Jenkins/GitLab 插件、后端看板按这套属性实现之后才释放。现在选型时应该优先问一句：这个工具发的字段名是不是 SemConv 里的。
- **两类属性解决两个问题。** 描述性属性（`cicd.pipeline.name`、`vcs.repository.ref.revision`）让数据可聚合；关联性属性（`traceparent` 环境变量传播）让一次流水线的所有 span 挂到同一个 trace 上。缺任何一个，可观测性都只剩半条命。
- **CI/CD 属性天然接 DORA 与供应链安全。** `ref.revision` 直接支撑 lead time 与恢复时间计算，artifact attestation 又把 SLSA 的威胁模型变成可查询的遥测，这也是这个 SIG 能同时吸引平台工程和安全团队的原因。
- **落地难点在跨进程边界，而不是埋点 API。** 流水线的每一步都是新进程，甚至跑在另一个 runner 上，context 只能靠环境变量这类「进程外信道」传递，这也是 OTEP #258 优先级被排在很前面的原因。
- **生态协作是这个 SIG 的常态。** CDEvents、Eiffel、Tekton、Jenkins 各有自己的模型，SIG 的目标是桥接而不是取代。想参与的话，`#otel-cicd` 频道和每周四的例会就是入口。
- 一句话：CI/CD 可观测性终于从「各工具自说自话」走到了「共用一套属性字典」，接下来缺的是实现与采纳。
