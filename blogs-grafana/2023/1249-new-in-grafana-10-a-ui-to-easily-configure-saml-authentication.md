# Grafana 10 新特性：一个易于配置 SAML 认证的 UI

> 原文标题：New in Grafana 10: A UI to easily configure SAML authentication
> 原文链接：https://grafana.com/blog/new-in-grafana-10-a-ui-to-easily-configure-saml-authentication/
> 发布日期：2023-07-28

---


## 核心要点

- 随着 Grafana 10.0 的发布，我们引入了一个新的用户界面，简化了 Grafana 实例的 SAML 认证配置
- 1. 通过 UI 设置的配置 2. 来自环境变量的配置 3. 来自 Grafana 配置文件的配置
- 除了利用用户名与密码的内置用户认证之外，Grafana 还支持多种机制来认证用户，让你可以安全地把实例与外部身份提供方（IdP）集成
- 在 Grafana Cloud 中可用。 现在你可以在自己的 Grafana Cloud 实例内配置 SAML 设置，无需提交支持请求来开通它
- 你可以用 Grafana 配置文件，或者用新引入的用户界面来配置 Grafana 中的 SAML 认证

## 导读

除了利用用户名与密码的内置用户认证之外，Grafana 还支持[多种机制](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/?pg=blog&plcmt=body-txt#configure-authentication)来认证用户，让你可以安全地把实例与外部身份提供方（IdP）集成。（全文分 4 个小节展开。）

---

我们很高兴宣布，随着 [Grafana 10.0](https://grafana.com/grafana/download/10.0.0-preview?pg=blog&plcmt=body-txt) 的发布，我们引入了一个新的用户界面，简化了 Grafana 实例的 SAML 认证配置。这个新 UI 可用于 [Grafana Enterprise](https://grafana.com/docs/grafana/next/introduction/grafana-enterprise/?pg=blog&plcmt=body-txt)，以及 [Grafana Cloud 的 Free、Pro 与 Advanced](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 版本。

> 💡 **译注**：SAML 认证里最容易混淆的是「谁向谁断言身份」，把角色分清楚，后面的配置项就都能对号入座：
>
> | 角色 | 在 SAML 里的称呼 | 在 Grafana 场景里是谁 |
> |------|-----------------|----------------------|
> | 想登录的人 | Subject（主体） | Grafana 的用户 |
> | 证明「他是谁」的一方 | Identity Provider（IdP） | Okta、Azure AD、OneLogin 等 |
> | 接受证明的一方 | Service Provider（SP） | **你的 Grafana 实例** |
>
> 所以配置 SAML 本质上是在做两件事：**在 IdP 侧登记你的 Grafana（给它一个 Entity ID / ACS URL）**，以及**在 Grafana 侧登记 IdP（给它证书与 SSO URL）**。两边互为对方的信任锚点，任何一边写错都会表现为「跳转过去然后报错回来」。这也解释了为什么 UI 里的「测试」按钮很有价值——它能在不启用的情况下先验证这对信任锚点是否对得上。

## 配置 SAML 认证：配置文件 vs. UI

你可以用 Grafana 配置文件，或者用[新引入的用户界面](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/saml-ui/?pg=blog&plcmt=body-txt)来配置 Grafana 中的 SAML 认证。两种方式提供相同的配置项，你在两者之间的选择取决于偏好与具体场景。

如果你希望 Grafana 的所有配置都集中在一处，你可能会选择把所有 SAML 设置都保留在配置文件里。不过，Grafana 的 SAML UI 有几个优势：

- **在 Grafana Cloud 中可用。** 现在你可以在自己的 Grafana Cloud 实例内配置 SAML 设置，无需提交支持请求来开通它。
- **实时配置校验。** 使用 SAML UI 时，所有设置都会实时校验，立即反馈配置是否正确。这简化了设置流程，让你能更高效地验证配置。
- **无需重启 Grafana。** 与通过配置文件配置 SAML 不同，使用 UI 时修改后不需要重启 Grafana。
- **RBAC 授权。** 你可以利用基于角色的访问控制（RBAC）来授权特定用户访问 SAML UI，从而以最小必要权限限制对这项设置的访问。

## 探索 SAML 用户界面

要在 Grafana Enterprise 或 Grafana Cloud 中访问该 UI，请在 Grafana 实例的导航菜单中进入 **Administration** > **Authentication** > **Configure SAML** 区域。请注意，要访问该页面，用户必须拥有 `settings:read` 与 `settings:write` 权限，并具备 `settings:auth.saml:*` 范围。详细的前置设置说明请参考[文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/saml-ui/?pg=blog&plcmt=body-txt#before-you-begin)。

SAML 用户界面遵循分步流程来配置认证。每一步都会校验输入，如果有任何不正确，就会显示错误信息。在最后一步，你可以在启用配置之前测试它的正确性。

如有需要，你可以随时用 UI 禁用 SAML 配置。

配置的推进路径大致是这样：

```
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │  步骤 1      │   │  步骤 2      │   │  步骤 3      │   │  步骤 N      │
  │  填写 IdP    │──▶│  填写 SP      │──▶│  属性映射    │──▶│  测试并启用  │
  │  基本信息    │   │  回调信息    │   │  角色/组织   │   │              │
  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
         │ 实时校验         │ 实时校验         │ 实时校验         │
         ▼                  ▼                  ▼                  ▼
      错误则停留        错误则停留        错误则停留        ✓ 通过 → 启用
                                                          ✗ 失败 → 可随时禁用

  与传统配置文件方式的差别：
    · 每步当场报错，不需要「改完 → 重启 → 试登录 → 看日志」
    · 启用后可禁用，回滚不需要重新发版
```

## 配置优先级

我们不建议在多处设置 SAML 认证，例如一部分设置在配置文件里、另一部分在 UI 里。不过，Grafana 仍然允许在 UI 与配置文件中做部分配置。此外，Grafana 支持用环境变量覆盖配置文件中的配置。当配置存在于多处时，Grafana 加载配置会遵循特定的优先级顺序：

1. 通过 UI 设置的配置
2. 来自环境变量的配置
3. 来自 Grafana 配置文件的配置

例如，如果你在配置文件里指定了 SAML 配置，又用环境变量覆盖了某个属性，同时还在 UI 里设置了它，Grafana 会优先采用 UI 中设置的值。

当某个配置项从 UI 中被移除时，Grafana 会按优先级的逆序使用从其他来源继承的值（先环境变量，再配置文件）。

请确保一致性，避免在不同来源之间混用配置，以防止混淆并确保 Grafana 中 SAML 认证的期望行为。

> 💡 **译注**：这个「UI > 环境变量 > 配置文件」的顺序，对熟悉 12-factor 的人来说是**反直觉**的——通常约定是「越靠近运行时的来源优先级越高」，而环境变量一般被认为比配置文件更晚、更强。这里把 UI 放在最上层，理由是产品性的而非架构性的：UI 是在 Web 上单击产生的**最新意图**，如果它被一个几周前写在 Deployment 里的环境变量悄悄压住，用户会认为「UI 保存不生效」是个 bug。
>
> 真正需要注意的是它带来的运维风险：如果在 Kubernetes 里用环境变量注入 IdP 证书，又在 UI 里改过同一个字段，那么 **pod 重建后行为可能不一致**（UI 里的值存在 Grafana 数据库中，跟着实例走；环境变量跟着 Deployment 走）。文中反复强调「不要混用」，就是指这一类分裂来源。实践上建议：SAML 相关配置要么全走配置文件/环境变量，要么全走 UI，不要两边各写一半。

## 接下来

我们希望这个用于配置 SAML 认证的新用户界面能提升你使用 Grafana 的体验，并简化设置流程。

我们也在研究为 Grafana 引入更多界面，让认证与授权的设置对 Grafana 管理员而言成为顺畅、轻松的体验。如果你正在考虑设置其他认证集成，可以看看 Grafana 中[如何配置认证](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是开始使用指标、日志、追踪与仪表盘最简便的方式。我们最近为慷慨的永久免费额度添加了新特性，包括三个用户可访问所有 Enterprise 插件。此外还有适配各种场景的付费计划。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 随着 Grafana 10.0 的发布，我们引入了一个新的用户界面，简化了 Grafana 实例的 SAML 认证配置
- 1. 通过 UI 设置的配置 2. 来自环境变量的配置 3. 来自 Grafana 配置文件的配置
- 除了利用用户名与密码的内置用户认证之外，Grafana 还支持多种机制来认证用户，让你可以安全地把实例与外部身份提供方（IdP）集成

**行文脉络**

- 配置 SAML 认证：配置文件 vs. UI
- 探索 SAML 用户界面
- 配置优先级
- 接下来

*（本段由正文结构与核心要点自动整理。）*
