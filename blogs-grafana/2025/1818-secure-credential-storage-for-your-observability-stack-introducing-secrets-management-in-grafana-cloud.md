# 为你的可观测性 stack 安全存储凭证：Grafana Cloud 推出 secrets management

> 原文标题：Secure credential storage for your observability stack: Introducing secrets management in Grafana Cloud
> 原文链接：https://grafana.com/blog/secure-credential-storage-for-your-observability-stack-introducing-secrets-management-in-grafana-cloud/
> 发布日期：2025-08-20

---


## 核心要点

- Grafana Cloud k6 集成：在 k6 脚本中直接引用 secret，而不把凭证写进代码
- 集中式凭证存储，配备企业级加密
- 基于引用的 secret 访问方式
- 完整的 secret 使用审计轨迹
- 凭证在 check 里可见

## 导读

你的基础设施增长得越多，就越可能碰到一个熟悉的难题：那些支撑可观测性 stack 的 API key、密码与 token 到底该安全地存在哪里。（全文分 4 个小节展开。）

---

不幸的是，面对这个难题，一种常见的应对是把凭证散落到各处配置里，让 secret 的安全性与管理日益复杂。现代可观测性设置又让这个问题雪上加霜——分布式服务、API 集成、协作团队，全都需要安全地访问敏感信息。

这就是我们在 Grafana Cloud 推出 secrets management 的原因。它目前处于公开预览阶段，被设计成在 Grafana 中保护你所有凭证的基础。用 secrets management，我们不只是又加了一个功能；我们在解决每个成长中团队都会遇到的凭证管理问题，交付这些关键好处：

- 集中式凭证存储，配备企业级加密
- 基于引用的 secret 访问方式
- 细粒度访问控制
- 完整的 secret 使用审计轨迹

本文中，我们将展示如何从 Grafana Cloud Synthetic Monitoring 开始推进这项能力，以及你今天就能如何用上它。我们还会带你看看幕后，展示我们是如何开发这个新功能的。

## secrets management 实战：Synthetic Monitoring 公开预览

Grafana Cloud 中第一个接入我们新 secret manager 的产品是 [Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)。这是一个被高度期待的功能，能为用户带来明确而即时的价值，所以我们来看看它如何改变你在 Synthetic Monitoring 里能做的事。

### 老办法：把凭证写进代码

如果你在运行 Synthetic Monitoring 检查，很可能遇到过这种情形：

```javascript
const bearerToken = 'abc123-hardcoded-token-visible-to-everyone'; 
const response = http.get('https://api.example.com/data', { 
  headers: { 'Authorization': `Bearer ${bearerToken}` } 
});
```

这种做法有几个问题：

- 凭证在 check 里可见。
- 团队协作时需要分享敏感值。
- 没有凭证使用的审计轨迹。

### 新办法：secret 引用

```javascript
const bearerToken = await secrets.get('my-token'); 
const response = http.get('https://api.example.com/data', { 
  headers: { 'Authorization': `Bearer ${bearerToken}` } 
});
```

有了 Grafana Cloud 的 secrets management，用户可以把值存在自己的 stack 里，之后任何人都可以配置一个 check，按名字引用这些值（比如在 API 请求头里）。这个设计灵感来自 [GitHub](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets) 在 CI action 中处理 secret 的方式。

这种做法有几个好处：

- 敏感值被安全地单独存储。
- 多个 check 可以引用同一个 secret。
- 你可以轻松轮换凭证，而不用逐个改 check。
- 有完整的审计轨迹，记录哪个服务在何时访问了什么。

### 今天就试试

如前所述，secrets management 现已面向所有 Grafana Cloud 客户公开预览。开始使用的方法如下：

1. 进入功能：登录你的 Grafana Cloud 实例，导航到 **Testing & synthetics > Synthetics > Config**
2. 创建你的第一个 secret：从你目前在 Synthetic Monitoring 中使用的某个 API key 或凭证开始
3. 在 check 中加入新的 secrets 模块：`import secrets from 'k6/secrets';`
4. 更新你的 check：用 `secrets.get('my-secret')` 语法替换硬编码的值

你可以在下图中看到这个流程在 UI 里的样子。更多细节请查看我们的[文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/manage-secrets/?pg=secure-credential-storage-for-your-observability-stack-introducing-secrets-management-in-grafana-cloud&plcmt=in-text)。

