# 走近 Prometheus 与 PCA 认证考试

> 原文标题：Inside Prometheus + the PCA exam
> 原文链接：https://www.cncf.io/blog/2023/08/24/inside-prometheus-the-pca-exam/
> 发布日期：2023-08-24

---

## 核心要点

- Prometheus 是 CNCF 中开发活跃度最高的项目之一，也是开源指标监控与告警事实上的标准；PCA（Prometheus Certified Associate）因此成为 CNCF 最受欢迎的认证之一。
- Prometheus 由 Julius Volz 与 Matt Proud 于 2012 年在 SoundCloud 期间创立，2015 年公开发布，2016 年成为 CNCF 继 Kubernetes 之后第二个托管项目。
- PCA 是「专业前」（pre-professional）级别认证，面向可观测性与监控方向的应用开发者/工程师，官方建议先具备 KCNA、CKA、CKAD 或 Prometheus 专项培训基础。
- 两位新晋持证者认为考试带来的三项硬收获是：从零到进阶的 Prometheus 理解、与云原生工具链的集成能力、以及用 PromQL 落地实际监控场景。
- Kubernetes 所有集群组件（从 API Server 到 Kubelet）原生以 Prometheus 兼容格式暴露指标，且 Prometheus 对集群内服务与端点的动态发现支持极佳——这是它能在云原生领域占据主导的结构性原因。

## 导读

Prometheus 早已是云原生监控的默认答案，但「会用」和「被认证会」是两件事。这篇文章是 CNCF 对 PCA 认证的一次官方拆解：先讲 Prometheus 是什么、从哪来（SoundCloud、Borgmon、Hacker News 首页一天），再请两位刚通过考试的 CNCF Ambassador 回答三个问题——备考学到什么、认证对职业意味着什么、为什么云原生生态现在需要这门课。读完你能判断 PCA 是否值得投入，以及它到底检验哪些能力。

---

