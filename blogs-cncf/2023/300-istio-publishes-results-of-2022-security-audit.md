# Istio 公布 2022 年安全审计结果

> 原文标题：Istio publishes results of 2022 security audit
> 原文链接：https://www.cncf.io/blog/2023/01/30/istio-publishes-results-of-2022-security-audit/
> 发布日期：2023-01-30
> 原文作者：Craig Box

---

## 核心要点

- 这是 Istio 的第二次外部安全审计，由 CNCF 出资、OSTIF 组织、ADA Logics 执行；结论是「Istio 是一个维护良好、安全方法体系健全且可持续的项目」，未发现 Critical 级问题。
- 审计共报告 11 个安全问题：2 个 High、4 个 Medium、4 个 Low、1 个 informational，全部已修复；2020 年首次审计的 18 个问题经复核也全部修复。
- 本次审计最大的收获不是 Istio 自身的漏洞，而是从 Go 的 `golang.org/x/net/http2/h2c` 库中挖出了 **CVE-2022-41721**（h2c 请求走私），这是整次审计发现的唯一漏洞。
- 问题最集中的一类是「通过网络拉取文件」：Istio Operator 安装 Helm chart、WebAssembly 模块下载器都存在磁盘耗尽、文件句柄泄漏、内存耗尽等风险（#1–#5）。
- Istio 已接入 OSS-Fuzz，63 个 fuzzer 持续运行；本次新增 6 个 fuzzer，到审计结束时新测试累计执行超过 **30 亿**次。
- Istio 目前不生成 provenance 制品，因此不满足任何 SLSA 等级要求；达到 SLSA Level 1 的工作正在进行中。

## 导读

安全审计报告最容易写成「我们很安全」的公关稿，但这份报告的价值在于它把「怎么证明自己安全」的完整方法论摊开了：审计范围如何界定、威胁模型如何建立、fuzzing 覆盖率如何评估、供应链完整性还差什么。更难得的是，报告里最严重的那个漏洞最终落在了 Go 语言而非 Istio 本身——修复一个 bug 时发现修复方案引入了一个更大的 bug，这个过程本身就值得一读。读完你会对「一个成熟云原生项目的安全水位长什么样」有一个可比较的基准。

---

