# 我们如何用 spread-minimizing token 改进 Grafana Mimir 的 ingester 负载均衡

> 原文标题：How we improved ingester load balancing in Grafana Mimir with spread-minimizing tokens
> 原文链接：https://grafana.com/blog/how-we-improved-ingester-load-balancing-in-grafana-mimir-with-spread-minimizing-tokens/
> 发布日期：2024-03-08

---


## 核心要点

- 不幸的是，我们注意到 Mimir ingester 此前使用的一致性哈希算法会导致时序数据在 ingester 之间分布不均，负载分布差异最高达到 25%
- Grafana Mimir 是我们开源、可水平扩展、多租户的时序数据库，它让我们能够摄取超过 10 亿活跃 series
- 在目前默认每 ingester 512 个 token 的设置下，该策略在我们的生产集群中造成高达 15%-25% 的 spread
- 按这个逻辑，在应用新策略的集群中，我们成功把 ingester 副本数减少了 5%-10%
- 实现位于 dskit 中 —— 这是我们用于构建分布式系统的开源 Golang 库，以 Apache 2.0 许可发布

## 导读

[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 是我们开源、可水平扩展、多租户的时序数据库，它让我们能够摄取超过 10 亿活跃 series。Mimir 的 ingester 使用一致性哈希（consistent hashing）—— 一种用于数据复制的分布式哈希技术。这项技术保证了当系统中增加或移除某些 ingester 时，时序数据在可用 ingester 之间的迁移数量是最小的。（全文分 4 个小节展开。）

---

不幸的是，我们注意到 Mimir ingester 此前使用的一致性哈希算法会导致时序数据在 ingester 之间分布不均，负载分布差异最高达到 25%。结果是某些 ingester 被压垮，而另一些则利用不足。为解决这个问题，我们想出了一个新算法，称为 *spread-minimizing token generation strategy*（最小化离散度的 token 生成策略），它让我们一边享受一致性哈希的好处，一边获得几乎完美的负载分布。

均匀的负载均衡能优化网络性能并降低延迟，因为请求被平均分配到各个 ingester。这带来更好的计算资源利用率，进而带来更一致的性能。本文介绍我们的新算法，并展示它如何把 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)（由 Mimir 驱动）某些生产集群中的 ingester 负载均衡改进到如今几乎完美的程度。

## 背景：问题与解法

Mimir 的 ingester 注册在一个[哈希环（hash ring）](https://grafana.com/docs/mimir/latest/references/architecture/hash-ring/?pg=blog&plcmt=body-txt)中，这是一个用于分片与复制的分布式[一致性哈希方案](https://en.wikipedia.org/wiki/Consistent_hashing)。每个 ingester 被分配一定数量的环 token，这些 token 决定该 ingester 拥有环上的哪一部分。Mimir 用哈希环来决定一条时序数据被写到哪个 ingester，或者一条内存中的时序数据从哪个 ingester 读取。理想情况下，内存中的时序数据应当均匀分布在 ingester 之间。

均匀负载有多个好处：

- 它防止单个 ingester 因请求过多而被压垮，同时其他 ingester 却闲置。
- 它带来更高效的资源利用。
- 它带来更多可预测性，因为有机会收紧告警的容忍度。
- 它带来一些成本节省，因为 CPU 与内存资源按平均值申请，而不是按最差 pod 的资源利用率申请。

不幸的是，Grafana Cloud Metrics 生产集群中的 ingester 过去一直受内存时序数据分布不均之苦。这个问题在**有**和**没有**[shuffle sharding](https://grafana.com/docs/mimir/latest/configure/configure-shuffle-sharding/?pg=blog&plcmt=body-txt)的集群中同时存在。由于前者配置更复杂、导致负载分布不均的可能原因也更多，我们先从前一类入手。

经过更深入的分析，我们注意到「ingester 拥有的哈希环份额」与「该 ingester 中存储的内存时序数量」之间有很强的相关性。因此，我们通过选择环 token 的方式 —— 让所有 ingester 拥有大致相等的哈希环份额 —— 成功修复了没有 shuffle sharding 的集群中的 ingester 负载均衡。如前所述，我们的技术称为 *spread-minimizing token generation strategy*，它带来几乎完美的负载均衡。我们已把这一方案应用到所有没有 shuffle sharding 的 Grafana Cloud Metrics 生产集群。

下图展示了一个生产集群迁移到 spread-minimizing token 之前（左）与之后（右）每个 pod 的内存 series 数量。你会注意到迁移后最小值与最大值之间的差异急剧缩小，说明负载均衡改善了。

%3Aquality(90)%2F&w=3840&q=75)

## 基础概念：ingester、哈希环 token 与 spread

哈希环 *token* 是 32 位无符号整数，取值范围从 0（含）到 $2^{32}$（不含）。每个 ingester 拥有相同数量的 token，即 tokensPerIngester，且同一时刻没有任何 token 被一个以上的 ingester 拥有。

token T 的覆盖范围 coverage(T)，指环上「T 的前一个 token（不含）」到「token T 本身（含）」之间的那部分环。某个 ingester I 的 *token ownership*，即 tokenOwnership(T)，是 I 拥有的所有 token 的 coverage 之和，它表示 I 拥有的环份额。

当 ingester 各自拥有相等的环份额时，它们处于*最优 token ownership*。为了衡量一个 ingester 的负载均衡程度，我们使用 spread 这个概念：拥有最少内存时序的 ingester 与拥有最多的 ingester 之间的差。类似地，我们定义 *token ownership spread* 为 token ownership 最小的 ingester 与最大的 ingester 之间的差。spread 的计算方式为：

$$1 - \frac{\min(\text{tokenOwnership})}{\max(\text{tokenOwnership})}$$

### 示例环

为了说明这些概念，我们看一个贯穿本文的示例。在示例中，每个 ingester 恰好拥有 $[0, 1023]$ 范围内的四个 token。假设 ingester I0 与 I1 注册在同一个环中，token 如下（见图）：

- I0（绿色）拥有 token 100、300、700 与 850
- I1（蓝色）拥有 token 200、450、650 与 900

%3Aquality(90)%2F&w=3840&q=75)

