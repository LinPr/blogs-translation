# Kyverno 1.17 发布

> 原文标题：Announcing Kyverno 1.17!
> 原文链接：https://www.cncf.io/blog/2026/02/18/announcing-kyverno-1-17/
> 发布日期：2026-02-18

---

## 核心要点

- Kyverno 1.17 把 CEL 策略引擎从 beta 提升到 **v1（GA）**，9 类 CEL 策略 API 全部稳定。
- 新增 **NamespacedMutatingPolicy** 与 **NamespacedGeneratingPolicy**，补齐命名空间级多租户能力。
- 12 个新 CEL 函数库落地：`md5/sha1/sha256`、`math.round`、`x509.decode`、`json.unmarshal`、`yaml.parse`、`time.now` 等。
- `ClusterPolicy` 与 `CleanupPolicy` 正式进入废弃期，**v1.20（2026 年 10 月）计划移除**。
- 新增 `--allowedResults` 参数可过滤写入 report 的结果，显著降低大集群的 ETCD 压力。
- 升级命令对应 chart 版本 `3.7.0`，v1beta1 在过渡期内继续受支持。

## 导读

Kyverno 1.17 是这条项目线上的一次分水岭：从 1.16 的「CEL-first 愿景（beta）」走到 1.17 的「CEL 策略 API 全部 v1」，意味着策略即代码终于可以在稳定 API 上做长期投入。除此之外，这版补齐了命名空间级的 mutation 与 generation，把多租户的最后一块拼图放上；同时开始给基于 JMESPath 的老引擎倒计时。顺带一提，kyverno.io 官网也整个重做了一遍。如果你正在维护几十上百条 ClusterPolicy，本文末尾的迁移建议值得先看。

---

Kyverno 1.17 是一个具有里程碑意义的版本，它标志着我们下一代的 Common Expression Language（CEL）策略引擎走向稳定。

1.16 以 beta 形式提出了「CEL-first」的愿景，而 1.17 把这些能力提升到 v1，为策略即代码提供了一条高性能、面向未来的路径。

本次发布聚焦于为 CEL 策略「补完闭环」：引入命名空间级的 mutation 与 generation、扩充可用于复杂逻辑的函数库，并通过即将到来的 Cosign v3 支持强化供应链安全。

### kyverno.io 换新颜

