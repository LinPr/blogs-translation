# APIOps 与 API 网关：把开发的「手感」找回来

> 原文标题：APIOps and an API gateway: Get your development groove back
> 原文链接：https://www.cncf.io/blog/2024/11/20/apiops-and-an-api-gateway-get-your-development-groove-back/
> 发布日期：2024-11-20
> 原文作者：Joel Hans

---

## 核心要点

- 开发者在应用代码上有成熟的 Git 工作流，但 API 上生产时往往被迫跳出这套流程，去网关的 Web 控制台点选配置或敲一串 `curl`。
- APIOps 把 DevOps 的自动化协作与 GitOps 的声明式 IaC 合到 API 生命周期里，让 API 定义与网关策略都进 Git 仓库。
- 落地 APIOps 有两种典型失败模式：小公司「完全自由」导致每家 API 各不相同，大公司「集中管控」导致排队拥堵。
- 真正的问题不在 APIOps 方法论，而在多数 API 网关的 ingress 与全局交付能力——要么单点故障、要么锁死某家云。
- 在 ngrok 上的落地路径是：Git 仓库 → Argo CD 自动同步 → Kubernetes Operator 绑定 HTTPRoute → ngrok 统一入口 → 容器化后端。
- 统一 ingress 把 TLS、全局调度、高可用与故障切换接走，开发者只写 YAML 策略，运维只负责放行。

## 导读

这篇文章讨论的是一个很具体的落差：写业务代码时你有一整套顺手的工具链，但从 API 到生产的那最后一段，多数 API 网关却要求你离开 Git、去控制台点配置。作者 Joel Hans 来自 ngrok，他先把 APIOps 的由来与两种失败模式讲清楚，再论证瓶颈其实在 ingress 层，最后给出 ngrok 上的完整落地链路。文中关于「小团队各自为政」和「大团队排队等放行」的对照，即使你不用 ngrok 也值得一读——那是所有平台团队都会撞上的组织问题。

---

开发者都爱一种「手感」。

不是说要放点爵士乐给工作日加点格调，而是指你构建应用时依赖的那套固定套路。想象一下黑胶唱片上的纹路——你放爵士乐时唱针走的就是那些沟槽。能跑通的沟槽：开发环境、版本控制、声明式配置、和同伴一起做代码评审、为测试套件准备的 CI/CD 流水线……

顺着这些沟槽走下去，你能在不烧脑的前提下拿到左移的安全、对「大家在共同构建什么」更清楚的可见性，以及更高的质量。这就是沿用已被验证的传统的无可争议的好处：构建应用的开发者体验能一路相对平稳地延伸到生产。真到了运维变乱的地方，你手上还有大量让人兴奋的 *软件交付* 和 *DevSecOps* 平台可选，帮你冲过终点线。

但用同一套手感把 API 送上生产，就是另一回事了。

> *提示：急着想看 ngrok 的 APIOps 工作流背后真实基础设施？直接跳到下面的 **用 ngrok 的生产级 API 网关与统一 ingress 构建** 一节。*

大多数根深蒂固的 API 网关厂商——不管部署在本地还是云上——都在你即将上生产前的最后一步把你晾在那儿。当你想启用 JWT 认证这类必备策略时，得在网关那套别扭的 Web 控制台里跋涉，享受用 CSharpScript 之类语言写逻辑的乐趣。加个速率限制也好不到哪去，得对管理 API 打一长串 `curl` 请求。

即使它们提供了更友好的配置方式，那通常也是事后补上的，为了跟上竞争而已。真要用，你还得经历一次痛苦的拆换，才能把功能追平。

如果你有一支专职的 DevOps 或平台工程团队替你扛下所有运维烦恼，上面这些结果也许还行。听起来很美吧？现实是，大多数开发者付不起这个代价——时间、认知负担、以及对质量的风险——在最后一刻跳出手感。在你需要良好开发者体验的时候放弃 Git 驱动的开发生命周期，不可能是一个可行的长期方案。

那么，把 API 网关配置写成代码、把流量策略纳入版本控制、让部署在任何环境都可重复——这些对你能带来多大收益？

## APIOps 的由来与应用

如果你还没听过 APIOps，这里是简版：APIOps 的目标是把 DevOps 和 GitOps 里那些有益的流程（更多沟槽）整合进 API 开发。

APIOps 借鉴 DevOps 的自动化与集成基础，改善你在整个 API 生命周期上的协作，加快发布周期同时把缺陷压到最低。它同时把 GitOps 之所以擅长自动化基础设施供给的东西折进来——依赖 Infrastructure as Code（IaC）与正式的变更机制——让生产部署更可控、质量更高。

> 💡 **译注**：APIOps 这个后缀沿用的是 DevOps → GitOps → APIOps 这条命名链：DevOps 提供「文化与自动化」，GitOps 提供「以 Git 为唯一事实来源、控制器持续调和」，APIOps 则把两者套用到 API 上。为什么值得单独起个名字？因为 API 的「配置」天然分裂在两处——应用代码里，以及网关那层流量策略里；后者长期被排除在 Git 之外，于是它成了可审计性与可重复性的盲区。APIOps 的核心主张只有一句：把流量策略也当成代码来管。

