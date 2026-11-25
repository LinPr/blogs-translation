# 供应链安全项目 in-toto 进入 CNCF 孵化器

> 原文标题：Supply chain security project in-toto moves to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2022/03/10/supply-chain-security-project-in-toto-moves-to-the-cncf-incubator/
> 发布日期：2022-03-10

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，in-toto 成为 CNCF 孵化项目，从 2019 年进入 Sandbox 算起走了约三年。
- in-toto 解决的是「软件供应链里到底发生了什么、是否符合策略」：库负责采集链路动作，使用方发布可验证的策略，在部署或安装前校验。
- 项目 2015 年由纽约大学 Tandon 工学院 Secure Systems Lab 创建；加入 Sandbox 后聚集了来自 16 个以上组织的 132 名以上贡献者，现有 8 名来自 5 个组织的维护者与 approver。
- 生产采用方包括 Datadog、Google Grafeas、Kubesec.io、rebuilderd、SolarWinds、Sigstore 的 Cosign；in-toto 是 Sigstore 上第二常用的机制。
- 它是首个走完 CNCF TAG Security 安全评估的项目；面向 1.0 之后的新特性包括证据采集时的类型追踪、对 SLSA 证明的原生支持、更简单的策略语言。
- 当前指标：500+ GitHub Stars、700 个 pull request、194 个 issue、45 名贡献者、32 次发布——注意这些数字与文中「132 Contributors」口径不同（后者来自 DevStats，统计所有交互者）。

## 导读

这是一则项目晋级公告，但比一般的「恭喜晋级」信息量更大：它用几句话把 in-toto 的机制讲清楚了——采集供应链动作、用策略校验、在部署前验证。文章还给出了具体的生产采用清单，从 Datadog 的 agent 发布管线到 SolarWinds 在 SUNBURST 事件后的重建，这些案例能帮读者判断这项技术到底解决什么层级的威胁。读完你会知道 in-toto 与 Sigstore、SLSA 的关系，以及它为什么先于同类项目做完了安全评估。

---

