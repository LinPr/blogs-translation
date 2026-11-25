# 为开源项目加固 CI/CD，第三部分：凭证、验证以及下一步

> 原文标题：Securing CI/CD for an open source project, part 3: Credentials, verification, and what’s next
> 原文链接：https://www.cncf.io/blog/2026/06/26/securing-ci-cd-for-an-open-source-project-part-3-credentials-verification-and-whats-next/
> 发布日期：2026-06-26
> 原文作者：André Martins（Cilium maintainer，Cisco 旗下 Isovalent 软件工程师）、Feroz Salam（Cilium 安全团队，Cisco 旗下 Isovalent 安全工程师）

---

## 核心要点

- 最后一道防线是**凭证物理隔离**：CI 凭证只能推 `quay.io/cilium/*-ci`，生产凭证藏在需要 maintainer 显式批准的 `release` 环境后面。CI 被攻陷时，攻击者拿不到生产 tag 的推送权限——凭证根本不在 runner 上。
- 所有发布镜像（cilium、operator-\*、hubble-relay、clustermesh-apiserver）都用 **Sigstore Cosign 的 keyless OIDC** 签名，不存在可被窃取的长期签名密钥；同时用 `cosign attest` 附加 SPDX 格式的 SBOM 证明。
- `GITHUB_TOKEN` 默认只有 contents 与 packages 的最小读权限，需要的 workflow 必须显式 opt-in；每次 `actions/checkout` 都设 `persist-credentials: false`，令牌不会落进 git config。
- 自查仍然找出四个大缺口：**没有 SLSA provenance**（每个 `docker/build-push-action` 都是 `provenance: false`）、PR 阶段没有依赖审查、CI 里没有 `govulncheck`、还有 **68 处 `@main` 引用**违反自己的 SHA 固定策略。
- GitHub 2026 Actions 安全路线图与 Cilium 的痛点高度重合：workflow 级依赖锁覆盖传递依赖、基于 rulesets 的集中执行策略、绑定到具体 workflow 的 scoped secrets、L7 原生出网防火墙。
- 对 Cilium 而言原生出网防火墙优先级最低——凭证隔离加最小权限已经限定了被攻陷步骤能造成的破坏，而列一份准确的出网白名单本身就是大工程。

## 导读

这是 Cilium 加固 CI/CD 三篇系列的收官篇。前两篇分别解决「谁能触发构建」和「构建会拉进哪些代码」，这一篇处理最后两层：如果前两层都失守，攻击者还能拿到什么；以及用户凭什么相信下载到的镜像就是构建出来的那个。文章的可贵之处在于它没有停在成果清单上——作者把自己审计出的四个真实缺口（包括 API 里的 `provenance: false` 和 68 处自打脸的 `@main` 引用）一并列出，还逐条对照了 GitHub 的平台级改进计划。

---

*这是关于 Cilium 如何加固其 CI/CD 流水线的第三篇、也是最后一篇。第一部分讲访问控制，第二部分讲依赖加固。本篇讲最后一层：让 CI 与生产凭证保持隔离、为每次发布签名与出证，以及那些我们仍在努力闭合的缺口。*

### 保护凭证

我们假设任何单独一层都可能失效。如果某个 CI workflow 真的被攻陷，重要的是攻击者够不到任何要紧的东西。

### 强默认值

