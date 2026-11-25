# Grafana Cloud 中的 SAML 认证：一份简易配置指南

> 原文标题：SAML authentication in Grafana Cloud: a guide for easy configuration
> 原文链接：https://grafana.com/blog/saml-authentication-in-grafana-cloud-a-guide-for-easy-configuration/
> 发布日期：2025-05-24

---


## 核心要点

- 记下属于你 Grafana Cloud stack 的 URL 名称——我的是 https://ryankelly2.grafana.net
- 1. 把 Entity ID 设为你的 stack 名称，去掉 http://
- ） 2. 打开 allow signup
- 3. 打开 idP initiated login
- 4. 在 Relay state 框里输入一个自选的词——我用 mysecretword 作示例——并带一个尾随空格

## 导读

作为 Grafana Labs 的高级可观测性架构师，我关注的重点之一就是确保客户能充分发挥我们产品的价值。最近我注意到一个趋势：客户在正确配置 SAML 认证时遇到困难。他们会卡在配置用户键值对（key pair values）的某些步骤上，而这些配置决定了用户能否以正确的角色登录 Grafana。（全文分 4 个小节展开。）

---

与其让客户在 Zoom 上花数小时和我们反复试错，我决定站在客户的角度自己做一遍。我搭起一个兼容 SAML 的身份提供方（idP），亲自走完了用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 配置 SAML 登录的全部步骤，然后把它们记录成文档，让大家都能受益。

## 什么是 SAML？（即身份提供方解释）

SAML 代表 Security Assertion Markup Language（安全断言标记语言）。它是一种开放的 XML 标准技术，用于在双方（例如身份提供方与服务提供方）之间交换认证与授权数据。

在本指南中，我会带你配置你的 idP 与 Grafana Cloud 实例，以启用基于 SAML 的登录。这是一个用 Grafana Cloud 搭建 SAML 认证的基础示例。官方文档请见[我们的相关文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/saml-ui/?pg=saml-authentication-in-grafana-cloud-a-guide-for-easy-configuration&plcmt=in-text)。

Grafana Cloud 支持用 SAML 对 Grafana Cloud Stack 进行认证。

