# 多集群 PKI + Istio 配方：为服务网格构建可信、可扩展 PKI 的实践示例

> 原文标题：Multi-cluster PKI + Istio recipe: practical example for a trusted and scalable PKI for your service mesh
> 原文链接：https://www.cncf.io/blog/2024/11/01/multi-cluster-pki-istio-recipe-practical-example-for-a-trusted-and-scalable-pki-for-your-service-mesh/
> 发布日期：2024-11-01

---

## 核心要点

- 把 Istio 的证书签发从 Istiod 内置自签 CA 换成 **EJBCA 外部根 CA**，再配合 cert-manager 的 EJBCA external issuer，就能在多集群里统一签发、统一续期 mTLS 证书。
- 示例环境是两套 **MicroK8s** 集群（primary + remote）+ **MetalLB** 提供 LoadBalancer，Istio、cert-manager、EJBCA 全部用 Helm 装配。
- 链路中的关键组件是 **cert-manager-istio-csr**：它把 Istio 工作负载的 CSR 转成 cert-manager 的证书请求，再由 EJBCA 签名，Istio 侧不再持有根私钥。
- 续期由 cert-manager 在证书到期前自动完成，**对应用透明、无需重启工作负载**，这是自建 PKI 最容易做错的一环。
- 选 EJBCA 而非 OpenSSL 或 Istio 内置 PKI 的理由是合规与规模化：审计轨迹、crypto agility、企业级多用途部署能力。
- 落地时要对齐 **EU Cyber Resilience Act** 与美国网络安全行政令，并把 InfoSec 拉进策略评审，否则 PKI 只是「能跑」而非「可审计」。

## 导读

多集群 Istio 的证书问题往往在单集群演示里被掩盖：Istiod 自带的自签 CA 开箱可用，一旦跨集群、跨租户，信任链就没有统一的根。这篇文章给出一份可照做的配方——用开源 PKI 项目 EJBCA 当外部根 CA，cert-manager 负责签发与续期，cert-manager-istio-csr 负责把两套体系接上。作者按「环境准备 → 组件集成 → 自动续期」拆解步骤，再补上合规、crypto agility、与安全团队协作三条最佳实践。读完后你应该能判断：什么时候该继续用内置 CA，什么时候必须换成外部 PKI。

---

## 引言

在云原生应用不断演进的格局中，跨多个集群保障服务网格的安全，对同时满足安全性与合规性至关重要。Istio 是领先的开源服务网格，它提供了保护微服务之间通信的工具。然而，在这套环境里实现一套健壮且可扩展的公钥基础设施（Public Key Infrastructure，PKI）来管理证书，仍然是一项重大挑战。

本文会深入讲解如何用 EJBCA 这个开源 PKI 为跨多个集群的 Istio 服务网格实现 PKI 方案。我们会聚焦于搭建 EJBCA、配置 cert-manager 的 EJBCA 外部签发者（external issuer），以及为 Istio 工作负载确保证书自动续期的整个过程。这份指南能帮你搭出一套可信、可扩展的 PKI，从而让服务网格具备安全性、合规性与韧性。

为什么要多集群？随着组织扩张 Kubernetes 基础设施，多集群部署正变得越来越流行。多集群 Istio 能提供更高的可用性、更好的容错能力，以及跨集群的工作负载隔离。

> 💡 **译注**：这里绕开的是「谁能签发」的问题，而不是「怎么加密」。Istio 内置 CA 的根证书由 Istiod 自己生成并持有，根私钥就躺在控制面里；单集群够用，但在多集群场景下每个集群各有一个根，彼此不互认，工作负载跨集群通信时要么关校验、要么手工拼信任锚。换外部 CA 的实际收益是：根私钥始终留在 CA 侧（可以是 HSM），Istio 只拿到由根签出的中间证书，于是「轮换中间证书」和「轮换根」变成两件可以分别安排的运维动作。

## 理解 PKI 及其在服务网格中的角色

PKI 是现代数字安全的基石。它通过管理密钥与证书，确保实体之间的安全通信——这些实体可以是用户、应用或服务。在 Istio 这类服务网格的语境下，一套有效的 PKI 对于保障微服务之间的通信不可或缺，在多集群环境中尤其如此。

EJBCA 提供了大规模管理 PKI 的开源方案。与 OpenSSL 或 Istio 内置 PKI 等其他选择相比，EJBCA 提供的是功能完备、企业级的 PKI，既适合简单场景，也适合更复杂、多用途的部署。EJBCA 的能力不止于签发 mTLS 证书，它还提供合规特性、安全可扩展性、crypto agility（密码算法敏捷性），并能与大量应用集成。

## Istio、EJBCA 与 cert-manager

用 EJBCA 为多集群 Istio 环境搭建 PKI，包含以下内容：

1. **环境准备**：我们使用一套 MicroK8s 多集群 Istio 环境，由 primary 集群和 remote 集群组成。两个集群都配置为以 EJBCA 作为根证书颁发机构（Certificate Authority，CA）。
2. **cert-manager 集成**：我们展示 cert-manager 与 EJBCA 的集成方式，包括配置 EJBCA 自定义签发者。证书的签发与续期由 cert-manager 负责。
3. **自动证书续期**：PKI 管理中的一个关键挑战，是确保证书在过期前被自动续期。借助 cert-manager 与 EJBCA，可以在所有集群上实现无缝、对应用透明的证书续期。

## 以 EJBCA 作为外部 CA 的 Istio 架构搭建（高层概要）

