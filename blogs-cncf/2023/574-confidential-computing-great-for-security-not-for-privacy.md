# 机密计算：安全上很强，隐私上不够

> 原文标题：Confidential computing: great for security, not for privacy
> 原文链接：https://www.cncf.io/blog/2023/10/24/confidential-computing-great-for-security-not-for-privacy/
> 发布日期：2023-10-24

---

## 核心要点

- 机密计算（Confidential Computing，CC）用 CPU 强制把 enclave 与 hypervisor 隔开，密钥与远程证明都由硬件持有，确实把「需要信任的东西」减少了一些。
- 但它挡不住美国 CLOUD Act 与 FISA：AWS 的根信任是 Nitro 系统，Azure/Google 的根信任是 AMD（加州圣克拉拉），信任链最终落在美国司法辖区内。
- 磁盘加密密钥仍在云厂商手里：Azure 默认代管机密 VM 的磁盘密钥，要真的「尽可能机密」，必须自己持钥、在远程证明通过后再交给 VM。
- 同态加密理论上能实现「使用中加密」，但至少比明文处理慢 100 倍，目前没有实用落地；所以「加密一切就能用美国云」是行不通的。
- EDPB 在 2020 年就说清楚了：加密与否不是重点，**谁能拿到数据**才是；作者结论是选本司法辖区内的服务商。

## 导读

这篇文章要回答一个问题：美国大型云都在宣传机密计算，欧洲公司是否终于可以放心把数据交给它们，并认为云厂商不再是有权访问数据的 sub-processor？作者先把「安全」与「隐私」拆开——前者防攻击者，后者防未经授权的使用（包括外国政府）——再沿着 CLOUD Act / FISA 的法律现实，逐条检查传输中、静态、使用中三种加密状态下谁掌握密钥。落点很硬：机密计算降低了需要信任的对象的数量，但根信任还是云厂商和芯片厂商，而它们都在美国；真正的解法是选本辖区的供应商。

---

本文细看机密计算（confidential computing，CC）。它是什么？承诺了什么？配得上它的热度吗？以及，企业是否终于可以把数据托付给云厂商，并且真的相信有了 CC 就不必再把云厂商当成一个有权访问数据的 sub-processor？

