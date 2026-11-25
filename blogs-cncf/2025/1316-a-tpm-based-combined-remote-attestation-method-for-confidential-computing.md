# 一种基于 TPM 的机密计算组合远程证明方法

> 原文标题：A TPM-based combined remote attestation method for confidential computing
> 原文链接：https://www.cncf.io/blog/2025/10/08/a-tpm-based-combined-remote-attestation-method-for-confidential-computing/
> 发布日期：2025-10-08

---

## 核心要点

- Intel TDX 与 AMD SNP 都把根信任（RoT）锁在 CPU 厂商手里，企业想自建合规与吊销策略时缺少抓手；本文提出让物理 TPM 与 TEE 原生报告**并存**，把 RoT 部分外移到企业自持的 TPM 上。
- 信任链被拆成四级：Privacy CA 证书 → AIK 证书 → vAIK 证书 → vTPM 证明报告，验证方逐级校验后再比对基线镜像。
- 每个 Confidential VM 启动时，SVSM 里的 vTPM 通过 KVM 自定义 hypercall 向物理 TPM 申请 vAIK 证书，vAIK 私钥不出 vTPM，报告由 vAIK 签名。
- 隔离方式按平台不同：AMD SNP 用 VMPL0（最高特权级）隔离 vTPM，Intel TDX 用 TD 分区。
- 该方案已在海光 CSV 平台投产，第一版承载真实业务；AMD SNP 与 Intel TDX 的支持正在开发中。
- 成本是这套方案的关键卖点之一：TPM 模块高度标准化、便宜、可插拔，适合大规模铺开。

## 导读

机密计算的信任根来自硬件，这既是它的安全性来源，也是它的枷锁——证明报告只能回溯到 Intel 或 AMD 的根证书，企业在合规审计、证书吊销、信任锚自定义上几乎没有话语权。这篇文章来自京东的机密计算工程师，讨论的正是在不完全放弃 TEE 安全性的前提下，把根信任「部分解耦」出来：用一颗物理 TPM 做企业侧的可信锚点，与 TEE 原生报告并存而非互斥。文中给出了注册、运行、验证三个阶段的完整流程，也给了 HyperEnclave、Azure vTPM 两个先行方案的取舍分析。读完之后你能判断这套混合证明架构适不适合自己的部署场景，以及落地时需要改动哪几层。

---

## 问题陈述

Intel TDX、AMD SNP 这类机密计算技术依赖硬件控制的信任根（Roots of Trust，RoT），天然把远程证明绑死在特定 CPU 厂商身上。这些方案能提供很强的安全保证，但对那些希望在可信执行环境（TEE）管理上获得合规性、透明度和自主权的企业来说，也带来了新的难题。由此引出两个关键问题：

- 组织能否在**不完全依赖厂商控制的 RoT** 的前提下，用上 TEE 的安全能力（内存加密、远程证明等）？
- RoT 能否被**部分解耦**，同时仍然维持可靠的安全保证？

## 场景

设想一家大型企业部署了 Intel TDX 或 AMD SNP 服务器，但要求 RoT 与第三方权威共享——可以是企业内部 CA，也可以是某个行业级信任锚，目的是获得独立验证能力和运维灵活性。它的目标是在保留 TEE 安全收益的同时，缓解厂商锁定问题。

## 现有的代表性做法

### 1. [**HyperEnclave**](https://www.usenix.org/conference/atc22/presentation/jia-yuekai)

- *优势：*
  - 完全与厂商无关，且开源。
  - 用 TPM 做证明，把对 CPU 厂商的依赖降到最低。
- *需要权衡的地方：*
  - 采用类似 SGX 的、基于进程的隔离模型。截至本文写作时，这与 TDX/SNP 生态的集成可能存在兼容性挑战。（HyperEnclave 未来可能支持 TDX，也可能在本文写作之后已经加上了支持。）
  - 现有 TEE 工作负载若要利用它的架构，可能需要额外的适配工作。