该图展示了由实例 I0 与 I1 拥有的八个 token 在环上的位置，以及一张报告 token coverage 的表。例如，token 450 覆盖 token 300（不含）与 450（含）之间的部分，即 150 个 token。类似地，token 100 覆盖 token 900（不含）与 100（含）之间的部分，即 123 个 token（901 到 1023 之间）加上 101 个 token（0 到 100 之间），合计 224 个 token。

为了计算 ingester I0 的 token ownership，我们把 I0 的 token（100、300、700 与 850）的 coverage 相加：

$$224 + 100 + 50 + 150 = 524$$

类似地，ingester I1（拥有 token 200、450、650 与 900）的 token ownership 为：

$$100 + 150 + 200 + 50 = 500$$

由于这个环只包含两个 ingester，最优 token ownership 应为 $1024 / 2 = 512$。token ownership spread 为：

$$1 - \frac{\min(500, 524)}{\max(500, 524)} = 1 - \frac{500}{524} \approx 0.046 = 4.6\%$$

## Spread-minimizing token 生成策略

当一个新 ingester 加入环时，会为它分配 tokensPerIngester 个 token。这些 token 是全新的，即当前没有任何其他已注册在环中的 ingester 拥有它们。默认情况下，Mimir 通过随机 token 生成策略产生新 token —— 就是简单地随机挑选 tokensPerIngester 个 token。

在目前默认每 ingester 512 个 token 的设置下，该策略在我们的生产集群中造成高达 15%-25% 的 spread。虽然我们的经验表明，提高 tokensPerIngester 的值能略微降低 spread，但对此没有数学证明。而且由于 token 是随机的，两个 tokensPerIngester 值相同、ingester 数量也相同的哈希环，可能有不同的 token ownership spread。

我们的目标是定义一个具备以下性质的新策略：

- 从一个 token ownership spread 较低的环出发，增加或移除 ingester 后仍能保持低 spread。
- 它保持*一致性性质*：在环中增加或移除一个 ingester，最多只导致 $1/N$ 的内存时序被重新映射，其中 N 是环中 ingester 的数量。
- tokensPerIngester 值相同、ingester 数量相同的不同哈希环，具有相等的 token ownership spread 以及相近的 spread。

本节介绍的这个策略满足上述全部性质。与对 spread 不做任何保证的随机 token 生成策略不同，新策略能确保低 spread。

### 策略描述

