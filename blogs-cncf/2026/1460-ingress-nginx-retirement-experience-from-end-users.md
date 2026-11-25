# Ingress NGINX 退役：来自最终用户的实战经验

> 原文标题：Ingress NGINX retirement: Experience from end users
> 原文链接：https://www.cncf.io/blog/2026/04/02/ingress-nginx-retirement-experience-from-end-users/
> 发布日期：2026-04-02
> 原文作者：CNCF End User TAB

---

## 核心要点

- CERN 截至 2025 年底仍有约 60% 的部署以 ingress-nginx 作为 ingress controller；官方建议首选迁到 Gateway API，过渡期则换回 Traefik，并由平台侧提供常用 annotation 的等价映射。
- Boeing 把这次退役当成架构演进的催化剂：旗舰集群已引入 Istio Service Mesh，新选型统一走 **CNCF Landscape** 与 **CNCF Maturity Levels** 的尽职调查流程。
- 某大型科技公司的平台团队最终选择 Envoy Gateway，理由是它基于 Kubernetes Gateway API、架构可扩展，并支持基于角色的职责划分与标准化网络、可观测性、认证能力。
- 迁移真正的阻力不是配置改写，而是 annotation 造成的控制器锁定，以及来自 chart 依赖的 Ingress 资源——前者要靠文档化，后者要靠向上游贡献 Gateway API 支持来解。
- ingress-nginx 退役 ≠ NGINX 退役：社区维护的 `ingress-nginx` 与 NGINX 官方的 NGINX Ingress Controller 是维护者、架构、支持模式都不同的两个项目。

## 导读

2025 年 11 月 KubeCon + CloudNativeCon North America 上，Kubernetes 社区宣布了 ingress-nginx 的退役计划：已有部署继续可用，但不再有新的演进。CNCF 最终用户技术咨询委员会（End User TAB）借这个时机，请已经走完迁移的组织讲清三件事——选了哪条路、为什么、踩了什么坑。CERN、Boeing 和一家大型科技公司分别给出了 Gateway API、Istio Service Mesh 和 Envoy Gateway 三种答案，而三家的「经验教训」高度一致：锁定要提前记录，子项目的成熟度要单独评估，并且永远给意外事件留出人力余量。

---

去年 11 月在亚特兰大举办的 KubeCon + CloudNativeCon North America 上，官方宣布了 [ingress-nginx 的退役](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)。

如原始博客所述，已有的 Ingress NGINX 部署会继续正常工作，安装产物也会继续提供。但另一方面，现在正是审视后续方案的好时机——比如 Gateway API，或者另一个 ingress controller。

我们认为此刻正适合请那些已经走过这一流程的人，分享他们的经验、所做的选择与理由，以及其他收获。

下图是三家的去向：

{{< figure src="/images/posts/cncf/1460-ingress-nginx-retirement-experience-from-end-users/01-migration-paths.svg"
    caption="同一次 ingress-nginx 退役，三家组织因既有技术栈不同而给出三种答案：CERN 主推 Gateway API、过渡用 Traefik，Boeing 收敛到 Istio，一家大型科技公司选 Envoy Gateway。" >}}

### CERN

这些年来我们在集群里加入了多种 ingress controller 选项。这样做是为了补上不同 controller 在功能上的空缺，在早期尤其相关——比如处理 ssl passthrough 或与 cert-manager 集成的时候。由于这些配置依赖 annotation，也就意味着即便你并没有用到那些特定特性，也已经被锁定在某个具体 controller 上。

截至 2025 年底，约 60% 的部署仍依赖 ingress-nginx 作为 ingress controller。

#### 建议与挑战

在内部，我们开始跟踪仍依赖 ingress-nginx 的其余部署。在完成第一轮宣传之后，我们会更紧密地跟进剩余案例，与这些具体部署协作，尽快完成迁移。

在宣传中，我们向集群 owner 强调了以下建议。

**选项 1：迁移到 Gateway API**

作为 Ingress 的现代替代品，这是我们面向内部用户的首选推荐。

2025 年我们把默认 CNI 插件切换为 Cilium，它内置了对 Gateway API 的支持。迁移到新 API 的难度取决于具体部署：

- 对于我们自己的服务和组件，我们掌控着负责创建 Ingress 资源的 helm chart 或其他部署模板。这类情况迁移比较轻松，只需改动少量 values 配置，或对模板做一次重构。
- 在另外许多情况下，Ingress 资源来自 chart 依赖。这时要么上游 chart 已经提供了 Gateway API 选项，要么我们尝试把它作为新特性贡献上去。

**选项 2：换用其他 Ingress Controller**

对于那些依赖项尚未提供所需配置、因而无法改用 Gateway API，且验证这些变更还需要一段时间的部署，这可能是更好的选择。

在等待相关开发合并并发布期间，用户可以选择换用其他 Ingress controller。在我们的部署中，建议迁回 Traefik，我们也会为最常用的 annotation 提供对应的等价映射。

#### 经验教训

虽然不像云原生早期那样常见，但这类事件——需要从某个特定方案或项目中迁走——是应该被预期到的。过去我们曾两次因为新需求，或当初选定的上游项目在成熟度上发生变化，而更换 CNI 提供商。

从这些过往经历中得出的两点，同样适用于 ingress-nginx 这次事件：

