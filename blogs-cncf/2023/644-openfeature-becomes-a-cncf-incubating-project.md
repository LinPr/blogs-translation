# OpenFeature 成为 CNCF 孵化项目

> 原文标题：OpenFeature becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2023/12/19/openfeature-becomes-a-cncf-incubating-project/
> 发布日期：2023-12-19

---

## 核心要点

- **CNCF TOC 投票通过，OpenFeature 从 Sandbox 升为孵化项目**：距 2022 年 6 月进入 Sandbox 约 18 个月。
- **它是一份规范，而不是一个产品**：为功能开关（feature flagging）定义厂商中立的 API，让 SDK、provider 与后端工具能互换，避免代码层厂商锁定。
- **生态指标**：自进 Sandbox 以来仓库 star 增长 700%、fork 增长 350%、Slack 频道成员增长 627%；当前 1250+ star、2700+ PR、1400+ issue、200 位贡献者。
- **覆盖 7 种语言 SDK**（.NET、Java、PHP、Python、JavaScript、Go、Ruby），12 家厂商提供 server/client provider，并已发布独立的功能开关守护进程 flagd。
- **下一阶段两个新标准**：远程开关求值的线上协议（wire protocol）与标准开关定义格式。

## 导读

这篇是升格公告，但信息量集中在「一个规范项目靠什么活下来」这个问题上。OpenFeature 补的是功能开关领域缺失的公共接口层：应用代码只依赖 API，具体开关由哪个厂商或自建系统求值，可以在不改代码的前提下替换。文章给出了两年积累下来的生态数据、组件清单，以及下一步要从「SDK 规范」扩展到「协议 + 开关定义格式」的路线。读完你会知道它到底解决了什么锁定问题，以及为什么 TOC 把「有没有参考实现」当作规范类项目的关键门槛。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 OpenFeature 成为 CNCF 孵化项目。

OpenFeature 是一个开放规范，为功能开关（feature flagging）提供厂商中立、社区驱动的 API，可兼容多种功能开关管理工具。功能开关是软件开发中的一种技术手段：团队无需修改源代码，就能在产品或服务中启用、停用或改变某些功能或代码路径的行为。

通过 OpenFeature 把功能开关标准化，等于让各种工具与厂商统一到同一套接口之后，这有助于在代码层面避免厂商锁定，并为构建可在整个社区共享的扩展与集成提供框架。

> 💡 **译注**：规范类项目在云原生里处境特殊——它没有二进制可以「装上试试」，采纳者得先找到一个能跑的实现才能验证。所以 Emily Fox 在下面这段话里把「参考实现」点成规范落地的主要难点：规范定义接口，真正的说服力来自那些由社区维护、可以直接 `import` 的 SDK。

> “规范在云原生中占据独特的位置。它让采纳者获得一致的开发与集成模式，从而在各平台上实现统一的功能。但规范在采纳上也有更多挑战，因为它需要参考实现。”OpenFeature 的 TOC Sponsor、Red Hat 高级首席软件工程师 Emily Fox 说。“OpenFeature 借助其才华横溢的贡献者群体，由社区维护各语言的 SDK 作为参考实现，为采纳者提供了多种满足自身需求的选择。他们对协作改进和扩展规范的投入，将持续为项目积攒动能，助其踏上通往 Graduation 的旅程。”

自 2022 年 6 月加入 Sandbox 以来，OpenFeature 迅速获得了厂商支持，包括 LaunchDarkly、Split、CloudBees 和 Flagsmith，以及 eBay、Google、SAP、Spotify 等最终用户。其仓库 star 数增长了 700%，fork 数增长了 350%，Slack 频道成员数增长了 627%。

**主要组件**

