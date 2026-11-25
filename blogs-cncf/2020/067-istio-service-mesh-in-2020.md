# 2020 年的 Istio 服务网格

> 原文标题：Istio Service Mesh in 2020
> 原文链接：https://www.cncf.io/blog/2020/05/25/istio-service-mesh-in-2020/
> 发布日期：2020-05-25
> 原文作者：Alon Berger（Alcide 技术营销工程师）

---

## 核心要点

- Istio 用 **istiod** 一个二进制收掉了 Pilot、Citadel、Galley 与 sidecar 的职责，从「多个独立组件」变成「单守护进程」，部署时的活动部件数量大幅下降。
- **Mixer 被移除**：策略检查与遥测采集原本是请求路径上的中间层，现在下移到 Envoy 扩展里，减少一次远程调用，这是 1.5 延迟下降与吞吐提升的主要来源。
- 扩展模型换成了 Envoy 的扩展机制，Envoy 中已在实现 WebAssembly 运行时；新模型不再需要为每一种集成引入专属 CRD。
- 证书分发从独立的 node-agent 移入每个 Pod 里本来就在跑的 istio-agent，依赖进一步减少。
- 安全侧的重点是可靠的工作负载身份、强访问策略、完整审计日志，以及 mTLS 自动启用与基于 Secret Discovery Service（SDS）的证书分发。
- 1.6 补齐了向 istiod 的迁移，改进 `istioctl` 安装升级体验，并扩展了虚拟机支持，让非 Kubernetes 工作负载也能加入网格。

## 导读

这篇回答的是「Istio 在 2020 年到底改了什么、为什么这些改动值得关注」。作者没有铺开讲功能清单，而是把重点放在两处结构性变化：Mixer 被移除（扩展点从独立中间层下移到数据面）、控制平面被合并成单二进制 istiod。这两个变化对应的是同一个目标——减少部署时的活动部件与请求路径上的跳数。文章还交代了安全侧的路线（身份、策略、审计、mTLS/SDS），以及 1.6 在 `istioctl` 体验与虚拟机接入上的补齐。读完你能判断：从 1.4 升级到 1.6 该关注哪些行为变化，以及「Istio 慢」这个印象在 1.5 之后是否还成立。

---

自 2017 年起，Kubernetes 一路攀升，在云原生计算社区中扮演了关键角色。伴随着这股潮流，越来越多已经采纳微服务的公司意识到：需要一个专门的软件层来管理服务与服务之间的通信。

