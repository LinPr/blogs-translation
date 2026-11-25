# 败者树数据结构：如何优化归并、让程序跑得更快

> 原文标题：The loser tree data structure: How to optimize merges and make your programs run faster
> 原文链接：https://grafana.com/blog/the-loser-tree-data-structure-how-to-optimize-merges-and-make-your-programs-run-faster/
> 发布日期：2024-04-24

---


## 核心要点

- 「这是一个合成基准测试，先归并 10 个元素，然后 10,000 个，再到 100,000 个，结果显示快了 5 到 12 倍，」Bryan 说
- 「好吧，」Grafana Labs 的杰出工程师 Bryan Boreham 在 2023 年 9 月的 GopherCon 上登台时说，「谁喜欢算法？
- 2023 年 9 月在加州圣迭戈举行的 GopherCon 2023 上，Bryan 与其他开源社区专家一同演讲
- 你也可以在下方 YouTube 观看 Bryan 完整的 GopherCon 2023 演讲
- Bryan 发现，这个延迟源自 Go 标准库 container/heap 的内层循环；它在间接调用接口，从而引入了性能开销

## 导读

「好吧，」Grafana Labs 的杰出工程师 Bryan Boreham 在 2023 年 9 月的 GopherCon 上登台时说，「谁喜欢算法？」（全文分 2 个小节展开。）

---

满屋子的软件工程师举起了手——Bryan 就在这个专为 Go 开源编程语言举办的年度盛会上开始了他的演讲。

2023 年 9 月在加州圣迭戈举行的 GopherCon 2023 上，Bryan 与其他开源社区专家一同演讲。在他名为「用败者树实现闪电般快速的归并」的演讲中，Bryan 探讨了败者树（loser tree）数据结构（没错，这就是它的*真名*）——一种用来优化排序与归并操作、让应用跑得更快的方法。

