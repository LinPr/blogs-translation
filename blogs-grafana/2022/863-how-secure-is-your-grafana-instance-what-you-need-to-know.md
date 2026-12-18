# 你的 Grafana 实例安全吗？这些是你需要知道的事

> 原文标题：How secure is your Grafana instance? What you need to know
> 原文链接：https://grafana.com/blog/how-secure-is-your-grafana-instance-what-you-need-to-know/
> 发布日期：2022-02-23

---

## 核心要点

- 把 Grafana 的安全拆成「4 A + E」五个问题来答：Authentication（你是谁）、Authorization（你能做什么）、Audit（事后能不能查）、Administration（前面三项怎么配）、Encryption（数据在路上和落盘时能不能看懂）。
- 认证方式优先跟随组织现有标准：用 AD/LDAP 管用户和组就配 [LDAP 认证](https://grafana.com/docs/grafana/latest/auth/ldap/?pg=blog&plcmt=body-txt)（OSS 版即有），要 SSO 就走 SAML 或 OAuth 的 token 认证；匿名模式和所有人共用一个 admin 账号都不适合生产。
- 授权默认只有四个角色：**Grafana Admin**、**Admin**、**Editor**、**Viewer**，再叠加按 dashboard 目录、team 分配的权限；更细的控制要靠 Enterprise 的 data source permissions 与 FGAC。
- **FGAC（fine-grained access control）**在 [Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=blog&plcmt=body-txt) 进入 UI，在 [Grafana 8.4](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=blog&plcmt=body-txt) 扩展到 team。
- 详细审计日志只在 **Grafana Enterprise 与 Grafana Cloud Advanced** 中提供，可转发到 Grafana Loki 按公司策略长期保存，并用 Grafana 自己画安全审计大盘。
- 加密要覆盖三段链路（用户→Grafana 的 `https`、Grafana→后端库的 `ssl_mode`、Grafana→数据源的证书），数据库里的 secret 可用外部 KMS；Grafana 8.4 起新增 **Google Cloud KMS** 与 **Hashicorp Vault** 两个选项。

## 导读

Grafana 的价值在于把上百个数据源汇到一块面板上，而这块面板一旦被不当访问，等于把后端所有数据源一起暴露——所以「保护 Grafana」实质上是「保护它以你的身份能碰到的一切」。这篇文章不重复官方文档，而是给出一套可执行的检查清单：按 4 A + E 逐项对照，说明哪些能力在 OSS 版就有、哪些要 Enterprise 或 Cloud 付费档、每个选项该在什么场景下选。读完你能判断自己实例的短板在哪，以及先补哪一块。

---

[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 最强大的特性之一，是它能把来自几百个不同数据源（也就是各种服务或数据库）的数据汇到同一块 dashboard 上，而不必先把数据从它们原来的位置迁移过来。你可以连接并关联 Grafana [精选可观测性技术栈](https://grafana.com/go/webinar/correlate-your-metrics-logs-and-traces-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)里的 metrics、logs 与 traces，也可以接 Splunk、Elasticsearch、Github、Jira 等大量第三方服务。

但要把 Grafana 当作 dashboard 方案、或者当作可观测性的「单一玻璃面板（single pane of glass）」来用，这些数据源本身也必须受到保护。好消息是，保护 Grafana 实例及其所有数据源并不难。

## 在 Grafana 里定义「安全」

Grafana 是一个 Web 服务。最朴素地说，Web 服务就是替你做事：你向它请求信息，它去查询后端（数据库或另一个 Web 服务），再把你要的信息返回给你。我们都知道数据本身是宝贵的、需要保护，因此数据库和服务都得有某种形式的安全机制。但「安全」究竟指什么？

我多次碰到、也确实帮我理解安全含义的，是所谓「安全的 4 个 A」——有时是 3 个，有时是 5 个，取决于这些分类重叠到什么程度。这里我采用 4 个 A，再加一个 E：

- **Authentication（认证）**验证你是谁，从而证明某个人的身份。
- **Authorization（授权）**告诉你被允许做什么，包括你是否被允许使用这个服务。
- **Audit（审计）**把一切记录下来，以便日后回答与前两项相关的问题。
- **Administration（管理）**指前三项的配置方式以及访问的便利程度。
- **Encryption（加密）**含义很广。一般来说，无论数据是存在某处、留在内存中，还是在服务之间传输，都可以被加密。

这些概念可以套用到任何服务或数据库上。本文讲的是怎么把它们落到 Grafana 上：认证有哪些选项、授权怎么配、怎么审计安全事件、哪些东西可以加密。凡是有现成文档的地方，我尽量不重抄，而是给出链接并说明它们之间如何关联。

## 认证

Grafana 支持的认证方式非常多。一头是「匿名」模式——基本等于「不做认证」，不推荐用于生产。公开托管的 [https://play.grafana.com](https://play.grafana.com?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text) 用假数据向人们展示 Grafana 的各种特性，它不做任何认证，这大概也是唯一一个匿名认证真正说得过去的部署。

另一头则相反：给所有用户 Grafana admin 权限，甚至可能连默认密码（`admin`）都不改。这样开箱即用，但理由不用多说，同样不推荐。

中间地带里，你几乎能找到所有认证选项。完整列表在[文档](https://grafana.com/docs/grafana/latest/auth/?pg=blog&plcmt=body-txt)里。

那么该用哪种认证方式？简单答案是：你们组织本来用什么就用什么。如果你平时用 Active Directory 并通过 LDAP 协议管理用户和组，那就把 Grafana 配到你的 LDAP provider 上。[LDAP 认证](https://grafana.com/docs/grafana/latest/auth/ldap/?pg=blog&plcmt=body-txt)是 Grafana OSS 版就提供的认证方式之一。

如果单点登录（SSO）对你很重要，那就该看基于 token 的认证方式。同样，优先用公司里已有的 Identity Provider（IdP），除非你确实需要某些只有特定 IdP 才有的特性。[SAML 协议](https://grafana.com/docs/grafana/latest/enterprise/saml/?pg=blog&plcmt=body-txt)与 [OAuth 协议](https://grafana.com/docs/grafana/latest/auth/generic-oauth/?pg=blog&plcmt=body-txt)的配置项不同，选型时可以一并考虑。

如果公司默认的 IdP 不具备你想要的能力，可以看看[文档](https://grafana.com/docs/grafana/latest/auth/?pg=blog&plcmt=body-txt)，或者联系 Grafana Labs 的同事，帮你挑选合适的认证方式。

![Grafana 登录页：用户名密码（可来自 LDAP）、Google OAuth2，以及用 Grafana.com 账号登录的另一种 OAuth 选项](https://a-us.storyblok.com/f/1022730/8971a7bd7d/grafana-security-login-authentication.png)

*在上面的登录页里可以看到，登录时配置了多种认证方式：可能来自 LDAP 的用户名密码、一个 Google OAuth2 provider，以及用 [Grafana.com](https://grafana.com/?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text) 账号登录的另一个 OAuth 选项。*

### 高级认证特性

一些高级认证方法包含在 Grafana Enterprise 版本中。这尤其体现在[自托管 Grafana](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 环境的 SAML 认证上，以及只在我们 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 付费档中提供的各种 OAuth 选项。

Grafana Enterprise 还能做很多其他有用的事，让大型组织里管理员的活轻松些。

- Grafana Enterprise [增强了 LDAP 集成](https://grafana.com/docs/grafana/latest/enterprise/enhanced_ldap/?pg=blog&plcmt=body-txt)：用户与组可以在后台主动同步，而不必等到用户登录时才同步。这让系统更一致也更安全，因为组归属的变更能更快反映出来。
- Grafana Enterprise 允许把 LDAP、OAuth 和 SAML IdP 中的[组同步](https://grafana.com/docs/grafana/latest/enterprise/team-sync/?pg=blog&plcmt=body-txt)到 Grafana team。由于每个 Grafana team 对应一个或多个 IdP 组，授权管理和配置会容易得多。

## 授权

Grafana 能做的事很多，其中包括：

- 创建和编辑 dashboard
- 查看 dashboard
- 创建和管理 alert
- 查看 alert
- 添加几百种不同的数据源
- 访问并探索这些数据源里的数据
- 创建 report

并非每个人都该被允许做所有这些事。所有用户都会被赋予四个标准角色之一：**Grafana Admin**、**Admin**、**Editor**、**Viewer**。每个角色对上述操作都带一套预定义的[权限](https://grafana.com/docs/grafana/latest/permissions/?pg=blog&plcmt=body-txt)。

除了标准权限，访问还可以按资源单独配置。例如，可以给每个用户单独授予查看或编辑某个 dashboard、某个 dashboard 目录的权限。

为让权限管理更省事，还有 team。每个用户可以属于一个或多个 team，而 team 可用来给 dashboard 分配权限。有了这个简单模型，很多场景已经够用。但如果你需要进一步控制谁能做什么，可以看看 Grafana Enterprise 里的高级特性。

### 高级授权特性

在 Grafana Enterprise 或 Grafana Cloud 付费档中，你可以用到更高级的授权手段。

- 其中最重要的特性之一是[数据源权限（data source permissions）](https://grafana.com/docs/grafana/latest/enterprise/datasource_permissions/?pg=blog&plcmt=body-txt)。默认情况下，任何角色都可能以数据源所配置的后端访问级别，访问 Grafana 中配置的全部数据源；更进一步，任何角色——哪怕只是 Viewer——都可能随意查询这些数据源。数据源权限让你能决定哪个用户或哪个 team 可以查询哪个数据源，从而限制能接触数据的用户范围。
- [细粒度访问控制](https://grafana.com/docs/grafana/latest/enterprise/access-control/?pg=blog&plcmt=body-txt)（fine-grained access control，FGAC）目前处于 beta，功能在快速增长、易用性也在持续改进。它允许你创建新角色，并为每个角色定义一组权限。如果四个默认角色满足不了组织需求，你可以给每个用户分配固定的或自定义的角色，精确到细粒度地规定其可做的事。[文档](https://grafana.com/docs/grafana/latest/enterprise/access-control/usage-scenarios/?pg=blog&plcmt=body-txt)里的例子包括：允许某些用户创建 report，或者不允许他们邀请其他用户加入 Grafana 实例。[Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=blog&plcmt=body-txt) 把这项功能带进了 UI，[Grafana 8.4](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=blog&plcmt=body-txt) 又把 FGAC 扩展到 Grafana team。
- 我在认证一节已经提过 [team sync](https://grafana.com/docs/grafana/latest/enterprise/team-sync/?pg=blog&plcmt=body-txt)。让 team 与 Identity Provider 组保持同步的价值在于：你在这些外部组里增加或移除用户时，对方会自动继承 Grafana team 的权限，从而把管理 team 的投入降到最低。

![数据源权限示例：只有用户 albert 和 IT Department team 对 Google Cloud Monitoring 数据源有读权限](https://a-us.storyblok.com/f/1022730/d1869bf1be/grafana-security-data-source-permissions.png)

*在上面的数据源权限示例中，只有名为 "albert" 的用户以及 "IT Department" team 中的用户，对 [Google Cloud Monitoring](https://grafana.com/blog/2021/06/30/new-in-the-google-cloud-monitoring-data-source-plugin-for-grafana-sample-dashboards-deep-linking-more/?pg=blog&plcmt=body-txt) 数据源的数据有读权限。*

## 审计

审计之所以重要，原因很多。一方面，组织有明确的法律要求，必须能说清谁访问了 Grafana 里的哪个资源。另一方面，从安全角度看，经验告诉我们：即便是有合法访问权的用户也可能造成事故，而且往往是无意的。所以一旦发生（或者说，当真的发生）入侵，我们得能说清发生了什么、是谁做的、什么时候发生的，如果可能的话还有为什么和怎么发生的。这对确保同类事件不再重演至关重要。

Grafana Enterprise 与 Grafana Cloud Advanced 档提供详细日志，正好用来回答这些问题。此外，你可以把这些日志转发到 [Grafana Loki](https://grafana.com/logs/?pg=blog&plcmt=body-txt)：按公司策略需要保存多久就存多久，还可以用它们做出有意义的安全审计 dashboard。

![审计 dashboard 示例：显示用户的登录登出、访问账单信息、更新数据源等操作](https://a-us.storyblok.com/f/1022730/b12b29871d/grafana-security-audit-dashboard.png)

*上图是一个审计 dashboard 的示例，条目显示某些用户登录、登出，访问了账单信息，或更新了数据源。*

这套组合让选择几乎不受限制：你可以用 Grafana 的全部能力来管理、聚合和可视化它自己的审计日志。

例如，你可以展示每个用户登录失败的次数；可以追查是谁创建或删除了某个数据源，是谁改了某个 dashboard 的权限。支持的操作完整列表见[文档](https://grafana.com/docs/grafana/latest/enterprise/auditing/?pg=blog&plcmt=body-txt)。

![在 Grafana 里用 Loki 查询最近一小时的登录事件](https://a-us.storyblok.com/f/1022730/842438bc4b/grafana-security-logs.png)

*审计能力与 Grafana 本身结合得很好。这里是一个简单的 Loki 查询，用来显示最近一小时内登录到该 Grafana 实例的事件。*

## 管理

到目前为止讲的这一切，最妙的地方在于：你不需要离开 Grafana 界面就能管理它们。用户、team、外部组、细粒度访问以及自定义审计 dashboard，全都能在 Grafana 界面内完成。

因此，Grafana 可以称得上真正的「单一玻璃面板」：不仅因为它能连几百个数据源、把它们并排展示在同一块 dashboard 上，也因为它能管理和可视化自身的安全相关部分。

## 加密

加密的作用是：即使第三方意外或刻意拿到了本不该拿到（按我们上面讨论的机制，他们不该拿到）的数据，也无法理解这些数据的内容。

有不少信息你可能想加密：

- 用户与 Grafana 实例之间的通信（协议：`https`，见[文档](https://grafana.com/docs/grafana/latest/administration/configuration/?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text#protocol)）
- Grafana 与它所依赖的支撑数据库之间的通信（`ssl_mode`，见[文档](https://grafana.com/docs/grafana/latest/administration/configuration/?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text#ssl_mode)）
- Grafana 与其数据源之间的通信。这部分要确保使用有效证书，并配置服务端启用它们，具体请参考对应数据源的文档。

这几类「链路加密」都是相当标准的流程，对 Grafana 和数据库实例来说都不难配。

另一类想加密的东西是敏感值，比如写在 Grafana 配置文件里的用户名和 secret。这可以借助 [Hashicorp Vault](https://grafana.com/blog/2021/11/02/introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/?pg=blog&plcmt=body-txt) 集成来实现。

对于存放在 Grafana 数据库里的 secret，可以用外部 Key Management System（KMS）加密。直到不久前，Grafana 只支持 [AWS KMS](https://grafana.com/docs/grafana/latest/enterprise/enterprise-encryption/using-aws-kms-to-encrypt-database-secrets/?pg=blog&plcmt=body-txt) 和 [Azure Key Vault](https://grafana.com/docs/grafana/latest/enterprise/enterprise-encryption/using-azure-key-vault-to-encrypt-database-secrets/?pg=blog&plcmt=body-txt)。随着 [Grafana 8.4](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text) 发布，你也可以用 [Google Cloud KMS](https://grafana.com/docs/grafana/latest/enterprise/enterprise-encryption/using-google-cloud-kms-to-encrypt-database-secrets/?pg=blog&plcmt=body-txt) 和 [Hashicorp Vault](https://grafana.com/docs/grafana/latest/enterprise/enterprise-encryption/using-hashicorp-key-vault-to-encrypt-database-secrets/?pg=blog&plcmt=body-txt) 来做这件事。

把这五件事串起来看，顺序大致如下：

![4 A + E 不是并列清单：先定身份来源（Authentication），再据身份配访问模型（Authorization），审计记录两者的事实，管理是前面三项的配置面，加密则横向覆盖用户链路、数据库链路与数据源链路。](/images/posts/grafana/863-how-secure-is-your-grafana-instance-what-you-need-to-know/01-security-layers.svg)

> 💡 **译注**：为什么值得按「4 A + E」而不是按功能菜单去盘安全？因为菜单式检查只能告诉你「这个选项存在」，而按身份链盘问能暴露真正的薄弱环节：认证决定了谁能进来，授权决定了进来的人能触到多少后端数据，而 Grafana 的特殊之处是它本身几乎不存数据——它只是拿着配置好的凭据去查后端。所以「一个 Viewer 角色」在默认配置下可能等价于「几十个数据源的读权限」，权限边界必须在授权层显式收紧，而不能指望认证层的强度。

## 总结

Grafana 提供了开箱即用的手段，让你较容易地把实例保护起来。你需要先决定身份来源，再想清楚一套契合组织中用户、team 与角色使用模式的访问模型并落地。理想情况下，还应把审计日志发送到 [Grafana Cloud Logs](https://grafana.com/products/cloud/features/?pg=how-secure-is-your-grafana-instance-what-you-need-to-know&plcmt=in-text#cloud-logs)（这是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的默认行为），并加密一切值得加密的东西。

安全往往让人望而生畏，而且很难在项目一开始就看出去投入时间和资源把参数或基础设施配对的紧迫性。这篇概览希望能给你足够的知识，在事故发生前就把 Grafana 实例保护好，帮助避免意外与漏洞。

按优先级收束成几条：

- **先把身份来源定下来。** 认证方式跟着组织现有的 IdP 走，别为了 Grafana 单独造一套账号体系；LDAP 在 OSS 版就能用，SAML 和部分 OAuth 需要 Enterprise 或 Cloud 付费档。
- **再定访问模型。** 四个标准角色 + dashboard 级权限 + team 能覆盖大多数组织；但如果没有数据源权限，Viewer 依然能碰到所有后端数据，这一点最该优先补。
- **审计要能落地保存。** 只有 Enterprise 与 Cloud Advanced 提供详细审计日志，把它转发到 Loki 才能按自己的合规周期保留并自建大盘。
- **加密按链路逐段检查。** 用户侧 `https`、数据库侧 `ssl_mode`、数据源侧证书，再叠加配置与数据库 secret 的 KMS 加密；8.4 起 GCP 与 Vault 都能选。
- **顺序比齐全更重要。** 这五项不必一次做完，但认证与授权必须在把实例暴露给更多用户之前完成——它们是其他三项的前提。
