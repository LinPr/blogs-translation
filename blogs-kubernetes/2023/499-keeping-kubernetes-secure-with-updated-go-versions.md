# 用更新的 Go 版本保持 Kubernetes 安全

> 原文标题：Keeping Kubernetes Secure with Updated Go Versions
> 原文链接：https://kubernetes.io/blog/2023/04/06/keeping-kubernetes-secure-with-updated-go-versions/
> 发布日期：2023-04-06
> 原文作者：Jordan Liggitt (Google)

---

## 核心要点

- 自 v1.19 起，Kubernetes 每个次版本提供 **12–14 个月**的补丁支持；而 Go 每年发两个次版本、只为最近两个次版本提供安全修复，单个 Go 版本的支持期约一年——于是每个 Kubernetes 次版本支持期的最后几个月，用着的 Go 已经不再受支持。
- 截至本文撰写时，171 个 Go 补丁版本中有 **88 个**包含了对可能有安全影响的问题的修复，Kubernetes 因此不能停在旧 Go 上。
- 过去无法直接给发布分支换 Go 次版本，因为历史上的 Go 次版本变更具有破坏性：Go 1.6 默认开启 http/2、Go 1.17 移除 x509 CN、Go 1.18 默认禁用 SHA-1 证书、Go 1.19 移除当前目录 `LookPath` 行为。
- **2023 年 1 月缺口已闭合**：Kubernetes **1.23+** 全部分支升级到 Go 1.19，且没有任何面向用户的配置或行为变化。
- Go 侧的根本解法是 `GODEBUG` 兼容性设计，承诺新 Go 版本至少维持 **两年（四个 Go 发布）** 的兼容运行时行为，预计随 **Go 1.21** 交付。
- 今后 Kubernetes 分支换 Go 次版本要过五道门：新版发布满 **3 个月**、在新 Kubernetes 次版本里用满 **1 个月**、无已知回归、默认行为不变、`k8s.io/client-go` 等库仍兼容原始 Go 版本。

## 导读

这是一次跨项目的排期修复：Kubernetes 自 v1.19 起把每个次版本的补丁支持期定在 12–14 个月，被「顺带」拉长出来的问题是——它构建时用的那个 Go 版本，比 Kubernetes 自己更早退役。差距看起来只有几个月，但恰好落在每个次版本最需要安全修复的尾巴上，而且不能靠「换个编译器重编」草率解决，因为 Go 次版本升级会带来运行时行为变化。文章交代了缺口是怎么形成的、过去为什么不敢动，以及 Go 团队为此做的向后兼容设计如何让「在补丁版本里升级 Go」第一次变得安全。

---

## 问题所在

自 v1.19（2020 年发布）起，Kubernetes 项目为每个次版本提供 12–14 个月的补丁发布。这使用户能够以年度升级周期评估并采用 Kubernetes 版本，并在一年内持续获得安全修复。

