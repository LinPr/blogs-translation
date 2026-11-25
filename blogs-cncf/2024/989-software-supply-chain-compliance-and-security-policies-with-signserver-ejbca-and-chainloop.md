# 用 SignServer、EJBCA 和 Chainloop 实现软件供应链合规与安全策略

> 原文标题：Software supply chain compliance and security policies with SignServer, EJBCA, and Chainloop
> 原文链接：https://www.cncf.io/blog/2024/10/25/software-supply-chain-compliance-and-security-policies-with-signserver-ejbca-and-chainloop/
> 发布日期：2024-10-25

---

## 核心要点

- 供应链元数据（SBOM、VEX、CVE 扫描、QA 报告等）正在成为「能不能部署」的判断依据，但**未经签名、无法验证来源的元数据不仅无用，甚至有害**。
- Chainloop 与 Keyfactor 的集成提供两条签名路径：**SignServer 远程签名**（私钥留在 HSM 内）与 **EJBCA 本地签名**（用短生命周期证书，体验接近 Sigstore Fulcio 的 keyless）。
- 远程签名只需一条命令指定 worker：`chainloop attestation push --key signserver://mysignserver/my-signing-worker`，签名与 DSSE envelope 封装由集成完成。
- 本地签名模式下客户端**完全不需要接触 PKI**：Chainloop 用 CLI 身份向 EJBCA 换取短期证书，无需提供任何签名材料，连 `--key` 参数都省掉。
- 验签只需要签名方公钥 + EJBCA 签发的 CA 链，且 EJBCA 正是给 SignServer worker 颁发签名证书的那个 CA——一条信任链贯穿两种模式。
- 元数据可信只是第一步；把它变成「可执行策略」（Rego + OPA）才是最终目的，下一篇文章将把这套架构推进到密钥全部 HSM 托管、策略自动裁决。

## 导读

软件供应链安全真正难的地方不是「生成证据」，而是「让证据可信、可验、可裁决」。这篇由 Keyfactor 与 Chainloop 联合撰写的文章给出了一个具体拼装方案：Chainloop 做证据库，Keyfactor 的 EJBCA 做 CA，SignServer 做签名服务，三者串起来就能产出带签名、可验签、存进 OCI registry 的 in-toto attestation。文章最值得读的部分不是产品介绍，而是它把两种签名模式（远程 vs 本地）的信任边界讲清楚了：谁持有私钥、客户端要不要碰 PKI、验签材料从哪来。读完你能判断自己的流水线该选哪条路，也能看出这套方案离「自动化合规」还差哪一步。

---

软件供应链是编写、测试、打包和分发软件时执行的一系列步骤。在这个过程中，每一步都会产生关于「构建了什么、如何构建的」信息，这些信息就是元数据。

软件物料清单（SBOM）是供应链元数据的一个典型例子，但更多类型的元数据散布在你的软件交付生命周期中：QA 测试与报告、CVE 扫描、VEX、法律/安全/架构评审等等。

