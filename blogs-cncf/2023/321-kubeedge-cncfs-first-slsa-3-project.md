# KubeEdge：CNCF 首个达到 SLSA 3 的项目

> 原文标题：KubeEdge! CNCF’s First SLSA 3 Project
> 原文链接：https://www.cncf.io/blog/2023/02/27/kubeedge-cncfs-first-slsa-3-project/
> 发布日期：2023-02-27
> 原文作者：KubeEdge SIG-Security

---

## 核心要点

- 2023 年 1 月 18 日发布的 KubeEdge v1.13.0，其二进制与容器镜像制品都达到 SLSA 3 合规，是 CNCF 社区里的第一个。
- 2022 年 7 月完成第三方安全审计时，KubeEdge 在 SLSA provenance 上还不满足要求；此后由 SIG-Security 持续加固，到 2023 年 1 月补齐。
- 落地方式是接入 `slsa-github-generator`：构建全部跑在 GitHub Actions 上，构建定义存在 `.github/workflows`，环境临时且隔离，用户无法篡改构建参数。
- 签名链路基于 OIDC + Sigstore：runner 每次运行签发 JWT，Fulcio 据此签发短期证书把密钥绑定到工作流身份，签名记录写入 Rekor 透明日志，因此 provenance 不可伪造。
- 二进制制品的 provenance 文件 `multiple.intoto.jsonl` 随 release 一起发布，容器镜像的 provenance 随镜像上传到 Docker Hub 公共仓库。
- SLSA 3 覆盖的是「构建与 provenance」两类要求；`Two-person reviewed`、`Parameterless`、`Hermetic`、`Dependencies complete` 等 L4 项仍未达成。

## 导读

软件供应链攻击在过去三年持续上升，CNCF 项目里第一个把 SLSA 3 拿到手的不是 Kubernetes 本体，而是边缘计算项目 KubeEdge。这篇文章值得读的地方不在「我们合规了」这个结论，而在于它把 SLSA 3 的每一条要求对应到了具体工程手段：托管构建服务、临时隔离环境、构建即代码、不可伪造的 provenance，以及 Sigstore 的免密钥签名。读完之后，你应该能判断自己的项目离 SLSA 3 还差哪几条，以及为什么「有 provenance 文件」和「provenance 不可伪造」是两件完全不同的事。

---

2022 年 7 月，KubeEdge 社区完成了 KubeEdge[2] 的第三方安全审计，并发布了一份关于云原生边缘计算安全威胁分析与防护的论文。基于该安全威胁模型与审计建议，社区持续加固 KubeEdge 的软件供应链。现在，我们很高兴地宣布：2023 年 1 月 18 日发布的 KubeEdge v1.13.0（包含二进制与容器镜像两类制品）达到 SLSA[3] 3 合规，这是 CNCF 社区中的首个。

## 为什么 SLSA 3 合规对 KubeEdge 很重要

过去三年，软件供应链完整性攻击（对软件包进行未授权修改）持续增加。KubeEdge 达到 SLSA 3 之后，从源码构建到发布的端到端安全性得到加固，可以防止二进制与容器镜像制品被恶意篡改。借助 SLSA，我们能够提升软件制品的完整性，抵御对软件或软件包的任何篡改或未授权修改，让软件具备防御常见供应链攻击的能力。

## 关于 SLSA

SLSA（Supply Chain Levels for Software Artifacts，软件制品供应链级别）由 Google 提出，是一套安全框架，也是一份标准与控制措施的清单，用于防止篡改、提升软件供应链完整性，并保护项目、企业或组织中的软件包与基础设施。它不是单一工具，而是一份循序渐进的纲要：阻止制品被篡改，阻止被篡改的制品被使用，并在更高层级上加固构成供应链的平台。生产者遵循 SLSA 指南来保护自己的软件，使用者则依据软件包的安全状态做决策。

SLSA 目前处于 alpha 阶段，相关定义可能发生变化。

SLSA 在 <https://slsa.dev/> 上给出了软件供应链中已知攻击点的说明，这里不再逐点展开。

