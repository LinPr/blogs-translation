# TOC 投票通过：Harbor 晋级 CNCF 孵化阶段

> 原文标题：TOC votes to move Harbor into CNCF incubator
> 原文链接：https://www.cncf.io/blog/2018/11/14/harbor-into-incubator/
> 发布日期：2018-11-14
> 原文作者：James Zabala

---

## 核心要点

- Harbor 2014 年作为一个内部项目起步，2016 年开源，2018 年夏进入 CNCF Sandbox，同年 11 月由 TOC 投票通过晋级 Incubator，前后不到半年。
- 晋级要过的四条硬指标是可核对的：生产使用、健康的维护者团队、持续健康的贡献流，以及 TOC 对提案的评估——文章逐条给出了 Harbor 的对应证据。
- 版本节奏是季度发布一版：2018 年夏发布 v1.6，晋级时 v1.7 即将发布；v1.7 的两项结构性变化是 admin server 并入 core、持久化层收敛到 PostgreSQL + Redis。
- Harbor 的定位不是「另一个镜像仓库」，而是带治理能力的私有 registry：漏洞扫描可阻断拉取、Notary 签名保证来源、LDAP/AD 集成做用户与组级 RBAC、镜像复制做容灾与就近拉取。
- 架构上重活集中在 Core Services（API/UI + 拦截 push/pull 做鉴权与漏洞拦截），底层复用 Docker Distribution v2、PostgreSQL、Redis，外加 Clair 与 Notary。

## 导读

这篇是项目晋级公告，但它顺带把「什么叫一个健康的 CNCF 项目」写成了可核对的清单：有多少生产用户、有几个能合并代码的维护者、贡献流是否持续、治理模型是否落地。对读者的价值有两层：一是了解 Harbor 在 2018 年的真实能力边界（私有 registry + 扫描 + 签名 + 复制），二是看清一个 registry 的内部组件是怎么分工的——谁拦请求、谁存 blob、谁出扫描结论。文章还给出了 v1.7/v1.8 的路线图初稿，其中包括配额、跨站复制、镜像代理缓存与集群化，这几项后来都成了企业选型时的必问项。

---

Harbor 始于 2014 年，最初只是一个不起眼的内部项目，为解决一个简单用例而生：给使用容器的开发者存镜像。当时的云原生图景与今天截然不同，像 Kubernetes 这样的工具才刚见到天日。Harbor 花了几年才成熟到 2016 年可以开源的程度，但对那些想找一个可靠容器镜像仓库方案的个人与组织来说，这个项目是一股新鲜空气。基于早期用户基数的强劲增长，我们确信 Harbor 解决的是关键用例。

