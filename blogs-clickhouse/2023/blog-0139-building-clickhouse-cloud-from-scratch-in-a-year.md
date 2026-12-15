# 一年之内从零构建 ClickHouse Cloud

> 原文标题：Building ClickHouse Cloud From Scratch in a Year
> 原文链接：https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year
> 发布日期：2023-03-16
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 从零到 GA（正式可用）只用了一年：5 月 Private Preview、10 月 Public Beta、12 月 GA，每个里程碑都预设了时间点再倒推范围。
- 架构是「shared everything + 存储计算分离」：主存用对象存储（AWS S3 / GCP GCS），本地 SSD 只做缓存、元数据和临时存储；系统再拆成 **Control Plane**（面向用户的 UI/API）与 **Data Plane**（管 ClickHouse 集群的编排层），两者之间唯一的集成点是双向 REST API，异步事件走消息队列（AWS SQS / GCP Pub/Sub）。
- 底层选型是 Kubernetes（EKS）+ Cilium（eBPF 网络）+ Istio/Envoy（共享入口）+ ArgoCD + Terraform，Data Plane 用「蜂窝（cellular）」架构做故障隔离。
- 自动扩缩由 **idler**（参考 Knative activator 模式，空闲时挂起计算 pod）与 **scaler**（每 30 分钟按 OS / ClickHouse / 查询用量三类信号调整资源）两个组件完成。
- 定价与计量花掉约 6 个月：最终选按存储与计算用量计费，实时用量写入内部 ClickHouse 指标集群，再送入 m3ter 生成账单、Stripe 收款、AWS Marketplace 走 Tackle 集成。
- 7 条经验里最硬的一条是「云并不真正弹性」：大规模下会遇到实例可用性、IAM role 数量等硬限制，必须提前做规模测试。

## 导读

这是一篇 ClickHouse 官方的架构复盘长文，讲他们如何在 12 个月内把一个开源 OLAP 数据库做成 serverless 托管服务。文章从里程碑规划讲到架构选型（为什么存储计算分离、为什么 Control Plane 和 Data Plane 只用 REST 通信），再逐一解释 Kubernetes、kOps、Cilium、Istio、SQS、对象存储、Cognito 这些具体决策背后的取舍，然后覆盖扩缩容、可靠性、安全合规、计量计费与多云的落地方案，最后给出七条经验。读完你拿到的不是「ClickHouse Cloud 有什么功能」，而是一份「从零搭一个多租户托管数据库服务」的架构清单和踩坑清单，尤其适合做 SaaS 平台或数据库基础设施的同学对照参考。

---

## 引言