**SLSA 引入了许多新工具与概念，例如：**

- Artifact（制品）：构建流水线产出的任何制品文件，例如容器镜像、语言包、编译后的二进制文件。
- Provenance（来源证明）：构建元数据，包括构建步骤、构建来源与依赖。
- Digest（摘要）：密码学哈希函数的计算结果。哈希函数生成固定长度的值来唯一标识一个制品，例如容器镜像的 SHA-256 哈希。
- Attestation（证明）：一份加密并签名的文件，记录软件制品的来源。
- Immutable references（不可变引用）：保证始终指向同一个不可变制品的标识符，例如某个特定的容器镜像或语言包。
- Build integrity（构建完整性）：验证构建流水线输出的完整性。

## KubeEdge 如何达到 SLSA 3

SLSA 的要求分为四个级别，级别越高要求越高。详情见 <https://slsa.dev/spec/v0.1/requirements>。

2022 年 7 月第三方安全审计报告发布时，KubeEdge 在 SLSA provenance 方面还不满足 SLSA 3 的要求。经过 SIG-Security 的持续加固，KubeEdge 最终在 2023 年 1 月达到 SLSA 3。下表列出 KubeEdge 在 **Source、Build、Provenance 与 Common** 四类要求上的合规情况。（「Y」表示合规，空白表示不合规。）

**SLSA 要求与合规情况**

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
| **要求** | **L1** | **L2** | **L3** | **L4** |
| **Source（源码）** |  |  |  |  |
| Version controlled |  | Y | Y | Y |
| Verified history |  |  | Y | Y |
| Retained indefinitely |  |  | Y | Y |
| Two-person reviewed |  |  |  | Y |
| **Build（构建）** |  |  |  |  |
| Scripted build | Y | Y | Y | Y |
| Build service |  | Y | Y | Y |
| Build as code |  |  | Y | Y |
| Ephemeral environment |  |  | Y | Y |
| Isolated |  |  | Y | Y |
| Parameterless |  |  |  | Y |
| Hermetic |  |  |  | Y |
| **Provenance（来源证明）** |  |  |  |  |
| Available | Y | Y | Y | To-do |
| Authenticated |  | Y | Y | To-do |
| Service generated |  | Y | Y | To-do |
| Non-falsifiable |  |  | Y | To-do |
| Dependencies complete |  |  |  | To-do |
| **Common（通用）** |  |  |  |  |
| Security |  |  |  | Y |
| Access |  |  |  | Y |
| Superusers |  |  |  | Y |

> 💡 **译注**：SLSA 的分级里最容易搞混的是「有 provenance」和「provenance 不可伪造」。L2 的 `Service generated` 只要求数据来自构建服务，但构建服务的用户仍然可能篡改它——比如在 workflow 里注入一段脚本，让构建器生成一份内容不实但格式正确的 provenance。L3 的 `Non-falsifiable` 之所以能成立，靠的不是「相信构建器」，而是三件事叠加：构建定义来自版本控制的文本文件（`Build as code`）、环境临时且隔离（用户没有机会持久化地改动构建器）、以及用 OIDC 身份绑定的短期密钥签名。第三方可以拿着 Rekor 里的记录反查「这份 provenance 是不是某个具体 commit 的 workflow 在某次运行中产出的」，这才是「不可伪造」的实际含义。

本节说明 KubeEdge 如何满足 SLSA 3 的构建与 provenance 要求。构建与 provenance 要求及 KubeEdge 对应的方案如下：

**构建要求：**

1. **Scripted build（脚本化构建）**：所有构建步骤都完整定义在某种「构建脚本」中。
2. **Build service（构建服务）**：所有构建步骤都在某个构建服务上运行，而不是在开发者的工作站上。构建服务包括 GitHub Actions，以及第三方云平台提供的构建服务。
3. **Build as code（构建即代码）**：构建服务所执行的构建定义与配置，可以被验证为来源于版本控制系统中存储的文本文件定义。
4. **Ephemeral environment（临时环境）**：构建服务确保构建步骤运行在临时环境中，例如专为本次构建供应、且不会被上一次构建复用的容器或 VM。
5. **Isolated（隔离）**：构建服务确保构建步骤运行在隔离环境中，不受其他构建实例（无论是先前的还是并发的）影响。
6. **Parameterless（无参数）**：除构建入口与顶层源码位置之外，构建输出不能被任何用户参数影响。换句话说，构建完全由构建脚本定义，别无其他。
7. **Hermetic（封闭）**：所有传递性构建步骤、源码与依赖都事先用不可变引用完整声明，且构建步骤运行时无网络访问。