企业**正开始依赖这些元数据做出关键决策**，比如某个应用能否部署到银行系统、它是否存在漏洞、是否合规等等。这些决策的动机可能是想提升安全态势、[达到某个特定的 SLSA 等级](https://slsa.dev/spec/v0.1/levels?)，也可能纯粹是被现行法规推动——比如美国的 [EO 14028](https://www.cisa.gov/topics/cybersecurity-best-practices/executive-order-improving-nations-cybersecurity)，或者即将出台的欧盟[《网络弹性法案》](https://digital-strategy.ec.europa.eu/en/library/cyber-resilience-act)（Cyber Resilience Act）。

**然而，无法被信任的元数据毫无用处，甚至有害。**

这正是 Chainloop 与 Keyfactor 合作的原因：把 Chainloop 的模块化、基于证据的元数据存储平台，与 Keyfactor 的企业级 PKI 方案 EJBCA、SignServer 集成起来。这些集成让组织能够收集、验证、信任并保护其软件供应链所产生的元数据。

今天我们介绍两个集成：**使用 Keyfactor SignServer 的远程签名，以及使用 Keyfactor EJBCA 短期证书的本地签名。**

实现这些集成之后，你就拥有了一个坚实的基础，可以开始把这些元数据变得**可执行**——用于实现自动化策略，控制哪些东西允许在你的环境中运行。

## 用 Chainloop、SignServer 和 EJBCA 搭建元数据证据库

[Chainloop](https://github.com/chainloop-dev/chainloop) 是一个开源证据库，用于存放软件供应链证明（attestation）、软件物料清单（SBOM）、VEX、SARIF、CSAF 文件、QA 报告等等。发送给 Chainloop 的元数据会被证明、签名、评估、路由和存储。

Chainloop 提供的是一套有明确主张、但可插拔的端到端方案。本文概述如何配置一个搭配 SignServer 与 EJBCA 的 Chainloop 实例。最终结果是一套端到端方案：生成用 SignServer 和 EJBCA 签名的 in-toto 证明，并存放在 OCI registry 中。

在开始之前，你需要 SignServer、EJBCA 和 Chainloop 已经运行起来。

- 想了解如何以 Docker 容器方式上手 EJBCA Community，可以参考[快速入门指南 – 以客户端证书认证访问方式启动 EJBCA 容器](http://20.91.210.51:8090/display/EJBCADS/Quick+Start+Guide+-+Start+EJBCA+Container+with+Client+Certificate+Authenticated+Access)。
- 想了解如何以 Docker 容器方式上手 SignServer Community，可以参考[快速入门指南 – 以客户端证书认证访问方式启动 SignServer 容器](https://doc.primekey.com/signserver/tutorials-and-guides/quick-start-guide-start-signserver-container-with-client-certificate-authenticated-access)。
- 部署 Chainloop 时，你可以用这个 [docker compose 文件](https://github.com/chainloop-dev/chainloop/tree/main/devel#labs-environments)跑一个本地实例，也可以用 [Chainloop Helm Chart](https://github.com/chainloop-dev/chainloop/tree/main/deployment/chainloop) 部署到 Kubernetes 集群。

现在你应该已经有了运行中的 SignServer、EJBCA 和 Chainloop 实例，但 Chainloop 还没有配置为使用它们！默认情况下，Chainloop 会用 Sigstore Cosign 的密钥对来签证明。

让我们改掉这一点。Keyfactor 与 Chainloop 合作提供了两种签署证明与制品的集成，让你可以带上自己的 PKI：**用 SignServer 做远程签名**，以及**用 EJBCA 短期证书做本地签名**。

### 使用 SignServer 远程签名

SignServer 是一款通用、高性能的开源代码签名软件，支持安全的密码学签名操作。它可以对各种类型的工作负载进行数字签名，包括代码、制品、证明和容器，以保证软件的完整性与真实性。更多信息参见 [signserver.org](http://signserver.org)。

这个集成允许用户在把证明载荷发送给 Chainloop 存储之前，先把它发给 SignServer 的某个 worker。可以把它理解为类似 KMS 的做法：客户端环境能够访问 PKI 基础设施，并把数据送出去做远程签名。

这种方式的部分好处：

- 密钥可以存放在硬件安全模块（HSM）中，签名也在其中完成，从而获得额外的安全性
- 你可以把这个密钥继续用于其他 SignServer worker 的签名工作，处理流水线里的其他制品，比如二进制、文档等等

[这份指南：Use Keyfactor SignServer for attestation signing](https://docs.chainloop.dev/guides/signserver/)对这些集成讲得更细，但要点是：你只要执行推送证明的命令，就会由一个远程 SignServer worker 来签名，像这样。

```
> chainloop attestation push --key signserver://mysignserver/my-signing-worker
```

随后，集成会把需要签名的载荷发送给 SignServer，取回签名，并构造、存储证明的 DSSE envelope。

要验证载荷，只需让 Chainloop 用公钥和 CA 链来做校验。CA 链由 EJBCA 提供，而 EJBCA 也正是给 SignServer worker 签发签名证书的那一方。

```
> chainloop workflow run describe --digest sha256:a1b2c3 \
  --verify true \
  --cert my-worker-key.pem \
  --chain ManagementCA.pem
```

### 使用 EJBCA 短期证书做本地签名

EJBCA 是一个灵活、可扩展的开源 PKI（公钥基础设施）系统，可为 Kubernetes 工作负载、数字签名等广泛场景管理证书。更多信息参见 [ejbca.org](http://www.ejbca.org/)。

通过这个集成，Chainloop 可以配置为使用 EJBCA 作为证书颁发机构来生成短生命周期的签名证书，从而带来类似 Sigstore Fulcio「keyless」方式的体验。

与 SignServer 方式相比，有几个关键差异：

- 客户端不需要访问 PKI 基础设施，由 Chainloop 负责把 CLI 身份换取一张由 EJBCA 签名的短期证书，从而简化认证。
- 签名过程在客户端本地完成。
- 验签材料和最终证明可以选择导出为 [Sigstore Bundle](https://github.com/sigstore/protobuf-specs/blob/29cc69d6ad77fc399cd8357820d2b062d0e8a83c/protos/sigstore_bundle.proto#L111)，以便后续离线验证。

要启用这个特性，需要把 EJBCA 的配置加到 Chainloop Helm Chart 配置里，具体做法见[指南：Configure Chainloop to use EJBCA as CA](https://docs.chainloop.dev/guides/ejbca/#configure-chainloop-to-use-ejbca-as-ca)。配置完成后，证明流程不再需要提供任何签名材料，产出的证明会被自动签名。

```
> chainloop attestation push
```

下图把这两条签名路径的信任边界摆在一起：左边是「私钥不出 HSM」，右边是「客户端不碰 PKI」，两者的取舍点完全不同。

{{< figure src="/images/posts/cncf/989-software-supply-chain-compliance-and-security-policies-with-signserver-ejbca-and-chainloop/01-evidence-flow.svg"
    caption="证据链：元数据由 CLI 采集并推送，签名发生在入库之前，最终以 DSSE envelope 形式存进 OCI 证据库。" >}}

{{< figure src="/images/posts/cncf/989-software-supply-chain-compliance-and-security-policies-with-signserver-ejbca-and-chainloop/02-signing-modes.svg"
    caption="远程签名与本地签名：前者把私钥留在 SignServer/HSM 内由服务端签，后者由 Chainloop 换取 EJBCA 短期证书、在客户端本地签。" >}}

## 小结与下一步

要为软件供应链构建一个可信、健壮的安全框架，需要能在整个基础设施范围内强制执行安全策略的解决方案，包括 PKI、签名与证据库。借助今天介绍的两个集成，你得到了：

1. 生成并签名过的证明，保护元数据的完整性、防止被篡改。
2. 有了签名的元数据，你可以验证与签名私钥对应的证书，是由贵组织信任的证书颁发机构（EJBCA）签发的。
3. 通过 Chainloop 管理和打包元数据，你已经完成了组织与存储，这些数据可供审计，也能用来做出[可执行的策略决策](https://docs.chainloop.dev/reference/policies)。

### 那么，下一步是什么？

把 **Chainloop** 与 **EJBCA**、**SignServer** 组合起来构成 PKI，就为组织实现自动化合规与安全打下了基础。这让你领先一步，也能从容应对即将到来的法规或安全实践要求。

在下一篇文章中，我们将展示如何把安全与合规提升到下一个层次：在分段架构中对用 EJBCA 与 SignServer 短期证书签名的元数据运行 Rego 策略，其中所有密钥都由 HSM 保护并集中存储。敬请关注！

> 💡 **译注**：这里点出了整套方案真正的价值落点——签名只解决「证据没被改过」，Rego 策略才解决「这份证据是否允许放行」。把 OPA 摆在证据库的下游而不是签名环节里，是为了让「证据产生」和「准入裁决」解耦：同一份签过名的 SBOM 可以喂给不同的策略集，供不同环境（开发、预发、生产、银行客户）各自裁决。这也是为什么作者强调密钥必须 HSM 保护、集中存储——如果签名密钥能在流水线里被随意读取，后面所有策略裁决的信任前提就不成立了。

## 术语表

**软件证明（Software Attestation）**：软件证明是一份关于某个软件制品或一组软件制品的、经过认证的陈述（元数据）。更多信息参见 [slsa.dev](https://slsa.dev/)。其主要预期用途是作为输入提供给自动化策略引擎，例如 in-toto 和 Binary Authorization。

最流行的证明实现之一是 [in-toto](http://in-toto.io)，这是一个用于建模软件供应链元数据、步骤及其相互关系的开源框架。

**Open Policy Agent 与 Rego**：Rego 是用于为 Open Policy Agent（OPA）编写规则的语言，OPA 是一个帮助控制系统内哪些动作被允许或拒绝的工具。Rego 策略定义判定条件，决定某件事是否被许可，例如谁可以访问特定数据、谁可以执行特定操作。更多信息参见 [openpolicyagent.org](https://www.openpolicyagent.org)。

**Vulnerability Exploitability eXchange（VEX）**：VEX 文档（漏洞可利用性交换）用于传达软件产品中漏洞的状态。它由厂商或维护者产出，说明特定漏洞是否影响其产品，并就缓解或修复给出指引。

---

## 总结

- **问题定义很关键**：供应链的每个环节都在产元数据，但「不可信的元数据有害」——因为它会被用来做部署、合规这类高风险决策，错误证据比没有证据更危险。
- **两条签名路径应对两类组织约束**：能访问 PKI、且要求私钥永不离开 HSM 的，选 SignServer 远程签名；希望把 PKI 细节屏蔽在开发者之外、追求 keyless 体验的，选 EJBCA 短期证书本地签名。
- **验签的信任根是同一个 CA**：EJBCA 既签发 SignServer worker 的证书，也签发本地模式的短期证书，所以验签用 worker 公钥 + `ManagementCA.pem` 即可闭合信任链。
- **命令层面差异极大、小到容易被忽略**：远程模式要写 `--key signserver://...`，本地模式连 `--key` 都不用给——这个差别恰好对应「客户端是否持有签名能力」。
- **可审计 ≠ 可执行**：Chainloop 解决的是证据的组织、存储与可审计，真正的准入控制要交给下游的 Rego/OPA 策略；下一篇才能补上这一环。
- 一句话概括：**先让证据可验证，再让策略可执行**，顺序反了就会得到一套「签得很漂亮但没人敢用」的流水线。
