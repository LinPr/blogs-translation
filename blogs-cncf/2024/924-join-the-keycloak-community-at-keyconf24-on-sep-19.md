# 9 月 19 日，与 Keycloak 社区相聚 KeyConf24

> 原文标题：Join the Keycloak community at KeyConf24 on Sep 19
> 原文链接：https://www.cncf.io/blog/2024/09/10/join-the-keycloak-community-at-keyconf24-on-sep-19/
> 发布日期：2024-09-10
> 原文作者：Alexander Schwartz

---

## 核心要点

- KeyConf24 是 2024 年的 Keycloak Identity Summit，**9 月 19 日**在维也纳举办，现场票已售罄，全程**首次提供直播**。
- 活动由 Keycloak OAuth2 Special Interest Group 组织，这个小组此前把 OpenID FAPI 标准做进了 Keycloak（CNCF 孵化项目）。
- 议程四类主题：European Digital Identity Wallet、Verifiable Credentials、真实场景集成（如银行业）、以及 Keycloak 新版本即将推出的功能。
- 新版本已经提供的 **organizations** 与 **user profile** 功能会在会上讲解，下一批特性也在议程之内。
- 直播注册入口只有一个：<https://keyconf.dev/>。

## 导读

这是一篇会前预告，回答的是「KeyConf24 是什么、讲什么、去不了现场怎么办」三个问题。作者 Alexander Schwartz 是 Keycloak maintainer，他把活动的定位讲得很清楚：不是厂商发布会，而是由 Keycloak OAuth2 SIG 组织的社区聚会，议题围绕身份管理标准的落地——欧洲数字身份钱包、可验证凭证、银行等真实场景的集成。现场票已经没了，但今年首次全程直播，远程参会的成本几乎为零。如果你在跑 Keycloak 或者正在评估身份方案，这篇给出的议程清单可以直接用来判断值不值得花一天。

---

[KeyConf24](https://keyconf.dev/) 是我们 2024 年的 Keycloak Identity Summit，将在 9 月 19 日举办，已经近在眼前！今年的活动承诺比往年更大、更好，议程里塞满了相关且前沿的主题。

这场活动由 Keycloak OAuth2 Special Interest Group 组织，该小组曾参与把 OpenID FAPI 标准构建进 [Keycloak](https://www.keycloak.org/)（CNCF 孵化项目）。还有更多与标准相关的工作正在进行中，这是一次与贡献者交流、成为这些出色贡献一部分的绝佳机会。

今年我们将在维也纳相聚，并且整场活动**首次全程直播**。我们想邀请 Keycloak 社区加入我们，远程参与讨论——因为需求旺盛而现场空间有限，线下门票已经售罄。

> 💡 **译注**：为什么这里要特意强调「标准」？Keycloak 在身份领域的位置有点特殊：它不只是一个开源的 SSO/IdP 实现，还是 OpenID FAPI（Financial-grade API）这类**金融级安全规范**的落地载体。FAPI 把 OAuth 2.0 / OIDC 在一堆高风险场景（开放银行、支付发起）里必须满足的加固要求——强客户端认证、请求对象签名、严格的令牌绑定——规定成可校验的条文。对银行这类用户来说，选型时看的不是「支不支持 OIDC」，而是「支持到哪一档安全配置」。所以议程里「欧洲数字身份钱包」「可验证凭证」「银行业集成」这三类题目其实是一条线：标准怎么写，Keycloak 怎么把它变成可运行的配置。

## 关于身份管理未来的精彩演讲

我们的议程委员会选出了很棒的演讲，议程现已上线：<https://keyconf.dev/>

你可以期待这些主题：

- **European Digital Identity Wallet：** 深入剖析欧盟这项雄心勃勃的倡议，以及它对身份管理的影响。
- **Verifiable Credentials：** 探索去中心化身份验证的激动人心的潜力，以及 Keycloak 在其中的角色。
- **真实世界的 Keycloak 集成：** 技术专场，讲 Keycloak 的能力，以及如何在银行等真实场景中发挥它们。
- **Keycloak 的新功能与即将推出的功能：** 了解 Keycloak 最新版本中已经可用的 organizations 与 user profile 功能，以及接下来要发布的特性。

## 记下日期，来直播间和我们相聚！

你可以在 <https://keyconf.dev/> 注册直播。

我们很兴奋，也期待在 9 月 19 日的活动上见到你。让我们一起继续塑造身份的未来！

---

## 总结

- **时间与形式**：2024 年 9 月 19 日，维也纳，现场票已满，今年首次全程直播，远程零门槛。
- **组织者即技术主线**：Keycloak OAuth2 SIG 既维护项目，也推动 FAPI 等标准落地，所以议程天然偏向「标准 → 实现」。
- **四个方向的取舍**：数字身份钱包与可验证凭证看的是趋势，银行业集成看的是现在能怎么用，新特性专场看的是版本路线图。
- **最实用的两个点**：organizations 与 user profile 是已经发布的功能，不需要等；而「即将推出的功能」适合用来判断升级节奏。
- **参会建议**：去不了现场不必可惜，直播注册和议程都在同一个站点，先看议程再决定投入多少时间。
- 一句话：这是一场给身份基础设施从业者的社区会，重点在标准和真实场景，不在产品推销。
