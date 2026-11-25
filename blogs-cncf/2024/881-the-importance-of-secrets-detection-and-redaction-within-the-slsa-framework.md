# SLSA 框架中密钥检测与脱敏为何如此重要

> 原文标题：The importance of secrets detection and redaction within the SLSA framework
> 原文链接：https://www.cncf.io/blog/2024/07/29/the-importance-of-secrets-detection-and-redaction-within-the-slsa-framework/
> 发布日期：2024-07-29
> 原文作者：Dwayne McDaniel（GitGuardian）

---

## 核心要点

- 仅在 GitHub 上，GitGuardian 在 2023 年全年就发现超过 1270 万个硬编码凭据被写入仓库，且这一数字仍在增长。
- 泄漏的密钥最反直觉的落点之一，是那些用来证明「你如何安全构建产物」的文件——SLSA provenance 与 attestation。
- 原因很直接：provenance 记录构建参数与每一步配置的输出，密钥在运行时被注入，自然就随日志与元数据一起写进了文档。
- 若代码库里存在硬编码凭据，那么它「必然」会出现在所有日志与 attestation 中——这不是概率问题。
- 处置手段与清洗日志同源：在写入磁盘之前扫描并替换为占位符（如 `<Redacted>`），把检测与脱敏都做成构建流水线里的自动化步骤。
- 三道防线：自动扫描（GitGuardian、TruffleHog、Detect Secrets）、自动脱敏、pre-commit 钩子阻止密钥进入版本控制。

## 导读

这篇文章讲的是一个容易被忽略的供应链安全盲区：我们为了「证明构建可信」而生成的 SLSA provenance 文件，本身可能成为凭据泄漏的载体。作者的论证链条很短但很有说服力——密钥在运行时被展开、构建过程会记录所有参数与输出，于是密钥就顺理成章地进入了对外分发的元数据。既然日志需要脱敏，那么同一套工具也应该用在 provenance 上。文章最后给出的三条建议不复杂，价值在于提醒：每引入一种新的安全框架，都要顺带检查它新增了哪些攻击面。

---

