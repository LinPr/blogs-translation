# 指数直方图（Exponential Histograms）

> 原文标题：Exponential Histograms
> 原文链接：https://opentelemetry.io/blog/2023/exponential-histograms/
> 发布日期：2023-05-08

---

## 核心要点

- 指数直方图通过指数增长函数自动计算桶边界，使用整数 scale factor（刻度因子）控制精度，scale 越大桶越小、精度越高
- 关键特性包括：每个桶的相对误差恒定、支持完美子集化（不同 scale 的直方图可合并）、自动调整 scale 以适应数据范围
- 1ms 到 1000ms：对比度为 1000
- 对于 scale = 3，相对误差约为 4.33%
- 第 i 个桶的上界为 base^(i+1)
- Scale = -1：base = 4，桶边界为 [1, 4, 16, 64, ...]

## 导读

在之前的 [Why Histograms?][] 和 [Histograms vs Summaries][] 中，我介绍了直方图和摘要的基础知识，说明了各自的权衡、优势和局限。由于这两种文章便于理解和演示，那些文章聚焦于所谓的显式桶直方图（explicit bucket histograms）。指数桶直方图（exponential bucket histogram），在 Prometheus 中也被称为原生直方图（native histogram），是一种低成本、高效的显式桶直方图替代方案。本文将介绍它是什么、如何工作，以及它解决了哪些显式桶直方图难以应对的问题。（全文分 9 个小节展开。）

---

## 直方图的类型

本文将直方图分为两大类：显式桶直方图和指数桶直方图。在之前的文章中，我聚焦于 OpenTelemetry 所称的显式桶直方图（Prometheus 直接称之为直方图）。顾名思义，显式桶直方图的每个桶都由用户或某种默认桶列表显式配置。指数直方图则通过指数增长函数来计算桶边界。这意味着每个相邻的桶都比前一个桶更大，并保证每个桶的相对误差恒定。

> 💡 **译注**：显式桶的边界是人为写死的，一旦数据量级跨度很大（比如延迟从 1ms 到 30s），要么桶数爆炸，要么绝大多数样本挤在一两个桶里。指数桶用 `base^(i+1)` 生成边界，让每个桶的**相对**误差恒定，于是同一套桶既能覆盖纳秒也能覆盖小时；代价是绝对值越大、桶越宽，所以它牺牲的是绝对精度，换来的是用一个整数 scale 就描述整个动态范围。

## 指数直方图

在 OpenTelemetry 指数直方图中，桶会根据一个整数 _scale factor（缩放因子）_ 自动计算，scale factor 越大，桶就越小、精度越高。选择一个与所采集数值分布相匹配的 scale factor 非常重要，以便最小化误差、最大化效率，并确保所采集的值能装进合理数量的桶中。下面几节将详细讲解 scale 与误差的计算。

## Scale factor（缩放因子）

指数直方图最重要、也最难理解的部分就是 scale factor。桶边界，以及由此延伸出的分辨率（resolution）、范围（range）和误差率（error rate），都是从 scale factor 推导出来的。第一步是计算直方图的 base。

base 是一个直接由 scale 推导出的常量，公式为 `2 ^ (2 ^ -scale)`。例如，给定 scale 为 3，base 可计算为 `2^(2^-3) ~= 1.090508`。由于该计算依赖负 scale 的幂，因此 scale 越大，base 越小，反之亦然。正如后文所示，这正是 scale factor 越大、桶越小、直方图分辨率越高的根本原因。

## 桶的计算

给定 scale factor 及其对应的 base，我们可以计算直方图中每一个可能的桶。从 base 出发，索引为 `i` 的桶的上界定义为 `base ^ (i + 1)`，而第一个桶的下界为 1。因此，索引为 0 的第一个桶的上界恰好等于 base。这里我们只考虑非负索引，但负索引桶也是可能的，它们定义了 0 到 1 之间的所有桶。继续用 scale 为 3、base 为 1.090508 的例子，索引为 2 的第三个桶的上界为 `1.090508^(2+1) = 1.29684`。下表展示了几个不同 scale factor 下前 10 个桶的上界：

| 索引 | scale -1 | scale 0 | scale 1 | scale 3 |
| ---- | -------- | ------- | ------- | ------- |
| -1    | **1**    | **1**   | **1**   | **1**   |
| 0     | **4**    | 2       | 1.4142  | 1.0905  |
| 1     | **16**   | **4**   | 2       | 1.1892  |
| 2     | 64       | 8       | 2.8284  | 1.2968  |
| 3     | 256      | **16**  | **4**   | 1.4142  |
| 4     | 1024     | 32      | 5.6569  | 1.5422  |
| 5     | 4096     | 64      | 8       | 1.6818  |
| 6     | 16384    | 128     | 11.3137 | 1.8340  |
| 7     | 65536    | 256     | **16**  | 2       |
| 8     | 262144   | 512     | 22.6274 | 2.1810  |
| 9     | 1048576  | 1024    | 32      | 2.3784  |

我用粗体标出了一些值，以展示指数直方图一个重要特性——_perfect subsetting（完美子集）_。

## Perfect subsetting（完美子集）

在上表中，一些具有不同 scale factor 的直方图之间共享桶边界。事实上，每当 scale factor 增加 1，就会在每个现有边界之间恰好插入 1 个边界。这一特性被称为 perfect subsetting，因为给定 scale factor 的一组边界，都是任何更大 scale factor 直方图边界的完美子集。

