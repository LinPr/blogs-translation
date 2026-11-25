# Kyverno 1.18 发布：毕业后的首个版本，先给 HTTP 策略执行上了锁

> 原文标题：Announcing Kyverno release 1.18!
> 原文链接：https://www.cncf.io/blog/2026/05/05/announcing-kyverno-release-1-18/
> 发布日期：2026-05-05
> 原文作者：Cortney Nickerson（Kyverno Contributor）

---

## 核心要点

- Kyverno 1.18 是项目在 CNCF 毕业（2026-03-24 宣布）后的首个版本，**没有破坏性变更**，但 `ClusterPolicy` 的弃用仍按计划推进，用户需要开始迁移到新的策略类型。
- 安全上补掉两条 CVE：默认拦截 loopback 与元数据服务等不安全地址、namespace 级策略的 HTTP 调用默认关闭（CVE-2026-4789，SSRF 类）；HTTP 调用改用独立的作用域受限 token，避免服务端拿它冒充 Kyverno 控制器（CVE-2026-41323）。
- `kyverno apply` 与 `kyverno test` 现在支持 cleanup 策略、HTTP 与 Envoy 授权策略、MutatingPolicy 的 `mutateExisting` 规则，以及 `--exceptions-with-policies` 参数。
- 可运维性增强：admission controller 支持基于内存的 HPA、`/metrics` 端点支持 TLS；新增 `successEventActions` ConfigMap 参数来调节成功事件的数量。
- 从 1.18 起补丁支持改为 **「main + 1」模型**：只有当前版本和上一个版本会收到补丁（约 3 个月），且补丁仅覆盖严重/高危 CVE 与其他关键修复。

## 导读

这是一份「稳定性版本」的发布通告：没有破坏性变更，但也几乎没有新功能叙事，重心全在把策略执行的安全边界收窄、把 CLI 补到能测新策略、把大规模环境里的可观测性与并发问题修掉。真正需要读者做决定的是两件事——补丁支持窗口从「多版本并行」缩到「main + 1」（约 3 个月），以及 `ClusterPolicy` 将在今年晚些时候弃用、必须迁到五种新的 CEL 策略类型。下面按安全、CLI、引擎、Helm chart、支持策略、社区六条线展开。

---