这里我们回顾 Bryan 的演讲，包括他如何用 Go 泛型实现败者树数据结构来优化 Prometheus 中的查询，以及他如何在 Grafana Labs 用败者树提升 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=the-loser-tree-data-structure-how-to-optimize-merges-and-make-your-programs-run-faster&plcmt=in-text) 与 [Grafana Pyroscope](https://grafana.com/docs/pyroscope/latest/?pg=the-loser-tree-data-structure-how-to-optimize-merges-and-make-your-programs-run-faster&plcmt=in-text) 等开源项目的性能。你也可以在下方 YouTube 观看 Bryan 完整的 GopherCon 2023 演讲。

## K 路归并、败者树，以及对优化的热爱

Bryan 除了是 Grafana Labs 云数据库团队的杰出工程师，还是开源 Prometheus 项目的 maintainer。在这两个角色中，他都对优化充满热情。

「我喜欢让计算机系统跑得更快，」Bryan 对 GopherCon 与会者说。「对我来说，这基本就是个电子游戏。我会坐在那里好几个小时，靠让程序跑得更快来提高我的分数。」

Bryan 解释说，他与败者树的旅程正是从这里开始的。

他分享了一张火焰图（见下），用来可视化 Prometheus 的 CPU 处理时间，并特别请与会者注意那些紫色条带。那些条带代表某段执行时间偏慢——潜在的性能瓶颈——关联到一个名为 `container/heap` 的包。Bryan 发现，这个延迟源自 Go 标准库 `container/heap` 的内层循环；它在间接调用接口，从而引入了性能开销。

接着 Bryan 补充了一些背景，说明 `container/heap` 包在 Prometheus 内部到底在做什么：它被用于*K 路归并*（k-way merge）。在编程中，K 路归并把多个有序列表合并成一个有序列表。这是一个常见操作，在数据库中尤其常见，但必须足够高效，否则在规模上会造成性能下滑。

于是，Bryan 说，他开始寻找解决方案。在调研中他发现，可以通过更快地找出序列中的最小元素来加速 K 路归并。其中一种做法是用一类[锦标赛树算法](https://www.tutorialspoint.com/tournament-trees-winner-trees-and-loser-trees-in-data-structure)，它只记录每场比赛的*输家*——这种算法或数据结构正是（你猜对了）所谓的败者树。

下图对比胜者树与败者树记录的内容差异：

```
     胜者树（winner tree）              败者树（loser tree）
  ┌────────────────────────┐      ┌────────────────────────┐
  │ 每个内部节点存「赢家」 │      │ 每个内部节点存「输家」 │
  │ 根节点直接就是最小元素 │      │ 根节点上方另存最终赢家 │
  │ 替换元素后要沿路径重算 │      │ 只需沿路径比较一次     │
  │ 每层都要读两个孩子     │      │ 只与路径上记录的输家比 │
  └────────────────────────┘      └────────────────────────┘
        信息更多、比较更多              信息更少、比较更少
```

败者树的要点在于：内部节点只保存输家，真正的冠军在树外单独记录；因此更新一个叶子时，沿路径只需做「与当前记录的输家比较」这一次动作。

「我忍不住，」Bryan 笑道。「我是说，我甚至想象过自己就站在那个舞台上，因为谁能抵挡一场讲『败者树』这种名字的演讲呢？」

## 实现败者树并测量结果

接下来，Bryan 深入讲解了败者树数据结构的技术细节，以及他如何用 [Go 泛型](https://go.dev/blog/intro-generics)在 Prometheus 中实现一个败者树，来解决前面提到的 `container/heap` 问题。

他分享了下面这个 Go 中败者树基础数据结构的示例，并带与会者梳理了各参数，包括 value 类型与 sequence 类型：

至于实现败者树结构的结果？事实证明，它能相当显著地加速 K 路归并，从而缩短 Prometheus 的执行时间。Bryan 用 [benchstat](https://pkg.go.dev/golang.org/x/perf/cmd/benchstat)——一个用于计算并比较基准测试统计数据的 Go 工具——验证了这一点。

「这是一个合成基准测试，先归并 10 个元素，然后 10,000 个，再到 100,000 个，结果显示快了 5 到 12 倍，」Bryan 说。

下图示意基准测试中规模与加速比的关系：

```
  加速比
   12x ┤                                    ●
       │                              ╭─────╯
    8x ┤                       ●──────╯
       │                 ╭─────╯
    5x ┤          ●──────╯
       │    ╭─────╯
    1x ┼────╯
       └────┬──────────┬─────────────┬───────────▶ 归并元素数
           10       10,000        100,000

  规模越大，省下的比较次数越多，加速越明显
```

当然，败者树也有一些缺点——例如它可能需要更多系统内存——但 Bryan 说他对结果很满意。满意到什么程度呢？他甚至把败者树结构应用到其他系统里优化归并，包括开源日志聚合系统 Grafana Loki。

Loki 处理的日志本身就是纯粹的有序序列：每行日志是一个字符串，按时间戳排序。Loki 存储来自你所有进程——可能有成千上万个——的日志，而当你查询日志时，你期望看到所有结果被合并成单个按时间戳排序的序列。结论呢？这本质上又是一次 K 路归并，所以败者树很适合作为一种优化手段。

此外，败者树结构也已在 Grafana Pyroscope 中实现，用于[改进 profile 的去重](https://github.com/grafana/phlare/pull/656)。

总而言之，Bryan 说，他在败者树与 Go 泛型上的实验是成功的。「我和 Go 泛型经历了一段旅程，」他在演讲结尾对与会者说。「那是我第一次写复杂的代码尝试使用泛型——并且真正把它们的威力发挥出来。」

*想进一步了解败者树与 Go 泛型？观看 Bryan 的* *[GopherCon 2023 完整演讲](https://www.youtube.com/watch?v=AmLtlXEo4UU)* *，并在* *[GitHub](https://github.com/bboreham/go-loser)* *上找到该场演讲的全部代码。*

> 💡 **译注**：败者树多用于外部排序（external sort）的归并阶段：当有 k 个有序 run 需要合并时，朴素做法每取一个元素要比较 k−1 次，用堆则是 O(log k)，而败者树同样 O(log k) 但常数更小——因为每个内部节点只存一个索引，更新路径上没有额外的条件分支。Bryan 在 Prometheus 中优化的正是查询时把多个 series 的样本按时间戳归并这条热路径。

---

## 总结

**关键结论**

- 「这是一个合成基准测试，先归并 10 个元素，然后 10,000 个，再到 100,000 个，结果显示快了 5 到 12 倍，」Bryan 说
- 「好吧，」Grafana Labs 的杰出工程师 Bryan Boreham 在 2023 年 9 月的 GopherCon 上登台时说，「谁喜欢算法？
- 2023 年 9 月在加州圣迭戈举行的 GopherCon 2023 上，Bryan 与其他开源社区专家一同演讲

**行文脉络**

- K 路归并、败者树，以及对优化的热爱
- 实现败者树并测量结果

*（本段由正文结构与核心要点自动整理。）*