因为你的 Git 仓库就是唯一事实来源，它不只规定上游服务是什么，还规定它如何在生产中对外提供，于是你才能开始回答前面那个问题：

- **在代码里设定配置？** 当你用 IaC 的基本方式声明 API 网关应该如何运作时，就不必再操心去记录你对网关厂商 API 打过哪些 `curl` 命令。
- **把策略纳入版本控制？** 有了 Git，你和同伴围绕同一个事实来源协作。你的 API——它的应用代码与网关配置——*就是* 你的 Git 仓库，此外别无他物。
- **用同一套流程部署到任何环境？** 因为 GitOps（以及随之而来的 APIOps）配置定义的是部署的*期望状态*，所以每次部署都会复现同一套基础设施。无论在你的本地开发环境还是生产服务器上。

GitOps 与 APIOps 还顺带给你一些别的好处：

- 对部署的架构与运行方式有可见性，因为一切都*必须*存放在同一个仓库里。
- 内置的 API 配置与策略变更审计日志——看你的提交历史就够了。
- 通过 `git revert` 更容易回滚。
- 可重复的部署，能搬到任何区域或云厂商，这本身就是你新灾难恢复计划的第一步。
- 关键流量策略的一致应用——同样，你*必须*在 Git 里实现它们，而不是在网关厂商的 Web 控制台或管理 API 里。

接下来的问题就变成：你的 API 网关到底让不让你做 APIOps？如果答案是*让*，对话很快会转到：你到底怎么把流程做对？即便正确的沟槽就摆在你面前，把团队带偏也很容易。

### 案例一：纯粹的自由

公司越年轻，越可能挑了一个允许某种程度 APIOps 的 API 网关厂商，也越可能放手让每个人随意创建、配置、部署 API。你必须在烧完现金之前冲出 MVP 或者完成转型，所以「每个 API 都长得不一样」根本不重要。

不同的厂商。不同的认证策略。不同的仓库。不同的分支保护。不同的灾难预案。对「质量」「安全」「可用性」各不相同的理解。

你可以跑得很快，但确实很混乱。

### 案例二：集中式的 DevOps / 平台管理

更大、更老的公司更可能有专职团队来「拥有」APIOps 流程。他们通过设定护栏——规定开发者应当如何设计与部署 API——来维持生产环境的质量。

你感激他们的高标准，让你不用太操心 API 生命周期的运维那头，但你也确实感受到了把辛苦成果都推过他们这道关口的痛。

你的 API 也许完全稳定，但拥堵拖慢了你。

### 找出共同的问题！

你可能会想，APIOps 作为一种方法论是不是本身就有缺陷。如果它都没法帮开发者找回手感，那意义何在？这里的失效点不是 APIOps，而是大多数 API 网关处理 ingress 与 API 全局交付的方式。换句话说：它们根本不处理。

自建部署的 API 网关从单一故障点运行，并且需要精湛的运维手艺；云上的 API 网关则把你锁死在特定云厂商，深度定制能力也远远不够。无论哪种情况，把多个 API 网关接到你的基础设施和一张全球交付网络上，这件网络与运维的活儿都离你的核心能力很远。高可用与故障切换的责任仍然压在你身上。你两周前就收尾的那个 API，仍然在等 NetOps 团队给你开绿灯。

APIOps 让生命周期的早期阶段对开发者友好，但在整条线的最后一端，你仍然需要开发者友好的 ingress。

## 用 ngrok 的生产级 API 网关与统一 ingress 构建

