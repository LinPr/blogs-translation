# 一次「看不见」的重写：Kubernetes 镜像提升器的现代化

> 原文标题：The Invisible Rewrite: Modernizing the Kubernetes Image Promoter
> 原文链接：https://kubernetes.io/blog/2026/03/17/image-promoter-rewrite/
> 发布日期：2026-03-17
> 原文作者：Sascha Grunert（Red Hat）

---

## 核心要点

- 从 `registry.k8s.io` 拉下来的每个镜像都经过 `kpromo`（promo-tools）提升：跨仓库复制、cosign 签名、向 20+ 区域镜像站点复制签名、生成 SLSA 证明。它挂了，Kubernetes 就发不了版。
- 重写把单体核心拆成 7 个串行阶段（Setup → Plan → Provenance → Validate → Promote → Sign → Attest），净删约 5,000 行（代码量减少 20%），同时新增了 provenance 证明、漏洞扫描、并行读仓库、重试与超时。
- 性能改善是三处叠加的结果：plan 阶段并行读 1,350 个仓库（约 20 分钟 → 约 2 分钟）、两阶段 tag 列表（跳过约 57% 从未签名的镜像，API 调用减半）、复制前先查主仓库（约 17 小时 → 约 15 分钟）。
- 稳定性的关键一步是把「签名」与「签名复制」拆开：过去两者抢同一份限流配额，是生产失败的主因；现在签名复制彻底移出流水线，改为独立的 Prow 周期任务。
- 全程零用户可见变更：`kpromo cip` 参数不变、`post-k8sio-image-promo` Prow 任务照常工作、`kubernetes/k8s.io` 里的提升 manifest 一行没改。
- 分阶段发布救了一次场：v4.2.0 上引擎、v4.3.0 删旧代码，中间出现两个回归（镜像全部显示 "lost"、线程数默认为 0 导致所有 goroutine 阻塞），都在数小时内修复，且始终有回滚路径。

## 导读

这是一次「成功到没人发现」的重构：几周时间重写 Kubernetes 发布流程里最关键、也最少被讨论的一环——镜像提升器 `kpromo`。它管着从 staging 仓库到生产仓库的复制、签名、证明与镜像站点同步，任何 Kubernetes 版本发布都绕不开它。七阶段流水线怎么划分、每一项性能优化省下了多少时间、以及如何在「零用户可见变更」的硬约束下分批上线并处置两个生产回归，都值得逐项看清楚。读完之后你会拿到一套可复用的判断：什么时候该重写、怎么切阶段、以及为什么把「签名」和「签名复制」拆开就能消掉大部分限流失败。

---

