# 云原生版图里的 Policy as Code：Kyverno、OPA 与 Cloud Custodian

> 原文标题：PaC in the cloud native landscape
> 原文链接：https://www.cncf.io/blog/2025/08/01/pac-in-the-cloud-native-landscape/
> 发布日期：2025-08-01

---

## 核心要点

- 这是三篇系列的第二篇。第一篇讲 PaC 的通用模型与安全用法，本篇把视角收到 CNCF 云原生版图里的 **Security and Compliance** 分区。
- 三个代表项目分工清晰：Kyverno 管 Kubernetes 准入（YAML 写策略，可审计也可改资源），OPA 管通用决策（Rego 求值，任何「输入 + 策略」都能算），Cloud Custodian 管云资源（评估快照，命中规则即触发动作）。
- Kyverno 安装后会在集群里创建 **Admission Controller**，所有对象在部署时都要过一遍校验；不合规的新对象不会被创建，存量对象默认不动，需要显式配置才会被重新评估。
- 文章以 Pod 的 `securityContext` 为例，说明配置错误的后果：**Privilege Escalation**、类 root 的主机访问、对文件系统的访问。
- CNCF TAG Security 的 **Automated Governance Maturity Model** 把 PaC 落地拆成 Policy / Evaluation / Enforcement / Audit 四类，用打分方式定位组织的短板。

## 导读

如果第一篇回答的是「PaC 是什么」，这一篇回答的是「在云原生里买哪个、怎么落地」。作者先扫一遍 CNCF 版图的 Security and Compliance 分区，把 Kyverno、OPA、Cloud Custodian 三者的作用面区分开——这一步很关键，因为这三个常被混着讨论，实际上一个管集群准入、一个管通用决策、一个管云上资源。接着落到 Kubernetes 场景，用一段真实的 Kyverno 策略演示怎么拦住 `allowPrivilegeEscalation`。最后给出 TAG Security 的成熟度模型，让你能判断自己团队卡在「有策略」还是「有审计」。

---

