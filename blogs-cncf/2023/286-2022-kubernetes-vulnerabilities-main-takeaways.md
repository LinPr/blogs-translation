# 2022 年 Kubernetes 漏洞回顾：主要结论

> 原文标题：2022 Kubernetes vulnerabilities – Main takeaways
> 原文链接：https://www.cncf.io/blog/2023/01/04/2022-kubernetes-vulnerabilities-main-takeaways/
> 发布日期：2023-01-04
> 原文作者：Ben Hirschberg

---

## 核心要点

- Red Hat《2022 年 Kubernetes 安全状况报告》显示：93% 的受访者在过去一年至少发生过一次影响 Kubernetes 环境的安全事件，其中 53% 源于错误配置，38% 源于漏洞利用。
- 全年最值得记住的 8 个漏洞里，评分最高的是 Argo CD 的认证绕过 CVE-2022-29165（10.0）与 CRI-O 的 cr8escape 逃逸 CVE-2022-0811（9.0）。
- 两条「默认配置即风险」的组合拳：Argo CD 的 ServiceAccount 默认拿到 cluster-admin，加上匿名访问未关闭，未认证用户就能拿到整个集群；Kyverno 的镜像签名校验在 1.8.3 中被引入缺陷，恶意 registry 或中间代理即可把未签名镜像塞进受保护集群，1.8.5 修复。
- 两个 CRI-O/containerd 的同类问题（CVE-2022-1708、CVE-2022-31030）本质是「有 exec 权限的人能把节点内存/磁盘撑爆」，最低权限原则在此直接等于防护措施。
- 结论：漏洞不可能清零，能做的是缩短「披露到修补」的窗口——Log4J 在披露后 72 小时内被利用了 84 万次，这个数字就是窗口长度的价格。

## 导读

这是一份 2022 年度 Kubernetes 漏洞盘点，作者是 ARMO 的 CTO。它先给出漏洞的查找渠道与分类法（拒绝服务、提权、绕过、缓冲区溢出、任意代码执行、目录遍历），再逐个拆解 8 个代表性 CVE 的成因与防护，最后收敛成五条实践建议。价值有两层：一层是清单，可以直接拿去对照自己集群里跑的东西；另一层是方法论——作者把每个 CVE 都落到「攻击者已经站在哪一层」，这比按 CVE 编号顺序罗列更有用。

---

