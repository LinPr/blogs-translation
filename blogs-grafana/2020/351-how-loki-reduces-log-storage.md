# Loki 如何减少日志存储

> 原文标题：How Loki Reduces Log Storage
> 原文链接：https://grafana.com/blog/how-loki-reduces-log-storage/
> 发布日期：2020-02-20

---

## 核心要点

- Loki 借用了 Cortex 里 Bryan Boreham 的一项改动：让三个 ingester 对同一份输入生成**完全相同的 chunk**，靠内容寻址的 ID 在刷盘时去重，副本数从 3 份降到约 1.2 份。
- 成立的前提有三个：写 chunk 前对标签排序、用 Memcached 记录最近上传过的 chunk ID、以及让各 ingester 在**同一时刻**切 chunk。
- Cortex 用固定六小时窗口切 chunk，但 ingester 启动时间不同会导致最旧样本不同、切分点错位；Loki 存日志行、按可配置 chunk 大小切分，不能直接照搬。
- Loki 1.3 的解法是「时间 + 最低利用率」：定期尝试切分，但只有 chunk 利用率达到阈值才真正切，让各副本的切分决策趋同。
- 只对齐时间还不够——同一份数据经 LZ4 压缩后 checksum 不同，去重一度完全失效；换用输出确定的 Snappy 后才真正生效。
- 生产配置为 15 分钟同步周期、20% 最低利用率；某集群两小时区间的存储用量降到所需空间的约 1.2 倍（此前接近 3 倍），chunk 平均时间重叠从 300% 降到 160%。

## 导读

这篇文章回答的是「Loki 存日志为什么不需要三份」这个问题。日志系统通常靠多副本保证不丢数据，但三副本意味着三倍存储成本——Loki 的做法是让三个 ingester 各自独立地算出字节级相同的 chunk，于是谁先上传谁赢，另外两个发现 ID 已存在就直接跳过。文章把这条路拆成三个前提逐一讲清，并坦白了两次失败：压缩算法不确定导致 checksum 不一致，以及同步之后又重新错位。读完之后你会理解「去重」在这里不是靠协调服务，而是靠让各副本做出同样的决定，也会看到这套简单算法的边界——空闲序列几乎不去重，繁忙序列反而可能一直对不齐。

---