*这是三篇系列中的第二篇，前面一篇是[Policy as Code 入门](https://www.cncf.io/blog/2025/07/29/introduction-to-policy-as-code/)。*

Kubernetes 还在增长，但它已经成为云原生架构的主要构件。维护集群是一项关键任务，Kyverno 和 OPA 这类方案可以用来把集群维持在良好状态。想保证某些与可观测性相关的 label 存在？没问题。需要在 Pod 里加 sidecar？当然可以！

再结合上一篇提到的 DevOps 实践，你还能在生产环境里发现并清理掉安全或功能层面的问题。

上一篇我们聊了 Policy as Code 的基础，以及这个概念背后的整体想法。我们走过了通用场景下的策略，也走过了面向安全的策略——团队用安全最佳实践来治理自己的环境。

今天我们要聊云原生生态里的 Policy as Code：它被怎么用，以及这个生态里最流行的几个方案。

## 云原生 PaC

进入 CNCF 版图，会看到一个 *Security and Compliance* 分区，所有与安全相关的项目都列在那里。

这份清单里有这些类别：

- IDP（Identity Provider，身份提供方）
- Runtime Security（运行时安全）
- Vulnerability Analysis（漏洞分析）
- Key、Secret 与 Certificate 管理器

它们都被 CNCF 接纳，并由全世界的开源贡献者维护。

![CNCF 版图中 Security & Compliance 分区的项目截图](https://www.cncf.io/wp-content/uploads/2025/08/image.png)

在这个分区里，我们也能找到 Policy as Code 方案——它们被用在云原生环境里，让环境保持良好治理。

在这张版图里，值得一提的有：

- **Kyverno**：[Nirmata](https://nirmata.com/) 的创始人为了与 Kubernetes 集成而创造了 Kyverno（今天它做的远不止 k8s），让工程师能把标准落实到云原生环境里。策略用 YAML 编写，工程师写出的控制项不仅能审计环境，还能修改资源。
- **OPA（Open Policy Agent）**：[Styra](https://www.styra.com/) 的创始人创造（并维护）了 OPA，这是一个让工程师几乎能对任何东西求值的 Policy as Code 方案。借助 Rego（OPA 的查询语言），用户可以实现在事件发生时需要求值的任意逻辑（这里的「事件」指任何产生了数据的东西）。用 OPA，团队可以实现自定义控制项、落实个性化的安全护栏，并构建会把传入的任何上下文都纳入考量的授权机制。
- **Cloud Custodian**：由 Stacklet 创造，本系列第一篇文章里提到过。它是一个云原生方案，支持在云环境（Azure、AWS 和 GCP）上落实控制项。它借助一个「evaluator」，把当前环境状态（以及后续的变更）与写好的策略一起纳入考量，规则命中就触发对应动作。

这些都是成熟的方案，可以在你的环境里服务于一系列目的。如果你想保护资产、保证环境的质量与防护、并让所有事情都在受治理的方式下完成，那么云原生 PaC 就是该走的路。

下图把三者的作用面并排画出来，先分清楚「管哪一层」，再决定选型：

{{< figure src="/images/posts/cncf/1255-pac-in-the-cloud-native-landscape/02-landscape-fanout.svg"
    caption="Kyverno、OPA 与 Cloud Custodian 的作用面差异：前者嵌在集群准入链路里，中者是通用的决策引擎，后者面向云厂商资源。" >}}

## Kubernetes 里的 PaC

谈云原生就不可能不谈 Kubernetes。作为云原生架构的支柱之一，世界上最大的那些公司都在 Kubernetes 集群里跑自己的方案。

随着公司扩大 Kubernetes 的使用规模，让环境保持受治理、符合现有最佳安全实践，就变得很重要。

然而，当集群横跨多个云厂商、多个地域，并且很可能由不同团队负责时，这件事会变得更难。一种标准化的集群保护方式因此必不可少——这正是 Policy as Code 能帮上忙的地方。

用 Kyverno，安全团队可以通过流水线和 IaC「配方」把策略下发到 Kubernetes 集群。安全工程师可以编写策略、送进评审流程、推送到代码仓库，版本在那里得到维护，也可以用来向旧版本回滚。

举个 Pod 定义文件的例子。Pod 上一个常被忽视的安全面，是这个对象配置的 **Security Context**。配置错误时，这项设置会导致 **Privilege Escalation**、**类 root 的主机访问**，以及**对文件系统的访问**。

为了保证 Pod 以正确的 security context 创建，我们可以用一条 Kyverno 策略，校验所有被应用到集群的 Deployment 是否符合组织规定的配置。

下面这条策略可以在 [Kyverno Playground](https://playground.kyverno.io/#/?content=N4IgDg9gNglgxgTxALhAQzDAagUwE4DOMEAdsgAQDWCAbviRAHTED0NAjADomUwkAmFAMJQArgQAu%2BAArR4CbgFscEtPzSrk3cuRJplFfjAJooUCAHcAtGDwwaMKDgDmOKzgJxTG4iW3k0EgZVCV8CLRIdHUhYOBgPRmo6PAZmCBZQiScKABFjU3MLcmk7BydXcgBRT29Q0n9ouTiEpPomVi8pZwg8BApZfnIAZRw4UTsJBGHVATQ8fgJyAAoAJQ8JOzgpfgBKBvIY%2BHiCRNo2tJYCHGSYSYplI1FFfcPmk9aU9vSCUQAjACtRhJ%2BhB%2BPsPqlWBCIFZkkRSBR2IwAGyMAAM4LOnwulD%2B9BUHlh%2BHhZHInBASIATJSrFSAMzkl5NY6nZKQ9L8DxwOxgOqkgB8Vn2OhK9kcLhw5C5tV8ABpyD84AALAKLBxoBUqKzifBWACSOXIPU1EiszjwEFEYH1hoAZuLyIpQTh5QQlZaoINguRfpKCpYcPxGMLyAAVJXGA5NKY4Eg/PAecgSJWSgAG/osorKEuqXigPlIqfI9pwnvIkauEiTEHIqdtpiuqeDcbAowiOhophg6j5ADE0I5xjgAIJbXwUYeiIwSfy/NBwSjmy0CCgbUQ4fx4UROcL7Ky6fQ4Ci2MXlNzS/N8kOKDTK9tRB%2BBPohnT7hMES14OAee8Pv9UPgFl/f8/33AYQ07WAeyPF9HQ8ExXAoQVYJFUpxQqC8C0iSMjBMMwAyDWCwA0KQUmA/8CFbOByJAgBeJYcDAFNlDwUwhFIVQ%2BGJHYaP/fcrjGCYEHYkgpAAD2BFCQIzLN0JwXMZQRMkQHrKArkZSIQIfei%2BFuETOJIbjeNAzVBNuYSOJwCTjK0mS0LPBTL3HZTVPUkApJ0OAOIHQzCBsqJ%2BNGcZzP0qzJM0rT/zs08cxqJylPJVyN3ckgQFlEB30/b8UBAABifKCuKUFFn3AAhNRuCsKruAwbBiWcjhuF4FcirBEhlFUHs0HvPQDB9NRIH4NEuBbNt/C80SfOJe9916o9yAmgz8GG/YYBvRDyH4J5FAQNa0FcObKuqvRMFwQgGpG5rBFapQVDUDRuv8OaKDnfhBrRSluEosbNMWqa/P8WbDwoP6uLwFaIvLdb5q2xQdr2g7D32ATgsmULrJDaLs1cRysNXLcNxIKqhROurzqUxqeEAkE2o6%2B7NCe4H%2Bre0E0QZUbqPG7ywd3TSgb60HfIhh8EZh7bduhw6%2BYPAXuaFz7IdFwxxdFqWHxRoT0fCqL8MzezYrzPHiwbQniZq076opy7qZu9q7q6nqmde96ABYvqo%2B9BemwGZfmr3wZGkXoeVuGJf22MkchjWQssjHIZ0LG5Nxvl8fXH3noWuXloVoPw5D%2BHJcj9Wgs12Ptb/ROHLio2kqOknarOkkKEpq6aduzqHsdvrndZgBWd2fp0XSJH0/7edfX2KGH/3haiJXNpVwvlC5yaeZmyfM9XoXA7n4OF9D1Wi6iaO0bLmjK4NxTSVronjoby3SRbm3wLtjuGc0jOe6G5EB85zTh9HmvdOTNp5ZwDqtPesMC7hzVuQfm81QFb2zhAvO%2B9oGI2XlHEuMdRJhXPrrWSVdDYpyTATFeS0AbSwzjPHeQ9IGLxgUfHQJ8LK4LjjrQohDL7xWvibOu3ACqFQGCVcgABxCAoJzZkybuQJ%2BLUX50wdozPq3RQTvRGt9P%2BnkwHjzgRvGhKCNpQLDhgwmxczKnzYeXR8BD9Y42riQm%2BZtSaNwuk1Z%2BkjX700eh/JmqiWZDQVpoz2Oj17ULAbPOhqDjGH0weY1GrDxLWKiBfexxDnI3wnuEpB4Mc672iQw0xyNsGWKSfgzhdj5IOIyXw2%2B9cLbk0ftbeRnjFGd2UfNfx712bBP8AA0JwC%2BqIIoZEqGBSD5LzMcfEpiS8GY1sTFNJV8KCZM3hQ3R8CQYRNoWMoxhSI5xOmRY2Z7CK4LOxlU9JSknF3waTIuR10FH23ab4lREiAlojdhze8/SckbI3sM/6oz54xMmcU45WtymWC4UsnhKzalZJASQW4M88lRL2RMxhhzmEzMhfMipizLnLONmpKZ/t/nZJGTskF%2BzYE4ohWffF0LKnJxqaS/hLiH7N2aY81pzz346Azl0vuv8fnIpHgMqhSKUXbMMWLTFRSsEMqsVCvWhLWXXIRXojOgKwYfTlfnExBypn0oSXi%2BOARzlJ2qZq9lv1JWItljk4F9CFXGvBWaxlFrUlErhSS9SUqnUjLRbs%2BV6D3VKs9SqplaqLkat4Xa5xgj8rkByIxcwCBlCiREeVNq99GkUAwGAAgbAeW5HTRATNsYZxeKUa8%2Bar1ORgAzVmiQENemaQTM2%2BAaBwjkB3lcJwWwejARvBIZUAAZNAvo1LnzAGAQt87/BSEUM2jQMFIZtIFX%2BfMM7dFRXnYusAyMPYhnJTRTZaygU7Nzhi8NUtnH5pkUWktDzy3Nsra29u3iu4NrUE2lt1b9XfM3OmntfaB2liBCO/YY7J3TtLPulJh6AhLs0iutdUhR38p8f%2BXdiHjJFqPSewef5z0hkvQYi16Kw1GrpX%2BFh5rIqWoJXGm1pI1ym1udI5yL7S3uJammj9VbRLfrrYKp2/6K0ibbT009nawNeAg/4Qd0G8CjtvEqKde650LtQ8e9DOBV2Xg3Q%2BLduGd0IdnbBIj%2BmSNaLIw6kylLr2wRpW6%2Bjjq/YRJDbe2jsSTUMdxV65jPr43wsTdx1xSk%2BNvtTdJr9taXkSe7lJ4TrbPmitA92pTiIVNQeHep2DmntMEcxihoty6jOYdM1EczNF8PWeo/p4jUd5P/nIxayjsrmvufvUwoLyqylSTC%2Bx1OgWvNbOdb5/Jd66MDfiaXaNzWE5WqIcSm59SeMxfna%2Bst8X0vVrE8ljejaEtAf7iBhTOXe15c0qpwrGnx1aas0hhOFW0M6AwyZ7Db8LMPka295DenKttdIyLcVgDfJA8vbq7ebnXX9exVETrfF9E9a0n1%2BbyPFs4OGytljzL1Vjf9Vxrb0XSSxf20JwDomkvbs/ml2nbaf5XZ0F22It3%2B35aHRIGDm6Suvd061r71WfuwZww1oXNmPsGfVu1v8vz1kXoBeKqjmPEfY4m9q6V46fMI/GUj7Xpqlv49C2t7hRtONnqcw%2Bbrzqb2zf82C5rjGQuRVG1chNAak3JoO8zkR4jPFPt47t/jVNBPnbp/VjpFB/EAc/UBjRCuOfgbuzi3n/OzOC50%2BVkHn2kxi/Xb9n9IZAeEdl/ZmiqPnNM3VyBLHAXYJu%2BW%2Bb1j1qvcRZ91Frl%2Bm9sCeujTxP0fJex/IPHqPbagkp8U1zyDmeisC%2Be6VprB789y8L8Z4vEu/tS9z812zoP5fg5R7bgK6OHcG7m0313wXW8e4t7CmuWq7cX%2BDVf53WLjemSjWbh/7f1s/VNspEKcj1%2B8I9B9J9jsGc/F3kE8ZM2YstrtOdlN7sCs%2BdF9s9l9pdvVK9DMt8sMd9S8LVy8Zd18q8Qwlcx4VcdU1cMcG9Ncb8tIW8/9bJH9fVn87UOsz9Jsr09VHcaNDUmCQIWC5kCdPcNtalH07lQ9i1w9W5/dh8a0Y960484DJ9Ms2dyBU9ctuc0CF8nt4N9818RdN8asS9xNLNjDpI8Dj8HMIc9IeCdchk6DL9etGCXdmC79WDpJ2DwtScKNVcZVpsP8hDPCRDvCxC28ic2NO8AiLUa9X8XN%2BDQi0Etdm9IjTk2CADLdHEpCe8C0%2B95CbYh8ZNoCLMhV1DDtRI0RLsO12dZ9UCM81NDCXtrDHxbCzDxdN1R8SCcDbJOjmEFcHCJU/kaDdd69/xG9wiKJMjkkOEYiO9JCuDa8XDgj393DDd0jb8hsoj/9FjADOCA1uCxjAjkj4dNjr8ZjBtf89jsiDjci2VjjVjvMQjLjP9FUvDdisjfCcin88jIsSZk1cpyAhALQSAAApCAX4HNCqTlQoucZ7YolqME0gKE34co39F6NQbkUgf4aE9tBXTwFMLabIZSAAKhYHYHIHJJpLpPJI0h0HxN%2BFDCL0ILB3sKiG%2B231d2GJAnfFUDwAkFkFiD6HIAAHkSB%2BxBwEwpJEiQJ7cqUPJQ0wiv8OUQ8lJETlRkTrpUTIToTMSx9XpcSSBmTgN6iFRlRAxtx5pyRKTqTaTHSaTGTyBmTWSCDashiT9RcPTjILStIBS5hhTowKBJTpSxBZSCd5S0dzjloBDFcPC1SCcTc8c7jmNCdY0li/Vrc6kQDe8tSlQdThBwT0TDTVDmYTSzS5NSNiTrSyS7SqT6T6SXS3S2TPSFQ%2BSfTzDm9Oy/xAyhSRT5BQypSBwIzv9tFTiCdFTXNkyVS0jhCtJpy9UZspjEzPj0zRCfjojMzDiATu9yd8zNMizQSSyDT6cKjJN%2BBKyCSvkLTazSTbSQB7SmzHSWzoT3TuyOSaJuT2TmDeyHx%2BzgzRThzwyhw5SnCki696DmNpikz0yf9Tc0ztyYUOCSEczmMlz5ZlTYL1zmNNz5j9idzHjbV9y8yESjy4s9TSzzysSKzwSzS6iiSrSHyKAGyHSXy3yWS2zgJ/SuTuKezvS%2Bz1ggzBzEAQLRywKCcqCgEpygi9c3D4KcKI1mNoyXipslTZylLPMIjviCL7iiL/iniycyKZECzjyqKzyVCUs/0rz6KCTWc7zmKbTWKnzGynTXyUomT3z%2BKvyQwfz2y7D/JALRKxSwyJLIyYLIcILz9aD1iZzFK1zlLIpYdXCNiEqtiFzIp8L/IbE/jULnJ0LIpVLIKg14r0ytKFsdLbitzCKUL/DgCSBgSTy0ToTA93kTLnIzLKLTyMSaKx9/FrzfhCSaynL6zXL2L3LOKPzujAq/KfK/zBKALhKByQyJSRyZTxy%2BDod/JMK4zsLErtLZjdKcqUk/CScGqNTSQur9sLLeqrKN4Bq7Khrp8RqSTnKKS3KOLPLXTvLfSKCLV/K/T/yohgrVqwqNrwLJyMK38yqYKDrKqjrqq9LfiHjDKSLNrdrcl9qMrrivikaTrVs8r6r8iDzyKkTuqWq7rejrK1DQRBrECtD7z3q2KXznTvrWy/rfKAb5qRDgaGjJARKwb1qxypJpLtqpIUq4qUjNL4accqrEKar9K6rzqX8QJiqYqoKFLyrZbNqUzSkkLaqWUVbASOrNSKKbqeqyyabx93l6bbymK3qxrnz3K2b/AObPzZrubOaFrOT/xQbgK1rQKIrIoxbvZZLYr5KNL0qri4KNy5iCaMzla4jVlFy5LUVsaY7cKsr47lTCbUb8r0bIblcJaYbpbo6Pikq8Kc7Zy86DKC7vdjL4TTLzaB9izKaraHrbanraikDmFRrHznavq3bfqPbj5ezAaBLfahKBaVqA7waRapKoqobkq07oKQ6dblTsrc7E6jbk7VaYyJj9cZacbY6q7jrt6JCgD97HNl7U7YzwFj7M7K7s7z6a6d7ic96Vi77Na0rtaT6s68aFbkaFi67ia7U0oQBoB%2BA1gPxxhspUAIGxhJAIBFAYGsocA017RxUwgcpEGxBJB8A0G4GPBcH0orJvxeQcGEGABfIAA=) 里打开，它校验 Pod 配置里的 `securityContext` 设置。策略的结果在资源定义文件通过校验后给出，形式是 ***Pass*** 或 ***Fail***。

```yaml
spec:
  validationFailureAction: Audit
  background: true
  rules:
    - name: privilege-escalation
      match:
        any:
          - resources:
              kinds:
                - Pod
      validate:
        message: >
          Privilege escalation is disallowed.
        pattern:
          spec:
            =(ephemeralContainers):
              - securityContext:
                  allowPrivilegeEscalation: "false"
            =(initContainers):
              - securityContext:
                  allowPrivilegeEscalation: "false"
            containers:
              - securityContext:
                  allowPrivilegeEscalation: "false"
```

在 Kubernetes 集群上安装 Kyverno 会创建它的 **Admission Controller**——负责在资源被部署到集群时进行校验和变更的组件。策略写好并应用到集群后，所有对象都会经过校验阶段。不合规的新对象不会被创建；如果希望存量对象也被评估，需要额外配置（这一项必须显式开启，否则存量对象会保持配置那一刻的样子）。

下图是这条准入链路：请求不是直接落库，而是先被转成 `AdmissionReview` 交给策略层判定。

{{< figure src="/images/posts/cncf/1255-pac-in-the-cloud-native-landscape/01-admission-flow.svg"
    caption="Kyverno 的准入链路：apiserver 把写请求以 AdmissionReview 转发给准入控制器，策略判定通过后才允许落库。" >}}

> 💡 **译注**：为什么 `validationFailureAction: Audit` 这个字段值得单独注意？因为它决定了策略是「只记一笔」还是「真的拦住」。`Audit` 模式下不合规的请求照样通过，只是被记进策略报告；改成 `Enforce` 才会真正拒绝。生产环境里常见的坑是：先在 Audit 下跑了几周、报告里一片绿，切到 Enforce 的当天才发现有一批历史工作负载从来就不合规——它们不是新增的，所以从来没被拦过。切换前先用 `background: true` 对存量对象跑一轮盘点，比事后救火便宜得多。

## 自动化治理成熟度模型

为了帮助公司在云原生安全与 Policy as Code 的旅程上前进，[CNCF TAG Security](https://tag-security.cncf.io/) 制定了一套[成熟度模型](https://tag-security.cncf.io/community/resources/automated-governance-maturity-model/)，描述了执行得当的 PaC 实施项目应当产出什么结果。公司可以从以下几个方面受益：

- 理解可用方案的目的是什么，以及该拿它们做什么。
- 明确组织内部在策略使用上的成熟度水平。
- 在特定主题上，用策略能做到什么。

这份文档讲的东西远不止 Policy as Code，它涉及公司内部完整的安全模型与文化，帮读者看清自己的差距和改进机会。它谈的是融入 DevOps 实践的安全、工程团队之间的关系，以及组织内部治理整个技术版图的全过程。

浏览过程中，你能以可理解的方式评估公司的环境，流程结束时还会得到一个分数，用来判定你的架构处在哪一档成熟度上。

它把能力分成四类：**Policy**、**Evaluation**、**Enforcement** 和 **Audit**，由此可以看出在这几步里哪一步的差距最大，并识别出这些差距以及与之相关的其他问题。

{{< figure src="/images/posts/cncf/1255-pac-in-the-cloud-native-landscape/03-maturity-loop.svg"
    caption="成熟度模型的四个类别构成一个闭环：策略定义判据、评估产出结论、执行落实结论、审计再把结果反哺回策略。" >}}

## 进一步了解云原生 PaC 版图

云原生安全版图里的可能性非常之多，绝大多数用例都能找到对应的工具。抱着这个想法，也鉴于前文已经提到过几个方案，我们想给你一些资源，让日子轻松一点，也帮你在 PaC 的旅程上走得更顺。

Kyverno Playground – <https://playground.kyverno.io/#/>

- 在网页环境里测试已有策略。
- 以模板为基础创建你自己的策略。

OPA Playground – <https://play.openpolicyagent.org/>

- 在网页环境里测试已有策略。
- 编写你自己的授权与校验策略。
- 用一份数据样本，拿策略去校验你的输出。

Semgrep Playground – <https://semgrep.dev/playground/new>

- 用 UI 轻松创建 *App Sec* 规则与策略。
- 在本地代码样本或 GitHub 上跑测试，验证你的规则。

YouTube 视频：

- Kyverno for beginners（KodeKloud）– <https://youtu.be/MxGAuVsJBXE?si=okkC52bc-f8xlMJR>
- Kyverno playlist（Nirmata，Kyverno 的创造者）– <https://youtube.com/playlist?list=PLgEqb619wcz-56b1PEctELLtNTYGdb2NP&si=AY5gGGRldWpCl2yy>
- OPA Intro & Deep Dive（KubeCon + CloudNativeCon EU 2024）– <https://youtu.be/hENwFyrtm1g?si=XAJLJ1B6ltalngO2>

---

## 总结

- **先分清作用面再选型**：Kyverno 嵌在 Kubernetes 准入链路，OPA 是通用决策引擎，Cloud Custodian 面向云厂商 API。三者能叠加使用，但不要指望一个工具同时覆盖三层。
- **准入控制是「事后不可逆」的最后一道闸**：新对象不合规就创建不出来，所以策略必须先于工作负载存在；存量对象默认不会被追溯，需要 `background` 扫描配合。
- **`Audit` 到 `Enforce` 是一次真实的切换**：先在审计模式下积累报告、修完历史负载，再切强制模式，否则会在切换当天集中暴露积压的不合规资源。
- **成熟度模型的价值在于定位而非打分**：四类能力（Policy/Evaluation/Enforcement/Audit）里，多数团队卡在 Enforcement 与 Audit 之间——策略写了但没人看报告，或者报告出了但没人推动整改。
- **Playground 是最低成本的试验场**：不必先搭集群，就能验证一条策略的正则、模式匹配和边界条件。