**方案：**

KubeEdge 的所有构建流程都由 GitHub 上的脚本自动执行。作为构建服务（定义文件与配置文件存放在 **.github/workflows** 目录中），GitHub Actions 保证构建步骤可追溯、可验证，构建环境临时且隔离，构建参数与依赖无法被篡改。

**Provenance 要求：**

1. **Available（可用）**：provenance 以使用者可接受的形式提供给他们。格式 SHOULD 为 in-toto SLSA Provenance，但若生产者与消费者双方同意且满足其他所有要求，也可以使用其他格式。
2. **Authenticated（已认证）**：provenance 的真实性与完整性可被使用者验证。这 SHOULD 通过只有生成 provenance 的服务才能访问的私钥数字签名来实现。
3. **Service generated（由服务生成）**：provenance 中的数据必须来自构建服务。
4. **Non-falsifiable（不可伪造）**：provenance 不能被构建服务的使用者伪造。
5. **Dependencies complete（依赖完整）**：provenance 记录构建步骤运行时所有可用的构建依赖，包括构建工作节点的机器、VM 或容器的初始状态。

**方案：**

SLSA 官方的 GitHub 构建项目 slsa-github-generator 被集成到 KubeEdge 发布的制品（包括二进制文件与容器镜像）中，以实现 SLSA 3。

KubeEdge 的版本发布流程（*.github/workflows/release.yml*）集成了 *slsa-framework/slsa-github-generator/.github/workflows/generator_generic_slsa3.yml* 与 *slsa-framework/slsa-github-generator/.github/workflows/generator_container_slsa3.yml*，确保构建与发布制品（包括二进制文件与容器镜像）的过程满足 SLSA 3 要求。

关于 slsa-github-generator 的详情，见 <https://github.com/slsa-framework/slsa-github-generator>。

下图示意从构建到制品发布的链路：

{{< figure src="/images/posts/cncf/321-kubeedge-cncfs-first-slsa-3-project/01-build-provenance.svg"
    caption="KubeEdge 的发布链路：GitHub Actions 作为托管构建服务调用 slsa-github-generator，在产出二进制与镜像的同时生成签名过的 provenance，三者一起发布。" >}}

### 关于 Provenance

