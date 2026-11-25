# KeycloakCon Japan 2026：穿越云原生身份与 AI 前沿

> 原文标题：KeycloakCon Japan 2026: Navigating cloud native identity and the AI frontier
> 原文链接：https://www.cncf.io/blog/2026/07/14/keycloakcon-japan-2026-navigating-cloud-native-identity-and-the-ai-frontier/
> 发布日期：2026-07-14

---

## 核心要点

- KeycloakCon Japan 2026 定于 7 月 28 日 09:00–12:30 在横滨 Pacifico Yokohama 3 层 313+314 会议室举办，半日单轨，作为 KubeCon + CloudNativeCon Japan 的附加选项（add-on）购买。
- 全天主轴是「AI Agent 的身份治理」：当 agent 代表人类用户调用下游 API、跨越信任边界时，传统授权边界失效，议题围绕 MCP、token exchange 与 ID-JAG（Identity Assertion JWT Authorization Grants）展开。
- 三条落地技术线：基于 SPIRE 的 JWT-SVID 与 DPoP 实现无密钥 MCP 工作负载身份；把 Keycloak 接成 Sigstore Fulcio 的 OIDC provider 把构建签名绑定到人；用 Istio ambient + waypoint + WASM 插件在平台层做服务间鉴权。
- 一个被忽略的运维定时炸弹：2010 年代后期部署的 Keycloak 内置 realm 签名证书带硬编码 10 年有效期，正在陆续到期；上游给出的解法是按 client 选择签名密钥，逐客户端迁移。
- 维护者 Alexander Schwartz 将演示 Keycloak 新能力：面向机器身份的 SPIFFE/SPIRE 与 Kubernetes token 支持、Passkeys、以及基于 SCIM 的跨域用户同步。

## 导读

这是一篇大会前瞻，回答的是「一个做平台、做供应链安全、或者正在被 AI Agent 授权问题折磨的工程师，为什么要多买一张半天的门票」。KeycloakCon Japan 2026 把议程压缩成三个主题：AI 时代的身份（MCP 治理与 confused deputy）、云原生基础设施加固（构建管线与服务网格）、以及生产运维与项目演进。文章逐场列出了演讲者、公司和他们要解决的问题，信息密度接近议程表而不是观点文章。读完你能判断哪些场次与自己手上的问题对得上，也能提前知道那个「十年证书到期」的坑可能就在自己的集群里。

---

倒计时已经开始。再过几周，云原生生态就会在横滨聚集，参加 **KubeCon + CloudNativeCon Japan 2026**。**KeycloakCon Japan** 将在 **7 月 28 日（周二）09:00 – 12:30** 举行，把维护者、企业架构师和核心贡献者聚到一起，用半天时间走单轨深度内容。

如果你正在构建现代云平台基础设施、正在加固软件供应链，或者正被自主 AI Agent 的治理问题按在地上摩擦，下面就是为什么你应该把 KeycloakCon 加到自己的 KubeCon + CloudNativeCon 通行证里。

## AI 时代的身份：解决「confused deputy」与 MCP 治理

KeycloakCon Japan 2026 最突出的主题，是向自主 AI Agent 与 Model Context Protocol（MCP）的爆发式转向。当一个 AI Agent 代表人类用户行动、调用下游 API、并跨越信任边界时，传统授权边界会整体失效。KeycloakCon 把上午很大一部分时间用来基于 Keycloak 中已经包含的开放身份标准解决这个挑战。

- **架构蓝图：** Yuxiang Lin（Midships Global）会越过市场宣传，从企业角度论证「专用 AI 身份厂商」其实是一项不必要的依赖。核心原语——OAuth 2.0 token delegation、token exchange、细粒度 scope 强制、审计轨迹——在 Keycloak 里已经是生产可用状态。
- **身份链与 ID-JAG：** Yutaka Obuchi（Hitachi, Ltd.）和 Tatsuya Yano（LY Corporation）处理 Identity Assertion JWT Authorization Grants（ID-JAG）的技术实现。Yutaka 演示如何扩展 Keycloak 的 Token Exchange Provider，把授权从碎片化的 MCP server 中外置出来；Tatsuya 从支撑 LINE 与 Yahoo! JAPAN 的基础设施带来大规模真实场景，展示如何把 Keycloak 与 CNCF 的 Athenz 统一起来，防住那个著名的「confused deputy」漏洞。
- **Kubernetes 上的零信任、无密钥 AI Agent：** Mustafa Dayıoğlu（TUBITAK）深入讲解一些最新的 Keycloak 特性。他展示一种无密钥的 MCP 工作负载身份模式：用 SPIRE 提供运行时身份（JWT-SVIDs），用 DPoP 阻断 token 重放——结果是零静态凭据文件，零人工创建的 Keycloak client。
- **更大的图景：** Takashi Norimatsu（Hitachi, Ltd.）的主题演讲说明，活跃的开源贡献是让企业级 AI 安全地运行在关键社会与企业基础设施中的基础。

下图把这条委派链拆开看：每一跳的 token 都必须携带可验证的原始身份断言，下游才能判断这次代调是否仍在授权意图之内。

{{< figure src="/images/posts/cncf/1536-keycloakcon-japan-2026-navigating-cloud-native-identity-and-the-ai-frontier/01-delegation-chain.svg"
    caption="AI Agent 的委派链：用户授权被一次次交换着传递到 MCP server 与下游 API，ID-JAG 与 DPoP 分别在「断言原始意图」和「阻断 token 重放」两个位置发挥作用。" >}}

