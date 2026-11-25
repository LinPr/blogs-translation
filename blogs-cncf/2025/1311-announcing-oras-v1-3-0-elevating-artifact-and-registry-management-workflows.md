# 发布 ORAS v1.3.0：让制品与镜像仓库管理流程更进一步

> 原文标题：Announcing ORAS v1.3.0: Elevating artifact and registry management workflows
> 原文链接：https://www.cncf.io/blog/2025/10/06/announcing-oras-v1-3-0-elevating-artifact-and-registry-management-workflows/
> 发布日期：2025-10-06
> 原文作者：Feynman Zhou

---

## 核心要点

- ORAS CLI v1.3.0 引入三项主要新能力：仓库与制品的可移植备份/恢复、多平台镜像与制品管理、面向脚本与流水线的结构化输出。
- 新增 `oras backup` 与 `oras restore`，可把仓库内容导出为 OCI image layout（本地目录或 tarball）快照，并恢复到任意 registry，manifest、可选 tag 与 referrer 一并保留。
- 新增 `oras manifest index create` / `oras manifest index update`，可在本地与 registry 之间组装、更新、分发并标注多架构镜像与制品。
- `--format`（`json` / `tree` / `table` / `go-template`）与 `--template` 让 push、pull、attach、discover、manifest fetch 等命令产出机器可用输出，还支持 Sprig 模板函数。
- 此外 ORAS 现已完全符合 OCI distribution-spec v1.1.1；`oras attach`、`oras pull --include-subject` 转为 Stable，`oras resolve` 从 Experimental 进入 Preview。

## 导读

ORAS 是一个把 OCI registry 当作通用制品仓库来用的 CLI 工具，v1.3.0 是这个项目一次偏「工程化」的版本升级：它没有改协议，而是把 registry 从「能存镜像」推进到「能像数据库一样备份、迁移、批量分发和自动化」。这篇文章按三大特性逐项说明——备份恢复解决的是灾难恢复与跨环境搬运，多平台 index 解决的是异构制品分发，结构化输出解决的是把 ORAS 塞进 CI/CD 而不靠解析人眼看的文本。如果你正在用 registry 存 SBOM、签名或 Terraform 模块，这个版本的三个能力几乎都能直接落到现有流程里。

---

ORAS 社区非常高兴地宣布 ORAS CLI v1.3.0 发布——这是一个充满稳定性改进与开创性能力的版本。除了强化既有功能，本次发布还带来了三项旨在改进制品与仓库管理流程的重要新特性：

- 仓库与制品的可移植备份与恢复
- 多平台镜像与制品管理
- 面向脚本与流水线的丰富格式化输出

此外，ORAS 现已完全符合 OCI distribution-spec v1.1.1。

### 你所在 registry 的安全网：可移植备份与恢复

借助 `oras backup` 与 `oras restore`，ORAS 现在可以把 registry 内容以快照形式保存到本地目录或 tarball（OCI image layout 格式），并恢复到任意 registry。所有 manifest，连同可选的 tag 与 referrer，都会被包含在备份里。

典型场景包括：

- **隔离环境（air-gapped）：** 在隔离或高安全要求环境中运营的组织，可以用 `oras backup` 把制品从 registry 导出到本地文件系统，再用 `oras restore` 导入到访问受限的内部 registry。
- **灾难恢复与审计归档：** 定期对仓库做快照并存放到异地。遇到误删、故障，或者需要为合规审计长期保留时，`oras restore` 可以快速恢复完整的仓库内容。
- **registry 迁移：** 从一个容器 registry 供应商换到另一个时，这些命令能完成整仓导出，保留 tag、manifest、layer 与 referrer。
- **合规与供应链安全：** 连同供应链制品一起备份和恢复镜像，例如 SBOM、签名与漏洞扫描报告。
- **仓库复制或晋级：** 借助一个中间备份文件，把制品从 dev 可靠地搬到 staging、再到 production registry。

细节请参阅用户指南《Backup and Restore of OCI Artifacts, Images, and Repositories》。

{{< figure src="/images/posts/cncf/1311-announcing-oras-v1-3-0-elevating-artifact-and-registry-management-workflows/01-backup-restore.svg"
    caption="oras backup 把 registry 内容落成本地 OCI image layout 快照，oras restore 再推送到目标 registry；因为中间产物是标准格式，所以跨供应商、跨隔离环境搬运时不需要额外转换。" >}}

### 多平台镜像与制品管理

多平台镜像在 IoT 与边缘计算中很常见，尤其是在异构部署场景。此外，OpenTofu 或 Terraform 模块经常按平台打包成制品，并以多平台制品的形式存放在 OCI registry 里。多亏社区伙伴 OpenTofu，多平台制品管理在 v1.3.0 中正式引入。

借助 `oras manifest index create` 与 `oras manifest index update`，你可以轻松地在本地环境与 registry 之间组装、更新、分发并标注多架构镜像与制品。

细节请参阅用户指南《Create and Manage Multi-architecture Artifacts》。

{{< figure src="/images/posts/cncf/1311-announcing-oras-v1-3-0-elevating-artifact-and-registry-management-workflows/02-manifest-index.svg"
    caption="一个 index manifest 指向各平台的 manifest，客户端按自身平台选择其中一项拉取；push 时 index 作为整体分发，这正是异构 IoT/边缘集群与平台专用模块制品需要的分发模型。" >}}