用上 1.17 后你注意到的第一件事，会是我们彻底重新设计的网站。我们不再只是一个简单的文档站点，而是为平台工程师打造了一个现代、高性能的门户。说实话，Kyverno 官网的重做早就该做了。随着项目成长为统一策略即代码的行业标准，我们的文档也需要体现这种成熟度。我们很自豪地正式发布全新体验：[https://kyverno.io](https://kyverno.io/)。

- 现代化改版
  新站点基于 [Starlight](https://starlight.astro.build/) 框架构建，更快、完全响应式，并采用干净、专业的视觉风格，让长文阅读对眼睛友好得多。
- 文档结构增强
  我们把[文档](https://deploy-preview-1857--kyverno.netlify.app/docs/introduction/)从底层重新组织。信息现在按「用户旅程」分层——从面向初学者的简化 Quick Start，到面向高级策略作者的深度 Reference 材料。
- 全新设计的策略目录
  我们 300+ 条[示例策略](https://deploy-preview-1857--kyverno.netlify.app/policies/)的库有了新界面。它提供更好的筛选与专门的搜索，让你可以按类别（Best Practices、Security 等）或类型（CEL vs. JMESPath）即时定位策略。
- 搜索能力增强
  我们集成了更智能的搜索引擎，同时对文档与策略代码建立索引，确保你第一次就能找到正确答案。
- 全新博客
  Kyverno [博客](https://deploy-preview-1857--kyverno.netlify.app/blog/)也已刷新，更好地呈现技术深度文章、社区案例研究与像本文这样的版本公告。

### 命名空间级的 mutation 与 generation 策略

在 1.16 中，我们为 validation、cleanup 与镜像校验引入了命名空间级变体。

Kyverno 1.17 通过新增以下两类策略补完这一能力：

- NamespacedMutatingPolicy
- NamespacedGeneratingPolicy

这让真正的多租户成为可能。命名空间的所有者现在可以定义自己的 mutation 与 generation 逻辑（例如自动注入 sidecar，或创建默认 ConfigMap），既不需要集群级权限，也不会影响其他租户。

### CEL 策略类型进入 v1（GA）

1.17 的头条是将基于 CEL 的策略类型提升到 v1。这意味着 API 现已稳定、可用于生产。

本次提升涵盖：

- ValidatingPolicy 与 NamespacedValidatingPolicy
- MutatingPolicy 与 NamespacedMutatingPolicy
- GeneratingPolicy 与 NamespacedGeneratingPolicy
- ImageValidatingPolicy 与 NamespacedImageValidatingPolicy
- DeletingPolicy 与 NamespacedDeletingPolicy
- PolicyException

随着这次毕业，平台团队可以放心地从基于 JMESPath 的策略迁移到 CEL，以获得显著改善的求值性能，并与上游 Kubernetes 的 ValidatingAdmissionPolicies / MutatingAdmissionPolicies 更好对齐。

### 新的 CEL 能力与函数

为确保 CEL 策略的能力与原有 Kyverno 引擎相当，1.17 引入了若干新函数库：

- 哈希函数
  内置支持 `md5(value)`、`sha1(value)` 与 `sha256(value)` 哈希计算。
- 数学函数
  用 `math.round(value, precision)` 把数字四舍五入到指定的小数或整数精度。
- X509 解码
  策略现在可以直接在 CEL 表达式中用 `x509.decode(pem)` 检查并校验 x509 证书内容。
- 随机字符串生成
  用 `random()`（默认模式）或 `random(pattern)`（自定义正则模式）生成随机字符串。
- 转换工具
  用 `listObjToMap(list1, list2, keyField, valueField)` 把两个对象列表合并成一个 map。
- JSON 解析
  用 `json.unmarshal(jsonString)` 把 JSON 字符串解析为结构化数据。
- YAML 解析
  用 `yaml.parse(yamlString)` 把 YAML 字符串解析为结构化数据。
- 基于时间的逻辑
  新增的 `time.now()`、`time.truncate(timestamp, duration)` 与 `time.toCron(timestamp)` 函数，让「自某时刻起」或「维护窗口」这类策略成为可能。

### 传统 API 的废弃

随着 Kyverno 逐步成熟并向 Kubernetes 上游标准靠拢，我们正在做一次战略性转向：以 CEL 为先的架构。这意味着多年来用 JMESPath 服务社区的旧有 `Policy` 与 `ClusterPolicy` 类型，现在进入日落阶段。

### 废弃时间表

Kyverno 1.17 正式将 `ClusterPolicy` 与 `CleanupPolicy` 标记为 Deprecated。它们在本版本中仍然可用，但移除的时钟已经开始走，以便为性能更好、更标准化的 CEL 引擎腾出位置。

| **版本** | **日期（预估）** | **状态** |
| --- | --- | --- |
| v1.17 | 2026 年 1 月 | 标记为废弃 |
| v1.18 | 2026 年 4 月 | 仅接受关键修复 |
| v1.19 | 2026 年 7 月 | 仅接受关键修复 |
| v1.20 | 2026 年 10 月 | 计划移除 |

### 为什么要改？

通过标准化到 Common Expression Language（CEL），Kyverno 显著提升了性能，并与 Kubernetes API server 自身使用的原生校验逻辑保持一致。

对平台团队来说，这意味着要学的语言少了一门，策略即代码的体验也更可预测、更可扩展。

> 💡 **译注**：为什么 Kyverno 要把自己的 DSL（JMESPath）换成 CEL？关键在于「谁来执行、在哪执行」。Kyverno 自研引擎是独立的 admission webhook，策略求值发生在 webhook 进程里；而 CEL 是 Kubernetes API server 内建支持的表达式语言，ValidatingAdmissionPolicy 可以在 API server 内部直接求值。改用 CEL 后，一是求值性能更好、无网络往返；二是策略语义与上游原生机制一致，同一套表达式可以复用于 ValidatingAdmissionPolicy，不必为了「Kyverno 版」和「原生版」维护两份；三是 CEL 有明确的非终止性保证与代价上限，适合准入这种对延迟敏感、绝不能卡死的路径。

### 给策略作者的话

从现在起，我们强烈建议你写的每一条新策略都基于新的 CEL API。今天为新工作选用传统 API，只会给你今年晚些时候的迁移增加工作量。

### 迁移建议

我们理解很多人的存量策略有数百条。为确保平滑过渡，我们提供了完整的资源：

- [迁移指南](https://deploy-preview-1857--kyverno.netlify.app/docs/guides/migration-to-cel)
  我们新的 Migration to CEL 指南提供了旧 `ClusterPolicy` 字段到新等价物的逐项映射（例如把 `validate.pattern` 映射到 `ValidatingPolicy` 的表达式）。
- [新的策略类型](https://deploy-preview-1857--kyverno.netlify.app/docs/policy-types/overview/)
  你现在就可以把规则迁移到专门类型，如 `ValidatingPolicy`、`MutatingPolicy` 与 `GeneratingPolicy`。完整的 v1 API 拆解可以看 Policy Types Overview。

### 供应链安全增强

供应链安全始终是 Kyverno 的核心支柱。

- Cosign v3 支持
  1.17 增加了对最新 Cosign 特性的支持，确保你的镜像校验与不断演进的 Sigstore 生态保持兼容。
- 扩展的 attestation 解析
  在 CEL 策略内反序列化 YAML 与 JSON 字符串的新能力，让校验复杂元数据与 SBOM 变得更容易。

### 可观测性与报告升级

我们改进了 Kyverno 传递策略执行结果的方式：

- 更细粒度的报告控制
  新增的 `--allowedResults` 参数可让你过滤哪些结果（例如只保留 `Fail`）写入报告，从而显著降低大集群中的 ETCD 压力。
- 更强的指标
  CEL 策略的更详细的延迟与执行指标现已默认包含，帮助你监控策略执行这项「隐形」成本。

### 给开发者与集成方

为支撑更广的生态、让集成更容易，我们解耦了核心组件：

- 新的 API 仓库
  基于 CEL 的 API 现在位于独立仓库：[kyverno/api](https://github.com/kyverno/api)。这让在你的 Go 项目里引入 Kyverno 类型显著更轻量。
- Kyverno SDK
  对构建与 Kyverno 交互的自定义控制器或工具的开发者，SDK 项目现在位于 [kyverno/sdk](https://github.com/kyverno/sdk)。

### 快速上手与向后兼容

从 1.16 升级很直接。不过，由于 CEL 策略类型已经进入 v1，我们建议把 manifest 更新到新的 API 版本。Kyverno 会在过渡期内继续支持 v1beta1。

```
helm repo update
helm upgrade --install kyverno kyverno/kyverno -n kyverno --version 3.7.0
```

### 展望：Kyverno 路线图

走过 1.17 这个里程碑之后，我们的重心转向长期可持续性与「Kyverno Platform」体验。目标是让 Kyverno 始终是云原生生态里最易用、性能最好的治理工具。

- 壮大社区
  我们加倍投入对社区的承诺。可以期待更频繁的 office hours、更好的贡献者上手流程，以及一个焕新的目标——让 Kyverno 社区成为 CNCF 里最友好的空间。
- 统一的工具链体验
  这些年来我们做了几个强大的子项目（如 CLI、Policy Reporter 与 Kyverno-Authz）。路线图上的一个重要目标是把这些工具统一成一致的体验，减少碎片化，让整个策略生命周期能从一个入口管理。
- 性能与可扩展性护栏
  随着集群变大，性能变得至关重要。我们正把重心转向严格的自动化性能测试，并将提供更细粒度的吞吐与延迟指标。我们希望给平台工程师他们需要的数据，以准确理解 Kyverno 在高规模生产环境中能承载多少。
- 持续的 UX 改进
  网站重做只是第一步。我们会持续迭代用户界面、文档与错误信息，确保 Kyverno 在设计上「简化」，而不只是名字里有这个词。

### 结语

Kyverno 1.17 是迄今最健壮的版本，把我们原有引擎的灵活性与 CEL 的性能和标准化结合了起来。

但这次发布不只有代码——它关乎完整的用户体验。无论你是在浏览新的策略目录，还是在把数千条 CEL 规则扩到生产，我们希望这个版本让你的 Kubernetes 之旅更顺一些。

非常感谢所有贡献者，是你们让这个版本（以及新网站！）成为现实。

---

## 总结

- **1.17 的分量在「API 稳定」而非「功能新增」**：9 类 CEL 策略 API 一起升到 v1，意味着可以把它写进长期架构，而不是当作实验特性。
- **多租户最后一块拼图补齐**：`NamespacedMutatingPolicy` 与 `NamespacedGeneratingPolicy` 让命名空间所有者不必申请集群级权限就能定义注入与生成逻辑，这在多团队共享集群时直接降低了权限面。
- **废弃时间表要当成硬约束**：v1.18（2026-04）起只收关键修复，v1.20（2026-10）计划移除。存量策略多的团队应该从现在开始按迁移指南逐条映射，而不是等到 v1.19。
- **两个容易被忽略的生产收益**：`--allowedResults` 过滤报告结果可降低大集群 ETCD 压力；CEL 策略的延迟与执行指标默认开启，正好对应策略执行的隐形开销。
- **生态侧的变化**：API 与 SDK 拆到独立仓库（`kyverno/api`、`kyverno/sdk`），自建控制器或工具时引入成本更低。
