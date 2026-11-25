# 发布 OpenFeature Web SDK v1

> 原文标题：Announcing the OpenFeature Web SDK v1
> 原文链接：https://www.cncf.io/blog/2024/03/19/announcing-the-openfeature-web-sdk-v1/
> 发布日期：2024-03-19

---

## 核心要点

- OpenFeature 正式发布 Web SDK v1，把特性开关（feature flag）能力从服务端扩展到浏览器，形成全栈一致的求值体验。
- Web SDK 采用**静态上下文范式**：evaluation context 在整个用户会话期间基本不变，因此可以做强缓存，在弱网和 provider 故障时仍保持快速、稳定。
- 静态上下文范式还带来一个关键设计决定：**provider 变成无状态**，缓存、回退等职责上移到 SDK，provider 作者只需实现单次求值。
- SDK 本身可独立使用，同时是框架专用实现的底座；官方已有 React SDK 封装自动重渲染与 Suspense，Angular、Vue、Svelte 在路线图上。
- 移动端由 Spotify 捐赠的 Kotlin 与 Swift SDK 覆盖，配合 Web SDK 已能覆盖大多数客户端平台。
- 社区正在制定 OFREP（OpenFeature Remote Evaluation Protocol），用于标准化「通过网络远程求值」的交互方式。

## 导读

OpenFeature 从诞生起就被问「客户端什么时候支持」。这篇文章是答案：Web SDK v1 发布，意味着团队可以用同一套 flag 语义贯穿服务端与浏览器。文章重点不在 API 细节，而在解释一个设计判断——Web 端为什么必须走上「静态上下文」这条路，以及这个选择如何反向影响 provider 的实现方式（无状态）与生态扩展（框架 SDK、移动 SDK、OFREP）。读完你会清楚：什么场景该用 Web SDK，什么场景仍需服务端求值，以及框架专用 SDK 到底替你封装了什么。

---

## 走向全栈

从 OpenFeature 诞生之初，就一直有人询问客户端侧的支持。由于基于 Web 的应用构成了人们日常接触的绝大多数应用，我们非常高兴能为团队提供贯穿整个技术栈的一致特性开关体验。Web SDK 是一个基础 SDK，它既可以单独使用，也为各框架的专用实现打好地基。一个厂商中立的 Web SDK，为一大票技术提供了人人都能用的机会。Web 框架生态极其庞大且不断演进，如今比以往任何时候都更需要大家走到一起，确保特性开关对所有人都是可及的。

## Web 端与服务端的差异