![用户创建一个 secret](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x869%2Fd0a6feeaf9%2Fsecrets-management-config.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

![用户在 scripted check 中引用该 secret](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1641%2Fe5c813de5c%2Fhealth-check-editing.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

## 我们如何安全地构建它：技术底座

为 Grafana Cloud 构建 secrets manager 要求从根上重新思考安全性。下面是我们如何设计它来保护你最敏感的数据。

### 加密流程

我们用[信封加密（envelope encryption）](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-database-encryption/?pg=secure-credential-storage-for-your-observability-stack-introducing-secrets-management-in-grafana-cloud&plcmt=in-text#envelope-encryption)加密 secret，使其在静态存储时受保护。信封加密用随机生成的数据密钥（data key）以 AES-GCM 密码加密 secret，然后用根密钥（root key）加密这些数据密钥，再一并存储。

这样做混淆了数据、把解密密钥分散到多处，让攻击更难成功。Grafana Cloud 支持用 AWS、Google Cloud 与 Microsoft Azure 的 Key Management Service（KMS）实现信封加密，也支持 Hashicorp Vault 或自管密钥。

![信封加密的简单示意](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1503x828%2Fe131c9d88b%2Fsecrets-management-diagram.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

### 我们的安全原则

加密只是起点。我们围绕一组核心安全原则构建了 Grafana Cloud 的 secrets management，既保护你的数据，又让系统更易用、易管。

#### 统一的 API 与存储

我们与应用安全（Application Security）团队协作，设计了一个中央 secret 仓库，在所有服务间维持最高的安全标准。各服务可以使用 secret，而无需自己实现信封加密、也无需处理 secret 轮换与重加密。Grafana Cloud 的 secrets management 会自动处理这一切。

#### 元数据分离

secret 的值与名称、描述等元数据完全分开存储。这让团队协作与 secret 复用得以实现，而永不暴露敏感数据。

#### 只有内部服务能解密 secret

用户无法访问敏感载荷。所有发起解密请求的服务都要经过严格审查，并验证其真实性、权限与显式访问授权。

#### 遵循加密最佳实践

我们持续用信封加密保护 secret，包括使用 HashiCorp Vault 与 AWS Secrets Manager 等流行的第三方加密服务。加密密钥定期轮换，所有交互都被审计。

#### 可观测

在 Grafana Labs，内部自用（dogfood）我们自己的可观测性产品是技术战略的核心部分。因此，Grafana Cloud 的 secrets management 用 logs、traces 与 metrics 按 [RED Method](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=secure-credential-storage-for-your-observability-stack-introducing-secrets-management-in-grafana-cloud&plcmt=in-text)做了插桩分析，以发现任何潜在问题。

> **注意**：想了解我们如何维持高标准的数据隐私与安全，请看我们的[安全合规页面](https://grafana.com/legal/security-compliance/?pg=blog&plcmt=body-txt)。

## 不止于 Synthetic Monitoring

Synthetic Monitoring 只是 Grafana Cloud secrets management 的起点。我们已经着手几个令人兴奋的扩展。

- **第三方 secret 存储**：把你的 HashiCorp Vault、AWS Secrets Manager、Google Cloud Secret Manager 或 Azure Key Vault 连接到 Grafana Cloud。
- **数据源凭证**：让数据源与 Grafana Cloud 的 secrets management 集成，并引用存在你第三方 secret 存储中的 secret。
- **Grafana Cloud k6 集成**：在 k6 脚本中直接引用 secret，而不把凭证写进代码。

## 以安全建立信任

在 Grafana Labs，我们明白 secret 是我们与用户之间信任关系的核心。有了 Grafana Cloud 的 secrets management，我们不只是解决今天的凭证管理难题——我们在为安全、可扩展的 secret 管理打好基础，让它随你的可观测性需求一起成长。

这代表着对安全基础设施的一笔重要投入，它将在整个 Grafana 生态中解锁新能力。从 Synthetic Monitoring 到数据源，再到我们尚未想象到的未来集成，你都会有一种安全、可审计的方式来管理那些驱动你可观测性 stack 的凭证。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意信封加密的两层密钥结构与解密路径：

```
   ① 写入（创建 / 更新 secret）
   ┌───────────────────────────────────────────────┐
   │  明文 secret                                   │
   │      │                                        │
   │      ▼  用「数据密钥」加密（AES-GCM）           │
   │  ┌──────────────┐                             │
   │  │  密文 secret  │                             │
   │  └──────┬───────┘                             │
   │         │                                     │
   │  数据密钥(随机生成)                             │
   │      │                                        │
   │      ▼  用「根密钥」加密                        │
   │  ┌──────────────┐                             │
   │  │ 加密的数据密钥 │                             │
   │  └──────┬───────┘                             │
   │         │                                     │
   │  根密钥 ── 存在 KMS / Vault（不在库里）          │
   └─────────┼─────────────────────────────────────┘
             ▼
   ② 落盘：库里只存「密文 secret + 加密的数据密钥」

   ③ 读取（只有内部服务能走这条路）
   内部服务 ──校验身份/权限/授权──▶ secrets API
                                       │
                     KMS 解根密钥 ─────┤
                     解出数据密钥 ──────┤
                     解出明文 secret ───┤
                                       ▼
                          只在内存里交给调用方（如 k6 check）
                          用户永远拿不到明文
```

> 💡 **译注**：**信封加密（envelope encryption）为什么比"直接用一把密钥加密所有数据"更好，文中那句"混淆了数据、把解密密钥分散到多处"其实说得太简**。真正的理由是两条：**第一，性能**——非对称或 KMS 调用很慢，而 AES-GCM 很快；信封加密让每次读写只需一次 KMS 调用（解数据密钥），之后用本地 AES 处理实际数据，还可以缓存数据密钥。**第二，爆炸半径**——如果一把根密钥加密所有数据，它一旦泄露就是全库裸奔；信封加密下，每份数据有自己的数据密钥，根密钥只用来"解数据密钥"，而且**轮换根密钥不需要重加密全库数据**（只需重加密那一堆数据密钥）。第三点文中没提但同样重要：**审计粒度**——每次 KMS 解密都会被记录，所以你能回答"哪个服务在什么时候解了哪个 secret"。

> 💡 **译注**：**"元数据分离"这一条是全文最容易被低估的设计**。它看起来只是"名字和值分两张表存"，但实际效果是**让"协作"与"保密"不再冲突**。对比一下不分离的世界：secret 列表页要展示名字，而名字和值在同一行 → 要么列表接口返回了值（泄露），要么列表接口要特殊处理（易错）。分离之后，任何"看列表、加标签、写描述"的操作都在元数据侧完成，**根本触碰不到值**。这也是为什么文中的权限模型能成立："任何有权限编辑 check 的人都能使用 secret，只要知道名字"——因为"知道名字"只需要读元数据，不需要读值。

> 💡 **译注**：**"灵感来自 GitHub Actions 的 secrets"这句值得追一下，因为它揭示了这套模型的一个已知局限**。GitHub 的 secret 是**单向**的：你写进去，在 workflow 里以环境变量形式读出来，但永远读不回原值——这防的是"内部人把生产密钥拷走"。Grafana 这套 `secrets.get('my-token')` 语义相同，好处是同一个 secret 可以被多个 check 复用、轮换时不用改 check。但要注意它带来的两个后果：**第一，调试变难了**——check 失败时你看不到实际传出去的值，只能靠日志排查；**第二，`secrets.get()` 是异步的（`await`）**，忘了 await 会把 Promise 对象塞进 header，报错信息通常很难懂。

> 💡 **译注**：**"用 RED Method 给自己插桩"这一条，是把可观测性从"产品功能"变成"工程实践"的例证，值得多看一眼**。RED 是 **R**ate（请求速率）、**E**rrors（错误率）、**D**uration（耗时分布）三个指标——它适合**面向请求的服务**（对比 USE Method 适合资源）。一个 secrets manager 恰好是典型的请求型服务：每秒多少次解密、失败多少次、P99 延迟多少。**为什么这很重要**：secrets manager 是典型的"关键路径依赖"——它慢了，所有依赖它的 check、所有取凭证的数据源都会慢；它挂了，整个平台的凭证获取全挂。所以它必须有自己的 SLO。**这条也提供了一个自查标准**：如果你在引入某个组件时说不出它的 R/E/D 三个指标怎么采，那它大概率是观测盲区。

> 💡 **译注**：**"不止于 Synthetic Monitoring"列的三项扩展，暗示了这套架构真正的野心**：**做 Grafana 生态里唯一的凭证入口**。第一步是 Synthetic Monitoring（凭证写在 check 脚本里，最容易泄露）；第二步是数据源（这是最大的一块——每个 Prometheus、每个数据库连接都要存凭证）；第三步是 k6（压测脚本里常有测试账号）。**但这个路线也带来一个必须提前想清楚的问题：凭证的"所有权"归谁**。当所有凭证都进了 Grafana Cloud，你的安全团队会问：它的访问日志能不能进我们的 SIEM？它的 KMS 能不能用我们自己的？它能不能满足我们的密钥轮换周期要求？文中提到的"支持自管密钥"和"第三方 secret 存储"就是在回答这些问题——**对企业客户来说，能不能"自带密钥（BYOK）"，往往比功能本身更决定采购**。

---

## 总结

**关键结论**

- Grafana Cloud k6 集成：在 k6 脚本中直接引用 secret，而不把凭证写进代码
- 集中式凭证存储，配备企业级加密
- 基于引用的 secret 访问方式

**行文脉络**

- secrets management 实战：Synthetic Monitoring 公开预览
- 我们如何安全地构建它：技术底座
- 不止于 Synthetic Monitoring
- 以安全建立信任

*（本段由正文结构与核心要点自动整理。）*
