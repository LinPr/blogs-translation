# 为开源项目加固 CI/CD：控制「谁能跑什么」

> 原文标题：Securing CI/CD for an open source project: Controlling who runs what
> 原文链接：https://www.cncf.io/blog/2026/06/04/securing-ci-cd-for-an-open-source-project-controlling-who-runs-what/
> 发布日期：2026-06-04
> 原文作者：André Martins（Cilium maintainer，Isovalent at Cisco 软件工程师）、Feroz Salam（Cilium Security Team 安全工程师，Isovalent at Cisco）

---

## 核心要点

- 这是 Cilium 供应链加固三部曲的第一篇，只讲**访问控制**：谁能触发构建、CI 能执行什么代码；第二篇讲依赖加固，第三篇讲凭证隔离与发布验证。
- 用自制 GitHub bot **Ariane** 收口触发入口：只有 `organization-members` 团队成员在 PR 评论里输入 `/test`、`/ci-eks` 等命令才能触发，可触发的 workflow 在配置里手工枚举成白名单。
- 对付 `pull_request_target` 的做法是**两段式 checkout**：先从 base 分支取可信代码（composite action、脚本、Cosign 签名逻辑），再把 PR head 只当作 `docker build` 的构建上下文，绝不执行其中任何脚本。
- 最坏情况被明确限定：一个被攻陷的 PR 构建只能把恶意 CI 镜像推进 `-ci` 开发仓库，因为 runner 上只有 `QUAY_USERNAME_CI` / `QUAY_PASSWORD_CI`，生产凭证根本不在场。
- 用 CODEOWNERS 把 `.github/` 目录的评审权绑定到 `@cilium/github-sec` 与 `@cilium/ci-structure`，`auto-approve.yaml` 单独归 `@cilium/cilium-maintainers`，没有人能绕过评审改动流水线。
- 作者坦承这一模式会持续收到漏洞报告，因为自动化扫描器看到「`pull_request_target` + 第二次 checkout」就会告警——在他们的场景里这是有意为之，且逐条给出了为什么安全。

## 导读

过去十二个月的开源供应链事故——npm 上的 Axios 被投毒、LiteLLM 的 PyPI 包被劫持、Trivy 被抢注仿冒，以及仍然被反复引用的 2020 年 SolarWinds——都指向同一个攻击面：构建系统。Cilium 跑在数百万个 Kubernetes Pod 的内核网络路径上，一旦供应链被攻陷，爆炸半径不会小。这篇文章是维护者把「我们到底怎么防」写成文档的一次尝试，而且刻意写成任何在 GitHub Actions 上跑 CI 的开源项目都能照搬的形式。它的价值不在于 Cilium 特有的实现，而在于几条可以立刻对照自查的控制：触发白名单、可信/不可信代码分离、评审门禁、以及「最坏情况是什么」的明确答案。

---

## 第一部分

