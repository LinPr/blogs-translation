# 以开放协作把 AI Gateway 能力带进 Envoy 社区

> 原文标题：Open collaboration to bring AI Gateway features to the Envoy community
> 原文链接：https://www.cncf.io/blog/2024/10/18/open-collaboration-to-bring-ai-gateway-features-to-the-envoy-community/
> 发布日期：2024-10-18

---

## 核心要点

- Tetrate 与 Bloomberg 发起开放协作，把面向生成式 AI 的流量处理能力直接做进 **Envoy**（经 Envoy Gateway 与 Envoy Proxy），而不是锁在某家企业的商业许可里。
- MVP 锁定三个功能：**Usage Limiting**（按 token 控制用量）、**Unified API**（统一多家 LLM Provider 的客户端接口）、**Upstream Authorization**（对多个上游 LLM Provider 的鉴权配置）。
- 传统 API 网关按**请求数**限流对 LLM 无效——LLM 计算复杂度差异极大，唯一有意义的计量单位是 token 数。
- 选择在 CNCF 的 Envoy 项目内共建，理由是多方参与的开源项目能避免单一厂商风险，让整个行业受益。
- 这三个特性不只服务 LLM 流量，最终也会让走同一网关的普通 API 请求受益。

## 导读

这是一篇立场明确的厂商联合声明：AI 流量处理不该成为某个商业产品的护城河。文章的论证路径很短——先说明 LLM 流量与传统 API 流量在计量方式上的根本差异，再给出 MVP 的三个功能点，最后解释为什么必须放在 Envoy 这个中立项目里做。技术密度不高，但对正在选型 AI Gateway 的团队有用：它把「AI 网关到底需要什么」收敛成了三个可验证的能力项，也点出了按 token 计费/限流这一核心机制。读的时候注意，这是 Tetrate 与 Bloomberg 的合作声明，不是功能交付公告，功能当时仍在开发中。

---

行业正在拥抱生成式 AI 能力，我们也需要在全行业的尺度上演进流量的处理方式。把 AI 流量处理特性限定在商业许可里，对行业需求是有害的：这种做法把激励局限在单一商业实体及其客户身上，即便是单家公司发起的开源项目，也无法促成跨公司的开放协作。

这样一类共同挑战，正是通过开放协作来构建必要特性的机会。我们相信，通过开放协作把不同的用例与需求汇聚起来，会带来更好的方案并加速创新。跨公司、跨行业地开放协作软件，能让行业从多元的专业知识与经验中受益。

这就是为什么 Tetrate 与 Bloomberg 发起了一项开放协作，为生成式 AI 集成的新时代带来关键能力：在 Envoy 社区中公开协作，通过 Envoy Gateway 和 Envoy Proxy 把 AI 流量处理能力带进 Envoy。

## 为什么需要 AI 流量处理能力

发往 LLM 模型的流量，与传统 API 流量到底有什么不同？

表面上看起来很相似：流量来自发起 API 请求的客户端应用，这个请求需要抵达托管 LLM 模型的提供方。

然而它确实不同。管理来自多个应用、发往多个 LLM Provider 的流量，带来了传统 API Gateway 特性无法应对的新挑战。

举例来说，基于请求数的传统限流对控制 LLM Provider 的用量并不奏效，因为它们是计算复杂度很高的服务。为了计量用量，LLM Provider 会把请求消息与响应消息中的词做 token 化，并统计使用的 token 数量。这个计数能很好地近似一次请求的计算复杂度与成本。

下图示意 LLM 请求穿过网关的路径，以及 MVP 三个功能分别落在哪个位置：

{{< figure src="/images/posts/cncf/978-open-collaboration-to-bring-ai-gateway-features-to-the-envoy-community/01-ai-gateway-flow.svg"
    caption="LLM 请求穿过 Envoy AI Gateway：统一 API 在入口侧收口多 Provider 差异，用量限制与上游鉴权在出口侧处理 token 计量和凭据。" >}}

除了控制 LLM 用量，还有更多与易集成性和高可用架构相关的挑战。仅优化服务质量已经不够，采用者必须实时考虑使用成本。当生成式 AI 的采用者为自己的系统寻找能应对这些挑战的网关方案时，他们常常发现必要功能被锁在商业许可之后。

### 三个关键的 MVP 特性

现在来看看处理 AI 流量给网关带来了哪些新挑战。我们与 Bloomberg 的协作者一起讨论了几项特性，并共同确定了 MVP 的三个关键功能：

- **Usage Limiting**——按词 token 控制 LLM 用量
- **Unified API**——简化客户端与多个 LLM Provider 的集成
- **Upstream Authorization**——配置对多个上游 LLM Provider 的鉴权