本节概述在 Kubernetes 集群上使用 EJBCA 作为外部证书颁发机构（CA）搭建 Istio 的步骤。整个过程包括：配置两套带 MetalLB 做负载均衡的 MicroK8s 集群、集成 EJBCA 做证书管理、用 Helm 安装 Istio 组件。完整指南见[这里](https://docs.keyfactor.com/ejbca/latest/tutorial-deploy-istio-service-mesh-in-a-multi)。

关键步骤如下：

1. **安装并配置 Helm 仓库**：添加 Istio、cert-manager、EJBCA 所需的 Helm 仓库。
2. **部署 cert-manager 与 EJBCA**：在 primary 与 remote 集群中先用 Helm 安装 cert-manager，随后部署带自定义签发者的 EJBCA。这一步还包括生成必要的证书，并以 Kubernetes Secret 的形式保存。
3. **用 EJBCA 配置 Istio**：在 Kubernetes 中创建一个指向 EJBCA 实例的自定义 Issuer，用于签发证书，再把该 Issuer 集成进 Istio 配置。
4. **安装 Istio 组件**：部署 cert-manager-istio-csr 来处理 Istio 的证书签名请求，随后安装 Istio 的基础组件、Istio CNI（Container Network Interface）、Istiod（Istio 控制面）以及 Istio 入口网关。
5. **定制与覆盖**：通过自定义 values 调整 Istio 行为，例如指定 cluster ID、trust domain 与 DNS 配置，以保障服务之间的安全通信。
6. **自动证书续期**：整套配置使得 cert-manager 能在证书过期前自动续期，且不中断正在运行的应用。

下图是 Istio 中 mTLS 证书签发与续期的流程示意，从 Istiod 控制面下发 Envoy 配置，一直到最终由 EJBCA 完成签发：

{{< figure src="/images/posts/cncf/1004-multi-cluster-pki-istio-recipe-practical-example-for-a-trusted-and-scalable-pki-for-your-service-mesh/01-csr-flow.svg"
    caption="证书签发链路：Istiod 为代理发起 CSR，istio-csr 把它转成 cert-manager 资源，cert-manager 按 Issuer 向 EJBCA 申请，根私钥始终留在 CA 侧。" >}}

## PKI 最佳实践与合规

为 Istio 服务网格构建一套安全的 PKI，并不只是随便搭个 PKI 然后开始签发证书。要保证安全且面向未来，还需要遵循最佳实践并满足监管要求。以下是几个关键点：

1. **符合监管要求**：确保你的 PKI 实现满足欧盟《网络弹性法案》（EU Cyber Resilience Act）与美国《改善国家网络安全的行政令》等监管要求。这包括实现具备韧性的架构、保留审计轨迹，以及采用健壮的密钥管理实践。
2. **Crypto agility 与抗量子准备**：随着密码学标准不断演进，你的 PKI 必须足够敏捷，能适配新的算法与密钥长度。考虑到量子计算可能到来，抗量子（quantum-ready）正变得越来越重要。
3. **与 InfoSec 协作**：与信息安全（InfoSec）团队的有效协作，对维持 PKI 的安全性与合规性至关重要。这包括定期评审安全策略、持续培训，以及确保 PKI 管理流程与组织安全目标保持一致。

## 结语

在多集群环境中为 Istio 服务网格实现 PKI 看似令人生畏，但选对工具与实践，就能高效、有效地达成。EJBCA 与 cert-manager 的组合提供了大规模管理证书的方案，能让 Istio 服务网格的 PKI 既安全又合规。

按照本指南给出的步骤，你就能搭出一套可信的 PKI，实现无缝且健壮的证书管理，并与 InfoSec 团队有效协作，维护服务网格的安全。

想了解更多关于本文所涉主题的资源与细节，请查看下面的链接与参考资料。

## 参考资料

- [教程：在多集群 Kubernetes 环境中以 EJBCA 作为外部 PKI provider 部署 Istio 服务网格](https://docs.keyfactor.com/ejbca/latest/tutorial-deploy-istio-service-mesh-in-a-multi)
- [Istio 文档](https://istio.io/latest/docs/)
- [EJBCA 社区版](https://www.ejbca.org/)
- [cert-manager 文档](https://cert-manager.io/docs/)
- [欧盟《网络弹性法案》](https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act)
- [美国网络安全行政令](https://www.whitehouse.gov/briefing-room/statements-releases/2021/05/12/executive-order-on-improving-the-nations-cybersecurity/)
- [多集群 Istio 服务网格部署的无缝跨集群连接](https://tetrate.io/blog/multicluster-istio/)

---

## 总结

- **换掉的是根，不是协议**：Istio 依旧用 SDS 把证书下发给 Envoy，变化只在于谁签这张证书——从 Istiod 自签变成 EJBCA 根签出的中间证书。
- **职责三分**：Istio 负责发起 CSR 与分发证书，cert-manager-istio-csr 负责语义转换，cert-manager + EJBCA 负责签发与续期；任何一段缺位，自动续期就会断。
- **本地验证优先**：MicroK8s + MetalLB 的双集群环境足以把「跨集群信任同一根 CA」这件事跑通，不必先有生产集群。
- **合规不是文档工作**：审计轨迹、密钥长度与算法切换能力要在架构里预留，事后补不上；EU CRA 与美国行政令都是按「能否证明」来检查的。
- **边界要清楚**：如果只有单集群、没有跨租户证书需求，Istio 内置 CA 依然是成本最低的选择；外部 PKI 的价值在规模与合规压力变大之后才显现。
