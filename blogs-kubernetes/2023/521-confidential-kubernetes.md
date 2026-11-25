# 机密 Kubernetes：用机密虚拟机与 enclave 提升集群安全性

> 原文标题：Confidential Kubernetes: Use Confidential Virtual Machines and Enclaves to improve your cluster security
> 原文链接：https://kubernetes.io/blog/2023/07/06/confidential-kubernetes/
> 发布日期：2023-07-06
> 原文作者：Fabian Kammel (Edgeless Systems), Mikko Ylinen (Intel), Tobin Feldman-Fitzthum (IBM)

---

## 核心要点

- 机密计算（Confidential Computing）要解决的是数据的第三种状态——**使用中（in use）**，靠硬件强制的 TEE 实现；传输中和静态数据的加密早已普及。
- 新一代 TEE 分成两个粒度：**进程级**（Intel SGX 的 enclave）与**虚拟机级**（AMD SEV-SNP、Intel TDX），后者无需改动应用与 OS，因此更适合承载 Kubernetes 节点。
- 五个安全属性要分开看：机密性、完整性、可验证性（Attestation）是 TEE 真正提供的；可用性在 TEE 范围之外；可恢复性依赖密封（sealing）与迁移机制。
- 性能代价实测不高：基于 AMD SEV-SNP 的机密 VM 开销 **< 10%，有时低到 2%**；SGX 则高度依赖应用与 SDK，适配良好时可控制在个位数百分比。
- Kubernetes 侧已有落地路径：Confidential Containers（CNCF sandbox）、Constellation、以及 Azure/GCP 托管集群的机密节点池；但托管方案**不提供机密的控制平面**，也不暴露节点证明能力。

## 导读

「上云」最大的心理障碍往往不是网络或运维，而是数据在别人的机器上以明文参与运算。机密计算给出的答案是：让 CPU 自己保证一段内存连 hypervisor 都读不到，并出具一份无法伪造的证明书。这篇文章把这条路线从硬件讲到集群：先厘清 TEE 的两种隔离粒度与五个安全属性，再逐个比较 AMD SEV、Intel SGX、Intel TDX 的实现差异与各自代价，最后落到 Kubernetes 上——Confidential Containers 怎么在 Pod 里放一个机密 VM、密钥如何以硬件证据为前提下发、托管云服务做到哪一步就停了。读完你会知道该用哪种 TEE，也清楚今天的能力边界在哪里。

---

在本文中，我们将介绍机密计算（Confidential Computing，CC）这一概念，用它来改善任何计算环境的安全与隐私属性。接着我们会展示云原生生态、特别是 Kubernetes，如何从这一新的计算范式中受益。