我们很高兴宣布 Kyverno 1.18 发布，这是项目在[云原生计算基金会内毕业](https://www.cncf.io/announcements/2026/03/24/cloud-native-computing-foundation-announces-kyvernos-graduation/)之后的首个版本。

本版本建立在 Kyverno 作为 Kubernetes 原生策略引擎不断扩展的角色之上，在安全、CLI 能力和策略引擎可靠性上做了大量投入；同时继续向基于 CEL 的策略类型过渡，为策略即代码的未来打基础。

### 速览（TL;DR）

Kyverno 1.18 带来：

- 针对基于 HTTP 的策略执行更强的安全控制，以及多项 CVE 缓解
- 面向现代策略类型测试与应用的显著 CLI 增强
- 策略引擎在性能、可观测性与可扩展性上的改进
- policies Helm chart 的可定制性增强

本版本没有破坏性变更，但 `ClusterPolicy` 的弃用仍在按计划推进，用户应开始迁移到更新的策略类型。

### 安全改进

安全是 Kyverno 的核心支柱，1.18 为策略执行引入了重要的防护措施。

#### 更安全的 HTTP 执行

Kyverno 策略可以通过 HTTP CEL 库调用外部服务。1.18 对这一能力做了大幅加固：

- **黑名单/白名单强制**：默认拦截 loopback 与元数据服务这类不安全地址。用户可以为集群级和 namespace 级策略分别配置允许列表与阻止列表。此外，namespace 级策略发起的 HTTP 调用默认关闭，需要通过配置开关显式启用。这些变更有助于防止 SSRF 式的滥用。详见 [CVE-2026-4789](https://github.com/advisories/GHSA-rggm-jjmc-3394)。
- **作用域受限的 token 授权**：以前 Kyverno 的 HTTP 调用携带的 token 可能被用来冒充 Kyverno 控制器。现在 HTTP 调用携带单独的作用域 token，确保服务端无法滥用该 token。详见 [CVE-2026-41323](https://github.com/kyverno/kyverno/security/advisories/GHSA-f9g8-6ppc-pqq4)。

这些变更在保持高级策略用例灵活性的同时，降低了非预期外部访问的风险。

> 💡 **译注**：这两条为什么必须一起改？CEL 的 HTTP 能力把策略本身变成了一个「出站客户端」，而策略往往由多个团队编写、审核强度不一，攻击面于是从「读取集群」扩展到「向任意地址发请求」。只收紧目的地（block/allow list），被泄露的 token 仍可他用；只换 token，策略依旧能打到云厂商元数据服务去取凭据。1.18 是同时掐住「能去哪里」和「凭据能干什么」，缺一半都不成立。

### CLI 扩展与开发者体验

Kyverno 的 CLI 持续演进，已成为策略开发与测试的关键工具。

### 策略支持范围扩大

`kyverno apply` 与 `kyverno test` 现在支持：

- Cleanup 策略
- HTTP 与 Envoy 授权策略
- MutatingPolicy 中的 `mutateExisting` 规则
- `--exceptions-with-policies` 参数，改善测试工作流

这显著提升了在本地与 CI 流水线中测试现代策略类型的能力。

### 可靠性与易用性改进

大量修复涉及：

- 错误处理与报错
- 无需连接集群的 CRD 兼容性
- panic 与文件句柄泄漏等稳定性问题

最终结果是处理策略时更可预期、对开发者更友好。

## 策略引擎改进

Kyverno 1.18 包含多项改进，提升策略在规模化场景下的执行与管理方式。

### 细粒度的成功事件过滤

新的 `successEventActions` ConfigMap 参数允许用户控制：

- 发出哪些成功事件
- 策略上报应当多「吵」或多「安静」

在事件量需要调优的大型环境中，这尤其有价值。

### 性能与可扩展性

关键改进包括：

- admission controller 支持基于内存的 HPA 自动扩缩容
- `/metrics` 端点支持 TLS
- 改进并发处理，降低竞态条件风险

这些变更让 Kyverno 在高规模生产环境中更具韧性。

### CEL 与策略执行增强

- 新增 gzip CEL 库，支持更复杂的表达式
- 改进策略变量与条件的编译和求值
- 策略类型与执行引擎之间更好的对齐

### 镜像校验改进

镜像校验方面有几项针对性改进：

- 对于 `ClusterPolicies`，`imageRegistryCredentials.secrets` 现在接受 namespace/name 写法，pod 级的 `imagePullSecrets` 会自动作为仓库凭据使用——在每个 namespace 各自管理 pull secret 的多租户环境中很有用。
- `ImageValidatingPolicy` 的可靠性修复，包括更好地处理签名时间戳与 TSA 证书链、Notary resolver 修复、正确的 `matchImageReferences` 过滤，以及 namespace 级策略更好的 autogen 支持。

### Policies Helm chart 增强

policies Helm chart 持续演进，提供更好的定制能力与控制力。

新增能力包括：

- `ValidatingPolicies` 支持 excludes（namespace、subject、资源规则、match conditions）
- `auditAnnotation` 配置
- 按策略覆盖 annotation

这些改进让把策略裁剪到具体组织与运维需求变得更容易。

### 支持策略更新

随着 Kyverno 在采用度、贡献量和整体项目范围上持续增长，我们也在演进发布支持方式。

从 1.18 版本开始，Kyverno 将采用「main + 1」补丁支持模型。

这意味着：

- 当前版本（main）与紧邻的上一个版本会获得补丁支持。补丁仅限严重与高危 CVE 以及其他关键修复。这大约提供 3 个月的社区补丁支持。
- 更早的版本将不再收到常规更新或修复

### 为什么做这个调整

这一调整让维护者团队可以：

- 高效应对由 AI 驱动的安全议题与 PR 增长
- 维持更高的安全与响应标准
- 把精力集中在当前与仍在活跃使用的版本上
- 在项目扩张的同时保持可持续与可管理

### 这对用户意味着什么

我们建议用户：

- 保持跟进 Kyverno 的近期版本
- 按 3 个月的支持窗口规划升级，或使用提供更高 SLA 与长期支持的商业发行版
- 如需指引，联系社区

这一变更确保我们能持续为所有人交付一个安全、稳定、向前推进的项目。

### ClusterPolicy 弃用提醒

再次提醒：`ClusterPolicy` 资源计划在今年晚些时候弃用。

我们强烈建议用户开始迁移到更新的策略类型：

```
- ValidatingPolicy

- MutatingPolicy

- GeneratingPolicy

- ImageValidatingPolicy

- DeletingPolicy
```

> 💡 **译注**：为什么要从一个 `ClusterPolicy` 拆成五种类型？因为原始 CRD 把 validate、mutate、generate、verifyImages 四种语义塞进了同一个对象，导致 RBAC 无法按动作粒度授权、失败策略（`failurePolicy`）只能对整份策略统一设置、准入阶段也无法为不同类型的操作选择不同引擎。拆开之后每个类型对应一套独立的 CEL 编译与校验路径，代价是迁移时要按「这条规则到底在做什么动作」重新归类，而不是机械改名。

### 你该做什么

- 开始迁移现有策略
- 用 CLI 做充分测试
- 报告任何缺口或问题

社区反馈对确保平滑过渡与完整功能对齐至关重要。请报告问题，并在接下来几个月里帮助我们补齐全量对齐。

## 社区动态

Kyverno 在 CNCF 内毕业，对项目及其社区而言是一个重要里程碑。

### 加入社区

Kyverno 社区会议现在安排了多个对全球友好的时段：

- APAC / EU：每两周的周三 9:00 CET / 印度 13:30 / 欧洲 09:00 / 新加坡 16:00 / 澳大利亚 18:00
- USA/LATAM：每两周的周三 16:00 CET / 印度 20:30 / 欧洲 16:00 / 纽约 10:00 / 旧金山 7:00

你可以在 [CNCF Calendar](https://www.cncf.io/calendar/) 上使用 Kyverno 过滤器找到全部会议。

此外，我们正在创建一个空间，让社区成员可以在社区博客上发布案例与实践，希望它成为大家互相学习的场所。请留意该博客板块上线的公告；如果你想提交用例或案例研究，可直接联系 cortney.nickerson@nirmata.com。

### 上手与升级

Kyverno 1.18 没有破坏性变更，对大多数用户而言是安全、直接的升级。

### 升级

- 阅读发布说明
- 在预发环境测试
- 按文档中的升级指引操作

### 安装

[通过 Kyverno 官网安装](https://kyverno.io/docs/installation/)

### 发布说明

[GitHub 发布说明](https://github.com/kyverno/kyverno/releases)

### 下一步

展望未来，[Kyverno 路线图](https://github.com/kyverno/kyverno/blob/main/ROADMAP.md)聚焦于：

- 持续投入基于 CEL 的策略类型
- 改进策略编写体验
- 让策略跨多集群环境扩展
- 扩展到 AI 治理与策略驱动的自动化

### 结语

Kyverno 1.18 是我们在 CNCF 毕业之后向前迈出的有意义的一步。

凭借更强的安全性、扩展的 CLI 能力，以及在策略引擎可靠性与 Kubernetes 原生策略上的持续投入，Kyverno 正在帮助团队从策略执行走向规模化的策略驱动运维。

随着项目持续增长，我们也在演进自身的运作方式以确保长期可持续。转向 N-1 支持模型，体现了我们在维持高质量发布与跟上快速扩张的社区与生态需求之间的取舍。

升级到 Kyverno 1.18、保持在受支持版本上、开始迁移到新的策略类型，并帮助我们共建策略即代码的未来。

---

## 总结

- **这是一个「收紧边界」而非「增加功能」的版本**：安全条目占的篇幅最大，两条 CVE 都指向同一个根因——策略里的 CEL HTTP 能力等价于给集群开了一个出站客户端，1.18 才补上目的地与凭据两层约束。
- **升级本身低风险，但规划升级节奏的风险变高了**：无破坏性变更意味着可以照常滚动升级，然而补丁窗口缩到约 3 个月，落后两个版本就等于自己承担未修复的严重 CVE。
- **迁移的真正难点是语义分类，不是改名**：`ClusterPolicy` 拆成五种类型后，需要按动作（validate/mutate/generate/verifyImages/delete）重新归类，并顺带重新审视 RBAC 与 `failurePolicy` 的粒度。
- **CLI 的补齐是为了让迁移可测试**：cleanup、HTTP/Envoy 授权策略、`mutateExisting` 都能进 `kyverno test`，等于把「新类型能不能在 CI 里被验证」这个前置条件解决了。
- **大规模集群要关注事件与并发两条线**：`successEventActions` 直接决定事件总线压力，内存型 HPA 与 TLS metrics 则决定控制器在负载与合规两侧的上限。