默认情况下，我们的 `GITHUB_TOKENs` 被限定为对 contents 和 packages 的[最小读权限](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#setting-the-permissions-of-the-github_token-for-your-repository)。需要更多权限的 workflow 必须显式 opt-in，这样一个忘了声明 permissions 的 workflow 就不会意外拿到组织级的广泛写权限。

我们把两套彼此独立的镜像仓库凭证放在两个不同的 GitHub [protected environment](https://docs.github.com/en/actions/deployment/targeting-different-environments/managing-environments-for-deployment) 后面：

- CI 凭证可以推我们的开发镜像仓库（`quay.io/cilium/*-ci`），并对 CI 构建可用。即使某个 CI workflow 以某种方式被攻陷，这些凭证也无法推送生产镜像 tag。
- 生产凭证位于 [`release` 环境](https://docs.github.com/en/actions/deployment/targeting-different-environments/managing-environments-for-deployment)之后，该环境要求 maintainer 显式批准后，一次 workflow 运行才能碰到它们。没有 fork、没有 feature branch、也没有 CI 构建能到达这些 secret。只有 maintainer 已批准的、由 tag 触发的发布构建可以。

最坏情况下，CI 被攻陷时攻击者只能发布一个恶意的 `-ci` 镜像。他们无法发布到 `quay.io/cilium/cilium:v1.x.x` 或 `docker.io/cilium/cilium:v1.x.x`。凭证根本不在 runner 上。

每次 `actions/checkout` 调用也会设置 `persist-credentials: false`，这样 `GITHUB_TOKEN` 永远不会落进 runner 的 git config，被后续步骤顺手拿走。

下图是这两条路径的分叉点——关键不在于生产侧多做了几步检查，而在于 CI 侧的 runner 上根本不存在生产凭证：

{{< figure src="/images/posts/cncf/1518-securing-ci-cd-for-an-open-source-project-part-3-credentials-verification-and-whats-next/01-credential-isolation.svg"
    caption="凭证隔离：左侧 CI 路径只能推开发仓库，右侧 release 路径需要 maintainer 审批才能触及生产凭证；两条路径之间不是靠代码判断隔开，而是靠「凭证不在场」隔开。" >}}

### 为我们交付的东西签名与出证

我们发布的每一个容器镜像（cilium、operator-\*、hubble-relay、clustermesh-apiserver）都用 [Sigstore Cosign](https://github.com/sigstore/cosign) 的 keyless OIDC 签名。不存在可供窃取的长期签名密钥。

一个可复用的 composite action 处理整条签名流水线：

```
.github/actions/cosign/action.yaml
```

```
- name: Install Cosign
  uses: sigstore/cosign-installer@cad07c2e89fa2edd6e2d7bab4c1aa38e53f76003 # v4.1.1

- name: Generate SBOM
  uses: anchore/sbom-action@e22c389904149dbc22b58101806040fa8d37a610 # v0.24.0
  with:
    artifact-name: sbom_${{ inputs.sbom_name }}.spdx.json
    output-file: ./sbom_${{ inputs.sbom_name }}.spdx.json
    image: ${{ inputs.image_tag }}

- name: Sign Container Image
  shell: bash
  run: cosign sign -y "${{ inputs.image }}"

- name: Attach SBOM Attestation
  shell: bash
  run: |
    cosign attest -y \
      --predicate "./sbom_${{ inputs.sbom_name }}.spdx.json" \
      --type spdxjson \
      "${{ inputs.image }}"
```

这段对每次发布镜像构建都会运行，也会对我们 Helm chart 的 OCI artifact 运行。验证方法见 [Cilium 文档](https://docs.cilium.io/en/stable/configuration/verify-image-signatures/#verify-signed-container-images)。

发布构建同样在 [protected environment](https://docs.github.com/en/actions/deployment/targeting-different-environments/managing-environments-for-deployment)（`release`、`release-tool`、`release-helm`）里运行，所以生产镜像仓库凭证位于环境级保护规则之后。你没法从 fork 或 feature branch 触发一次发布构建。

> 💡 **译注**：keyless 签名解决的是「密钥存哪」这个死结。传统签名要求项目长期持有一把私钥，而这把私钥一旦泄露，历史所有签名都失去意义，且无法追溯是哪一次泄露。keyless 模式下，Cosign 用 workflow 的 OIDC 身份（即这次 GitHub Actions 运行的 token）向 Fulcio 换取一张短时效证书，签名行为与「哪个仓库、哪个分支、哪个 workflow」绑定，记录进透明日志（Rekor）。攻击者即便攻陷一次构建，也无法伪造别人身份的签名——因为身份来自 OIDC，不是来自一把能被偷走的静态文件。

### Cilium 安全团队

如果你曾向项目报告过安全问题（通过 [GitHub security advisories](https://github.com/cilium/cilium/security/advisories) 或 security@cilium.org），你就已经和 [Cilium 安全团队](https://github.com/cilium/community/blob/main/roles/Security-Team.md)打过交道。除了漏洞报告的分诊，这个团队还负责供应链安全的运营侧：

- 审计并轮换整个 GitHub 组织范围内的凭证与权限。
- 在必要时执行事件调查与审计。
- 监测我们的安全问题中出现的模式，以及行业内的进展，以便在我们安全姿态薄弱的领域提出缓解措施与控制项。

### 附加层

还有几件较小的事值得提：

- Tag 不可变性。一个 GitHub release 一旦发布，附在其上的 tag 和 asset 就无法修改。这个设置位于仓库的 *Settings → Releases* 页面。
- 强制 DCO sign-off。每个 commit 都必须带 `Signed-off-by` 行。我们的 [maintainers-little-helper](https://github.com/cilium/cilium/blob/main/.github/maintainers-little-helper.yaml) 配置会打上 `dont-merge/needs-sign-off` 标签并阻止合并，直到 sign-off 出现。
- 第三方安全审计。我们接受过 [ADA Logics](https://adalogics.com/) 的审计，并维护着一份公开的[威胁模型](https://docs.cilium.io/en/latest/security/threat-model/)。

### 我们还在做的事

我们对照当前最佳实践（OpenSSF Scorecard、SLSA、StepSecurity 的建议）审计了 `.github/` 目录，发现了若干真实缺口。其中较大的：

- **没有 SLSA provenance。** 每个 `docker/build-push-action` 调用都设了 `provenance: false`。我们用 Cosign 签镜像，但不生成 SLSA 构建立证。消费方可以验证镜像*是谁*签的，但不知道它*是怎么*构建出来的。采用 `slsa-framework/slsa-github-generator`（或至少启用 BuildKit 原生的 provenance）已在计划内。
- **PR 阶段没有依赖审查。** 我们依赖 Renovate 的 `vulnerabilityAlerts` 标记已知有漏洞的依赖，但那是反应式的。接入 [actions/dependency-review-action](https://github.com/actions/dependency-review-action) 可以在恶意或有漏洞的新依赖**合入之前**就拦住它们。
- **CI 里没有 `govulncheck`。** 我们做 fuzz 也做 lint，但还没跑 Go 官方的漏洞扫描器——它检查的是代码是否真的调用了有漏洞的函数，而不只是 go.sum 里是否出现了有漏洞的包。
- **68 处内部 `@main` 引用。** 一批一致性和规模测试 workflow 引用了 `cilium/cilium/.github/actions/set-commit-status@main`，这是一个可变的 branch ref。风险比第三方 tag 低，但与我们的 SHA 固定策略不一致。计划是把所有 composite action 从 cilium/cilium 迁到一个专门的仓库，这样可以消除这里对 `@main` 的需要。

同一次审计里还有几件小事：

- 没有 [OpenSSF Scorecard](https://securityscorecards.dev/) workflow 来做持续的供应链健康度监测。
- 我们的 `SECURITY-INSIGHTS.yml` 在 2025 年 1 月过期，之后没再更新。（我们其实是在写这篇文章的时候才发现的。）
- 没有 `go mod verify` 步骤，用来对照 go.sum 校验和验证 vendor 目录的完整性。

如果其中任何一条看起来是个好的入门 issue，欢迎提 PR。

## GitHub 2026 Actions 安全路线图，以及它和我们所做的映射

2026 年 4 月，GitHub 发布了他们的 [Actions 安全路线图](https://github.blog/news-insights/product-news/whats-coming-to-our-github-actions-2026-security-roadmap/)，描述了平台层面跨三个层次的改动：生态、攻击面、基础设施。读它的感觉，像是我们多年来一直在绕的那些问题被确认了，也是一个真实信号——平台终于开始追上大型开源项目的需要。下面是它和我们当前做法的映射。

### 依赖锁定：把 SHA 固定变成一等公民

我们按 SHA 固定每个 action，并依赖 Renovate 让这些固定保持最新，但对传递引用仍有盲区。GitHub 计划中的 workflow YAML `dependencies:` 段，会按 commit SHA 锁定所有直接**和传递**依赖，并在执行开始前做哈希校验。这就把那个缺口补上了。

#### 策略驱动的执行：把今天逐文件维护的约束集中起来

我们限制了谁能触发 workflow（Ariane 的 allow-list）、允许哪些事件（逐 workflow 配置）、谁能批准发布（protected environments）。这些目前分散在几十个 YAML 文件加一个自定义机器人里，要审计全貌就得读遍每个文件。

GitHub 计划中的 workflow 执行保护基于 rulesets 构建，可以让我们在组织级别集中定义这些控制：哪些主体能触发 workflow、允许哪些事件、规则作用于哪些仓库。我们可以在组织范围内禁止 `pull_request_target`，只保留那些我们刻意设计过安全两阶段 checkout 的 workflow——而不是依赖代码评审和 CODEOWNERS 去执行。

### 作用域 secret：闭合隐式继承缺口

CI 与生产凭证的隔离是我们最强的控制之一，但在给定环境内部，secret 的作用域仍然相当宽：在该环境里运行的任何 workflow 都能访问它们。

作用域 secret 让我们把凭证绑定到具体的 workflow 路径、分支，甚至单个可复用 workflow。一份发布凭证可以被限定为不只是在 `release` 环境里，而是只对具体的 `release.yaml` workflow 文件可用，这样后来（无论是误加还是被攻击者加）进入该环境的新 workflow 就不会继承这些凭证。

路线图还把 secret 管理与仓库写权限解耦。GitHub 计划把 secret 管理移进一个专门的自定义角色，这和我们已应用于 workflow permissions、但目前还无法应用于 secret 管理的最小权限原则是一致的。

### 原生出网防火墙

GitHub 计划中的原生出网防火墙，会限制 GitHub 托管 runner 的出站网络访问。它在 runner 虚拟机之外的 L7 层运行，所以在攻击者拿到 runner 内 root 权限的情况下它依然不可篡改。组织可以定义允许的域名、IP 段和 HTTP 方法，其余一并阻断。

对 Cilium 来说，它的重要性低于其余各项。我们最敏感的那些 workflow 已经在凭证隔离和最小权限下运行，这限制了被攻陷的步骤即便拥有不受限的网络访问也能做什么。而构建一份准确的出网白名单本身是相当大的工作量。公开预览预计在 6 到 9 个月后，我们那时再评估。

### Actions 数据流：让 CI 变得可观测

我们的 workflow 会产生日志，但没有集中化的遥测。如果某个 workflow 开始行为怪异（解析出意外的依赖、运行时间超出平常、发起奇怪的网络调用），我们得靠人工才发现。

Actions Data Stream 会把近实时的执行遥测投递到外部系统（S3、Azure Event Hub），覆盖 workflow 执行细节、依赖解析模式，最终还包括网络活动。

### 要点

供应链安全，主要是反复问「我信任的这个东西如果被攻陷了会怎样」并加一层限制爆炸半径的实践。

我们试图构建纵深防御：访问控制让只有受信任的人能触发构建，固定摘要让被投毒的 tag 到不了我们这里，最小权限让混进来的 action 无法窃取 secret，凭证隔离让 CI 永远碰不到生产，签名让用户能验证自己在跑什么。

这些都不能让我们刀枪不入。但「靠隐匿求安全」并不成立，反过来也成立：开源项目越是公开分享自己的防御，攻击者面对的集体门槛就越高。我们把我们的方案摊开给你看了，包括那些还不够好的部分。如果你在为某个开源项目维护 CI/CD，并且解决了一个我们还没解决的问题，请开 issue、写你自己的文章，或者来 Slack 告诉我们。开源供应链的强度取决于最弱的那一环，而唯一能把它变强的方式是一起做。

*André Martins 是 Cilium maintainer，Cisco 旗下 Isovalent 软件工程师。Feroz Salam 是 Cilium 安全团队成员，Cisco 旗下 Isovalent 安全工程师。在 [GitHub](https://github.com/cilium/cilium) 上找到 Cilium，并在 [Slack](https://cilium.io/slack) 加入社区。*

---

## 总结

- **凭证隔离的本质是「不在场」而非「被检查」**：CI runner 上根本没有生产凭证，所以不存在一段被绕过的判断逻辑。这个思路可以推广——限制能力最可靠的方式不是检查它，而是让能力不存在。
- **keyless 签名把「谁签的」变成可验证的身份断言**：签名绑定的是 OIDC 身份（仓库、分支、workflow），不是一把静态私钥，于是「密钥泄露即全部失效」这个最坏情形被消掉了。
- **签名只回答一半问题**：Cosign 证明镜像是谁签的，SLSA provenance 才证明它是怎么构建的。Cilium 目前只有前者，`provenance: false` 是它在这次审计里自己列出的第一个缺口。
- **最小权限要和默认值一起做**：`GITHUB_TOKEN` 默认只读、`persist-credentials: false`、按 SHA 固定 action，这些是「忘掉也不会出事」的默认值；反过来，依赖显式 opt-in 的配置只会在被遗忘时失效。
- **自查要诚实地列出没做好的部分**：68 处 `@main` 引用、过期的 `SECURITY-INSIGHTS.yml`、缺失的 `govulncheck`，都是同一个项目在别处严格执行的规则的反例。这类自曝比只讲成果的清单有用得多。
- **平台级改进能替代大量自制机制**：workflow 级依赖锁、rulesets 集中策略、scoped secrets，本质上都是把 Cilium 用几十个 YAML 加自定义机器人手工实现的东西变成平台原语。