### 2. [**Azure vTPM**](https://learn.microsoft.com/en-us/azure/confidential-computing/how-to-leverage-virtual-tpms-in-azure-confidential-vms)

- *优势：*
  - 通过在机密 VM 中引入虚拟 TPM，实现了证明的部分解耦。
  - 与主流的机密计算（CoCo）平台无缝集成。
- *需要权衡的地方：*
  - 依赖 Azure 专有的 hypervisor 与 vTPM 实现，这会影响跨环境的透明度和可移植性。

## 我们的方案：TPM 与 TEE 集成的混合证明

我们提出一个统一的证明框架，把 TEE 原生报告（例如 TDX/SNP 的证明）与基于 TPM 的 quote 结合起来，让根信任在硬件和第三方权威之间共享。

这套方案为机密计算环境提供了一个混合根信任的证明框架，同时集成硬件可信执行环境（TEE）与可信平台模块（TPM），并支持灵活的 CA 管理。

下图是最终的信任链形态——注意它并不是取代 TEE 原生证明，而是在其上叠加一条企业可管理的证书路径：

{{< figure src="/images/posts/cncf/1316-a-tpm-based-combined-remote-attestation-method-for-confidential-computing/01-trust-chain.svg" caption="混合根信任的五级链条：物理 TPM 的 AIK 向上由 Privacy CA 背书，向下为每个 CVM 的 vAIK 签发证书，最终由 vAIK 签名的报告承载完整性度量值。" >}}

## 流程概览

### 1. 部署（注册）阶段

- 物理 TPM 生成证明身份密钥（Attestation Identity Key，AIK），并安全存储在 TPM 内部。
- AIK 私钥始终受保护、无法从 TPM 中导出；只有公钥会被导出。
- AIK 公钥被提交给 Privacy CA，由其签发 AIK 证书，从而为后续所有证明建立信任锚点。

### 2. 运行时阶段

- 每当一个新的机密虚拟机（Confidential VM，CVM）启动，运行在安全虚拟机监视器（Secure Virtual Machine Monitor，SVSM）中的 vTPM 实例会通过 KVM hypervisor 提供的自定义 hypercall 为自己的虚拟 AIK（vAIK）申请证书。该请求被转发到物理 TPM，由后者与 Privacy CA 协作签发 vAIK 证书。
- vTPM 负责该 CVM 的可信启动与完整性度量。
- CVM 内的应用通过 guest 内核提供的 `/dev/tpm-guest` 接口拿到 vTPM 证明报告。
- guest 内核请求 vTPM 为该 CVM 生成并返回一份 vTPM 证明报告。该报告由 vAIK 签名，从而在密码学上保证其来源与完整性。
- vTPM 集成方式：
  - 虚拟 TPM（vTPM）运行在安全分区内：
    - *AMD SNP*：使用 VMPL0（最高特权级）做隔离。
    - *Intel TDX*：利用 TD 分区来安全执行。

下图是运行时这一段请求与签发的往返路径：

{{< figure src="/images/posts/cncf/1316-a-tpm-based-combined-remote-attestation-method-for-confidential-computing/02-runtime-flow.svg" caption="CVM 每次启动都要重新走一遍 vAIK 证书签发：vTPM 通过 hypercall 把请求送到物理 TPM，再由 Privacy CA 完成背书。" >}}

### 3. 验证阶段

- 验证方检查证书链：CA 证书 → AIK 证书 → vAIK 证书 → vTPM 证明报告。
- 如果 vTPM 证明报告有效且签名正确，验证方从报告中提取度量值。
- 这些度量值会与基线镜像比对，以确认软件环境的完整性与预期状态。

### 4. 组合证明方式

- 基于 TPM 的证明与 TEE 原生证明在这个架构中共存，彼此不冲突。
- 这种联合证明机制允许同时采集、验证并合并 TPM 与 TEE 的证据，为硬件层和软件层都提供更强的安全保证。
- 组合后的证明报告给出一个综合的信任基础，同时利用 TPM 与 TEE 两种技术的长处。

