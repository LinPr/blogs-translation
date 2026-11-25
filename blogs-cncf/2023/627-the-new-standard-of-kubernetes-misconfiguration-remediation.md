# Kubernetes 配置错误修复的新标准

> 原文标题：The new standard of Kubernetes misconfiguration remediation
> 原文链接：https://www.cncf.io/blog/2023/12/05/the-new-standard-of-kubernetes-misconfiguration-remediation/
> 发布日期：2023-12-05
> 原文作者：Yossi Ben Naim

---

## 核心要点

- ARMO 扫描超过 1 万个集群的结果是：**100%** 至少存在一处配置错误，**65%** 至少有一处高危配置错误，**50%** 有 14 项以上安全控制未通过。
- Red Hat 2023 年的调研中，45% 的受访者称因配置错误遭遇过容器和/或 Kubernetes 相关的安全事件。
- 最典型的五类错误是：过度授权、网络策略缺失、缺少资源限制、RBAC 过于宽松、Secret 配置不当。
- 发现的难点不在扫描，而在修复——缺少 Kubernetes 专业知识的组织尤其如此，这是「并排式修复建议」要解决的问题。
- 并排式建议把「原代码」和「建议改动」放在同一视图里，用 GitHub 式的 diff 降低评审成本，同时充当团队的学习资料。

## 导读

只要扫过足够多的集群，结论就会变得很朴素：几乎每个集群都有配置错误，而且相当一部分是高危的。真正卡住团队的不是「找不出来」，而是「看懂了却不敢改、不会改」。这篇文章先摊开一组扫描与调研数据，再列出五类最常见的 Kubernetes 安全配置错误，然后介绍一种把修复建议做成并排 diff 的做法——它的价值不只是省时间，还在于把一次修复变成一次团队学习。如果你正在为「扫描报告一堆红点、却没人认领」发愁，这篇讲的是红点之后的环节。

---

