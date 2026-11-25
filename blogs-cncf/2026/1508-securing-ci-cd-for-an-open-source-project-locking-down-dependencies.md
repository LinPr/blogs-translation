# 为开源项目加固 CI/CD：锁定依赖

> 原文标题：Securing CI/CD for an open source project: Locking down dependencies
> 原文链接：https://www.cncf.io/blog/2026/06/12/securing-ci-cd-for-an-open-source-project-locking-down-dependencies/
> 发布日期：2026-06-12
> 原文作者：André Martins（Cilium maintainer，Cisco 旗下 Isovalent 软件工程师）、Feroz Salam（Cilium 安全团队，Cisco 旗下 Isovalent 安全工程师）

---

## 核心要点

- 收益最高的单点改动是**不再信任可变 tag**：Cilium 所有 `uses:` 都用完整 40 位 commit SHA 引用 action，workflow 步骤里直接用的容器镜像则用 `@sha256:` 摘要固定，连工具本身都是内容寻址的。
- SHA 固定有一个天然盲区——**传递依赖**：嵌套 action 若按 tag 引用，解析发生在运行时、项目侧完全不可见；GitHub 计划在 2026 路线图中加入 workflow 级依赖锁（形如 `go.mod + go.sum`），Cilium 表示发布即采用。
- Renovate 以自托管机器人每小时运行一次，用 GitHub App 细粒度权限代替 PAT，并设置 `minimumReleaseAge: "5 days"` 冷却窗口——这几天正好是被投毒版本通常被发现并下架的窗口。
- 白名单（`actions/`、`docker/`、`k8s.io/`、`sigs.k8s.io/` 等）里的更新在 CI 通过后自动合并，其余必须人工评审；auto-approve 还会校验触发者身份，防止人类冒充机器人。
- 所有 Go 依赖 vendor 进仓库，CI 校验 `go.mod`、`go.sum` 与 `vendor/` 无漂移，构建时不访问模块代理——**把信任决策从构建时（不可见）搬到评审时（人能看 diff）**。
- 兜底靠静态分析：CodeQL 的 `actions/missing-workflow-permissions` 规则 + actionlint，专治缺失 `permissions:`、浮动的 `ubuntu-latest`，以及 `run:` 块里 `${{ }}` 表达式注入。

## 导读

上一篇讲的是「谁能触发构建、CI 被允许执行什么代码」，这一篇往下走一层：那些构建会拉进哪些代码，又怎么确认它没被篡改。Cilium 维护者给出的答案是一条纵深防线——SHA 摘要钉死、带冷却期的自动更新、Go 依赖全部 vendoring、静态分析兜住人为失误，同时对「把每个 action 都 fork 一份」这种看起来更安全的做法明确说不。文章不仅写了做了什么，还把成本与收益摊开算：哪些取舍值得，哪些只是虚假的安心。如果你在维护一个有真实供应链暴露面的开源项目，这份清单可以逐条对照落地。

---

## 第二部分

*这是关于 Cilium 如何加固其 CI/CD 流水线的三篇系列文章的第二篇。第一部分讲访问控制：谁能触发构建，以及 CI 被允许执行哪些代码。本篇讲依赖层：这些构建会拉进哪些代码，我们又如何确认它没有被篡改。*

## 锁定依赖

一旦你控制了谁触发构建，下一个问题就是这些构建会拉进什么代码。一个钉住了版本、却拉取了被投毒依赖的 workflow，依然是被攻陷的 workflow。

下图是这套依赖防线由外到内的五层，越往下越靠近「构建时不需要再信任任何远程状态」：

{{< figure src="/images/posts/cncf/1508-securing-ci-cd-for-an-open-source-project-locking-down-dependencies/01-defense-in-depth.svg"
    caption="Cilium 的依赖防线：SHA 摘要锁定消除可变 tag，受控更新通道吸收新版本，vendoring 让构建时零外部解析，静态分析兜住配置失误；中间那层传递依赖是目前唯一还必须依赖上游修复的缺口。" >}}

### 用 SHA 摘要固定 GitHub Actions

任何项目在这里能做的最有价值的单点改进，就是不再信任可变 tag。我们 workflow 文件里每一条 `uses:` 指令都用完整的 40 位 commit SHA 引用 action，把人类可读的版本号挂在末尾作注释：

```
- uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
```

如果有人攻陷了 actions/checkout 的 v6 tag 并强推恶意代码，我们的 workflow 不会拉它——它们钉在某个具体 commit 上。我们使用的每个第三方 action 都是如此：`docker/build-push-action`、`sigstore/cosign-installer`、`golangci/golangci-lint-action`，以及几十个其他 action。对 workflow 步骤里直接使用的容器镜像，我们也用同样的方式固定——按 `@sha256:` 摘要，这样连我们在 CI 内部运行的工具都是内容寻址的。

