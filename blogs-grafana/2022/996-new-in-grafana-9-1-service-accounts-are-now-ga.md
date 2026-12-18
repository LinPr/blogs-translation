# Grafana 9.1 新特性：服务账号正式 GA

> 原文标题：New in Grafana 9.1: Service accounts are now GA
> 原文链接：https://grafana.com/blog/new-in-grafana-9-1-service-accounts-are-now-ga/
> 发布日期：2022-08-25

---

## 核心要点

- 服务账号在 Grafana 8.5 引入，随 9.1 正式 GA，定位是「跑自动化任务的机器用户」。
- 自动化需先创建服务账号 token（SAT），再用 Bearer 方式以该服务账号身份调用 Grafana API。
- 服务账号绑定的是**组织**而不是某个用户，管理员离职不再需要轮换 token。
- 服务账号拥有独立的角色与权限，配合 RBAC 可把外部服务的权限收敛到最小集。
- 旧的 API key 可以迁移到各自的服务账号，迁移过程中不需要轮换 token。
- 新 token 带 `glsa_` 前缀和校验和，长度更短但熵不变，便于在代码库里被识别和扫描。

## 导读

这是 Grafana 9.1 的一篇安全侧发布说明，讲的是「机器身份」该怎么管。背景很具体：服务账号在 8.5 只是 beta，9.1 转 GA，同期 RBAC 也在 9.0 转 GA、9.1 扩充能力——两条线合起来，才让「给自动化一个受控身份」变得可行。文章把五个设计决策讲得很清楚：为什么挂组织而不是挂用户、为什么要独立权限、旧 key 怎么迁移、一个账号为什么需要多个 token、以及 token 前缀与校验和到底解决了什么问题。对任何要管 CI/CD、Terraform、定时任务的团队都有直接参考价值。

从实体关系上看，鉴权链路的形状是这样的：

![服务账号的鉴权链路：组织持有服务账号，账号签发可多枚的 glsa_ token，请求带 Bearer 头进来后由 RBAC 判定权限。](/images/posts/grafana/996-new-in-grafana-9-1-service-accounts-are-now-ga/01-auth-flow.svg)

