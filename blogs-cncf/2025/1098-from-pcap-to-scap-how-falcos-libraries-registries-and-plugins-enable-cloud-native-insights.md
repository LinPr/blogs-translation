# 从 PCAP 到 SCAP：Falco 的库、注册表与插件如何支撑云原生洞察

> 原文标题：From PCAP to SCAP: how Falco’s libraries, registries, and plugins enable cloud native insights
> 原文链接：https://www.cncf.io/blog/2025/01/22/from-pcap-to-scap-how-falcos-libraries-registries-and-plugins-enable-cloud-native-insights/
> 发布日期：2025-01-22

---

## 核心要点

- Falco 已于 2024 年 2 月晋升为 CNCF **毕业项目**，其技术底座是两个库：**libscap**（System CAPture）与 **libsinsp**（System INSPection）。
- **libscap** 与内核模块或 eBPF probe 直接通信，负责活体抓取、trace 文件管理、事件读取与 OS 状态抽取，并把事件持久化为 **`.scap`** 文件。
- **libsinsp** 在 libscap 之上补充进程元数据、文件描述符、用户归属等上下文，把底层系统原语映射成程序、文件这类高层实体，并提供事件过滤与规则引擎。
- 插件（plugin）框架让同一套库可以接入 syscall 之外的数据源，例如云审计日志、容器事件等遥测。
- **Stratoshark** 是 Sysdig 团队基于这两个库做的开源项目，把 Wireshark 式的 PCAP 分析体验搬到 SCAP 上，且与 **Falco、Sysdig CLI 共用同一文件格式**。
- 与 Tracee、Tetragon 的差别在定位：后两者以纯 eBPF 为主、更强调实时检测与策略下发；Falco + Stratoshark 的差异点是易用性、插件可扩展性以及事后取证的取舍。

## 导读

容器运行时安全工具讲「监控 syscall」的很多，但能把 syscall 事件存下来、事后像抓包一样回放的很少——这中间的差距，是「实时告警」与「可取证」两种能力的差距。这篇文章从 Falco 的两个底座库讲起：libscap 解决「抓得到、存得下」，libsinsp 解决「看得懂」。在此之上，插件框架把数据源从内核 syscall 扩展到云审计日志，Stratoshark 则把 SCAP 文件变成可以用图形界面逐条翻看的取证材料。读者读完能清楚这条工具链的分层，以及它和 Tracee、Tetragon 这类纯 eBPF 方案各自的取舍。

---