你从 `registry.k8s.io` 拉下来的每一个容器镜像，都是经由 [`kpromo`](https://github.com/kubernetes-sigs/promo-tools)——也就是 Kubernetes 镜像提升器——放上去的。它把镜像从 staging 仓库复制到生产仓库，用 [cosign](https://sigstore.dev) 为其签名，把签名复制到 20 多个区域镜像站点，并生成 [SLSA](https://slsa.dev) 来源证明（provenance attestation）。这个工具一旦出问题，就没有任何 Kubernetes 版本能发布。过去几周里，我们把它最核心的部分从头重写了一遍，删掉了 20% 的代码，让它快得多——而没有人察觉到。这正是我们的目标。

## 一段历史

镜像提升器始于 2018 年末，当时是 [Linus Arver](https://github.com/listx) 在 Google 内部的一个项目。目标很简单：把「由 Googler 手动把关、把容器镜像拷进 `k8s.gcr.io`」的流程，替换成社区所有、基于 GitOps 的工作流。推到 staging 仓库，开一个带 YAML manifest 的 PR，评审合入，剩下的事自动化处理。[KEP-1734](https://github.com/kubernetes/enhancements/blob/master/keps/sig-release/1734-k8s-image-promoter/README.md) 把这套方案正式化。

2019 年初，代码迁到 `kubernetes-sigs/k8s-container-image-promoter`，随后快速膨胀。接下来几年里，[Stephen Augustus](https://github.com/justaugustus) 把多个工具（`cip`、`gh2gcs`、`krel promote-images`、`promobot-files`）合并成一个 CLI，名为 `kpromo`；仓库改名为 [`promo-tools`](https://github.com/kubernetes-sigs/promo-tools)。[Adolfo Garcia Veytia（Puerco）](https://github.com/puerco) 加了 cosign 签名与 SBOM 支持，[Tyler Ferrara](https://github.com/tylerferrara) 做了漏洞扫描，[Carlos Panato](https://github.com/cpanato) 让项目一直保持在健康、可发版的状态。42 位贡献者在 60 多个版本里提交了约 3,500 个 commit。

它确实能工作。但到 2025 年，这套代码已经背负了来自多个 SIG 与子项目、长达七年的增量叠加。README 里[说得很直白](https://github.com/kubernetes-sigs/promo-tools/blob/7b6d515b78aadd617c8060a223786f8e57aa061f/README.md#disclaimer)：你会看到重复的代码、多种做着同一件事的手法，以及一堆 TODO。

## 我们需要解决的问题

Kubernetes 核心镜像的生产提升任务经常要跑 30 分钟以上，并且频繁因限流错误失败。核心提升逻辑长成了一个[难以扩展](https://github.com/kubernetes-sigs/promo-tools/issues/1177)、难以测试的巨物，想加 provenance 或漏洞扫描这类新功能都很痛苦。

在 [SIG Release 路线图](https://github.com/kubernetes/sig-release/blob/master/roadmap.md)上，有两项工作已经搁置了一段时间：「重写 artifact 提升器」与「让 artifact 校验更健壮」。我们在 SIG Release 会议与 KubeCon 上讨论过这两项，[项目看板 #171](https://github.com/orgs/kubernetes/projects/171) 上的开放研究 spike 则记录下了推进之前必须回答的八个问题。

> 💡 **译注**：为什么一次「内部工具重写」值得写博客？因为镜像提升器是发布流水线上真正的单点——它同时承担复制、签名、证明、多区域分发四件事，任何一处失败都会阻塞发版，而它又不像 kube-apiserver 那样天天被人盯着。这类基础设施的典型困境是：代码越老越没人敢动，越没人动越老。作者选择先补齐测试与阶段切分、再删旧代码，并严格保持 CLI 与 manifest 兼容，本质上是在用「零外部变更」换取「内部可以自由重构」的许可。

## 用一个 issue 回答全部问题

2026 年 2 月，我们开了 [issue #1701](https://github.com/kubernetes-sigs/promo-tools/issues/1701)（"Rewrite artifact promoter pipeline"），在单个追踪 issue 里回答了全部八个 spike。重写被刻意分阶段推进，使每一步都能被独立评审、合入与验证。我们做了这些事：

**阶段 1：限流**（[#1702](https://github.com/kubernetes-sigs/promo-tools/pull/1702)）。重写限流逻辑，用自适应退避对所有仓库操作做恰当的节流。

**阶段 2：接口**（[#1704](https://github.com/kubernetes-sigs/promo-tools/pull/1704)）。把仓库操作与认证操作收敛到干净的接口之后，使其可以替换、可以独立测试。

**阶段 3：流水线引擎**（[#1705](https://github.com/kubernetes-sigs/promo-tools/pull/1705)）。构建一个流水线引擎，把提升拆成一系列独立阶段来跑，而不是塞在一个大函数里。

**阶段 4：Provenance**（[#1706](https://github.com/kubernetes-sigs/promo-tools/pull/1706)）。为 staging 镜像增加 SLSA provenance 校验。

**阶段 5：扫描器与 SBOM**（[#1709](https://github.com/kubernetes-sigs/promo-tools/pull/1709)）。增加漏洞扫描与 SBOM 支持，并把默认引擎切到新流水线。此时我们切出 [v4.2.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.2.0)，让它在生产里浸泡一段时间再继续。

**阶段 6：把签名与复制拆开**（[#1713](https://github.com/kubernetes-sigs/promo-tools/pull/1713)）。把镜像签名与签名复制拆成各自独立的流水线阶段，消除了导致绝大多数生产失败的限流争用。

**阶段 7：移除旧流水线**（[#1712](https://github.com/kubernetes-sigs/promo-tools/pull/1712)）。把旧代码路径整个删掉。

**阶段 8：移除旧依赖**（[#1716](https://github.com/kubernetes-sigs/promo-tools/pull/1716)）。删掉审计子系统、已废弃的工具与 e2e 测试基础设施。

**阶段 9：删除巨石**（[#1718](https://github.com/kubernetes-sigs/promo-tools/pull/1718)）。移除旧的单体核心及其支撑包。阶段 7 到 9 之间删掉了数千行代码。

每个阶段都是独立发布的。第二天发布的 [v4.3.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.3.0) 里旧代码已彻底清除。

新架构就位之后，一系列后续改进陆续落地：并行读仓库（[#1736](https://github.com/kubernetes-sigs/promo-tools/pull/1736)）、所有网络操作的重试逻辑（[#1742](https://github.com/kubernetes-sigs/promo-tools/pull/1742)）、防止流水线挂死的单请求超时（[#1763](https://github.com/kubernetes-sigs/promo-tools/pull/1763)）、HTTP 连接复用（[#1759](https://github.com/kubernetes-sigs/promo-tools/pull/1759)）、本地仓库集成测试（[#1746](https://github.com/kubernetes-sigs/promo-tools/pull/1746)）、移除已废弃的凭据文件支持（[#1758](https://github.com/kubernetes-sigs/promo-tools/pull/1758)）、改用 cosign 的 OCI API 处理 attestation 并移除已废弃的 SBOM 支持（[#1764](https://github.com/kubernetes-sigs/promo-tools/pull/1764)），以及一个在 [in-toto attestation 框架](https://github.com/in-toto/attestation)注册的专用提升记录 predicate 类型（[#1767](https://github.com/kubernetes-sigs/promo-tools/pull/1767)）。如果没有重写带来的干净分层，这些改动会难得多。[v4.4.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.4.0) 发布了全部改进，并默认开启 provenance 的生成与校验。

## 新流水线

提升流水线现在有七个清晰分离的阶段：

{{< figure src="/images/posts/kubernetes/712-image-promoter-rewrite/01-pipeline.svg" caption="kpromo 的七阶段提升流水线：阶段串行执行，因此每一段都独占完整的限流预算；签名复制不再是流水线的一部分，改由独立的 Prow 周期任务负责。" >}}

| 阶段 | 做什么 |
| --- | --- |
| **Setup** | 校验参数，预热 TUF 缓存。 |
| **Plan** | 解析 manifest，读仓库，算出哪些镜像需要提升。 |
| **Provenance** | 校验 staging 镜像上的 SLSA attestation。 |
| **Validate** | 检查 cosign 签名；dry run 在这里退出。 |
| **Promote** | 服务端复制镜像，保留 digest。 |
| **Sign** | 用 keyless cosign 为提升后的镜像签名。 |
| **Attest** | 用专用的 [in-toto](https://in-toto.io) predicate 类型生成提升 provenance attestation。 |

阶段顺序执行，所以每一段都能独占完整的限流预算，不再有争用。向镜像站点复制签名已不属于这条流水线，而是作为[独立的周期性 Prow 任务](https://prow.k8s.io/?job=ci-k8sio-image-signature-replication)运行。

## 让它变快

架构就位后，我们转向性能。

**并行读仓库**（[#1736](https://github.com/kubernetes-sigs/promo-tools/pull/1736)）：plan 阶段要读 1,350 个仓库。我们把它并行化，plan 阶段从约 20 分钟降到约 2 分钟。

**两阶段 tag 列表**（[#1761](https://github.com/kubernetes-sigs/promo-tools/pull/1761)）：与其在 20 多个镜像站点上检查全部 46,000 个镜像组，我们先只检查源仓库。约 57% 的镜像根本没有签名，因为它们是在签名功能上线之前提升的。这些直接跳过，API 调用量大约减半。

**复制前先查源**（[#1727](https://github.com/kubernetes-sigs/promo-tools/pull/1727)）：在遍历某个镜像的所有镜像站点之前，先检查签名是否已经存在于主仓库。在大多数签名都已复制完毕的稳态下，这把工作量从约 17 小时降到约 15 分钟。

**单请求超时**（[#1763](https://github.com/kubernetes-sigs/promo-tools/pull/1763)）：我们观察到间歇性挂起——一个卡住的连接会把流水线阻塞 9 小时以上。现在每个网络操作都有自己的超时，瞬时失败会自动重试。

**连接复用**（[#1759](https://github.com/kubernetes-sigs/promo-tools/pull/1759)）：我们开始在操作之间复用 HTTP 连接与认证状态，消除了重复的 token 协商。这闭合了一个可追溯到 2023 年的[长期诉求](https://github.com/kubernetes-sigs/promo-tools/issues/842)。

## 用数字说话

下面是这次重写的整体画像。

{{< figure src="/images/posts/kubernetes/712-image-promoter-rewrite/02-before-after.svg" caption="同一个提升任务在重写前后的差异：限流、超时、重试、并发从「散落在单体函数里」变成「由分阶段流水线统一承担」，代码量减少两成而能力增加。" >}}

- 合入 40+ 个 PR，发布 3 个版本（[v4.2.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.2.0)、[v4.3.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.3.0)、[v4.4.0](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.4.0)）
- 新增 10,000+ 行、删除 16,000+ 行，净减少约 5,000 行（代码库缩小 20%）
- 各方面性能大幅提升
- 通过重试逻辑、单请求超时与自适应限流提升了健壮性
- 关闭 19 个长期存在的 issue

代码库缩小了五分之一，却新增了 provenance attestation、流水线引擎、漏洞扫描集成、并行操作、重试逻辑、针对本地仓库的集成测试，以及独立的签名复制模式。

## 用户侧没有任何变化

这是一条硬性要求。`kpromo cip` 命令接受的 flag 相同，读的 YAML manifest 也相同。[`post-k8sio-image-promo`](https://prow.k8s.io/?job=post-k8sio-image-promo) Prow 任务全程照常工作。[kubernetes/k8s.io](https://github.com/kubernetes/k8s.io) 里的提升 manifest 没有任何改动。没有人需要更新自己的工作流或配置。

我们在生产里提前发现了两个回归。其中一个（[#1731](https://github.com/kubernetes-sigs/promo-tools/pull/1731)）导致仓库键不匹配，使每个镜像都显示为 "lost"，结果什么都没被提升。另一个（[#1733](https://github.com/kubernetes-sigs/promo-tools/pull/1733)）把默认线程数设成了 0，阻塞了所有 goroutine。两个都在数小时内修复。分阶段发布策略（v4.2.0 只上新引擎，v4.3.0 才删旧代码）给了我们一条清晰的回滚路径——幸运的是我们没用上。

## 接下来

在所有镜像站点间复制签名，仍然是提升周期中最昂贵的部分。[issue #1762](https://github.com/kubernetes-sigs/promo-tools/issues/1762) 提议彻底消除它：让 [archeio](https://github.com/kubernetes/registry.k8s.io)（`registry.k8s.io` 的重定向服务）把签名 tag 请求路由到单一权威上游，而不是各区域后端。另一个选项是把签名移到更靠近仓库基础设施的位置。两种方案都需要与 SIG Release 和基础设施团队进一步讨论，但任意一种都能让每个提升周期减少数千次 API 调用，并进一步简化代码库。

## 致谢

这个项目是一次跨越七年的社区协作。感谢 [Linus](https://github.com/listx)、[Stephen](https://github.com/justaugustus)、[Adolfo](https://github.com/puerco)、[Carlos](https://github.com/cpanato)、[Ben](https://github.com/BenTheElder)、[Marko](https://github.com/xmudrii)、[Lauri](https://github.com/lasomethingsomething)、[Tyler](https://github.com/tylerferrara)、[Arnaud](https://github.com/ameukam)，以及多年来贡献代码、评审与规划的许多人。SIG Release 与 Release Engineering 社区为这次「每个 Kubernetes 版本都依赖的基础设施」的重写提供了背景、讨论与耐心。

如果你想参与，来 Kubernetes Slack 的 [`#release-management`](https://kubernetes.slack.com/archives/C2C40FMNF) 找我们，或者看看[仓库](https://github.com/kubernetes-sigs/promo-tools)。

---

## 总结

- **重写的判据不是「代码丑」，而是「改不动了」**：7 年、42 位贡献者、60 多个版本的增量叠加，让加一个新能力（provenance、漏洞扫描）的成本高到不可接受——这时重写才划算。
- **拆阶段的顺序有讲究**：先做限流（去掉最痛的失败源），再做接口（让后面每一步都可测），然后才上引擎、加能力，最后才删旧代码。反过来做，等于在流沙上盖楼。
- **性能优化的收益来自「少做事」而非「做得快」**：跳过 57% 没签名的镜像、先查主仓库再遍历镜像站点，都是把无意义的重复请求直接砍掉——这比任何并发调优都有效。
- **限流争用要靠架构拆解，而不是调参**：签名与签名复制抢同一份配额，调大配额只是推迟问题；拆成独立阶段、把复制移出流水线，才是根治。
- **「零用户可见变更」是可以承诺的，但要有回滚路径兜底**：v4.2.0 上引擎、v4.3.0 删旧代码的两步走，让两个生产回归都停在可控范围内。
- 一句话：把一件所有人都依赖、却没人愿意读的代码，重写成一件所有人依赖、而没人需要知道它被重写过的代码。