2018 年夏天 Harbor 被接纳进 [Cloud Native Sandbox](https://landscape.cncf.io/?cncf=sandbox) 时，我们无比兴奋。虽然到那时 Harbor 已经开源了几年，但拥有一个厂商中立的「家」立刻对项目产生了影响——社区渠道的参与度与 GitHub 活跃度都上升了。

加入 Sandbox 之后，我们立即着手处理很多事：偿还一部分技术债务、完全基于社区反馈制定路线图、把长期为 Harbor 做贡献的其它组织的开发者纳入贡献者队伍。我们还启动了双周社区电话会议，直接听 Harbor 用户说哪些做得好、哪些不好。最后，我们通过了项目治理模型，定义了项目在各个层级如何运作。

考虑到 Harbor 在大小组织里已经拥有庞大的全球用户基数，提议项目成熟到 CNCF Incubator 是自然的下一步。晋级孵化的流程定义在[这里](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。要被考虑，项目必须先证明某些成长与成熟特征：

- **生产使用**：必须有用户把项目部署到生产环境，并依赖它的功能满足业务需求。过去几年我们一直与若干大型组织在 Harbor 上紧密合作，所以：达成！
- **健康的维护者团队**：团队中必须有足够数量的成员能够批准并接受社区对项目的新贡献。我们有多位创立项目并持续全职投入的维护者，此外还有新维护者加入：达成！
- **健康的贡献流**：项目必须有持续不断的新功能与代码被提交并接受到代码库中。Harbor 于 2018 年夏天发布 v1.6，v1.7 即将发布：达成！
- CNCF 技术监督委员会（TOC）评估了 Harbor 团队的提案，认定我们满足了全部要求。能与 gRPC、Fluentd、Envoy、Jaeger、Rook、NATS 等广受尊敬的孵化项目为伍，我们既深感谦卑，也倍感荣幸。

> 💡 **译注**：这四条指标值得单独记住，因为它们解释了 CNCF 晋级评审为什么看起来「很快」——评审不是重新评估技术优劣，而是核对三类可观测证据：有人在生产用（需求侧）、有人能合并代码（供给侧的可持续性）、贡献流没有断（供给侧的活跃度）。这也解释了为什么很多技术很强的项目卡在 Sandbox 很久：不是代码不够好，而是维护者集中在同一家公司、或者半年没有外部贡献。对使用者的实践含义是：选型时看一个项目能不能长期活下去，直接去看它的维护者分布与近半年的提交者列表，比看 star 数有用得多。

## Harbor 到底是什么

Harbor 是一个开源的云原生 registry，用来存储、签名容器镜像，并对镜像做漏洞扫描。

Harbor 通过提供信任、合规、性能与互操作性来解决常见难题。它填补了一个空白：那些无法使用公有或云端 registry、或者希望在多云之间保持一致体验的组织与应用。

Harbor 覆盖以下常见用例：

- **本地容器 registry**：希望把敏感的生产镜像托管在本地数据中心的组织，可以用 Harbor 做到。
- **漏洞扫描**：组织可以在镜像用于生产之前扫描它。扫描不通过的镜像可以被阻止拉取。
- **镜像签名**：镜像可以通过 Notary 签名，以确保来源可追溯。
- **基于角色的访问控制**：与 LDAP（以及 AD）集成，提供用户级与组级权限。
- **镜像复制**：生产镜像可以复制到不同的 Harbor 节点，从而提供容灾、负载均衡，以及把镜像复制到不同地域以获得更快拉取速度的能力。

> 💡 **译注**：「扫描不通过就阻止拉取」这条是 Harbor 与「纯 registry」最本质的区别，也是它需要自己实现一套认证代理逻辑的原因。Docker Distribution 本身只认 token，不理解「这个镜像有没有高危 CVE」；Harbor 因此在 Core Services 里拦截 pull 请求，先查扫描结果再决定放行还是拒绝。这个设计带来一个运维上必须注意的后果：**扫描是异步的**，刚 push 完的镜像在被扫描之前通常处于「未扫描」状态，此时是否放行取决于策略配置。如果策略设为「未扫描即拒绝」，新镜像会有一段不可用的窗口；如果设为放行，就存在漏洞镜像被短暂拉走的风险。这就是为什么生产上常见做法是「push 到 staging 项目 → 扫描通过 → 再复制到生产项目」。

## 架构

「Harbor 技术栈」由多个第三方组件构成，包括 nginx、Docker Distribution v2、Redis 与 PostgreSQL。Harbor 还依赖 Clair 做漏洞扫描，依赖 Notary 做镜像签名。

下图是这些组件的连接关系——重活集中在 Core Services，其余组件各司其职：

{{< figure src="/images/posts/cncf/035-harbor-into-incubator/01-components.svg" caption="Harbor 的组件分工：Core Services 是唯一收口 API/UI 与鉴权的地方，Distribution 只管 blob，PostgreSQL/Redis 存元数据与缓存，Clair 与 Notary 分别负责扫描与签名。" >}}

图中蓝色的 Harbor 自有组件是项目的心脏，承担 Harbor 里大部分重活：

- **Core Services** 提供 API 与 UI 接口。它拦截 docker push / pull，用来做基于角色的访问控制，并阻止有漏洞的镜像被拉取、进而被用于生产（这些都可配置）。
- **Admin service** 在 v1.7 中被逐步淘汰，其特性与功能合并进 core service。
- **Job Service** 负责运行后台任务（例如复制、一次性或周期性漏洞扫描等）。任务由 core service 提交，在 job service 组件中执行。

目前 Harbor 既通过 docker-compose 的服务定义打包，也通过 Helm chart 打包。

下图是一次 `docker push` 经过的路径——注意鉴权发生在 Core 而不是 Distribution：

{{< figure src="/images/posts/cncf/035-harbor-into-incubator/02-push-path.svg" caption="push 的路径：nginx 反代到 Core 完成鉴权，blob 由 Distribution 落盘，Clair 异步扫描并把结果回写，后续 pull 时由 Core 依据结果决定放行或阻断。" >}}

## 想了解更多？

了解 Harbor 的最佳方式是：

- 官网：<https://goharbor.io/>
- Harbor 的 CNCF webinar：<https://www.cncf.io/event/webinar-harbor/>
  - 幻灯片：https://drive.google.com/file/d/1F6nvZhtw6-bgwdlySXLq3OIvlC6f6Vvb/view?usp=sharing

## 社区统计与图表

2018 年全年，Harbor 的社区成长保持了上升轨迹。这些数据展示了被接纳进 Cloud Native Sandbox 前后持续的增长。

## 我们当前的位置

Harbor 既成熟、也已达生产就绪。我们知道有数十家大型组织在生产中使用 Harbor，其中至少有一家在向数万个计算节点提供数百万个容器镜像。构成 Harbor 整体架构的各个组件都在真实部署中经过了实战检验。

Harbor 是 API 驱动的，已被多家厂商与公司用在其定制的 SaaS 与本地部署产品中。无论你面对的是面向客户的 SaaS 还是内部的开发流水线，把 Harbor 集成进你的环境都很容易。

Harbor 团队力争每季度发布一版。我们正在做第八个大版本 v1.7，即将发布。仅在过去两个版本里，我们就在实现长期目标上取得了明显进展：

- 原生支持 Helm chart
- 初步支持通过 Helm chart 部署 Harbor
- 重构持久化层，现在只依赖 PostgreSQL 与 Redis——这有助于我们达成高可用目标
- 增加标签（label），并支持基于标签的复制过滤
- 改进 RBAC，包括基于 LDAP 组的访问控制
- 架构简化（即把 admin server 组件的职责合并进 core 组件）

## 我们要去哪里

这是有趣的部分。🙂

Harbor 是一个活跃的社区：既有使用 Harbor 并公开分享经验的人，也有报告问题、回答问题的人，还有泡在 Slack 社区里的人，以及在 GitHub 上改进代码与文档的人。GitHub issue 上经常出现丰富而令人兴奋的想法，我们对此深感幸运。

我们还在制定 v1.8 的路线图，但以下是我们正在**考虑**、可能会在**未来某个时候**落地的主要特性（时间待定，欢迎贡献！）：

- **配额**：系统级与项目级配额；网络配额；带宽配额；用户配额等。
- **复制**：向非 Harbor 节点复制的能力。
- **镜像代理与缓存**：一次 docker pull 会把请求代理出去，比如打到 Docker Hub，然后先扫描镜像再交付给开发者。另一种方式是预缓存镜像，并阻断不满足漏洞要求的镜像。
- **一键升级与回滚**。
- **集群化**：Harbor 节点应当能组成集群，复制元数据（用户、RBAC 与系统配置、漏洞扫描结果等）。广域集群是延伸目标。
- **BitTorrent 支撑的存储**：镜像通过 BT 协议透明传输。
- **改进多租户**：提供额外的多租户结构（系统 → 租户 → 项目）。

请随时通过 GitHub 分享你的功能清单；开一个 issue 说出你的想法就行。我们会记录社区想要的东西，并依据需求度排优先级。

## 如何参与

参与 Harbor 很简单。第一步：别害羞。我们是一群友善的人，在做一件令人兴奋的开源项目。

门槛最低的入口是[加入我们的 Slack](https://goharbor.io/community/)。提问、给反馈、请求帮助、分享你关于改进项目的想法，或者只是打个招呼！

我们喜欢 GitHub issue 与 pull request。如果你觉得某处可以改进，告诉我们。如果你想花几分钟自己动手修点东西——文档、代码、错误信息，随便什么——欢迎开 PR。我们之前已经[讨论过如何贡献](https://goharbor.io/blog/contributing/)，所以别害羞。如果你在 PR 流程上需要帮助，最快的答复方式大概是在 Slack 上找我们。

GitHub 上见！

## 总结

- 晋级依据是治理与社区成熟度，不是功能多少；四条指标（生产使用 / 维护者 / 贡献流 / TOC 评估）可以提前自查。
- Harbor 的能力边界是「私有 registry + 治理」：扫描、签名、RBAC、复制四件事，缺其中任何一件的组织才真正需要它，只用公有 registry 就够的场景不必引入。
- 架构上的关键事实是「鉴权在 Core、存储在 Distribution、扫描在 Clair」，三者异步，所以漏洞策略配置会直接影响新镜像的可用窗口。
- v1.7 把 admin server 并入 core、持久化收敛到 PostgreSQL + Redis，是奔向高可用与集群化的前置改造——这也是 v1.8 集群化目标的基础。
- 容易踩的坑是把「扫描」当成「阻断」：扫描是异步的，策略才是决定放不放行的东西；把策略与复制流程一起设计，比事后补规则省事得多。
