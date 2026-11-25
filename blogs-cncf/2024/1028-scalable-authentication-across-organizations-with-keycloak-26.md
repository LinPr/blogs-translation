# 用 Keycloak 26 实现跨组织的可扩展认证

> 原文标题：Scalable authentication across organizations with Keycloak 26
> 原文链接：https://www.cncf.io/blog/2024/11/13/scalable-authentication-across-organizations-with-keycloak-26/
> 发布日期：2024-11-13
> 原文作者：Alexander Schwartz（Keycloak Maintainer）

---

## 核心要点

- Keycloak 26 于 2024 年 10 月发布，项目保持**每年四个功能版本**的节奏，下一个功能版本排在 2025 年 1 月。
- TLS 服务器证书支持**热加载**，不再需要滚动重启；登录用户信息改为持久化到数据库，可支撑**数百万**长期存活会话并降低内存占用。
- 新增 **organizations（组织）**实体，把邮箱域名与 IdP、用户关联起来，B2B / B2B2C / CIAM 多租户场景接入一个新组织只需**数分钟**，且与该组织的用户数量无关。
- 支持在**同一区域内由多个可用区**共同承载流量，并配套提供切换（switch-over）与回切（failback）的蓝图和运维指南。
- **OpenTelemetry 追踪**作为预览特性内置进 Keycloak，用来定位缓慢请求与失败请求的根因。
- 所有可能破坏兼容性的变更改为 **opt-in**，管理员可以先快速升级拿到安全修复，之后再启用新特性或迁移配置。

## 导读

这是一篇 Keycloak 26 的发布说明，回答两个问题：这一版让运维变简单在哪里，以及它怎么把认证从「自己组织的用户」扩展到「别的组织的员工」。运维侧的重点是减少停机——证书热加载、会话落库、多可用区承载、内置 OTel 追踪；业务侧的重点是新的 organizations 实体，它把身份代理（Identity Brokerage）那套繁琐配置收敛成「域名 → 组织 → IdP」的映射关系。读者读完可以判断这次升级是否值得排期，以及 B2B / B2B2C 场景下该用哪条路径接客户。

---