几个月前，[Bryan Boreham](https://twitter.com/bboreham) 给 Cortex 引入了几处改动，[大幅降低了它的存储需求](https://github.com/cortexproject/cortex/pull/1578)。这些改动本身相当简单，合在一起却带来一个漂亮的效果：数据存储用量比之前的版本少了将近 3 倍。由于 [Loki](https://grafana.com/blog/2020/01/22/loki-1.3.0-released/?pg=how-loki-reduces-log-storage&plcmt=in-text) 与 Cortex 共享大量代码，我们能不能把这些思路用出同样的效果？（剧透：能！）

## 共同的血统：Loki 与 Cortex

Loki 是我们用来存储海量日志并让其可被检索的方案。Loki 构建在 Cortex 之上——Cortex 是一个可水平扩展的 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-loki-reduces-log-storage&plcmt=in-text) 实现，也是 [CNCF 项目](https://www.cncf.io/blog/2018/12/18/cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/)——两者共享[同一套架构](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=how-loki-reduces-log-storage&plcmt=in-text)。

在 Cortex 和 Loki 里，ingester 组件都负责收集输入——Cortex 里是指标样本，Loki 里是日志行——并生成压缩文件，也就是存放这些信息的「chunk」。为了避免数据丢失，我们把写入[复制](https://grafana.com/blog/2019/10/03/deduping-ha-prometheus-samples-in-cortex/?pg=how-loki-reduces-log-storage&plcmt=in-text)到多个 ingester（在 Grafana Labs 的生产环境通常是三个），让它们处理同一份输入并各自保存。如果每个 ingester 都生成一个 chunk 并各自存储，一般就意味着同一份输入被存了三遍。

Boreham 意识到，只要稍微用心，Cortex 就能被改造成「提高各 ingester 对同一份输入生成完全相同的 chunk 的概率」。当这件事发生时，第一个把新 chunk 上传到存储的 ingester 照常处理，另外两个（三副本的情况下）会发现这个 chunk 已经上传过，于是跳过上传。

用了哪些技巧做到这一点？Boreham 发现并修复的一个问题是：不同 ingester 生成的 chunk 里，标签的写入顺序不一样。只要在写 chunk 之前先把[标签排序](https://github.com/cortexproject/cortex/pull/1377/files#diff-a084184947806c863bd8c1c21d183935R34-R46)，这个问题很快就解决了。

另一个避免重复上传的简单改动，是用 Memcached 保存最近上传过的 chunk ID。ingester 生成新 chunk 时，会根据 chunk 的内容算出一个 ID，然后去 [Memcached 服务](https://github.com/cortexproject/cortex/pull/1475)里查这个 ID 是否已经上传过；如果已经上传，就不必再传——再传一次也只是用 ID 和内容都相同的 chunk 覆盖已有的那个。

第三处改动——对长期序列最关键的一处——是强制 Cortex 在[同一时刻把数据切成 chunk](https://github.com/cortexproject/cortex/pull/1578)。Cortex 存数据时使用六小时的窗口：如果新来的样本比某条时间序列在内存里最旧的样本还要早六小时以上，Cortex 就会先「切 chunk」（把已有数据取出来生成一个 chunk），再接受新样本。问题出在对齐上：ingester 通常在不同时间启动，所以它们各自的最旧样本也不一样。

Boreham 的做法是修改所有 ingester 的切分决策，不管这个 chunk 是否已经覆盖了六小时区间。重启后的第一个 chunk 通常短于六小时，但之后的 chunk 就会是六小时长。更重要的是，不同 ingester 上生成的 chunk 会包含完全相同的数据。

![去重的机制：三个 ingester 收到同一批日志行，各自切出内容一致的 chunk，谁先上传谁写盘，另外两个算出相同 ID 后直接跳过。](/images/posts/grafana/351-how-loki-reduces-log-storage/01-dedup.svg)

## 把经验用到 Loki 上

由于 Loki 大量使用 Cortex 的代码，它自动继承了标签排序和基于 Memcached 的检查这两项好处。但 Loki 存的是日志行而不是指标样本，切 chunk 的方式不同：它不按固定时间窗口存数据，而是以可配置的 chunk 大小为目标——比如让每个 chunk 包含 2 MiB 的原始数据。这意味着 Loki 不能直接套用基于时间的切分思路，因为那有可能切出过大的 chunk。

那把基于时间的切分和「最低利用率」要求结合起来呢？假设我们每 10 分钟尝试切一次，但只有当当前 chunk 的利用率至少达到 30% 时才切；没到就继续往里写。这个想法应该能提高不同 ingester 在同一时刻决定切 chunk 的概率，而从那一刻起，只要一切顺利，它们就会生成相同的 chunk。

![两种切分策略的差别：Cortex 由启动时间决定切点，副本之间天然错位；Loki 1.3 加上「利用率达标才切」这一道闸门，把各副本的切点收敛到同一条时间线上。](/images/posts/grafana/351-how-loki-reduces-log-storage/02-sync.svg)

而这正是我们在 Loki 1.3 里[做的事](https://github.com/grafana/loki/commit/dca244f7aa8ed76dde3d5dfdafb1ad3f8b5c0cce#diff-9a8e8d2a13a1b395f7d20f9ee7e9226bR201)。把这个改动部署到内部集群后，我们起初没有看到任何明显收益。chunk 确实是在同一时刻切的，但不知为何它们包含的数据不同、checksum 也不同！

用我们[新的 chunk 检查工具](https://github.com/grafana/loki/tree/master/cmd/chunks-inspect)检视这些 chunk 之后，我们发现它们确实包含相同的数据、相同的日志行，只是压缩之后的输出略有差异。这很可能是 Loki 为了节省缓冲区分配而复用 writer 实例造成的。这个 bug 已经[报给](https://github.com/pierrec/lz4/issues/65)相关的库。

> 💡 **译注**：为什么「压出来不一样」会毁掉整个方案？去重的前提是三个副本算出同一个 chunk ID，而 ID 来自内容哈希。LZ4 这类算法并不要求「同样输入 → 同样字节输出」——复用内部状态、不同的刷新时机都会产生合法但不同的压缩流。解压后内容一模一样，可哈希对不上，Memcached 里的 ID 就永远查不中，于是三份照样落盘。这也解释了下一段为什么换 Snappy 立刻见效：不是因为它压得更小，而是因为它输出稳定。

*当时看到的是：三个 chunk 起止时间相同，大小却略有差异；对比项里的最后一列，是与之前 chunk 的时间重叠比例。*

由于 Loki 现在可以配置 chunk 压缩算法，我们换成了另一种算法（Snappy），结果立刻显现：

*换用 Snappy 之后的结果：三个不同的 ingester 在完全相同的时间点（09:44:11.680 UTC）切了 chunk，此后给定时间范围内就只剩一个 chunk。*

## 收益

如我们所见，Loki 的存储用量已经比之前少了。以前我们把同一份数据存三份，现在我们大约只存 1.2 份。（这没有具体的指标支撑；这个数值纯粹来自对特定查询的 chunk 做检视，看各个 chunk 之间有多少重叠。）

这不仅有助于压低存储成本，也有助于搜索：Loki 执行搜索时总是要取出所选序列的全部 chunk，chunk 更少就意味着数据更少，搜索也就更快！这反过来又帮到了缓存——Loki 还会把取到的数据存进 Memcached 服务器，以免对相似或重复的查询一遍遍重新下载同样的 chunk。

遗憾的是，还有一些边界情况是上面这个简单算法解决不了的。我们用的是 15 分钟同步周期和 20% 的最低利用率。也就是说，如果 ingester 每 15 分钟尝试切一次 chunk，但 chunk 利用率不足（不到配置大小的 20%），我们就继续用它。如果 ingester 之间没能进入同步，它们就会一直为同一份数据写略有差异的 chunk，于是永远享受不到去重的好处。

*失效情形：两个 ingester 写的 chunk 各含 30 分钟数据，彼此错开 15 分钟，永远对不齐。*

这在空闲序列上很明显，但繁忙序列也可能出现——即便它们能从去重中获益最多，却可能根本进不了同步状态。

另一个问题是，有时 ingester 进入了同步，但几分钟后又失步；等到下一个 15 分钟同步点它们又对齐，然后再失步。我们看到的是部分成功，但最好能弄清它们为什么失步——以及我们能不能修好。这需要我们进一步调查。

*另一种情形：chunk 在 10:12:26.523 完成同步，紧接着又失步。为什么？我们还不太确定。*

## 下一步

目前这套同步算法非常简单，只依赖两个数字：同步周期和最低利用率。

即便只有这个基本思路，我们已经能看到不错的收益。以我们某个集群 2 月初两小时内的日志数据为例，存储用量降到大约所需空间的 1.2 倍（此前接近 3 倍），chunk 之间的平均时间重叠为 160%（同样是此前为 300%）。

如果让算法稍微复杂一点、按序列分别调整这两个数字，有可能同时解决繁忙序列和空闲序列的问题。但这个检查对 Loki 收到的每一行日志都要跑，所以它还必须够快，并且每条序列占用的数据不能太多。如果你有想法，我们很想听！

---

## 总结

- **去重的本质是「让副本独立算出同一个结果」，而不是引入协调**：标签排序、对齐切分、内容哈希，三件事合起来让三个 ingester 在互不通信的情况下产出同一个 chunk ID，于是后到者天然知道该跳过。
- **对齐是必要条件，不是充分条件**：Loki 1.3 刚上线时切分点已经对齐，但因为 LZ4 压缩输出不确定，checksum 对不上，去重为零；换成 Snappy 才生效。做内容寻址存储时，「确定性编码」和「切分点」同等重要。
- **收益有具体数字，但测量方式很粗**：三副本从约 3 份降到约 1.2 份，chunk 平均时间重叠从 300% 降到 160%；作者自己也说明 1.2 这个值来自抽样检视 chunk，没有专门的指标。
- **边界情况仍然明显**：同步周期 15 分钟、最低利用率 20% 的固定参数，对空闲序列几乎不起作用，对最该去重的繁忙序列又可能始终对不齐；进入同步后又失步的原因当时也没查清。
- **这套算法受成本约束**：检查对每一条日志都要执行，所以能用的状态只有「每条序列两个数字」，任何更聪明的按序列自适应方案都必须先证明自己够快。
- 一句话：Loki 省下的那 1.8 份副本，是用「确定性」换来的，不是靠中心化的去重服务。