- 已发布多种语言的 SDK，包括 .NET、Java、PHP、Python、JavaScript、Go 和 Ruby，这表明 OpenFeature 在跨平台可访问性上取得了进展。
- 来自 CloudBees、ConfigCat、DevCycle、flagd、Flagsmith、Flipt、GO Feature Flag、Harness、LaunchDarkly、PostHog、Split 和 Unleash 的各语言 [server 与 client provider](https://openfeature.dev/ecosystem?instant_search%5BrefinementList%5D%5Btype%5D%5B0%5D=Provider)。
- 发布了功能开关守护进程 FlagD，进一步完善了 OpenFeature 生态。
- 项目文档持续更新，降低了新用户与贡献者的学习曲线。
- 与其他项目的集成：OpenFeature 被设计为可与任何功能开关管理工具或自建方案协作，支持在平台之间无缝切换，或把多个平台整合起来。这种灵活性使它能够很好地融入 CNCF 生态，覆盖多种编程语言，并具备与流行开源项目集成的潜力。

下图是这套分层在代码中的落点：业务代码只认 `Client.evaluate` 这类稳定调用，SDK 之下换掉 provider，就等于换掉了开关后端。

{{< figure src="/images/posts/cncf/644-openfeature-becomes-a-cncf-incubating-project/01-layering.svg"
    caption="OpenFeature 的分层：业务代码 → OpenFeature SDK → provider → 开关后端；厂商差异被收敛在 provider 这一层。" >}}

**重要里程碑：**

- 1250+ GitHub Stars
- 2700+ pull requests
- 1400+ issues
- 200 位贡献者

OpenFeature 现在专注于推动进一步的标准化：在已有的「开关求值 SDK」定义之上，项目正在探索两项新标准——远程开关求值的线上协议（wire protocol），以及标准的开关定义格式。

> “回顾 OpenFeature 过去一年，我为项目的演进感到兴奋。我们的规范已经相当扎实，SDK 的覆盖范围也前所未有。要大力感谢我们出色的贡献者社区！展望未来，我对 wire protocol 这项计划充满期待。前景光明，我们迫不及待想看到 OpenFeature 走向何方！”
>
> Thomas Poignant，技术委员会成员

> “过去一年里，我对功能开关有了很多了解，也看到社区对这个话题的巨大兴趣。作为多个 OpenFeature 项目的维护者，我对项目进入孵化阶段的消息感到兴奋。我相信 OpenFeature 将在下一代软件中扮演关键角色，用标准 API 增强互操作性，并在功能交付上带来顺畅的开发者体验。”
>
> Kavindu Dodanduwa —— Java、Go 与 flagd 的维护者

> “当初我们正在为客户项目寻找可用的功能开关方案，之后我加入了这个项目。了解到 OpenFeature 让我们更快做出决定，因为我们可以在代码库中保留稳定的功能开关 API 的同时试用各种方案。与 CNCF 生态（例如 Kubernetes 或 OpenTelemetry）的集成，确实帮助把云原生功能开关落到实处。我非常期待继续参与 OpenFeature 的演进，让功能开关以良好的体验帮助项目和组织从功能开关中获得最大价值。”
>
> Lukas Reining，技术委员会成员兼 JS 维护者

> “我们从如此多样的贡献者那里获得了很好的回应与投入：Flagsmith、LaunchDarkly 这样的开关 provider，eBay、Spotify 这样的大型组织，Dynatrace 这样的更广泛生态参与者，还有爱好者、自己动手解决问题的人，所有人都在！”
>
> Ben Rometsch，治理委员会成员

> “与 OpenFeature 项目一起学习的这一年确实不同凡响。看着它蓬勃发展，成为许多组织生产环境中可信赖的工具，令人惊叹。项目对开放、平台无关的功能开关的坚持，与 DevCycle 的价值观和追求高度一致。我个人为 OpenFeature 社区所取得的成就、为达成 CNCF 孵化里程碑感到激动和自豪。我会致力于帮助它成长，把它确立为业界功能开关的默认标准。”
>
> Jonathan Norris，DevCycle 联合创始人兼 CTO

作为 CNCF 托管的项目，OpenFeature 隶属于一个与其技术利益一致的中立基金会，同时也隶属于更大的 Linux Foundation，后者提供治理、市场支持与社区推广。OpenFeature 加入了这些孵化阶段的技术项目：Backstage、Buildpacks、cert-manager、Chaos Mesh、CloudEvents、Container Network Interface（CNI）、Contour、Cortex、CubeFS、Dapr、Dragonfly、Emissary-Ingress、Falco、gRPC、in-toto、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Thanos 和 Volcano。关于各成熟度级别的要求，请参阅 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **升格的含义是「治理与生态被认可」，不是「功能冻结」**：OpenFeature 从 Sandbox 进入 Incubation，意味着它已被视为值得投入的中立基础设施，接下来的目标是 Graduation。
- **它解决的是代码层的锁定**：业务代码只调用 OpenFeature API，provider 负责翻译成 LaunchDarkly、Flagsmith、flagd 等具体实现，换供应商时不必改业务逻辑。
- **规范项目的成败取决于参考实现**：7 种语言 SDK + 12 家 provider + flagd 守护进程，构成了让采纳者「能马上跑起来」的最小闭环，这也是 TOC 认可它的重要依据。
- **下一步从 SDK 走向协议**：wire protocol 让远程求值不再依赖各厂商私有 HTTP 接口，标准开关定义格式则让开关本身可移植；这两件事做成，功能开关才真正具备跨平台可交换性。
- **落地建议**：现有代码里散落的 `if (config.isEnabled(...))` 是最容易的切入点——先在 SDK 层统一成一个 provider，后续换后端就是配置问题而非重构问题。
