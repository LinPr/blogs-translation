# Keycloak 26.4：自托管的人与机器身份

> 原文标题：Self-hosted human and machine identities in Keycloak 26.4
> 原文链接：https://www.cncf.io/blog/2025/11/07/self-hosted-human-and-machine-identities-in-keycloak-26-4/
> 发布日期：2025-11-07

---

## 核心要点

- **Keycloak 26.4 的两条主线是人身份与机器身份**：前者补齐 Passkeys 免密登录，后者让工作负载能用 Kubernetes service account token 或 SPIFFE 直接向 Keycloak 认证。
- **Passkeys 获得完整支持**，可配置即用；无法采用 Passkeys 的环境仍保留 OTP 与恢复码。
- 实现 **FAPI 2.0** 标准，并支持 **DPoP**（Demonstrating Proof-of-Possession），用于更安全地处理公共 OpenID Connect 客户端里的 token。
- 多可用区 / 多数据中心部署在 26.4 中被简化：新增**脑裂检测（split-brain detection）**、Operator 完整支持、跨数据中心延迟优化。
- 机器身份是**预览特性**：需启用 `client-auth-federated:v1`、`spiffe:v1`、`kubernetes-service-accounts:v1` 三个 feature flag，可省掉一对需要分发与轮换的客户端凭据。
- 项目已超过 **3 万 GitHub star、1,350 名贡献者**；路线图包含更好的 MCP 支持（服务 AI agent）、改进 token exchange、以及用工作流自动化管理任务。

## 导读

这篇文章是 Keycloak 26.4 的发布概览，但落点很明确：自托管场景下「人怎么登录」和「机器怎么证明自己是谁」。文章给出的四个变化彼此独立但有共同方向——减少需要运维手工维护的秘密（密码、客户端密钥）与减少单点故障（单可用区）。对平台团队来说，最有实操价值的是最后一节的三步配置流程：它把「用 K8s service account token 认证」这件听起来很玄的事压缩成三个开关加一次 client 配置。文中的版本号与 feature flag 名称是唯一可靠的实现依据，不要靠推测。

---

Keycloak 是云原生生态里领先的开源身份与访问管理（Identity and Access Management）方案，也是访问应用及其数据的关键组件。

随着 Keycloak 26.4 发布，我们为人身份和机器身份都加了新能力。新特性聚焦于安全增强、更深度的集成，以及更好的服务端管理。下面是发布亮点，也可以直接深入 Keycloak 26.4 的发布公告。

