# 入门：什么是容器运行时安全？

> 原文标题：Introduction: what is container runtime security?
> 原文链接：https://www.cncf.io/blog/2023/09/08/introduction-what-is-container-runtime-security/
> 发布日期：2023-09-08
> 原文作者：Rob Newsome

---

## 核心要点

- 容器生命周期分 **build / ship / run** 三段，镜像扫描（build）与编排安全（ship）投入最多，**runtime 段最少被审视**，而恰恰是应用活着、在处理数据的那一段。
- 容器之间相互隔离，但**共享宿主机内核**——一次容器逃逸就可能触达同机其他容器甚至宿主机，这是运行时安全必须实时生效的根本原因。
- 运行时安全的主流实现方式是**监视进程发起的系统调用**：抓内核数据（常借助 eBPF），用规则集比对，命中即告警或阻断。
- Falco 是这条路径的代表实现：规则用 YAML 定义，包含 `rule` / `desc` / `condition` / `output` / `priority` 五个字段，命中规则后按 `priority` 级别产出告警。
- 检测只是前半程，**响应必须自动化**：Falco 可把输出投递到文件、stdout 或 webhook，再由 webhook 触发 Kubernetes API 调用杀掉问题 Pod。
- 常见方案不止 Falco：Aqua Security、Sysdig Secure、Prisma Cloud、NeuVector 各有侧重，选型要看是否需要镜像扫描、取证、合规检查等配套能力。

## 导读

几乎所有团队都在做镜像扫描和集群编排加固，但「容器已经跑起来之后」这一段往往没人管。这篇文章把运行时安全的必要性讲得很直白：容器共享宿主机内核，逃逸一次就是整台机器失守，所以防护必须发生在系统调用这一层、并且在毫秒级做出反应。文章用 Falco 作样本，展示了规则怎么写、告警怎么出、响应怎么闭环，最后横向列了几家商业产品的位置。读完你能判断自己的集群缺的是「检测」还是「响应」，也能看懂一条 Falco 规则到底在表达什么条件。

---

容器运行时安全指的是：在容器化应用的**运行阶段**，用主动的措施与控制手段去保护它。在当今的 DevOps 世界，应用需要快速部署，容器的使用因此越来越普遍。这些容器化环境被设计得轻量、可移植、可伸缩。但它们同时也在运行时引入了新的潜在安全漏洞面，于是就有了专门的措施来保障其安全。

### 容器运行时安全为什么重要

容器有一个清晰的生命周期——build、ship、run。人们在 build 阶段（例如容器镜像扫描）和 ship 阶段（例如安全的容器编排）已经投入了大量关注，而 runtime 阶段受到的审视往往较少。然而这个阶段至关重要：正是应用活着、在处理数据的时候，它们才成为攻击者眼中诱人的目标。

{{< figure src="/images/posts/cncf/517-introduction-what-is-container-runtime-security/02-lifecycle.svg"
    caption="容器生命周期的三段安全投入：build 与 ship 两段已有成熟工具链，run 段最薄却决定逃逸发生时的爆炸半径。" >}}

容器是隔离的，但它们**共享宿主机的内核**。如果恶意行为者从某个容器里逃逸出去，就可能访问到其他容器或宿主机，导致严重的安全事件。因此，在运行时部署健壮的安全措施至关重要。

### 容器运行时安全是怎么工作的？

容器运行时安全包括对容器化环境进行实时监控与保护。这通常意味着检查容器内进程向 Linux 内核发起的系统调用。任何异常或潜在有害的活动都可以被检测出来并告警，或者被阻断。

以 Falco 为例，它是 Sysdig 的一个开源项目。它通过接入 Linux 内核数据、使用 eBPF（Extended Berkeley Packet Filter）工具，并把系统调用与一组定义在 YAML 文件中的规则做比对，从而为容器提供运行时安全。如果某个系统调用违反了规则，Falco 就发出告警。

下面是一条 Falco 规则示例：

```
- rule: Unexpected inbound tcp connection
  desc: Detect inbound network connections to applications
  condition: >
    inbound and not trusted and container
  output: >
    Inbound connection to %container.image.repository% (command=%proc.cmdline% container_id=%container.id% image=%container.image.repository%) from %fd.sip%:%fd.sport% to %fd.dip%:%fd.dport% (user=%user.name% command=%proc.cmdline% container_id=%container.id% image=%container.image.repository%)
  priority: WARNING
```