机密计算在云原生世界中并非首次提出。[机密计算联盟](https://confidentialcomputing.io/)（Confidential Computing Consortium，CCC）是 Linux 基金会下的一个项目社区，此前已围绕[定义与启用机密计算](https://confidentialcomputing.io/wp-content/uploads/sites/85/2019/12/CCC_Overview.pdf)开展工作。在其[白皮书](https://confidentialcomputing.io/wp-content/uploads/sites/85/2023/01/CCC-A-Technical-Analysis-of-Confidential-Computing-v1.3_Updated_November_2022.pdf)中，他们给出了采用机密计算的一个很好的动机：

> 数据存在三种状态：传输中、静态、使用中。……在数据的全部状态上保护敏感数据，如今比以往任何时候都更关键。密码学现在已被普遍部署，用于提供数据机密性（阻止未授权查看）与数据完整性（防止或检测未授权修改）。尽管保护传输中与静态数据的技术已普遍部署，第三种状态——保护使用中的数据——才是新的前沿。

机密计算旨在通过引入硬件强制执行的**可信执行环境**（Trusted Execution Environment，TEE），主要解决**保护使用中的数据**这一问题。

## 可信执行环境

十多年来，可信执行环境（TEE）就以[硬件安全模块](https://en.wikipedia.org/wiki/Hardware_security_module)（HSM）和[可信平台模块](https://www.iso.org/standard/50970.html)（TPM）的形式存在于商用计算硬件中。这些技术为受保护的运算提供可信环境。它们可以存储高度敏感的密码学密钥，并执行签名、加密数据等关键密码学操作。

TPM 面向低成本优化，因此可以集成到主板上，充当系统的物理信任根。为压低成本，TPM 的能力范围受限：它只提供少量密钥的存储，且只能完成密码学操作的一小部分子集。

相比之下，HSM 面向高性能优化，可为多得多的密钥提供安全存储，并提供先进的物理攻击检测机制。此外，高端 HSM 可被编程，从而编译并执行任意代码。代价是它们非常昂贵：AWS 的托管 CloudHSM [约 1.50 美元/小时](https://aws.amazon.com/cloudhsm/pricing/)，即每年约 13,500 美元。

近年来，一类新型 TEE 日益流行。[AMD SEV](https://developer.amd.com/sev/)、[Intel SGX](https://www.intel.com/content/www/us/en/developer/tools/software-guard-extensions/overview.html) 和 [Intel TDX](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-trust-domain-extensions.html) 等技术提供的 TEE 与用户空间紧密集成。它们不是面向特定用例的低功耗或高性能设备，而是保护普通进程或虚拟机，且开销相对较低。这些技术各有不同的设计目标、优势与局限，并可用于不同环境，包括消费级笔记本、服务器与移动设备。

此外还应提到 [ARM TrustZone](https://www.arm.com/technologies/trustzone-for-cortex-a)，它面向智能手机、平板、智能电视等嵌入式设备优化；以及 [AWS Nitro Enclaves](https://aws.amazon.com/ec2/nitro/nitro-enclaves/)，它仅在 [Amazon Web Services](https://aws.amazon.com/) 上可用，且威胁模型与 Intel、AMD 基于 CPU 的方案不同。

[IBM Secure Execution for Linux](https://www.ibm.com/docs/en/linux-on-systems?topic=virtualization-secure-execution) 让你可以在 IBM Z 系列硬件上，以可信执行环境内的 KVM guest 形式运行 Kubernetes 集群节点。你可以利用这种硬件增强的虚拟机隔离，在集群的多租户之间提供强隔离，并就（虚拟）节点的完整性提供硬件证明。

### 安全属性与特性集

下面几节我们将审视这些新技术带来的安全属性与附加特性。只有部分方案提供全部属性；我们会在各自的小节中进一步讨论每项技术。

**机密性（Confidentiality）** 属性确保信息在 TEE 内使用期间无法被查看。这为我们提供了广受期待的**保护使用中数据**的能力。取决于所用的具体 TEE，代码与数据都可能受到保护、不被外部查看。不同 TEE 架构的差异，以及它们在云原生场景中的用法，是设计端到端安全方案时的重要考量——尤其当你希望为敏感负载把**可信计算基**（Trusted Computing Base，TCB）压到最小时。CCC 近期制定了[通用词汇与配套材料](https://confidentialcomputing.io/wp-content/uploads/sites/85/2023/01/Common-Terminology-for-Confidential-Computing.pdf)，帮助解释在不同 TEE 架构下机密性边界画在哪里，以及这如何影响 TCB 的大小。

机密性固然好，但攻击者仍可以操纵或注入任意代码与数据让 TEE 执行，从而轻易泄露关键信息。**完整性（Integrity）** 则向 TEE 的拥有者保证：在运行关键计算期间，代码与数据都无法被篡改。

**可用性（Availability）** 是信息安全语境下常被讨论的基本属性。然而该属性超出了多数 TEE 的范围。通常它们会被某个更高层的抽象（CPU 本身、hypervisor 或内核）控制（关闭、重启……）。这么做是为了维持整个系统的可用性，而不是 TEE 本身的可用性。在云端运行时，可用性通常由云提供商通过服务等级协议（SLA）保证，且无法以密码学方式强制执行。

机密性与完整性本身只在部分场景下有用。举例来说，设想一个运行在远端云上的 TEE：你如何知道它是真实的，并且运行的正是你期望的软件？它可能是个冒名者，一旦你把数据发过去就被窃取。这个根本问题由**可验证性（Attestability）** 解决。证明（Attestation）让我们基于硬件自身签发的密码学证书，验证 TEE 的身份、机密性与完整性。该能力也可以远程证明的形式提供给机密计算硬件之外的客户端。

TEE 可以持有并处理那些早于或长于可信环境生命周期的信息——这可能跨越重启、不同版本或平台迁移。因此**可恢复性（Recoverability）** 是一项重要特性。数据与 TEE 的状态在写入持久化存储前必须被密封（sealing），以维持机密性与完整性保证。对这类密封数据的访问必须被明确定义。多数情况下，解封（unsealing）绑定到 TEE 的身份，从而确保恢复只能在相同的机密上下文中发生。

这未必会限制整个系统的灵活性。[AMD SEV-SNP 的迁移代理（migration agent，MA）](https://www.amd.com/system/files/TechDocs/SEV-SNP-strengthening-vm-isolation-with-integrity-protection-and-more.pdf)允许用户在保持 TEE 安全属性不变的前提下，把一台机密虚拟机迁移到另一套主机系统。

## 特性对比

本节将更深入地讨论具体实现，比较支持的特性并分析其安全属性。

### AMD SEV

AMD 的[安全加密虚拟化（Secure Encrypted Virtualization，SEV）](https://developer.amd.com/sev/)技术是一组用于提升 AMD 服务器 CPU 上虚拟机安全性的特性。SEV 会用每台 VM 唯一的密钥透明地加密其内存。SEV 还能计算内存内容的签名，该签名可以发送给 VM 所有者，作为初始 guest 内存未被篡改的证明。

第二代 SEV 被称为[加密状态（Encrypted State，SEV-ES）](https://www.amd.com/content/dam/amd/en/documents/epyc-business-docs/white-papers/Protecting-VM-Register-State-with-SEV-ES.pdf)，它在发生上下文切换时加密所有 CPU 寄存器内容，从而提供额外的、针对 hypervisor 的保护。

第三代 SEV，即[安全嵌套分页（Secure Nested Paging，SEV-SNP）](https://www.amd.com/system/files/TechDocs/SEV-SNP-strengthening-vm-isolation-with-integrity-protection-and-more.pdf)，旨在防止基于软件的攻击、降低内存完整性受损带来的风险。SEV-SNP 完整性的基本原则是：如果一台 VM 能读到一个私有（加密）内存页，它读到的必须始终是它最后一次写入的值。

此外，通过允许 guest 动态获取远程证明声明，SNP 增强了 SEV 的远程证明能力。

AMD SEV 是增量实现的，每代新 CPU 都会加入新特性与改进。Linux 社区把这些能力作为 KVM hypervisor 以及宿主/guest 内核的一部分提供出来。最早的 SEV 特性在 2016 年被讨论并实现——参见 2016 年 Usenix 安全研讨会的 [AMD x86 Memory Encryption Technologies](https://www.usenix.org/conference/usenixsecurity16/technical-sessions/presentation/kaplan)。最近的一次重大补充是 [Linux 5.19 中的 SEV-SNP guest 支持](https://www.phoronix.com/news/AMD-SEV-SNP-Arrives-Linux-5.19)。

[基于 AMD SEV-SNP 的机密 VM](https://azure.microsoft.com/en-us/updates/azureconfidentialvm/)自 2022 年 7 月起在 Microsoft Azure 上可用。类似地，Google Cloud Platform（GCP）提供[基于 AMD SEV-ES 的机密 VM](https://cloud.google.com/compute/confidential-vm/docs/about-cvm)。

### Intel SGX

Intel 的[软件防护扩展（Software Guard Extensions，SGX）](https://www.intel.com/content/www/us/en/developer/tools/software-guard-extensions/overview.html)自 2015 年起可用，随 Skylake 架构引入。

SGX 是一套指令集，让用户能够创建一个受保护、隔离的进程，称为*enclave*。它提供了一种反向沙箱：保护 enclave 不受操作系统、固件以及任何其他特权执行上下文的影响。

无论当前特权级别与 CPU 模式如何，enclave 内存都无法从 enclave 外部读写。调用 enclave 函数的唯一方式是通过一条会执行若干保护检查的新指令。其内存是加密的。窃听内存或把 DRAM 模块接到另一台系统上，得到的都只是密文。内存加密密钥在每次电源周期后随机变化。该密钥存储在 CPU 内部，无法访问。

由于 enclave 是进程隔离的，操作系统的库无法照原样使用；因此需要 SGX enclave SDK 来为 SGX 编译程序。这也意味着应用的设计与实现必须考虑可信/不可信隔离边界。另一方面，应用得以以非常小的 TCB 构建。

一种新兴的做法可以轻松过渡到基于进程的机密计算、避免构建定制应用，那就是使用库操作系统（library OS）。这类 OS 便于在 SGX enclave 内运行原生的、未修改的 Linux 应用。库 OS 会拦截应用对宿主 OS 的所有请求，并在应用不知情的情况下安全地处理它们——应用并不知道自己运行在 TEE 中。

下图对比两类 TEE 的隔离粒度，这正是选型时的分水岭：

{{< figure src="/images/posts/kubernetes/521-confidential-kubernetes/01-tee-granularity.svg"
    caption="进程级 TEE 把信任边界压到单个 enclave，TCB 最小但要重编应用；虚拟机级 TEE 保护整台 VM，应用与 OS 零改动，代价是 TCB 更大——这也是为什么「哪个更安全」没有统一答案，取决于你愿意为改造付多少成本。" >}}

第三代 Xeon CPU（即 Ice Lake Server，"ICX"）及之后的世代改用名为 [Total Memory Encryption - Multi-Key](https://www.intel.com/content/www/us/en/developer/articles/news/runtime-encryption-of-memory-with-intel-tme-mk.html)（TME-MK）的技术，使用 AES-XTS，放弃了消费级与 Xeon E CPU 所用的[内存加密引擎（Memory Encryption Engine）](https://eprint.iacr.org/2016/204.pdf)。这提升了可能的 [enclave 页缓存（EPC）](https://sgx101.gitbook.io/sgx101/sgx-bootstrap/enclave#enclave-page-cache-epc)大小（每 CPU 最高 512GB）并改善了性能。关于多路（multi-socket）平台上 SGX 的更多信息见[白皮书](https://www.intel.com/content/dam/www/public/us/en/documents/white-papers/supporting-intel-sgx-on-mulit-socket-platforms.pdf)。

Intel 提供了[受支持平台列表](https://ark.intel.com/content/www/us/en/ark/search/featurefilter.html?productType=873)。

SGX 可在 [Azure](https://azure.microsoft.com/de-de/updates/intel-sgx-based-confidential-computing-vms-now-available-on-azure-dedicated-hosts/)、[阿里云](https://www.alibabacloud.com/help/en/elastic-compute-service/latest/build-an-sgx-encrypted-computing-environment)、[IBM](https://cloud.ibm.com/docs/bare-metal?topic=bare-metal-bm-server-provision-sgx) 以及更多平台上使用。

### Intel TDX

Intel SGX 旨在保护单个进程的上下文，而 [Intel 的可信域扩展（Trusted Domain Extensions，TDX）](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-trust-domain-extensions.html)保护的是整台虚拟机，因此与 AMD SEV 最具可比性。

与 SEV-SNP 一样，TDX 的 guest 支持已[合入 Linux 内核 5.19](https://www.phoronix.com/news/Intel-TDX-For-Linux-5.19)。不过硬件支持要到 2023 年随 [Sapphire Rapids](https://en.wikipedia.org/wiki/Sapphire_Rapids) 落地：[阿里云提供](https://www.alibabacloud.com/help/en/elastic-compute-service/latest/build-a-tdx-confidential-computing-environment)受邀预览实例，[Azure 也已宣布](https://techcommunity.microsoft.com/t5/azure-confidential-computing/preview-introducing-dcesv5-and-ecesv5-series-confidential-vms/ba-p/3800718)其 TDX 预览机会。

## 开销分析

机密计算技术通过强隔离以及对客户数据与负载的增强保护带来了好处，但这些好处不是免费的。量化这一影响很有挑战性，且取决于许多因素：TEE 技术、基准测试、度量指标以及负载类型，都会极大影响预期的性能开销。

基于 Intel SGX 的 TEE 很难做基准测试，[多篇](https://arxiv.org/pdf/2205.06415.pdf)[论文](https://www.ibr.cs.tu-bs.de/users/mahhouk/papers/eurosec2021.pdf)[都说明了这一点](https://dl.acm.org/doi/fullHtml/10.1145/3533737.3535098)。所选的 SDK/库 OS、应用本身以及资源需求（尤其是大内存需求）都会对性能产生巨大影响。如果应用很适合运行在 enclave 中，可以预期个位数百分比的开销。

基于 AMD SEV-SNP 的机密虚拟机无需修改被执行的程序与操作系统，也更容易做基准测试。一份[来自 Azure 与 AMD 的基准测试](https://community.amd.com/t5/business/microsoft-azure-confidential-computing-powered-by-3rd-gen-epyc/ba-p/497796)显示，SEV-SNP VM 的开销 **< 10%**，有时低至 2%。

尽管存在性能开销，它应当足够低，从而让真实世界的负载能够运行在这些受保护环境中，并改善我们数据的隐私与安全。

## 机密计算与 FHE、ZKP、MPC 的对比

全同态加密（Fully Homomorphic Encryption，FHE）、零知识证明/协议（Zero Knowledge Proof/Protocol，ZKP）与多方计算（Multi-Party Computations，MPC）都是提供与机密计算类似安全保证的加密或密码学协议，但**不需要硬件支持**。

全（以及部分、某种程度的）同态加密允许人们在加密数据上执行加法、乘法之类的计算。它提供了「使用中加密」的属性，但不提供机密计算那样的完整性保护或证明能力。因此这两类技术可以[相互补充](https://confidentialcomputing.io/2023/03/29/confidential-computing-and-homomorphic-encryption/)。

零知识证明或协议是一种隐私保护技术（privacy-preserving technique，PPT），允许一方在不泄露数据其他任何信息的前提下，证明关于自身数据的事实。ZKP 可以替代机密计算，或与它一起使用，以保护涉及各方及其数据的隐私。类似地，多方计算让多方能够共同完成一项计算，即各方贡献自己的数据得到结果，而不向其他任何一方泄露数据。

## 机密计算的使用场景

前面介绍的机密计算平台表明，既可以对单个容器进程做隔离（从而把可信计算基降到最小），也可以隔离整台虚拟机。这已经催生了许多有趣且安全的项目：

### Confidential Containers

[Confidential Containers](https://github.com/confidential-containers)（CoCo）是一个 CNCF sandbox 项目，在机密虚拟机内部隔离 Kubernetes Pod。

CoCo 可以通过 operator 安装到 Kubernetes 集群上。该 operator 会创建一组 runtime class，用于在多个不同平台（包括 AMD SEV、Intel TDX、IBM Z 的 Secure Execution 以及 Intel SGX）的 enclave 内部署 Pod。

CoCo 通常与已签名和/或加密的容器镜像一起使用，这些镜像在 enclave 内部被拉取、校验并解密。诸如镜像解密密钥这样的机密，由一个受信任的 Key Broker Service（KBS）有条件地提供给 enclave——在释放任何敏感信息之前，它会先校验 TEE 的硬件证据。

{{< figure src="/images/posts/kubernetes/521-confidential-kubernetes/02-coco-attestation.svg"
    caption="关键顺序不可颠倒：先启动 enclave 并拿到硬件证明，KBS 才回送镜像解密密钥。这样一来，即使云提供商能看到宿主机的全部内存，也既拿不到镜像明文，也拿不到解密密钥。" >}}

CoCo 有多种部署模型。由于 Kubernetes 控制平面位于 TCB 之外，CoCo 适用于托管环境。CoCo 也可以运行在不支持嵌套虚拟化的虚拟环境中——借助一个在云端启动 Pod VM 的 API 适配器实现。CoCo 还能运行在裸金属上，即使在多租户环境中也提供强隔离。

### 托管式机密 Kubernetes

[Azure](https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-node-pool-aks) 与 [GCP](https://cloud.google.com/blog/products/identity-security/announcing-general-availability-of-confidential-gke-nodes) 都支持在其托管 Kubernetes 服务中使用机密虚拟机作为工作节点。

这两个服务都通过为容器负载启用内存加密，来追求更好的负载保护与安全保证。然而它们并不打算把集群或负载与服务提供商、基础设施完全隔离。具体来说，它们不提供专用的机密控制平面，也不为机密集群/节点暴露证明能力。

Azure 还在其托管 Kubernetes 服务中启用了 [Confidential Containers](https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-nodes-aks-overview)。他们支持基于 [Intel SGX enclave](https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-containers-enclaves) 与 [AMD SEV VM](https://techcommunity.microsoft.com/t5/azure-confidential-computing/microsoft-introduces-preview-of-confidential-containers-on-azure/ba-p/3410394) 的创建方式。

### Constellation

[Constellation](https://github.com/edgelesssys/constellation) 是一个以提供尽可能好的数据安全为目标的 Kubernetes 引擎。Constellation 把整个 Kubernetes 集群包进单个机密上下文，使其与底层云基础设施隔离。内部的一切始终加密，包括运行时的内存。它同时保护工作节点与控制平面节点。此外，它已与 Cilium 等流行 CNCF 软件集成以提供安全网络，并提供扩展的 CSI 驱动以安全写入数据。

### Occlum 与 Gramine

[Occlum](https://occlum.io/) 与 [Gramine](https://gramineproject.io/) 是开源库 OS 项目的例子，可用于在 SGX enclave 中运行未修改的应用。它们是 CCC 下的成员项目，但也有公司维护的类似项目与产品。借助这些 libOS 项目，现有容器化应用可以很容易地转换为支持机密计算的容器。此外还有大量精心构建的预置容器可用。

> 💡 **译注**：为什么这里反复出现「无需修改应用」这个卖点？因为机密计算真正的采用成本从不在 CPU，而在 **TCB 与改造范围**。进程级 TEE 虽然给出最小的 TCB，但要求应用重编、拆分可信边界、处理不可信的 OS 调用；对一个已经跑在 Kubernetes 上的存量服务来说，这往往意味着重写。虚拟机级 TEE 与 libOS 之所以重要，是因为它们把迁移成本从「改代码」降到了「换 runtime class 或换基础镜像」——这在工程决策上往往比多几个百分点的安全性更有决定性。

## 我们如今处在什么阶段？厂商、局限与 FOSS 生态

正如希望前几节已经说明的，机密计算是一个强大的新概念，可以改善安全性，但我们仍处于（早期）采用阶段。新的产品正在开始涌现，以利用这些独特属性。

Google 与 Microsoft 是最先拥有机密产品的主要云提供商，这些产品能在受保护边界内运行未修改的应用。不过这些产品仍局限于计算，面向机密数据库、集群网络与负载均衡器的端到端方案仍需自行管理。

这些技术提供了把最敏感的负载带进云端的机会，并让它们得以利用 CNCF 生态中的所有工具。

## 行动号召

如果你目前正在开发一个高安全要求的产品，因法律合规要求而难以在公有云上运行，或者希望把云原生项目的隐私与安全提升到下一个层次：请联系我们提到过的所有这些优秀项目！每个人都热切希望改善我们生态的安全性，而你可以在这段旅程中扮演重要角色。

- [Confidential Containers](https://github.com/confidential-containers)
- [Constellation: Always Encrypted Kubernetes](https://github.com/edgelesssys/constellation)
- [Occlum](https://occlum.io/)
- [Gramine](https://gramineproject.io/)
- CCC 还维护了一份[项目列表](https://confidentialcomputing.io/projects/)

---

## 总结

- **问题定位**：机密计算补的是「使用中数据」这一环。传输加密（TLS）与静态加密（磁盘）早已是默认配置，剩下的缺口正是内存里的明文。
- **选型看粒度**：进程级（SGX）给最小 TCB，代价是应用必须改造并对齐隔离边界；虚拟机级（SEV-SNP/TDX）零改动、可直接承载 Kubernetes 节点，代价是 TCB 包含 guest OS。
- **五个属性要分开看**：机密性、完整性、可验证性由 TEE 提供；可用性不在 TEE 范围内（靠云厂商 SLA）；可恢复性靠密封与迁移机制，而不是 TEE 本身。
- **不要把开销当借口**：SEV-SNP 的实测开销 < 10%、有时 2%，对多数业务负载可接受；SGX 的开销高度依赖应用适配情况，个位数百分比是可期望的。
- **托管服务的边界要看清**：Azure/GCP 的机密节点池只加密了工作节点内存，**不提供机密控制平面、也不暴露节点证明**——如果你的威胁模型包含服务提供商本身，这还不够，需要考虑 Constellation 这类整集群方案。
- 一句话：机密计算今天已经可用，但要弄清楚你买到的究竟是「内存加密」还是「端到端的机密上下文」。