Istio 是平台工程师用来在生产 Kubernetes 环境里执行安全策略的项目。我们对代码安全投入了大量精力，并维护了一套健全的[漏洞处理流程](https://istio.io/latest/docs/releases/security-vulnerabilities/)。为了验证这些工作，我们会定期邀请外部对项目进行评审，现在我们很高兴公布第二次安全审计的结果。

审计方的评估是：**「Istio 是一个维护良好的项目，拥有强大且可持续的安全方法体系」**。审计未发现 Critical 级问题；报告中最亮眼的部分，是发现了一个 Go 编程语言中的漏洞。

我们感谢 [Cloud Native Computing Foundation](https://cncf.io) 为这项工作出资——这是我们在[加入 CNCF](https://www.cncf.io/blog/2022/09/28/istio-sails-into-the-cloud-native-computing-foundation/) 之后获得的一项权益。审计由 [OSTIF](https://ostif.org) 组织，[ADA Logics 执行](https://adalogics.com/blog/istio-security-audit)。

## 范围与总体发现

[Istio 在 2020 年接受了第一次安全评估](https://istio.io/latest/blog/2021/ncc-security-assessment/)，其数据面 [Envoy proxy](https://envoyproxy.io/) 也已在 [2018 年和 2021 年独立接受过评估](https://github.com/envoyproxy/envoy#security-audit)。因此，Istio Product Security Working Group 与 ADA Logics 共同确定了以下范围：

- 产出一份正式的威胁模型，用于指导本次及未来的安全审计
- 对代码进行人工安全审计
- 复核 2020 年审计中所发现问题的修复
- 评审并改进 Istio 的 fuzzing 测试套件
- 对 Istio 进行 SLSA 评审

这一次同样没有在评审中发现 Critical 级问题。评估共发现 11 个安全问题：2 个 High、4 个 Medium、4 个 Low，以及 1 个 informational。所有被报告的问题均已修复。

*「Istio 是一个非常易于维护且安全的项目，代码库健全、安全实践成熟，并且有一支响应迅速的产品安全团队。」—— ADA Logics*

除了上述观察之外，审计方还指出 Istio 在处理安全问题上遵循了较高水平的行业标准。他们特别强调：

- Istio Product Security Working Group 对安全披露响应迅速
- 项目安全文档全面、撰写良好且保持最新
- 安全漏洞披露遵循行业标准，安全公告清晰详尽
- 安全修复包含回归测试

## 修复与经验教训

### Go 中的请求走私漏洞

审计方发现了一种情况：Istio 可能接受使用 HTTP/2 Over Cleartext（h2c）的流量——这是一种先建立不加密的 HTTP/1.1 连接、再升级到 HTTP/2 的方式。用于 h2c 连接的 [Go 库](https://pkg.go.dev/golang.org/x/net/http2/h2c)会把整个请求读入内存，并注明如果希望避免这一点，应该把请求包裹在 MaxBytesHandler 中。

在修复这个 bug 时，Istio TOC 成员 John Howard 注意到官方推荐的修复方式会引入一个[请求走私（request smuggling）漏洞](https://portswigger.net/web-security/request-smuggling)。于是 Go 团队发布了 [CVE-2022-41721](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2022-41721)——这是本次审计发现的唯一一个漏洞！

此后 Istio 已改为在所有环节禁用 h2c upgrade 支持。

下图是这个链条的演化路径——每一环单独看都是合理的设计，串起来才成为漏洞：

{{< figure src="/images/posts/cncf/300-istio-publishes-results-of-2022-security-audit/01-h2c-smuggling.svg"
    caption="h2c 升级链：Go 库把整个请求读入内存，官方建议用 MaxBytesHandler 限流，而限流改动使前后端对「请求在哪里结束」的判断不一致，从而产生走私空间。" >}}

> 💡 **译注**：h2c 是「明文 HTTP/2」，没有 TLS 的 ALPN 协商，客户端只能靠 HTTP/1.1 的 `Upgrade: h2c` 头来请求升级。升级握手时，同一个 TCP 连接上既有按 HTTP/1.1 解析的字节，又有按 HTTP/2 帧解析的字节，中间的代理必须和前后的组件对「从哪里开始算 HTTP/2」达成一致。只要有一方算错边界，攻击者就能把一段请求「藏」在另一段请求里偷运过去——这就是请求走私。真正值得记住的是它的发现路径：**给 h2c 加内存上限的那个补丁，反而打开了走私通道**。安全修复本身也会引入新缺陷，所以每次修复都要重新评估威胁模型，而不是只验证「原来的洞堵上了」。

### 文件拉取相关改进

本次发现的最常见一类问题，与 Istio 通过网络拉取文件有关（例如 Istio Operator 安装 Helm chart，或 WebAssembly 模块下载器）：

- 一个精心构造的 Helm chart 可以耗尽磁盘空间（#1），或覆盖 Operator pod 中的其他文件（#2）
- 发生错误时文件句柄没有被关闭，可能被耗尽（#3）
- 精心构造的文件可以耗尽内存（#4 与 #5）

要走到这些代码路径，攻击者需要具备足够的权限，能够为 Helm chart 或 WebAssembly 模块指定一个 URL。而一旦拥有这种权限，他们根本不需要漏洞利用：他们本来就可以让任意 chart 被安装到集群中，或让任意 WebAssembly 模块被加载进代理服务器的内存。

审计方与维护者都指出，Operator 并不被推荐作为安装方式，因为它需要在集群中运行一个高权限控制器。

### 其他问题

其余被发现的 issue 是：

- 在一些测试代码中，或控制面组件通过 localhost 连接另一个组件时，未强制最低 TLS 设置（#6）
- 失败的操作可能不返回错误码（#7）
- 使用了已废弃的库（#8）
- 用于复制文件的某个库中存在 [TOC/TOU](https://en.wikipedia.org/wiki/Time-of-check_to_time-of-use) 竞态条件（#9）
- 在 Debug 模式下运行时，用户可能耗尽 Security Token Service 的内存（#11）

详情请参阅完整报告。

## 复核 2020 年报告

Istio 首次安全评估中报告的 18 个问题，经复核全部已修复。

## Fuzzing

[OSS-Fuzz 项目](https://google.github.io/oss-fuzz/)帮助开源项目免费进行 [fuzz 测试](https://en.wikipedia.org/wiki/Fuzzing)。Istio 已接入 OSS-Fuzz，有 63 个 fuzzer 持续运行：这套支持是 [ADA Logics 与 Istio 团队在 2021 年末构建的](https://adalogics.com/blog/fuzzing-istio-cve-CVE-2022-23635)。

*「[我们]在开始 fuzzing 评估时，先对 Istio 中安全关键的部位做了优先级排序。我们发现其中许多部位有着令人印象深刻的测试覆盖率，几乎没有改进空间。」—— ADA Logics*

评估指出，「Istio 在很大程度上受益于一套在 OSS-Fuzz 上持续运行的、规模可观的 fuzz 测试套件」，并识别出安全关键代码中的少数 API 仍有进一步提升 fuzzing 覆盖的空间。这项工作最终贡献了 6 个新 fuzzer；到审计结束时，新测试的累计运行次数已超过 **30 亿**次。

## SLSA

[Supply chain Levels for Software Artifacts](https://slsa.dev/)（SLSA）是一份标准与控制措施清单，用于防止篡改、提升完整性，并保护软件包与基础设施。它被组织成一系列等级，逐级提供更强的完整性保证。

Istio 目前不生成 provenance 制品，因此不满足任何 SLSA 等级的要求。[达到 SLSA Level 1 的工作正在进行中](https://github.com/istio/istio/issues/42517)。如果你想参与，请加入 [Istio Slack](https://slack.istio.io/)，并联系我们的 [Test and Release 工作组](https://istio.slack.com/archives/C6FCV6WN4)。

## 参与进来

如果你想参与 Istio 的产品安全工作，或成为一名维护者，我们非常欢迎！[参加我们的公开会议](https://github.com/istio/community/blob/master/WORKING-GROUPS.md)，提出问题，或了解我们为保障 Istio 安全正在做些什么。

关于 Istio 安全审计的其他博客：

- [ADA Logics](https://adalogics.com/blog/istio-security-audit)
- [OSTIF](https://ostif.org/the-audit-of-istio-is-complete)

## 总结

- **审计的结论是「没有 Critical，但有问题」**：11 个问题里 2 个 High，且全部已修复；真正的价值在于威胁模型、fuzzing 与 SLSA 三条长期能力的补齐，而不是一张「通过」证书。
- **最严重的发现不在 Istio 里，而在 Go 里**：CVE-2022-41721 是「为 h2c 加内存上限」的补丁引入的请求走私问题。这提醒所有做安全修复的人，补丁本身也要过一遍威胁模型。
- **拉取外部文件是高危面**：Helm chart、WebAssembly 模块这类「按 URL 拿东西」的路径，天然带着磁盘、句柄、内存三类资源耗尽风险，需要默认上限与及时关闭句柄。
- **Operator 的定位要拎清**：它的权限模型决定了它能做的破坏比它暴露的漏洞更值得关注，官方本来就不推荐用它安装。
- **fuzzing 是可持续收益**：63 个 fuzzer 持续跑、新增 6 个、30 亿次执行，这类投入不会出现在「发现 N 个漏洞」的标题里，但它决定了下一次审计能挖多深。
- **SLSA 是当前最明确的缺口**：没有 provenance 就等于没有供应链完整性证明，Level 1 是 Istio 眼下最实际的目标。