在这条规则里，只要 Falco 检测到有任何意料之外的入站 TCP 连接指向正在运行的容器，它就会告警。

> 💡 **译注**：为什么运行时安全普遍选择「看系统调用」而不是「看日志」或「看网络包」？因为容器里的进程无论做什么——读 `/etc/shadow`、执行 `curl`、调用 `setns` 逃逸——最终都要落到内核的系统调用上。系统调用是唯一无法绕过的一层，日志可以被关闭，网络包在加密后无法解析，只有 syscall 是必经之路。代价是数据量极大，所以 Falco 这类工具必须在内核侧做过滤（eBPF 程序）而不是把事件全量搬到用户态。

下图展示运行时安全的检测与响应闭环：

{{< figure src="/images/posts/cncf/517-introduction-what-is-container-runtime-security/01-runtime-detect.svg"
    caption="运行时安全的四段链路：进程发起系统调用，内核侧 eBPF 探针先做过滤，用户态规则引擎按 YAML condition 判定，命中后经 webhook 触发自动处置。" >}}

内核侧的 eBPF 探针负责把系统调用事件筛出来，用户态的规则引擎只处理「可能有问题」的那部分；一旦命中，告警流向文件、stdout 或 webhook，由后两者再触发自动化处置。

### 实现容器运行时安全的可选方案

有多种工具可用于实现容器运行时安全，各有其长处与特性。

- **Falco**：如前所述，Falco 接入 Linux 内核，用规则引擎检测异常行为。
- **Aqua Security**：为容器提供运行时防护，并帮助自动化安全控制。
- **Sysdig Secure**：提供容器运行时安全、取证与漏洞管理。
- **Prisma Cloud by Palo Alto**：提供全面的安全能力，包括镜像扫描、漏洞管理、合规检查与运行时防护。
- **NeuVector**：提供从 build 到 ship 再到 run 的端到端容器防护。

### 响应威胁

一旦检测到潜在威胁，及时响应对减少损失至关重要。这可能包括杀掉被攻陷的容器、将其隔离以便进一步调查，或回滚到先前的版本。事件响应流程应尽可能自动化。

例如在 Falco 中，规则被触发后可以发出告警或触发自动化响应。告警可以被转发到指定位置，例如文件、stdout 或 webhook，而 webhook 又能进一步触发自动化响应，比如调用 Kubernetes API 杀掉出问题的 Pod。

```
program_output:
  enabled: true
  keep_alive: false
  program: "jq '{text: .output}' | curl -d @- -X POST http://webhook.site"
```

这个例子展示了 Falco 的一种输出配置：它把 JSON 格式的输出发送到指定的 webhook。

### 结论

总结一下，在 DevOps 环境里，容器运行时安全是整体安全策略中不可或缺的一面。容器的动态特性要求保护措施必须实时、自动化。市面上有 Falco、Aqua Security、Sysdig Secure 等多种工具可提供健壮的运行时安全能力。对威胁做出自动化且及时的响应，能保证容器化应用的韧性与可靠性，在保护数据和系统资源的同时，维持住容器之所以诱人的那份速度与敏捷。

---

## 总结

- **运行时安全补的是三段生命周期里最薄的一段**：build 阶段有镜像扫描、ship 阶段有编排加固，而 run 阶段往往只靠「不出事」来证明自己没问题。
- **共享内核既是容器的效率来源，也是它的系统性风险**：隔离靠 namespace 与 cgroup，而非独立内核，所以逃逸的爆炸半径是整台宿主机。
- **检测点是系统调用，不是日志**：任何容器内行为最终都要经过内核，因此 syscall 是不可绕过的观测面；eBPF 让这件事在生产负载下变得可行。
- **规则即策略**：Falco 的 YAML 规则用 `condition` 描述「什么行为算异常」、用 `output` 描述「告警里带哪些上下文（容器名、镜像、进程命令行、源/目的 IP 端口）」、用 `priority` 描述「多严重」。
- **没有响应的检测只是噪音**：告警必须能落到可执行的通道（webhook → Kubernetes API），否则团队只会把告警静音。
- **选型看配套能力**：Falco 强在开源规则生态，商业产品强在镜像扫描、取证、合规的一体化，实际部署常常是二者并存。
