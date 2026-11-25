# Kubernetes 中的后量子密码学

> 原文标题：Post-Quantum Cryptography in Kubernetes
> 原文链接：https://kubernetes.io/blog/2025/07/18/pqc-in-k8s/
> 发布日期：2025-07-18
> 原文作者：Fabian Kammel（ControlPlane）

---

## 核心要点

- Kubernetes v1.33（2025 年 4 月发布）基于 Go 1.24，而代码中没有显式设置 `Config.CurvePreferences`，因此控制面 TLS **默认**就协商 `X25519MLKEM768` 混合后量子密钥交换——既没有专门的 KEP，也没有发布公告。
- 迁移优先级因操作类型而异：密钥交换必须立即迁移（今天录下的流量，将来可被量子计算机解密），数字签名可以放缓（服务器的真实性只在连接那一刻被校验）。
- 坑一：Go 1.23 只有草案版 `X25519Kyber768Draft00`，Go 1.24 换成了标准化的 `X25519MLKEM768`；用 Go 1.24 编译的 `kubectl` 连 v1.32 的 API server 会静默回退到经典 `X25519`。
- 坑二：`ML-KEM-768` 公钥约 1.2 KB，`ClientHello` 可能撑破单个 1500 字节以太网帧，部分 TLS 库与网络设备处理不好直接连接失败（见 tldr.fail）。
- 签名侧明显落后：Dilithium2 密钥可达 Ed25519 的 30 倍、证书 12 倍，运算性能差距可达 10–1000 倍，Go 标准库最早可能到 Go 1.26 才提供 `ML-DSA`。
- NIST 过渡报告给出的时间表：使用经典密码的系统应在 2030 年后弃用、2035 年后禁止使用。

## 导读

大多数团队以为「后量子」还停留在标准化文档里，但 Kubernetes 已经悄悄完成了第一步：v1.33 的控制面在默认配置下就会用混合后量子密钥交换。这篇文章解释了为什么密钥交换比签名急迫得多，靠的是「先录制、后解密」这一攻击路径；也解释了为什么一个纯 Go 的版本升级会带来静默降级，以及 `ML-KEM` 的公钥尺寸为什么会在网络设备上翻车。读完你能判断自己的集群当前到底有没有 PQC 保护、什么时候会悄悄失去它。

---

密码学的世界正处在量子计算带来的重大转折点上。尽管对许多应用而言，强大的量子计算机在很大程度上仍是理论存在，但它们破解现有密码标准的潜力是一个严肃的问题，对长期存续的系统尤其如此。这正是**后量子密码学**（Post-Quantum Cryptography，PQC）登场的背景。本文会深入探讨 PQC 对 TLS 意味着什么，更具体地说，对 Kubernetes 生态意味着什么。我会说明 PQC 在 Kubernetes 中的（令人惊讶的）现状，以及它对当前和未来集群的影响。

## 什么是后量子密码学