根据 ARMO 所做的[研究](https://www.armosec.io/blog/what-we-learned-from-scanning-over-10k-kubernetes-clusters/)，被测试的 Kubernetes 集群中 **100%** 至少包含一处配置错误，**65%** 至少包含一处高危配置错误，**50%** 的集群有 14 项以上安全控制未通过。而根据 Red Hat [2023 年的研究](https://www.armosec.io/blog/unraveling-the-state-of-kubernetes-security-2023/)，45% 的受访者曾因配置错误遭遇与容器和/或 Kubernetes 相关的安全事件或问题。

[配置错误](https://www.armosec.io/blog/kubernetes-misconfigurations/)可能引发许多安全问题，包括易受攻击，以及敏感信息被轻易获取。因此，确保 Kubernetes 基础设施配置正确，对系统安全至关重要。

Kubernetes 的一个关键特性是各类资源的配置。如何配置资源（例如 [Helm](https://www.armosec.io/glossary/helm-kubernetes/)、Kustomize、[YAML](https://www.armosec.io/glossary/yaml-kubernetes/)、CRD 等）往往取决于具体用例。它们的共同点是：都可能出现配置错误——而这类错误会影响集群的稳定性与安全性。

## 常见的 Kubernetes 安全配置错误

在深入讨论并排式修复建议的优势之前，先来看看几类典型的 Kubernetes 安全配置错误：

1. **权限过大**：为容器或 Pod 授予不必要的权限，可能导致未授权访问，乃至破坏性极强的入侵。

2. **网络策略不足**：未能定义[恰当的网络策略](https://www.armosec.io/blog/kubernetes-network-policies-best-practices/)，会导致 Pod 之间通信不受限制，为攻击者的横向移动铺路。

3. **缺少资源限制**：资源消耗型应用可能占用集群基础设施的很大一部分，常常引发内存耗尽（OOM）之类的问题。

4. **RBAC 配置过于宽松**：当 [RBAC 配置](https://www.armosec.io/blog/a-guide-for-using-kubernetes-rbac/)授予用户或组的权限超出其完成任务所需时，就变成了过度授权。

5. **Secret 配置错误**：指对 [Kubernetes Secret](https://www.armosec.io/blog/revealing-the-secrets-of-kubernetes-secrets/) 的不当管理或配置，Secret 用于存放 API key、密码、证书等敏感信息。Secret 配置错误会带来安全风险，可能把敏感数据暴露给未授权的用户或应用。常见的错误包括访问权限不当、意外出现在 Pod 日志中，以及不安全的存储方式。

## 修复的挑战

识别这些配置错误，是走向更安全的 Kubernetes 环境的第一步。但仅仅发现它们还不够。修复才是关键，而修复可能是一个复杂的过程，对缺少 Kubernetes 专业知识的企业尤其如此。这正是高级并排式修复（advanced side-by-side remediation）要解决的。

在 ARMO Platform 中，我们引入了高级并排式修复，目的是让用户始终保持在上下文里（该功能从 Helm chart v1.16.0 起可用）。任何用过 GitHub 做代码评审与维护的人，都会觉得这个界面熟悉、好用。

整条链路因此从「扫出一份清单」变成「产出可评审的改动」：

{{< figure src="/images/posts/cncf/627-the-new-standard-of-kubernetes-misconfiguration-remediation/01-remediation-loop.svg"
    caption="配置错误的修复闭环：扫描只负责产出清单，后续三步（对齐到资源、生成并排建议、评审 diff）才是决定修复率的地方；修复本身也是代码，必须走评审与 CI/CD。" >}}

> 💡 **译注**：为什么「并排」这个细节值得单独做？传统的扫描器给出的修复建议通常是纯文本，例如「应当设置 `runAsNonRoot: true`」。问题在于，一份集群级报告里有几十条这样的建议，每条都对应对应某个工作负载的某一处 YAML，工程师必须先自己定位到那个文件、那个缩进层级，才能判断改法对不对。并排视图把「定位」这一步从人的工作变成了工具的渲染工作，评审者只需要判断「这个 diff 对不对」。这是把认知负担从「检索」转移到「判断」——而后者正是人的强项。

## 高级并排式修复的优势

1. **GitHub 风格的指引**：并排式修复建议为你提供清晰、分步的修复指导，就像身边坐着一位经验丰富的 Kubernetes 安全专家。

2. **节省时间**：DevOps 团队可以高效评估修复建议，从而加快评审周期。这对敏捷与 [CI/CD 开发流程](https://www.armosec.io/blog/ci-cd-security/)尤为重要。

3. **更高效的配置错误识别**：开发者能快速看出原始代码与建议改动之间的差异。并排对比让「哪一处被建议修改」一目了然。

4. **立即行动**：有了可执行的建议，你可以马上动手处理配置错误，缩短暴露在潜在威胁下的时间窗口。

5. **学习机会**：组织里并非每个人都熟悉 Kubernetes。高级并排式修复同时也是一份教学材料，帮团队理解「为什么要这样改」。

6. **一致性**：一致性对维持安全的 Kubernetes 环境至关重要。高级并排式修复确保最佳实践在你的部署中被一致地遵循。

## 结论

Kubernetes 安全配置错误是常见的挑战，但它不必让人望而生畏。高级并排式修复建议简化了识别与解决这些配置错误的过程，从而提升 Kubernetes 环境的安全性。遵循清晰、可执行的指引，你就能加固防线、降低风险，维持一个有韧性的 Kubernetes 生态。

在容器编排这个不断变化的领域里穿行时，请记住安全是一个持续的过程。持续监控环境、保持对最佳实践的了解，并借助高级并排式修复的能力，让你的 Kubernetes 生态保持安全与韧性。

想要大幅加速配置错误的分析与修复，[今天就试用 ARMO Platform](https://cloud.armosec.io/account/sign-up)。它是免费的！

---

## 总结

- **扫描数据说明配置错误是常态而非例外**：100% 的集群有问题、65% 有高危问题，意味着「等发现问题再处理」的策略在这里完全失效，只能靠持续扫描加持续修复。
- **修复环节的瓶颈是知识而不是工具**：缺少 Kubernetes 经验的团队看不懂建议、不敢改，这是并排式 diff 想解决的核心问题。
- **五类常见错误有共同结构**：过度授权、网络策略缺失、无资源限制、RBAC 过宽、Secret 不当，本质上都是「默认值太宽松」，因此默认收紧比事后排查更划算。
- **评审成本下降会反过来提升修复率**：diff 形态让评审从「查文件、对缩进」变成「判断题」，这也是它能同时服务 CI/CD 与 GitOps 的原因。
- **教学价值是这类功能的长期收益**：团队在一次次看 diff 的过程中积累了「为什么这么写」的判断力，比修掉单个问题更有价值。
- 一句话：配置错误的治理重点已经从「能不能扫出来」转移到「能不能让合适的人在三十秒内判断该不该改」。
