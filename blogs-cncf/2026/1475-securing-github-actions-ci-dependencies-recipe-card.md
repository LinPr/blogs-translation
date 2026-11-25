# 保护 GitHub Actions 的 CI 依赖：一份配方卡

> 原文标题：Securing GitHub Actions CI dependencies: Recipe card
> 原文链接：https://www.cncf.io/blog/2026/05/04/securing-github-actions-ci-dependencies-recipe-card/
> 发布日期：2026-05-04
> 原文作者：Marina Moore、Evan Anderson、Sherine Khoury（CNCF Technical Advisory Group）

---

## 核心要点

- 运行一个第三方 action 等价于把它的代码克隆下来、放进你自己的权限空间里执行；被污染的依赖能在工作流和原始 ingredient 毫无变化的情况下偷走构建密钥、篡改代码、劫持发布渠道。
- 首选 GitHub 官方或带 Marketplace「Verified」徽章的 action；对未验证来源，看采纳者数量与项目寿命比看 star 和 fork 更可靠，因为这些数字可以被操纵。
- 用 digest 而不是可变 tag 钉死依赖：`@v1` 这类 tag 可被上游改写，而 SHA digest 不可变；frizbee、pinact、ratchet、pin-github-action 都能批量替换。
- Dependabot 或 Renovate 负责「保鲜」：按周给 GitHub Actions 开 PR 升级被钉死的 SHA，并优先处理安全更新（需开启 dependency graph 与 Dependabot alerts）。
- 权限要按最小必要收缩：`GITHUB_TOKEN` 默认拿到最宽权限，应用 workflow 级 `permissions` 收窄，同时禁止 Actions 自行创建或批准 PR，并注意 `pull_request_target` 默认具备读写权限。

## 导读

这是 CNCF Technical Advisory Group 出的一份「配方卡」：把 CI 依赖安全拆成挑料、计量、护具、保鲜、选厨房五个动作，每个动作配上具体工具和配置示例。它的假设很直白——第三方 action 就是你要执行的别人的代码，所以问题不是「要不要信任」，而是「信任失效时损失能有多大」。全文最有价值的部分是那张工具对照表（谁的能审计、谁能钉 SHA、谁能自动更新），以及几个容易被忽略的权限默认值。

---

|  |  |
| --- | --- |
| **配方（Recipe）** | GitHub Actions CI 依赖 |
| **目标受众（厨师）** | 需要实用、具体步骤来高效保护 GitHub Actions 工作流中 CI 依赖的项目维护者与开发者 |
| **范围（食材）** | GitHub Actions 内的依赖、GitHub Action runner 镜像、如何选择 CI 依赖、如何响应 CI 依赖中的漏洞 |
| **不涉及（不要加）** | 自己编写自定义 action、其他 CI 工具、其他类型的依赖（代码、测试、容器等）、传递依赖、SBOM 与 provenance |

### TLDR：

🗹 **挑最好的食材：** 使用前先评估 / 信任来源：优先选可信组织（或 GitHub 自家 org）发布的 action

🗹 **精确计量：** 把 action 的权限与访问收紧到最小必要

🗹 **保护你的工具：** 钉死依赖版本与 runner 镜像

🗹 **保持新鲜：** 自动更新依赖与镜像

🗹 **选好你的厨房：** 评估自托管 runner 与 GitHub 托管 runner

### 厨具：做一次发布所需的工具