[Keycloak](https://www.keycloak.org/) 为你的环境带来可扩展、可定制的认证能力！团队非常高兴地宣布 Keycloak 26 发布——它再次为不断壮大的社区改进了认证功能，同时简化了管理员定制、运行与升级 Keycloak 部署的工作。Keycloak 依然是自托管安全栈的基石，并通过支持开放标准与其他组件良好集成。

来 KubeCon 北美站与我们一起庆祝这次发布！11 月 13–15 日期间，可以在 Project pavilion（下午开放）与 Keycloak 团队成员聊任何与 Keycloak 相关的话题。对高可用架构感兴趣的读者，可以来看 Ryan Emerson 与 Kamesh Akella 的演讲 [Running a Highly Available Identity and Access Management with Keycloak](https://kccncna2024.sched.com/event/1hoyn/running-a-highly-available-identity-and-access-management-with-keycloak-ryan-emerson-kameswararao-akella-red-hat?iframe=no)，时间是周五 16:55（MST）。

Keycloak 每年发布四个功能版本。下面看看今年 10 月发布的最新版本 26 带来了哪些新东西。

### 简化 Keycloak 的运行与升级

Keycloak 是安全产品，保持版本更新、并且让运维足够简单，是必须做到的事。这个版本把停机时间压到最低、降低了内存占用，并改进了排查问题所需的工具。

本次发布新增了以下特性：

- **TLS 服务器证书的热加载**：不再需要滚动重启，可用时长随之提升。
- **把已登录用户的信息持久化到数据库**：这使数百万长期存活的会话在 Keycloak 重启和升级后依然有效，同时降低了内存占用。
- **管理员用户的标准引导（bootstrapping）流程**：即使此前的管理员凭据已经丢失，也能以安全可靠的方式重新拿回对 Keycloak 实例的访问权。
- **更进阶的高可用能力**：现在支持在同一个区域内由多个可用区共同承载流量，从而提升部署的可用性；同时提供了详尽的蓝图与运维指南，覆盖切换（switch-over）与回切（failback）。
- **OpenTelemetry 追踪**：作为预览特性内置进 Keycloak，帮助你找到缓慢请求与失败请求的根因。这对事故排查和生产环境调优非常有价值。

这个版本也是一系列次版本发布中的第一个：所有可能造成破坏的变更都会以 opt-in（显式开启）的方式发布。这样管理员就能无缝快速升级，跟上安全修复的节奏，而把启用新特性或迁移配置留到以后再做。

> 💡 **译注**：把破坏性变更做成 opt-in，是安全类基础组件的常见取舍。认证服务一旦停摆，等于全站登录不可用，因此它的升级窗口比普通业务服务窄得多；若每次升级都强制一起做完配置迁移，管理员就会本能地推迟升级，最后反而长期跑在有已知漏洞的版本上。把「拿安全修复」和「接受新行为」拆成两个独立决策，等于承认这两件事的紧迫性并不相同——先止血，再改架构。

### 管理跨组织的认证

当你托管一个应用时，往往希望它能覆盖组织之外的用户。如果你想把应用以软件即服务（SaaS）的形式提供给其他公司或组织的员工，这一点就更重要了。

好消息是，这些外部员工早就拥有自己组织发放、每天都在使用的凭据。那么，当他们想使用你的应用时，如何用这些凭据完成认证？多年来 Keycloak 一直提供身份代理（Identity Brokerage），你可以借助 SAML 或 OpenID Connect 服务来认证这些用户。

在 Keycloak 26 中，我们简化了这套配置，并确保它比以前扩展性更好。通过把 organizations 引入为独立实体，你现在可以把邮箱域名与身份提供方（IdP）以及该组织下的用户关联起来。管理员可以创建、禁用、删除组织并邀请用户。用户用自己的邮箱地址登录，用所属公司的 IdP 完成认证，然后被转发到想访问的应用。应用能够知道用户属于哪些组织，并据此调整开放哪些数据。

下图示意这条登录链路：

{{< figure src="/images/posts/cncf/1028-scalable-authentication-across-organizations-with-keycloak-26/01-org-login-flow.svg"
    caption="organizations 把「邮箱域名 → 组织 → 企业 IdP」固化成一条映射，Keycloak 作为中间方完成联邦认证，并把用户归属的组织信息带进令牌交给应用。" >}}

这让 Keycloak 上的 B2B（business-to-business）与 B2B2C（business-to-business-to-customer）场景大大简化，也让客户身份与访问管理（CIAM）和多租户成为可能。接入一个新组织只需几分钟，与该组织的用户数量无关。

### 更新后的 Passkeys 认证能力

Keycloak 同时提供基于密码和无密码的认证方式。除了经典的「用户名 + 密码」，它还支持用基于时间的一次性令牌做第二因子认证。无密码认证方面，它支持 Kerberos、X.509 证书（例如智能卡）以及 WebAuthn。

在 Keycloak 26 中，我们再次更新了 Keycloak 的 **Passkeys** 能力。Passkeys 是基于 WebAuthn 技术的现代无密码认证标准。Keycloak 持续跟进这个仍在演进的标准，并以预览特性的形式提供。最近新增的是条件流程（conditional flow）：浏览器会主动提示用户选择正确的凭据来完成认证，从而改善用户体验。

### 演进的 OpenID Connect 能力

OpenID Connect 虽然已是标准，但它仍在持续演进，以覆盖从电商到银行等不同行业越来越多的需求。

本次 Keycloak 发布在以下方面做了改进：

- **椭圆曲线密码学**：为了在后量子密码学的「末日」中活下来，这个版本给令牌加上了 Elliptic Curve Diffie-Hellman Ephemeral Static（ECDH-ES）头部。
- **Demonstrating Proof-of-Possession（DPoP）**：让客户端可以出示无法被伪造、也无法在当前客户端的会话之外被重放的令牌。相比标准的 bearer token，这是显著的改进。现在它已在所有 grant type 以及 user info 端点上得到支持，并继续以预览特性提供。

非常感谢所有为此做出贡献的人，尤其是 [Keycloak OAuth Special Interest Group](https://github.com/keycloak/kc-sig-fapi) 的成员！可以加入他们在 [CNCF slack](https://slack.cncf.io/) 上的频道 [#keycloak-oauth-sig](https://cloud-native.slack.com/channels/keycloak-oauth-sig)，了解最新进展并参与贡献。

### 展望后续版本

下一个功能版本计划于 2025 年 1 月发布，相关工作已经在推进。诸如为云与非云环境简化节点发现（node discovery）这类增强，已经可以在 nightly 版本中试用。欢迎在开发环境中尝鲜，并通过邮件列表反馈意见！2025 年的路线图也在制定中，我们希望很快公布。

---

## 总结

- **这一版的主线是「好运维」**：证书热加载、会话落库、多可用区承载、内置 OTel 追踪，四项都在削同一件事——升级与故障排查时的停机成本。
- **organizations 是对身份代理的封装，不是替代**：底层仍然是 SAML / OIDC 联邦，新增的是把域名、组织、用户三者绑成一条声明式映射，配置量从「每个客户一套手工流程」降到「建一个组织」。
- **opt-in 破坏性变更值得关注**：它把「跟上安全补丁」的门槛降到最低，但也意味着新行为默认关闭，团队需要主动规划何时开启，否则会一直跑在兼容层的旧语义上。
- **Passkeys 与 DPoP 仍是预览特性**：适合在开发环境评估，不要直接压在生产的关键登录路径上。
- **ECDH-ES 是面向未来的准备**：现在没有实际的量子威胁，但令牌格式一旦被下游系统依赖，改起来成本很高，所以提前加头部是低成本动作。