[Go 项目](https://github.com/golang/go/wiki/Go-Release-Cycle#release-maintenance)每年发布两个新的次版本，并为最近两个次版本提供安全修复，因此每个 Go 版本大约有一年的支持期。虽然每个新的 Kubernetes 次版本在首次发布时都是用受支持的 Go 版本构建的，但那个 Go 版本会在 Kubernetes 次版本之前失去支持；而自 v1.19 起延长的 Kubernetes 补丁支持期，只是把这个缺口拉得更大了。

截至本文撰写时，全部 [Go 补丁版本](https://go.dev/doc/devel/release)中略多于一半（88/171）包含了对可能具有安全影响的问题的修复。虽然其中许多问题与 Kubernetes 无关，但也有一些相关，因此使用能获得这些修复的受支持 Go 版本仍然很重要。

一个显而易见的解决方案是直接把 Kubernetes 发布分支更新到新的 Go 次版本。然而 Kubernetes 要避免[在补丁版本中引入破坏稳定性的变更](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-release/cherry-picks.md#what-kind-of-prs-are-good-for-cherry-picks)，从历史上看，正是这一点阻止了把既有发布分支更新到新的 Go 次版本，因为有些变更被认为过于复杂、风险过高或具有破坏性，不适合放进补丁版本。例子包括：

- Go 1.6：默认启用 http/2
- Go 1.14：EINTR 处理问题
- Go 1.17：移除 x509 CN 支持、`ParseIP` 行为变化
- Go 1.18：默认禁用 x509 SHA-1 证书支持
- Go 1.19：移除当前目录 `LookPath` 行为

其中一些变更可以在 Kubernetes 代码里轻松缓解，有些只能通过用户指定 `GODEBUG` 环境变量来关闭，还有一些需要侵入式地改代码，或者根本无法避免。由于这种不一致性，Kubernetes 发布分支通常停留在单一的 Go 次版本上，于是在每个 Kubernetes 次版本支持期的最后几个月里，就面临拿不到相关 Go 安全修复的风险。

当相关的 Go 安全修复只存在于更新的 Kubernetes 次版本中时，用户不得不赶在 12–14 个月支持期结束之前从旧的次版本升级，仅仅为了获得这些修复。如果用户没有准备好做这次升级，就可能留下存在漏洞的 Kubernetes 集群。即使用户能够承受这次意外升级，这种不确定性也让 Kubernetes 的年度支持在规划上变得不那么可靠。

下图示意了缺口是怎么产生的：Kubernetes 次版本的支持窗口比它构建时所用 Go 版本的支持窗口更长，两者不重合的那一段，就是没有任何 Go 安全修复可以采纳的「裸奔期」。

{{< figure src="/images/posts/kubernetes/499-keeping-kubernetes-secure-with-updated-go-versions/01-support-gap.svg"
    caption="Kubernetes 1.26 的支持期（约 14 个月）明显长于 Go 1.19 的支持期（约 12 个月，Go 1.21 发布即 EOL）；尾部约半年里 Kubernetes 分支仍受支持，但它所依赖的 Go 已经不再接收安全修复。" >}}

## 解决方案

我们很高兴地宣布，截至 2023 年 1 月，受支持的 Kubernetes 版本与受支持的 Go 版本之间的缺口已经解决。

过去一年里，我们与 Go 团队紧密合作，解决采用新 Go 版本时的困难。这促成了一场[讨论](https://github.com/golang/go/discussions/55090)、一份[提案](https://github.com/golang/go/issues/56986)、一次 [GopherCon 演讲](https://www.youtube.com/watch?v=v24wrd3RwGo)，以及一份在 Go 中改善向后兼容性的[设计](https://go.dev/design/56986-godebug)，确保新的 Go 版本能够与之前的 Go 版本保持兼容的运行时行为至少两年（四个 Go 发布）。这使得像 Kubernetes 这样的项目可以把发布分支更新到受支持的 Go 版本，而不会让用户遭遇行为变化。

> 💡 **译注**：为什么「兼容两年」这个数字是关键？Go 的兼容承诺历来只覆盖语言与标准库的 **API**，不覆盖**运行时行为**——http/2 是否默认开启、`x509` 是否接受 SHA-1 证书、`LookPath` 是否搜索当前目录，这些都是行为而非 API 的变化，编译能过、测试能过，但线上语义变了。Kubernetes 这种体量的二进制一旦换 Go 次版本，就等于让所有用户在生产环境里赌一把。`GODEBUG` 兼容机制把这些行为变化做成可以按 Go 版本粒度打开的开关，并保证旧行为至少保留两年，于是「升级编译器」第一次变成了一个可以在补丁版本里讨论的动作。

这些改进有望[被纳入 Go 1.21](https://tip.golang.org/doc/godebug)，而且 Go 团队已经在 2022 年底的一个 Go 1.19 补丁版本中交付了有针对性的兼容性改进。正是这些改动让 Kubernetes 1.23+ 能在 2023 年 1 月升级到 Go 1.19，同时避免任何面向用户的配置或行为变化。现在所有受支持的 Kubernetes 发布分支都使用受支持的 Go 版本，并且可以采纳带有可用安全修复的新 Go 补丁版本。

展望未来，Kubernetes 维护者仍致力于让 Kubernetes 补丁版本尽可能安全和低干扰，因此新的 Go 次版本必须满足下列若干要求，现有的 Kubernetes 发布分支才会更新到它：

1. 新的 Go 版本必须已经发布至少 3 个月。这给 Go 社区留出采用时间，也给问题或回归的报告留出时间。
2. 新的 Go 版本必须在一个新的 Kubernetes 次版本中使用至少 1 个月。这确保所有会阻塞 Kubernetes 发布的测试都能在该 Go 版本上通过，并给 Kubernetes 社区留出对候选版本和新次版本早期采用的反馈时间。
3. 不能有已知会影响 Kubernetes 的、相对上一个 Go 版本的回归。
4. 运行时行为必须在默认情况下保持不变，不需要 Kubernetes 用户 / 管理员做任何动作。
5. 像 `k8s.io/client-go` 这样的 Kubernetes 库必须与每个次版本最初使用的 Go 版本保持兼容，这样使用者就不*必须*升级 Go 版本才能拿到库的补丁发布（不过我们也鼓励他们用受支持的 Go 版本构建，而 Go 1.21 计划中的[兼容性改进](https://go.dev/design/56986-godebug)让这件事更容易了）。

所有这些工作的目标，是不引人注意地让 Kubernetes 补丁版本更安全，并让 Kubernetes 次版本在整个支持期内都可安全使用。

非常感谢 Go 团队，尤其是 Russ Cox，感谢他们以惠及所有 Go 用户（而不仅是 Kubernetes）的方式推动这些改进。

---

## 总结

- **根因是两条支持曲线的错位**：Kubernetes 次版本支持 12–14 个月，Go 次版本约 12 个月，每次延长的补丁支持期都会把缺口推大一点。
- **不敢升级不是保守，是具体风险**：http/2 默认开启、SHA-1 证书、`LookPath` 行为，任何一项悄悄变化都会改变生产环境语义，因此历史上补丁分支只能冻在一个 Go 次版本上。
- **解法在 Go 侧，而不是在 Kubernetes 侧**：`GODEBUG` 兼容机制把行为变化变成可开关项并承诺两年窗口，Kubernetes 只是第一个受益者。
- **升级动作有明确门槛**：3 个月社区观察 + 1 个月新次版本实战 + 无已知回归 + 默认行为不变 + 库仍兼容老 Go，五条同时满足才动分支。
- **对用户的可见影响是零**：1.23+ 换到 Go 1.19 不需要改任何配置、不需要改任何行为，这正是这件事值得做的原因。

一句话概括：把「编译器也要跟版本节奏升级」这件原本危险的事，用兼容性承诺变成了例行公事。