Prometheus 是 [CNCF 中开发迭代最快的项目之一](https://github.com/cncf/velocity)，在全球 IT 行业被广泛采用，因此 Prometheus Certified Associate（PCA）成为我们最受欢迎的认证之一也就不足为奇了。

这项专业前认证（pre-professional certification）旨在让考生掌握使用 Prometheus 进行数据监控、指标、告警与仪表盘的基础知识。那么，为什么你应该考虑加入已经持证者的行列？我们采访了 Prometheus 联合创始人、PCA 联合创作者 Julius Volz，以及最近通过认证的 CNCF Ambassador Alessandro Vozza 和 Aditya Soni，一起拆解为什么 PCA 正在迅速成为技术从业者眼中极具价值的资产。

### 什么是 Prometheus？

Prometheus 是一套开源的、基于指标的监控与告警栈。它提供了用于构建完整监控流水线的库与服务器组件：跟踪并暴露指标、采集并存储指标，然后用强大的查询语言 PromQL 查询这些指标，用于告警、仪表盘、临时排查等场景。

{{< figure src="/images/posts/cncf/496-inside-prometheus-the-pca-exam/01-metrics-pipeline.svg"
    caption="Prometheus 的监控流水线：应用侧暴露指标，server 主动 pull 抓取并写入本地 TSDB，再由 PromQL 查询结果驱动告警、仪表盘与临时排查。PCA 的考点基本分布在这五段上。" >}}

今天，Prometheus 已经成为开源指标监控与告警的事实标准，在整个 IT 行业中你都能看到它的广泛采用。

事实上，Prometheus 的使用在云原生领域尤其强劲，大多数 Kubernetes 用户都会接触到它。举例来说，所有 Kubernetes 集群组件——从 Kubernetes API Server 到 Kubelet——都原生以 Prometheus 兼容格式暴露指标。Prometheus 对 Kubernetes 集群上的服务、端点及其他集群对象的动态发现也有极佳支持。

> 💡 **译注**：这里说的「动态发现」指 Prometheus 的 `kubernetes_sd_configs`（服务发现）机制，而非静态配置文件里逐个写 `targets`。它让抓取目标随 Pod 的创建销毁自动增减，这是 Prometheus 能跟上 Kubernetes 弹性伸缩节奏的前提——如果没有它，每次扩缩容都要改配置并 reload。

### Prometheus 是怎么来的？

Google 校友 Julius Volz 和 Matt Proud 于 2012 年创立了 Prometheus。两人当时都在 SoundCloud 工作，怀念他们在 Google 用来监控自己负责的系统与服务的内部监控工具 Borgmon。

「我们开始构建后来成为 Prometheus 的东西，起初是利用业余时间，后来越来越多地占用工作时间。在 SoundCloud 内部构建并采用 Prometheus 几年、参与的人越来越多之后，我们在 2015 年正式向更大范围的世界发布了 Prometheus。不久之后的 2016 年，我们加入了 Cloud Native Computing Foundation，成为继 Kubernetes 之后第二个托管项目，」Volz 说。

「发布后不久，Prometheus 占据了 Hacker News 首页第一名整整一天。与我们的预期相反，世界各地的用户和工程师都真切理解了这样一个监控工具的必要性，尤其是在与刚推出不久的 Kubernetes 项目结合使用时。人们带着兴奋迎接 Prometheus，从那一刻起，我们看到使用量、代码贡献以及其他形式的社区参与都出现了爆发式增长。」

自 2016 年以来，Volz 一直在以各种方式帮助全世界的用户使用并扩展 Prometheus：先是以自由职业者身份，2020 年起则通过他的公司 [PromLabs](https://promlabs.com/)。PromLabs 最初是一个围绕 Prometheus 的商业软件组织（比如做查询构建器 PromLens），但如今 Volz 把重心放在用户教育与 Prometheus 概念教学上，创作博客文章、YouTube 视频等免费内容，讲解 Prometheus 如何工作，以及如何以最佳方式使用它。

### PCA 考试是什么样的？

我们与最近通过认证的 CNCF Ambassador Alessandro Vozza 和 Aditya Soni 坐下来聊了聊，拿到了 Prometheus Certified Associate 认证的内幕消息，以及它为什么对他们有价值。

**Q：通过备考和参加这场考试，你学到的三件最重要的事是什么？**

Aditya：从零到进阶水平地理解 Prometheus；安装、管理 Prometheus 并与其它云原生工具集成；以及借助 PQL 实现不同的监控与日志拉取用例。

Alessandro：它强化了我对 SRE 概念（比如错误预算 error budget）的理解，也加深了我对 PromQL 语言的掌握。此外，它让我明白了架构良好的 Prometheus 部署应该长什么样。

**Q：Prometheus Certified Associate 验证了与这门课程相关的一些知识。你能多谈谈，以及你认为在今天拥有 Prometheus 认证对职业是一笔怎样的资产？**

Aditya：对 DevOps/SRE 从业者来说，监控系统是至关重要的一环，而用证书来证明自己在这方面的能力，在日常生活与组织项目中确实很有价值。

Alessandro：我是在「前线」学 Prometheus 的——靠试错，靠长时间调优查询；我真希望自己早点有这门课程和认证，好直奔主题，专注于 Prometheus 和可观测性话题里真正重要的部分，并且有真实的案例与实践经验。很高兴我现在能展示自己的知识，而不只是空谈理论。

**Q：你为什么认为云原生生态现在需要这门课程？**

Aditya：对于系统的可观测性与监控来说，这确实是一门很好的课程，因为 Prometheus 是这方面使用面更广的工具。它还与生态中的其它工具集成，这让它在云原生生态中更有效率。

Alessandro：可观测性对云原生知识的许多分支都至关重要，比如 FinOps、GreenOps 和 DevSecOps（OpenTelemetry 成为 CNCF 第二大项目就是明证）；现在正是加倍投入学习顶级开源可观测性套件、并在 PromQL 与 SRE 概念上建立信心的时候。

### 开始 PCA 认证

PCA 是一项专业前认证，面向对可观测性与监控有特别兴趣的工程师或应用开发者。理想的候选者可能已经取得 KCNA、CKA 或 CKAD 等 Kubernetes 认证，或者完成过 Prometheus 专项培训或云工程师训练营。

它证明候选者理解使用 Prometheus 监控云原生应用与基础设施的最佳实践。PCA 数字证书确保候选者懂得如何使用可观测性数据来提升应用性能、排查系统实现问题，并把数据输送给其他系统。

[报名 PCA](https://training.linuxfoundation.org/certification/prometheus-certified-associate/)，并加入[培训邮件列表](https://www.cncf.io/certification/pca/)，获取 Training + Certification 的一切最新动态。

---

## 总结

- **定位**：PCA 是入门级（pre-professional）认证，不是专家级；它检验的是「能否正确使用 Prometheus 完成监控、告警、仪表盘与排查」，而非内核实现。
- **前置知识**：官方推荐的路径是先拿 KCNA/CKA/CKAD，再叠加 Prometheus 专项训练；如果完全没有 Kubernetes 基础，直接考 PCA 会比较吃力。
- **能力覆盖**：两位持证者点出的三条主线——从零到进阶的 Prometheus 认知、与云原生工具链的集成、用 PromQL 落地真实用例——基本就是考纲骨架。
- **生态位置**：Prometheus 之所以难以被替代，一半来自「Kubernetes 组件原生以 Prometheus 格式暴露指标」这个既成事实，一半来自动态服务发现；换监控系统的成本主要不在存储，而在这一层生态耦合。
- **一句话**：如果想证明自己「会做云原生监控」而不只是「听过 Prometheus」，PCA 是目前成本最低的可验证凭证。