现在我们看看 spread-minimizing token 生成策略背后的主要思路：为新 ingester 挑选新 token，使它的 token ownership 达到最优。在介绍算法之前，我们想先指出它的一个主要限制：*为了保证一致性性质，我们假设最后加入环的 ingester 也是第一个从环中移除的 ingester*。这类似于 [Pod 有序终止（ordered Pod termination）](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#ordered-pod-termination)，也就是 Kubernetes 缩容 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 时采用的方式。由于我们集群中的 ingester 以 StatefulSet 运行，该策略完全适用。

假设我们正在把第 N 个 ingester 加入环。由于 token 总数是 $2^{32}$，这个 ingester 的最优 ownership 为 optimalTokenOwnership $= 2^{32}/N$。我们的策略执行 tokensPerIngester 步，每一步挑选一个 coverage 约为以下值的新 token：

$$\text{optimalCoverage} = \frac{\text{optimalTokenOwnership}}{\text{tokensPerIngester}}$$

具体实现方式如下：

1. 我们在环中选择 token ownership 最高的 ingester，记为 I。
2. 在 I 的 token 中，我们选择 coverage 最高的 token，记为 T。
3. 我们在环上「T 的前一个 token」之后距离 optimalCoverage 处放置一个新 token。这样 T 的 coverage 与 I 的 token ownership 都减少了 optimalCoverage，而新 ingester 的 token ownership 增加了相同的值。

经过全部 tokensPerIngester 步之后，新实例的 token ownership 已接近最优。与最优值之间可能存在偏差，因为 optimalCoverage 的计算同时依赖 tokensPerIngester 与环中 ingester 数量，而这两个数不一定是 $2^{32}$ 的约数。另一方面，其他所有 ingester 的 token ownership 都减少了 optimalCoverage 的整数倍。

我们再回到[示例环](###example-ring)，假设要新增一个 ingester I2，并给它四个新 token。因为共有三个 ingester、每 ingester 四个 token，optimalCoverage 为 $1024/(3 \times 4) \approx 85$。我们应用算法的第一步，其余步骤由下图的动画演示。

1. token ownership 最高的 ingester 是 I0（524）。
2. I0 中 coverage 最高的 token（224）是 token 100，它的前一个 token 是 900。
3. 因此第一个新 token 是 $900 + 85 = 985$。token 100 的 coverage 降到 $224 - 85 = 135$，而实例 I0 与 I2 的 token ownership 分别降到 $524 - 85 = 439$ 与升到 85。

正如下方动画所示，最后一步之后分配给实例 I2 的 token 是 385、535、785 与 985，而实例 I0、I1、I2 的 token ownership 分别是 354、330 与 340。因此 token ownership spread 为：

$$1 - \frac{\min(354, 330, 340)}{\max(354, 330, 340)} = 1 - \frac{330}{354} \approx 0.0678 = 6.78\%$$

### 实现细节

上一节解释了 Mimir spread-minimizing token 生成策略的主要思路，但省略了一些更复杂的实现细节。下面强调完整实现中的几个重要特征。

- 该策略*要求*启用 zone-awareness：虽然我们演示的是策略的简化版本，但必须说明它要求启用 [zone-awareness](https://grafana.com/docs/mimir/latest/configure/configure-zone-aware-replication/?pg=blog&plcmt=body-txt)，而所有已应用该策略的生产集群实际都满足这一要求。
- tokensPerIngester 固定为 512，与 Mimir 随机 token 生成策略使用的每 ingester token 数一致。
- 分配给第一个 ingester 的新 token 为：$n \times \frac{2^{32}}{\text{tokensPerIngester}} + \text{zoneID}$，其中 n 的范围是从 0（含）到 tokensPerIngester（不含），zoneID 是复制区的数字 ID。
- [实现](https://github.com/grafana/dskit/blob/01409e6c9d6a722cec927f28f5b7d2f025516280/ring/spread_minimizing_token_generator.go)位于 [dskit](https://github.com/grafana/dskit) 中 —— 这是我们用于构建分布式系统的开源 Golang 库，以 Apache 2.0 许可发布。

### 如何为自建集群启用 spread-minimizing token

如前所述，如果你使用 Grafana Cloud Metrics，无需做任何改动。但如果你使用自建版本的 Mimir，你的 Mimir ingester 也可以配置为使用 spread-minimizing token 生成策略。请按[这份指南](https://grafana.com/docs/mimir/next/configure/configure-spread-minimizing-tokens/?pg=blog&plcmt=body-txt)了解更多。

## 负载均衡的大幅改善，以及下一步

spread-minimizing token 生成策略已应用到所有没有 shuffle sharding 的 Grafana Cloud Metrics 生产集群。这大幅改善了负载均衡：***此前随机 token 生成策略下观察到的 15%-25% spread，降到了 0.5%-1%***，这是很了不起的成果。

更均衡的时序分布带来更好的资源利用，也带来一些成本节省。也就是说，低 spread 意味着每 ingester 内存 series 的最小值与最大值之间差异小。换句话说，spread 越低，最大值越低、最小值越高。同样，每 ingester 内存 series 的最大值越低，处理这些数据所需的 ingester 就越少。按这个逻辑，在应用新策略的集群中，我们成功把 ingester 副本数减少了 5%-10%。

鉴于这些结果，我们已把 spread-minimizing token 生成策略设为所有没有 shuffle sharding 的 Grafana Cloud Metrics 生产集群中 ingester 的默认策略。如果你使用 Grafana Mimir OSS 或 Grafana Enterprise Metrics，我们强烈建议在没有 shuffle sharding 的集群中照做。

到目前为止，我们还没有把 spread-minimizing token 生成策略应用到启用了 shuffle sharding 的集群，所以对这些集群中负载均衡的潜在影响还没有证据。这些集群的问题在于，除了随机 token 生成策略带来的高 token ownership spread 之外，它们还面临另一个问题：[创建 ingester 分片的算法](https://github.com/grafana/dskit/blob/01409e6c9d6a722cec927f28f5b7d2f025516280/ring/ring.go#L653)。简单来说，该算法按以下方式挑选构成所需规模分片 S 的每个 ingester：

- 它生成一个随机数 R
- 它找到第一个大于 R 的 token，该 token 由不属于 S 的 ingester I 拥有
- 它把 I 加入 S

此外，分片规模会随时间增长，这给 token 与时序分布引入了额外的随机性。因此我们坚信，如果只是为环中的 ingester 设计一个好的 token 分配策略，而不改进创建这些 ingester 分片的策略，并不会带来真正的收益，因为整个流程仍然是随机的。这毫无疑问是我们未来想进一步研究的话题之一。

此外，研究使用 spread-minimizing token 是否会给其他使用哈希环的组件（Mimir 或其他）带来好处，也会很有意思。

下图概括了问题、机制与结果之间的关系：

```
 问题：随机 token → 各 ingester 拥有的环份额不均
 ┌──────────────────────────────────────────────────┐
 │                  hash ring (2^32)                │
 │  I0 ████████████        ██████      ████         │
 │  I1     ██████    ██████████    ████████████     │
 │        ↑ 份额大的 ingester 内存 series 多，先被压垮  │
 └──────────────────────────────────────────────────┘
            spread（15%–25%）→ 副本按最差 pod 申请 → 浪费钱

 解法：每加一个 token，就从「当前最胖的 ingester」身上
       割走 optimalCoverage 那么大一块环份额
 ┌──────────────────────────────────────────────────┐
 │ 1. 找 tokenOwnership 最高的 ingester I            │
 │ 2. 找 I 中 coverage 最大的 token T                │
 │ 3. 在 T 的前一个 token 之后 optimalCoverage 处     │
 │    放一个新 token                                 │
 │    ⇒ T 的 coverage ↓ optimalCoverage             │
 │    ⇒ I 的 ownership  ↓ optimalCoverage           │
 │    ⇒ 新 ingester 的 ownership ↑ optimalCoverage  │
 │ 重复 tokensPerIngester（=512）次                   │
 └──────────────────────────────────────────────────┘
            spread（0.5%–1%）→ 副本数还能降 5%–10%

 前提：zone-awareness 必须开启；缩容按「后进先出」
```

从「随机撒点」变成「从最胖的割肉」，这就是整个算法的直觉。

> 💡 **译注**：几个容易混淆的点。第一，**token** 在这里不是认证用的 token，而是哈希环上的位置标记（32 位无符号整数），一个 ingester 拥有多个 token 就等于拥有了环上若干段区间。第二，**coverage** 是「一段环区间的长度」，**token ownership** 是这个 ingester 所有区间长度之和 —— 前者是单点，后者是总量。第三，文中反复强调的**一致性性质**（增删一个 ingester 只影响 1/N 的数据）是consistent hashing 的核心价值，新策略在设计时必须不破坏它，这也是为什么它要求「后进先出」的缩容顺序 —— 否则「割肉」割出去的那块可能无法还回来。第四，spread 公式是 $1 - \min/\max$，所以 4.6% 表示最穷的 ingester 拥有最富的 95.4%，数值越小越均匀。最后注意：这里的收益是**副本数**层面的（少 5%-10% 的 ingester 副本），不是单纯的「监控更好看」。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 不幸的是，我们注意到 Mimir ingester 此前使用的一致性哈希算法会导致时序数据在 ingester 之间分布不均，负载分布差异最高达到 25%
- Grafana Mimir 是我们开源、可水平扩展、多租户的时序数据库，它让我们能够摄取超过 10 亿活跃 series
- 在目前默认每 ingester 512 个 token 的设置下，该策略在我们的生产集群中造成高达 15%-25% 的 spread

**行文脉络**

- 背景：问题与解法
- 基础概念：ingester、哈希环 token 与 spread
- Spread-minimizing token 生成策略
- 负载均衡的大幅改善，以及下一步

*（本段由正文结构与核心要点自动整理。）*