> 💡 **译注**：tag 之所以不可信，是因为它在 Git 里只是一个可移动的指针——攻击者拿到 action 仓库的写权限后，可以先把恶意提交打上 `v6` 并 force-push，所有按 tag 引用的流水线在下一次运行时就会静默执行那段代码，而项目侧的 diff 里什么都不会出现。commit SHA 是内容寻址的：同一个 SHA 对应唯一一份代码，改一个字节就变成另一个 SHA。这就是「固定到具体 commit」比「固定到版本号」强的地方，也是为什么 Renovate 这类工具的价值在于持续帮你把 SHA 往前推，而不是让你去信 tag。

固定有一个烦人的盲区，那就是传递依赖。当我们钉住 `actions/checkout@de0fac2e…` 时，我们清楚这个 action 会运行哪些代码。但如果 actions/checkout 自己用 tag 引用了另一个 action（`uses: some-org/some-helper@v1`），那次解析发生在运行时，对我们完全不可见。攻陷了嵌套依赖的攻击者，依然能触达我们的流水线。

修复方案正在路上：GitHub 在其 [2026 Actions 安全路线图](https://github.blog/news-insights/product-news/whats-coming-to-our-github-actions-2026-security-roadmap/) 中宣布了 workflow 级依赖锁定。它会在 workflow YAML 中新增 `dependencies:` 段，按 commit SHA 锁定所有直接**和传递**的 action 依赖，类似于 `go.mod + go.sum` 对 Go 所做的事。它一发布我们就采用。

#### 带信任边界的自动更新

手工维护 SHA 固定会很痛苦，所以我们不手工做。我们的 [Renovate 配置](https://github.com/cilium/cilium/blob/main/.github/renovate.json5) 继承 `helpers:pinGitHubActionDigests` preset，并全局设置 `pinDigests: true`。当 action 发布新版本时，Renovate 会开一个 PR 把 SHA 往上顶。这样我们既保持最新，又从不退回到可变 ref。

Renovate 以[自托管机器人](https://github.com/cilium/cilium/blob/main/.github/workflows/renovate.yaml)的形式每小时运行一次，使用专用 GitHub App 的细粒度权限，而不是 personal access token。`vulnerabilityAlerts` 是开着的，所以依赖树里已知的 CVE 会立刻变成 PR。

我们[最近加上了](https://github.com/cilium/cilium/pull/45491) Renovate 冷却（cooldown），这样不会在全新版本出现的第一时间就取用它。鉴于当前供应链攻击的节奏，那几天通常正是被投毒包被发现并撤下的窗口：

```
.github/renovate.json5
```

```
{
  // 依赖冷却：跳过发布不足 5 天的版本
  "matchUpdateTypes": ["major", "minor", "patch"],
  "minimumReleaseAge": "5 days"
},
{
  "matchPackageNames": [
    "actions/{/,}**",                  // GitHub 官方 actions
    "docker/{/,}**",                   // Docker 官方 actions
    "cilium/{/,}**",                   // 我们自己的生态
    "k8s.io/{/,}**",                   // Kubernetes 官方
    "sigs.k8s.io/{/,}**",              // Kubernetes SIGs
    "golang.org/x/{/,}**",             // Go 实验性仓库
    "github.com/golang/{/,}**",        // Go 官方组织
    "github.com/prometheus/{/,}**",
    "github.com/hashicorp/{/,}**",
    "go.etcd.io/etcd/{/,}**",
    // ...已省略
  ],
  "automerge": true,
  "automergeType": "pr",
  "groupName": "auto-merge-trusted-deps",
  "reviewers": ["ciliumbot"]
}
```

来自这份白名单的更新在 CI 通过后自动合并。其他所有更新都需要人工评审。

[auto-approve workflow](https://github.com/cilium/cilium/blob/main/.github/workflows/auto-approve.yaml) 又加了一道「双重保险」检查：它确认这个 PR 由 cilium-renovate[bot] 创建，**并且**这次评审请求确实由机器人自己触发，而不是由某个冒充它的人触发：

```
if: ${{
  github.event.pull_request.user.login == 'cilium-renovate[bot]' &&
  (github.triggering_actor == 'cilium-renovate[bot]' ||
  github.triggering_actor == 'auto-committer[bot]')
  }}
```

如果这些条件不成立，就不会发生 `auto-approval`。

> 💡 **译注**：为什么冷却期值得单独设？因为投毒版本的生命周期通常很短——npm、PyPI、Go proxy 上的恶意 release 一般在数小时到数天内被社区或注册表发现、下架、发公告。你晚 5 天升级，几乎不损失什么功能，却跳过了风险最高的窗口期。这和「固定到最新版」的直觉是相反的：在供应链上，追新是负收益。

#### Go 模块 vendoring

所有 Go 依赖都做了 vendor 并提交进仓库。CI [校验](https://github.com/cilium/cilium/blob/main/.github/workflows/lint-go.yaml) `go.mod`、`go.sum` 与 `vendor/` 之间没有漂移。构建可复现，且构建时不会与外部模块代理通信，所以代理上被篡改的模块永远到不了我们这里。我们还会跑许可证检查（`go run ./tools/licensecheck`），把许可证不合要求的依赖挡在依赖树之外。

#### 把 action fork 到自己组织下会更安全吗？

理论上是的。如果我们把每个第三方 action 都 fork 到 `cilium/` 下并固定到自己 fork 的 SHA，上游被攻陷就完全影响不到我们。一些高安全要求的项目正是这么做的。

我们决定不这么做，主要因为运维成本是真实的，而安全收益比第一眼看上去要小：

- **维护负担。**我们用了几十个第三方 action。让 fork 跟上上游的安全补丁会变成一份兼职工作，而一个带着未修补漏洞的陈旧 fork 本身就是一个安全问题。
- **错过改进。**上游 action 会定期修 bug、加安全特性。fork 会增加采纳这些改动的摩擦。
- **Renovate 复杂度。**我们的更新流水线将不得不跟踪上游发布、针对每个 fork 开 PR，然后再更新消费方 workflow。链路长度翻倍。

SHA 固定给了我们真正重要的不可变性保证：某个具体 commit 就是某个具体 commit，无论它由哪个组织托管。再加上 Renovate 在新版本出现时提出更新，我们拿到了安全收益却没有付运维税。如果某个大型 action 提供方被反复攻陷，把高风险的几个 fork 出来是合理的升级动作，但目前还没人把我们逼到那一步。

### 同样的取舍也适用于 Go 依赖

「要不要 fork 它」这个问题同样适用于我们的 Go 依赖树。Cilium 引入几百个 Go 模块：Kubernetes 客户端库、gRPC、etcd、Prometheus，应有尽有。把所有都 fork 并维护并不现实。

Go 的起点比 npm 或 PyPI 稍好一些，因为 import path 里显式包含来源（`github.com/stretchr/testify`），这直接消灭了 [Dependency Confusion](https://medium.com/@alex.birsan/dependency-confusion-4a5d60fec610) 这一类攻击。不过 typosquatting（仿冒包名）依然是真实威胁。[Michael Henriksen 的研究](https://michenriksen.com/archive/blog/finding-evil-go-packages/) 在野发现了被 typosquat 的 Go 包，其中一个把 `urfave/cli` 的 fork 注册成 `utfave`（只对调了一个字母），并回传主机名、操作系统和架构信息。把这个回传改成反弹 shell 只需要改一行。

而且 typosquatting 还不是最坏情况。SolarWinds 表明，一个合法的、被广泛信任的厂商也可能构建流水线被攻陷，然后通过正常更新推送恶意软件。任何 Go 模块都可能遭遇同样的事：攻击者拿到某个维护者的账号，发布一个恶意版本，代理把它缓存下来，任何跑 `go get` 的人都会把它拉进来。这就是我们要 vendor 的原因：它把信任决策从构建时（不可见）移到评审时（人能看见 diff）。

Vendoring 是这里的主要防线。一个被 typosquat 的 import path 会以 `vendor/` 里的 diff 形式出现在代码评审中，而不是悄悄从模块代理解析。它并不能在 typo 被引入的当下抓住它（它依赖评审者在 PR 里注意到那个陌生的路径），但配合 CODEOWNERS 门禁，到目前为止效果不错。

我们对引入哪些依赖也是有意识的。Renovate 配置里有一份显式禁用的依赖列表，由我们手工管理：有的需要协调升级（比如 `sigs.k8s.io/gateway-api` 要跟一致性测试一起动），有的我们维护着带项目专属补丁的 fork（比如 `github.com/cilium/dns`），还有的是我们自己开发、希望刻意控制升级节奏的依赖（比如 `github.com/cilium/ebpf`——它不是 fork，而是 Cilium 组织下维护的独立 Go 库）。对 `vendor/` 的改动由 [@cilium/vendor](https://github.com/cilium/cilium/blob/main/CODEOWNERS) 团队通过上面同一套 CODEOWNERS 机制评审。

这里值得引用一句 Go 谚语：[「A little copying is better than a little dependency.」](https://go-proverbs.github.io/)（宁可抄一点代码，也不要多一个依赖。）我们会[定期审计第三方库](https://github.com/cilium/cilium/pull/45078)，主动缩小依赖树。如果一个依赖只是为了提供一个小工具函数，我们就用几行内联代码把它替换掉。你删掉的每一个依赖，都是永远不会被攻陷的依赖，而未来评审依赖变更也会因此更容易。

### 用静态分析抓住失误

即使策略都就位了，失误还是会发生。一个善意的贡献者可能新增 workflow 却忘了写 `permissions:`，或者用 `ubuntu-latest` 而不是固定的 runner。我们用静态分析在评审前就抓住这类问题。

需要写权限的 workflow（release 签名、Cosign 用的 OIDC）只声明自己真正需要的那个 scope，比如 `id-token: write` 或 `contents: write`。不需要的则声明 `permissions: read-all` 或 `permissions: {}`，主动退出更宽的默认权限。不过我们不靠记忆：CodeQL 在每次 push 和 PR 上运行，并打开 `actions/missing-workflow-permissions` 规则，任何被修改却没有显式设置 permissions 的 workflow 文件都会让检查失败。

在此基础上，actionlint 会静态检查每个 workflow 文件的语法错误、不安全模式和错误配置。同一条 lint 流水线还强制项目约定：每个 job 和 step 都必须有 name，任何 job 都不许用浮动的 `ubuntu-latest` runner tag（我们钉 `ubuntu-24.04`），workflow 文件里不许有行尾空格。

有一类漏洞值得单独拎出来：GitHub Actions 表达式注入。workflow YAML 里的 `${{ }}` 是一次文本替换，发生在 bash 看到这一行之前。如果攻击者控制了被替换的值（PR 标题、分支名），他们就能通过 `;`、`$(...)` 或反引号注入任意 shell 命令。bash 完全不知道这个值来自哪里。修复办法是先把值赋给环境变量，然后在 `run:` 块里以 `"$MY_VAR"` 的形式引用，这样无论内容是什么，bash 都把它当成单个变量。GitHub 安全团队前阵子向我们报告了这个问题，我们修复了每一处。这是个隐蔽的 bug，容易引入、在评审中很难发现——这正是静态分析重要的原因：actionlint 和 CodeQL 都会标记 `run:` 块中流入不可信输入的 `${{ }}` 用法。

第三部分会讲最后一层：把 CI 与生产凭证隔离开、为每个 release 签名与证明，以及我们仍在努力收口的缺口。

*André Martins 是 Cilium maintainer、Cisco 旗下 Isovalent 的软件工程师。Feroz Salam 是 Cilium 安全团队成员、Cisco 旗下 Isovalent 的安全工程师。在 [GitHub](https://github.com/cilium/cilium) 上找到 Cilium，并在 [Slack](https://cilium.io/slack) 加入社区。*

---

## 总结

**1. 先把可变引用清零。**tag、`ubuntu-latest`、`latest` 镜像，都是「同一行配置，不同时间跑不同代码」的来源。把 action 钉到 commit SHA、镜像钉到 `@sha256:` 摘要，是成本最低、覆盖最广的一步。

**2. 固定必须配自动化，否则一定会腐化。**人工维护 SHA 的结果通常是被迫放宽约束。Renovate + 自动合并白名单 + 5 天冷却，把「保持最新」和「不追新」调和在一起；只有白名单内的依赖能自动过，其余都留给 CODEOWNERS 的人。

**3. 传递依赖是当前的结构性缺口。**无论你怎么钉自己的 `uses:`，嵌套 action 在运行时的 tag 解析都在你的可见范围之外。在 GitHub 推出 workflow 级锁文件之前，这个缺口只能靠减少第三方 action 数量、优先选用官方 action 来缓解。

**4. vendoring 的价值不在「离线构建」，而在「把信任决策挪到人能看的地方」。**被 typosquat 的路径会变成 `vendor/` 里的一行 diff，评审者有机会发现；从模块代理静默解析则完全没有这个环节。同理，「删依赖」本身就是一种安全措施，因为不存在的东西无法被攻陷。

**5. 别把 fork 当默认答案。**fork 换来的隔离，代价是让安全补丁的到达路径变长——一个失修的 fork 比原版更危险。只有当某个上游被反复攻陷、或者你必须打项目专属补丁时，fork 才划算。

**6. 静态分析是给人兜底的，不是给机器兜底的。**`permissions:` 缺失、表达式注入这类问题，人眼在 review 里几乎抓不住，但 CodeQL 和 actionlint 每次都能抓。把「容易写错但可以静态判定」的约定交给 CI，是把安全水位从「靠自觉」变成「靠门禁」的关键。

一句话概括：**供应链安全的本质是减少「你无法审计、却必须信任」的东西——能钉死的钉死，能删掉的删掉，剩下的都必须有人看过。**
