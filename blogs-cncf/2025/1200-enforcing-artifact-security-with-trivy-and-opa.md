# 用 Trivy 与 OPA 强制执行制品安全

> 原文标题：Enforcing Artifact Security with Trivy and OPA
> 原文链接：https://www.cncf.io/blog/2025/05/01/enforcing-artifact-security-with-trivy-and-opa/
> 发布日期：2025-05-01
> 原文作者：Nigel Douglas, Cloudsmith

---

## 核心要点

- Trivy 负责**发现**：一次性覆盖多生态 CVE、许可证风险与 SBOM（SPDX / SPDX JSON / CycloneDX），并能反向扫描已有 SBOM 中的声明依赖。
- OPA 负责**裁决**：用 Rego 对制品元数据求值，把「CVSS > 6.0 就不许进」这类规则从人工评审变成可测试的代码。
- 两者组合成三步流水线：**扫描 → 评估 → 处置**（隔离、告警、打标待审），把关口从部署前移到制品入库那一刻。
- 策略可以先在隔离环境模拟、再切换为强制模式，避免上线策略直接把构建流水线打断。
- Cloudsmith 用这套模式「自己守自己」：制品上传即扫描，违规包由 OPA 自动隔离，全程无人工介入。

## 导读

云原生的供应链风险不在构建，而在**制品**：一个 Docker 镜像、一个 Python wheel、一个 Helm chart，从构建完成到被拉取部署之间可能躺上几个月。这篇文章给出的组合拳很朴素——用 Trivy 在制品入库时扫描，把结果写进制品元数据；用 OPA 对这份元数据做策略判定，再决定放行、隔离还是告警。值得读的地方在于它把「检测」与「裁决」明确拆成两个组件，并强调策略要先模拟后强制。读完你会知道 Rego 规则长什么样、为什么阈值要写成变量、以及这套东西为什么必须自动化才有意义。

---

在云原生开发中，保证软件制品（例如 Docker 镜像、Python wheel 包、Helm chart）的完整性与安全性是一项根本性挑战。随着 CI/CD 流水线的普及，在制品生命周期的每个阶段自动完成漏洞检测与策略强制执行，已经成为一项关键需求。

为此被越来越多团队采用的工具是 Trivy 与 Open Policy Agent（OPA）。二者组合起来，能够在云原生生态中一边扫描与加固制品，一边提供细粒度的策略控制。

下图是这两个工具在制品入库路径上的分工：

{{< figure src="/images/posts/cncf/1200-enforcing-artifact-security-with-trivy-and-opa/01-gate.svg"
    caption="入库门禁的四段式：制品推送触发扫描，扫描结果作为 OPA 的输入（input），OPA 返回 reason 集合，再由平台侧按 reason 执行放行、隔离或告警。" >}}

### 用 Trivy 做漏洞检测

Trivy 是一个通用安全扫描器，支持容器、文件系统与代码仓库。它提供了若干对软件供应链安全至关重要的能力：

- **漏洞检测**：Trivy 能够识别多个生态中的已知漏洞（CVE）。它还受益于社区驱动的增强，接入了额外的漏洞数据源并丰富了 CVE 元数据，使结果更完整。
- **许可证合规**：Trivy 会依据包所附带的软件许可证进行标记，帮助组织执行许可证策略、规避合规风险。
- **SBOM 生成与摄取**：Trivy 可以生成被广泛采用的格式的软件物料清单（SBOM），例如 SPDX、SPDX JSON 与 CycloneDX。它同样支持扫描已有的 SBOM，包括 CycloneDX 格式的 attestation，以检测已声明依赖中的漏洞。

当 Trivy 被集成进制品仓库或 CI/CD 流水线后，它可以在制品被推送的那一刻自动扫描，把漏洞与许可证问题暴露在开发生命周期的早期。

例如，用 Trivy 扫描 `requests==2.6.0` 这样的 Python 包，可以立刻发现其中的已知问题，连同 CVSS 分值与修复版本等元数据：

```
pip download requests==2.6.0
trivy fs requests-2.6.0-py2.py3-none-any.whl
```

这能帮团队快速响应已知威胁，并保持对软件供应链的可见性。

### 用 OPA 自动化处置

检测只解决了一半问题。**CNCF 毕业项目** OPA 让「强制执行」成为可能。