> 💡 **译注**：所谓 confused deputy（混淆代理人）指一个拥有更高权限的组件，被权限较低的一方诱导着去执行越权操作。放到 AI Agent 场景里：Keycloak 签发的 token 是给「用户 A」的，但代理用户 A 的 agent 可能被提示注入操纵，转而用这个 token 去读用户 B 的数据；authorization server 只看到「合法的 token、合法的 client」，无法判断这次调用是否真的还在原授权意图之内。解法不是给 agent 更细的权限，而是让每一次 token 交换都携带可验证的原始身份断言（这就是 ID-JAG 要解决的问题），使下游能自己判定「这次委派链是否成立」。

## 加固云原生基础设施：从构建管线到服务网格

身份远不止用户登录界面。现代云原生平台工程要求我们在自动化管线内部、以及在生命周期极短的微服务之间，无缝地验证身份。

- **把人类身份绑定到代码签名：** 大多数组织把制品签名（Sigstore）和用户管理（Keycloak）当作两个互不相干的孤岛。Oshi Gupta（Infracloud Technologies）和 Sagar Utekar（Crowdstrike）演示如何把 Keycloak 作为 OIDC provider 直接接进 Sigstore 的无密钥签名流程，保证每一个构建签名都在密码学上绑定回你信任域里一个经过验证的身份。他们会讲到具体的 Fulcio 配置，以及长时间自动化构建中 token 过期该怎么处理。
- **平台级服务鉴权：** Halil Özkan（Keymate）用一场高度技术化的闪电演讲，讲如何把 Keycloak Authorization Services 当作集中的平台控制面。他使用 Istio ambient 模式、waypoint proxy 和一个 WebAssembly（WASM）强制扩展，展示如何在不改应用代码的前提下评估服务到服务的 HTTP 请求，并附带真实的延迟与可靠性权衡分析。

## 生产运维的生存法则与项目演进

在规模化场景下运营身份平台，意味着要管理长期生命周期、避免破坏性变更，并跟上项目路线图。

- **滴答作响的证书定时炸弹：** 2010 年代后期引入 Keycloak 的组织正在撞上一个重要节点：内置 realm 签名证书那个硬编码的 10 年有效期。Hiroyuki Wada（Nomura Research Institute, Ltd.）剖析了为什么在 OIDC/SAML 混合的企业环境里做全局 realm 密钥轮换是极高的运维风险。他介绍了一个关键的上游方案：按 client 选择签名密钥（per-client signing key selection），从而可以零风险地逐个客户端迁移。
- **新特性与下一步：** Keycloak 维护者 Alexander Schwartz（IBM）用一场节奏很快的闪电演讲加 demo，介绍 Keycloak 已经落地的最新云原生特性。包括项目如何扩展对机器身份的支持（通过 SPIFFE/SPIRE 与 Kubernetes token）、通过 Passkeys 实现强人类认证、以及用 SCIM 做自动化的跨域用户同步。

## 社交、社区与晚间招待会

KeycloakCon 本质上是一个社区驱动的场域。技术议程之外，你可以在专门的茶歇时间直接接触核心维护者和同级别的架构师。

- **庆祝环节：** 在上午高强度的身份深度内容、以及一整天 KubeCon 同址活动之后，到官方 **Evening Reception（由 Octopus Deploy 赞助，17:00 – 18:15）** 放松一下，喝点东西、吃点小食、随便聊聊。
- **整周开放：** 别忘了在下午的项目时段去 **3 层的 Keycloak Kiosk**，拿贴纸、参与我们的特性路线图调研，并和生态贡献者同步。

## 报名信息

KeycloakCon Japan 是 KubeCon + CloudNativeCon Japan 2026 的附加选项。对已经在赶往横滨的本地与外地平台工程师来说，这是把安全议题覆盖度拉满的最佳机会。

- **日期：** 2026 年 7 月 28 日（周二）
- **时间：** 09:00 – 12:30（之后 17:00 有联合晚间招待会）
- **地点：** Pacifico Yokohama，3 层，313+314 会议室

**锁定你的座位：** 场地容量有限。登录你的 Linux Foundation KubeCon + CloudNativeCon 注册面板，把 KeycloakCon 加进通行证。

---

## 总结

- **这是一场「议程预告」，不是技术长文**：价值在于按图索骥——如果你的问题在 MCP 授权、构建签名绑定或 realm 证书轮换上，对应场次可以直接锁定。
- **AI Agent 身份的主线是「委派链可验证」**：OAuth 2.0 token delegation、token exchange、ID-JAG 三者组合，目标是让下游服务自己判断这次代调是否仍在原始授权意图内，而不是依赖一个中心化的「信任我就行」。
- **无密钥是终态**：SPIRE 提供运行时身份（JWT-SVID），DPoP 阻断重放，Keycloak 只作为信任锚；结果是集群里不再有静态凭据文件，也没有人手创建的 client。
- **平台层鉴权可以不动应用代码**：Istio ambient + waypoint + WASM 扩展的组合，把授权决策挪到 sidecar 之外，但要为延迟与可靠性付出代价，演讲会给出权衡数据。
- **最该马上自查的一条**：如果你的 Keycloak 是 2016–2019 年间部署的，内置 realm 签名证书很可能带着 10 年硬编码有效期，到期前没有 per-client 迁移路径就只能全域名一次性轮换。
