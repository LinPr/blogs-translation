# 用 HolmesGPT 与 CNCF 工具自动诊断 Kubernetes 告警

> 原文标题：Auto-diagnosing Kubernetes alerts with HolmesGPT and CNCF tools
> 原文链接：https://www.cncf.io/blog/2026/04/21/auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/
> 发布日期：2026-04-21
> 原文作者：Grace Park、Ihyeok Song（STCLab SRE 团队）

---

## 核心要点

- 一个两人 SRE 团队用 HolmesGPT（CNCF Sandbox）+ Robusta OSS 搭出自动排查流水线，把每次告警 15–20 分钟的人工首轮排查压到 **2 分钟读完结论**。
- 决定排查质量的关键因素不是模型，而是 **runbook**：同一告警、同一模型，有 runbook 评分 **4.6/5**，没有则 **3.6/5**，无效工具调用从 **16 次降到 2 次**。
- 测试了 7 个模型（自托管 7B/9B/14B + 托管 API），只有一家模型系列同时满足韩语输出、Slack 格式、runbook 检索、跨集群日志关联四项要求。
- 他们为 HolmesGPT 贡献了一个三行的上游修复（PR #1850，已合并），解决 Pod 身份认证问题。
- 成本约 **每次排查 $0.04、每月 $12**；工作负载级去重把每天约 **40 条原始告警压到 12 次独立排查**，其中约 **40%** 能自行收敛。
- 架构稳定点是 200 行 Python playbook：补 HolmesGPT 不做的时序、去重、路由、线程匹配；模型是可替换件，已换过 3 次后端。

## 导读

这篇文章的价值不在于「用 LLM 排查告警」这个方向，而在于它给出了一个两人小团队在生产里跑通之后的具体口径：哪一层交给模型、哪一层必须自己写胶水代码、以及为什么真正的杠杆在 runbook 而不是模型。作者来自 STCLab SRE 团队，他们的环境是多个高流量 EKS 集群加全套 OpenTelemetry 可观测性。文中最有说服力的是一个受控对比实验——同一条 ClickHouse 握手失败告警，四种测法，有 runbook 时 3–4 步收敛，没有时 20 多步还在追三条互斥假设。如果你正在评估 AIOps 落地，这篇的结论会帮你把预算从「换更强模型」挪到「写好排除规则」。

---

*一个两人 SRE 团队在搭建 AI 排查流水线时学到的东西。剧透：runbook 比模型更重要。*

### 为什么我们要做这个

在 STCLab，我们的 SRE 团队支撑着多个 Amazon EKS 集群，跑的是高流量生产负载。可观测性栈是齐全的：OpenTelemetry 把数据送进 Mimir、Loki 和 Tempo。Robusta OSS 会在 Prometheus 告警投递到 Slack 之前，先做一轮富化——附上错误日志、Grafana 链接、以及需要 @ 的团队。

所以数据从来不是问题。问题出在下一步。每来一条告警，都是同一套动作：看 Pod、查 Prometheus、翻 Loki、拉 trace、尝试关联。**每一次都要 15 到 20 分钟。** 我们希望这个首轮排查能自动完成，并出现在同一个 Slack 线程里。

### HolmesGPT：让 LLM 自己决定查什么

下图是整条告警调查流水线：

{{< figure src="/images/posts/cncf/1470-auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/01-alert-pipeline.svg"
    caption="Robusta 先完成富化并把告警投进 Slack，HolmesGPT 才被触发；因此结论不能新开消息，而必须回填到已经存在的线程里——后面那段 200 行 playbook 主要就是在解决这件事。" >}}

我们选了 HolmesGPT（CNCF Sandbox），原因在于它的工作方式：**ReAct 模式**。LLM 读一条告警，选一个工具，读结果，再决定下一步查什么。如果是 Pod 重启，它可能先从退出码入手，然后通过 VPC peering 跨集群拉 Loki 日志，再看 Prometheus 里的 CPU 压力。这条路径没有被写死——它取决于模型实际发现了什么。

这在我们的场景里很关键，因为不是每个 namespace 长得都一样。有些 namespace 有完整的一套：集中式日志、分布式追踪，什么都有。多租户工作负载则往往什么都没有——对这些 namespace 来说，只有 kubectl 和 Prometheus 可用。我们把这些差异写进 markdown 格式的 runbook，每份都带一个元数据头：

1. `## Meta`
2. `scope: namespace=<target> only`
3. `tools: kubectl, prometheus, loki, tempo`
4. `caution: some containers excluded from log collection → use kubectl logs`

Holmes 会在排查早期调用 `fetch_runbook`。元数据会告诉它哪些工具可用、哪些应该跳过。

### 与 Robusta 配合

我们的自定义 playbook 大约 200 行 Python。它补的是 HolmesGPT 不负责的那部分。

Robusta 会在 Holmes 排查完成之前就把告警发到 Slack，所以 playbook 必须事后找到正确的线程，再把结果作为回复贴进去。当 Prometheus 在一次滚动发布期间按 Pod 逐条触发告警时，playbook 会在**工作负载级**做指纹去重，并在 30 分钟内抑制重复项。另外，由于 Robusta 是按 namespace 路由到不同的 Slack 频道，playbook 会复刻这套映射来决定往哪里发。

### Runbook 改变了一切

我们最初把注意力放在模型选型上。而真正决定排查质量的，是 runbook。

没有 runbook，模型只能瞎猜。它可能去查那些根本没有 sidecar 的 namespace 里的 Istio 指标，或者去查询一个根本没有采集日志的 Loki。最后它会陷入循环，烧完步数预算，然后回一句「我需要更多信息」。