在云原生系统里，要理解复杂、分布式的 Web 应用行为，需要的工具必须能把系统活动拆解到最底层。正如已[**晋升 CNCF 毕业项目**](https://www.cncf.io/announcements/2024/02/29/cloud-native-computing-foundation-announces-falco-graduation/)的 [**Falco**](http://falco.org) 所展示的，这通常从监控 Linux 内核的系统调用开始，再**对数据做跨云与 Kubernetes 的富化**，最终产出可行动的运行时洞察。Falco 的库、注册表与插件不仅改变了 Linux 运行时安全的做法，也为一个正在成长的工具生态打下了基础——这些工具能够在云原生基础设施中分析系统行为。

### Falco 的基石：libsinsp 与 libscap

Falco 的核心是两个基础库：[**libsinsp**](https://github.com/falcosecurity/libsinsp)（System INSPection LIBrary，系统检查库）与 [**libscap**](https://github.com/falcosecurity/libscap)（System CAPture LIBrary，系统抓取库）。正是这两个库，让 Falco 及其他工具能够从操作系统中抽取、富化并分析系统调用事件。

- **libscap** 是底层的骨架，负责活体抓取控制、trace 文件管理、事件读取与 OS 状态抽取。它直接与驱动通信——例如内核模块或 eBPF probe——抓取 syscall 事件，并把它们存进 System CAPture（[**.scap**](https://sysdig.com/learn-cloud-native/what-is-an-scap-file/)）文件。

- **libsinsp** 建立在 libscap 之上，为原始 syscall 数据补充上下文，例如进程元数据、文件描述符与用户归属。它镜像 OS 状态，使用户可以把底层系统原语当作程序、文件这类高层实体来对待。配合高级事件过滤与规则引擎，libsinsp 把原始系统数据转换成有意义的洞察，大幅简化分析工作。

这两个库合起来构成了 Falco 运行时安全能力的骨架，同时也赋能了其他开源项目。

下图是这条链路的层次关系：

{{< figure src="/images/posts/cncf/1098-from-pcap-to-scap-how-falcos-libraries-registries-and-plugins-enable-cloud-native-insights/01-libscap-libsinsp.svg"
    caption="libscap 负责「抓得到」：与驱动通信并把事件落成 .scap；libsinsp 负责「看得懂」：补上下文、映射成高层实体并提供规则引擎。Falco、Stratoshark、Sysdig CLI 共处最上层，共享同一文件格式。" >}}

> 💡 **译注**：为什么要把「抓」（libscap）和「解析」（libsinsp）切成两个库，而不是一个？关键在**文件格式即接口**。libscap 把内核事件写进 `.scap`，这等于给运行时数据定义了一种类似 PCAP 的落盘格式；libsinsp 只从事件流读取，不关心事件来自活体内核还是磁盘上的旧文件。这个切分带来三个直接收益：抓取端的权限要求（需要 CAP_SYS_ADMIN / eBPF）与消费端可以分离部署；同一份 SCAP 可以被 Falco 做在线告警、又被 Stratoshark 做离线逐条回放；libsinsp 的规则引擎不需要为「读文件」和「读内核」写两套逻辑。代价是格式兼容性成了硬约束——新事件类型必须同时进 libscap 的编码层与 libsinsp 的解析层。

### 插件在能力扩展中的角色

Falco 的插件框架让这些库可以适配 syscall 之外的多种数据源。[**插件**](https://github.com/falcosecurity/plugins)可以用来摄取与处理云审计日志、容器事件以及其他遥测数据，使 Falco 的能力远远超出传统的 syscall 监控。这种灵活性为新工具与集成的出现打开了门，让 Falco 的生态更具通用性与价值。

### Stratoshark：从 PCAP 到 SCAP

在利用 Falco 这些库的项目中，最令人兴奋的进展之一是 [**Stratoshark**](https://sysdig.com/opensource/Stratoshark)——一个来自 Sysdig 团队的开源项目。Stratoshark 把 Wireshark 这类工具所提供的、人们早已熟悉的 Packet CAPture（[**PCAP**](https://sysdig.com/learn-cloud-native/what-is-a-pcap-file/)）分析体验，带进了以 [**SCAP**](https://github.com/draios/sysdig-workshop-forensics/blob/master/example0/commands) 文件为代表的云原生系统时代。

借助 **libsinsp** 与 **libscap**，Stratoshark 抓取并分析 syscall 活动与云审计日志，为解剖这些数据集提供强大而友好的界面。它支持的[**文件格式与 Falco、Sysdig CLI 一致**](https://sysdig.com/blog/falco-vs-sysdig-oss)，因此可以在这些工具之间无缝切换。有了 Stratoshark，用户可以像网络管理员多年来用抓包工具那样，过滤并分析系统调用活动，从而对云环境中应用层的行为获得新的洞察。

### 生态方案对比：Tracee、Tetragon 与 Falco

探索系统调用监控能力的并不只有 Falco 与 Sysdig。Tracee 与 Tetragon 是值得注意的替代方案，它们各有独特路径：

- [**Tracee**](https://github.com/aquasecurity/tracee) 使用 eBPF 监控运行时活动、检测安全事件，强调对系统行为的实时可见性，并发现可疑的运行时活动模式。

- [**Tetragon**](https://github.com/cilium/tetragon) 主打 Kubernetes 感知的可观测性与安全策略执行。它把策略直接下推到 eBPF 中执行，声称能在提供实时运行时策略执行的同时降低开销。

{{< figure src="/images/posts/cncf/1098-from-pcap-to-scap-how-falcos-libraries-registries-and-plugins-enable-cloud-native-insights/02-compare.svg"
    caption="两条路线的侧重差别：Falco / Stratoshark 把重心放在数据可留存、可回放的取证链路上，Tracee / Tetragon 更强调实时检测与策略下推。" >}}

**Falco** 与 **Stratoshark** 的区别点在于可接近性与灵活性。Falco 的插件架构，加上 Stratoshark 读取 SCAP 做事后取证的能力，把类 Wireshark 的体验带到了 Linux 内核与云原生世界。这两者的组合还弥合了系统调用数据与上层云、Kubernetes 日志抽象之间的鸿沟，无论目的是安全还是性能调优。

### 为什么在云原生语境下理解系统调用很重要

[**系统调用**](https://sysdig.com/blog/kernel-introspection-from-linux-to-windows/#:~:text=System%20calls%20(syscalls%20for%20short,space%20applications%20and%20the%20kernel.)是应用与操作系统之间的接口，是理解容器工作负载行为的基础。Falco、Tracee 与 Tetragon 这类工具让开发者与运维人员能够窥探这些交互，从而发现异常、优化性能并改进安全可观测性。

Falco 的库与插件为这类分析提供了基础，使系统调用既可访问又可行动化。通过支撑 Stratoshark 这类工具，它们让云原生系统能够被更深入地探索，同时保持与其他数据源、其他生态集成的灵活性。

### 前路

随着云原生采用度继续提高，Falco 与 Stratoshark 这类工具会越来越关键。它们统一系统调用数据、为其补充上下文、并以易用的方式呈现出来的能力，让团队能够排障、加固并优化现代应用。

[**Falco 对 CNCF 生态的贡献**](https://www.cncf.io/blog/2024/11/06/why-falcos-new-response-engine-is-a-game-changer-for-open-source-cloud-native-security/)体现了开源协作的力量，也说明构建那些能激发创新的基础工具有多重要。有 Stratoshark 这类项目领头，从 PCAP 到 SCAP 的演进是云原生时代安全与可观测性的一次跃迁。

如果你想现在就试用 Stratoshark，可以访问 [**https://stratoshark.org**](https://stratoshark.org)。

---

## 总结

- Falco 的能力不是单点功能，而是**分层**：libscap 负责抓取与落盘，libsinsp 负责富化与规则匹配，插件负责换数据源。
- `.scap` 这个文件格式是整套生态的连接点——Falco、Sysdig CLI、Stratoshark 共用它，因此抓取与消费可以解耦。
- Stratoshark 的意义在于把**事后取证**变成一等能力：线上告警只能告诉你「发生过」，回放 SCAP 才能告诉你「怎么发生的」。
- Tracee、Tetragon、Falco 三者不是互相替代的关系：前两者把策略执行位置往前推（eBPF 内阻断），Falco 把分析位置往后延伸（离线取证与插件扩展）。
- 选型时可以问一个具体问题：出事后你需要什么？要实时阻断就偏 Tetragon，要通用检测就偏 Tracee，要可留存可回放的分析材料就偏 Falco + Stratoshark。
