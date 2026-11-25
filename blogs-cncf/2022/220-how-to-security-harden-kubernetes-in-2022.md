# 2022 年如何对 Kubernetes 做安全加固

> 原文标题：How to security harden Kubernetes in 2022
> 原文链接：https://www.cncf.io/blog/2022/06/07/how-to-security-harden-kubernetes-in-2022/
> 发布日期：2022-06-07

---

## 核心要点

- NSA/CISA《Kubernetes Hardening Guide》2021-08-03 首发、2022-03-15 更新，共 66 页；本文补的是「执行摘要」与「落地细节」之间那段巨大的落差。
- 59% 的 Kubernetes 安全事件由配置错误造成；GitLab 调查显示仅 44% 的开发者扫描容器镜像，56% 完全不扫。
- 只在镜像入库或部署时扫一次是不够的：应用越稳定、更新越少，镜像反而越容易在两次更新之间「变质」，应对所有正在运行的镜像每天扫一次。
- Kubernetes 的安全能力默认几乎全是关的：RBAC、审计日志、Pod Security Standard、网络策略都要显式打开；匿名请求、默认 ServiceAccount token、永不过期的 admin token 要显式关掉。
- 自动化扫描工具（Kubescape、kube-bench）能覆盖配置面，但验证不了镜像扫描策略是否生效、审计日志是否被真正解析、节点间是否有防火墙。
- 纵深防御要延伸到云资源与灾备：instance profile 会把服务器权限原样传给容器，而灾备（DR）远不等于「有备份」。

## 导读

这篇文章回答的是：拿到 NSA/CISA 那份 66 页的 Kubernetes 加固指南之后，一个团队到底该按什么顺序、花多少力气去落实。作者把指南的七个技术建议逐条拆开，标上「难度 / 影响」两个维度，再补上指南没讲的三件事——配置要预防而非事后检查、权限一旦给出去就等于给了攻击者、云资源与灾备也在攻击面里。读完之后你能得到一份按 ROI 排序的加固清单，以及一个判断「哪些活该自己干、哪些该交给云厂商」的尺度。

---