解决这个问题的不是更强的模型，而是告诉模型**不要做什么**。一旦我们在 runbook 里加上排除规则（「这里没有 Loki、没有 Tempo、没有 Istio，只用 kubectl 和 PromQL」），无效的工具调用就从每次排查 **16 次降到 2 次**。

我们做了一次受控对比来确认这一点：同一条 ClickHouse 握手告警，用四种方式测试。有 runbook 时，Holmes 在 3 到 4 次工具调用内就匹配上了已知错误模式，并把剩余预算用于验证；没有 runbook 时，它同时追三条完全不同的假设（代理扩容、schema 不匹配、端口配置错误），烧掉 20 多步才得出结论。**同一个模型，同一条告警。** runbook 并没有直接把答案塞给它，它只是把搜索空间收窄到「12 步预算完全够用」的程度。

下图是这个对比：

{{< figure src="/images/posts/cncf/1470-auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/02-with-vs-without-runbook.svg"
    caption="同一条 ClickHouse 握手告警、同一个模型的两次排查。差异全部来自 runbook 里的排除规则，它把模型的搜索空间从「所有已知假设」压缩到「这个 namespace 里真实存在的工具链」。" >}}

我们现在维护 7 份 runbook，按 namespace 和告警类型组织。当一次排查的结论是错的，我们问的第一个问题是「runbook 覆盖到这个情况了吗」，而不是「我们是不是需要一个更好的模型」。

> 💡 **译注**：为什么「告诉模型不要做什么」的收益会大于换模型？因为 ReAct 类 agent 的失败模式主要不是「推理能力不够」，而是**动作空间太大**。模型面对一个没有边界的工具清单，会倾向于穷举式试探；每次试探都消耗 token 和步数，一旦撞上预算上限就被迫输出「信息不足」。排除规则实际上是在压缩动作空间，让同样的推理预算集中在少数有效分支上。这也解释了为什么 7B/9B 模型在小动作空间下能跑得不错——瓶颈在工具选择而不是语言能力。副作用是 runbook 会变成新的维护负担：环境一变（比如新增了 Tempo），必须同步更新排除规则，否则模型会被引导着跳过本该查的数据源。

### 模型选型之路

我们在自托管与托管服务两种形态上共测试了 7 个模型。

先试的是自托管，跑在由 KubeAI（CNCF）管理的 Spot GPU 上。7B 模型生成不出合法的工具调用；9B 模型的 thinking 模式与 ReAct 循环冲突，返回空响应；14B 看起来有戏，但 Spot 抢占不断打断运行，而 Karpenter 拉起节点时冷启动要 5 到 8 分钟。

然后我们试了通过 VPC endpoint 访问托管 API——这样集群数据不会流出自己的基础设施。大多数模型都不行；有几个直接卡在 HolmesGPT 的 prompt caching 标记上。只有一个模型系列通过了我们需要的全部检查项：韩语输出、Slack 格式、runbook 检索、跨集群日志关联。我们还为 Pod 身份认证贡献了一个三行的上游修复（PR #1850，已合并）。

今天跑的是混合架构：staging 用自托管，生产用托管 API。两者之间切换只改一个 YAML 块：

```yaml
modelList:
  primary:
    model: "provider/model-name"  # swap provider and model ID
    api_base: "https://endpoint"  # managed API or self-hosted
    temperature: 0
```

成本算下来大约每次排查 $0.04，每月约 $12。流水线、playbook、runbook 都不变——跟后端是谁无关。

### 真正起作用的是什么

给几个数字。工作负载级去重把每天约 40 条原始告警，压缩到大约 12 次独立排查。工程师读一条线程式总结不到两分钟，而不是花 15 到 20 分钟手工做首轮分诊。大约 40% 的排查能自行收敛：OOMKilled、ImagePullBackOff，以及其他 Holmes 能匹配到 runbook、根因显而易见的已知模式。

如果另一个团队要开始做这件事，我们会这样告诉他们。

**Runbook 优先于模型。** 我们做过一次受控测试：同一个模型，在完全相同的告警上，有 runbook 得 4.6 分（满分 5），没有得 3.6 分。我们写进 runbook 的排除规则，比任何一次换模型都更能推动指标。

**胶水代码是实打实的工作量。** 那 200 行 playbook 处理时序、去重、路由和线程匹配。HolmesGPT 负责推理。两者你都需要。

**为模型迁移做设计。** 我们到现在换了三次后端，一次都没动流水线。playbook 是稳定的核心，模型是你替换的那部分。

下一步：我们在评估 Inspektor Gadget（CNCF），打算把 eBPF 级别的网络指标——TCP 重传、连接时延——通过 Prometheus 喂进同一条流水线。架构不变，Holmes 只是拿到更好的数据可用。

*关于 STCLab：STCLab 构建高性能在线流量管理软件。NetFUNNEL（虚拟等候室）和 BotManager（bot 缓解）服务于 200 个国家、数百万并发用户。*

*有问题？* [grace@stclab.com](mailto:grace@stclab.com) | [stclab.com](http://WWW.STCLAB.COM)

---

## 总结

- **runbook 是这套方案的真正杠杆**：排除规则把 agent 的动作空间收窄，比换模型更能提升结论质量与成本效率。
- **架构边界要划清**：HolmesGPT 负责推理，playbook 负责时序、去重、路由、线程匹配——200 行胶水代码是不可省略的工程量。
- **模型选型受制于非推理因素**：prompt caching 兼容性、多语言输出、托管/自托管的成本与冷启动，往往比跑分更决定能不能用。
- **收益可量化**：40 条原始告警 → 12 次独立排查，2 分钟读结论替代 15–20 分钟人工排查，$12/月。
- **容易踩的坑**：环境变化后忘记同步 runbook 的排除规则，模型会被引导着跳过本该查的数据源，表现为「查不出问题」而不是报错。
