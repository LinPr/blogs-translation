# 为什么 Falco 的新响应引擎是开源云原生安全领域的一场变革

> 原文标题：Why Falco’s new response engine is a game changer for open source cloud native security
> 原文链接：https://www.cncf.io/blog/2024/11/06/why-falcos-new-response-engine-is-a-game-changer-for-open-source-cloud-native-security/
> 发布日期：2024-11-06
> 原文作者：Falco Team、Nigel Douglas

---

## 核心要点

- Falco Talon 正式进入 [falcosecurity](https://github.com/falcosecurity/falco-talon) GitHub 组织，Helm chart 从 **0.1.1** 起步；它把 Falco 规则与「actionner」绑定，规则命中后直接调用 Kubernetes API 原语（NetworkPolicy、label、优雅终止）完成隔离，全程不需要写代码。
- 新增基于 **Google RE2** 的 regex 运算符，但官方明确提示它比其他字符串比较运算符慢**最多 10 倍**，简单场景仍应用相等/前缀匹配。
- 新增 `val()` 运算符，条件右侧终于可以引用另一个字段，从而写出「进程删除自己的可执行文件」这类规则。
- Helm 中设置 `driver.kind=auto` 后，driver loader 会按节点实际内核自动选择 eBPF、kmod 或现代 eBPF 驱动，同一个集群里不同内核版本的节点可以混跑。
- 内置 Prometheus 指标端点，可直接接出现成的 Grafana 面板；另有官方插件 Rust SDK，支持动态与静态链接两种插件。
- Falco 累计下载 **1.3 亿次**；社区规则集最近一个月下载超过 **1.2 亿次**，据此推算每天约有 **100 万个活跃节点**在跑最新规则集。

## 导读

Falco 在 2024 年 2 月拿到 CNCF 毕业资格，此后项目重心转向性能、稳定性与使用体验。这篇文章盘点的是这一轮更新里最有分量的几项：从「只会告警」走向「能自动响应」的 Talon 响应引擎、补上表达能力短板的 `val()` 与 regex 运算符、抹平异构内核差异的自动驱动选择，以及让指标直接进 Prometheus 生态的内置端点。如果你关心运行时安全的「检测之后怎么办」，Talon 这部分值得细读；如果你只是运维 Falco 本身，自动驱动选择和 Prometheus 指标会立刻省事。

---

Falco 于 2024 年 2 月 29 日拿到 [**CNCF 毕业（Graduated）资格**](https://www.cncf.io/announcements/2024/02/29/cloud-native-computing-foundation-announces-falco-graduation/)。今年早些时候在巴黎 KubeCon EU 上庆祝完这个里程碑之后，项目又陆续交出了好几项值得单独拿出来讲的更新。

Falco 社区近期的开发精力集中在提升性能与稳定性，让采用 Falco 的用户获得尽可能好的体验。比较显著的改进包括：新增以 Prometheus 格式暴露指标的端点、为你的系统自动挑选最合适的驱动、新增一个用 Kubernetes 元数据丰富采集结果的 collector，以及许多其他特性。

以下是重点内容：

## Falco Talon

[**Falco Talon**](https://falco.org/blog/falco-talon-v0-1-0/) 现在正式属于 GitHub 上的 [**falcosecurity**](https://github.com/falcosecurity/falco-talon) 项目。在 Helm 里搜索 Falco Talon，可以看到它已正式从 0.1.1 版本起步。那么 Falco Talon 到底是什么？它是专为 Falco 打造的响应引擎。响应动作与 Falco 规则绑定，因此当某条检测规则被触发时，规则里列出的任意一个 [**actionner**](https://docs.falco-talon.org/docs/actionners/list/) 都可以针对这个不受欢迎的行为被触发。

```
helm search repo falcosecurity/falco-talon
NAME                     	CHART      APP VERSION	DESCRIPTION                   
falcosecurity/falco-talon	0.1.1        	0.1.1      	React to the events from Falco
```

Talon 重新思考了组织在云原生架构中应该如何响应威胁，它提供了业界首个[**由 API 驱动的方法**](https://dzone.com/articles/rethinking-threat-detection-and-response-in-cloud)：直接借助已有的 API 原语来缓解威胁，例如 [**networkpolicy**](https://docs.falco-talon.org/docs/actionners/list/#ciliumnetworkpolicy)、[**label**](https://docs.falco-talon.org/docs/actionners/list/#kuberneteslabel) 的强制施加，以及优雅[**终止**](https://docs.falco-talon.org/docs/actionners/list/#kubernetesterminate)。这是一种无代码（no-code）的威胁隔离实现：在 YAML 里把 Falco 规则关联到 Falco 动作，然后让自动化的 API 响应自行发挥作用。在当下快速演进的 Kubernetes 与云环境中，这是最快、最高效也最可靠的做法。

{{< figure src="/images/posts/cncf/1012-why-falcos-new-response-engine-is-a-game-changer-for-open-source-cloud-native-security/01-talon-flow.svg"
    caption="Falco Talon 的响应链路：检测规则命中后，Talon 按 YAML 中声明的绑定挑选 actionner，最终落到 Kubernetes API 原语上执行隔离动作。检测侧与执行侧之间只靠 YAML 耦合，加一个响应动作不需要改引擎。" >}}

> 💡 **译注**：Talon 之所以强调「API 驱动」，是因为在 Kubernetes 里几乎所有隔离手段最终都要落到 API 对象上——NetworkPolicy 改的是网络策略，label 改的是对象元数据，终止改的是 Pod 生命周期。绕开 API 直接操作节点（改 iptables、kill 进程）会与控制器、调度器、审计链脱节，还容易在节点重启或对象被重建后失效。把响应动作表达为 API 调用，等于把「安全动作」纳入与业务同一套声明式治理与 RBAC 体系，这也是它可以做到「无代码」的前提。

## 新的 regex 运算符

新增的正则表达式（RegEx）运算符允许你使用 [**Google RE2**](https://github.com/google/re2/wiki/Syntax) 库在字符串字段中匹配模式。它很强大，但需要说明的是：regex 运算符明显更慢——可能比其他字符串比较运算符慢最多十倍——因此简单场景仍推荐使用后者。例如，要在文件描述符中检测某些模式，可以这样写：`fd.name regex [a-z]*/proc/[0-9]+/cmdline`。

用户在选择 regex 而非更简单的字符串操作时，务必留意性能影响。

> 💡 **译注**：这里的「慢」不是算法复杂度问题——RE2 保证线性时间、不会回溯爆炸——而是热路径成本问题。Falco 的规则要在每个系统调用事件上求值，一秒钟可能是几十万次；即使是线性扫描，也比一次相等比较贵一个数量级。所以性能敏感的环境里，能写 `=` 就别写 `regex`。

## 新的集成与数据源

社区再一次在扩展 Falco 能力上发挥了关键作用，接入了新的告警目标，包括 Dynatrace、Sumo Logic、OpenTelemetry Traces 和 Quickwit。这些集成让用户在接收与分析安全告警时有了更多选择，使 Falco 能够无缝对接既有的生态工具。

此外，Falco 现在可以从 Google Kubernetes Engine（[**GKE**](https://cloud.google.com/blog/products/identity-security/wrangle-your-alerts-with-open-source-falco-and-the-gcpaudit-plugin)）采集 Kubernetes 审计日志，也能采集 [**journald**](https://github.com/gnosek/falco-journald-plugin) 的日志，从而对集群活动与系统级事件有更深的可见性。新的数据源也在增加，比如 [**Kafka**](https://github.com/falcosecurity/plugins/tree/main/plugins/kafka) 与 [**Keycloak**](https://github.com/mattiaforc/falco-keycloak-plugin)，这拓宽了 Falco 能收集事件的环境范围。这些增强让团队可以在更多类型的架构上检测威胁、监控合规。

## 字段变换器与条件中的值比较

这适用于以下变换运算符：`toupper, tolower, b64` 和 `basename`。以前无法写出把一个字段与另一个字段做比较的条件，比如检测「某个进程删除了自己的可执行文件」。这个限制存在的原因是：条件右侧不能使用字段值。而在这一版中，我们引入了 `val()` 运算符，解决了这个问题。

```
evt.type = unlink and proc.exepath = val(fs.path.name)
```

这条规则只有在进程的可执行文件路径（`proc.exepath`）与 unlink 的目标（`fs.path.name`）相同时才会触发，从而有效地检测出进程试图删除自己的可执行文件。此外，你可以在比较的左右两侧都应用简单的变换运算符：`toupper()` 和 `tolower()` 转换字符串大小写，`b64()` 解码 base64 编码的字符串。

请持续关注，后续还会引入更多变换器以支持更多场景！详情请查阅变换运算符的相关文档。

> 💡 **译注**：`val()` 出现之前，Falco 条件里的比较右值只能是字面量，于是「A 字段与 B 字段相等」这类规则只能靠多条规则加外部关联来近似，既脆弱又抓不到竞态。它把条件系统从「过滤器」升级成了「可自省的关联器」，这也是为什么官方把它和「删自己的可执行文件」这个例子绑在一起——这是典型的容器逃逸/反取证手法。

## 自动驱动选择

在多样化的 Kubernetes 环境中部署，现在更省事了！使用官方 Falco Helm chart 并设置 `driver.kind=auto` 时，驱动加载器会替你聪明地完成这些重活。

它是这样工作的：驱动加载器会自动生成一份新的 Falco 配置文件，并根据 Falco 部署所在的具体节点选择正确的引擎驱动。这意味着无论你用的是 eBPF、kmod 还是现代 eBPF 驱动，Falco 都会根据环境动态配置自己。

在很多 Kubernetes 集群里，节点之间的内核版本、能力、驱动兼容性都可能不同。有了这个自动选择特性，你可以在同一个集群的不同节点上无缝部署不同的 Falco 驱动。

这种配置方式带来灵活性，并确保 Kubernetes 集群里的每个节点都以尽可能优化的方式运行 Falco，而不需要手工配置。只需在 Helm chart 中设置 `driver.kind=auto`，剩下的交给 Falco。

## 内置 Prometheus 指标

如果你一直关注 Falco 的开发，大概知道我们一直在改善对指标的支撑，用来告诉你 Falco 引擎的运行状况。现在我们引入了 [**Prometheus 支持**](https://falco.org/docs/metrics/falco-metrics/#prometheus-support)，这样你可以更好地把 Falco 接入现有的性能监控设施，同时也为社区铺平了道路——可以做一个官方 Grafana 面板，直接集成进用户的 chart 里。我们集成了新的端点，以 Prometheus 格式暴露大量有用的指标，从而支持开箱即用的 Grafana 面板创建。

## 插件 Rust SDK

[**Falco Plugin Rust SDK**](https://gnosek.github.io/falco-plugin-rs/falco_plugin/index.html) 是一套新开发的工具包，用来让开发者用 Rust 语言编写 Falco 插件。Rust 以安全、性能和效率著称，天生适合构建与 Falco 生态交互的高质量插件。

这个 SDK 提供了构建 Falco 插件的健壮框架，对不同插件类型都有灵活支持。开发者既可以创建动态链接插件，也可以创建静态链接插件：

- **动态链接插件**：以共享库形式构建，使用 `crate_type = ["dylib"]`，这类插件借助 `plugin!` 之类的宏来启用各种插件能力。
- **静态链接插件**：使用 `crate_type = ["staticlib"]` 创建，这类插件使用 `static_plugin!` 宏，无需单独管理各项能力。

这个 SDK 简化了插件开发、扩展了 Falco 的功能，同时为 Rust 开发者在 Falco 社区中贡献与创新打开了大门。

## Falco 的增长

回到开头的话题：自今年早些时候拿到 CNCF 毕业资格以来，Falco 的使用量与采用度都迎来了一轮爆发。Falco 的累计下载量现已达到 1.3 亿次，但还不止这些。

当用户以默认配置部署 Falco 时，Falco 每天会检查四次社区规则更新。通过[**来自 GitHub**](https://github.com/falcosecurity/rules/pkgs/container/rules%2Ffalco-rules) 的规则下载统计，我们可以推算每天有多少 Falco 实例在运行——过去一个月里，最新规则集版本的下载量超过 1.2 亿次。简而言之，目前大约有 100 万个活跃节点每天在用最新规则集、订阅社区规则源。这还不包括另外数百万仍在运行旧版本的节点。

感谢大家一直以来对 Falco 项目的支持。希望能在盐湖城的 [KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 上见到你！

---

## 总结

- **从「检测」到「响应」是这一轮最大的变化。** Talon 把规则命中和具体处置动作解耦，动作以 YAML 声明、以 Kubernetes API 执行，安全团队不必为每个剧本写控制器。
- **表达能力的补齐很实用。** `val()` 让条件可以引用其他字段，regex 让模式匹配成为可能，但后者有十倍级的性能代价，属于「知道什么时候不该用」的特性。
- **部署体验的两个减负点。** `driver.kind=auto` 解决异构内核集群的驱动选择问题；内置 Prometheus 端点让 Falco 直接落进既有可观测性栈，不再需要自建导出器。
- **扩展性走双轨。** 一边是社区贡献的输入/输出集成（Dynatrace、Sumo Logic、OTel Traces、Quickwit、Kafka、Keycloak），一边是 Rust SDK 降低写插件的门槛。
- **规模数据说明它是默认选项之一。** 1.3 亿次累计下载、单月 1.2 亿次规则集下载、约 100 万日活节点，这些数字比任何定性描述都更能说明运行时安全在云原生里的位置。
- 一句话：Falco 这一版的重点不是「能发现更多问题」，而是「发现问题之后能自动、可审计地做点什么」。
