# 你的供应链安全吗？用 CNCF 的自评框架逐项核对

> 原文标题：Is your supply chain secure? Double check with our framework
> 原文链接：https://www.cncf.io/blog/2024/05/03/is-your-supply-chain-secure-double-check-with-our-framework/
> 发布日期：2024-05-03

---

## 核心要点

- 安全杂志（Security Magazine）的调研显示，**91% 的组织在 2023 年遭遇过软件供应链攻击**，攻击类型前三名依次是被利用的漏洞或错误配置、被窃取的密钥、数据泄露。
- IBM 2023 年《Cost of a Data Breach》报告给出的全球平均损失是 **445 万美元**，比过去三年上升 15%；51% 的受访组织表示计划增加安全预算。
- CNCF Security TAG 把供应链拆成四个自评面：**源码、物料、构建流水线、产物与部署**，每一面都给出了可以直接拿去问团队的具体问题。
- 四个面里最容易被忽略的是最后一环——「你产出的每一个制品，包括元数据和中间产物，是否都签了名？元数据的下发方式是否能被下游消费者验证？」这也是 SBOM / 签名的落点。
- 框架本身是一份清单，不是认证：它的价值在于把「我们供应链安全吗」这种无法回答的问题，换成二十来个可以回答「是 / 否 / 还没做」的问题。

## 导读

这是一篇很短的公告型文章，正文几乎全部由问题清单构成：CNCF Security TAG（安全技术咨询组）把软件供应链自查拆成源码、物料、构建流水线、产物与部署四段，每段给三到五个问题。它不解释背后的攻击模型，也不推荐具体工具，价值在于「可执行」——你可以在一次团队会议上顺着念完，然后立刻知道自己缺哪一块。文中的两个数字值得记住：91% 的组织在 2023 年遭遇过供应链攻击，平均损失 445 万美元。读完这篇你会得到一份可以直接用于内部评审的检查表。

---

安全的供应链是云原生安全的关键一环，而要把它做对并不容易，因为它覆盖的因素极其宽泛——从代码一直到流水线，乃至更远。

软件供应链的这个广度也让它变得脆弱。根据 Security Magazine 的一项调研，[91% 的组织](https://www.securitymagazine.com/articles/100402-91-of-organizations-faced-a-software-supply-chain-attack-last-year#:~:text=91%25%20of%20organizations%20faced%20a%20software%20supply%20chain%20attack%20last%20year,-By%20Security%20Staff&text=According%20to%20a%20recent%20report,attack%20over%20the%20last%20year.)在 2023 年遭遇过攻击。排名前三的攻击类型分别是：被利用的漏洞或错误配置、被窃取的密钥、数据泄露。供应链攻击的影响远超组织自身，还包括声誉受损、收入损失，甚至法律责任。事实上，IBM 的 [2023 年《数据泄露成本》](https://www.ibm.com/reports/data-breach)调研发现，攻击给全球组织造成的平均损失是 445 万美元，比过去三年上升了 15%。

毫不意外地，51% 的调研受访者告诉 IBM，他们所在的组织计划增加安全方面的支出。

所以，无论你的组织在「构建更安全的供应链」这条路上走到哪一步，多走几步从来不是坏主意。我们的安全技术咨询组（Security Technical Advisory Group）设计了一系列问题，供团队用来做更深入的排查。整个框架分成四个领域：源码、物料、构建流水线，以及产物与部署。

先从[校验源码](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/secure-supply-chain-assessment.md#verify-source-code)开始，问的问题包括：

- 你们是否要求提交必须签名？
- 你们是否使用 git hook 或自动扫描，来阻止把密钥提交进源代码管理？
- 你们是否定义了不可接受的漏洞风险等级？例如：不允许提交包含 Critical 或 High 级漏洞的代码。

接下来是[校验物料](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/secure-supply-chain-assessment.md#verify-materials)：

- 你们是否校验依赖满足质量与可靠性的最低门槛？
- 你们是否自动扫描依赖的安全问题与许可证合规性？
- 你们是否在依赖被下载/安装时自动执行软件成分分析（Software Composition Analysis）？

确保[构建流水线受到保护](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/secure-supply-chain-assessment.md#protecting-build-pipelines)：

- 你们是否使用加固过的、最小化的容器作为构建 worker 的基础镜像？
- 你们是否把构建与测试流水线当作 Infrastructure-as-Code 来维护？
- 除代码评审与最终签核之外，你们是否把构建流水线中的每一步都自动化了？

最后是[保护产物与部署](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/secure-supply-chain-assessment.md#protecting-artefacts-and-deployments)：

- 你们产出的每一个制品（包括元数据与中间产物）是否都签了名？
- 你们分发元数据的方式，是否能被产品的下游消费者验证？

[深入了解整个框架](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/secure-supply-chain-assessment.md)，但不要止步于此！

{{< figure src="/images/posts/cncf/806-is-your-supply-chain-secure-double-check-with-our-framework/01-four-areas.svg"
    caption="框架的四个面是串联而非并列的：上游任何一环没有可验证的产出，下游的签名和扫描都会失去意义。" >}}

6 月 26–27 日来西雅图参加 [CloudNativeSecurityCon North America 2024](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)，向云原生安全各个领域的专家学习并交流。

### [立即注册](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/register/)！[了解更多](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)

> 💡 **译注**：为什么这份清单把「签名」放在最后而不是第一位？因为签名的价值取决于它绑定的是什么。如果源码阶段没有签名提交、物料阶段没有 SCA、流水线阶段 worker 镜像没有加固，那么最后一环的签名只是给一个来源不明的产物盖了个章——它证明了「这个字节序列确实是这条流水线产出的」，却无法证明这条流水线本身没被污染。这也是 SLSA 分级把 Build 放在 Source 之后的原因：供应链安全的强度等于最弱的一环，而不是最强的一环。反过来说，如果你只想先做一件事，从「验证提交 + 依赖扫描 + 流水线即代码」入手，收益比直接上签名更大——因为你得先保证被签的东西是对的。

## 总结

- **这是一份自评清单，不是标准或认证。** 二十来个问题覆盖四段流程，用法是在团队内部逐条回答「是 / 否 / 还没做」，然后按缺口排优先级。
- **四个面是串联关系。** 源码、物料、构建流水线、产物与部署，上游的可信度决定下游的数量级；只做最后一环的签名，等于给未知来源的产物背书。
- **冒烟指标写在文里。** 91% 的组织在 2023 年遭遇过供应链攻击、平均损失 445 万美元，这两个数字是说服管理层投入预算时最省事的论据。
- **容易被跳过的三个具体项：** 提交签名、依赖安装时的 SCA、以及「中间产物也要签名」——原文特意用括号强调了 metadata 和 intermediate artefacts。
- **原文同时是一个活动推广。** 除框架本身外，其余内容指向 CloudNativeSecurityCon North America 2024（6 月 26–27 日，西雅图）；读的时候把这两块分开看即可。