后量子密码学指的是被认为能同时抵御经典计算机与量子计算机攻击的密码算法。首要担忧在于：量子计算机利用 [Shor 算法](https://en.wikipedia.org/wiki/Shor%27s_algorithm) 之类的算法，可以高效破解被广泛使用的公钥密码体系，例如 RSA 与椭圆曲线密码（ECC），而今天大部分安全通信（包括 TLS）正建立在这些体系之上。业界正在积极推动 PQC 算法的标准化与采用。最早被 [NIST](https://www.nist.gov/) 标准化的算法之一是模格密钥封装机制（Module-Lattice Key Encapsulation Mechanism，`ML-KEM`），它原名 Kyber，现已标准化为 [FIPS-203](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf)（PDF 下载）。

很难预测量子计算机何时能够破解经典算法。但有一点很清楚：我们现在就需要开始向 PQC 算法迁移，下一节会说明原因。要感受预测的时间线，可以看一份 [NIST 报告](https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8547.ipd.pdf)，它讨论了向后量子密码标准的过渡：使用经典密码的系统应在 2030 年后弃用，2035 年后禁止使用。

## 密钥交换 vs. 数字签名：需求不同，时间线也不同

在 TLS 中，有两类主要的密码操作需要保护：

**密钥交换**：这是客户端与服务器协商出一个共享密钥、用来加密通信的手段。如果攻击者今天录制了加密流量，那么将来一旦获得能破解该密钥交换的量子计算机，他们就可以解密这些流量。这让 KEM 向 PQC 的迁移成为当务之急。

**数字签名**：主要用于通过证书认证服务器（有时也认证客户端）。服务器的真实性是在建立连接的那一刻被验证的。它虽然重要，但今天被攻击的风险低得多，因为「是否信任某台服务器」这个决定无法在事后被滥用。此外，当前的 PQC 签名方案相比经典方案往往带来显著的计算开销，以及更大的密钥/签名尺寸。

迁移到 PQ 证书的另一个重大障碍是根证书的升级。这些证书有效期很长，且作为信任锚安装在大量设备和操作系统里。

鉴于这些差异，TLS 中立即采用 PQC 的重点一直是**混合密钥交换机制**。它们把一个经典算法（例如椭圆曲线 Diffie-Hellman 临时密钥交换，ECDHE）与一个 PQC 算法（例如 `ML-KEM`）组合起来。只要构成算法的至少一个未被攻破，得到的共享密钥就是安全的。`X25519MLKEM768` 混合方案是支持度最广的一个。

下图对比了两条迁移线：为什么 KEM 已经落地，而签名还在排队：

{{< figure src="/images/posts/kubernetes/655-pqc-in-k8s/01-kem-vs-signature.svg"
    caption="密钥交换面临「先录制、后解密」的被动威胁，必须现在就切换，且用混合方案过渡；数字签名只在握手那一刻被校验、事后无法被滥用，加上密钥与证书体积暴涨，因此可以按工具链节奏慢慢来。" >}}

> 💡 **译注**：为什么密钥交换必须「现在」，而签名可以「以后」？因为两者被攻破的方式不同。密钥交换的破解对象是**已经录制下来的密文**——攻击者今天抓包、三年后拿到量子计算机，就能把当年的会话密钥还原出来，这叫 harvest now, decrypt later。而署名（签名）的价值只在握手那一刻，过了这一刻再去伪造一个「当年也没人质疑」的签名没有意义。这也是为什么标准化进程里 `ML-KEM` 先落地、`ML-DSA`/`SLH-DSA` 后落地：前者只需替换密钥协商那一段，后者要动整条证书链和根证书分发。

## 今天的 PQC 密钥交换机制（KEM）现状

整个生态对 PQC KEM 的支持正在快速改善。

**Go**：Go 标准库的 `crypto/tls` 包在 1.24 版本（2025 年 2 月发布）引入了对 `X25519MLKEM768` 的支持。关键在于，当没有显式配置时——即 `Config.CurvePreferences` 为 `nil`——它是默认启用的。

**浏览器与 OpenSSL**：Chrome（131 版本，2024 年 11 月）、Firefox（135 版本，2025 年 2 月）等主流浏览器，以及 OpenSSL（3.5.0 版本，2025 年 4 月），也都加入了对基于 `ML-KEM` 的混合方案的支持。

Apple 也正在其操作系统 26 版本中[逐步推出](https://support.apple.com/en-lb/122756)对 `X25519MLKEM768` 的支持。考虑到 Apple 设备的普及程度，这将对全球 PQC 采用产生显著影响。

关于更广泛行业内 PQC 现状的更详细概览，见 [Cloudflare 的这篇博客](https://blog.cloudflare.com/pq-2024/)。

## Kubernetes 中的后量子 KEM：一个不期而至的成果

那么这对 Kubernetes 意味着什么？Kubernetes 的组件，包括 API server 与 kubelet，都是用 Go 构建的。

截至 2025 年 4 月发布的 Kubernetes v1.33，项目使用的是 Go 1.24。快速检查 Kubernetes 代码库即可发现，`Config.CurvePreferences` 并未被显式设置。由此可以得出一个有趣的结论：Kubernetes v1.33 因为使用了 Go 1.24，**默认就为 TLS 连接支持混合后量子 `X25519MLKEM768`**！

你可以自己验证。如果搭一个运行 Kubernetes v1.33.0 的 Minikube 集群，用较新的 OpenSSL 客户端连接 API server：

```
$ minikube start --kubernetes-version=v1.33.0
$ kubectl cluster-info
Kubernetes control plane is running at https://127.0.0.1:<PORT>
$ kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' | base64 -d > ca.crt
$ openssl version
OpenSSL 3.5.0 8 Apr 2025 (Library: OpenSSL 3.5.0 8 Apr 2025)
$ echo -n "Q" | openssl s_client -connect 127.0.0.1:<PORT> -CAfile ca.crt
[...]
Negotiated TLS1.3 group: X25519MLKEM768
[...]
DONE
```

看，协商出的组就是 `X25519MLKEM768`！这是朝「让 Kubernetes 具备量子安全能力」迈出的重要一步，而它似乎没有伴随任何重大公告，也没有专门的 KEP（Kubernetes Enhancement Proposal）。

> 💡 **译注**：为什么这件事「不需要 KEP」？KEP 管的是 API 与行为语义的变化，而曲线偏好属于 TLS 栈的实现细节：只要 Go 的默认值变了，所有 `CurvePreferences == nil` 的调用点就自动跟着变。代价是这类变化对运维完全不可见——你的集群可能已经开了 PQC，也可能在某个版本组合下悄悄关掉了，`kubectl version` 和 `kubeadm config` 都不会告诉你。要确认只能像上面那样用 OpenSSL 直接探测协商结果。

## Go 版本不匹配的坑

Go 1.23 与 1.24 之间出现了一个有意思的波折。Go 1.23 包含对 `ML-KEM` **草案**版本的实验性支持，标识为 `X25519Kyber768Draft00`。当 `Config.CurvePreferences` 为 `nil` 时，它同样是默认启用的——Kubernetes v1.32 使用的正是 Go 1.23。然而 Go 1.24 移除了草案支持，换成了标准化版本 `X25519MLKEM768`。

如果客户端与服务器使用不匹配的 Go 版本（一个在 1.23，另一个在 1.24）会怎样？它们没有共同的 PQC KEM 可以协商，握手会回退到经典 ECC 曲线（例如 `X25519`）。这在实践中怎么会发生？

设想这样一个场景：

一个 Kubernetes 集群运行 v1.32（使用 Go 1.23，因此是 `X25519Kyber768Draft00`）。一位开发者把 `kubectl` 升级到 v1.33，它由 Go 1.24 编译，只支持 `X25519MLKEM768`。现在 `kubectl` 与 v1.32 的 API server 通信时，双方不再共享共同的 PQC 算法。连接会降级到经典密码学，静默地丢掉此前已经生效的 PQC 保护。这凸显了理解 Go 版本升级影响、以及 TLS 栈细节的重要性。

下图是这次「无交集」发生的路径：

{{< figure src="/images/posts/kubernetes/655-pqc-in-k8s/02-version-fallback.svg"
    caption="Go 1.23 与 1.24 的 PQC 组名不兼容（草案名 vs 标准名），双方各自都「支持 PQC」，但交集为空，握手于是静默退回经典 X25519。" >}}

## 限制：报文尺寸

`ML-KEM` 的一个实际考虑是公钥尺寸：`ML-KEM-768` 编码后的密钥大小约为 1.2 KB。考虑到典型的网络约束（最常见的是标准以太网帧 1500 字节的上限），这可能导致初始的 TLS `ClientHello` 报文无法装进单个 TCP/IP 包。一些 TLS 库或网络设备可能处理不好这种情况，因为它们假定 `ClientHello` 总能装进一个包。这个问题在一些与 Kubernetes 相关的项目和网络组件中已经被观察到，使用 PQC KEM 时可能导致连接失败。更多细节见 [tldr.fail](https://tldr.fail/)。

## 后量子签名现状

KEM 正在获得更广泛的采用，而 PQC 数字签名在融入标准工具链方面要落后得多。NIST 已经发布了 PQC 签名标准，例如 `ML-DSA`（`FIPS-204`）与 `SLH-DSA`（`FIPS-205`）。然而，要以广泛可用的方式实现它们（例如用于 PQC 证书颁发机构）[仍面临挑战](https://blog.cloudflare.com/another-look-at-pq-signatures/#the-algorithms)：

**更大的密钥与签名**：PQC 签名方案的公钥与签名尺寸往往远大于 Ed25519 或 RSA 等经典算法。举例来说，Dilithium2 的密钥可能是 Ed25519 密钥的 30 倍，证书可能是 12 倍。

**性能**：签名与验证操作[可能慢得多](https://pqshield.github.io/nist-sigs-zoo/)。有些算法与经典算法相当，另一些则可能开销高得多，有时性能差 10 倍到 1000 倍。为改善这一局面，NIST 正在对 PQC 签名进行[第二轮标准化](https://csrc.nist.gov/news/2024/pqc-digital-signature-second-round-announcement)。

**工具链支持**：主流 TLS 库与 CA 软件尚未对这些新签名算法提供成熟的内建支持。例如 Go 团队已表示 `ML-DSA` 支持是高优先级，但它最早可能出现在标准库中的版本是 Go 1.26（[截至 2025 年 5 月](https://github.com/golang/go/issues/64537#issuecomment-2877714729)）。

[Cloudflare 的 CIRCL](https://github.com/cloudflare/circl)（Cloudflare Interoperable Reusable Cryptographic Library）库实现了部分 PQC 签名方案，例如 Dilithium 的若干变体，他们还维护了一个集成了 CIRCL 的 [Go 分支（cfgo）](https://github.com/cloudflare/go)。使用 `cfgo`，可以试验生成用 PQC 算法（如 Ed25519-Dilithium2）签名的证书。但这需要使用自定义 Go 工具链，尚未进入主流的 Kubernetes 或 Go 发行版。

## 结论

通往「后量子安全的 Kubernetes」的旅程已经开始，而且由于 Go 对 `ML-KEM` 的主动采用，它也许比许多人以为的走得更远。从 Kubernetes v1.33 起，用户已经默认在许多 TLS 连接中享受到混合后量子密钥交换。

然而，对潜在陷阱的警觉至关重要，例如 Go 版本不匹配导致的降级，以及 `ClientHello` 报文尺寸问题。KEM 的 PQC 正在成为现实，而数字签名与证书体系的 PQC 对主流使用而言仍处于开发和采用的早期阶段。作为 Kubernetes 的维护者与贡献者，持续关注这些进展将是确保平台长期安全的关键。

---

## 总结

- **PQC 已经默认进入 Kubernetes，但它是「顺带」来的。** v1.33 用 Go 1.24，而 `CurvePreferences` 未设置，于是控制面 TLS 默认走 `X25519MLKEM768`。验证方式是拿 OpenSSL 3.5+ 直接连 API server，看协商结果。
- **先换 KEM、后换签名，是风险驱动的顺序，不是技术难度决定的。** 密钥交换的威胁是「今天录、以后解」，签名只在握手瞬间有意义；同时 PQC 签名的密钥/证书尺寸和算力开销都大一个数量级，还得等根证书体系换发。
- **最隐蔽的坑是静默降级。** Go 1.23 的草案名 `X25519Kyber768Draft00` 与 Go 1.24 的标准名 `X25519MLKEM768` 没有交集，跨版本客户端/服务端组合会无声退回 `X25519`。排查时要看两端实际的 Go 版本，而不是看「是否支持 PQC」。
- **网络层会先于 TLS 层翻车。** `ML-KEM-768` 约 1.2 KB 的公钥让 `ClientHello` 超出单个以太网帧的预算，任何假设「ClientHello 只有一个包」的中间设备都可能造成连接失败。
- **签名侧要按「年」而不是「月」来规划。** `ML-DSA` 进 Go 标准库最早是 1.26，主流 CA 软件同样没有成熟支持；想提前试验只能上 CIRCL + cfgo 这类自定义工具链，不能直接用于生产集群。

一句话概括：Kubernetes 的后量子时代在 KEM 这一半已经悄悄开始，剩下的那一半（签名与证书链）还需要等工具链和根证书体系跟上。