该架构支持把 TEE 与 TPM 的证明证据聚合成一份组合证明报告，为硬件与软件完整性提供全面的信任保证。这种混合方式让企业可以灵活管理根信任锚点、提升透明度，并支持由可信第三方 CA 做独立验证。此外，我们的方案还有明显的成本优势：所需的 TPM 硬件模块高度标准化、模块化且价格低廉，使得这套架构在大规模部署时既实用又经济。

> 💡 **译注**：为什么「多一层 TPM」反而能省钱？关键在于 TPM 是**已经标准化多年的廉价芯片**，而厂商 RoT 的替代路径——自建 CA 体系、做定制固件、跟 CPU 厂商谈合规例外——每一条都比一颗 TPM 贵得多。真正的成本不在硬件，而在**流程**：AIK 证书的签发、轮换、吊销要有对应的 PKI 运营能力，vAIK 的按 CVM 签发频率又比传统「一台机器一张证书」高出一两个数量级。所以选这条路的企业最好已经有一套能自动化的内部 CA，否则省下的芯片钱会被 PKI 运维吃掉。另一个容易被忽略的点是：混合方案**不取消** TEE 原生证明，两条链同时存在意味着验证方要做两套校验逻辑，这是接受这套架构时必须付出的复杂度代价。

## 在海光 CSV 上的实现

当前方案已在海光 CSV 平台上完成开发并投入生产，第一版已经在支撑真实业务。该实现基于 CoCo/trustee 远程证明框架，后者为安全证明与信任管理提供了基础。此外，向 AMD SNP 与 Intel TDX 平台扩展支持的工作正在进行中，这将进一步提升这套混合证明架构的通用性与覆盖面。

## 组合方案的优势

- **厂商中立：** RoT 在 TEE 硬件与第三方 TPM 之间共享，降低了厂商锁定。
- **可定制的信任架构：** 让组织有能力定义和管理自己的 TEE 信任锚点与证明机制。
- **灵活且可扩展：** 架构高度灵活、易于扩展，支持接入多种硬件平台并适应不断演进的安全需求。
- **成本效益与大规模部署：** 借助标准化、模块化的 TPM 硬件，方案成本低，很适合经济的大规模部署。

下图把两条路线的取舍并排放一下：

{{< figure src="/images/posts/cncf/1316-a-tpm-based-combined-remote-attestation-method-for-confidential-computing/03-compare.svg" caption="纯 TEE 原生证明与企业自持信任锚的混合证明：前者简单但受制于厂商，后者多一层改造却换来了吊销与信任锚的自主权。" >}}

---

## 总结

- **问题本质是信任锚的归属，不是密码学强度。** TDX/SNP 的证明在技术上很强，但证书链的顶端只能是 Intel 或 AMD；企业要的是「我自己能定义、能吊销、能向审计方解释」的那一段。
- **混合而非替换是关键设计选择。** TEE 原生报告继续保留，TPM quote 作为并行的第二条证据源，这让方案能以增量方式落地，不必推翻已有的 CoCo/trustee 证明流程。
- **vTPM 是承上启下的那一层。** 它把「每台物理机一个 AIK」放大成「每个 CVM 一个 vAIK」，同时用 SVSM 里的安全分区（SNP 的 VMPL0 / TDX 的 TD 分区）保证自身不被 guest 篡改。
- **落地顺序上，先有 PKI 再有架构。** 方案对内部 CA 的自动化能力有硬依赖：vAIK 证书的签发频率远高于传统服务器证书，手动流程撑不住。
- **已验证的边界比宣传的更窄。** 目前只有在海光 CSV 上投产的实证，AMD SNP 与 Intel TDX 仍在开发中；把这套设计当作通用能力评估时要留意这一点。

一句话概括：**当硬件根信任不由你控制时，最实际的做法不是换硬件，而是在它旁边并排放一个你能控制的信任锚。**