乍看之下，在 Web 上使用特性开关似乎和服务端用法相似。很多情况下确实如此！然而，其中存在细微但重要的差别。在 OpenFeature 中，我们把这两种不同的方式提炼为**静态上下文**与**动态上下文**两种范式。静态上下文范式常用于客户端，也正是 Web SDK 所支持的范式。引入这一范式的理由可以看我们那篇 [Catering to the client-side](https://openfeature.dev/blog/catering-to-the-client-side/) 博客。

特性开关通常会利用上下文中相关的数据——比如用户 ID、地理位置、浏览器类型——来支撑强大的定向能力。在 OpenFeature 中，我们把这称为 **evaluation context**（求值上下文）。在 Web 或移动端，evaluation context 在一次用户会话的整个期间通常保持不变，这就是所谓的**静态上下文范式**。这一范式代表了一种简单、灵活且强大的客户端特性开关求值思路。尤其是，它为健壮的缓存而设计，同时考虑了慢速网络，并具备很高的容错性。这保证了求值开销极小，且速度快而稳定。

> 💡 **译注**：为什么 Web 端非要「静态」？因为浏览器里一次页面加载可能要连续求值几十个 flag，而每次远程求值都要跨网络、受 provider 可用性影响。把 context 固定下来，SDK 就能把「同一个 flag key + 同一份 context」的结果缓存住，只在必要时刷新；即使 provider 临时不可用，也能用上一次的缓存值继续渲染。代价是 context 不能在会话内逐次变化——需要请求级动态变量的场景，仍然应该由服务端求值。

{{< figure src="/images/posts/cncf/764-announcing-the-openfeature-web-sdk-v1/01-eval-flow.svg"
    caption="Web SDK 的求值链路：应用提供静态 context，provider 只负责单次求值，缓存与回退由 SDK 承担。" >}}

下图把两种上下文范式的取舍并排对比：

{{< figure src="/images/posts/cncf/764-announcing-the-openfeature-web-sdk-v1/02-context-paradigms.svg"
    caption="静态上下文用「上下文在会话期内不变」换取缓存与容错；动态上下文保留了逐次变化的灵活性，但依赖后端实时计算。" >}}

## 影响不止于客户端

确保各厂商与工具之间的一致性，是我们最看重的事情。在 OpenFeature 规范中定义静态上下文范式的同时，我们发现了简化 provider 开发的机会。其中一个例子就是让 [provider 变成无状态](https://openfeature.dev/blog/reconciling-with-state/#wider-implications-stateless-providers)。这把责任从 provider 作者转移到了 SDK 侧，使 provider 更容易开发，并保证不同实现之间的行为一致。

## 接下来做什么

Web SDK 本身已经很好用，但当它利用上各框架的专属能力时，会变得更强大、更易用。[React SDK](https://openfeature.dev/docs/reference/technologies/client/web/react/) 就是个绝佳例子。它把诸如组件自动重渲染和[内置 suspense](https://react.dev/reference/react/Suspense) 支持这类功能背后的实现细节抽象掉了。我们计划支持更多框架，包括 Angular、Vue 和 Svelte。

虽然这篇文章聚焦 Web SDK，但我们并没有忘记移动端。我们在 Spotify 的朋友最近捐赠了初版的 [Kotlin](https://openfeature.dev/docs/reference/technologies/client/kotlin/) 与 [Swift](https://openfeature.dev/docs/reference/technologies/client/swift/) SDK。这两者构成了移动端的主要技术栈，配合 Web SDK，已覆盖大多数客户端平台。

最后，OpenFeature 一直在努力制定 [OpenFeature Remote Evaluation Protocol（OFREP）](https://github.com/open-feature/protocol)。这项计划旨在标准化「如何通过网络对特性开关进行求值」，从而让支持该协议的工具与厂商之间能够顺畅互操作。

## 参与进来

OpenFeature 由一批特性开关领域的专家与爱好者组成。如果你想[参与其中](https://github.com/open-feature/community)，不必害羞！参加社区会议，或者加入 [CNCF Slack](https://slack.cncf.io/) 的 #OpenFeature 频道，与我们一起打造一个真正有益于行业的优秀开放标准。

[Web SDK](https://openfeature.dev/docs/reference/technologies/client/web/) 现在已经可用。试一试，并告诉我们体验如何。我们迫不及待想看到你构建出的东西！

## 总结

- **Web SDK v1 的定位是「基础 SDK」**：它能直接用于纯 Web 项目，也是 React／Angular／Vue／Svelte 等框架实现的底座，语义与规范保持一致。
- **静态上下文是 Web 端的正确默认值**：会话期内的 context 稳定，才能换到强缓存、弱网容忍和 provider 故障下的可用性；需要请求级动态变量的场景，交给服务端求值更合适。
- **provider 无状态是这条范式的直接推论**：缓存、回退、重试都在 SDK 侧实现一次，provider 只做「给定 key 与 context，返回变体」，跨厂商行为更容易对齐。
- **框架 SDK 的价值在于替你处理渲染生命周期**：以 React SDK 为例，组件重渲染与 Suspense 都被封装，业务代码不必手写订阅逻辑。
- **关注 OFREP 的进展**：它解决的是「远程求值」这一层缺乏标准的问题，会让不同 flag 工具与客户端库之间可以互换。
- 一句话：Web SDK v1 让 OpenFeature 从「服务端的开放标准」变成「全栈的开放标准」。