于是服务网格（Service Mesh）登场了，而它最主要的竞争者、也是最受青睐的控制平面管理器，就是 [Istio](https://istio.io/)——一个围绕 [Envoy proxy](https://www.envoyproxy.io/) 构建的平台，用来管理、控制、监控流量，并为服务以及服务之间的连接提供安全保障。

根据 [CNCF 2019 年调研](https://www.cncf.io/wp-content/uploads/2020/03/CNCF_Survey_Report.pdf)，Istio 在最受欢迎的服务网格项目中位居榜首。

尽管 Istio 已经清楚地确立了它作为强大服务网格工具的地位，但它仍然与相对复杂的运维与集成要求纠缠在一起。

Istio 在 2020 年的路线图，核心就是帮助企业采用微服务架构来做应用开发。Istio [最新版本](https://istio.io/news/releases/1.5.x/announcing-1.5/)的主要焦点很简单：让它更快、更易用。

## 我们应该期待什么？

Istio 提供的是一套完整方案，能轻松地编排已部署的服务网络。它承接了负载均衡、服务间认证、监控、限流等复杂的运维需求。

为了实现这些，Istio 把它的[核心特性](https://preliminary.istio.io/docs/concepts/what-is-istio/#core-features)作为跨服务网络的关键能力提供出来：

- 流量管理（Traffic management）
- 安全（Security）
- 可观测性（Observability）
- 平台支持（Platform support）
- 集成与定制（Integration and customization）

在最新版本中，伴随着一些最受期待的改进，这些特性也一并得到加强。

2019 年期间，Istio 的构建与测试基础设施显著改善，带来了更高质量与更轻松的发布周期。一大重点放在改善用户体验上：新增了许多命令，让操作更简单、排障体验更顺滑。

此外，Istio 团队报告称，产品社区中的贡献者数量出现了异常增长。

## Mixer 出局，Envoy 入场

Istio 的扩展性此前由 [Mixer](https://istio.io/v1.4/faq/mixer/) 提供——它负责提供策略控制与遥测采集，充当一个中介层，让你能对网格与基础设施后端之间的所有交互做细粒度控制。

> 💡 **译注**：为什么去掉一个「中间层」能带来这么大的性能变化？因为 Mixer 的位置在请求路径上：每个 Envoy 在处理请求时都要同步向 Mixer 发起一次 check 调用（要不要放行）和一次 report 调用（记一条遥测），这等于给每一次服务间调用额外加了两跳网络往返和一次策略评估。延迟不只在平均值上体现，更在尾延迟上——一旦 Mixer 抖动或排队，整条调用链都会被放大。把策略与遥测下移到 Envoy 扩展里，等于把这部分工作变成进程内的一次函数调用，从而把这个放大源整体消掉。

整个模型现在直接迁移进了代理内部，目的是去掉额外的依赖，从而带来延迟的大幅下降与整体性能的显著提升。最终，Mixer 会作为独立 add-on 发布，成为 [Istio 生态](https://github.com/istio-ecosystem/)的一部分。

取代 Mixer 的新模型将使用 Envoy 的扩展机制，这为更多能力与更大灵活性铺平了道路。Envoy 中已经有一个进行中的 [WebAssembly](https://preliminary.istio.io/blog/2020/wasm-announce/) 运行时实现，它有可能进一步提升平台效率——而这类灵活性在 Mixer 时代要难实现得多。

这个新模型还有一个关键收益：不必再为与 Istio 的每一种集成使用一个专属 CRD。

下图对比这两种模型在组件与路径上的差异：

{{< figure src="/images/posts/cncf/067-istio-service-mesh-in-2020/01-compare.svg" caption="左侧的 Mixer 位于请求路径上，每个 Envoy 都要远程调用它；右侧把策略与遥测下移到 Envoy 扩展，同时把控制面四个组件合并成 istiod，于是请求路径上的额外跳数消失、部署时的活动部件也减少。" >}}

## 控制平面被简化

「部署时希望活动部件更少」的诉求，推动 Istio 团队做出了 [*istiod*](https://istio.io/news/releases/1.5.x/announcing-1.5/#introducing-istiod)——一个新的单一二进制，现在作为单个守护进程运行，负责各种微服务部署相关的工作。

这个二进制合并了若干已知关键组件的功能，例如 Pilot、Citadel、Galley 以及 sidecar。这个做法全面降低了各领域内的复杂度。

安装、日常维护与排障工作都会变得更直接，同时仍然支持此前版本的各项功能。

此外，过去用于分发证书的 node-agent 功能被移到了 istio-agent 中——后者本来就在每个 Pod 里运行，依赖因此进一步减少。

原文在此处给出了 Istio 高层架构的「改造前 / 改造后」对比图，并问道：**你能看出差别吗？**

改造前：原图未随文本一同保留。

改造后：原图未随文本一同保留。

## 加固所有阵地

另一个重点方向是加强若干安全基础能力，例如可靠的工作负载身份、强健的访问策略，以及全面的审计日志。正是这类需求的必要性，推动团队加倍投入去稳定这些特性的 API。

网络流量不可避免地会引入若干安全增强，包括自动启用 mutual TLS（mTLS），以及利用 [Secret Discovery Service](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/secret)（SDS）——后者会引入一种更安全的证书分发方式，从而降低被同一台机器上运行的其他工作负载探测到的风险。

这些升级将同时削减集群级安全策略所需的依赖与前置条件，最终带来一个更健壮的系统。

## 发布 1.6 版本

自本文发布以来，Istio 又宣布了一个重大更新——[1.6 版本](https://istio.io/news/releases/1.6.x/announcing-1.6/)，重点包括：

- 完成了功能向 *istiod* 的迁移，该组件在 v1.5 中引入。
- 改进了生命周期管理，体现为安装与升级体验更顺滑、*istioctl* 更完善。
- 借助更新的 Grafana 仪表盘与可视化，改善分布式应用的可观测性。
- 扩展了对虚拟机的支持，允许非 Kubernetes 工作负载加入网格。
- 增强了流量与网络管理，主要聚焦于改进 secret 的处理，以更好地支持 Kubernetes Ingress。

想了解更多，可以查看我们近期的网络研讨会《Security For Istio – an Incremental Approach》。

## 总结

- **1.5 的核心不是新功能，而是把两个结构性负担拆掉**：请求路径上的 Mixer、部署时的多组件控制平面。
- **istiod 的收益是可运维性。** 单二进制意味着安装、升级、排障的对象从四五个变成一，这也解释了 1.6 为什么要把「完成向 istiod 的迁移」单列为一条。
- **扩展模型换了，写法也得换。** Mixer 时代的 adapter/CRD 扩展在 1.5 之后不再适用，要改用 Envoy 扩展（Wasm）；从 1.4 升级的团队必须把这块列入改造清单。
- **安全侧的改动是默认值变化，不是可选功能。** mTLS 自动启用与 SDS 分发证书会改变 Pod 间通信的实际行为，灰度时要注意「部分启用」造成的双向认证失败。
- **1.6 的信号值得注意：虚拟机接入。** 允许非 Kubernetes 工作负载加入网格，意味着 Istio 开始正面处理「存量 VM 与新集群共存」这个真实场景。
- **容易踩的坑**：以为「升到 1.5 就自动变快」。变快的前提是把策略/遥测从 Mixer 迁移到 Envoy 扩展的等价配置上；只升级控制面而不改配置，可能同时失去策略生效与遥测数据。