**你还在期待哪些功能？**[联系我们](https://tetrate.io/get-in-touch/)，分享你的用例，共同定义 Envoy AI Gateway 的未来。

这些特性成为 Envoy 的一部分让我们非常兴奋。它们将惠及与 LLM Provider 集成的用户，最终也会让处理普通 API 请求的网关用户受益。

在 AI Gateway 特性上，我们选择在 CNCF 的 Envoy 项目内协作构建，因为我们相信多方参与的开源项目能通过「不制造单一厂商风险」的方式推动创新，从而让整个行业受益。

> 💡 **译注**：为什么强调「按 token 限流」而不是「按请求限流」？因为一次 LLM 请求的成本取决于输入上下文长度与输出长度，同一个端点下一次请求可能消耗几百个 token，也可能消耗几十万个；按请求数计数会让短请求替长请求买单，也让配额失去与真实成本的联系。这也是 AI Gateway 必须能在响应流结束后回填用量、并把配额判断做成「预扣 + 结算」两步的原因。

下图对比两种计量模型：

{{< figure src="/images/posts/cncf/978-open-collaboration-to-bring-ai-gateway-features-to-the-envoy-community/02-usage-limit-compare.svg"
    caption="传统 API 网关按请求数限流，假设请求之间成本相近；AI Gateway 则必须按 token 计量，因为单次请求的成本可能相差两个数量级。" >}}

## 如何了解更多？

**通过我们的 Newsletter：**[订阅我们的邮件列表以获取更新](https://tetrate.io/join-our-mailing-list/)。

**参加 CNCF 线上圆桌活动**：想进一步了解在企业中集成 AI，可以参加 CNCF 主办的线上活动 [“Enabling AI adoption at scale – The AI Platform with Envoy AI Gateway”](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-enabling-ai-adoption-at-scale-the-ai-platform/)，时间为 10 月 17 日，参与嘉宾来自 Tetrate 与 Bloomberg。你可以提问并与嘉宾实时互动。

**在 KubeCon NA 的 Tetrate 展台看演示**：到 KubeCon NA 的 **#Q2** 展台访问 Tetrate，观看演示并与负责 AI 流量处理特性的工程师交流。

###

如果你刚接触 service mesh，Tetrate 在 [Tetrate Academy](https://tetr8.io/academy) 上提供了一批免费在线课程，能让你快速上手 Istio 与 Envoy。

**你在用 Kubernetes 吗？**[Tetrate Enterprise Gateway for Envoy（TEG）](https://tetrate.io/tetrate-enterprise-gateway-for-envoy/) 是在生产用例中上手 Envoy Gateway 最简单的方式。以易于消费的打包形式获得 Envoy Proxy 的能力，并由 Kubernetes Gateway API 管理。[了解更多 ›](https://tetrate.io/tetrate-enterprise-gateway-for-envoy/)

**[刚开始用 Istio？](https://tetrate.io/tetrate-istio-subscription/get-started/)** 如果你在寻找通往生产环境最稳妥的 Istio 路径，可以看看 [Tetrate Istio Subscription](https://tetr8.io/tid)。Tetrate Istio Subscription 具备在强监管与关键任务生产环境中运行 Istio 与 Envoy 所需的一切，包含 [Tetrate Istio Distro](https://docs.tetrate.io/istio-distro/)——一份 100% 上游的 Istio 与 Envoy 发行版，已通过 FIPS 验证并具备 FedRAMP 就绪能力。对于需要开源 Istio 与 Envoy、又不想要专有厂商依赖的团队，Tetrate 提供唯一的 100% 上游 Istio 企业级支持方案。

---

## 总结

- **问题定义比功能列表更有价值**：文章把 AI 网关的需求收敛为「计量单位变了」这一条根因——token 取代请求数成为成本与配额的锚点，其余功能（统一 API、上游鉴权）都是围绕这条根因展开的配套。
- **Unified API 解决的是客户端耦合**：把 OpenAI 兼容格式、Anthropic 格式等差异收口在网关侧，应用只对接一套接口，换 Provider 时不用改代码。
- **Upstream Authorization 与下游鉴权是两件事**：前者是网关拿着自己的凭据去访问 LLM Provider，密钥不应下发给应用；后者才识别调用方身份。
- **放在 Envoy 里做是架构选择也是治理选择**：Envoy Gateway 已经由 Kubernetes Gateway API 驱动，把 AI 特性叠加在这条既有控制面上，比新建一个数据面更容易被采用，也避免了单一厂商锁定。
- **注意文章性质**：这是合作意向与 MVP 范围声明，不是 GA 公告；文中列出的功能当时仍在开发，落地情况要以 Envoy AI Gateway 的仓库为准。
- 一句话：AI Gateway 的核心不是「转发 LLM 请求」，而是把不可见的 token 成本变成可计量、可配额、可审计的网关策略。