2022 年，[Kubernetes](https://www.armosec.io/glossary/kubernetes/) 继续巩固其作为现代软件栈关键基础设施组件的地位。从中小企业到大型组织，它都成了广受欢迎的选择。很自然地，这一转变也让 Kubernetes 更容易受到攻击。但这还不是全部。请记住，开发者通常会把 [Kubernetes 部署](https://www.armosec.io/blog/kubernetes-deployment-and-service/)与其他云原生组件组合成一个可运行的系统。遗憾的是，这种融合带来了更复杂的基础设施和更多组件，最终扩大了易受攻击的面和范围。

*图 1：Kubernetes 漏洞趋势（来源：[cve.mitre.org](https://cve.mitre.org/cgi-bin/cvekey.cgi?keyword=kubernetes)）*

根据 Red Hat 的[《2022 年 Kubernetes 安全状况报告》](https://www.redhat.com/rhdc/managed-files/cl-state-of-kubernetes-security-report-2022-ebook-f31209-202205-en.pdf)，去年 93% 的受访者报告至少发生过一次影响 Kubernetes 环境的事件。在报告的全部安全事件中，53% 源于错误配置，38% 源于漏洞利用。趋势显示漏洞数量在增加，主要原因一是攻击面不断扩大，二是漏洞管理本身的复杂度在上升。可以理解，这是整个行业都在关注的问题。

本文讨论 2022 年的 Kubernetes 漏洞，以及我们能从中得到什么教训。为了确保大家在同一个语境里，先定义一下「漏洞」。我们采用 NIST [SP 800-53](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf) 的标准定义：「系统安全流程、设计、实现或内部控制中的缺陷或弱点，它可以被触发（意外触发或被有意利用），并导致安全突破或违反系统安全策略。」

## 去哪里找 Kubernetes 漏洞？

公共领域中有多个可信数据源负责识别、收集和发布漏洞。主要有 [NVD](https://nvd.nist.gov/)（美国国家漏洞数据库）、[CVE 数据库](https://www.cvedetails.com/)、[GitHub 安全公告](https://github.com/advisories)、[Exploit-DB](https://www.exploit-db.com/)、厂商通知以及官方项目公告。

以下是可以用来查 Kubernetes 漏洞的来源清单：

- [CVE MITRE 数据库](https://cve.mitre.org/cgi-bin/cvekey.cgi?keyword=kubernetes)
- [Kubernetes 官方 CVE feed](https://kubernetes.io/docs/reference/issues-security/official-cve-feed/)
- [Kubernetes 安全公告 Google Group](https://groups.google.com/g/kubernetes-security-announce)
- [CVE Details](https://www.cvedetails.com/vulnerability-list/vendor_id-15867/product_id-34016/Kubernetes-Kubernetes.html)
- [GitHub Security Advisories](https://github.com/advisories?query=kubernetes)

## 与 Kubernetes 相关的漏洞分类

### 拒绝服务（Denial of Service）

当恶意攻击者的行为导致合法用户或客户端无法访问服务或系统时，就属于这类漏洞。举例来说，假设有人用大量并发请求查询你的 [Kubernetes API server](https://www.armosec.io/glossary/kubernetes-api/)，API server 可能就无法再响应其他合法请求。

### 提权（Privilege Escalation）

某些系统弱点允许攻击者在安全边界内获得未授权访问。在 Kubernetes 中，容器逃逸是一种常见弱点，一旦被利用，攻击者就能以更高权限访问宿主机。

### 绕过（Bypass Something）

这是一个更宽泛的类别，涵盖认证绕过、执行代码绕过、权限绕过等。

### 缓冲区溢出（Buffer Overflows）

缓冲区溢出通常源于代码缺陷，比如对越界内存缓冲区处理不当。它让恶意行为者能访问同一宿主机上其他进程的内存，并泄露不该泄露的信息。

### 任意代码执行（Arbitrary Code Execution）

攻击者利用代码中的缺陷执行任意恶意代码，通常是为了获得更高权限、网络访问能力或对宿主机的控制权。

### 目录或文件遍历（Directory or File Traversal）

利用这类漏洞，黑客可以借助代码弱点遍历宿主机或网络上的任意文件与目录。

## 2022 年主要漏洞

### CVE-2022-0811 – CRI-O 运行时中的容器逃逸（cr8escape）

Kubernetes 使用的容器运行时 CRI-O 中的[这个漏洞](https://www.crowdstrike.com/blog/cr8escape-new-vulnerability-discovered-in-cri-o-container-engine-cve-2022-0811/)由 [CrowdStrike](https://www.crowdstrike.com/blog/cr8escape-new-vulnerability-discovered-in-cri-o-container-engine-cve-2022-0811/) 安全研究员于年初披露，CVE 评分 9.0（严重）。它允许有权在 Kubernetes 集群中创建 pod 的恶意行为者通过滥用 `kernel.core_pattern` 参数，在宿主机上设置任意内核参数。该漏洞使黑客得以逃出 Kubernetes 容器并取得宿主机 root 权限，进而可能部署恶意软件、窃取数据，并在集群内横向移动。

#### 防护措施：

- 用策略阻止对内核资源的不安全访问，例如 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-standards/)，它从 Kubernetes 1.25 起取代了 [Pod Security Policy](https://kubernetes.io/docs/concepts/security/pod-security-policy/)。也可以使用第三方准入控制器，比如 Kyverno 的[这个策略](https://kyverno.io/policies/pod-security/baseline/restrict-sysctls/restrict-sysctls/)。
- 定期扫描与审计集群，补丁一发布就尽快修补漏洞。

### CVE-2022-1708 – 通过 execSync 请求耗尽内存导致节点 DoS

这同样是 CRI-O 容器运行时中的[漏洞](https://nvd.nist.gov/vuln/detail/CVE-2022-1708)，会导致节点内存或磁盘空间耗尽，从而影响系统可用性，CVE 评分 7.5（高危）。任何能访问 Kubernetes API 的人都可以调用 execSync，同步地在容器里执行命令或获取日志。如果命令输出非常大，就可能占满内存或磁盘，导致节点或同一节点上的其他服务不可用。

[CVE-2022-31030](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2022-31030) 与 CVE-2022-1708 类似，区别是它出在 containerd 而非 CRI-O。

#### 防护措施：

- 用最小权限原则降低被攻击的风险。如果不授予在 pod 上执行 `exec` 命令的权限，或者只给与 Kubernetes API server 交互的应用所用 ServiceAccount 最小权限，黑客就无法利用该漏洞。
- 补丁发布后立即实施。

### CVE-2022-29165 – Argo CD 认证绕过

这个[严重漏洞](https://github.com/argoproj/argo-cd/security/advisories/GHSA-r642-gv9p-2wjj)拿到了最高分 10.0，在 Argo CD 用户中引发了不小的恐慌。Argo CD 是流行的 GitOps 持续交付工具，用于在 Kubernetes 集群上部署应用。该漏洞允许未认证用户获得[匿名访问](https://argo-cd.readthedocs.io/en/stable/operator-manual/rbac/#anonymous-access)，并通过发送特制的 JSON Web Token（JWT）冒充任意其他用户，包括管理员。

利用难度很低，因为攻击者不需要 Argo CD 中的任何账号。默认情况下，Argo CD 的 ServiceAccount 拥有 cluster-admin 角色，因此攻击者可以完全访问 Kubernetes 集群。

#### 防护措施：

- 关闭 Argo CD 的匿名访问。
- 对应用的 ServiceAccount 遵循最小权限原则。
- 把关键组件的端点放在安全边界之后，只允许可信人员访问。

### CVE-2022-24348 – Argo CD 的 0-day 严重漏洞

这是 Argo CD 项目中年初发现的另一个严重漏洞，一旦被利用，可能泄露应用凭据、API key 以及其他应用的 secret 等敏感信息。这个 0-day 漏洞让恶意行为者可以绕过目录遍历检查，访问 Argo CD 中存放的其他机密信息。我们之前已经[详细讨论过这个漏洞](https://www.armosec.io/blog/cve-2022-24348-argo-kubernetes/)。

#### 防护措施：

- 使用持续扫描方案（如 [Kubescape](https://github.com/kubescape/kubescape)）来发现漏洞。
- 补丁发布后立即实施。

### CVE-2022-23648 – containerd 中的任意宿主文件访问

这个[漏洞](https://www.armosec.io/blog/cve-2022-23648-containerd-cri-plugin-kubernetes/)存在于 **containerd** 1.6.1、1.5.10 和 1.14.12 版本中，允许攻击者读取任意宿主文件。因此，攻击者可以读取 kubelet 私钥之类的机密文件，并访问 Kubernetes API server/etcd 数据库来窃取信息。

#### 防护措施：

- 使用持续扫描方案发现漏洞。
- 补丁发布后[立即实施](https://hub.armosec.io/docs/c-0087)。

### CVE-2022-0185 – Linux 内核容器逃逸

Linux File Context API 中的[堆缓冲区溢出缺陷](https://www.armosec.io/blog/cve-2022-0185-kubernetes-users/)可以导致越界写。拥有本地访问权限的恶意行为者随后可以发起拒绝服务攻击，或在宿主机上执行任意代码。要在 Kubernetes 中检测这种暴露面，你需要找出拥有 `CAP_SYS_ADMIN` 能力的 pod。关于 CVE-2022-0185 的更多内容见[这里](https://www.armosec.io/blog/cve-2022-0185-kubernetes-users/)。

#### 防护措施：

- 限制 Kubernetes 部署中的容器能力（capabilities）。
- 部署成熟的检测工具，能快速发现你已暴露并告警，从而缓解风险。

### CVE-2022-39306 – Grafana 代码库中任意端点的未授权访问

Grafana Labs 就其开源产品中的一个新的严重漏洞发布了[安全公告](https://www.armosec.io/blog/cve-2022-39328-unauthorized-access-arbitrary-endpoints-grafana-codebase/)。该漏洞被标记为 [CVE-2022-39328](https://grafana.com/blog/2022/11/08/security-release-new-versions-of-grafana-with-critical-and-moderate-fixes-for-cve-2022-39328-cve-2022-39307-and-cve-2022-39306/)，允许攻击者绕过任意服务端点的授权检查。这是一个绕过认证的严重漏洞。考虑到生产环境中的 Kubernetes 用户约有一半在用 Grafana，这个 CVE 格外值得关注。

> 💡 **译注**：本节原文小标题写的是 CVE-2022-39306，正文和链接指向的却是 CVE-2022-39328——Grafana 同一次安全发布修了 39306、39307、39328 三个 CVE，原文小标题与正文串号了。核对版本时以正文的 39328 与 9.2.4 修复版本为准。

#### 防护措施：

- Grafana 已发布修复：[9.2.4 版本](https://grafana.com/grafana/download/9.2.4)。
- [Kubescape](https://github.com/kubescape/kubescape) 在 [ARMOBest 框架](https://www.armosec.io/blog/armobest-kubernetes-framework/)中开发了专门的控制项 C-0090，可以检查你的系统里是否存在会被该 CVE 利用的 Grafana 版本。

### CVE-2022-47633：Kyverno 的容器镜像签名校验可被恶意 registry 或代理绕过

ARMO 的安全研究员在 Kyverno 准入控制器的容器镜像签名校验机制中发现了[高危漏洞](https://www.armosec.io/blog/cve-2022-47633-kyvernos-container-image-signature-verification/)。攻击者只要运行一个恶意容器镜像 registry，或者能充当 registry 与 Kyverno 之间的代理，就能把未签名镜像注入受保护集群，绕过镜像校验策略。该漏洞在 1.8.3 版本中引入，已在 [1.8.5 版本修复](https://github.com/kyverno/kyverno/releases/tag/v1.8.5)。建议所有 Kyverno 用户尽快升级。

#### 防护措施：

- 实施只允许可信 registry 的策略，从而阻止使用恶意 registry。
- 使用 [Kubescape](https://cloud.armosec.io/account/sign-up)[扫描容器镜像仓库](https://www.armosec.io/blog/code-repository-container-image-registry-scanning/)，确保没有在拉取恶意镜像。
- Kubescape 在 [ARMOBest 框架](https://www.armosec.io/blog/armobest-kubernetes-framework/)中开发了[专门的控制项 C-0091](https://hub.armosec.io/docs/c-0091)，用于检查你的集群是否存在该 CVE。请从 GitHub 安装或更新到最新版本的 Kubescape，或使用以下命令：

  ```
  curl -s https://raw.githubusercontent.com/armosec/kubescape/master/install.sh 
  | /bin/bash kubescape scan control C-0091
  ```

## 实践要点

以下是上述漏洞反映出的一些关键结论。

**容器逃逸**是 Kubernetes 中被利用最频繁的漏洞类型之一。在 Kubernetes 部署中实施 AppArmor、SELinux 等安全配置以及 Pod 安全标准，可以降低被攻击的暴露面。也可以参考我们今年早些时候分享的[如何加固 Kubernetes 部署](https://www.armosec.io/blog/secure-kubernetes-deployment/)。

给 ServiceAccount 和用户分配角色与权限时，遵循**最小权限原则**。这样即便攻击者已经渗透进来，也不容易拿到集群上的过高权限。可以用 [Kubescape](https://cloud.armosec.io/account/sign-up) 门户中的 **RBAC 可视化器**找出持有不必要权限的角色与主体。

使用[**纵深防御**](https://kubernetes.io/docs/concepts/security/overview/)让恶意行为者更难横向移动和数据窃取。

建议对 Kubernetes manifest 文件、代码仓库和集群做**频繁且持续的扫描**，以发现漏洞。

*图 2：Kubescape 针对 CVE 的配置扫描控制项*

建立流程，**定期更新 Kubernetes 集群上的软件包**。漏洞披露后，黑客几乎会立刻尝试攻击未修补的目标。一个典型例子是 Log4J 漏洞，它在[披露后的头 72 小时内被利用了 84 万次](https://www.techspot.com/news/92633-hackers-launch-over-840000-attacks-through-log4j-flaw.html)。

**使用容器沙箱项目**（如 [gVisor](https://gvisor.dev/)）来加固容器边界：它在多租户系统中提供强隔离，从而防御容器逃逸与提权。

{{< figure src="/images/posts/cncf/286-2022-kubernetes-vulnerabilities-main-takeaways/01-attack-surface.svg"
    caption="把 2022 年的 8 个代表性 CVE 按攻击者所处位置分层：越靠下的层，一旦突破，攻击者能拿到的权限越大，也越难只靠准入策略拦住。" >}}

> 💡 **译注**：为什么值得按「层」重新排布这些 CVE？因为漏洞的**处置方式**由位置决定，而不是由 CVSS 分数决定。处在应用与工具层（Argo CD、Grafana）的问题，绝大多数靠改配置就能消掉——关掉匿名访问、别给 cluster-admin、升级版本；处在准入层的 Kyverno 问题，需要你反过来审计「校验链路本身是否可信」，即 registry 与代理是不是攻击者可及的；而内核层的 CVE-2022-0185 只能靠限制 capabilities 与沙箱来兜底，打补丁前几乎无解。同一张表里，9.0 分的 cr8escape 可能只需要一条 Pod Security 策略，10.0 分的 Argo CD 绕过可能只需要翻一个开关——先看自己在哪一层，再看分数。

## 结语

无法总是完全避免漏洞，因为代码里总有经过测试和评审却仍未被识别的缺陷。

但我们能做的是：遵循最佳实践，加固平台与其上部署的软件，以降低影响；同时通过建立健壮的持续交付流程，更主动地应用修复来给漏洞打补丁。

Kubescape 可以扫描集群、在攻击者利用之前发现漏洞与安全问题。现在就可以看看我们的[演示页面](https://www.armosec.io/watch-a-demo/)，让你的 2023 年更安全。

### 参考资料

1. <https://www.redhat.com/en/resources/kubernetes-adoption-security-market-trends-overview>
2. <https://cloud.redhat.com/blog/most-common-kubernetes-security-issues-and-concerns-to-address>
3. <https://thenewstack.io/reducing-security-vulnerabilities-in-kubernetes/>
4. <https://www.cvedetails.com/vulnerability-list/vendor_id-15867/product_id-34016/Kubernetes-Kubernetes.html>
5. <https://cve.mitre.org/cgi-bin/cvekey.cgi?keyword=kubernetes>
6. <https://www.cvedetails.com/vulnerability-list/vendor_id-15867/year-2022/Kubernetes.html>

---

## 总结

- **风险基线**：93% 的组织一年内至少出过一次 Kubernetes 安全事件，其中 53% 来自错误配置、38% 来自漏洞利用——过半问题不是「被人打进来」，而是「自己配错了」。
- **最该先查的三件事**：Argo CD 是否关闭匿名访问、ServiceAccount 是否被默认授予 cluster-admin、Grafana 是否已升到 9.2.4 及以上。
- **容器逃逸是主战场**：cr8escape（CVE-2022-0811）与内核堆溢出（CVE-2022-0185）都指向同一结论——限制 capabilities、启用 AppArmor/SELinux 与 Pod 安全标准，比事后检测更划算。
- **准入控制器不是终点**：Kyverno 的签名校验被绕过说明「校验链路本身」也要纳入信任边界，registry 与代理的可信度决定了校验的实际强度。
- **修补窗口就是风险敞口**：Log4J 84 万次攻击/72 小时说明，披露后没打补丁的集群几乎立刻成为目标，自动化补丁流程比人工跟进更可靠。
- **一句话**：漏洞无法清零，但可以把「平均暴露时间」压到足够短。