Keycloak 最近刚越过 [3 万 GitHub star 与 1,350 名贡献者](https://www.keycloak.org/2025/10/30k-stars-celebration)。如果你要去亚特兰大的 KubeCon + CloudNativeCon 北美站，[过来打个招呼](https://www.keycloak.org/2025/10/keycloak25-na-announce)——我们很想听听你怎么用 Keycloak！

## 26.4 的新东西

### 用 Passkeys 实现免密用户认证

Keycloak 现在完整支持 Passkeys。随着安全、免密认证成为新标准，我们把 passkeys 的配置做得很简单。对无法采用 passkeys 的环境，Keycloak 继续支持 OTP 和恢复码。你可以在 Keycloak 博客上找到[一份 passkey 实操演示](https://www.keycloak.org/2025/09/passkeys-support-26-4)。

### 用 FAPI 2 与 DPoP 收紧 OpenID Connect 安全

Keycloak 26.4 实现了 Financial-grade API（FAPI）2.0 标准，落实严格的安全最佳实践。其中包括对 Demonstrating Proof-of-Possession（DPoP）的支持，[这是公共 OpenID Connect 客户端处理 token 的更安全方式](https://www.keycloak.org/2025/10/dpop-support-26-4)。

> 💡 **译注**：为什么公共客户端特别需要 DPoP？浏览器、移动端这类 public client 拿不到安全的客户端密钥，一旦它持有的 access token 或 refresh token 被窃取（XSS、日志泄露、设备被控），攻击者可以在**任何地方**直接使用这串 bearer token——服务端无法区分是谁在用它。DPoP 让客户端为每次请求生成一次性的签名证明，把 token 用密码学方式「绑」到持有私钥的那台设备上：token 泄露了，但没有那把私钥也签不出可用的证明。这正是 FAPI 2.0 想解决的「token 被转发滥用」问题。

### 跨多个可用区的部署被简化

26.4 简化了跨多个可用区或数据中心的部署：

- 脑裂检测（split-brain detection）
- Keycloak Operator 的完整支持
- Keycloak 节点分布在不同数据中心时的延迟优化

Keycloak 文档里有完整的[分步指南](https://www.keycloak.org/high-availability/single-cluster/introduction)，我们还发了一篇[如何扩展的博客](https://www.keycloak.org/2025/10/keycloak-benchmark)，讲到每秒 2,000 次登录与每秒 10,000 次 token 刷新。

下图是这一版里两类身份的认证路径：

{{< figure src="/images/posts/cncf/1350-self-hosted-human-and-machine-identities-in-keycloak-26-4/01-identity-paths.svg"
    caption="人身份走 Passkeys 或 OTP；机器身份不再需要一对需要分发轮换的客户端密钥，而是复用平台已经存在的凭据——K8s 自动注入的 service account token 或 SPIFFE 的 SVID。" >}}

### 用 Kubernetes service account token 或 SPIFFE 认证应用

当应用围绕 OpenID Connect 与 Keycloak 交互时，每个机密的（confidential）服务端应用都需要凭据。这通常伴随着定期分发和轮换凭据的麻烦。

在 26.4 里，你可以使用 Kubernetes service account token——在 Kubernetes 上运行时它会自动分发到每个 Pod。这就省掉了额外一对凭据的分发与轮换。对于 Kubernetes 之内和之外的用例，你也可以使用 SPIFFE。

要试用这个预览特性：

1. 启用 `client-auth-federated:v1`、`spiffe:v1` 和 `kubernetes-service-accounts:v1` 这三个 feature。
2. 在 Keycloak 里注册一个 Kubernetes 或 SPIFFE 身份提供方。
3. 对在 Keycloak 里注册的 client，在 **Credentials** 标签页把 **Client Authenticator** 配置为 **Signed JWT – Federated**，引用上一步创建的身份提供方，以及 JWT 里预期的 subject。

## 往后看

Keycloak 的路线图包括：

- 改进 MCP 支持，更好地服务 AI agent
- 改进 token exchange
- [用工作流自动化管理任务](https://www.keycloak.org/2025/10/workflows-experimental-26-4)，由认证事件触发

你可以在 [keycloak.org](http://keycloak.org) 跟踪我们的进展并参与进来。我们的 nightly build 让你可以提前用到 Keycloak 的最新特性。

## 总结

- **两条主线对应两类身份**：人身份（Passkeys 免密）与机器身份（service account token / SPIFFE），两者共同目标是减少长期存在的静态秘密。
- **Passkeys 已可放心启用**：完整支持且配置简单，同时保留 OTP 与恢复码作为过渡路径，不必一刀切。
- **FAPI 2.0 + DPoP 是给公共客户端的补丁**：public client 保护不了自己的密钥，把 token 绑到持有私钥的设备上是目前最直接的缓解手段。
- **多 AZ 部署的门槛降低了**：脑裂检测是跨数据中心跑 Keycloak 的前提条件，Operator 支持则决定了它能否进入 GitOps 流水线。
- **机器身份仍是预览特性**：要用得先开三个 feature flag，并接受配置接口可能变动；收益是彻底去掉「客户端凭据分发与轮换」这件运维苦差。
- **注意区分**：Passkeys、FAPI 2.0、多 AZ 是 26.4 的正式能力，而 service account token / SPIFFE 认证标注为 preview，生产采用前需要自行评估回退方案。