Provenance 是构建元数据，是软件构建与发布执行过程的可验证证明。它包含构建步骤、构建来源与依赖，例如源码仓库、代码分支和配置文件。SLSA 3 的 provenance 内容真实、防篡改，且不会被项目维护者修改。二进制制品的 provenance 文件（名为 [multiple.intoto.jsonl](https://github.com/kubeedge/kubeedge/releases/download/v1.13.0/multiple.intoto.jsonl)）随发布的软件包一同发布。容器镜像的 provenance 文件随镜像一起上传到 KubeEdge 的 Docker Hub 公共仓库。关于 Provenance 格式的详情，见 <https://github.com/slsa-framework/slsa-github-generator/blob/main/internal/builders/generic/README.md#provenance-format>。

### 如何验证 KubeEdge 发布制品满足 SLSA 3

详情见 <https://github.com/kubeedge/kubeedge/pull/4285>。

该 PR 中给出了完整的验证命令与输出示例。

## slsa-github-generator 的签名与工作原理

OpenID Connect（OIDC）用于向外部服务（Sigstore[4]）证明工作流的身份。OIDC 是一种在 Web 上被身份提供方广泛使用的标准，用来为第三方认证用户。GitHub 现在在其工作流中支持 OIDC。每次工作流运行时，runner 都可以从 GitHub 的 OIDC 提供方创建一个唯一的 JWT 令牌。该令牌包含可验证的工作流身份信息，包括调用方仓库、commit hash、触发方式，以及当前（可复用的）工作流路径与引用。

借助 OIDC，工作流向 Sigstore 的 Fulcio 根证书机构（一个外部认证服务）证明自己的身份。Fulcio 签发一张短期证书，用于证明（在 runner 中生成的）临时签名密钥，并把该密钥绑定到工作负载身份上。签名记录存储在 Sigstore 的透明日志 Rekor 中。用户可以拿这张已签名的证书作为可信锚点，验证 provenance 已被认证且无法伪造——它必然是在可信的构建器中创建的。过程如下：

{{< figure src="/images/posts/cncf/321-kubeedge-cncfs-first-slsa-3-project/02-signing-flow.svg"
    caption="免密钥签名的四步：工作流用 OIDC 令牌证明身份，Fulcio 把临时密钥绑定到该身份并签发短期证书，签名记录写入 Rekor，使用者以证书为信任锚验证 provenance。" >}}

2022 年，slsa-github-generator[5] 被 Sigstore 社区授予 Best User Adopter 称号。

## 小结

SLSA 在 KubeEdge 的软件供应链安全中扮演着重要角色。基于 Sigstore 的能力，KubeEdge 从源码到发布制品的整个软件供应链流程都被签名与验证，从而提升了安全性。

参考资料：

[1] KubeEdge 博客：<https://kubeedge.io/en/blog/reach-slsa-l3/>

[2] KubeEdge 第三方安全审计：<https://github.com/kubeedge/community/blob/master/sig-security/sig-security-audit/KubeEdge-security-audit-2022.pdf>

[3] SLSA 网站：<https://slsa.dev/>

[4] Sigstore 网站：<https://www.sigstore.dev/>

[5] SLSA Generator：<https://github.com/slsa-framework/slsa-github-generator>

[6] SLSA3 通用集成指南：<https://slsa.dev/blog/2022/08/slsa-github-workflows-generic-ga>

[7] Improving software supply chain security with tamper-proof builds：<https://security.googleblog.com/2022/04/improving-software-supply-chain.html>

[8] Sigstore November Roundup：<https://blog.sigstore.dev/sigstore-november-roundup-8a852cec10fc/>


---

## 总结

- **KubeEdge 拿到的是 CNCF 里的第一个 SLSA 3，不是 SLSA 4。** 从合规表能看清边界：`Verified history`、`Retained indefinitely`、`Build as code`、`Ephemeral environment`、`Isolated`、`Non-falsifiable` 都已达标；而 `Two-person reviewed`、`Parameterless`、`Hermetic`、`Dependencies complete` 以及 Common 三条还停在 L4 之前，`Dependencies complete` 甚至标为 To-do。
- **合规的抓手是「把构建搬进托管服务」这一件事。** Scripted、Build service、Build as code、Ephemeral、Isolated 五条构建要求，本质上是同一个决定带来的副产品——构建不在开发者工作站上跑。KubeEdge 用 GitHub Actions 加上 `.github/workflows` 里的定义文件一次性满足了它们。
- **签名链路的价值在于「验证方不需要信任项目维护者」。** OIDC 令牌携带的是仓库、commit、触发方式这些可核验的事实；Fulcio 签发的证书有效期很短，密钥用完即弃；Rekor 提供公开可查的签名记录。维护者即使想改 provenance，也会在透明日志里留下痕迹。
- **落地成本主要是流程改造，不是工具选型。** slsa-github-generator 已经封装好 generic 与 container 两种 generator，项目侧要做的只是在 release workflow 里引用它们，并接受「构建必须可被 workflow 完整描述」这个前提——这对有手工构建步骤的项目是实打实的迁移工作。
- **验证是使用者一侧的责任。** 文章只给出验证入口（PR #4285），provenance 文件本身不会自动阻止你使用被篡改的镜像；只有在下游显式校验签名与 Rekor 记录时，SLSA 3 才真正产生防护效果。
