# 体积采样如何让 Grafana Cloud 中的 trace 预算发挥最大价值

> 原文标题：How volumetric sampling makes the most of your trace budget in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud/
> 发布日期：2026-08-13

---


## 核心要点

- Adaptive Traces 用户平均把写入量降低了 75% 到 90%
- 一个流量是另一个 10 倍的服务，不需要拿到 10 倍的被采样 trace
- 在我们的测试中，体积策略的信息密度比概率策略高出约 25%
- 并且记住，如果一条你真正想要的 trace 被 Adaptive Traces 丢掉了，它可以在 24 小时内被取回
- 一个端点的成功请求（status code = 200）可能远多于不成功请求的比例

## 导读

Adaptive Traces 用户平均把写入量降低了 75% 到 90%；一个流量是另一个 10 倍的服务，不需要拿到 10 倍的被采样 trace；在我们的测试中，体积策略的信息密度比概率策略高出约 25%。全文分 4 个小节展开。

---

Tracing 是最丰富的可观测性信号之一，但它也噪声大、易膨胀。

在一个繁忙的系统里，绝大多数 trace 描述的都是一次又一次同样健康、快速、成功的请求，所以多数组织会对 trace 降采样以削减成本。但这个做法有后果：你选择的采样策略决定了你拿到的是整个系统的忠实画面，还是最繁忙端点的一个更小、更模糊的副本。