OPA 是一个通用策略引擎，支持 **policy-as-code**，可以把针对基础设施、工作负载、或者（对 Cloudsmith 而言）制品元数据的复杂规则表达出来。OPA 策略用 Rego 编写——一种专门为此设计的声明式语言。

一条典型的策略大概是这样：

```
package cloudsmith # artifact mgmt policy
import rego.v1
default match := false
max_cvss_score := 6

match if {
	count(reason) != 0
}

reason contains msg if {
	some vulnerability in input.v0.security_scan.Vulnerabilities
    vulnerability.FixedVersion
    vulnerability.Status == "fixed"
	some _, val in vulnerability.CVSS
	val.V3Score > max_cvss_score
	msg := "CVSS Score >= 6"
}
```

这条规则会拦下任何包含 CVSS 分值高于 6.0 漏洞的包或容器镜像。这些策略可以在隔离环境中测试，或在正式强制执行之前先做模拟，从而降低推广期间打断构建或部署的风险。

> 💡 **译注**：为什么要把阈值写成 `max_cvss_score := 6` 这个变量，而不是直接写 `val.V3Score > 6`？因为策略是需要被审计和调整的资产：安全团队按季度收紧阈值时，只想改一处数字；而评审者只需要看这一行就能确认变更范围。Rego 的另一个设计取向是「只声明事实与结论」——`reason` 是一个集合（set），只要里面有内容，`match` 就为真。于是策略的返回值天然是「为什么不通过」的清单，而不是一个布尔值，平台侧可以直接把 `reason` 原文回显给开发者，省掉一轮解释成本。

### 在实践中集成 Trivy 与 OPA

在 Cloudsmith，我们用 Cloudsmith 来保护 Cloudsmith 自身。这意味着把 Trivy 与 OPA 组合起来，支撑这样的自动化流水线：

1. **扫描**：每一个制品在摄取或上传时都会被扫描。
2. **评估**：将发现的漏洞与已定义的安全策略进行比对。
3. **处置**：采取动作，例如隔离有风险的包、通知团队，或给制品打上待审标签。

这个模型把安全左移，让策略强制执行更贴近制品被构建与存储的地方。

根据你使用的平台或生态不同，这套工作流可以有多种落地方式——GitOps 风格的流水线、仓库级 webhook，或平台 API。关键在于：**自动地**、大规模地、一致地执行安全策略。

下图把「检测面」与「裁决面」的职责拆开看：

{{< figure src="/images/posts/cncf/1200-enforcing-artifact-security-with-trivy-and-opa/02-split.svg"
    caption="Trivy 只产出结构化事实（漏洞、许可证、CVSS、修复版本），OPA 只消费这些事实产出裁决。两侧可以各自独立替换与升级。" >}}

### 为什么这种做法重要

在云原生环境中，部署的规模与速度往往让人工评审变得不现实。有漏洞的包如果没被及早拦住，会非常快地扩散出去。通过把扫描与策略自动化结合：

- 团队在**不引入延迟**的前提下**降低风险**。
- 组织能够执行**一致的合规**要求。
- 安全策略可以随威胁与需求一起**演进**。

并且，由于 Trivy 与 OPA 都是开源的，这种做法也符合开放、灵活与社区最佳实践。

在 [Cloudsmith](https://cloudsmith.com/)，这套模式正被用来保护制品的供应链。制品在上传时由 Trivy 自动扫描，OPA 则用来隔离违反既定安全策略的包——全程无需人工介入。

---

## 总结

- **分工会决定成败**：扫描器只回答「有什么问题」，策略引擎只回答「能不能放行」。把两者混在一个脚本里，规则就再也无法复用和审计。
- **关卡位置比检测能力更重要**：在制品入库时拦，比在部署时拦便宜得多——此时镜像还没进生产、依赖还没被下游拉走，回滚成本最低。
- **策略要能模拟**：先以审计（dry-run）模式跑一段时间，确认误杀率可接受再切强制，否则一次阈值调整就可能让整条流水线停摆。
- **`reason` 集合比布尔值好用**：策略输出「为什么不通过」的清单，平台侧可以直接回显给开发者，减少沟通成本。
- **适用边界**：这套组合解决的是「已知漏洞 + 已知许可证规则」，对 0-day、恶意包投毒与构建环境被入侵无能为力，仍需签名、溯源与运行时防护配合。