### 支持脚本与自动化：格式化输出

在自动化流水线里，「人能读」和「机器能用」的输出之间的差别可能是致命的。

本次发布让用户可以用 `--format` 标志把元数据输出成结构化数据（例如 JSON），并可选用 `--template` 标志配合 Go 模板语言。该能力已覆盖 `pull`、`push`、`attach`、`discover`、`manifest fetch` 等命令，支持 JSON、Go 模板、tree、table 等格式。你甚至可以用 Sprig 模板函数做计算。

- 用 `--format <DATA_FORMAT>` 把 ORAS 命令的输出转成多种格式，包括美化后的 JSON、tree、table 视图与 Go 模板（`--format json|tree|table|go-template=GO_TEMPLATE`）。
- 用 `--template GO_TEMPLATE`，基于所选的数据格式，用 Go 模板对输出做计算与加工。

格式化输出把 ORAS 从一个简单的终端工具，变成了一个 DevOps 友好、可集成的开发者工具。细节请参阅用户指南《Formatted Output》。

### 稳定性与体验打磨

本次发布还包含一批提升整体稳定性与用户体验的改进。

- **特性稳定性晋级：** `oras attach`、`oras pull --include-subject` 等已转为 Stable。`oras resolve` 从 Experimental 进入 Preview。
- **Discover 体验：** `oras discover` 现在默认递归展示 referrer。最大递归深度可通过 `--depth` 标志控制。
- **Loong64 支持：** 现在提供更多平台选项，包括 `loong64`。
- **开发者体验：** 错误信息与调试日志更清晰，文档也有大量更新。

### 这个版本为什么重要

无论你是想备份与恢复整个 registry、发布多架构制品包，还是把 ORAS 集成进 CI/CD 流水线，v1.3.0 都提供了你需要的工具与端到端制品管理方案。

- **平台团队** 获得了可靠的灾难恢复与迁移工具。
- **DevOps 工程师** 受益于面向异构基础设施的多架构灵活性。
- **CI/CD 与平台构建者** 可以用结构化数据输出来构建可靠、可脚本化的工作流。
- **维护者** 可以交付更安全、更干净、更面向未来的制品工作流。

本次发布还包含若干缺陷修复与一项被废弃的特性。详细变更记录请见 [ORAS v1.3.0 Release Notes]。

> 💡 **译注**：为什么「备份产物是标准 OCI image layout」这件事值得单独强调？如果备份是 ORAS 私有的归档格式，那么恢复就只能依赖 ORAS 自己，灾难恢复的可靠性等于把赌注押在单一工具上。而 OCI image layout 是一个可被 `skopeo`、`crane`、`docker load` 等工具直接读取的目录结构，这意味着即使 ORAS 不可用，运维仍能手工从备份里取出 manifest 与 layer——备份格式的「非专有性」本身就是灾难恢复方案的一部分。

### 感谢所有贡献者

感谢为 ORAS v1.3.0 做出贡献的现有维护者 [@Wwwsylvia](https://github.com/Wwwsylvia)、[@TerryHowe](https://github.com/TerryHowe)、[@FeynmanZhou](https://github.com/FeynmanZhou)、[@shizhMSFT](https://github.com/shizhMSFT)、[@sabre1041](https://github.com/sabre1041)、[@sajayantony](https://github.com/sajayantony)、[@qweeah](https://github.com/qweeah)，以及新贡献者 🎉 [@bcho](https://github.com/bcho)、[@njucjc](https://github.com/njucjc)、[@nmiyake](https://github.com/nmiyake)、[@mauriciovasquezbernal](https://github.com/mauriciovasquezbernal)、[@Horiodino](https://github.com/Horiodino)、[@chrisguitarguy](https://github.com/chrisguitarguy)、[@kysucix](https://github.com/kysucix)、[@RohanMishra315](https://github.com/RohanMishra315)、[@apparentlymart](https://github.com/apparentlymart)、[@tanyabhatnagar](https://github.com/tanyabhatnagar)、[@amazingfate](https://github.com/amazingfate) 🚀。

你可以按安装指南装上 ORAS v1.3.0 自己试一下。终端用户的反馈对任何开源项目都至关重要——遇到问题或有建议，欢迎提 issue。想和社区交流，可以加入 CNCF Slack 的 `#oras` 频道找我们。

---

## 总结

- **三条主线对应三类痛点**：备份恢复面向灾难恢复与 registry 迁移，多平台 index 面向异构制品分发，格式化输出面向 CI/CD 集成——它们共同把 registry 从「镜像存储」推向「通用制品仓库」。
- **备份的价值在格式而非命令**：快照使用标准 OCI image layout，意味着即使脱离 ORAS 也能被其他 OCI 工具读取，这是备份可信度的关键。
- **多平台能力来自社区需求**：OpenTofu 的模块制品按平台打包这一用法，直接促成了 `oras manifest index` 系列命令的落地。
- **脚本化的关键是「别解析人类输出」**：`--format json|tree|table|go-template` 加 `--template`，让 ORAS 能出现在流水线里而不靠 grep 文本。
- **升级前的检查点**：`oras resolve` 仍是 Preview、`oras discover` 的默认递归行为已改变、并有一项特性被废弃——把它们纳入升级验证清单，避免流水线行为漂移。
- **一句话**：v1.3.0 没有改协议，改的是「ORAS 能不能被当成生产基础设施来用」。