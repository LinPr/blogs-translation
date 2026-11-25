# 释放 in-toto：DevSecOps 的 API

> 原文标题：Unleashing in-toto: The API of DevSecOps
> 原文链接：https://www.cncf.io/blog/2023/08/17/unleashing-in-toto-the-api-of-devsecops/
> 发布日期：2023-08-17
> 原文作者：Aditya Sirish、Cole Kennedy

---

## 核心要点

- in-toto 把「供应链安全」从隐式信任换成显式证明：`layout` 事先声明每一步由谁执行、输入输出是什么，每步执行完产出一份**带密码学签名的 attestation**，事后可逐条校验。
- 它是达到 [SLSA Level 3](https://slsa.dev/levels) 并满足 SSDF 合规要求的一条路径——不是再装一个扫描器，而是给整条流水线补上可验证的证据链。
- in-toto 的定位是「meta-API」：SonarQube、Aqua Security、Okta、Chef InSpec 各输出自己的 attestation，由 in-toto 统一成同一种可校验的格式，工具之间因此有了「共同语言」。
- 已有工具链可以直接接入：`Witness`、`SLSA Generator`、`Cosign` 提供 Sigstore 集成，`Syft` 已支持把 SBOM 包在 in-toto attestation 里，`Archivista` 专门存储 attestation。
- 与 TUF 组合能补上「分发」这一环——Datadog 用这套组合保护其 Agent Integrations 的发布；NPM 也已开始为包的 provenance 生成 in-toto attestation。
- 落地不是一键完成的：需要规划、测试，往往还要写自定义工具，在你所用工具的 API 与 in-toto 元数据之间做转译。

## 导读

DevSecOps 的口号喊了几年，真正卡住的从来不是「要不要左移」，而是「怎么证明它真的左移了」。这篇文章给出的答案是 in-toto：把软件供应链拆成步骤、写成 `layout`、每步留下签名证据。文章解释了 layout 与 attestation 两层的分工，说明为什么这套东西可以充当各种安全工具之间的「API」，并用生态里已有的实现（Sigstore 系列工具、Archivista、GUAC、TUF）说明它不只是论文。读完之后你能判断：in-toto 解决的是「证据」问题而不是「检测」问题，以及在什么边界条件下值得引入。

---

## 集成革命

身处 DevOps 世界，你对 DevSecOps 这个热词大概不会陌生——把安全嵌入开发流程内核的策略。这种「左移」思路追求的是从项目一开始就「更安全地构建」，而不只是「构建得更好」。但真正的挑战在于把这一策略**运营化**：我们怎么确认自己的安全实践、策略与流程，在整条软件供应链上被一致且有效地执行？又怎么保证软件制品符合组织的风险策略？

就像 [Kubernetes](https://kubernetes.io/) 和 [Terraform](https://www.terraform.io/) 这类 API 已经成为 DevOps 的基石一样，如今出现了一个正在塑造 DevSecOps API 版图的工具——[in-toto](https://in-toto.io/)。它很可能就是 DevSecOps 那个决定性的 API，为一条集成且安全的开发流程铺路（原文在此处被截断，末词缺字母）。

## in-toto：软件供应链的守门人

先看 in-toto 具备什么能力。它起源于[纽约大学 Tandon 工程学院的 Secure Systems Lab](https://ssl.engineering.nyu.edu/)，后来被[云原生计算基金会](https://www.cncf.io/)接纳。立项时的目标清晰且稳健：通过为软件供应链的完整性提供**端到端的全面保证**，把「基于证据」的方法引入软件系统安全。它带来的是一次从隐式信任到显式证明的转变，也是 DevSecOps 的一次演进。这条路既能达到 [SLSA Level 3](https://slsa.dev/levels)，也能满足 SSDF 的合规要求，从而提升系统的安全性与可靠性。

它的工作方式是：定义一系列步骤来刻画你的软件供应链——从编码、测试到打包、部署。每一步都包含责任方（人或工具）、必需的输入、期望的输出，以及该步骤执行环境的细节。这些步骤被记录在一份 `layout` 里，本质上就是整个流程的蓝图，与组织的安全与合规要求对齐。layout 还包含对软件预期执行环境的规格说明。重要的是，组织可以维护多份 layout，分别对应不同执行环境中不同的风险等级：高保证环境在 layout 里的要求会比低保证环境更严格，从而在各种运营场景下兼顾适应性与安全性。

随后，每一步完成时，in-toto 都会生成元数据，也就是 **attestation**，记录该步骤执行的细节，包括环境、materials 与 products，并由密码学签名背书。这就提供了一份健壮可靠的记录：谁在什么地方、以什么方式做了什么。

你可能已经熟悉一些流行的 attestation 类型，比如 [OpenVEX](https://github.com/openvex/spec) 和 [SLSA attestation](https://slsa.dev/provenance)，但由于软件供应链上步骤繁多，这些只是所有可能 attestation 中的一部分。每种 attestation 类型在保障链条安全上都扮演特定角色。要记住的是，这些 attestation 可以横跨大量工具与阶段，包括供应商风险、编码、部署，以及为某个组织或流程专门定制的自定义步骤。

更进一步，还有额外的数据层可以包裹在这些 attestation 之外，例如 [SARIF](https://sarifweb.azurewebsites.net/) 与 [SBOM](https://www.ntia.doc.gov/SBOM) 文档，为安全分析增加更多深度与细节。[Syft](https://github.com/anchore/syft) 这类项目已经支持生成包裹在 in-toto attestation 里的 SBOM。把 in-toto 与这些工具、attestation 一起使用，组织就能对软件供应链维持严格且端到端的视图。这种由密码学证明支撑的整体视图确立了 provenance，在每一个阶段保障链条完整性，并带来可追溯性、可问责性，以及最重要的一点——对所交付软件的信任。

下图是这条链路的样子：

{{< figure src="/images/posts/cncf/490-unleashing-in-toto-the-api-of-devsecops/01-layout-attestation.svg"
    caption="layout 声明每一步的负责人、输入与输出；每步执行完写出一份签名 attestation，串起来就是可校验的供应链证据链。" >}}

## 为什么说 in-toto 是 DevSecOps 的 API

读到这里你可能会想：「说得不错，但这怎么就让它成了 DevSecOps 的 API？」答案在于**集成**的力量。构建 DevSecOps 流水线时，你需要一种方式把全部工具、流程与数据聚到一起；你需要一门「共同语言」，让所有人——准确说是所有工具——都能理解并用它有效协作。in-toto 就在这里登场。

想一下：in-toto layout 里的每一个步骤，都可以对应 DevSecOps 流水线里某个具体的工具或流程，而 in-toto 生成的 attestation 就是那个工具运行与产出的记录。这些步骤可能涉及 [SonarQube](https://www.sonarqube.org/) 这类静态代码分析工具、[Aqua Security](https://www.aquasec.com/) 这类容器安全平台、[Okta](https://www.okta.com/) 这类身份与访问管理工具，甚至 [Chef Inspec](https://www.chef.io/products/chef-inspec/) 这类自动化合规工具。每个工具输出自己的 attestation，再回流到 in-toto。

于是，in-toto 就像一种「meta-API」，充当这些不同工具及其各自 API 之间的桥梁。它让这些工具「说同一种语言」、无缝地协同工作，同时保障软件供应链的完整性与安全性。

{{< figure src="/images/posts/cncf/490-unleashing-in-toto-the-api-of-devsecops/02-meta-api.svg"
    caption="layout 的一步可以对应多个工具：静态分析、容器扫描、身份、合规各出 attestation，in-toto 负责把它们统一成同一种可校验的证据。" >}}

## 用 in-toto 把信任实例化

信任是安全里至关重要却常被忽略的一环。保证一个制品可信，并不只是检测和缓解威胁；它还意味着有意识地设计与管理系统，使其对这些威胁具备韧性。

in-toto 通过为软件供应链提供密码学上健壮、端到端的完整性保证来培育信任。前面提到的 in-toto layout 让用户可以定义供应链上每个阶段的输入与输出；为了校验 materials 与 products 的完整性，它在每个阶段对这些已定义的输入输出施加密码学哈希。

在 layout 评估（layout evaluation）期间，in-toto 会验证每份 attestation 的输入与输出是否与 layout 中规定的规则一致。把 in-toto 完整集成进你的 DevSecOps 策略后，你就能确保开发流程中的每一步都被准确记录、安全执行，确认流程的任何环节都没有被篡改。

> 💡 **译注**：为什么「哈希 + 签名」就够了？因为 in-toto 不检测漏洞，它只回答一个更基础的问题——**这一步的输入是不是上一步真正的输出，执行者是不是 layout 里指定的那个**。哈希把「内容」钉死（改动一字节就对不上），签名把「执行者」钉死（没有私钥就伪造不出 attestation）。漏洞扫描器的结论可能过时，但这套证据链不会：它证明的是「流程按约定跑过」，这是合规审计真正要的东西。

{{< figure src="/images/posts/cncf/490-unleashing-in-toto-the-api-of-devsecops/03-trust-shift.svg"
    caption="in-toto 换掉的不是工具，而是信任的来源：从「我们相信流程会照做」变成「流程可以自证照做过」。" >}}

[Witness](https://github.com/testifysec/witness)、[SLSA Generator](https://github.com/slsa-framework/slsa-github-generator) 和 [Cosign](https://github.com/sigstore/cosign) 这些实现提供了 Sigstore 集成，让生成与签名 in-toto 元数据变得容易。

## in-toto 不断扩张的生态

in-toto 生态的持续扩张与多元化，正是它在 DevSecOps 领域影响力与适用性不断增长的证明。它能与 [Jenkins](https://www.jenkins.io/)、[GitLab](https://about.gitlab.com/) 这类成熟平台无缝集成，也能对接 [SolarWinds 的下一代构建系统](https://www.solarwinds.com/resources/whitepaper/setting-the-new-standard-in-secure-software-development-the-solarwinds-next-generation-build-system) 这类较新的实践，从而放大自身的作用范围与功能。

[Archivista](https://github.com/testifysec/archivista) 与 Graph for Understanding Artifact Composition（[GUAC](https://security.googleblog.com/2022/10/announcing-guac-great-pairing-with-slsa.html)）这类新兴工具，正在利用 in-toto 的 attestation 来提升软件供应链的可见性、加深对它的理解。

in-toto 的适应性也体现在它被广泛用于各类项目：从 Lockheed Martin 的开源软件物料清单与安全 S3C 工具集 Hoppr，到[ SolarWinds 在 SUNBURST 事件后的基础设施重构](https://www.solarwinds.com/securityadvisory)，in-toto 的能力正在不同平台上被认可和使用。

[Witness](https://github.com/testifysec/witness) 这类工具进一步体现了 in-toto 的多功能性与可扩展性。它是一个可插拔框架，[TestifySec 对 in-toto 的实现](https://github.com/testifysec/witness)支持使用并校验自定义和标准化的 predicate 类型，提供了很高的定制自由度。它内置一个 attestation predicate 库，可按需裁剪以适配具体场景，这也凸显了 in-toto 生态的适应能力。这个生态不是静态的，而是在持续演进以支持新的 predicate 类型，从而适应不断变化的软件供应链安全需求。

此外，in-toto 与 The Update Framework（[TUF](https://theupdateframework.io/)）的结合增强了 attestation 的效果。TUF 是一个以安全为中心的软件更新系统。[Datadog](https://www.datadog.com/) 把 TUF 的分发模型与 in-toto 的可信完整性结合起来，为其 Agent Integrations 的发布提供安全保障。[Archivista](https://github.com/testifysec/archivista) 是专门存储 in-toto attestation 的服务，其维护者正在推进对 TUF 仓库的支持。这将让组织能够为软件制品规定一份持续更新、具备权威性的策略。

每一次集成都强化了 in-toto 的适应能力，也强化了它促进跨平台、跨工具沟通的潜力。不断壮大的 in-toto 宇宙巩固了它在 DevSecOps 未来演进中的基石地位，也凸显了它在提升软件供应链安全上的关键作用。

## DevSecOps 的未来

有 in-toto 充当 DevSecOps 的 API，你可以把整个软件开发生命周期理顺，降低安全失误的风险，并让团队内部的沟通与协作更有效。重点不只是「构建安全的软件」，而是「安全地构建软件」，in-toto 则是把整套 DevSecOps 策略黏合起来的那层胶。

不过要注意，这不会一蹴而就。当下要有效实施 in-toto，仍需要细致的规划、测试，可能还要写一些自定义工具，在你所用工具的 API 与 in-toto 元数据之间做转译。

但伴随这些挑战而来的，是软件安全达到新层次的机会——覆盖整个生命周期，从开发最早期到部署最后阶段。在那个未来里，安全不是待勾选的复选框，而是我们构建的软件中固有的一部分。

## 参与社区

参与 in-toto 的方式有不少。in-toto 社区正在推进一些令人兴奋的工作，例如增强 [layout](https://github.com/in-toto/ITE/pull/49) [能力](https://github.com/in-toto/ITE/pull/50)。与此同时，维护者与更广泛的社区正在定义[新的 attestation 类型](https://github.com/in-toto/attestation/blob/main/docs/new_predicate_guidelines.md)以适配各种用例，在 in-toto 工具链中实现它们，并与相关工具的维护者合作完成集成与部署。这些都是直接为项目做贡献的方式。另一种参与方式是跟进正在进行的采用案例：例如 NPM 最近开始支持为[包 provenance](https://github.blog/2023-04-19-introducing-npm-package-provenance/) 生成 in-toto attestation，并正在推进记录新版本包的发布；OpenSSF 的 Securing Software Repositories 工作组也提议为 [Homebrew 中的 provenance 生成 in-toto attestation](https://github.com/ossf/wg-securing-software-repos/pull/20)——Homebrew 是 macOS 上广泛使用的包管理器。

想入门 in-toto 社区，可以参加下一次[社区会议](https://hackmd.io/@lukpueh/ry_e70Qqw)。in-toto 社区在[每月第一个周五](https://tockify.com/cncf.public.events/monthly?search=in-toto)开会。你也可以通过 [CNCF Slack 工作区](https://cloud-native.slack.com/archives/CM46K2VT2)、[GitHub](https://github.com/in-toto) 以及[邮件列表](https://groups.google.com/g/in-toto-public)联系社区。

---

## 总结

- **in-toto 解决的是「证据」问题，不是「检测」问题**：它不判断代码有没有漏洞，只负责证明每一步由谁执行、输入输出是否与声明一致。它和 SAST、容器扫描是互补关系——那些工具检查内容，in-toto 给它们的结论盖章。
- **layout 是策略，attestation 是事实**：layout 写在前面、由人定义、可以按环境分级（高保证 vs 低保证）；attestation 在执行时生成、带签名、不可篡改。两者的关系类似策略与审计日志，但多了一层密码学校验。
- **「meta-API」的说法要落在集成成本上理解**：它的价值不在多一种格式，而在于把 N 个工具的产出收敛成一种可统一校验的证据。代价也在这里——现有工具大多不会原生输出 in-toto 元数据，转译层往往得自己写。
- **别把它当合规插件**：文章明确说落地需要规划与测试。SLSA Level 3 与 SSDF 是这条路的**结果**，不是打开开关就有的东西；先想清楚哪些阶段值得纳入 layout，比一开始就铺满整条链更可行。
- **生态已经足以支撑选型**：Sigstore 一侧有 Witness、Cosign、SLSA Generator，存储一侧有 Archivista，图分析一侧有 GUAC，分发一侧可以用 TUF 补。真正缺的通常不是工具，而是组织内「谁负责维护 layout」这个角色。