Kubernetes 如今已经是[最流行的容器编排平台](https://www.datadoghq.com/container-report/)。Mesos 和 Docker Swarm 那一代玩家基本退场了，说实话我并不怀念它们。但占据主导地位的代价是：Kubernetes 也成了恶意行为者[重点攻击的目标](https://www.cvedetails.com/vulnerability-list/vendor_id-15867/product_id-34016/Kubernetes-Kubernetes.html)，他们想攻破它的安全防线。

几个不太乐观的事实：

- 容器安全的现状相当糟糕，[56% 的开发者目前根本不扫描自己的容器](https://about.gitlab.com/developer-survey/)！
- Gartner 预测，到 2023 年超过 70% 的公司会运行容器化应用。
- 根据[红帽 2022 年的一份报告](https://www.altoros.com/blog/misconfigurations-make-up-59-of-kubernetes-security-incidents/)，59% 的 Kubernetes 安全事件由配置错误造成。

作为社区，我们得为此做点什么。

## 2022 版 NSA/CISA Kubernetes 加固指南摘要

这份名为《Kubernetes Hardening Guide》的技术报告由 NSA 和 CISA 于 2021 年 8 月 3 日首次发布，2022 年 3 月 15 日更新。它以 Kubernetes 为容器平台的组织值得一读：既有细节，也有可上手的示例。但我看到的问题是，从执行摘要到那 66 页高密度细节之间，落差非常大。

为了弥合这个落差，我在这里做两件事：(a) 总结这份技术报告的主要结论；(b) 基于我在云安全方面的个人经验补充一些洞察。我从 2008 年起在产业界和学术界做云计算，完整经历了这个领域的演化。我希望这篇文章对决策者来说是有信息量的读物，同时也能给专家团队提供可直接执行的建议。

这些建议可以按「攻击者从外到内要突破的层」排成五层，后面逐条展开时可以对号入座：

{{< figure src="/images/posts/cncf/220-how-to-security-harden-kubernetes-in-2022/02-defense-layers.svg"
    caption="纵深防御的五层：镜像与依赖、工作负载权限、网络、控制面、云资源与灾备。攻破任何一层，下一层必须仍然拦得住，否则「纵深」只是说法。" >}}

### 扫描容器与 Pod，检查漏洞与配置错误

```
// difficulty: 1
// impact: 4
```

我们喜欢容器的原因在于：镜像是一个不可变的包，把软件及其全部依赖封装在一起。不可变性是**资产**——同一个容器可以走完质量保证流程，然后原封不动地从开发环境晋级到生产环境。但它同时也是**负债**，因为容器镜像相当于软件的「时间胶囊」：新漏洞被发现时，它不会自动获得更新。

扫描容器镜像中的已知漏洞是安全最佳实践（尽管[只有 44% 的开发者这么做](https://about.gitlab.com/developer-survey/)）。但大多数人只在镜像初次推送到 registry 时扫一次，这就出问题了。因为应用越稳定，更新就越不频繁，推到 registry 的次数也越少。

讽刺的是，恰恰是「稳定」让容器镜像更容易在两次更新之间变得有漏洞。

作为缓解手段，NSA/CISA 报告建议使用 Kubernetes Admission Controller，在 Pod 部署时触发一次扫描。但你细想会发现，这有同样的问题：一个更新不频繁的应用如果长期运行，这次部署时的额外检查也无法恰当地保护这个长跑的应用。

所以我强烈建议：建立一套流程，定期弄清集群里到底部署了哪些容器，并定期扫描这些镜像。每天调度一次，遍历所有 Pod，让 registry 扫描其中的容器镜像。这样你的扫描结果才是新鲜且准确的。

### 以尽可能小的权限运行容器与 Pod

```
// difficulty: 3
// impact: 4
```

Kubernetes 和容器运行时从第一天起在默认安全姿态上就非常宽松。而在[三分之二的内幕威胁源于疏忽](https://techjury.net/blog/insider-threat-statistics/)的世界里，让软件或用户拥有过宽的权限，按定义就是疏忽。

容器里的默认用户是系统管理员 `root`，你必须手动退出这个默认值。Kubernetes 对容器化应用能做什么也几乎不加额外限制。因此，一旦针对 Kubernetes 容器平台上某个应用的网络攻击得手，攻击者获得的权限集合会非常宽。

为降低风险，应当制定策略，确保并强制：

- 容器不以 `root` 用户运行（如果可能，容器运行时本身也不要——默认的那个是要的），从而限制应用、以及被黑之后攻击者的权限；
- 容器文件系统不可变，防止攻击者抹掉攻击痕迹；
- 使用最严格的 Pod Security Policy（Kubernetes v1.21 及以前）或 Pod Security Standard（Kubernetes v1.22 及以后），例如以非 root 用户运行、禁止权限提升（privEsc 实质上就是变成 root 用户并访问容器宿主机操作系统）；
- Pod 不要无谓地获得[默认 Service Account token](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/)，因为它给到 Kubernetes 集群 API 的权限可能远超你的预期。你的应用很可能根本不需要它，那它为什么会默认存在？

> 💡 **译注**：为什么这条的难度是 3 而不是 1？因为「关掉 root」只是改一个 `securityContext` 字段，难的是让存量工作负载在非 root 下还能跑——很多镜像把写缓存、写日志、绑 80 端口这类事直接做在了启动脚本里，改动意味着要重建镜像并回归测试。实践上通常要分两步：先开 audit 模式的 Pod Security Standard 观察谁会被拦，再切到 enforce，否则一次性开启会直接把生产负载打挂。

我认为这些基线策略应该永远在位，这是不需要讨论的。但你大概率还有更多策略，那些是你组织特有的。为此我由衷推荐在 Kubernetes 自带配置之外再加上 [Open Policy Agent](https://www.openpolicyagent.org/)（OPA）。借助官方[策略库](https://github.com/open-policy-agent/library)或[第三方策略](https://github.com/anderseknert/awesome-opa)的启发，它可以在每个请求上强制执行各种策略。

### 用网络隔离限制一次入侵能造成的破坏范围

```
// difficulty: 1
// impact: 5
```

Kubernetes 的默认网络设置允许 Pod 之间自由互连，不管它们部署在哪个 namespace。这种「人人可通」的网络模型意味着：攻击者只需要进入一个 Pod，就能无阻碍地访问其他所有 Pod。于是整个平台的安全性只等于最不安全那个组件的安全性，攻击者要做的只是从你最薄弱的组件进来。剩下的故事你都能猜到。

[Kubernetes Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 能为网络施加可配置的限制。具体实现方式取决于所用的[容器网络接口（CNI）](https://github.com/containernetworking/cni)提供者，但本质上都变成了「感知 Kubernetes 资源的防火墙规则」。这让「只允许后端组件访问数据库、其他一律不许」这类约束变得容易表达。于是一个 API 网关的弱点，不再意味着攻击者可以轻易对整个平台上的任何组件发起攻击。

下图是这个思路的效果对比——同一批 Pod，有无 NetworkPolicy 时攻击者可横向移动的范围完全不同：

{{< figure src="/images/posts/cncf/220-how-to-security-harden-kubernetes-in-2022/01-network-isolation.svg"
    caption="默认的扁平网络里，攻破任意一个 Pod 就等于拿到全部 Pod 的连通性；加上 NetworkPolicy 后，连通性被收窄成显式声明的几条边，横向移动必须先逐个突破这些边。" >}}

### 用防火墙限制不必要的网络连通性，用加密保护机密性

```
// difficulty: 1
// impact: 3
```

Kubernetes 容器平台由控制面和一组工作节点组成。控制面节点上运行着控制整个集群的组件，所以一个成功控制住控制面的攻击者可以发起任意后续攻击，完全按自己的意愿指挥集群。

通过防火墙做网络边界防御，可以缓解来自（外部）恶意攻击者的这类攻击。控制面的任何组件（Kubernetes API、etcd、controller manager……）暴露面都不应超过满足组织需要的绝对最小值。

另外要注意，Kubernetes 集群内的网络流量通常是**不**加密的。这意味着攻击者一旦把软件塞进容器平台，就可能截获并利用其中的敏感信息。为防这类攻击，可以给集群内所有流量加密。如果集群使用的 CNI 提供者把加密作为配置项，这就是一个相当简单且完全透明的改动。例如 [Calico 可以借助 WireGuard 做到这点](https://docs.projectcalico.org/security/encrypt-cluster-pod-traffic)。如果你的信息安全要求高到不足以信任底层网络，我强烈建议开启。

### 用强认证与授权限制用户和管理员访问，缩小攻击面

```
// difficulty: 2
// impact: 4
```

Kubernetes 容器平台的 API server 具备基于角色的访问控制（RBAC）能力。但不知为何，它必须被显式启用。更进一步，典型的 Kubernetes 安装会给安装集群的人一个永不过期的系统管理员「token」。使用这个 token 就获得对集群的完整且永久访问权。你大概能猜到我对这事的感受 🤯。

虽然默认不启用，Kubernetes 支持多种方式的认证。方式很多，但我强烈推荐使用 OpenID Connect token。你可以与许多身份提供方服务集成，其中大多数都支持签发这类 token。它们还能携带用户所属的组信息，因此可以在「组」这一层级设置 RBAC 规则。对于不支持的那些，[Keycloak](https://www.keycloak.org/) 或 [Dex IdP](https://github.com/dexidp/dex) 大概率能与之集成。

而在一种「希望能被（大度地）视为出发点是易用性」的设计里，Kubernetes 还默认支持匿名请求。这当然应该毫无疑问地关掉。

RBAC 应当既启用又配置为遵循最小权限原则：只把最小的权限集合授予软件和用户，任何额外的权限申请都应在申请时评审。

如你所见，我真心建议：(a) 停用管理员 token；(b) 启用 OpenID Connect；(c) 关闭匿名访问；(d) 启用 RBAC；(e) 真正把权限限制到尽可能小。

### 用日志审计让管理员监控活动，并对潜在恶意活动告警

```
// difficulty: 3
// impact: 3
```

Kubernetes 控制面内置了审计日志能力。但同样（注意这个反复出现的主题），它必须通过配置显式启用。和《Kubernetes Hardening Guidance》技术报告一样，我当然也建议打开它，让运维人员能看清集群里发生了什么。

然而，仅仅打开一股高频日志流（所有对 Kubernetes API 的自动化请求也会留下审计轨迹）只是提供了干草堆。要找到干草堆里的针，需要真正解析和使用这些日志。这可以通过日志存储方案（如 OpenSearch、Splunk 或 Datadog）里的过滤表达式来做，也可以交给能感知策略的自动化系统，比如 [CNCF 项目 Falco](https://falco.org/)。再配合日志处理服务，它就能[充当自动化的安全信息与事件管理（SIEM）系统](https://falco.org/blog/detect-malicious-behaviour-on-kubernetes-api-server-through-gathering-audit-logs-by-using-fluentbit-part-2/)。请务必这么做。

### 定期复查所有 Kubernetes 设置，用漏洞扫描确保风险被恰当计入并及时打补丁

```
// difficulty: 2
// impact: 4
```

Kubernetes [大约每年发布三个版本](https://kubernetes.io/releases/)。安全更新只提供给当前版本和它之前的两个版本。所以要跟上安全态势，运维人员**至少**每年要装一个新版本。更好的做法是每个新版本都跟——我大概会客气地称之为「相当天真」的过往安全特性，正在被逐步改进。

如我到目前为止希望已经说清楚的：Kubernetes 默认不安全。从那些默认关闭的安全特性数量就能看出，安全在默认情况下是有意不被考虑的。而新的安全威胁又在不断出现。因此，强烈建议对整个平台（包括控制面和工作节点本身）使用自动化漏洞扫描。报告这么建议，我也这么建议。

不过有个前提：自动化测试能抓到所有问题吗？不能，远远不能。但它确实能抓到一些比较扎眼的错误——而这些错误一旦被攻击者发现，往往说明这个平台在其他方面配置得也很糟。以我的经验，连这些「低垂的果实」都不管，简直就是一个巨大的「欢迎光临」招牌。

### 自动化漏洞工具够用吗？

许多工具承诺自动化漏洞扫描，既包括容器镜像，也包括 Kubernetes 集群或其中管理资源的配置。它们很有吸引力，因为它们会把配置错误高亮出来。但它们的作用范围和功能都有限。它们并没有（技术上**也无法**）覆盖 NSA/CISA《Kubernetes Hardening Guidance》建议的全部内容。

安全公司 ARMO 发布了 [Kubescape](https://github.com/armosec/kubescape)。它声称是第一个用 NSA/CISA 技术报告最佳实践来校验集群的工具。确实，在写这篇文章的时候，它已经包含了一套不错的自动化测试，覆盖了其中一部分。

它使用 Kubernetes API，到 2022 年还加入了主机级检查能力。这让它能访问可观的配置量去检查。但局限仍然存在：在一般情况下，它无法验证比如容器 registry 里的镜像漏洞扫描策略是否真的生效、审计日志是否被自动审查、节点之间是否有防火墙，或者虚拟机 / 云层面是否启用了你组织最严格的权限限制。这些都需要对组织策略与流程有更深理解，指望一个工具具备这种理解并不合理。

2022 年的更新大幅扩展了 Kubescape 的范围，例如它自己的镜像扫描能力、RBAC 可视化与调查、辅助修复等等。它还集成了 Google Cloud，可以从那里获取信息。考虑到 ARMO 在 2022 年 4 月成功拿到 3000 万美元 A 轮融资，Kubescape 能力的广度和深度很可能会显著增长。

*（非常感谢 ARMO 团队帮助我更及时地了解 Kubescape 的现状！）*

Aqua Security 同样发布了 [kube-bench](https://github.com/aquasecurity/kube-bench)。它通过检查控制面主机上运行的进程来校验控制面的配置。但它无法检查那些不属于 Kubernetes 配置范畴的安全特性。

所以答案是「不够」。你不能只跑几个自动化检查就宣称自己拥有完美（甚至只是良好）的安全姿态。对安全策略的真实理解，以及超出集群本身的更广视角，**同样**是必需的。

## 超越 NSA/CISA Kubernetes 加固指南

### 预防配置错误，而不只是检查它

```
// difficulty: 2
// impact: 4
```

RBAC 可以决定谁在什么上下文里能做什么。但一条规则说 Lars 可以在「生产环境」里「更新配置」，并不意味着他就可以不受约束地操作——还必须防止 Lars 犯错。毕竟，[三分之二的内幕威胁源于疏忽](https://techjury.net/blog/insider-threat-statistics/)。

Kubernetes 和大多数云系统一样，只自带了执行 RBAC 的机制，却没有执行「限制用户实际能做什么」这类合理策略的机制。

事后检查[配置错误](https://containerjournal.com/?s=misconfiguration)是某些系统提供的能力；[AWS Config](https://aws.amazon.com/config/) 目前在这方面获得了一些关注。

但我更想要一个能直接预防配置错误的系统。策略应该以可自动执行的形式编码。CNCF 项目 [Open Policy Agent](https://www.openpolicyagent.org/)（OPA）正好能做到。它可以充当 [Kubernetes Admission Controller](https://kubernetes.io/blog/2019/03/21/a-guide-to-kubernetes-admission-controllers/)，从而保证策略无法被违反。OPA 非常灵活；你可以从[官方策略库](https://github.com/open-policy-agent/library)学习，或从[其他现成策略里挑选](https://github.com/anderseknert/awesome-opa)，再基于它们写自己的。

> 💡 **译注**：为什么「预防」比「检查」划算这么多？事后检查是一个轮询循环：先违规、后告警、再修，中间存在一段实实在在的暴露窗口，且修的动作本身也要人力。准入控制（admission）把这步挪到了 API server 的写路径上——不合规的对象根本进不了 etcd，暴露窗口被压成一个请求的往返时间。代价是策略写错时会把正常的部署也挡住，所以策略上线前要先跑 audit 模式。

### 注意：给应用的任何权限，也同样给了攻击者

```
// difficulty: 2
// impact: 4
```

如果攻击者成功攻破你的应用，他们将拥有和应用完全相同的权限。这也许看起来显而易见，但我的经验告诉我，实践中人们并不认真对待这一点。攻击者将拥有你在 Kubernetes 容器平台内、网络内、云内、第三方 SaaS 集成内、通过 VPN 连接的后台办公位置内的一切能力——**全部能力**。

勒索软件这类坏东西就是这样扩散的：感染网络化应用中的一个点，然后一直走下去。链条的强度真的只取决于最弱的一环。

如果真把这事想透，就会觉得荒谬：你的 REST API 组件除了处理请求、返回响应之外，**根本不该有任何**其他权限。而你知道吗？那是因为它本来就确实不该有，从来都不该有。

### 别忘了云资源

```
// difficulty: 1
// impact: 3
```

我们都见过那些头条。无论是配置成允许匿名访问的 S3 bucket，还是[让攻击者能访问任意客户数据库的 Microsoft Azure CosmosDB 主密钥](https://www.reuters.com/technology/exclusive-microsoft-warns-thousands-cloud-customers-exposed-databases-emails-2021-08-26/)，信息都很清楚：只要用到云资源，就必须始终把它们及其配置放在心上。

Kubernetes 生态里有各种控制器让云集成变得简单，而简单是好事。但绝不能让简单成为牺牲安全的理由。所以你必须确认这些控制器没有给它们管理的资源打上天真的安全设置。对那些不清楚说明自己如何处理安全的工具，应该直接拒绝。最基本的排除项包括：不说明需要哪些 IAM 权限的工具，以及不提供配置「它会设置哪些权限」手段的工具。

### 你的应用是否在云上拥有意料之外的权限？

```
// difficulty: 2
// impact: 3
```

你有没有给云服务器授予访问和修改云资源的权限？[AWS 称之为 instance profile](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_switch-role-ec2_instance-profiles.html)（其他云厂商有同样概念但名字不同），它赋予一台虚拟机修改云资源的权限。由于容器化应用运行在那台虚拟机里，它也能拥有这些权限。它只需要对云的元数据服务发起一系列网络调用，就拥有了你给服务器的同等访问级别——因为它跑在服务器上，云就把它当成「服务器」。

我反复看到的情况是：人们为了让自己想做的事**能跑通**，就在服务器的 instance profile 里这里加几条、那里加几条权限。创建一个负载均衡器、更新几条 DNS 记录、改一下 autoscaling group，诸如此类。但他们只是为了支撑预期用例，并没有意识到所有非预期用例也会拥有同样的权限。

> 💡 **译注**：这条容易被低估，是因为它的风险不体现在「当前权限够不够用」，而体现在「被攻破时权限有多大」。容器逃逸或 RCE 之后，攻击者第一步往往就是 `curl` 一下 `169.254.169.254` 拿临时凭证——这一步不需要任何 Kubernetes 权限，只需要网络可达。所以对策不是收紧 RBAC，而是给元数据服务加一层限制（如 IMDSv2 强制、或网络策略阻断 Pod 访问该地址），并把 instance profile 的权限压到真正必需。

### 定期扫描所有已部署的容器镜像

```
// difficulty: 3
// impact: 2
```

许多容器镜像 registry 支持在镜像推送时扫描。这很好！NSA/CISA《Kubernetes Hardening Guidance》也建议让 admission controller 在部署时请求一次扫描。

但如果因为软件很稳定，镜像被部署着跑了几周甚至几个月呢？几周前的初次扫描可能是干净的，而今天再扫一次就会显示出漏洞。糟糕。

所以我是「定期扫描所有实际部署在 Kubernetes 容器平台上的容器镜像」的坚定支持者。把这项检查自动化：枚举所有已部署的容器镜像版本，每天扫描一次。

这样你就能用最新的漏洞数据库，去对冲那些更新不频繁的稳定软件的旧镜像。如果扫描在依赖里发现问题，你可以用更新的依赖重建镜像，然后（希望）在几乎没有其他改动的情况下重新部署，因为代码本身没有变。

### 定期对整套系统做安全测试

```
// difficulty: 1
// impact: 4
```

你的软件工程师有一样外部威胁没有的东西：源代码访问权。如果你还给他们时间和授权去做安全测试，奇迹就可能发生。

在过去的某个项目里，我津津乐道地记得：我们发现用某种自动化方式创建某类资源，会让整个系统戛然而止。一台笔记本就能成功地对整个系统发起拒绝服务攻击，而且它并没有做任何明显恶意的事。

即使你的工程师没有受过专门的安全训练，核心思路也是植入「安全优先」的思维。而这可能就是顺风顺水与安全灾难之间的差别。

### 制定灾备（DR）计划并演练它

```
// difficulty: 5
// impact: 5
```

跟我聊过的公司里，认为灾备只等于「备份」的数量令人瞠目。提示：真的不是。备份是必要条件，但远不充分。

从灾难中恢复，意味着有能力在特定时间窗内把整套技术栈在别处立起来。虽然灾难通常被理解为整个云区域宕机，但我认为安全事件当然也算灾难！既然你已不能再信任已部署的应用，你就得回答这个问题：你能多快摧毁全部基础设施，并回到事件发生前的状态？

那些仍认为 DR 就等于「备份」的公司，在被问到这个不舒服的问题时，往往会承认自己甚至没有定期尝试从备份恢复。如果信息技术是你业务的核心，请认真对待这件事。

### 使用入侵检测系统（IDS）与安全信息与事件管理（SIEM）系统

```
// difficulty: 3
// impact: 3
```

《Kubernetes Hardening Guidance》提到了这两者，但并没有真正告诉你该拿它们做什么、怎么用。

IDS 记录并监控应用的正常行为，并不断把实际活动与这些基线比对。如果某个应用开始以新的方式行事，这可能是它已被攻击者利用的信号。比如它平时不读写文件，现在开始尝试读写文件，这就是个相当明确的信号——它不会是自己突然想这么干的。

[CNCF 项目 Falco](https://falco.org/) 也能帮你落实这条建议。写规则当然繁琐，但为应用提供护栏是必要的。[社区已经提供了不少规则](https://github.com/developer-guy/awesome-falco)，可以从那里起步。

Falco 可以配合比如 Elasticsearch，检查你的（审计）日志，从而[充当 SIEM](https://falco.org/blog/detect-malicious-behaviour-on-kubernetes-api-server-through-gathering-audit-logs-by-using-fluentbit-part-2/)。我也推荐这样用它。如果你已经有别的系统，那当然用你的。但**总得用点什么**。因为如今很多法规要求你在数据泄露时通知用户，所以你真的需要一个能帮助管理安全信息与事件的系统。安全日志的数据量太大，手工处理不现实，尤其是在你正被攻击的时候。

信息安全不是打一次勾就完事，它是一个持续的过程。威胁在不断演化，应对方式也必须如此。通过给平台加上护栏、不断追求只给应用和服务器最小权限，我们能缩小攻击面。这在云上尤其重要。

云固有的复杂性和动态性，给了攻击者很多发起攻击和藏身的地方。限制这些机会是我们的责任。

## 结语

Kubernetes 既不默认安全，也[不是单靠自己就安全](https://elastisys.com/what-do-i-need-to-add-on-top-of-kubernetes/)。你完全可以、也必须要加固它的配置。云厂商提供的所谓「[托管 Kubernetes 服务](https://elastisys.com/managed-container-services-kaas-kpaas-caas-explained-and-compared/)」，替你做的基本上只是本文建议中极小的一部分（如果有的话）。它们当然也不会补上纵深防御所需的其他工具，而且按它们的「共担责任模型」（这里是 [AWS 的](https://aws.amazon.com/compliance/shared-responsibility-model/)，无意单独点名），它们也不打算这么做——它们负责的是云**本身**的安全，而云**里面**的安全由你负责。

踏上云原生之旅时，请记住这一点。

## 总结

- **先做 ROI 最高的那几条。** 网络隔离（难度 1、影响 5）和镜像持续扫描（难度 1）是投入产出比最高的两件事；Pod 最小权限、RBAC、审计日志难度更高，但漏掉的代价也更大。
- **「扫过一次」不等于「安全」。** 不管是入库扫描还是部署时扫描，都假设了镜像会被频繁更新。正确做法是每天枚举在跑的镜像并重新扫描，把变异窗口压到 24 小时以内。
- **默认值就是最不安全的那个值。** 匿名请求、默认 ServiceAccount token、永不过期的 admin token、扁平网络——这些都是「开箱即用」的代价，必须逐项显式关掉或收紧，并写进准入策略，而不是靠人记得。
- **工具解决配置面，解决不了策略面。** Kubescape 和 kube-bench 能告诉你控制面配置对不对，但无法判断你的 registry 扫描策略是否真的在跑、审计日志是否被解析、instance profile 权限是否收窄。这些要落到流程和评审里。
- **容易踩的坑：把「托管」当成「已加固」。** 云厂商的托管 Kubernetes 只保证云本身的安全，云里面的配置、网络策略、镜像扫描、云资源权限仍然是你的责任；同理，灾备也不等于备份——没演练过的恢复流程在真出事时大概率不能用。

一句话：Kubernetes 的安全是一个持续的、按层收窄的工程，而不是一份打勾清单。