过去十二个月对开源供应链来说相当艰难。[Axios 在 npm 上被攻陷](https://www.stepsecurity.io/blog/axios-compromised-on-npm-malicious-versions-drop-remote-access-trojan)，在看起来完全正常的发布版本里塞进了一个远程访问木马。[LiteLLM 的 PyPI 包被劫持](https://futuresearch.ai/blog/litellm-pypi-supply-chain-attack/)，用于窃取环境变量。[Trivy 的仿冒 fork 被抢注发布](https://rosesecurity.dev/2026/03/20/typosquatting-trivy.html)，专门钓那些手抖打错 `go install` 的人。而最经典的例子——[2020 年 SolarWinds 事件](https://en.wikipedia.org/wiki/2020_United_States_federal_government_data_breach)——至今仍是我们不断回望的警示：攻击者进入构建系统，通过正常的 Orion 更新把恶意代码推送给大约 18,000 个组织，包括美国联邦机构、北约和 Microsoft。恶意代码潜伏了数月，入侵在被发现前持续了将近一年。

Cilium 运行在数百万个 Kubernetes Pod 的内核级网络路径上。如果我们的供应链被攻陷，爆炸半径不会小。让项目能抵御这种场景是我们持续在做的事，我们想把实际做的事情详细写下来。下面大部分内容并不是 Cilium 特有的：任何在 GitHub Actions 上跑 CI/CD 的开源项目都可以套用这些模式。我们也标注了目前仍然做得不够的地方，万一其中某些对别人是个有用的起点。

这是三篇系列文章的第一篇。本文覆盖访问控制：谁能触发构建，以及 CI 被允许执行什么代码。第二篇讲依赖加固，第三篇讲凭证隔离、发布验证，以及我们仍在补齐的缺口。

## TL;DR

如果你没时间读完整系列，下面按「控制点位于流水线的哪一层」整理了 Cilium 今天为加固供应链所做的事：

| 层面 | 控制措施 | 作用 |
| --- | --- | --- |
| 谁触发构建 | [通过 Ariane 做触发控制](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#workflow-trigger-restrictions-with-ariane) | 只有已验证的组织成员才能从 PR 评论触发 CI workflow，且必须落在显式的 workflow 白名单内。 |
| CI 执行什么代码 | [针对 `pull_request_target` 的两段式 checkout](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#separating-trusted-and-untrusted-code-in-ci) | 可信代码（composite action、脚本、签名逻辑）从 base 分支加载；PR head 只作为 Docker 构建上下文，绝不当脚本执行。 |
| 谁评审 CI 变更 | [CODEOWNERS 门禁](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#codeowners-as-a-review-gate) | `.github/` 下任何内容都需要安全导向的 CI 团队评审，`auto-approve.yaml` 则需要 maintainer 评审。 |
| CI 拉入什么依赖 | [用 SHA 固定的 action 与镜像](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#pinning-github-actions-by-sha-digest) | 每个 `uses:` 都引用 40 字符的 commit SHA；容器镜像用 `@sha256:` 摘要固定。[Renovate](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#automated-updates-with-a-trust-boundary) 负责保持 pin 新鲜，并且会等 5 天才采纳新版本。 |
| 哪些 Go module 进入二进制 | [vendor 化的 Go 依赖](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#go-module-vendoring) | 全部签入 `vendor/` 并由 `@cilium/vendor` 团队评审，被抢注或被劫持的 module 会在评审时以 diff 形式暴露。 |
| workflow 允许长什么样 | [对 workflow 做静态分析](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#catching-mistakes-with-static-analysis) | CodeQL 强制每个 workflow 声明显式 `permissions:`，actionlint 捕获不安全模式，两者都会标记 `run:` 块里的 GitHub Actions 表达式注入。 |
| 哪些凭证可达 | [CI 与生产凭证隔离](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#ci-vs-production-credential-isolation) | CI 凭证只能推 `*-ci` 开发 tag；生产仓库凭证放在受保护的 release environment 后面，需要 maintainer 批准。 |
| 使用者能验证什么 | [签名发布](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#signing-and-attesting-what-we-ship) | 每个发布镜像和 Helm chart 都用 [Sigstore Cosign](https://github.com/sigstore/cosign) 的 keyless OIDC 签名，并附带 SBOM 证明。 |
| 我们仍欠缺什么 | [仍在补齐的缺口](https://cilium.io/blog/2026/05/06/securing-cicd-open-source-lessons-from-cilium/#what-were-still-working-on) | 还没有 SLSA provenance，PR 阶段没有依赖审查，CI 里没有 `govulncheck`，还有一些内部 `@main` 引用需要迁到专门的 composite-actions 仓库。 |

## 控制「谁能跑什么」

任何 CI 供应链故事里的第一个问题都是：谁能触发一次构建，它执行的又是什么代码？大量 CI 被攻陷的案例正是从这里开始的——诱使系统用高权限去运行攻击者控制的代码。

### 用 Ariane 限制 workflow 触发

[Ariane](https://github.com/cilium/ariane) 是我们自己写的 GitHub bot，用来从 PR 评论派发 CI workflow。当 maintainer 在某个 pull request 上输入 `/test` 或 `/ci-eks`，Ariane 会检查评论者是否属于 `organization-members` 团队，算出该触发哪些 workflow（包括依赖项，比如需要先构建新镜像的测试），然后通过 `workflow_dispatch` 派发它们。

真正有意思的部分是白名单。只有已验证的组织成员才能触发 workflow，而可触发的 workflow 集合是在配置里手工枚举的：

```yaml
# .github/ariane-config.yaml
allowed-teams:
  - organization-members

triggers:
  /test\s*:
    workflows:
      - conformance-aws-cni.yaml
      - conformance-clustermesh.yaml
      - conformance-eks.yaml
    # ...and so on
    depends-on:
      - /build-images-dependency
  /ci-aks:
    workflows:
      - conformance-aks.yaml
    depends-on:
      - /build-images-dependency
```

一个随机的外部评论者在 PR 里输入 `/test` 会被忽略。他们既不能启动我们昂贵的云厂商一致性测试套件，也不能把 CI 额度烧光。

### 在 CI 中分离可信与不可信代码

当有人提 PR，我们需要构建他的代码，但显然不能信任它。这就是经典的 [`pull_request_target` 问题](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/)。能避开 `pull_request_target` 的地方我们都避开，但仍有少数 workflow 不得不用它，我们给这些 workflow 包上了缓解控制。

镜像构建 workflow 是典型例子。它把 checkout 拆成两段：

```yaml
# .github/workflows/build-images-ci.yaml
- name: Checkout base or default branch (trusted)
  uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
  with:
    ref: ${{ github.base_ref || github.event.repository.default_branch }}
    persist-credentials: false

# ...trusted setup steps run here, including loading composite actions...

# Warning: since this is a privileged workflow, subsequent workflow job
# steps must take care not to execute untrusted code.
- name: Checkout pull request branch (NOT TRUSTED)
  uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
  with:
    persist-credentials: false
    ref: ${{ steps.tag.outputs.sha }}
```

第一次 checkout 取的是**base 分支**（已经评审并合并的代码），这样我们可以从已知良好的来源加载 composite action、脚本和 Cosign 签名逻辑。只有在这之后，workflow 才 checkout PR head，而这次 checkout 纯粹作为 `docker build` 的构建上下文使用。PR 分支里的任何内容都不会被当作脚本执行。

下图示意这个两段式 checkout 的数据流：

{{< figure src="/images/posts/cncf/1503-securing-ci-cd-for-an-open-source-project-controlling-who-runs-what/01-two-phase-checkout.svg"
    caption="可信半区（base 分支）提供脚本、composite action 与 CI 凭证；不可信半区（PR head）只作为 docker build 上下文，唯一的跨区通道是被校验过的运行时镜像引用。" >}}

我们相当有规律地收到关于这个模式的漏洞报告。自动化扫描器和好意的研究员看到「`pull_request_target` 加第二次 checkout」就把它标成漏洞。一般情况下他们是对的。但在我们这个例子里，workflow 是被刻意设计成安全的：

- **没有任何 `run:` step 执行不可信 checkout 里的脚本。** 第二次 checkout 之后的每个 shell 块都直接内联写在 workflow YAML 里（磁盘占用检查、文件拷贝、摘要输出）。没有任何内容是从 PR 分支 source 进来的。
- **也没有任何 composite action 从不可信 checkout 加载。** 所有 composite action（`set-runtime-image`、`cosign`、`set-env-variables`）都来自可信的 base 分支 checkout，或来自保存下来的 `../cilium-base-branch/` 目录。我们也在把这些 composite action 迁到专门的仓库，这样运行它们就完全不需要 checkout 源码。
- **Docker BuildKit 确实会执行不可信的 Dockerfile，而这正是从 PR 构建 CI 镜像的意义所在。** BuildKit 在隔离环境中运行：没有 GitHub Actions 环境变量，没有仓库 secret，也无法访问 runner 的 Docker 凭证存储。我们传入的 build args 不含任何 secret，只有运行时镜像引用和 operator 变体名。
- **不可信数据只流入一个可信 action。** 来自 PR 的 `runtime-image*.txt` 文件会喂给可信的 `set-runtime-image` action，它会检查镜像引用以 `quay.io/cilium/` 开头，并去掉换行符，使攻击者无法夹带 `GITHUB_ENV` 注入。没有办法把构建重定向到 Cilium 命名空间之外的任何东西。
- **作用域内只有 CI 凭证。** Docker 登录使用 `QUAY_USERNAME_CI` / `QUAY_PASSWORD_CI`，它们只能推送到 `-ci` 开发仓库。生产凭证根本不在 runner 上。

> 💡 **译注**：理解这套设计的关键是分清「代码作为数据」与「代码作为代码」。PR 分支的 Dockerfile 一旦被 BuildKit 解析，其中的 `RUN` 指令当然会真的执行——作者没有否认这点，而是把执行环境掏空：没有 secret、没有 GITHUB_TOKEN、没有凭证存储。于是攻击者能执行代码，却拿不到有价值的东西，最多产出一个恶意镜像丢进开发仓库。剩下所有防护做的都是同一件事——确保不可信数据在跨越到可信半区时只走一条被白名单校验的窄通道（`runtime-image*.txt` 的 `quay.io/cilium/` 前缀检查就是那条通道的闸门）。

一次 PR 构建被攻陷的最坏结果，是一个恶意 CI 镜像落进开发仓库；这与任何构建贡献者代码的 CI 系统所承载的爆炸半径相同。我们感谢每一份报告并认真阅读，但这个模式是有意为之。

### 用 CODEOWNERS 做评审门禁

我们相当依赖 [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)，让变更总是落到最了解上下文的人面前。对 CI 配置来说，这意味着 `.github/` 下的一切都归 `@cilium/github-sec`（我们专注安全的 CI 团队）加 `@cilium/ci-structure` 所有，而 `auto-approve.yaml` workflow 归 `@cilium/cilium-maintainers` 所有：

```text
# CODEOWNERS
/.github/                          @cilium/github-sec @cilium/ci-structure
/.github/ariane-config.yaml        @cilium/github-sec @cilium/ci-structure
/.github/renovate.json5            @cilium/github-sec @cilium/ci-structure
/.github/workflows/                @cilium/github-sec @cilium/ci-structure
/.github/workflows/auto-approve.yaml  @cilium/cilium-maintainers
```

没有人能在缺少负责团队明确评审的情况下改动 CI 流水线。

下一篇（第二部分）我们会讲如何锁死构建实际拉进来的代码：SHA 固定的 action、自动化依赖更新，以及 Go module vendoring。

---

*André Martins 是 Cilium maintainer、Isovalent at Cisco 软件工程师。Feroz Salam 是 Cilium Security Team 成员、Isovalent at Cisco 安全工程师。在 [GitHub](https://github.com/cilium/cilium) 上找到 Cilium，并在 [Slack](https://cilium.io/slack) 加入社区。*

---

## 总结

- **先问两个问题，其余都是衍生。** 谁能触发构建？CI 被允许执行什么代码？本文的四个控制（Ariane 白名单、两段式 checkout、CODEOWNERS、凭证隔离）都是这两个问题的答案。
- **`pull_request_target` 不是不能用，而是必须有配套。** 允许它存在的前提是：第二次 checkout 之后不再有 `run:` 跑 PR 里的脚本、不加载 PR 里的 composite action、不可信输入只经一个带校验的可信 action、且凭证作用域只有开发仓库。缺任何一条，这个模式就真的变成漏洞。
- **把最坏情况写出来是有效的安全论证。** 「最坏是一个恶意 CI 镜像进开发仓库」这句话让评审者能判断风险是否可接受，比反复重申「我们很小心」有用得多。
- **扫描器告警要和设计意图对齐。** 这套模式会持续产生误报；如果你的项目采用它，建议像 Cilium 一样在 workflow 里写明注释，并把上面五条理由写进 SECURITY.md，否则你会重复回答同一个问题。
- **发票之前先看清缺口。** 本文明确列出尚无 SLSA provenance、PR 阶段无依赖审查、CI 无 `govulncheck`、部分内部引用仍指 `@main`——这些都是可对照自查的清单项，尤其「引用 `@main`」在开源项目里非常常见。
- **第一篇只管入口，不管内容。** 触发与执行分离解决的是「谁能跑」，依赖是否被投毒、发布产物能否被验证要等第二、三篇，别把这一篇当作完整方案。