随着 [Grafana 8.5 的发布](https://grafana.com/blog/2022/04/21/new-in-grafana-8.5-updated-panels-new-rbac-features-simplified-reporting-and-more/?pg=blog&plcmt=body-txt)，我们引入了服务账号这个概念。现在，随着 [Grafana 9.1 的发布](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt)，我们把服务账号转为正式可用（generally available）。这个项目源于技术上的必要性，但它也给了我们一个机会，去重新思考 Grafana Labs 各处的 API token 与机器对机器交互。

## 什么是服务账号？

服务账号是 Grafana 用户——但它们不是人，而是机器。服务账号用于运行自动化或计算型工作负载，例如每天统计 Grafana 里的数据源数量，或者用 Terraform 预置告警。这些任务跑在 Grafana 之外的脚本或服务里，需要与 Grafana 的 API 交互。

要让自动化使用这个新概念，它们必须创建一个与既有服务账号关联的服务账号 token（SAT）。这个 token 随后允许以该服务账号的身份、通过 Bearer token 鉴权来访问 Grafana API。

```
curl --request GET \
  --url http://mygrafana.example.orb/api/datasources \
  --header 'Authorization: Bearer
glpl_EX7x97tgxct383QhbrPIZgqPi9Q56w4H_7552804e'
```

配合 [RBAC 在 Grafana 9.0 转为 GA](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/?pg=blog&plcmt=body-txt)、以及 [Grafana 9.1 中 RBAC 能力的扩展](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt#grafana-authentication-and-security)，我们希望在保持易用的同时，让机器对机器交互的管理更安全。我们相信下面这些特性有助于推进这个目标。

## 服务账号的特性

### 关联到组织，而不是用户

服务账号关联的是一个组织，这意味着组织内的多个管理员可以管理同一个服务账号。这样就免去了「管理员离职就要轮换 token」的麻烦。

在 Grafana Enterprise 或 Grafana Cloud Advanced 中，还可以用 RBAC 把管理权限限定给特定管理员，并在用户之间转移。

> 💡 **译注**：挂组织还是挂用户，是机器身份设计里最容易被低估的一个决定。挂用户时，token 的生命周期绑死在某个人的账号上——人一离职，所有依赖该 token 的流水线要么一起失效，要么被迫带着一个已离职账号继续跑，成为审计上的隐患。挂组织则把所有权转移到团队，人员变动只影响「谁能管」，不影响「能不能用」。这也是为什么文中紧接着强调管理权限本身也可以用 RBAC 限定——所有权归组织，但操作权仍然可以收紧。

### 减少权限蔓延

服务账号拥有自己的角色与权限，让你可以把服务账号及其 token 的访问权限裁剪到所需的最小权限集。配合 [RBAC](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/configure-rbac/?pg=blog&plcmt=body-txt)，你可以只授予外部服务所需的那部分权限，从而降低「token 泄漏或外部服务被越权访问时整个实例被攻陷」的风险。

### 把既有 API key 迁移到服务账号

当前的 API key 体系不支持分配访问控制角色。你会有选项把这些 key 迁移到它们各自的服务账号，而且不需要轮换 token。

### 单个服务账号关联多个 token

服务账号可以拥有多个 token。借助相互重叠的过期时间，轮换 token 会更容易；你也可以为服务中的每台机器分别创建 token。你可以在这些 token 上维持同一套权限，并在发现缺权限时再补上。

### 更容易发现潜伏在代码库里的 token

Grafana 目前的 API key 体系使用 base64 编码的 token，这类字符串在代码库里容易被误认为正常内容。这些 token 还与 Grafana Cloud 的 token 格式相同，导致很难判断某个 token 到底由 Grafana 技术栈的哪个组件签发。

#### 之前的密钥格式

（原文此处附有一张旧 API key 的截图，形如 `eyJrIjoi...` 的 base64 串。）

#### 新的密钥格式

我们修改了服务账号 token，使它们遵循一种在视觉上可识别的模式，从而帮助开发者意识到某个 token 被硬编码进了代码库。你可以通过 `glsa` 前缀识别出服务账号 token。

我们还给 token 加上了校验和，便于校验 token 是否有效。我们也希望这能帮助开源的密钥扫描工具降低误报率，并帮助用户发现泄漏的密钥。

尽管长度更短，这种密钥格式的熵与之前的格式相同，确保我们没有降低暴力破解出一个有效 token 的难度。

![旧 API key 与新服务账号的对照：所有权、RBAC 支持、可识别性与轮换方式四项都发生了变化。](/images/posts/grafana/996-new-in-grafana-9-1-service-accounts-are-now-ga/02-compare.svg)

## Grafana 中的服务账号接下来会怎样？

Grafana AuthNZ 团队致力于持续交付新特性，让 Grafana 中的认证与授权更完整、更安全。

如果你想了解更多关于服务账号的信息，或者想今天就上手使用，可以查看新的[服务账号文档](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt)。

*如果你还没在用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——上手可观测性最省事的方式——[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的 metrics、logs、traces 和用户，长期留存，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **服务账号解决的是「身份归属」而不是「鉴权方式」**：Bearer token 一直都有，变的是 token 属于组织而不是个人，这让人员流动不再牵动流水线。
- **RBAC 是配套前提**：没有 9.0 的 RBAC GA，服务账号的「最小权限」只能停在口号层面；两者必须一起看。
- **迁移路径是平滑的**：旧 API key 可迁到各自的服务账号且无需轮换 token，这是能不能推动存量升级的关键——要求全员同时改 token 的方案通常推不动。
- **多 token 是为轮换设计的**：重叠过期时间让「新旧并存」成为可能，避免轮换瞬间造成服务中断；每台机器一个 token 则让泄漏后的影响面可控。
- **`glsa_` 前缀 + 校验和是给人看的**：缩短长度但保持熵不变说明这不是加密强度问题，而是可识别性问题——让 secret scanner 少误报、让 review 时一眼看出硬编码。
- **注意适用版本**：「管理权限限定给特定管理员」依赖 Grafana Enterprise 或 Grafana Cloud Advanced 的 RBAC 精细能力，OSS 版本的可控粒度更粗。

一句话概括：Grafana 9.1 把「机器用户」从临时方案升级成了有归属、有权限边界、可轮换、可识别的正式身份。