我们想帮你从 trace 中获得最大价值，而不必做太多妥协。借助 [Adaptive Traces](https://grafana.com/blog/capture-high-value-traces-without-managing-a-pipeline-tail-sampling-with-adaptive-traces?pg=how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud&plcmt=in-text)，你得到的是直接集成在 Grafana Cloud Traces 中的智能采样。而借助 Adaptive Traces 中新的[体积策略（volumetric policy）](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-traces/manage-recommendations/volumetric-policy/?pg=how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud&plcmt=in-text)，你可以进一步优化保留什么，从而既省钱又拿到多样且有代表性的 trace 集合。

## 体积策略

体积策略为你的采样预算动态挑选最好的 trace。它在底层智能地完成这件事，确保所有服务都获得公平的代表性，并消除创建与维护定制采样策略的苦活。你只需指定一个百分比目标，其余都替你做好了。

下面我们谈谈我们是如何得到这套策略的，以及为什么你需要把它纳入你的采样策略。

## 概率采样有什么问题？

概率采样是最简单的随机抽取 trace 子集的方式，因为它用 traceID 来获取随机且均匀的 trace 子集。这是一项非常简单、被广泛采用的技术，可以在 tracing 管线的任何位置运行。但因为它只使用 traceID，它对 trace 里到底装了什么毫不关心。而这种漠不关心就是一个问题，因为它就像在你真正需要手术刀的时候却用了大锤。

在多数系统里，trace 分布非常不均衡：高频服务或端点发出的 span 可能比低频服务或端点多数个数量级。当你对所有 trace 采一个固定百分比时，你把这种不均衡原样保留到了降采样后的数据里。

为了说明这可能会怎么发展，看一个假设场景：

> checkout 服务是你系统里使用最多的服务。它每秒发出大约 950 条 trace；其它所有服务加起来每秒再发 50 条。
>
> 你的目标是把 trace 降采样到大约每秒 100 条。
>
> 我们可以用 10% 的固定概率采样策略。这意味着 checkout 服务能存下每秒 95 条 trace，而其它所有服务只能分到每秒 5 条。
>
> 对全部非 checkout 服务来说只有每秒 5 条 trace，找到罕见 trace 会变得越来越困难。
>
> 我们可以通过手工调优策略来改善。既然 checkout 服务占了多数 trace，而这些多数又是同样的成功请求，我们可以对它更激进地降采样。让我们创建一个针对性的概率采样策略，只对 checkout 服务的 trace 采 6%。这个策略会采到每秒 57 条，把更多预算留给其它低频服务。为了最大化预算利用，其它所有服务可以采 86%。这可以通过创建第二个策略、对全部非 checkout trace 采 80% 来实现。

这个例子明显经过简化，但这类不均衡会沿多个维度出现：

- 一个端点的成功请求（status code = 200）可能远多于不成功请求的比例。
- 你的服务在某个区域可能更受欢迎，把更新、更小的区域的 trace 淹没掉。
- 一个大客户产生的流量可能超过其它所有客户之和。

多数系统都有少数主导性的 trace 和一条由罕见、低频 trace 构成的长尾——但这并不意味着那些不那么常见的 trace 没有价值。

一旦你识别出不均衡，就可以通过创建更有针对性的策略来纠正它：对高流量 trace 采更低百分比，保留更多低流量 trace。问题在于要不断识别这些不均衡并加以应对。随着流量模式变化、新服务加入、旧服务下线，这会变成一件乏味的工作。

动态采样可以替你做这件事，自动且持续地调整。

## 什么是动态采样？

动态采样利用 trace 自身的属性来给 trace 分类，并以不同的采样率采样它们。`POST /checkout` 与 `Run inventory lookup` 成为各自独立、拥有自己频次与预算的群体。动态采样持续计算各自的采样率，以优化期望的整体目标量。这跟手工调优策略是同一个过程，只不过完全自动化了。

看另一个假设场景，了解这可能会怎么运作：

> 有两个流量模式非常不同的服务：`item` 服务被浏览网站的用户以高频率调用。`checkout` 服务被调用的频率较低。
>
> 既然 `item` 服务产生这么多 trace，我们可以相当激进地对它降采样而不影响可发现性。即使只采 10% 的 trace，我们仍有良好的信号可用。另一方面 `checkout` 服务被调用得更少，因此它占用的预算不多。也许我们甚至不需要对它降采样？

动态采样是比概率采样更进一步的做法：它分配采样预算，使高流量流量不会把其它一切挤出去。

一个流量是另一个 10 倍的服务，不需要拿到 10 倍的被采样 trace。我们可以更多地降采样它，让更安静的服务仍出现在采样数据中。结果是一个每个服务都有声音的采样数据集。你仍然能得到大量最繁忙路径的 trace，但不是以抹掉其余部分为代价。

我们一直在努力让高级采样在 Adaptive Traces 中更易获得，体积策略是这一使命的下一步。

# 用 volumetric 自动化动态采样

体积策略开箱即用地管理动态采样，是概率策略的直接替代（drop-in replacement）。如果你已经配置了 Adaptive Traces，一键即可升级。而如果你是 Adaptive Traces 的新用户，引导流程会从一开始就为你配好一个体积策略！

体积策略是一个完整的端到端托管体验：它会自动挑选用于给 trace 分类的属性，然后按这些类别平衡流量。而且这是一个持续的过程，不断根据流量变化调整。

- **挑选属性。** 体积分析在任何降采样之前分析 trace，并追踪每个属性的基数。基数极高的属性不适合动态采样，因为它们会造出太多小桶。基数太小的属性则无法让动态采样对 trace 做切分组合。该过程会选出一组属性，让它们合起来具有合理的基数。

常见的被选属性好例子有 `service.name`、`status.code` 与 `k8s.cluster.name`。

- **平衡流量。** 为了平衡流量，体积策略用选中的属性把 trace 分类进不同的桶。一个桶可能是 `service.name=checkout-service, status.code=200, k8s.cluster.name=prod`。

  每个桶有一个频次计数器和一个采样率。每个间隔，策略都会用新观察到的频次更新桶，并计算新的采样率。这让采样策略能够持续适应流量的变化。

最终结果是一个完全托管的策略，能够优化被采样的数据。

### 体积策略真的改善了我采样的内容吗？

为了验证这种做法如何改善 trace 覆盖率，我们比较了概率策略与体积策略的信息密度（你为每字节存储保留了多少独特信息）。我们用 [Shannon 熵](https://en.wikipedia.org/wiki/Entropy_(information_theory))——信息量的标准度量——来比较体积策略采样的 span 与相同采样百分比的概率策略。

在我们的测试中，体积策略的信息密度比概率策略高出约 **25%**。这意味着在完全相同的数据存储量下多出四分之一的信息。实际来说：同样的成本，你得到更多样、更有代表性的 trace 集合。

## Adaptive Traces 的采样工具箱

体积策略不是孤立工作的。它是 Adaptive Traces 中多个策略之一，它们组合起来保留正确的 trace：

- **Volumetric sampling** 在你选定的预算下，为你提供跨 trace 类型的、均匀且属性感知的覆盖。
- **[异常检测](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-traces/manage-recommendations/investigate-anomalies/?pg=how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud&plcmt=in-text)** 使用机器学习检测系统中的不规则情况。以更高的比例采样离群点，让你更容易分析系统中的异常。
- **[多样性采样](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-traces/manage-recommendations/diversity-policy/?pg=how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud&plcmt=in-text)** 保证你至少保留每一种不同 trace 类型的一个实例。因为它的过程比 volumetric 更轻量，所以能覆盖更广、处理更高基数。
- 针对延迟、状态等的**标准策略**让你精确指定哪些 trace 必须被采样或丢弃。例如，如果用于审计的 trace 应当始终保留，策略可以指定这一要求。

这些策略合起来保留了最受关注的 trace。**Adaptive Traces 用户平均把写入量降低了 75% 到 90%。** 并且记住，如果一条你真正想要的 trace 被 Adaptive Traces 丢掉了，[它可以在 24 小时内被取回](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-traces/query-dropped-traces/?pg=how-volumetric-sampling-makes-the-most-of-your-trace-budget-in-grafana-cloud&plcmt=in-text)。

今天就可以轻松开始：

- *如果你是 Adaptive Traces 的新用户*，我们的引导体验会给你一组起始策略——现在其中包含一个体积策略！
- *如果你已经在用 Adaptive Traces*，你会看到一条建议，一键把你的概率策略转换成体积策略。

无论哪种情况：改善你的 trace 采样来优化成本、捕获最有价值的 trace、减少苦活，都非常容易，从而获得最优的分布式追踪体验。

下图示意概率采样与体积采样的预算分配差异：

```
   系统真实流量（每秒）
   checkout 950 ─────────────────────────────────────────────
   其它服务  50 ───

   概率采样 10%（平铺百分比）
   ┌──────────────────────────────────────────────────────┐
   │ checkout  95/s  ████████████████████████████████████ │
   │ 其它服务   5/s  ██                                   │
   │ → 长尾几乎被抹掉，罕见 trace 找不到                  │
   └──────────────────────────────────────────────────────┘

   体积采样（按属性分桶 + 各桶独立采样率，持续调整）
   ┌──────────────────────────────────────────────────────┐
   │ 桶1  service.name=item,     status=200  → 低采样率   │
   │ 桶2  service.name=checkout, status=200  → 中采样率   │
   │ 桶3  service.name=checkout, status=500  → 高采样率   │
   │ 桶4  service.name=item, k8s.cluster=prod→ 低采样率   │
   │ ...                                                   │
   │ 每桶：频次计数器 + 采样率，每间隔重算                │
   │ → 每个服务都有声音，预算内覆盖更均衡                 │
   └──────────────────────────────────────────────────────┘
              │
              ▼
   信息密度（Shannon 熵）对比：体积策略 ≈ +25%
   同等存储量下多 1/4 信息

   Adaptive Traces 工具箱（组合生效）
   ┌────────────────────┬─────────────────────────────────┐
   │ Volumetric         │ 属性感知的均匀覆盖              │
   │ 异常检测（ML）     │ 离群点高比例采样 → 便于分析异常 │
   │ Diversity          │ 每类 trace 至少保留 1 条         │
   │ 标准策略           │ 精确指定必须采/必须丢（如审计） │
   └────────────────────┴─────────────────────────────────┘
   综合效果：写入量平均降 75%–90%；误丢的 trace 24h 内可取回
```

> 💡 **译注**：这篇文章讲的是一个很实在的取舍问题：**固定百分比采样天然偏向高频路径**。文中 checkout 那个算例把问题讲得很清楚——950 : 50 的流量比，采 10% 之后是 95 : 5，比例完全没变，但长尾只剩每秒 5 条，稀有 trace 基本找不到了。手工优化（checkout 采 6%、其它采 86%）虽然有效，但文章点出了它不可持续的真正原因：**流量模式会变、服务会上线下线，你调好的策略很快就过期**。所以体积策略要解决的不是"算得更准"，而是"持续自动地重算"。几个技术点值得记住：① **属性选择的两个失败模式**——基数太高（如 `user_id`、`trace_id`）会切出无数小桶，每桶样本太少无法计算采样率；基数太低（如 `status.code=200` 单一值）则无法切分，等于没分。所以要选"合起来具有合理基数"的一组属性，文中给的 `service.name` + `status.code` + `k8s.cluster.name` 是很好的范例：维度跨了服务、结果、部署环境三层。② **信息密度用 Shannon 熵来衡量**，+25% 这个数字的意思是"同样的存储字节里包含更多独特信息"，而不是"更准"——它衡量的是**多样性**。③ 工具箱的四件套是有分工的：Volumetric 管**均衡覆盖**、异常检测管**离群点**（这类 trace 量小但价值极高）、Diversity 管**兜底**（每类至少留一条，防止某类被完全饿死）、标准策略管**硬约束**（审计类必须留，这类合规需求不能交给概率）。④ 最后那个 24 小时可取回的设计很关键——它把"采样可能丢错"从不可逆变成可逆，大大降低了调整策略时的心理负担。

---

## 总结

**关键结论**

- Adaptive Traces 用户平均把写入量降低了 75% 到 90%
- 一个流量是另一个 10 倍的服务，不需要拿到 10 倍的被采样 trace
- 在我们的测试中，体积策略的信息密度比概率策略高出约 25%

**行文脉络**

- 体积策略
- 概率采样有什么问题？
- 什么是动态采样？
- Adaptive Traces 的采样工具箱

*（本段由正文结构与核心要点自动整理。）*
