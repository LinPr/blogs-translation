# 在 loveholidays 用 Linkerd 缩短 MTTD、提升可观测性

> 原文标题：Reducing MTTD and increasing observability with Linkerd at loveholidays
> 原文链接：https://www.cncf.io/blog/2024/10/02/reducing-mttd-and-increasing-observability-with-linkerd-at-loveholidays/
> 发布日期：2024-10-02

---

## 核心要点

- 统一指标口径本身就是可观测性工程：Linkerd 边车让所有服务免费产出同一套 Golden Signals，跨服务对比才第一次成为可能。
- 收益可量化——搜索 P95 下降带来 **2.61%** 转化率提升（50% 流量 A/B 测试），按 2023 年近 300 万旅客计算约多 7.5 万人成行。
- 基于 Linkerd 指标加 Argo Rollouts / Kayenta 的金丝雀发布，已自动拦下**数百次**失败上线，把「等工程师发现」变成「发布时就回滚」。
- 生产铺开花了**六个多月**，逐个小批量接入；期间修掉连接泄漏、内存泄漏、畸形 header 导致请求被丢弃等问题——快装不等于快上线。
- 只做一次 PoC 就见效：dev 集群装 CLI、加 Viz 插件、给几个 Deployment 打 `linkerd/inject: enabled` 注解，**15 分钟**内拿到指标、mTLS 和 tap 实时流量。
- 规模底盘：5 个 GKE 集群、约 **5000** 个生产 Pod、约 300 个 Deployment / StatefulSet，月部署 **1500+** 次。

## 导读

这篇文章回答一个很具体的工程问题：当各团队各写各的监控看板、吞吐有的按 RPM 有的按 RPS、延迟有的报均值有的报 P95 时，你根本没法在事故中快速判断「哪个服务慢」。loveholidays 的解法不是制定一份看板规范去约束人，而是用服务网格把指标的生产者从应用换成了代理——口径于是天然统一。文章交代了选型（Linkerd vs Istio）、PoC 的十五分钟、生产铺开的六个多月与踩到的坑，最后用一次真实的转化率提升把「延迟即成本」这句话落到了钱上。

---

*本文为最终用户投稿，作者 Dan Williams，loveholidays 高级基础设施工程师。*

这篇文章里，我们会分享 loveholidays 如何借助 Linkerd 为所有服务提供统一口径的指标，从而缩短事故的平均发现时间（MTTD，Mean Time To Discovery），并通过降低搜索响应时间提升了客户转化率。

## 走进 loveholidays

loveholidays 成立于 2012 年，是英国和爱尔兰规模最大、增长最快的在线旅行社。2023 年 5 月我们进入德国市场，使命是「把世界开放给每一个人」。我们的目标是给客户提供无限的选择、无与伦比的便捷和难以抗拒的性价比，带来完美的度假体验。为此，我们每天要处理**数万亿**（是的，万亿）种酒店 / 航班组合，每年有数百万旅客跟随我们出行。

## 认识工程团队

loveholidays 在伦敦（英国）和杜塞尔多夫（德国）共有约 350 名员工，其中技术与产品团队超过 100 人，并且还在持续扩张。目前工程团队约有 60 名软件工程师和 5 名平台工程师。