美国的大型云厂商，比如 [AWS](https://aws.amazon.com/blogs/security/tag/confidential-computing/)、[Azure](https://azure.microsoft.com/en-us/solutions/confidential-compute/) 和 [Google](https://cloud.google.com/confidential-computing)，都在宣扬：得益于机密计算能力，它们的云现在比以往更安全。然而我们在欧盟，关心的**不只是**安全。

我们同样关心**隐私**。事实上，欧洲数据保护委员会（EDPB）在 2020 年就通过 [Recommendation 01/2020](https://edpb.europa.eu/our-work-tools/our-documents/recommendations/recommendations-012020-measures-supplement-transfer_en) 明确表示：他们对「静态加密」「传输加密」「使用中加密」这类大词并不买账。他们真正关心的是——**谁能够（以及谁不能）拿到数据**。

## 隐私与安全的区别是什么？

先确保我们清楚理解隐私与安全的区别。这是理解 CC 的收益与局限的关键。

**安全是指保护数据免受攻击者侵害。** 换句话说，数据的机密性、完整性与可用性（常被戏称为 CIA）应当能抵御对手。对手既可能是所谓「脚本小子」——偷数据、搞瘫系统只为好玩，也可能是拥有预算、靠[收取赎金来资助行动](https://en.wikipedia.org/wiki/Vastaamo_data_breach)的成熟攻击者，甚至是有国家背景的赞助者。据认为，他们也有[路线图、按 sprint 工作、并用 JIRA](https://youtu.be/3jGNjan6I3Y?t=270)。

**隐私是指保护数据免遭未经授权的使用**——包括外国政府的访问、AdTech，或者像 [Cambridge Analytica](https://www.nytimes.com/2018/04/04/us/politics/cambridge-analytica-scandal-fallout.html) 这样试图影响选举的组织。事实上我们现在已经知道，某些行业——AdTech 大概是最大的违规者——无法靠自律阻止自己把个人数据变现（参见法院裁决：[Google](https://thehackernews.com/2022/11/google-to-pays-391-million-privacy-fine.html)、[Meta](https://noyb.eu/en/irish-data-protection-authority-gives-eu-397-billion-present-meta#:~:text=2023%2C%20the%20Irish%20Data%20Protection,advertising%20on%20Facebook%20and%20Instagram.)、[Microsoft](https://iapp.org/news/a/cnil-issues-60m-euro-cookie-fine-to-microsoft/)）。在有用户同意的前提下，它们做的这些事是「可以」做的——但谁会同意呢？

更进一步，我们现在已经知道，各国政府都看到了把收集到的个人数据用于执法的巨大价值：有时是[好事](https://www.svt.se/nyheter/inrikes/flera-hundra-frihetsberovade-efter-encrochat)，有时是[坏事](https://www.theguardian.com/world/2013/jun/09/edward-snowden-nsa-whistleblower-surveillance)。真正的问题出现在：一个国家把本国国家安全置于另一个国家公民的隐私之上。这就引出了下一个话题——隐私与影响它的立法。

## 隐私与美国的 CLOUD Act、FISA 有什么关系？

美国已经明确表示，他们把国家安全与情报置于欧盟公民的隐私之上。我们[在博客里详细梳理过这条时间线](https://elastisys.com/the-gdpr-storyline/)，这里长话短说：

- 美国 CLOUD Act 与 FISA 允许美国政府[在几乎没有司法监督的情况下](https://noyb.eu/en/new-us-executive-order-unlikely-satisfy-eu-law)正式索取欧盟公民的数据。
- 美国政府可以通过所谓的[禁言令（gag order）](https://en.wikipedia.org/wiki/Gag_order)强制美国云厂商保持沉默。
- [美国云厂商被判承担美国 CLOUD Act 风险](https://iapp.org/news/a/why-this-french-court-decision-has-far-reaching-consequences-for-many-businesses/)，即便它们把数据存放在地理上位于欧盟的数据中心里。

注意，2023 年的欧盟-美国数据隐私框架（EU-US Data Privacy Framework）并没有改变上述任何一点。相反，这项充分性决定等于承认：美国针对欧盟隐私的侵犯**会**发生，它想做的是**规范**这种侵犯，而不是禁止它。

## 如果我把所有数据都加密，还能用美国云服务吗？

一个字：不能。

传输中加密没用。个人数据到达你的云厂商那里时就会被解密。例如 AWS 可以很轻松地在 Elastic Load Balancer 之后提供官方访问所需的数据，因为那正是数据被加密/解密的地方。加密密钥是云厂商提供的，还是所谓「客户托管加密密钥（Customer-Managed Encryption Key）」，都无关紧要——两种情况下，美国云厂商都能解密这些加密数据。

静态加密也没用。数据写入磁盘时确实被加密了。但你猜是谁在数据到达你的虚拟机或容器之前帮你解密的？没错，就是美国云厂商！同样，加密密钥怎么生成、由云厂商托管还是「客户托管」，都不改变这一点。

两种情况下，数据都是静态加密 + 传输加密，但它不会是**使用中加密**。而用加密形态处理数据，实际上正是云计算里的圣杯。[同态加密（homomorphic encryption）](https://en.wikipedia.org/wiki/Homomorphic_encryption)为使用中加密提供了理论基础，然而在本文写作时，它至少比处理未加密数据慢 100 倍。到目前为止，它还没有看到实用的落地实现。

组织必须问自己：为了继续用美国云厂商，就为了这个而在云账单上多付 100 倍，财务上说得过去吗？

{{< figure src="/images/posts/cncf/574-confidential-computing-great-for-security-not-for-privacy/02-encryption-vs-law.svg"
    caption="加密解决「谁能破解」，管辖权解决「谁能合法索取」；两列对照的正是文章的核心论点。" >}}

## 一句话说清机密计算怎么工作

不要信任云，去信任硬件厂商。但你能信任硬件厂商吗？

我们稍微简化了一些，但下面是一段「去掉术语、但仍大体准确」的机密计算技术描述：

- **硬件强制隔离。** 应用代码与数据（也就是容器或 VM）运行在所谓的 enclave 中。CPU 保证「云厂商的代码与数据」（也就是 hypervisor）无法访问 enclave 内的代码与数据。当 enclave 的数据进出内存时，硬件还会对它加密/解密。
- **硬件提供远程证明（remote attestation）。** 它（通过代码哈希与公钥密码学）向应用开发者证明：开发者确实在与自己的代码通信，且该代码确实运行在 enclave 中。硬件持有密钥，既包括加密密钥，也包括远程证明密钥。硬件「拉勾保证」自己没有安全漏洞、也没有后门去泄露密钥。密钥属于一条证书链，可以一路追溯到根证书。硬件与根证书共同构成你的信任根（root of trust）。

在 AWS 的例子里，负责强制隔离、提供远程证明、持有各类密钥的硬件是所谓的 [Nitro System](https://aws.amazon.com/ec2/nitro/)。在 Azure 与 Google Cloud 的例子里，它们使用搭载 [AMD SEV-SNP](https://www.amd.com/system/files/TechDocs/SEV-SNP-strengthening-vm-isolation-with-integrity-protection-and-more.pdf) 技术的 AMD 处理器。

这里必须停一下。要让硬件既快又安全，真的很难。在本文写作时，为部分 CC 实现提供支撑的 Intel SGX 已经被发现 [8 个安全漏洞](https://en.wikipedia.org/wiki/Software_Guard_Extensions#List_of_SGX_vulnerabilities)。AMD SEV-SNP 也[被发现存在安全漏洞](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-1013.html)。我们姑且闭一只眼，假定没有安全漏洞，来分析 CC 的价值。

{{< figure src="/images/posts/cncf/574-confidential-computing-great-for-security-not-for-privacy/01-trust-boundary.svg"
    caption="机密计算把云厂商的 hypervisor 挡在 enclave 之外，但信任链的终点仍是硬件厂商本身——这才是它挡不住法律请求的地方。" >}}

## 为什么机密计算挡不住美国 CLOUD Act 与 FISA？

换一种问法：「当我的数据以 CC 方式存放在美国云上时，机密计算（CC）能保护它不被美国 CLOUD Act 与 FISA 触及吗？」

这是个简单的「是」或「否」问题。很遗憾，答案是 **否**！但为什么？

我们要谈两件事：信任根与磁盘加密。

### 信任根

即便在机密计算里，你仍然需要信任某个东西。否则，你如何信任远程证明所需的那些度量值？

在 AWS 的例子里，信任根就是所谓的 AWS Nitro 系统。没错！你需要信任的正是那个[被法国法院判定承担美国 CLOUD Act 风险](https://iapp.org/news/a/why-this-french-court-decision-has-far-reaching-consequences-for-many-businesses/)的 AWS。

Azure 呢？它的信任根是 AMD，一家位于美国加州圣克拉拉的处理器厂商。所以无论你跑的是 Confidential VM 还是 Confidential Container，你都需要相信 AMD 会违反美国法律、拒绝美国当局要它交出你数据的请求。

如果我听起来很怀疑，那是因为我确实怀疑。[Lavabit 的停服与禁言令](https://en.wikipedia.org/wiki/Lavabit#Suspension_and_gag_order)，以及 [Apple 与 FBI 的加密之争](https://en.wikipedia.org/wiki/Apple%E2%80%93FBI_encryption_dispute)，都是「拒绝这类请求有多难」的证据。

### 磁盘加密

让我们从法律上那头显而易见的大象，转向技术上的那一头：你把磁盘加密密钥存在哪里？

记得我们前面写过，EDPB 并不在乎数据是否加密，重要的是**谁能使用加密密钥**。在 CC 中，内存是用存放在 AMD 处理器或 AWS Nitro System 里的密钥加密的。（现在明白为什么信任根这么重要了吧？）

但磁盘的加密密钥呢？我们当然需要加密磁盘，否则 Azure 只要把 VM 磁盘的内容倒出来，就能配合政府的访问请求。

如果我对 [Azure 的细则](https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-vm-overview#confidential-os-disk-encryption)理解正确，磁盘加密密钥是由 Azure 持有的。确实，如果你想从 Azure 拿到「尽可能机密」的状态，你需要**自己**保存磁盘加密密钥，并且只在**远程证明通过之后**才把它交给 Confidential VM 或 Container。

（🤓 极客细节：Confidential VM 可以生成一对临时公私钥，并在远程证明中把公钥发给你。这样你就能安全地把磁盘加密密钥发送给你的代码。所以理论上，你可以在 Azure 上实现「防 Azure」的磁盘加密，但目前的实际工作方式并非如此。）

## 要点

OpenSSL 开发者 Hugo Landau [说过这样一段话](https://www.devever.net/~hl/webcrypto)（强调是我们加的）：

> 如果一个密码系统的实现，是由它声称要防范的那个实体分发的，那么这个密码系统是不自洽的。

让这句话沉淀一下。

总结如下：

- 机密计算通过减少你需要信任的对象与人的数量，大幅提升了安全性。
- 机密计算让政府获取你的数据变得稍微麻烦了一点……但**并非不可能**！
- 但美国公司绝不可能为了你去违反美国法律。

归根到底，如果你真的在意数据不被美国政府获取，那就只有一个办法：**选择你所在司法辖区内的服务商**。

顺便一提，Elastisys 是一家完全由欧盟拥有并运营的托管 Kubernetes 平台服务商。我们帮助欧盟境内的公司加速创新，在快速开发应用的同时不牺牲安全性或数据隐私。

> 💡 **译注**：这篇文章的关键不是「加密强度够不够」，而是**信任链的终点在谁手里**。远程证明要成立，你必须先信任那台做度量的硬件；硬件由 AWS 或 AMD 制造，而这两家都在美国司法辖区内。所以 CC 把「信任云厂商」换成了「信任芯片厂商」，信任的数量减少了，但性质没变——一旦法律要求，终点仍然是那个必须服从的实体。这也是为什么作者把结论落回管辖权：技术能把破解成本推得很高，但推不到「让一家美国公司违法」的高度。

---

## 总结

- **安全与隐私是两个问题。** 安全防的是攻击者（机密性、完整性、可用性）；隐私防的是「有权者」的未授权使用，包括本国和外国的政府、AdTech。机密计算只部分回答前者。
- **CC 的真实收益：减少信任面。** enclave 让 hypervisor 读不到内存，远程证明让开发者确认「跑的是我的代码、跑在 enclave 里」；这是实打实的架构改进，值得用。
- **CC 的天花板：根信任仍在硬件厂商。** AWS 的 Nitro、Azure/Google 用的 AMD SEV-SNP，最终都落在美国公司身上；信任链越往上，越不是技术能解决的问题。
- **磁盘密钥是常被忽略的缺口。** 内存加密不等于磁盘加密，Azure 默认代管磁盘密钥；要做到「尽可能机密」，需要自带密钥并在远程证明通过后再下发。
- **「全加密就能用美国云」不成立。** 传输中与静态加密的解密点都在云厂商一侧；使用中加密目前只有 CC 一种现实手段，同态加密还差至少 100 倍的性能。
- 一句话：机密计算值得上，但它解决的是「少信任几个组件」，不是「不用信任任何司法机关」。
