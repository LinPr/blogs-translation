# 用 Flux 推进安全 GitOps

> 原文标题：Moving secure GitOps forward with Flux
> 原文链接：https://www.cncf.io/blog/2025/05/19/moving-secure-gitops-forward-with-flux/
> 发布日期：2025-05-19

---

## 核心要点

- Flux 的所有产物都在 [SLSA Build Level 3](https://slsa.dev/spec/v1.1/levels#build-l3-hardened-builds) 级别构建并签名，防止上游镜像被篡改。
- Flux 的 reconciler 全部用原生 Go 代码与库实现，不会 shell out 调用外部二进制，唯一例外是 GPG。
- Flux 的全部 API 状态都直接存在 Kubernetes 里，`flux-system` 命名空间的网络流量由 NetworkPolicy 管控，每个 controller 的 RBAC 都收敛到最小必要权限。
- Flux 支持从 OCI Artifact 同步期望状态，并可校验 cosign 签名；签名中编码了 GitHub Actions 的 workflow 与分支名，集群可以只接受来自 `main` 分支特定 workflow 的构建。
- 多租户 Workload Identity 的 [RFC-0010](https://github.com/fluxcd/flux2/blob/main/rfcs/0010-multi-tenant-workload-identity/README.md) 正在推进，目标是用命名空间级、按租户隔离的身份访问外部 API 与云资源。
- 在 KubeCon + CloudNativeCon Europe 期间，社区通过 Security Slam 贡献改进了 CI workflow、补充了安全元数据，并与 TAG Security 一起起草了项目自评估。

## 导读

Flux 团队在 KubeCon + CloudNativeCon Europe 期间把「项目安全」摆到了台面上：不是加一条安全公告，而是把安全拆成可验证的工程约束——构建级别、依赖边界、网络与 RBAC 的作用域、产物来源的可验证性。文章的核心是一条供应链主张：如果集群能验证一个 OCI Artifact 究竟由哪个 workflow、哪个分支构建出来，那「GitOps 的信任边界」就不再只是「谁能推 Git」，而是「谁能通过指定的构建流水线」。读完你能判断自己的 Flux 部署在哪些环节还依赖隐式信任，以及 D2 参考架构里的 `matchOIDCIdentity` 该怎么用。

---

Flux 团队今年在伦敦参加 KubeCon + CloudNativeCon Europe 时士气高涨。有太多值得庆祝的成果，也有更多需要完成的工作，而其中一个主题无处不在：*项目安全*。

项目最近的工作包括一份 Workload Identity RFC，以及参与 CNCF 的 [Security Slam](https://www.cncf.io/reports/security-slam-2025/)。这并非临时起意——Flux 一直格外重视构建能够抵御攻击的韧性软件。

这从 Flux 各组件自身的安全设计开始：

- Flux 在 [SLSA Build Level 3](https://slsa.dev/spec/v1.1/levels#build-l3-hardened-builds) 级别构建并签名，防止上游镜像被篡改。
- Flux 不会 shell out 调用外部二进制。所有 reconciler 都使用原生 Go 代码与库——Git、Helm、Kubernetes、Kustomize 以及其他一切都如此，唯一的例外是 GPG。
- Flux 的全部 API 状态都直接存储在 Kubernetes 中，发往 `flux-system` 命名空间的任何网络流量都由 NetworkPolicy 控制。
- 每个 controller 只负责各自独立的事项，其 RBAC 收敛到最小必要权限。

我们的[安全文档](https://fluxcd.io/flux/security/)展示了安全如何被置于 Flux 设计的首位。

这种安全设计进一步延伸到安全的交付机制：所有产物都带签名并可被校验。

## 无 Git 的 GitOps

Flux 支持从 OCI Artifact 同步期望状态配置，也能校验这些 artifact 上的 cosign 签名。这种对 OCI 的一等支持，为即使最困难的软件部署场景提供了可扩展、安全的持续交付基础。
Flux 社区的成员构建了 [D2 参考架构](https://fluxcd.control-plane.io/guides/d2-architecture-reference/)，其中带有可以在 kind 集群上运行的示例[仓库](https://github.com/controlplaneio-fluxcd/d2-fleet)。
期望状态被拆分为独立的 fleet、infra 与 apps 仓库，各个 add-on 与组件的配置被打包成已签名的 OCI Artifact，然后可以从 fleet 控制产物出发，独立部署到不同的目标集群：

{{< figure src="/images/posts/cncf/1215-moving-secure-gitops-forward-with-flux/01-oci-provenance.svg"
    caption="D2 参考架构的产物链路：fleet/infra/apps 三个仓库经 CI 构建成签名 OCI Artifact，签名中编码 workflow 与分支；目标集群的 OCIRepository 用 matchOIDCIdentity 校验来源后才拉取部署。" >}}

这些 OCI Artifact 会把 GitHub Actions 构建 runner 的 workflow 与分支名编码进 artifact 签名，因此集群可以只接受能验证来自 `main` 分支上特定 workflow 的构建。
这通过在部署 apps、infra 与 policy 租户的 ResourceSet 中设置 `OCIRepository` 的 `spec.verify.matchOIDCIdentity` 字段来强制执行。下面是一个示例：

[controlplaneio-fluxcd/d2-fleet@09236f4/tenants/apps.yaml#L68-L83](https://github.com/controlplaneio-fluxcd/d2-fleet/blob/09236f4/tenants/apps.yaml#L68-L83)

有了这份配置，Flux 会拒绝构建来源与源码来源不正确的 artifact。

> 💡 **译注**：`matchOIDCIdentity` 校验的是签名背后那个 OIDC 身份，而不是「谁有仓库写权限」。GitHub Actions 每次运行都会拿到一个短期 OIDC token，claim 里带有 `repository`、`workflow_ref`、`ref` 等信息；cosign 把这些 claim 签进签名，Flux 再用公钥基础设施验证证书链与这些字段。这样即使有人拿到了仓库的写权限、直接往 `main` 推了一个提交并触发构建，只要 workflow 不是被允许的那一个，签名里的身份就对不上，集群依然拒绝。换句话说，信任从「谁能改 Git」收紧成了「谁能跑指定的构建流水线」——这正是 SLSA 想表达的来源（provenance）语义。

## 多租户 Workload Identity

Flux 有一套多租户 API——用户可以用原生 Kubernetes ServiceAccount 以最小权限执行 reconcile。但要配置对 Kubernetes 之外云资源与 API 的访问，就需要按租户管理密钥。

我们正在推进 [RFC-0010](https://github.com/fluxcd/flux2/blob/main/rfcs/0010-multi-tenant-workload-identity/README.md)，目标是让 Workload Identity 支持多租户、按命名空间使用，以便与外部 API 通信。

一些能借此增强安全、简化配置的用例包括：从 OCI 拉取源，以及用 KMS 密钥解密 secret。

## 让 Flux 继续前进

非常感谢在 KubeCon + CloudNativeCon Europe 期间抽出时间参与 Flux Security Slam [贡献](https://github.com/orgs/fluxcd/projects/10)的各位。这次集体努力改进了我们的 CI workflow、为仓库补充了与安全相关的元数据，并与 TAG Security 一起起草了项目的[自评估](https://tag-security.cncf.io/community/assessments/projects/flux/self-assessment/)。更多内容可阅读 [Security Slam 透明度报告](https://www.cncf.io/reports/security-slam-2025/)。

Flux 致力于为云原生持续交付提供安全、稳定、可扩展的基础。
Flux 项目目前非常活跃，欢迎加入我们的[项目会议](https://fluxcd.io/community/)并参与进来！

---

## 总结

- **安全在这个项目里是构建约束，不是清单**：SLSA L3 签名、不 shell out、状态只存 Kubernetes、NetworkPolicy、最小 RBAC——这四条都能被外部验证，而不是只能靠文档承诺。
- **「无 Git 的 GitOps」不是去掉 Git，而是去掉对 Git 运行时的依赖**：期望状态在 CI 里变成签名 OCI Artifact，集群只消费 artifact。Git 仍然是开发者的工作流，但不再是集群运行时的单点。
- **`matchOIDCIdentity` 是这套设计的落点**：它把「构建来源」变成准入条件。用错的地方通常是只校验了签名存在、没校验身份字段，那样等于只验证了「有人签过」。
- **多租户 Workload Identity 是目前明显的缺口**：命名空间级的身份隔离还在 RFC 阶段，现阶段跨云访问仍要靠每租户的 secret，这与「最小权限」的目标有张力。
- **安全是持续投入而非一次性发布**：Security Slam 的贡献集中在 CI 与元数据这类「不性感但必要」的地方，配合 TAG Security 的自评估，才让上面的技术主张可被审计。
- 一句话：Flux 想让你信的不是「我的 YAML 是对的」，而是「这份 YAML 确实由那条流水线构建」。