泄漏的凭据（也就是密钥）是不法分子进入你的环境、拿到你的数据的一条捷径。没有人会有意把这些值钱的 API key、token 和密码摊在明面上，但现代软件开发生命周期的复杂性意味着：密钥有很多机会泄漏到意想不到的地方。仅在 GitHub 上，[GitGuardian 就发现 2023 年全年新增了超过 1270 万个硬编码凭据](https://www.gitguardian.com/state-of-secrets-sprawl-report-2024)。他们的研究表明，这是一个正在变严重的问题。

密钥可能落脚的、比较出人意料的位置之一，讽刺地说，正是你用来证明「你如何安全地构建产物」的那些文件：你的 SLSA provenance 文件。我们来看看这是怎么发生的，以及你能做些什么。

## SLSA 意味着产出文档

你多半听说过 [Supply-chain Levels for Software Artifacts（SLSA）](https://slsa.dev/)——由 OpenSSF 社区维护的、用于增强软件供应链安全的框架。正如[项目自己的表述](https://slsa.dev/#:~:text=you%20get%20from%20%22-,safe%20enough,-%22%20to%20being%20as)所说：「它让你从『足够安全』走向尽可能地有韧性，在链条的任意一环上都是如此。」毫无疑问，它是对抗 Log4Shell、SolarWinds、XZ Utils 后门这类威胁的有力工具。

SLSA 的核心有两个概念：attestation 与 build provenance。项目的定义是：

- **Attestation**：一个关于某个软件产物或一组软件产物的、经过认证的声明（元数据）。
- **Build provenance**：一种 attestation，声明「某个特定的构建平台产出了这组软件产物」，从而让 provenance 的消费者能够验证该产物是否按规定构建，也让其他人可以在需要时重建该产物。

## provenance 文件里到底装了什么

你的 build provenance 存放在 provenance 文件里。这些文件包含构建流程所使用的源仓库 tag 等元数据，以及用到的全部参数与所有配置步骤的输出。最后这一项，就是你可能意外发现凭据的地方。

即便你用了密钥管理平台或 vault 系统，归根到底，这些密钥是在运行时被展开的。很可能的情况是：你在记录构建过程的同时，provenance 文件里就带上了某些 API key 或认证 token。更糟的是，如果你的代码库里存在硬编码凭据，那么这些密钥「必然」会出现在你所有的日志与 attestation 中。

> 💡 **译注**：为什么偏偏是 provenance 文件？因为它与普通日志的定位不同。日志是「给人看的调试信息」，泄露了可以删；provenance 是「发给下游验证的公开声明」，它的设计目的就是被外部消费者读取、校验甚至长期归档。一旦凭据进了 provenance，就等于把密钥主动分发给了所有会验证你产物的人——包括攻击者。这也是为什么「构建可复现、可验证」与「元数据最小化」必须同时考虑：可验证性越强，元数据越详细，泄漏面也越大。

原文此处附了一个 JSON 格式的 provenance 文件示例，其中包含一台名为 BLAM 的数据库服务器的凭据。

继续阅读

- 在 CNCF 中用 SLSA 构建[安全的软件供应链](https://www.cncf.io/blog/2023/04/19/building-secure-software-supply-chains-in-cncf-with-slsa-assessments/)
- 认识第一个 SLSA 3 级项目 [KubeEdge](https://www.cncf.io/blog/2023/02/27/kubeedge-cncfs-first-slsa-3-project/)
- 如何[构建零 CVE 的策略](https://www.cncf.io/blog/2024/07/24/building-a-zero-cve-strategy/)
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 为 SLSA 实现密钥检测与脱敏

你永远不知道谁会访问你的 SLSA 文档，也不知道他们会拿这些信息做什么。好消息是，有一些步骤可以降低这些产物带来的风险，而且你很可能已经在日志文件上做过类似的事。

要阻止攻击者直接从日志文件里读明文凭据，你需要清洗日志文件。希望你已经有工具来处理这个众所周知的问题。幸运的是，你很可能可以用同一套工具去扫描这些 provenance 文件里的密钥，并把它们清除掉。

{{< figure src="/images/posts/cncf/881-the-importance-of-secrets-detection-and-redaction-within-the-slsa-framework/01-secrets-pipeline.svg"
    caption="凭据进入 provenance 的路径：构建平台记录参数与输出 → 元数据落盘成 provenance → 文件被分发给下游。脱敏必须发生在「对外分发」之前的落盘环节，否则补救就要追溯已发出的所有副本。" >}}

在考虑如何解决 [SLSA 框架](https://blog.gitguardian.com/supply-chain-security-what-is-the-slsa-part-i/)相关文档中的密钥问题时，可以考虑以下三点：

1. **自动化密钥扫描**：

   – 集成自动化工具，扫描源码、配置文件与构建产物中的密钥。

   – GitGuardian、TruffleHog、Detect Secrets 这类工具可以识别代码库里的硬编码密钥。

2. **自动化密钥脱敏**：

   – 在构建过程中自动把检测到的密钥替换为占位符值（例如 `<Redacted>`）。

   – 这件事可以放在文档创建流程里、在文件被写入磁盘之前完成。

3. **让密钥远离版本控制**：

   – 执行严格的版本控制规范，防止密钥被提交进仓库。

   – 部署 pre-commit 钩子，在代码被提交之前扫描密钥。

## 在引入新框架时保持安全

如果你已经在为自己的项目落地 SLSA，那要谢谢你！SLSA 框架为保护软件供应链提供了健壮的方法，这也是我们都应该追求的目标。无论你处在采纳路径的哪个位置，都要记住：和解决任何安全问题的新方法一样，我们需要留意它带来的新攻击面，以及攻击者可能利用我们工作的新方式。

在这个框架里，密钥检测与脱敏的重要性怎么强调都不过分。不法分子正在积极地寻找进入你环境的路径，而泄漏的凭据提供了一条捷径。好消息是，市面上有许多工具可以集成进你的工作流，自动扫描密钥。一旦发现，一点脚本就能把脱敏过程自动化，帮助你的所有文件摆脱明文凭据。

请确保当别人阅读你的 attestation 时，他们得到的是「可以信任你的产物」的证明，而不是一条通往你系统的非预期入口。

---

## 总结

- **盲区在于方向**：通常我们担心密钥从代码泄漏出去，而这里泄漏的载体是「为了证明安全」而生成的元数据文件，防护对象的身份反而成了风险源。
- **必然性的来源有两个**：密钥在运行时被展开（所以会经过构建过程），以及构建平台默认记录全部参数与输出（所以会被写进文档）。
- **脱敏的时机只有一个**：必须发生在 provenance 落盘、对外分发之前；分发之后再补救，只能追回已发出的所有副本，实际不可行。
- **工具是复用的**：日志脱敏的那套扫描器与规则库同样适用于 provenance，不需要为 SLSA 单独造轮子。
- **落地顺序**：pre-commit 阻止新增 → 构建期扫描覆盖存量 → 生成文档前脱敏 → 分发前校验，四步串起来才是闭环。
- **一句话概括**：可验证性与最小权限并不冲突——对外发布的元数据，应该只包含证明「产物可信」所必需的信息，而不包含打开你系统的钥匙。
