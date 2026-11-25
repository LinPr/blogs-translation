# 用 Kyverno 自动化 Kubernetes 的 NIS2 合规：一份实用指南

> 原文标题：Automating NIS2 Compliance in Kubernetes with Kyverno: A Practical Guide
> 原文链接：https://www.cncf.io/blog/2025/03/11/automating-nis2-compliance-in-kubernetes-with-kyverno-a-practical-guide/
> 发布日期：2025-03-11
> 原文作者：Cristian Klein（Elastisys）、Anusha Hegde（Nirmata）

---

## 核心要点

- NIS2 通过两条路径同时补缺口：强制上报安全事件与近似事件，让监管机构产出威胁全景与措施指引（知识缺口）；对「重要实体」罚至全球年营收 2% 或 1000 万欧元取高者（预算缺口）。
- NIS2 允许的合规证据不是文档模板，而是审计报告、实施报告、有效性报告、截图、仪表盘等可核查材料——所以「能自动产出证据」比「写了制度」更重要。
- 平台工程的价值在于把合规要求前置成 guardrail：应用团队写 `replicas: 2`、镜像签名、Ingress TLS、restricted Pod Security Standard，平台侧用 Kyverno 策略统一拦截。
- Kyverno 用 `validationFailureAction: Audit` 先摸底、`Enforce` 再拦截，正好对应「先评估、后强制」的两阶段落地路径。
- 文中四个策略分别对应 NIS2 第 21(2) 条的不同子项：冗余部署对应风险缓解，镜像验签对应供应链安全（d），Ingress TLS 对应用密码学（h），restricted PSA 对应信息系统安全与最小权限（a）。
- 「自建 vs 采购」的决策点在于是否有专职平台团队：没有的话，内置 guardrail 的现成应用平台比自己攒一套 Kyverno 加证据链更划算。

## 导读

2025 年是 NIS2 措施开始真正落地的年份，平台团队需要回答一个很具体的问题：合规要求怎么变成 Kubernetes 里可执行的规则。这篇文章先用一段「速成课」讲清 NIS2 的两个抓手——事件上报带来的知识共享，与最高 2% 全球营收的罚款带来的预算压力——再把风险管理的五个步骤翻译成平台工程语言，最后给出四段可以直接抄的 Kyverno `ClusterPolicy`，分别覆盖副本冗余、镜像验签、Ingress TLS 与受限 Pod Security Standard。文末给出「先 Audit 摸底、再 Enforce 拦截、同时自动收集证据」的实施顺序，也点明了没有自建平台时应该考虑采购。

---

2025 年是 NIS2 措施开始真正咬人的年份。你的平台团队准备好迎接这个挑战了吗？

本文先简要介绍 NIS2 在平台工程语境下的含义，然后给出一些用 Kyverno 的实用实现示例。读完之后，你会知道如何避免「分析瘫痪」（analysis paralysis），并开始动手让你的组织符合 NIS2。

## NIS2 速成课

众所周知，安全很难做。原因有两个：

- **预算缺口**：安全长期资金不足，因为它被视为「开销」而不是「功能」。
- **知识缺口**：即使是一个资金充裕的组织，也很难勾勒出整体威胁全景，判断安全预算应该投在哪里最有效。

NIS2 是一项欧盟指令，目标是靠填补这两个缺口来提升安全水平。它是对上一项欧盟指令的改进——那项指令事后被称为 NIS1。NIS2 定义了「重要实体」（essential）和「关键实体」（important），即对社会至关重要的组织，例如能源、医疗和公共行政。那么 NIS2 究竟如何提升这类组织的整体安全水平？

**NIS2 靠强制上报来填补知识缺口。** 它要求所有 essential 与 important 实体向主管机构上报网络安全事件与近似事件（near-miss）。这些机构审阅报告后会发布：