loveholidays 的工程体系是按[五条简单原则](https://tech.loveholidays.com/the-5-principles-that-helped-scale-loveholidays-7ea0b0fd3df9)扩展的，这五条原则体现了我们「你构建，你运行」（you build it, you run it）的工程文化。工程师被赋予完整软件交付生命周期（SDLC）的所有权：从最初设计到部署上线、编写监控告警与看板、以及在所有 day-2 运维中轮值 on-call，每一步都由工程师本人对自己的服务负责。

loveholidays 的平台基础设施团队负责让开发者能以自助（self-serve）的方式工作。我们的做法是识别共性问题与摩擦点，然后用基础设施、流程和工具把它们解决掉。我们是开源工具的重度拥护者，因此总在不断试探边界、踩在技术的最前沿。

## 我们的基础设施

我们是一支 Google Cloud Platform 的布道者团队。2018 年我们从自建机房迁移到 GCP（可以看我们的 [Google 案例研究](https://cloud.google.com/customers/loveholidays)！），如今 100% 的基础设施都在云上。我们运行 5 个 GKE 集群，分布在生产、预发和开发环境中，所有服务都跑在伦敦的同一个主区域。我们正在积极推进多集群、多区域架构，[这篇博客](https://tech.loveholidays.com/gke-multi-cluster-services-one-bad-probe-away-from-disaster-62051fafe84e)里有更多关于多集群扩展的介绍。

我们运行着大约 5000 个生产 Pod 和约 300 个 Deployment / StatefulSet，全部由各自的研发团队管理。语言、框架和工具链都由团队自己决定，所以我们的服务横跨 Java、Go、Python、Rust、JavaScript、TypeScript 等等。我们的工程原则之一是「技术只是达成目的的手段」，意思是团队有权为任务挑选合适的语言，而不必屈从于既有标准。

我们用 Grafana 的 [LGTM Stack](https://grafana.com/go/observabilitycon/2022/lgtm-scale-observability-with-mimir-loki-and-tempo/)（Loki、Grafana、Tempo、Mimir）满足全部可观测性需求，同时搭配其他开源工具：[Prometheus-Operator](https://prometheus-operator.dev/) 负责抓取应用指标，[ArgoCD](https://argo-cd.readthedocs.io/en/stable/) 负责 GitOps，[Argo Rollouts](https://argoproj.github.io/rollouts/) 与 [Kayenta](https://github.com/spinnaker/kayenta) 驱动我们的金丝雀发布。

在 GitOps 驱动的部署方式下，我们每月向生产环境部署超过 1500 次。我们跑得很快，也偶尔会弄坏点东西。

## 时间就是金钱，延迟就是成本

搜索响应时间与客户转化率——也就是客户在我们网站上完成购买的概率——直接相关。换句话说，监控服务的延迟和可用性、及时发现性能回归或行为异常组件，对我们至关重要。延迟同时也与基础设施成本相关：更快意味着更便宜。

由于各团队自己负责创建监控看板和告警，历史上每个团队都在为自家应用「重新发明轮子」。结果就是可视化不一致、查询或计算写错、甚至数据完全缺失。一个很简单的例子：某个应用用每分钟请求数报告吞吐，另一个用每秒请求数；有些应用用平均值记录延迟，有些用 P50/P95/P99 这类分位数，连分位数的集合都不统一。

这些细节让「快速比较任意两个服务的性能」变得几乎不可能——观察者必须先学会每个应用的看板，才能开始评估它的健康状况。我们无法迅速判断某个应用是不是表现特别差，于是「新部署引入的性能回归」的 MTTD，会直接冲击我们的销售额和转化率。

> 💡 **译注**：MTTD 是「发现」花了多久，MTTR 是「修复」花了多久。很多团队的 SRE 指标只盯 MTTR，但 MTTD 其实更值得投——故障已经跑了两小时才被发现，后面修得再快也是在为前两小时的损失买单。而缩短 MTTD 最便宜的手段不是加告警，而是让「所有服务的同一类指标长得一模一样」，这样人眼和机器都能立刻做横向对比。

## Linkerd：解决指标口径不一与可观测性问题的答案

我们使用的每种语言和框架，都会带来一套新的指标与可观测性挑战。只做「统一看板」是行不通的，因为没有两个应用暴露的指标集合是一样的——于是我们决定让服务网格来帮忙。有了服务网格，无论底层语言和工具链是什么，HTTP 流量都立刻拥有一套统一的 [Golden Signals](https://www.blameless.com/blog/4-sre-golden-signals-what-they-are-and-why-they-matter)（延迟、吞吐、错误）。

除了统一监控，我们也清楚服务网格能顺带解决路线图上的其他事项：mTLS 认证、自动重试、金丝雀发布，乃至东西向的多集群流量。

下一个问题是选哪个网格？和大多数公司一样，我们在 Linkerd 和 Istio 之间做评估——它们是仅有的两个 CNCF 毕业级服务网格。我们团队此前对两者都有过短暂接触，在 GKE 迁移的极早期尝试实现过这两个网格，都失败了。我们知道 Linkerd 在 2.0 中做了彻底重写，所以决定先把它作为概念验证（PoC）。

我们的核心原则之一是「投资于简单」（Invest in simplicity），而这贯穿了 Linkerd 的整个理念和产品。最初的 PoC 里，我们用 CLI 把 Linkerd 装到 dev 集群，加上 Viz 插件（用漂亮的看板提供实时流量洞察），最后给几个 Deployment 打上 `linkerd/inject: enabled` 注解。就这样，*它直接就能跑*。我们得到了由 Linkerd 边车代理生成的标准化 golden 指标、保护 Pod 间流量的 mTLS，还能用 tap 功能监听实时流量——全部发生在决定在 dev 环境安装 Linkerd 之后的约 15 分钟内。

Linkerd 这个产品与我们做工程的方式完全一致：投资于简单。我们对要解决的问题有清晰的目标，不想要额外的复杂度和开销，而 PoC 阶段的发现立刻说明了 Linkerd 就是解题的正确方案。Linkerd 周围整个开源社区也值得点名表扬——参与其中的每个人都极其开放、乐于助人。

## 落地实施

为了把 Linkerd 推进到生产，我们采取了一种非常缓慢、精于计算的路径。整个过程花了我们六个多月才达到全覆盖，因为每次只接入少量应用，然后仔细在生产环境观察是否有回归。这段实施历程在我们的技术博客上有一个三篇的系列：[《Linkerd at loveholidays——我们走向生产级服务网格的旅程》](https://tech.loveholidays.com/linkerd-at-loveholidays-our-journey-to-a-production-service-mesh-9a6cd478d395)。

考虑到我们选 Linkerd 的理由之一就是部署的简便与快速，这种慢节奏看起来可能反直觉。现实是边界情况总是存在，而且事情总会以你意想不到的方式崩掉——没有两个生产环境是一样的。

在整个接入过程中，我们定位并修复了一系列边缘问题：连接泄漏和内存泄漏、因畸形（malformed）header 导致的请求被丢弃，以及其他一些网络问题——它们此前一直隐藏着，直到 Linkerd 代理把它们暴露出来。

我很喜欢 Linkerd 文档里 [Debugging 502s](https://linkerd.io/2-edge/tasks/debugging-502s/#why-do-these-errors-only-occur-when-linkerd-is-injected) 页面的这段话：「*Linkerd 会把连接错误转换成 HTTP 502 响应。这会让此前未被察觉的问题突然变得可见。*」

我们的努力，加上 Linkerd 维护者乐于接受反馈、愿意帮忙的态度，最终促成了我们自己的代码和 Linkerd 代码两侧的修复。随着接入推进、识别出不同的故障模式，我们新增了 Prometheus 和 Loki（日志）告警，让与服务网格相关的问题在变成事故之前就先告警。

自 2023 年初完成接入以来，`linkerd/inject: enabled` 已成为通过我们通用 Helm Chart 部署的所有新应用的默认设置，我们甚至不再去想它了。

我们基于 Linkerd 指标做了一个通用看板，对所有已接入网格的应用自动展示：

- 「Golden Signals」HTTP 指标（吞吐、延迟、错误、成功率）
- 服务间流量：
  - 每个服务的入站流量与成功率
  - 每个服务的出站流量与成功率
- TCP 连接
- 按路由（Per-Route）的 HTTP 指标（由 ServiceProfile 驱动）
- 资源信息（Pod、CPU、内存等，来自 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics)）
- Linkerd-Proxy 日志

……以及更多。所有新服务都会自动接入网格，这意味着从它们部署的那一刻起，我们就能提供近乎完整的可观测性。

对每个服务，我们都能看到流入和流出不同服务的流量，因此可以快速判断——比如——某个下游服务是不是响应慢或在报错。以前的看板也许能告诉我们「请求在失败」，但很难指出这些失败请求的来源或目的服务是哪个。

{{< figure src="/images/posts/cncf/952-reducing-mttd-and-increasing-observability-with-linkerd-at-loveholidays/01-metrics-fanout.svg"
    caption="一份指标，四个消费方：边车代理统一产出 Golden Signals，看板、金丝雀分析、SLO 规则和长期 APM 都从同一份数据取值，所以横向比较才成立。" >}}

借助 Linkerd 的吞吐指标，再加上 Kube State Metrics 提供的 Pod 标签，我们做出了识别集群内跨 zone 流量的看板，并用它优化流量走向、在网络上省下了可观的费用。我们计划使用 Linkerd 的 [HAZL](https://docs.buoyant.io/buoyant-enterprise-linkerd/latest/tasks/enabling-hazl/) 进一步减少跨 zone 流量。

> 💡 **译注**：为什么「代理产生的指标」天然统一？因为指标的生产者不再是被插桩的应用，而是代理本身。应用用 Java 还是 Rust、用 Spring 还是 Actix，都不影响边车怎么数请求、怎么量耗时。这条路线的代价是：你只能看到 L7 层面的通用信号（延迟、吞吐、状态码），业务语义（比如「下单成功数」）仍然得由应用自己埋点——两者是互补而不是替代。

结合 Argo Rollouts 和 Kayenta，我们用 Linkerd 提供的指标执行金丝雀部署，并在失败时自动回滚。一次新部署会先用新镜像创建 10% 的 Pod，然后我们用从新旧 Pod 采集到的 Linkerd 指标做统计分析，在新版本晋级到 stable 之前就识别出问题。这意味着，如果某个应用的 P95 响应时间相比上一个 stable 版本上升了某个百分比，我们就可以判定这次部署失败并自动回滚。

{{< figure src="/images/posts/cncf/952-reducing-mttd-and-increasing-observability-with-linkerd-at-loveholidays/02-canary-loop.svg"
    caption="金丝雀闭环：新版本先承接 10% 流量，Kayenta 拿新旧两组的同口径指标做统计检验，显著回归就直接回滚，不进入人工判断环节。" >}}

用这套方法我们已经拦下了数百次失败部署，显著缩短了 MTTD 和事故响应时间。很多本来会演变成全面生产故障的问题，都在工程师察觉之前就被抓住并回滚了。这种基于指标的分析，只有在你以一致的方式采集应用数据时才可能实现。

我们还基于 Linkerd 指标构建了自动化的延迟与成功率 SLI / SLO，用的是两个开源工具：[Pyrra](https://github.com/pyrra-dev/pyrra) 和 [Sloth](https://sloth.dev/)。

最后一个要分享的用例：我们把所有 Linkerd 指标导出到 BigQuery，并做了一个应用性能监控看板，展示自开始采集 Linkerd 指标以来所有应用的延迟与 RPS。这对识别随时间发生的回归（或者改进，如下图）非常有用。

当然，Linkerd 远不止提供指标，我们在其他方面也利用了它的能力，但可以说只是摸到了皮毛。我们用 Service Profile 在服务级别定义重试（Retries）和超时（Timeouts），于是「让某个端点自动可重试」变成了一份统一配置，这段逻辑可以从应用代码里搬走。

随着 Linkerd 对 HTTPRoute 支持的推进，我们很期待探索流量拆分（Traffic Splitting）和故障注入（Fault Injection）等新特性，进一步增强我们对服务网格的利用。

关于我们用 Linkerd 做监控的更多经验，可以看[《Linkerd at loveholidays——用 Linkerd 指标监控我们的应用》](https://tech.loveholidays.com/linkerd-at-loveholidays-monitoring-our-apps-using-linkerd-metrics-fa44c13bee49)。

## 达成指标理想国……并把转化率提升 2.61%

卓越的用户旅程是我们一切工作的核心，而快速的搜索对客户的度假浏览体验至关重要。如前所述，搜索响应时间与客户转化率直接相关。我们对内部内容仓储工具的这次重构降低了搜索 P95 时间，基于 50% 流量拆分的 A/B 测试，转化率提升了 2.61%。按 [atol 报告](https://www.caa.co.uk/atol-protection/check-an-atol/atol-reports/)公布的数字，loveholidays 在 2023 年运送了近 300 万名旅客，这意味着因为搜索变快，约多出 7.5 万名旅客与我们同行——而这一切都由 Linkerd 代理产出的指标监控和支撑。

## 我们爱度假，也爱 CNCF 项目！

在 loveholidays，我们是开源的重度粉丝，因此用了很多 CNCF 项目。下面是我们当前 CNCF 技术栈的快速概览。一切的核心当然是 Kubernetes：我们所有生产应用都托管在 Google Kubernetes Engine 上，所有入口流量都走 Gateway API。

我们最近从 Flux 迁移到了 ArgoCD，把它作为 GitOps 控制器，配合 Kustomize 和 Helm 部署清单。金丝雀分析和自动回滚由 Argo Rollouts、Kayenta 和 Spinnaker 承担，全部由 Linkerd 指标驱动。我们还自研了一个「通用」Helm Chart 来支撑所有应用，确保所有应用的标签和资源定义保持一致。

部分工作负载用 KEDA 根据 GCP Pub/Sub 和/或 RabbitMQ 扩缩 Pod。我们有些流程会一次性往 Pub/Sub 队列灌入数千条消息，于是用 KEDA 一次性扩出数百个 Pod 来快速消化这个负载。

我们在 Kubernetes 和 Terraform 流水线里都用 Conftest / OPA，让平台团队能够强制推行最佳实践（详情见[《用 Terraform、Atlantis 和 Policy As Code 在自助式基础设施上强制最佳实践》](https://tech.loveholidays.com/enforcing-best-practice-on-self-serve-infrastructure-with-terraform-atlantis-and-policy-as-code-911f4f8c3e00)）。

我们把密钥存放在 Hashicorp Vault 中，用 Vault Secret Operator 做集群集成。

我们的监控系统完全开源：用 Grafana 的 Mimir、Grafana、Prometheus、Loki 和 Tempo 搭起来，Prometheus 侧用 prometheus-operator 搭配 kube-stack-prometheus。我们也用 OpenTelemetry，通过 otel-collector 和 Tempo 采集分布式追踪，用 Pyroscope 做应用性能监控。

我们内部把服务目录称为 Devportal，用 Backstage 跟踪服务。我们把 Backstage 的「service」资源接进了通用 Helm Chart，确保 Kubernetes 里的每一次部署都带有 Backstage / Devportal 引用，并附上指向 GitHub 仓库、日志、Grafana 看板、Linkerd Viz 等的快捷链接。

Velero 用于集群备份，Trivy 用于扫描容器镜像，Kubeconform 用于在 CI 流水线中校验 K8s 清单。cert-manager 与 Google 托管证书（两者都使用 Let's Encrypt）共同支撑 loveholidays 的证书体系，external-dns 通过 Route53 自动化 DNS 记录创建。我们用 cert-manager 为 Linkerd 生成完整证书链——这也是 Linkerd 博客系列的第三篇：[《Linkerd at loveholidays——在 GitOps 世界里部署 Linkerd》](https://tech.loveholidays.com/linkerd-at-loveholidays-deploying-linkerd-in-a-gitops-world-c1840d7245a7)。

## 总结

- **统一口径比统一看板更重要**。看板是消费端，改不动生产端；把指标生产者换成边车代理，口径才真正收敛，跨服务的横向对比和省人力的自动判定才有可能。
- **选型靠原则而不是功能清单**。loveholidays 的「投资于简单」直接指向 Linkerd，而 PoC 只用了 15 分钟就验证了这一点——评估成本本身也是选型因素。
- **上线慢不等于产品慢**。装上去 15 分钟，铺满生产却花了六个多月；连接泄漏、内存泄漏、畸形 header 这些坑，只有真实流量才能踩出来，逐批接入是必要的成本。
- **指标的价值在闭环，不在展示**。同一个数据源同时喂给看板、金丝雀回滚、SLO 规则和长期趋势分析，才是这套投入真正回本的地方——数百次自动拦截比任何仪表盘都值钱。
- **延迟能折算成钱**。P95 下降换来 2.61% 转化率、约 7.5 万名旅客，这个换算关系是把可观测性预算讲清楚的最好方式。
- 一句话：先让所有服务的「同一类指标」长得一样，后面所有自动化都水到渠成。