你有没有想过，在不到一年的时间里做一个 serverless 的 SaaS 产品需要什么？这篇博文会讲我们如何从零开始构建 [ClickHouse Cloud](https://clickhouse.com/cloud)——在世界上最流行的在线分析处理（OLAP）数据库之上做一层托管服务。我们会深入规划过程、设计与架构决策、安全与合规考量、如何在云上实现全球级的可扩展性与可靠性，以及一路走来学到的一些经验。

## 更新与访谈

鉴于这篇文章很受欢迎，我们决定借这个机会回答一些在视频里被提出的问题。

[点击观看 YouTube 访谈视频](https://www.youtube.com/embed/D2znXnta8ZU)

## 时间线与里程碑

我们的时间线和规划过程可能显得有点不合常规。ClickHouse 自 2016 年起就是一个非常受欢迎的[开源项目](https://github.com/ClickHouse/ClickHouse)，所以当我们在 2021 年创办公司时，我们要做的东西有大量被压抑的需求。因此我们定了一个激进的目标：用一连串激进的冲刺（sprint），在一年之内把这个云产品做出来。

![关键里程碑](https://clickhouse.com/uploads/cloud_in_a_year_og_5f39b20fcc.png)

我们事先就定好了里程碑——5 月 Private Preview、10 月 Public Beta、12 月 General Availability——然后问自己：到每个日期为止什么是可行的、需要什么资源才能达到。我们必须非常审慎地决定每个里程碑的优先级，以及哪些类型的项目可以并行启动。我们的优先级排序由三样东西驱动：团队建设云产品的集体经验、对市场的分析、以及与早期云客户关于其痛点的对话。

我们在每个里程碑里总是计划了过多的内容，然后迭代式地重新评估进展，按需调整目标和范围。有时我们会惊讶于进展之快（例如一个功能完整的 Control Plane MVP 只花了几周就做出来了），另一些时候，纸面上看起来很简单的事情花了长得多的时间（例如在超大数据量下做备份就很棘手）。每次发布我们都有一份严格的功能排序（stack rank），并清楚地区分阻塞项、强烈期望项和锦上添花项。当不得不砍功能时，我们能够毫不犹豫地砍掉排在最后的东西。

我们不想闭门造车，所以很早就邀请对产品感兴趣的 ClickHouse 用户来试用平台。5 月到 7 月我们办了一个规模不小的 Private Preview 项目，邀请了 50 多个潜在客户和合作伙伴使用我们的服务。这段使用不收费，因为我们的目标是从真实负载中学习、获取反馈、并与用户一起成长。

不过从一开始，我们就把易用性放在第一位。我们专注于让上手流程尽可能无摩擦——系统生成的邀请、自助式 onboarding、自动化的支持工作流。与此同时，我们确保每个 private preview 用户都有一个直连的 Slack 频道，这样我们能直接听到客户的声音，并高效地解决任何疑虑。

## ClickHouse Cloud 的架构

我们的目标是做出一个云产品，任何开发者或工程师不需要深入理解分析型数据库、也不需要显式地给基础设施定规格和做运维，就能开始使用。

我们最终确定了「shared everything」架构加「存储与计算分离」。本质上这意味着存储和计算解耦，可以分别扩缩。我们用对象存储（例如 Amazon S3）作为分析数据的主存储，本地磁盘只用于缓存、元数据和临时存储。

下图展示了 ClickHouse Cloud 逻辑上的「shared everything」架构。

![ClickHouse Cloud 架构](https://clickhouse.com/uploads/clickhouse_cloud_account_8c8d4f27e7.png)

选择这个架构的理由是：

* 它极大地简化了数据管理：不需要事先给集群 / 存储定容量，不需要物理分片，不需要在部署扩缩时在节点间重新均衡数据，也不会有「shared nothing」架构里固定的计算 / 存储配比导致计算资源闲置的问题。
* 基于我们的基准测试和跑真实负载的经验，对于我们所见的这类分析型负载，这个架构能给出最有竞争力的性价比。

走这条路带来的额外工作包括：

* 对象存储的延迟比本地磁盘高，所以我们必须在对象存储之上投入智能缓存、并行访问和预取，确保分析查询依然够快。
* 对象存储的访问（尤其是写）很贵，所以我们必须仔细研究我们写多少文件、写多频繁、以及如何优化这部分成本。结果这些努力也顺带提升了整体的可靠性和性能。

## ClickHouse Cloud 的组件

ClickHouse Cloud 可以看作两个相互独立的逻辑单元：

1. **Control Plane**——「面向用户」的一层：让用户在云上执行运维操作、授予对其 ClickHouse 服务的访问、并让他们与数据交互的 UI 与 API。
2. **Data Plane**——「面向基础设施」的部分：管理与编排物理 ClickHouse 集群的功能，包括资源分配、供给、更新、扩缩、负载均衡、不同租户间的服务隔离、备份与恢复、可观测性、计量（采集用量数据）。

下图展示了 ClickHouse Cloud 的组件及其交互。

![ClickHouse Cloud 组件及其交互](https://clickhouse.com/uploads/cloud_components_and_their_interactions_fff63e9ece.png)

Control Plane 与 Data Plane 之间的双向 API 层定义了两个平面之间唯一的集成点。我们决定采用 REST API，理由是：

* REST API 与技术栈无关，有助于避免 Control Plane 与 Data Plane 之间产生依赖。我们能够把 Data Plane 的语言从 Python 换成 Golang，而 Control Plane 无需任何改动、也不受影响。
* 它们提供了很大的灵活性，把各个服务端组件解耦，使它们可以独立演进。
* 由于请求是无状态的，它们能高效扩展——服务端独立完成每个客户端请求，不依赖之前的请求。

{{< figure src="/images/posts/clickhouse/blog-0139-building-clickhouse-cloud-from-scratch-in-a-year/01-flow.svg" caption="两个平面的分工：Control Plane 只通过 REST API 下发动作，Data Plane 通过消息队列把状态事件（集群已就绪、监控事件、系统告警）回传，避免两者互相阻塞。" >}}

当客户端执行一个需要与 Data Plane 交互的动作时（例如创建新集群或获取当前集群状态），Control Plane 会发起一次对 Data Plane API 的调用。需要从 Data Plane 传给 Control Plane 的事件（例如集群已供给完成、监控数据事件、系统告警）则通过消息代理传输（例如 AWS 的 SQS 队列与 GCP 的 Pub/Sub）。

这个 API 的具体实现散落在 Data Plane 内部的多个组件里。这对调用方是透明的，因此我们有一层「Data Plane API Façade（门面）」。Data Plane API 完成的部分任务包括：

* 启动 / 停止 / 暂停 ClickHouse 服务
* 修改 ClickHouse 服务配置
    * 暴露的端点（例如 HTTP、GRPC）
    * 端点配置（例如 FQDN）
    * 端点安全（例如私有端点、IP 过滤）
* 设置主客户数据库账号并重置密码
* 获取 ClickHouse 服务的信息
    * 端点信息（例如 FQDN、端口）
    * VPC 对等连接（VPC pairing）的信息
* 获取 ClickHouse 服务的状态信息
    * Provisioning、Ready、Running、Paused、Degraded
* 订阅状态更新事件
* 备份与恢复

## 多云

我们的 Control Plane 跑在 AWS 上，但目标是让 Data Plane 部署到所有主流云厂商，包括 Google Cloud 和 Microsoft Azure。Data Plane 封装并抽象了云服务商（CSP）相关的逻辑，这样 Control Plane 无需关心这些细节。

我们的生产环境建设与 GA 最初是在 AWS 上，但同时也启动了 Google Cloud Platform（GCP）上的概念验证工作，以确保主要的 CSP 相关问题能被尽早发现。如预期的那样，我们需要为 AWS 专有组件找替代品，但总体而言这部分工作是渐进的。我们主要的担心是：基于 S3 的存储计算分离要花多少工作量才能移植到另一个云厂商。令人欣慰的是，在 GCP 上我们大大受益于 Google Cloud Storage（GCS）对 S3 API 的兼容性。除了少数认证上的差异，我们基于 S3 的对象存储支持几乎「开箱即用」。

## 设计决策

本节我们回顾一部分设计决策及其理由。

### Kubernetes 还是直接用 VM

我们很早就决定用 Kubernetes 作为计算基础设施，原因是它内置了扩缩容、重新调度（例如崩溃时）、监控（liveness/readiness 探针）、服务发现，以及与负载均衡器集成的能力。Operator 模式可以为集群中发生的任何事件构建自动化。升级更容易（应用升级和节点 / OS 升级都是），并且 100% 云无关。

### kOps 还是托管 Kubernetes

我们用的是托管 Kubernetes 服务——AWS 上的 EKS（以及其他云厂商上的类似服务），因为它把集群本身的管理负担拿走了。我们考虑过 [kOps](https://github.com/kubernetes/kops)——生产级 Kubernetes 集群的一个流行开源替代方案——但最终判断：对小团队来说，全托管的 Kubernetes 服务能帮我们更快上市。

### 网络隔离

我们用 [Cilium](https://cilium.io/)，因为它基于 eBPF，能提供高吞吐、低延迟和更低的资源消耗，在服务数量很大时尤其明显。它在三大云厂商上都工作得很好，包括 [Google GKE](https://cilium.io/blog/2020/08/19/google-chooses-cilium-for-gke-networking/) 和 [Azure AKS](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium)，这一点是我们选择它的关键因素。我们考虑过 [Calico](https://docs.tigera.io/calico/3.25/about)，但它基于 iptables 而不是 eBPF，不满足我们的性能要求。Cilium 有一篇[详细的博文](https://cilium.io/blog/2021/05/11/cni-benchmark/)深入讲了一些技术细节和基准测试，帮助我们理解了其中的细微差别与取舍。

### Data Plane API Server 放 Lambda 还是 Kubernetes

ClickHouse Cloud 起步时，我们用 AWS Lambda 构建了 Data Plane 的 API 层，因为它的开发速度很快。这些组件我们用了 [serverless.com](https://www.serverless.com/) 框架。等到开始准备 Beta 和 GA 发布时，情况变得清楚：迁移到跑在 Kubernetes 里的 Golang 应用，会缩短代码部署时间，并用 ArgoCD 和 Kubernetes 简化部署基础设施。

### 负载均衡器——AWS NLB 还是 Istio

Private Preview 阶段，我们给每个服务配一个 [AWS Network Load Balancer](https://aws.amazon.com/elasticloadbalancing/network-load-balancer/)（NLB）。由于每个 AWS 账号的 NLB 数量有限制，我们决定用 [Istio](https://istio.io) 和 [Envoy](http://envoyproxy.io) 做共享的入口代理。Envoy 是通用的 L4/L7 代理，可以很容易地扩展，为特殊协议提供丰富功能，例如 [MySQL](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/network_filters/mysql_proxy_filter) 和 [Postgres](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/other_protocols/postgres)。Istio 是最流行的 Envoy Control Plane 实现。这两个项目都已开源五年以上，随时间推移已经相当成熟并在业界广泛采用。

Istio Proxy 用服务器名称指示（SNI）把流量路由到不同服务。公网证书通过 [cert-manager](https://cert-manager.io/) 和 [Let's Encrypt](https://letsencrypt.org/) 签发，并且用独立的 Kubernetes 集群跑 Proxy，确保我们能把集群扩到足以承接增长的流量，同时减少安全顾虑。

### 用于异步通信的消息代理

我们用 [SQS](https://aws.amazon.com/sqs/) 同时承担 Data Plane 内部通信以及 Control Plane 与 Data Plane 之间的通信。虽然它不是云无关的，但搭建简单、配置简单、成本也低。选择 SQS 缩短了我们的上市时间，也降低了架构中这一部分的运维开销。要为其他云的部署迁移到别的方案（例如 Google Pub/Sub），工作量很小。

### 用对象存储做主存储

如前所述，我们用对象存储（例如 AWS 的 S3 或 GCP 的 GCS）作为主数据存储，用本地 SSD 做缓存和元数据。对象存储可无限扩展、持久，在海量数据存储上成本效益显著更高。在组织对象存储上的数据时，我们最初给每个逻辑 ClickHouse 服务分配独立的 S3 bucket，但很快就撞上了 [AWS 的限制](https://docs.aws.amazon.com/AmazonS3/latest/userguide/BucketRestrictions.html)。于是我们改成共享 bucket，服务之间以 bucket 里的子路径区分，数据安全通过维护独立的 role / service account 来保证。

> 💡 **译注**：这里的选择不是「哪种方案更优雅」，而是被硬限制逼出来的。每个 S3 bucket 都要配一套 IAM policy、生命周期规则、监控，账号级 bucket 数量有上限，租户一多就会撞墙。改成共享 bucket 之后，隔离从「资源级」降级成「路径级 + 凭证级」——安全性不再由 bucket 边界保证，而由「这个 service account 只能访问这个前缀」保证。这是多租户系统里非常典型的一次降级：换来的是可扩展性，付出的是隔离强度，所以后面「安全与合规」一节才会用 EKS IAM OIDC + 每租户独立 namespace 和 role 来补回这层保证。

### 认证与凭证

我们很早就决定不在服务里存储 Control Plane 或数据库的凭证。我们用 [Amazon Cognito](https://aws.amazon.com/cognito/) 做客户身份与访问管理（CIAM），你创建 Control Plane 账号时，凭证就持久化在那里。当你启动一个新的 ClickHouse 服务时，我们要求你在 onboarding 期间下载凭证，并且不会在会话结束之后继续保存它。

## 可扩展性与可靠性

### 可扩展性

我们希望产品能无缝扩展以承接用户流量的增长，同时不影响服务性能。Kubernetes 让我们能轻松扩容计算资源，通过自动故障转移和自愈保证应用高可用，带来可移植性，并方便地与其他云服务（如存储和网络）集成。

#### 自动扩缩

通过自动扩缩支持变化的工作负载模式，对我们是一个重要目标。由于存储与计算分离，我们可以按每个工作负载的利用率增减 CPU 和内存资源。

自动扩缩由两个组件构成：idler 和 scaler。idler 的职责是对当前没有在服务查询的服务挂起 pod。scaler 负责确保服务拥有足够的资源（在上下界之内），以便针对当前的查询组合与速率高效工作。

ClickHouse 的空闲化（idling）设计是自研实现，紧密参考了 [Knative](https://knative.dev/docs/) 的 activator 模式。我们能够去掉 Knative 中所需的一些组件，因为我们的代理（Envoy）与 Kubernetes operator 紧密集成。

![我们能够去掉 Knative 中所需的一些组件，因为我们的代理与 Kubernetes operator 紧密集成。](https://clickhouse.com/uploads/metrics_store_818c1c61c8.png)

idler 监控各种服务参数，以估算 pod 的大致启动时间。基于这些参数，它计算出一个空闲时长；当某个服务在这段计算出的时长内没有接收请求时，它就回收分配给该服务的计算 pod。

ClickHouse 的自动扩缩器在运作方式上与 Kubernetes 生态里的扩缩组件（如垂直和水平自动扩缩器）非常相似。但它与这些现成系统有两个主要区别。第一，它与我们的云生态紧密集成，因此可以使用操作系统、ClickHouse 服务器以及查询用量的一些信号，来决定应该给一个服务分配多少计算资源。第二，它对扰动预算（disruption budget）有更强的控制，这是运行有状态服务所必需的。

每 30 分钟，它根据这些信号的历史值和当前值计算一个服务应被分配的资源量，并用这些数据判断应该为该服务增加还是收缩资源。自动扩缩器会依据启动时间和使用模式等因素决定做变更的最佳时机。我们正在持续迭代，通过引入更多输入、做更精细的预测，让这些推荐更快、更准。

### 可靠性

数据对企业至关重要，在当今这个时代，没人能容忍基础设施服务出现停机。我们很早就知道 ClickHouse Cloud 必须高可用，并且内置从内部组件故障中快速恢复的能力，确保这些故障不影响系统的整体可用性。集群拓扑的配置方式是：生产服务的 pod 分布在 3 个可用区（AZ），开发服务分布在 2 个可用区，从而让集群能从可用区故障中恢复。我们也支持多区域，这样一个区域的故障不会影响其他区域的服务。

为了避免撞上单个云账号里的资源限制，我们在 Data Plane 上采用了[蜂窝架构（cellular architecture）](https://aws.amazon.com/solutions/resilience/resilient-applications-with-cell-based-architecture/)。「蜂窝」是相互独立、自治的单元，各自独立运作，为整体服务提供高度的容错与弹性。这帮助我们在需要时额外拉起 Data Plane 蜂窝，以承接增长的流量与需求，并在必要时隔离不同的服务。

#### 性能基准测试

在构建云产品的过程中，核心团队把我们内部使用的分析型基准测试开源了。我们把这个基准当作关键的性能测试之一，在各个云环境与版本上运行，以更好地理解数据库在不同配置、不同云厂商环境、以及不同版本下的表现。可以预期，相比裸金属加本地 SSD，访问对象存储会更慢，但我们仍然期望达到交互式性能，并通过并行化、预取和其他优化来调优性能（参见我们在 meetup 演讲里讲的[如何让 ClickHouse 从对象存储读取快 100 倍](https://www.youtube.com/watch?v=gA5U6RZOH_o&list=PL0Z2YDlm0b3iNDUzpY1S3L_iV4nARda_U&index=15)）。

我们在每次大版本更新时更新结果，并公开发布在 [benchmarks.clickhouse.com](https://benchmark.clickhouse.com/) 上。下面的截图展示了 ClickHouse 云服务与几种不同规格、shared-nothing 配置的自管理部署相比的性能。这里最快的基线是跑在 AWS m5d.24xlarge 实例上、使用 48 线程执行查询的 ClickHouse 服务器。可以看到，一个同样 48 线程的云服务在基准测试所覆盖的各类简单与复杂查询上，与之相比表现非常好。

![基准测试](https://clickhouse.com/uploads/benchmarks_e3afeb5bb7.png)

## 安全与合规

从一开始就把信任构建进产品，对我们非常重要。我们采用三层方式来保护托付给我们的数据。

### 构建时即安全

我们借助 GDPR、SOC 2、ISO 27001 等合规框架以及 CIS 等安全配置标准来构建产品的每一层。面向互联网的服务由 Web 应用防火墙保护。强认证不仅用于 Control Plane 和数据库，也用于我们所有的内部服务与系统。创建新服务时，它以基础设施即代码（IaC）的方式部署，确保配置标准被一致地应用。这覆盖从 AWS 身份与访问管理（IAM）角色、流量路由规则、虚拟私有网络（VPN）配置，到传输中与静态数据加密以及其他安全配置的若干项内容。我们的内部安全专家会审查每个组件，确保服务在安全合规的同时能够高效、有效地运行。

### 持续监控

安全与合规不只是一次性的实施工作。我们通过漏洞扫描、渗透测试、配置好的安全日志与告警持续监控环境，并鼓励业界研究者通过我们的[漏洞赏金项目](https://bugcrowd.com/clickhouse)报告潜在问题。此外，我们有持续的合规监控，包含 200 多项独立检查，覆盖生产环境、公司系统与供应商，作为第二道防线，确保我们在技术项目与流程项目上都保持勤勉。

### 随时间改进

我们基于行业趋势或客户需求持续增加新的安全功能。ClickHouse 数据库本身已经内置了许多高级安全特性，包括强认证与加密、灵活的用户管理 RBAC 策略，以及设置配额与资源使用限制的能力。我们发布云 Private Preview 时，就带了 Control Plane 的强认证、为默认数据库账号自动生成强密码、以及传输中与静态数据加密。在 Public Beta 中，我们增加了 IP 访问列表、AWS Private Link 支持、通过 Google 的联合认证，以及 Control Plane 活动日志。在 GA 中，我们为 Control Plane 引入了多因素认证。更多安全能力正在路上，以支持更专门的用例与行业。

总体上，我们对每个云厂商都使用标准的安全最佳实践。我们对云环境中运行的所有组件遵循最小权限原则。生产、预发、开发环境彼此完全隔离。每个区域也与其他所有区域完全隔离。对 AWS S3、RDS、Route53、SQS 等云服务的访问都使用 IAM 角色与带严格限制的 IAM 策略。

下图展示了我们如何使用 EKS 的 IAM OIDC 身份提供方以及 IAM 角色 / 策略来访问存储客户数据的 S3 bucket。每个客户有一个隔离的 Kubernetes namespace，其中的 service account 映射到专用的 IAM 角色。

1. EKS 在创建 Pod 时自动挂载 ServiceAccount 凭证
2. Pod 用 ServiceAccount 凭证向 IAM OIDC 提供方认证
3. 使用拿到的 JWT 与 IAM Role，Pod 调用 Simple Token Service（STS）
4. STS 给 Pod 返回与该 IAM 角色关联的临时安全凭证

我们对所有需要访问其他服务的组件都使用这个模式。

![认证与授权](https://clickhouse.com/uploads/authentication_authorisation_clickhouse_server_1207a78f6f.png)

处理客户数据的组件在网络层彼此完全隔离。我们的云管理组件与客户工作负载完全隔离，以降低安全风险。

## 定价与计费

我们花了大约六个月才确定定价模型，然后实现计量与计费管道，之后又基于 Beta 和 GA 期间的客户反馈迭代。

### 按用量计费模型

我们知道用户希望是按用量计费的模型，以匹配他们使用 serverless 产品的方式。我们考虑过若干模型，最终确定了一个简单的、基于所消耗存储与计算资源的资源计费模型。

我们考虑过按其他维度定价，但每个模型都带有对用户不友好的问题。例如，按读 / 写操作计费容易理解，但对分析型系统不实用——单条查询可能非常简单（对一列做简单聚合），也可能非常复杂（带多重聚合与 join 的多级 select）。按扫描数据量计费更合适一些，但我们从其他分析型系统的用户那里了解到，这种计费方式惩罚性很强，会让用户不敢用系统——这与我们的目标正好相反！最后，按不透明的「工作负载单元（workload units）」计费也在考虑之列，但最终因为太难理解和信任而被放弃。

### 计量与计费引擎

我们按计算用量（每分钟）和存储（每 15 分钟）收费，所以需要跟踪这两个维度的实时用量，以便展示实时用量指标，并监控它不超过某些限额。

![计量与计费](https://clickhouse.com/uploads/metering_and_billing_cdfd622213.png)

ClickHouse 本身已经在 system 表里暴露了用量指标。这些数据会被定期从每个客户的 ClickHouse 服务中查询出来，发布到一个内部、中心化的 ClickHouse 指标集群。这个集群负责存储我们所有客户服务的细粒度用量数据，它驱动客户在服务用量页面上看到的图表，并喂给计费系统。

用量数据会被周期性地从指标集群采集并聚合，然后传送到我们的计量与计费平台 [m3ter](https://www.m3ter.com/)，在那里被转换成计费维度。我们使用滚动月度计费周期，从组织创建之日开始。m3ter 还内置了针对不同用例管理承诺用量（commitment）与预付款（prepayment）的能力。

账单是这样生成的：

1. 聚合后的用量指标被加到当前账单，并按定价模型折算成费用。
2. 组织可用的任何抵扣（试用、预付抵扣等）被应用到账单金额上（取决于抵扣的起止日期、剩余金额等）。
3. 账单总额被反复重算，以检测重要变化，例如抵扣耗尽，并触发通知（「你的 ClickHouse Cloud 试用抵扣已用掉 75% 以上」）。
4. 计费周期结束后，我们再计算一次，确保把关闭日期之后才发送、但属于该周期的剩余用量指标也算进去。
5. 随后账单关闭，未被抵扣覆盖的金额被加入 [Stripe](https://stripe.com/) 上的一张新发票，在那里向信用卡收款。
6. 开一张新账单，开始累计新计费周期的用量与费用。

管理员可以保存信用卡用于按量付费。我们使用 Stripe 的 elements UI 组件，确保敏感的卡片信息被安全地直接发送到 Stripe 并 token 化。

### AWS Marketplace

2022 年 12 月，ClickHouse 开始通过 AWS Marketplace 提供集成计费。AWS 上的定价模型与按量付费相同，但 Marketplace 用户是通过他们的 AWS 账号为其 ClickHouse 用量付费的。为便于与 AWS 集成，我们使用 [Tackle](https://tackle.io/)，它提供一个统一的 API 层来对接所有主流云厂商，在构建多云基础设施产品时显著减少整体开发量与上市时间。当新订阅者通过 AWS 注册时，Tackle 完成握手并把他们重定向到 ClickHouse Cloud。Tackle 还提供 API，把 m3ter 的账单上报给 AWS。

## UI 与产品分析

对 ClickHouse 来说，为客户提供最好的用户界面非常重要。为了做到这一点，我们需要理解客户如何使用我们的 UI，识别哪些做得好、哪些令人困惑、哪些应该改进。获得更多客户端行为可观测性的一种方式是用事件日志系统。幸运的是，我们内部就有最好的 OLAP DB！所有 Web UI 点击和其他产品使用事件都存储在一个跑在 ClickHouse Cloud 上的 ClickHouse 服务里，工程与产品团队依赖这些细粒度数据来评估产品质量、分析使用与采用情况。我们把其中一小部分事件上报给 [Segment](https://segment.com/)，这帮助市场团队观察用户旅程与所有触点上的转化。

![用户旅程](https://clickhouse.com/uploads/user_journey_8561075410.png)

我们用 Apache [Superset](https://superset.apache.org/) 作为 ClickHouse 之上的可视化层，把所有数据集中到一处查看。它是一个强大且易用的开源 BI 工具，非常契合我们的需求。由于这套设置把原本分散在各系统的数据聚合起来，它对运营 ClickHouse Cloud 至关重要。例如，我们用这套设置跟踪转化率、微调自动扩缩、控制 AWS 基础设施成本，并把它当作每周内部会议上的报表工具。因为它由 ClickHouse 驱动，我们从不需要担心用「太多数据」把系统压垮！

## 经验总结

在构建 ClickHouse Cloud 的过程中我们学到了很多。如果要归纳，对我们最重要的经验是这些。

1. **云并不是真正弹性的。** 尽管我们把公有云想象成弹性且无限的，但在大规模下它并不是。设计时就要把规模放在心上，读清楚所有限制条款，并确保做规模测试以找出基础设施里的瓶颈。例如，在进入 public beta 之前我们通过规模测试撞上了实例可用性问题和 IAM 角色数量限制等坑，这促使我们采用了蜂窝架构。
2. **可靠性和安全性也是功能。** 在新功能开发与不牺牲可靠性、安全性、可用性之间找到平衡很重要。很容易就想一直构建 / 添加新功能，尤其是在产品的早期阶段，但早期做出的架构决策会对后面产生巨大影响。
3. **把一切自动化。** 测试（用户测试、功能测试、性能测试），实现 CI/CD 管道以快速安全地部署所有变更。用 Terraform 供给 EKS 集群这类静态基础设施，但用 ArgoCD 管理动态基础设施，因为它让你有一个地方能看到基础设施里正在运行什么。
4. **设定激进的目标。** 我们定下在一年内做出云产品。我们事先定好里程碑（5 月、10 月、12 月），然后规划到那时什么是可行的。我们必须对每个里程碑最重要的事情做出艰难决策，并按需砍范围。因为每次发布都有严格的功能排序，当必须砍时我们能够毫不犹豫地砍掉排在最后的东西。
5. **关注上市时间。** 为了加速产品开发，关键是要决定架构中哪些组件要自建、哪些买现成方案。例如，我们没有自建计量与 Marketplace 集成，而是借助 m3ter 和 Tackle 更快地把按量计费与 Marketplace 计费推向市场。如果我们没有把工程力量集中在最核心的创新上、把其余的交给合作伙伴，我们不可能在一年内做出这个云产品。
6. **倾听用户。** 我们很早就把用户作为设计伙伴带上平台。我们的 private preview 有 50 个用户，我们邀请他们免费使用服务并提供反馈。这是一个非常成功的项目，让我们很快学到什么有效、以及在通往 public beta 的路上要调整什么。在 public beta 期间，我们再次放下笔，去做了一趟倾听之旅。在通往 GA 的路上，我们快速调整了定价模型，并为开发者引入了 dedicated services 以消除摩擦、贴合用户需求。
7. **跟踪并分析你的云成本。** 从一开始就低效使用云基础设施、然后习惯每月付大账单是很容易的。要把成本效率当作构建与设计产品时的关键组件，而不是事后的补充。去了解使用云服务的最佳实践，无论 EC2、EKS、网络还是 S3 这类块存储。我们发现 S3 里有 1PB 的垃圾数据，来自失败的分片上传（multipart upload），于是打开了 TTL 确保它不再发生。

## 结语

我们定下了在一年内做出 ClickHouse Cloud 的目标，并且做到了，但过程中并非没有波折与绕路。最终我们一如既往地感激那些我们能借力的开源工具，这也让我们更为身处开源社区而自豪。自发布以来，我们收到了用户的热烈反馈，感谢每一位参与 private preview、beta 以及自 GA 以来加入我们旅程的人。

如果你想试试 ClickHouse Cloud，我们在 30 天[试用](https://clickhouse.cloud/signUp?loc=clickhouse-from-scratch-blog)期间提供 300 美元抵扣，帮你把用例跑起来。如果你对 ClickHouse 或 ClickHouse Cloud 有任何问题，请加入我们的[社区 Slack 频道](https://clickhouse.com/slack)，或与我们在 GitHub 上的[开源社区](https://github.com/ClickHouse/ClickHouse)互动。我们很想听听你使用 ClickHouse Cloud 的体验，以及我们如何能为你做得更好！

## 总结

- **一年的节奏靠的是「先定日期再砍范围」**。5 月 / 10 月 / 12 月三个硬里程碑加一份严格的功能 stack rank，是把「想做的东西太多」压成可交付版本的组织手段，文中反复出现的「砍掉最后的、不后悔」就是这套机制在起作用。
- **存储计算分离是这个产品的地基**。对象存储带来无限扩展与低成本，代价是延迟和写入费用；因此「智能缓存 + 并行访问 + 预取」以及「减少写文件数量与频率」不是可选优化，而是架构的必需配套。
- **两个平面只用一个 REST API 加一条消息队列相连**，收益是技术栈可独立演进——Data Plane 从 Python 换到 Golang，Control Plane 一行没改。这是「把集成点收窄」的经典收益。
- **选型几乎都由约束倒推**：NLB 数量限制逼出 Istio/Envoy 共享入口，S3 bucket 数量限制逼出共享 bucket + 子路径隔离，小团队逼出托管 Kubernetes。比「我们用了什么」更有价值的是「为什么不得不」。
- **有状态服务的自动扩缩要同时管两件事**：idler 管「没人用时把计算还回去」，scaler 管「有人用时给够资源」，且必须尊重扰动预算——无状态服务的 HPA 经验直接搬过来会出事。
- **计量计费与规模测试都是容易被低估的交付物**。前者花了约六个月，且按读写次数或扫描数据量计费在分析型系统上都会产生惩罚性账单，最终只能按存储 + 计算用量；后者暴露了 1PB 垃圾分片上传、IAM role 上限、实例可用性等硬限制，蜂窝架构就是被这些问题逼出来的答案。