- 当某些配置把用户锁定到特定插件或提供商时，要确保这一点被妥善记录，并在平台团队和最终用户团队内部形成共识。为了 ssl 重定向，或为了调整 proxy body 大小、buffering 而在 Ingress 配置里使用 annotation，就是很好的例子。把这些写下来，可以避免日后的意外。
- 对技术栈里的每个组件做适当的审查与跟踪至关重要，尤其是 CNCF 毕业项目下的子项目。举例来说，ingress-nginx 就住在 Kubernetes 的 github 仓库里，却并不具备主项目应有的成熟度——最近的退役公告让这一点变得显而易见。
- 确保始终留有一部分余力来处理这类事件。依赖 CNCF 里这类开放、由社区支撑的项目能带来巨大收益，但对成熟度不清晰或偏低的项目，要保证有足够的缓冲来应对意外。

> 💡 **译注**：这里说的「锁定」不是指被某个厂商的商业协议绑住，而是指配置层面的隐性耦合。Ingress 资源本身是标准 API，但「怎么调」长期靠各 controller 自行定义的 annotation 实现——`nginx.ingress.kubernetes.io/proxy-body-size` 这类键名只有 ingress-nginx 认。于是哪怕业务只用到最基础的 Ingress 语义，只要 YAML 里躺着一条 annotation，迁移时就无法简单地把 controller 换掉，必须先人工判断这条 annotation 在新 controller 上等价于什么。这也是为什么 CERN 强调「文档化」而不是「换个实现就好」。

### Boeing

**基础设施复杂度与受监管环境**

Boeing 的 Kubernetes 足迹由其多样性定义，因此需要一个能兼顾若干不同运行环境的策略：

- **公有云**：利用 AWS、Azure 等厂商的弹性承载企业应用。
- **本地部署**：位于 Boeing 自管数据中心的高性能集群，承载敏感 IP 与工程负载。
- **断网 / 气隙**：专用环境——常见于国防或制造场景——没有持续的互联网连接，需要健壮的预打包容器镜像与本地镜像仓库。
- **可交付客户**：为外部客户构建的集群，必须遵循特定的安全协议与基础设施约束，往往还会覆盖 Boeing 内部的默认标准。

**向 Service Mesh 的战略演进**

Nginx Ingress controller 的退役，成了更广泛架构演进的一剂催化剂。Boeing 若干旗舰 K8s 实例此前已经开始集成 **Istio Service Mesh**，用于管理复杂的流量路由、安全与可观测性。对这些团队来说，Istio 提供的框架比传统的「只做 ingress」方案更健壮。

**标准化的选型框架**

对仍处于探索阶段的团队，选型流程建立在行业标准的尽职调查之上。Boeing 团队使用 Cloud Native Computing Foundation（CNCF）的框架——具体是 **CNCF Landscape** 与 **CNCF Maturity Levels**——来确保被选中的技术具备航空航天长生命周期所需的社区支持与安全审计。

> 💡 **译注**：原文发布时残留了一段未清理的编辑提纲——「希望有多个最终用户报告其迁移过程、所选的替代方案及理由，方案包括替代 controller 以及迁移到 Gateway API」。这是作者写给协作者的写作备忘，不是正文论述。它的存在恰好说明一件事：这篇稿子在 Boeing 之后明显收尾仓促，「大型科技公司」一节至今匿名，经验教训也没有展开成段。

### 经验教训

（原文此节同样只有一条未清理的编辑备忘：「希望最终用户报告本次事件的经验教训，特别是需要留足资源来处理这类事件、审慎评估项目及其子项目等。」其内容与 CERN 小节的三条教训一致，可对照阅读。）

### 大型科技公司

多年来，NGINX 在多数企业组织中被用作 ingress controller。过去十年，作为向云原生 Kubernetes 基础设施转型的一部分，ingress-nginx 提供了网络层的桥梁，支撑大规模的低延迟连接，甚至为零信任配置提供双向 mTLS 连接。随着 ingress-nginx 于 2026 年 3 月退役在即，一项减少乃至移除这一基础设施依赖的工作一直在推进，以降低运行云原生系统的风险。有两个方案被认为可行：

1) 使用 Traefik，因为它具备配置兼容性；或

2) 使用 Envoy Gateway，它基于 Kubernetes Gateway API，提供可扩展的架构与基于角色的支持。

部分平台团队的选择是 Envoy Gateway——它以对标准化网络、可观测性与认证的支持，为云原生基础设施架构做了前瞻性铺垫。

**编者注：**

NGINX 本身并未退役。本文引用的退役公告仅针对社区维护的 `ingress-nginx` 项目，不应与 NGINX 开发者维护的商业及开源 NGINX 产品混淆。`ingress-nginx` 与 [NGINX Ingress Controller](https://www.nginx.com/products/nginx-ingress-controller/) 是两个不同的项目，维护者、架构与支持模式各不相同。

---

## 总结

- **选型没有唯一解，只有约束下的解**：CERN 有 Cilium 的 Gateway API 原生支持，所以主推 Gateway API；Boeing 已在用 Istio，于是把 ingress 收敛进 mesh；另一家大型科技公司则需要基于角色划分的可扩展架构，选了 Envoy Gateway。同一件事出现三种答案，是因为三家的既有技术栈不同。
- **迁移成本主要在「依赖链」而不在「自己写的 YAML」**：CERN 的经验是自有 chart 改几个 values 就行，真正拖时间的是 chart 依赖里的 Ingress 资源——解法是推动上游支持 Gateway API，或退一步先换 controller。
- **annotation 是锁定之源**：只要用了控制器私有的 annotation，迁移就必须逐条做语义映射。把这类耦合写进文档，是最便宜的保险。
- **子项目要单独评估成熟度**：ingress-nginx 挂在 Kubernetes 仓库下，容易被默认当成「和 Kubernetes 同级」的成熟度，事实并非如此。为这类组件预留人力余量，是这次最普遍的教训。
- **别把两个项目搞混**：`ingress-nginx`（社区维护、本次退役）与 NGINX 官方的 NGINX Ingress Controller（商业支持）是完全独立的两条产品线。