我们把 [ngrok 的 API 网关](https://ngrok.com/use-cases/api-gateway)做成既灵活又由开发者定义，也就是说它已经为 APIOps 工作流准备好了，能顺着你已经熟悉并喜爱的那套手感走。一旦你有了 ngrok 的统一 ingress，采用 APIOps 就变得相当直接。

举例来说，你先为后端服务在单个 Git 仓库里开发一个新 API，一个 `Dockerfile` 把该服务容器化，再加上几个以 YAML 形式存在的 Kubernetes manifest 充当 IaC 文件。

整条链路上没有任何一步需要回到网关的 Web 控制台，下图是它的完整走向：

{{< figure src="/images/posts/cncf/1041-apiops-and-an-api-gateway-get-your-development-groove-back/01-apiops-flow.svg"
    caption="ngrok 上的 APIOps 链路：Git 仓库承载服务代码、manifest 与 Traffic Policy，Argo CD 自动同步到集群，Operator 把 HTTPRoute 绑定到 ngrok 统一入口，再由入口转发到容器化后端。" >}}

基于 Git 的地基？✅

接着，你供给一个 Kubernetes 集群——可以是本地工作站上用于概念验证的 `minikube` 集群，也可以是 GKE 上对应的生产级版本。用 Helm 安装 [ngrok Kubernetes Operator](https://github.com/ngrok/kubernetes-ingress-controller) 来处理安全而灵活的 ingress，随后再装一个 GitOps 工具如 [Argo CD](https://argo-cd.readthedocs.io/en/stable/) 来接管持续部署的所有工作。

以 Git 为事实来源、自动化且可重复的 GitOps 部署？✅

然后，你通过叠加新的 CRD 并把它们引入到 HTTPRoute 里，为现有的 IaC 加上 API 网关的 [Traffic Policy](https://ngrok.com/docs/http/traffic-policy/?cty=k8s)，Kubernetes Operator 会用这些策略把进来的流量导向你容器化的后端 API 服务。Traffic Policy 对入站请求和出站流量都生效，让你可以快速叠加 [JWT 认证](https://ngrok.com/blog-post/new-feature-jwt-validation)、速率限制，以及大量[其他自定义规则](https://ngrok.com/blog-post/api-gateway-policy-management-examples)。

API 网关策略由 YAML 定义、由 Git 版本控制？✅

最后，你可以启用 Argo CD 的自动同步，让每一个合并的提交都自动部署——无论是后端服务上的一个 bugfix，还是为保护公开 API 免遭滥用而新增的一种认证方式。

完整的 APIOps？✅

ngrok 通过统一 ingress 帮你绕开上面提到的那些问题场景。不用再操心网络基础设施或 TLS 证书签发，不用再琢磨全球交付网络、高可用或地域感知的故障切换。开发者在便利的 API 网关接口上高效工作，运维人员——当他们确实介入时——也能比以往更快地放行新部署。

没有混乱，没有拥堵。只有一条顺滑的沟槽。

想完整走一遍技术配置流程，把 APIOps 带进你的下一个 API 项目，请看我们的[操作指南](https://ngrok.com/docs/integrations/argocd/apiops)。

最终，在 ngrok 上跑 APIOps 工作流还会带来一些额外的收益：

- **环境无关**：同一个 Git 仓库在你本地机器上、在你的 CI/CD 流程拉起的预发环境里、以及在生产环境里，部署出的东西完全一致。
- **全局加速与负载均衡**：无论 API 消费方从哪儿发起请求都能把延迟压到最低，并在故障时自动恢复以保持 API 在线。
- **更多开发者自主权**：可以自行控制速率限制、请求/响应改写这类 API 策略，加上更深的治理护栏，而不必完全依赖运维同事。
- **内置 DDoS 防护**：既挡住恶意攻击，也挡住因配置错误把上游部署压垮的情况。
- **可观测性能力**：比如 [Traffic Inspector](https://ngrok.com/blog-post/network-traffic-inspector-ga)，可以直接在你的 ngrok dashboard 里捕获甚至重放特定请求。

## 接下来做什么？

你的新 API 开发手感里现在多了 ngrok——如果还没注册，[现在就注册](https://dashboard.ngrok.com/signup)，开始用 Git 与 IaC 定义你的 API 网关，而不是靠晦涩的管理 API 调用。

有了账号之后，不只是操作指南，我们所有关于 ngrok 开发者定义型 API 网关如何配合 Kubernetes 上 APIOps-ready 部署的资料都值得一看。

- 操作指南：[用 Argo CD 与 ngrok 以 APIOps 部署生产级 API 与网关](https://ngrok.com/docs/integrations/argocd/apiops)
- ngrok 博客：[Kubernetes Gateway API 的 Traffic Policy 支持](https://ngrok.com/blog-post/policy-support-in-gateway-api)
- 文档：[Kubernetes Operator 用户指南 —— Traffic Policy 的网关组合](https://ngrok.com/docs/k8s/user-guide/#gateway-composition)

如果你试过我们的操作指南，或者勇敢地把 APIOps 核心理念实现在了自己的基础设施上，我们很想在我们的新 [ngrok 社区仓库](https://github.com/ngrok/ngrok)听到你的声音——那里是讨论 ngrok 一切话题的最佳场所，包括 bug 报告与产品反馈。

---

## 总结

- **落差的本质是「退出工具链」**：APIOps 要解决的并不是技术难题，而是「上生产前必须离开 Git、去控制台点配置」这个流程断裂，它直接损害开发者体验与变更可审计性。
- **两种失败模式指向同一个根因**：小公司各自为政、大公司排队等放行，看似相反，实质都是 ingress 与全局交付没被平台化——前者缺护栏，后者缺自助。
- **网关是 APIOps 的最后一公里**：声明式策略写得再漂亮，若网关不支持 IaC、且自建网关是单点故障、云网关又锁厂商，流程在终点前依然断掉。
- **最小可行链路**：Git 仓库（服务代码 + `Dockerfile` + K8s manifest + Traffic Policy CRD）→ Argo CD 自动同步 → ngrok Operator 绑定 HTTPRoute → 统一 ingress。这条链路上没有一步需要人肉点击控制台。
- **适用边界要说清**：本文由 ngrok 团队成员撰写，结论自然导向其产品；APIOps 的组织侧建议（护栏与自助的平衡）是通用的，具体工具选型仍需按自身云环境评估。