因此，不同 scale factor 的直方图可以通过合并相邻桶来归一化到较小的 scale factor。这意味着不同 scale factor 的直方图仍可合并成一个直方图，且精度等于被合并直方图中精度最低的那个。例如，scale 为 3 的直方图 _A_ 与 scale 为 2 的直方图 _B_ 可以合并成 scale 为 2 的直方图 _C_：先把 _A_ 中每对相邻桶相加得到 scale 为 2 的 _A'_，然后把 _A'_ 中每个桶与 _B_ 中相同索引的桶相加得到 _C_。

## 相对误差（Relative Error）

直方图并不存储每个点的精确值，而是把每个点表示为一个包含若干可能值的桶。这可以类比为有损压缩。就像无法从压缩后的 JPEG 还原出原始图像一样，也无法从直方图还原出精确的输入数据。输入数据与数据估计重建值之间的差异，就是直方图的误差。理解直方图误差很重要，因为它会影响 φ-分位数（φ-quantile）估计，也可能影响你如何定义 SLO。

直方图的相对误差定义为桶宽的一半除以桶中点。由于各桶的相对误差相同，我们可以用上界为 base 的第一个桶来简化计算。下面以 scale 为 3 为例：

```bash
scale = 3
# base 的计算见上文
base  = 1.090508

relative error = (bucketWidth / 2) / bucketMidpoint
               = ((upper - lower) / 2) / ((upper + lower) / 2)
               = ((base - 1) / 2) / ((base + 1) / 2)
               = (base - 1) / (base + 1)
               = (1.090508 - 1) / (1.090508 + 1)
               = 0.04329
               = 4.329%
```

关于直方图误差的更多信息，请参见 [OTEP 149][] 与[指数直方图聚合规范][specification for exponential histogram aggregations]。

## 选择 scale

由于增大 scale factor 会提高分辨率、降低相对误差，人们可能倾向于选择很大的 scale factor。毕竟，为什么要引入误差呢？答案是：scale factor 与表示某个范围内数值所需的桶数之间存在正相关。例如，在 160 个桶（OpenTelemetry 默认值）下，scale factor 为 3 的直方图 _A_ 可表示 1 到约 100 万之间的值；而相同桶数下 scale 为 4 的直方图 _B_ 只能表示 1 到约 1000 之间的值，但相对误差减半。要用 _B_ 表示与 _A_ 相同的范围，需要两倍的桶数，也就是 320。

由此引出选择 scale 的第一个要点：_data contrast（数据对比度）_。data contrast 用来描述数据集中最小可能值 x 与最大可能值 y 之间的尺度差异，用常数倍 c 表示，使得 `y = c * x`。例如，数据在 1 到 1000 毫秒之间，data contrast 为 1000；数据在 1 KB 到 1 TB 之间，data contrast 为 1,000,000,000。data contrast、scale 与桶数三者相互关联，知道其中两个就能算出第三个。

好在，如果你使用 OpenTelemetry，scale 的选择很大程度上已经为你做好了。在 OpenTelemetry 中，你配置一个最大 scale（默认 20）和最大尺寸（默认 160，即桶数）。直方图初始假设为最大 scale。随着更多数据点加入，直方图会自动向下 rescale，使数据点始终能装进你设定的最大桶数内。OpenTelemetry 作者之所以选 160 这个默认值，是为了能在 1ms 到 10s 之间覆盖典型的 web 请求，且相对误差小于 5%。如果你的数据对比度更小，误差还会更小。

## 负值或零值

本文大部分内容忽略了零值和负值，但负桶的工作方式基本相同——离零越远，桶越大。上述所有数学和解释同样适用于负值，只是要用绝对值代替，且桶的上界变成下界（或上绝对值界）。零值，或绝对值小于某个可配置阈值的值，会被放进一个特殊的零桶。合并具有不同零阈值的直方图时，会采用较大的阈值，并把绝对值上界落在该阈值内的桶并入零桶并丢弃。

## OpenTelemetry 与 Prometheus

OpenTelemetry 与 Prometheus 之间的兼容性，大概足以单独成文。这里只说一句：就所有实际用途而言，OpenTelemetry 指数直方图与 Prometheus 原生直方图是 1:1 兼容的。scale 计算、桶边界、误差率、零桶等全部相同。更多信息，推荐观看 Ruslan Vovalov 和 Ganesh Vernekar 的演讲：[Using OpenTelemetry's Exponential Histograms in Prometheus][]。

_本文的一个版本[最初发布][originally posted]在作者的博客上。_

[Using OpenTelemetry’s Exponential Histograms in Prometheus]:
  https://www.youtube.com/watch?v=W2_TpDcess8
[OTEP 149]:
  https://github.com/open-telemetry/oteps/blob/976c9395e4cbb3ea933d3b51589eba94b87a17bd/text/0149-exponential-histogram.md
[specification for exponential histogram aggregations]:
  /docs/specs/otel/metrics/sdk/#base2-exponential-bucket-histogram-aggregation
[Why Histograms?]: ../why-histograms/
[Histograms vs Summaries]: ../histograms-vs-summaries/
[originally posted]: <https://dyladan.me/histograms/2023/05/04/exponential-histograms/>

---

## 总结

**关键结论**

- 指数直方图通过指数增长函数自动计算桶边界，使用整数 scale factor（刻度因子）控制精度，scale 越大桶越小、精度越高
- 关键特性包括：每个桶的相对误差恒定、支持完美子集化（不同 scale 的直方图可合并）、自动调整 scale 以适应数据范围
- 1ms 到 1000ms：对比度为 1000

**行文脉络**

- 直方图的类型
- 指数直方图
- Scale factor（缩放因子）
- 桶的计算
- Perfect subsetting（完美子集）
- 相对误差（Relative Error）
- 选择 scale
- 负值或零值

*（本段由正文结构与核心要点自动整理。）*