虽然你也可以直接从 [Grafana.com](https://grafana.com/?pg=saml-authentication-in-grafana-cloud-a-guide-for-easy-configuration&plcmt=in-text) 给用户发邀请，但我们还有一个专门用于启用基于 SAML 的单点登录的特性。这样，每个用户就不必为 Grafana 单独维护一套登录名和密码，而可以直接使用他们已有的 SAML 单点登录。这也让你的组织能像管理其它应用一样，集中管理对 Grafana 的用户认证。

## 前置条件

开始之前，你需要：

- 一个运行 Advanced 或 Pro 套餐的 Grafana Cloud Stack，并且你已用 [Grafana.com](https://grafana.com/?pg=saml-authentication-in-grafana-cloud-a-guide-for-easy-configuration&plcmt=in-text) 账号以管理员身份登录
- 一个支持 SAML 认证的 idP 的管理员权限，你或他们已登录并拥有创建新客户端应用、配置组与用户的权限
- 一个安静、不被打扰的工作环境

在本指南中，你会看到我使用 [Keycloak](https://www.keycloak.org/)——一个支持 SAML 的开源 idP。某些术语与界面措辞可能与你用的 idP 不同，但大多数 idP 的概念是一致的。

如果你想自己测试，可以在 Docker 容器里运行 Keycloak。[更多细节见这份指南](https://www.keycloak.org/getting-started/getting-started-docker)。

## 开始动手

接下来的步骤中，你需要同时配置 Grafana Cloud 和你的 idP。准备两块屏幕，或在同一个浏览器的两个标签页里分别登录 Grafana Cloud 与 idP，会很有帮助。

首先，从 [Grafana.com](https://grafana.com/?pg=saml-authentication-in-grafana-cloud-a-guide-for-easy-configuration&plcmt=in-text) 登录你的 Grafana Cloud 实例。

记下属于你 Grafana Cloud stack 的 URL 名称——我的是 [https://ryankelly2.grafana.net](https://ryankelly2.grafana.net/)。你要用自己的地址在 Keycloak 或你的 idP 中配置客户端应用。

进入后，前往 **Administration** > **Authentication** > 然后选择 **SAML**。

在你看到的下一个窗口（下图）中，你需要：

1. 把 **Entity ID** 设为你的 stack 名称，去掉 http://。（这样如果你的多个 Grafana stack，SAML 管理员就不会混淆。）
2. 打开 **allow signup**。
3. 打开 **idP initiated login**。
4. 在 **Relay state** 框里输入一个自选的词——我用 **mysecretword** 作示例——并带一个尾随空格。（这可以是任何长度小于 80 字节的字符串。它将确保 Grafana Cloud 与 idP 双方都认可这是一次有效登录。配置 idP 时务必把这个词准备好。）
5. 在点击 **Next** 之前，先跳到本文下一节去配置你的 idP。（如果你已经点过去了也不用担心——随时可以回去。）

### 创建新的客户端应用

登录你的身份提供方，按下图所示创建客户端。

1. **Client type：** SAML
2. **Client ID：** 你先前在 Grafana Cloud 中设置的 Entity ID
3. **Name：** GrafanaCloud（或任何你希望用户在登录门户里看到的名称）
4. **Always display in UI：** 打开
5. 点击 **Next**。

注意：你的 **Entity ID** 与 **Client ID** 必须一致，否则 SAML 登录会失败。

现在回到 Grafana Cloud 点击 **Next** 进入 **Sign requests**。本指南不涉及请求签名，因此你可以直接点击 **Next: Connect Grafana with Identity Provider**。

把 **Assertion Consumer Service URL** 复制到剪贴板，供 idP 的下一步使用。

回到 idP，配置 **Login settings**。

1. **Root URL：** 你的 Grafana Cloud Stack URL
2. **Home URL：** 你的 Grafana Cloud Stack 首页 URL
3. **Valid redirect URIs：** 粘贴你刚才复制的 Grafana Cloud stack 重定向 URL
4. **idP Initiated SSO Relay State：** mysecretword（即你先前在 Grafana Cloud 中创建的那个词）

在点击 **Save** 之前，请确认第 3、4 步框里粘贴的内容正确，否则 SAML 登录会失败。

在你的 Grafana Cloud 窗口中，**Assertion Consumer Service URL** 应与 **Valid redirect URIs** 相同。

现在进入 Grafana Cloud 的 General Settings，确认 **Relay state** 与 **idP Initiated SSO Relay State** 一致。

如果一致，在 idP 中点击 **Save**。

### 继续配置

客户端建好后，还有几步要完成才能确保登录正常工作。由于你在 Grafana Cloud 中没有对请求签名，请回到 idP 中你创建的客户端，点击 **Keys** 标签，把 **Client signature required** 开关切到**关闭**。

你需要从 idP 获取元数据配置（MetaConfiguration）上传到 Grafana Cloud，因此前往当前的 **Realm settings**，点击 **SAML 2.0 Identity Provider Metadata**。

一个新窗口会打开一个 XML 文件。把这个文件保存到方便的位置。

回到 Grafana Cloud，上传你刚下载的文件，让 Grafana 知道你在用哪个 idP。

1. 在 **Finish configuring Grafana using IdP data** 区块中，选择 **Base64-encoded content**。
2. 点击 **Upload file**。

在打开的窗口中：

1. 选择上面提到的 XML 文件。
2. 点击 **Open**。

回到 Grafana 窗口，点击 **Next: User mapping**。

在你的 idP 中，为你先前创建的客户端创建一个角色，以便把用户加入其中。

点击 **Create role**。

1. 在 **Role name** 框中输入你的 Grafana stack 名称。
2. 点击 **Save**。

### 创建 **Client scopes** 把用户属性映射到断言

第一步是为客户端选择 **Dedicated** scope 与 mappers。

按下图设置 mappers（**role**、**username**、**email**）。username 与 email 来自用户属性；role 则会在接下来几步里通过组成员关系映射。

现在你要把用户加入这个角色，好让他们能从 idP 登录 Grafana Cloud。

在 **Role mapping** 标签中点击 **Assign role**。

1. 用右下角的箭头滚动找到角色选项。
2. 选择你先前在客户端设置中创建的角色。
3. 点击 **Assign**。

对你的 editor 用户做同样操作。（下图中以及本指南后续部分，administrator、myeditor 和 myviewer 都是真实用户名的占位符。）

现在两个用户都能访问这个 Client 应用了，但如果他们登录，默认都会是 viewer。我们来加一个组，把其中一个变成 Grafana 中的 editor。

在 idP 中进入 **Groups**，然后点击 **Create group**。

把组命名为 GrafanaEditors。

在下一个窗口中点击 **Group details**，选择你刚创建的组名，点击 **Members**，然后点击 **Add member**。

选择将成为 **editor** 的用户并添加。

1. 勾选 **myeditor** 旁的复选框。
2. 点击 **Add**。

现在你可以添加一个属性，交给 Grafana Cloud 用来把他们的角色设为 editor。

进入 **Attributes** 标签，点击 **Add attributes**。

1. 在 **Key** 框中输入 **role**。
2. 在 **Value** 框中输入 **editor**。
3. 点击 **Save**。

### 完成设置

SAML idP 已配置完毕，现在回到 Grafana Cloud 完成设置并启用 SAML 登录。

在下图中，我高亮了你需要填入的内容——它们用于映射你在 Keycloak 里设置的键值对。这些必须匹配，且 SAML 提供方必须正确发送它们，否则登录会失败。

先前你在 idP 中设置了 **username**、**email** 与 **role**，这里只需把这些键值对对应上。

1. **Name attribute：** username
2. **Login attribute：** email
3. **Email attribute：** email
4. **Role attribute：** role
5. **Editor：** editor
6. 然后点击 **Save and enable**。

## 测试时间

此时最好检查一下是否全部配置正确。打开一个新的隐私窗口，进入 user realm 登录。这个例子里我先测试 viewer 角色。

1. **Username or email：** myviewer
2. **Password：** yourpassword
3. 点击 **Sign In**。

1. 登录后点击 **Applications**。
2. 然后点击 **GrafanaCloud**。

在打开的新窗口或标签页中，选择 **Sign in with SAML**。

进入后，查看 **Account** 信息，确认 **Access level** 是 **Viewer**。

关闭该窗口，打开新的隐私窗口，再次通过 <http://localhost:8080/realms/myrealm/account> 登录 user realm。

这次以 editor 组中的用户登录。

1. **Username or email：** myeditor
2. **Password：** yourpassword
3. 点击 **Sign In**。

1. 在侧边栏菜单中选择 **Applications**。
2. 点击 **GrafanaCloud**。

选择 **Sign in with SAML**。

确认访问级别是 **Editor**。

### 太好了，你成功了！

你已完成 Grafana Cloud 的 SAML 配置。还想了解更多？试试再添加一个用户，并把它配置为以 admin 角色登录。

如果你想为用户配置独立的访问级别，请期待我后续关于使用 Grafana Team Sync 的博文！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图概括了整条 SAML 登录链路中，谁负责哪段配置：

```
     用户浏览器                Grafana Cloud 实例              idP（Keycloak）
   ┌───────────┐            ┌──────────────────────┐      ┌──────────────────────┐
   │ 1. 访问    │            │ Administration >     │      │ Realm settings       │
   │   Grafana │            │  Authentication >    │      │  → SAML 2.0 IdP      │
   │   Cloud   │            │  SAML                │      │    Metadata (XML)    │
   └─────┬─────┘            │                      │      │                      │
         │                  │ Entity ID            │      │ Client ID            │
         │                  │  （= stack 名）      │◀────▶│  （必须完全相同）    │
         │                  │ allow signup         │      │ Client type = SAML   │
         │                  │ idP initiated login  │      │                      │
         │                  │ Relay state          │◀────▶│ idP Initiated SSO    │
         │                  │  = mysecretword      │      │  Relay State         │
         │                  │ ACS URL              │◀────▶│ Valid redirect URIs  │
         │                  └──────────────────────┘      └──────────┬───────────┘
         │                                                        │
         │  2. 从 idP 登录（发起 SAML assertion）                   │
         │◀───────────────────────────────────────────────────────┘
         │                                                        │
         │  3. 浏览器 POST assertion 到 ACS URL                    │ 断言含属性：
         │─────────────────────────▶│                             │  username/email/role
         │                          │ 4. 校验 Relay state          │
         │                          │ 5. 按 Role attribute 映射    │
         │                          │    → Viewer / Editor / Admin │
         │  6. 以对应角色进入 Grafana│                             │
         │◀─────────────────────────│                             │
```

> 💡 **译注**：SAML 里最容易踩坑的就是文中反复强调的"**三对必须一致**"：Entity ID ↔ Client ID、ACS URL ↔ Valid redirect URIs、Relay state ↔ idP Initiated SSO Relay State。这三对本质是双方各自保存的"接头暗号"——一边对不上，认证要么被拒绝，要么在回调时跳转到错误地址。SAML 的报错信息往往含糊（只报"invalid request"），所以排障时先逐字比对这三对字符串，比读日志更快。

> 💡 **译注**：**Relay state** 这个字段值得单独说明。它的作用是让 idP **主动发起**（idP-initiated）的登录请求也能被服务提供方信任——因为这种流程里没有 SP 先发出的请求上下文，SP 只能靠一个预共享的字符串来判断"这次登录来自我信任的那个客户端"。文中要求"带一个尾随空格"，正是这类字段常见的对不齐原因。

> 💡 **译注**：`role` 属性的映射方式是这条链路的角色载体。Keycloak 把它放在用户属性里（通过 Group → Attribute 赋值），Grafana 则按 **Role attribute** 指定的键去断言里找值，再与 **Editor** 等角色名比对。这就是为什么文中要先建组、把用户加进组、再给组加属性——**属性最终是挂在组上而不是用户上**，这样才能批量管理。

> 💡 **译注**：注意文中"不涉及请求签名"这个简化。生产环境里 `Client signature required` 通常应保持开启，由 idP 对 SAML 请求签名，防止被篡改。作者为了降低初学门槛把它关掉了，但**上线前应重新评估**——尤其是当 ACS URL 暴露在公网时。

---

## 总结

**关键结论**

- 记下属于你 Grafana Cloud stack 的 URL 名称——我的是 https://ryankelly2.grafana.net
- 1. 把 Entity ID 设为你的 stack 名称，去掉 http://
- ） 2. 打开 allow signup

**行文脉络**

- 什么是 SAML？（即身份提供方解释）
- 前置条件
- 开始动手
- 测试时间

*（本段由正文结构与核心要点自动整理。）*