CNCF [技术监督委员会](https://github.com/cncf/toc)（TOC）已投票通过，接纳 in-toto 为 CNCF 孵化项目。

in-toto 是一个通过采集与校验相关数据来保护软件供应链的框架。它的做法是：让库能够采集软件供应链动作的信息，同时允许软件使用方和项目管理者发布关于供应链实践的*策略*（policy），这些策略可以在部署或安装软件之前被校验。简而言之，它帮助记录*软件供应链中发生了什么*，并确保*这一切是按既定策略发生的*。

in-toto 项目由纽约大学 Tandon 工学院 Secure Systems Lab 于 2015 年创建。此后它不断演进，以更好地适配不同软件生态中的实践，并更好地与其他云技术集成，比如 SPIFFE 和 SPIRE。一条链的强度只取决于它最弱的一环，因此项目保持着足够的可塑性，以保护软件供应链的每个环节——从源代码一直到 Kubernetes 集群的准入，乃至更远。

> 💡 **译注**：为什么「策略」要由使用方发布，而不是由构建方自证？如果构建方能自己声明「我做了什么」，那它被攻破时完全可以声明一份好看的记录。in-toto 的设计把信任拆成两半：构建过程产生*签名过的链接文件*（link metadata），而「应该有哪些步骤、每步由谁执行」这条策略由下游的使用方持有。校验方拿两者比对，构建方就无法单方面伪造合规——这正是它与单纯签一个产物哈希的区别。

「供应链安全是当今软件生态面临的最大挑战之一，」CNCF TOC 成员、项目赞助人 Justin Cormack 说。「一条典型的软件供应链由多个步骤『串』在一起，包括编写、测试、打包和分发软件。步骤越多，组织可能暴露的弱点就越多。in-toto 通过提供安全可信的方式来表示并证明云原生流水线内的所有操作，从而解决这个问题。我们看到了社区对此的强力支持。」

自 2019 年加入 CNCF Sandbox 以来，in-toto 已吸引来自 16 个以上不同组织的 [132 名以上贡献者](https://intoto.devstats.cncf.io/d/18/overall-project-statistics-table?orgId=1)，目前有来自 5 个组织的 8 名维护者与 approver。

过去三年，in-toto 团队专注于通过增加或修改功能来达成稳定性，包括对 SPIFFE 的支持、更具表达力的证据采集，以及 Rust 等不同语言的实现。项目也被集成进 Reproducible Builds 和 Sigstore 等关键的安全应用中。

in-toto 已在多家组织的生产环境中被采用，包括 [Datadog](https://github.com/datadog/datadog-agent)、[Google Grafeas](https://github.com/grafeas/grafeas/blob/c188e86dabdab1e99f05772aee40940b1ca6e6e2/proto/v1beta1/intoto.proto)、[Kubesec.io](https://kubesec.io)、rebuilderd、SolarWinds、Sigstore 的 [Cosign](https://github.com/sigstore/cosign/blob/main/specs/COSIGN_PREDICATE_SPEC.md) 等。Datadog 用它来保护其[发布管线](https://www.datadoghq.com/blog/engineering/secure-publication-of-datadog-agent-integrations-with-tuf-and-in-toto/)；SolarWinds 用它来避免再次发生 2019 年 SUNBURST 攻击那种规模的失陷。此外，rebuilderd 等项目产出 in-toto 证明（attestation），以支持可加密验证的构建可复现性检查。最后，Sigstore 中的 cosign 等项目把 in-toto 作为底层技术，用来证明各种供应链动作。事实上，in-toto 是 sigstore 上[第二常用的机制](https://blog.sigstore.dev/celebrating-1-000-000-entries-in-rekor-1950b7c150df)。

in-toto 也是首个走完 CNCF TAG Security 安全评估的项目。

**重要里程碑：**

- 500+ GitHub Stars
- 700 个 pull request
- 194 个 issue
- 45 名贡献者
- 32 次发布

「过去几年，我们看到软件供应链攻击的频率和严重程度都在上升，甚至白宫最近也发布了行政命令，」云原生计算基金会 CTO Chris Aniszczyk 说。「我们很高兴能有一个在供应链安全领域提供创新的项目，也期待看到社区间的协作，继续让云原生生态更安全。」

自 2020 年发布 1.0 以来，in-toto 专注于为既有集成提供稳定性。接下来一年，团队计划加入令人期待的新功能，包括在证据采集中支持更具表达力的类型追踪、对 SLSA 证明处理的更好原生支持、更简单的策略语言，以及一组「最佳供应链实践」策略，以降低希望保护自身供应链的项目的采用门槛。更多内容见项目[路线图](https://github.com/in-toto/docs/blob/master/ROADMAP.md)。

作为 CNCF 托管的项目，in-toto 隶属于一个与其技术利益一致的中立基金会，同时也隶属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。in-toto 加入了以下孵化技术之列：Argo、Buildpacks、Chaos Mesh、CIlium、CloudEvents、CNI、Contour、Cortex、CRI-O、Crossplane、Dapr、Dragonfly、emissary-ingress、Falco、Flagger、Flux、gRPC、KEDA、Knative、KubeEdge、Litmus、Longhorn、NATS、Notary、OpenMetrics、OpenTelemetry、Operator Framework、SPIFFE、SPIRE 和 Thanos。关于各成熟度级别的要求，请参见 [CNCF 毕业标准](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

---

## 总结

- **in-toto 补的是「过程」这一层。** 签名只回答「这个产物是谁做的」，in-toto 回答「它经过了哪些步骤、每步是否由预期的人执行」；少了后半句，被侵入的构建节点仍然可以产出签名合法的恶意产物。
- **策略由使用方持有，是这套设计的安全根基。** 一旦让构建方自定义策略，校验就退化成自证；评估引入时，先确认策略文件的存放位置与审批流程，而不是先看采集端。
- **与 Sigstore、SLSA 是分层关系而非竞品。** Cosign 用它做底层证明格式，SLSA 提供级别框架，in-toto 提供可验证的证据载体；生态位不同，不必二选一。
- **容易踩的坑：** 两个贡献者数字（132 vs 45）口径不同，DevStats 统计所有有过交互的人，里程碑里的 45 是更严格的口径。评估项目活跃度时要先看口径，否则同一项目能得出相反结论。
- **路线图里的「更简单的策略语言」值得等。** 策略的表达力与上手成本一直是一对矛盾，如果新语言能落地，中小团队才可能真正把校验接进流水线，而不是只在合规检查时跑一次。
