# KitOps 1.0 发布——已在生产环境验证，并申请加入 CNCF

> 原文标题：KitOps 1.0 release—proven in production and looking to CNCF
> 原文链接：https://www.cncf.io/blog/2025/01/31/kitops-1-0-release-proven-in-production-and-looking-to-cncf/
> 发布日期：2025-01-31

---

## 核心要点

- KitOps 发布 **1.0** 版本，核心功能已全部交付并经过生产验证；项目已提交给 **CNCF Sandbox**。
- 核心资产是一种基于 **OCI artifact** 标准的标准化制品 **ModelKit**，用来打包 AI/ML 的模型、代码与配置。
- 1.0 新增两条关键命令：`kit import` 可直接从 **Hugging Face** 仓库生成 ModelKit，`kit init` 会自动扫描目录并生成 **Kitfile** 打包配方。
- 配套工具链覆盖三类角色：CLI `kit`、CI 侧的 [GitHub Action](https://github.com/jozu-ai/gh-kit-setup) 与 [Dagger 模块](https://github.com/jozu-ai/daggerverse)、数据科学家侧的 [PyKitOps](https://github.com/jozu-ai/pykitops) 与 [MLflow 插件](https://github.com/jozu-ai/mlflow-jozu-plugin)。
- 上线以来安装量超过 **45,000** 次，用户包括业务遍布全球的私有企业与对安全敏感的公共部门开发团队。
- 采用路径的关键优势是不引入新基础设施：直接复用现有 OCI registry 的鉴权、访问控制与审计链路。

## 导读

AI/ML 项目的交付长期卡在一个尴尬位置：代码可以用 Git 管，镜像可以推到 registry，但「模型权重 + 推理代码 + 数据集配置 + 提示词」这一整包东西没有公认的打包格式，结果就是靠 `scp`、共享盘或手写脚本传递，版本对不上、来源无法审计。KitOps 的做法是把这一包定义成 OCI artifact——也就是让模型制品和容器镜像住在同一个仓库、走同一套权限体系。这篇 1.0 发布文交代了工具的边界、新增的两条命令，以及它在真实企业里为什么能被接进既有流水线。

---

KitOps 项目的维护者与贡献者们很高兴地宣布 KitOps 1.0 版本发布。Jozu 在观察到 AI/ML 打包与版本管理碎片化带来的显著挑战之后，发起了 KitOps 项目。KitOps 已提交给 CNCF Sandbox，它是一个开源打包与版本管理方案，为在各种计算环境中实现速度、安全与一致性而设计。该工具用广泛接受的 OCI 标准，为 AI/ML 从业者提供一种名为 **ModelKit** 的标准化 OCI 制品，使组织能够有效地管理、保护与审计 AI/ML 项目。

KitOps 有一个宏大的目标：加强数据科学家、应用开发者与 SRE 之间的协作。因此我们围绕 ModelKit 构建了服务于这三类角色的工具。KitOps 发布名为 `kit` 的 CLI，可用于桌面、流水线以及被其他工具集成。我们还发布了一个 [GitHub Action](https://github.com/jozu-ai/gh-kit-setup) 和一个 [Dagger 模块](https://github.com/jozu-ai/daggerverse)，供 AI/ML 工作流使用。对数据科学家而言，[PyKitOps](https://github.com/jozu-ai/pykitops) 库与新的 [MLflow 插件](https://github.com/jozu-ai/mlflow-jozu-plugin) 提供了一条顺畅的机制，把他们的工作以 ModelKit 的形式分享到任意自选的 OCI registry。

> 💡 **译注**：为什么选 OCI 而不是再造一个包格式？因为企业里已经有镜像仓库这套成熟设施：TLS、基于 token 的鉴权、按仓库粒度的 RBAC、不可变 tag、GC 与复制策略、镜像扫描、审计日志。把模型塞进 OCI artifact 意味着这些能力全部免费复用，无需为「模型仓库」单独采购一套系统，也不必新建集群——这正是下文说「不强制迁移」的技术底牌。

自发布以来，KitOps 已被安装超过 45,000 次，并被业务遍布全球的私有企业以及注重安全的公共部门开发团队用于生产环境。

## 1.0 新特性：导入 Hugging Face 或自动生成 ModelKit

KitOps 的一个常见用例，是从 Hugging Face 这类第三方来源，为内部使用组装一套安全、经过筛选的基础模型集合。为了让这件事更简单，`kit` CLI 现在包含一个全新的 import 命令。把它指向一个 Hugging Face 仓库，转瞬之间——它就生成了一个可以从你的企业 OCI registry 直接提供的 ModelKit。

但你最喜欢的模型并不总是托管在 Hugging Face 上。新的 `kit init` 命令会自动扫描一个目录并生成 Kitfile 配方。Kitfile 指示 CLI 具体如何把一切打包成 ModelKit，让你能在几分钟内安全地与团队其他成员分享 AI/ML 项目。

下图示意 ModelKit 从声明到分发的完整链路：

{{< figure src="/images/posts/cncf/1110-kitops-1-0-release-proven-in-production-and-looking-to-cncf/01-modelkit-flow.svg"
    caption="ModelKit 打包与分发链路：Kitfile 声明内容，kit pack 生成 OCI artifact 推入企业 registry，运行侧 kit unpack 还原，全程复用仓库鉴权与审计。" >}}

这次 1.0 发布不只是功能与版本号的变动，它是一种表态。KitOps 承诺交付的核心功能已经完成，并经过生产验证。社区反复打磨这些接口，直到它们足以承载重型生产使用。

这个版本说明 KitOps 不只是一个好点子，它是当今企业 AI/ML 团队的关键工具。

## 致早期采用者的感谢

我们要为早期采用者以及围绕项目聚集起来的社区送上热烈的掌声。KitOps 从全球各地、不同行业的用户反馈中获益良多。早期采用者发现，KitOps 与既有基础设施的集成非常轻松——不需要新集群，没有隐藏的订阅费用，也不强制迁移到当下最时髦的云。能够利用 OCI registry 已有的安全、访问控制与审计链路，这一点是真正的变革，对于那些在意数据安全的组织，以及需要严密来源追溯与证明措施的受监管行业尤其如此。

在我们庆祝 KitOps 旅程中这一里程碑之际，我们邀请你今天下载 [KitOps 1.0](https://kitops.ml)，并直接把它接入你的 AI/ML 开发流水线。我们欢迎新的贡献者——无论你是爱挑刺的人、梦想家还是写代码的人，都来帮助塑造我们共同的愿景。去看看 GitHub 仓库、开一个 issue，或者加入我们的 Discord 社区说出你的想法。让我们一起把 KitOps 推向它应得的未来。

---

## 总结

- **它解决的是「交付单元」问题，不是训练问题**：ModelKit 让「模型 + 代码 + 配置」成为一个可寻址、可签名、可回溯版本的单一制品，而不是散落的几个目录。
- **1.0 的实质进展在入口处**：`kit import` 打通 Hugging Face 这个事实上的模型来源，`kit init` 把「从零写 Kitfile」降级成「扫一遍目录」，这两条命令决定了新用户是否会在前十分钟放弃。
- **对企业最有说服力的是「不新增基础设施」**：模型制品和容器镜像共用同一套 registry，意味着采购、合规、运维三方面都不用开会。
- **45,000 次安装与「受监管行业在用」是当前能拿到的最硬信号**；但文中没有给出性能数据、制品体积上限或并发拉取的实测值，评估时需自行验证。
- **项目仍处在 CNCF Sandbox 阶段**：治理与长期中立性还在早期，重度依赖前应关注其毕业路径与维护者结构，而不只是功能清单。
- 一句话概括：KitOps 把「怎么把模型交给别人」这个长期靠口口相传的问题，收编进了 OCI 这个已有共识里。