先给个速览：本文提到的具体工具及其能力如下。

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
|  | 审计 Action | 钉死 Action SHA | 更新 Action SHA | 审计工作流 |
| [zizmor](https://github.com/zizmorcore/zizmor) | ✅ | ✅ |  | ✅ |
| [frizbee](https://github.com/stacklok/frizbee) |  | ✅ |  |  |
| [pinact](https://github.com/suzuki-shunsuke/pinact) |  | ✅ |  |  |
| [ratchet](https://github.com/sethvargo/ratchet) |  | ✅ |  |  |
| [pin-github-action](https://github.com/mheap/pin-github-action) |  | ✅ |  |  |
| [scorecard](https://scorecard.dev/) |  | ⚠️（仅检查） |  | ✅ |
| [Dependabot](https://github.com/dependabot) |  |  | ✅ |  |
| [Renovate](https://docs.renovatebot.com/) |  |  | ✅ |  |
|  |  |  |  |  |

### 厨房里的一句提醒

运行一个第三方 action，等价于把它的代码克隆下来，并在你自己的权限空间里执行。被污染的依赖可以毁掉整道菜：泄露构建密钥、篡改配方（修改代码），或者劫持你的出餐设施（包发布）——而工作流和原始 ingredient 看起来毫无变化。

这就像在一个水管漏水、地面打滑、厨具脏乱的厨房里做你最爱的菜：灾难就在拐角处等着。

[solarwinds](https://www.crowdstrike.com/blog/sunspot-malware-technical-analysis/) 攻击大概是针对 CI 依赖的一系列供应链攻击中最（不）著名的一次。更近一些，[tj-actions/changed-files 这个 GitHub action 也被攻陷](https://www.aquasec.com/blog/github-action-tj-actions-changed-files-compromised/)，更别提 [hackerbot-claw 利用 GitHub Actions 攻击 trivy、datadog 等项目](https://www.stepsecurity.io/blog/hackerbot-claw-github-actions-exploitation)。

## 配方：分步说明

### 使用前先评估（采购食材）

优先选 GitHub 直接提供的 action，或来自已验证组织的 action。在 [GitHub Marketplace](https://github.com/marketplace?type=actions) 里，带「Verified」徽章的 Action 表示 GitHub 已核实其创建者是合作伙伴组织。

挑选 action 时，尤其是来自未验证组织的，应偏向那些更新规律且近期有更新、社区活跃并定期处理 issue 的项目。采纳者数量、项目寿命、star、贡献者数和 fork 数是快速比较 action 的手段，但其中一些可以被操纵。采纳者和项目寿命是最好的指标。如果项目发布了徽章，这些徽章能提示最近一次构建或测试是否通过、代码覆盖率、静态代码分析结果等。Action 本身很难测试，所以愿意在这方面投入，本身就是良好实践的强信号。

**密钥（关于调味的提醒）：** 当 action 索要更多权限时要格外小心。注意，一旦你允许访问密钥，就等于把所有密钥注入到工作流里，所以只在必要且 action 可信时才启用密钥。记住，action 本来就能访问构建环境内的密钥。这够不够？是不是太多了？（见下面的访问控制。）

**静态分析（试味）：** 用静态分析工具跑一遍你的工作流，例如 [zizmor](https://github.com/zizmorcore/zizmor)：

- 在你惯用的平台上[安装](https://docs.zizmor.sh/installation/) zizmor，甚至可以用容器镜像
- 对工作流、action、dependabot 配置或以上全部运行 zizmor：
  - 离线模式，针对某个特定 tag：`zizmor --collect=all myorg/myrepo@v1`
  - 在线模式，按需拉取远端仓库，并执行所有需要联网的审计：`zizmor --gh-token $(gh auth token) myorg/myrepo`
- 更好的做法是，把 [zizmorcore/zizmor-action](https://github.com/zizmorcore/zizmor-action) 集成进你的 GitHub Actions，自动监控仓库

更多内容见 [zizmor 文档](https://docs.zizmor.sh/usage)。

**强制 API 设置（食品储藏室的守门人）：** 为了强制执行你的评审流程，把 GitHub API 设置配置成只允许「仅组织内 action」或「显式指定的 action」。如果在组织级别设置，这些权限会覆盖所有下游权限。这样可以让一组可信的人评审所有 action，但代价是往流水线里新增 Action 时会多出额外的评审开销。

### 钉死依赖与 runner 镜像（保护你的工具）

可变 tag（例如 `@v1`）可以被维护者或攻击者覆写；而 digest 是某个 action 代码或容器镜像特定版本的唯一、不可更改的标识符。当你使用可变 tag 引用时，任何拥有上游 tag 更新权限的人都能改掉你的食材——就在你做菜的中途。

**锚定工具：** 你可以用 frizbee、pin-github-action、ratchet、pinact（以及其它工具）这类钉版本工具，把工作流 YAML 里所有 tag 引用替换成 digest：

- [frizbee](https://github.com/marketplace/actions/frizbee-action#usage)
- [pin-github-action](https://github.com/mheap/pin-github-action?tab=readme-ov-file#usage)
- [ratchet](https://github.com/sethvargo/ratchet#cicd-workflow)
- [pinact](https://github.com/suzuki-shunsuke/pinact#how-to-use)

**检查：** [Scorecard](https://scorecard.dev/#run-the-checks) 或 [zizmor](https://github.com/zizmorcore/zizmor) 会用 pinned dependency 检查项标出你没做这件事，该检查项就包含钉死 CI 依赖。

下图是从选依赖到保依赖的三个动作及其对应工具：

{{< figure src="/images/posts/cncf/1475-securing-github-actions-ci-dependencies-recipe-card/01-recipe.svg"
    caption="挑依赖时用 zizmor / Scorecard 做评估，选定后用 frizbee、pinact 等把 tag 换成 digest，再交给 Dependabot 或 Renovate 定期升级 SHA。" >}}

### 自动更新依赖（保持新鲜）

和易腐食材一样，你的 action 会随时间变质。和任何代码一样，新的漏洞可能影响你工作流里引用的 action。你需要定期更新 Action，才能吃到最新的安全修复。

**厨房助手：** 为 GitHub Actions 启用 [Dependabot](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/keeping-your-actions-up-to-date-with-dependabot) 或 [Renovate](https://docs.renovatebot.com/getting-started/use-cases/#devops-infrastructure-as-code-updates) 来自动化这个过程。在这些自动化工具里对更新做分组可以减轻维护负担，但要确保[安全更新被优先处理](https://docs.renovatebot.com/configuration-options/#vulnerabilityalerts)（为此你必须在 GitHub 里启用 Dependency graph 和 Dependabot alerts）。这些 bot 还能确保升级来自正确的上游仓库，也就是来自现有的项目维护者。

**设定排期：** 例如，要配置 Dependabot 更新 CI 工作流依赖：

- 在 `.github` 目录下添加 `dependabot.yml`。如果你已经为其他生态配置了 Dependabot，可以直接复用仓库里已有的文件。

下面的配置会按周发送更新，每个需要更新的 action 单独一个 PR。

```
version: 2
updates:
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      # Check for updates to GitHub Actions every week
      interval: "weekly"
```

这些工具既能更新被钉死的 Action，也能更新 tag，所以和上面的建议配合得很好。下面是 Dependabot 会自动准备好的 ingredient 变更示例：

```
-        uses: aquasecurity/trivy-action@e368e328979b113139d6f9068e03accaed98a518 # v0.34.1
+        uses: aquasecurity/trivy-action@57a97c7e7821a5776cebc9bb87c984fa69cba8f1 # v0.35.0
```

**访问控制（精确计量）：**

GitHub Actions 在你的组织和仓库内执行，所以搞清楚它们能访问什么很重要。就像你会盯着厨房里刀具的使用一样，对 CI 应用最小权限原则也是好做法。所有 action 都能拿到一个 `GITHUB_TOKEN`，其权限取决于[仓库级](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#setting-the-permissions-of-the-github_token-for-your-repository)、[组织级](https://docs.github.com/en/organizations/managing-organization-settings/disabling-or-limiting-github-actions-for-your-organization#setting-the-permissions-of-the-github_token-for-your-organization)和[工作流级设置](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions)。默认情况下，除非被限制，action 会拿到可用的最宽权限。[GitHub Actions 的安全使用指南](https://docs.github.com/en/actions/reference/security/secure-use)是一个好的起点。

如果你的项目没有设置（限制）工作流级设置，Scorecard 会用 [Token Permissions](https://github.com/ossf/scorecard/blob/main/docs/checks.md#token-permissions) 检查项标出这一点。

几点提示：

- **保护工具安全：**[限制 GitHub Actions 创建或批准 Pull Request 的能力](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#preventing-github-actions-from-creating-or-approving-pull-requests)
- **审查新厨师：**[要求来自新贡献者 fork 的工作流运行经过批准](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#controlling-changes-from-forks-to-workflows-in-public-repositories)
- **当心共享空间：** 提醒一下，[GitHub token 对大多数工作流都是可用的](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)，而且较早的工作流通常能为后续工作流污染环境。
- **守住服务入口：** 记住 `pull_request_target` 会在基础仓库的上下文中运行工作流，因此默认对 GitHub token 拥有读写权限。

### 自托管 runner 与 GitHub Runner（选好你的厨房）

GitHub 允许你跑在托管的临时 runner 上（类似商用厨房空间），也可以用你自己的 runner 基础设施（自家厨房）。如果你使用自托管 runner，你同样要负责[更新 runner 使用的基础软件镜像](https://docs.github.com/en/actions/reference/runners/self-hosted-runners#runner-software-updates-on-self-hosted-runners)，以及工作流里运行的 action。你还得确保自托管 runner 环境本身的安全。更深入的对比可以读[这篇](https://github.blog/enterprise-software/ci-cd/when-to-choose-github-hosted-runners-or-self-hosted-runners-with-github-actions/)。

{{< figure src="/images/posts/cncf/1475-securing-github-actions-ci-dependencies-recipe-card/02-runners.svg"
    caption="托管 runner 把基础镜像的补丁责任留给 GitHub，每次任务用临时机器；自托管把隔离边界和镜像维护责任一起转移到你身上。" >}}

> 💡 **译注**：为什么「钉 SHA」比「钉 tag」重要？GitHub Actions 的 `uses: org/repo@v1` 里的 `v1` 只是一个指向某个 commit 的可移动指针，仓库所有者（或拿到其账号的攻击者）随时能把它移到另一个 commit 上——你的工作流立刻就在跑新代码，而你这边没有任何 diff。写成 40 位 commit SHA 后，引用变成内容寻址：要改变实际执行的内容，就必须换一个 SHA，而那一定会出现在 PR 里。这也是为什么「钉死」和「自动更新」必须成对出现：只钉不更会积累已知漏洞，只更不钉则等于放弃了可审计性。Dependabot 的 PR 恰好把「SHA 变更」显式化成一次可评审的 diff，既能升级又能留下审计痕迹。

## 总结

- **把 action 当代码，而不是当配置**：它能读你的密钥、改你的产物、动你的发布通道，所以评估力度应该和引入一段依赖代码相当。
- **来源判断看长期信号**：Verified 徽章、采纳者数量、项目寿命、构建与覆盖率徽章比 star/fork 更难伪造，也更能反映维护质量。
- **digest 是不可变的锚**：tag 可被上游改写，SHA 不行；frizbee、pinact、ratchet、pin-github-action 负责批量替换，Scorecard/zizmor 负责发现漏网之鱼。
- **保鲜必须自动化**：Dependabot 或 Renovate 按周开 PR，并开启 dependency graph 与 alerts 以让安全更新优先。
- **权限默认是宽的，必须手动收窄**：`GITHUB_TOKEN` 默认最宽、`pull_request_target` 默认读写、旧工作流能污染后续工作流——这三条是最容易踩的坑。
- **runner 的选择是责任转移**：托管 runner 把基础镜像的补丁交给 GitHub，自托管则连镜像带环境安全一起接过来。