- **威胁全景**，例如年度 [ENISA Threat Landscape](https://www.enisa.europa.eu/publications/enisa-threat-landscape-2024)；
- **指引与建议**，例如 [ENISA Technical Guidance For The Cybersecurity Measures of The NIS2 Implementing Act](https://www.enisa.europa.eu/news/asking-for-your-feedback-enisa-technical-guidance-for-the-cybersecurity-measures-of-the-nis2-implementing-act)；
- **强制性安全措施**：撰写本文时这些措施仍在起草中，但预期会与 [瑞典 MSBFS 2020:7](https://www.msb.se/sv/regler/gallande-regler/krisberedskap-och-informationssakerhet/msbfs-20207/) 或 [德国 BSI IT-Grundschutz](https://www.bsi.bund.de/EN/Themen/Oeffentliche-Verwaltung/Mindeststandards/Mindeststandards_node.html) 类似。

注意，这些安全措施并不只是「填表」。它们需要有扎实的证据来记录，例如审计报告、实施情况报告、有效性报告、截图、仪表盘等等。

**那 NIS2 又是怎么靠罚款填补预算缺口的？** 简单说，对 essential 实体，罚款最高可达全球年总营收的 2% 或 1000 万欧元——取两者中较高者。对 important 实体，罚款最高可达全球年总营收的 1.4% 或 700 万欧元——同样取较高者。注意欧盟成员国还可能追加额外处罚。例如在拟议中的[瑞典网络安全法](https://www.regeringen.se/rattsliga-dokument/statens-offentliga-utredningar/2024/03/sou-202418/)下，如果 CEO 在网络安全方面被认定存在过失，可能会被禁止经商。

如前所述，NIS2 是上一项欧盟指令（事后称为 NIS1）的延续。在 NIS1 之下，能源、交通和金融服务就已经在范围内。到了 NIS2，范围扩大到更多实体，例如公共行政、制造业和研究机构。是的，你所在城市的市长也得关心网络安全了。此外，NIS2 新增了十项所谓的「最低要求」，预期会对 essential 实体的安全水平产生巨大影响。

> 💡 **译注**：NIS2 之所以对平台团队重要，是因为它把「安全」从一道选择题变成了带罚则的必答题，而且证据要求落在运行态而非文档态。「我们有一份安全制度」不再算数，「我们能随时导出过去 90 天的策略执行报告」才算数。这也是为什么后文反复强调 Audit 模式的日志与仪表盘——它们同时是合规证据。

关于 NIS2 的更多细节，推荐阅读 Elastisys 的这两篇优秀文章：

- [All You Need to Know About NIS2](https://elastisys.com/all-you-need-to-know-about-nis2/)
- [NIS2: But What Exactly Do I Need to Do?](https://elastisys.com/nis2-but-what-exactly-do-i-need-to-do/)

## 面向平台工程师的 NIS2

本节帮你理解 NIS2 对平台工程与平台安全的影响。

组织在 NIS2 下需要采取的最重要的安全措施之一，是执行风险管理。简言之，风险管理包括：

- 从一个威胁目录出发，例如 [ENISA Threat Landscape 2024](https://www.enisa.europa.eu/publications/enisa-threat-landscape-2024) 或 [ISO 27005:2022](https://www.iso.org/standard/80585.html)；
- 列出风险，即与专家一起头脑风暴：面对这些威胁，可能出什么问题；
- 评估这些风险的严重程度，即风险一旦成真会有多糟；
- 采取措施降低最严重风险的严重程度；
- 收集证据，证明安全措施已被实施且确实有效。

在安全措施上，NIS2 希望你同时考虑组织性、运营性和技术性措施。我们用一个例子把它讲具体。假设你在一家医疗照护机构工作。你组织的一个核心流程是保存患者病历，以保证高质量的诊疗。病历存在一个应用里，而这个应用托管在基于 Kubernetes 的应用平台上。

现在来做风险管理。你的 CISO（首席信息安全官）翻开 ISO 27005:2022，读到其中一个威胁是「设备故障」。他召集了一组专家头脑风暴。你的组织意识到，存在因病历系统因服务器故障而宕机的风险。这是组织的核心流程，所以 CISO 评估其严重程度为「高」。接着，CISO 与专家组一起考虑可以采取哪些措施来降低风险：

- 让行政主管负责建立一套手工记录病情的方法，使组织能够容忍病历应用两小时的停机。
- 让应用团队负责把应用复制到至少两台服务器上运行。

平台工程就在这里登场。如果你已经在运营一个基于 Kubernetes 的应用平台，那么把应用复制到两台服务器上所需的工作量会显著降低：

- 在应用的 Deployment 里设置 `replicas: 2`；
- 确保数据库也被复制，例如使用 PostgreSQL Operator，如 [CloudNativePG](https://cloudnative-pg.io) 或 [Zalando PostgreSQL Operator](https://github.com/zalando/postgres-operator)；
- 验证 Kubernetes 的[集群级默认约束](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/#cluster-level-default-constraints)能把 Pod 分散到不同故障域的两个 Node 上；
- 完成！

听起来够简单，但你怎么确保应用团队不会忘记做复制？

**护栏（guardrail）。** 用护栏来警告（或拒绝）应用开发者部署只有单副本的应用。换句话说，你让「做对的事」变得很容易。

这正是 [Kyverno](https://kyverno.io)——一个 Kubernetes 原生的策略引擎——发挥作用的地方。

## Kyverno 如何满足 NIS2 要求

Kyverno 让你以声明式方式把护栏实现为策略。例如，你可以创建一条 Kyverno 策略来检查某个 Deployment 是否声明了至少两个副本。如果应用开发者试图部署只有单副本的应用，Kyverno 可以在部署过程中给出警告，或者干脆阻断部署，直到要求被满足。

下面是这样一条 Kyverno 策略的简单示例：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-min-two-replicas
spec:
  rules:
    - name: check-replicas
      match:
        resources:
          kinds:
            - Deployment
      validate:
        message: "Deployments must specify at least 2 replicas to ensure high availability."
        pattern:
          spec:
            replicas: ">=2"
```

有了这条策略，你的平台工程团队就能确保部署在 Kubernetes 平台上的所有应用都遵守 NIS2 的最低要求——通过冗余来缓解诸如服务器故障这类风险。

下图示意这条护栏在请求链路上的位置：

{{< figure src="/images/posts/cncf/1148-automating-nis2-compliance-in-kubernetes-with-kyverno-a-practical-guide/01-admission-flow.svg"
    caption="Kyverno 护栏的准入路径：策略在 API Server 的准入链里对即将落库的对象求值，Audit 模式只记录违规，Enforce 模式直接拒绝。" >}}

## 实用实现示例

Kyverno 在满足 NIS2 要求上扮演关键角色。例如，NIS2 第 21(2)(d) 条「供应链安全」可以通过强制校验镜像来满足。具体来说，下面这条 Kyverno 策略会校验 Deployment 里只使用已签名的容器镜像。

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-image
  annotations:
    policies.kyverno.io/title: Verify Image
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: verify-image
      match:
        any:
          - resources:
              kinds:
                - Pod
      verifyImages:
        - imageReferences:
            - "ghcr.io/kyverno/test-verify-image*"
          mutateDigest: true
          attestors:
            - entries:
                - keys:
                    publicKeys: |
                      -----BEGIN PUBLIC KEY-----
                      <Enter your public key>
                      -----END PUBLIC KEY-----
```

再举一例，NIS2 第 21(2)(h) 条「密码学使用」可以通过确保所有 Ingress 都正确配置了证书来满足。下面这条 Kyverno 策略通过校验 `spec.tls` 字段与所需注解是否配置到位来强制这一点。

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-ingress-https
  annotations:
    policies.kyverno.io/title: Require Ingress TLS
spec:
  background: true
  validationFailureAction: Audit

  rules:
    - name: has-tls
      match:
        any:
          - resources:
              kinds:
                - Ingress
      preconditions:
        all:
          - key: "{{request.operation || 'BACKGROUND'}}"
            operator: AnyIn
            value:
              - CREATE
              - UPDATE
      validate:
        message: "TLS must be defined."
        deny:
          conditions:
            all:
              - key: tls
                operator: AnyNotIn
                value: "{{ request.object.spec.keys(@) }}"
```

再举一例，NIS2 第 21(2)(a) 条「信息系统安全」很可能促使你的组织落地最小权限原则。在 Kubernetes 里，这意味着确保所有命名空间都配置为 restricted 级别的 [Pod Security Standard](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。下面这条 Kyverno 策略会强制执行它，但放行那些确实需要更高权限的命名空间：

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: podsecurity-subrule-restricted
  annotations:
    policies.kyverno.io/title: Restricted Pod Security Standards
spec:
  background: true
  validationFailureAction: Audit
  rules:
    - name: restricted
      match:
        any:
          - resources:
              kinds:
                - Pod
      exclude:
        any:
          - resources:
              namespaces:
                - my-system-namespace
      validate:
        podSecurity:
          level: restricted
          version: latest
```

更多精选的 Kyverno 策略可以看这个 [GitHub 仓库](https://github.com/nirmata/kyverno-policies)。

> 💡 **译注**：三段策略里 `validationFailureAction` 的取值值得注意——镜像验签用 `Enforce`，TLS 和 Pod Security 用 `Audit`。这不是随手写的：镜像验签一旦失败说明供应链可疑，宁可拒绝部署；而 TLS 与 PSA 涉及大量存量工作负载，一上来就 Enforce 会把整个集群卡死。现实落地几乎都是「新负载 Enforce、存量 Audit + 排期修复」，否则平台团队第一天就会收到雪崩式的报障。

## 最佳实践与建议

开始做 NIS2 合规既需要战略规划，也需要具体步骤。你的组织可以这样起步：

- **打好基础**：先招聘一位首席信息安全官（CISO），并为网络安全划拨专门预算。虽然由 CISO 牵头，但成功依赖跨团队协作。要在所有相关方中推广对 NIS2、风险管理和平台安全的认知，营造共担责任的文化。
- **评估与教育**：用 Kyverno 这类工具，通过以 Audit 模式运行策略来评估当前的安全态势。把结果分享给开发团队，帮他们理解错误配置工作负载的风险与影响。教育是关键——让团队有能力修复漏洞并部署安全的工作负载。
- **强制与精简**：等工作负载合规之后，切换到 Enforce 模式来阻止错误配置、保证持续合规。用提供集中式仪表盘与实时洞察的工具来精简报告与证据收集工作。这会简化审计，并确保组织拥有证明 NIS2 合规所需的证据。
- **自建还是采购**：如果你没有自建平台团队（或者不愿投入），考虑使用内置护栏的应用平台。

## 结论

Kyverno 为满足 NIS2 最低要求提供了一套完整方案，帮助组织在 Kubernetes 环境中执行策略、阻止错误配置。借助 Kyverno，你可以把安全与合规控制无缝集成进平台，在不给开发者或平台团队增加复杂度的前提下实现持续强制。

准备好把 NIS2 合规推到下一阶段了吗？了解 [Nirmata Control Hub](https://nirmata.com/nirmata-control-hub/) 如何简化 Kyverno 策略管理、增强安全性，并帮助你的 Kubernetes 工作负载满足 NIS2 最低要求。[今天就申请演示！](https://nirmata.com/request-a-demo/)

在找一个开箱即用的应用平台？在保证安全与运营韧性的同时应对 NIS2 合规可能很复杂，但 [Elastisys Welkin®](https://elastisys.io/welkin/) 能让它变简单。作为一个为运营社会关键软件的组织设计的开箱即用应用平台，Elastisys Welkin 让合规无缝、降低风险、强化安全——而不引入不必要的复杂度。把 Elastisys Welkin 与 Elastisys 的专家咨询和培训服务结合起来，你的组织可以做到「韧性内建」（resilience by design），在加速创新的同时满足欧盟法规要求。想看看 Elastisys Welkin® 如何支持你的 NIS2 合规之旅？[今天就联系我们！](https://elastisys.com/contact-sales/)

## 总结

- **NIS2 的两个抓手**：强制上报让监管机构把个案汇成威胁全景与措施指引，最高 2% 全球营收的罚款则保证预算真的到位。合规的胜负手不在制度文档，而在能否持续产出运行态证据。
- **把要求翻译成策略**：NIS2 第 21(2) 条的各子项几乎都能映射到 Kubernetes 对象字段——副本数、镜像签名、Ingress TLS、Pod Security Standard。Kyverno 的价值是让这层映射可声明、可版本化、可审计。
- **两阶段落地**：先 `Audit` 摸底，把违规清单当作整改工单与合规证据；等工作负载清理干净后再 `Enforce`，否则会一次性阻断所有存量发布。
- **边界与代价**：策略引擎只能保证「配置层面」的合规。备份是否真的可恢复、数据库多副本是否真的跨故障域，仍需要演练与验证，Kyverno 不作承诺。
- **自建 vs 采购**：如果组织没有专职平台团队，雇一个 CISO 加自建一套策略加证据链的成本很可能高于直接采购带内置护栏的应用平台。
