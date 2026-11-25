# 版本更新：Prometheus 1.6.1 发布，并前瞻 2.0

> 原文标题：Release update: Prometheus 1.6.1 and sneak peak at 2.0
> 原文链接：https://www.cncf.io/blog/2017/04/24/release-update-prometheus-1-6-1-sneak-peak-2-0/
> 发布日期：2017-04-24
> 原文作者：Brian Brazil、Fabian Reinartz（CNCF 合辑）

---

## 核心要点

- 1.6.1 最大的改动是内存管理：`-storage.local.memory-chunks` 与 `-storage.local.max-chunks-to-persist` 两个 flag 被单一的 `-storage.local.target-heap-size` 取代，Prometheus 会尽量把 Go heap 维持在这个字节数上。
- `GOGC` 的默认值从 Go 的 100 改成 40，用多一点 CPU 换更低的常驻内存；官方建议 `target-heap-size` 设为「你愿给的 RAM 的三分之二」，因为实际 RSS 一定高于 heap。
- 1.6.1 新增实验性 remote read，可以把长期存储里的数据读回来查询；代价是内建的 Graphite / OpenTSDB / InfluxDB 写入支持被删除，改为走 remote write，由示例 remote storage adapter 承接。
- 2.0 是一次存储层重写：旧数据格式不兼容，除 `-storage.local.retention` 外的存储 flag 全部必须删掉，且数据目录必须为空——这是一次只能新建实例、不能原地升级的 alpha。
- 2.0 首个 alpha 明确「不保证可用」：会崩溃、可能损坏数据，remote storage API 被关闭，抓取带显式 timestamp 的目标（如联邦）尚不可用，后续 alpha 之间存储格式还会再变。
- 官方给出的三条 roadmap 是：打通通用远程存储的读路径、改进时序索引以支撑更大基数、以及把指标交换格式推成 IETF 标准。

## 导读

这篇是 CNCF 在 2017 年 4 月对 Prometheus 的三段合并播报：1.6.1 的实际变更、2.0 的存储重写前瞻、以及官方 roadmap。它回答的问题是「1.6.1 该改哪些配置、2.0 现在能不能上」。结论很干脆：1.6.1 值得升级但内存 flag 要重新算，2.0 的 alpha 只适合尝鲜、绝不适合替换生产。读完你能拿到一份可直接照抄的 flag 迁移对照、2.0 的已知限制清单，以及团队当时对远程存储与索引能力的规划——注意所有「计划」「将」都停留在 2017 年 4 月的语境里。

---

## Prometheus 1.6.1

继年初的 [1.5.0](https://www.robustperception.io/new-features-in-prometheus-1-5-0/) 之后，Prometheus [1.6.1](https://github.com/prometheus/prometheus/releases/tag/v1.6.1) 现已发布。变更相当多，我们逐个看。

最大的变化是内存的管理方式。`-storage.local.memory-chunks` 和 `-storage.local.max-chunks-to-persist` 两个 flag 已被 `-storage.local.target-heap-size` 取代。Prometheus 会尝试把堆维持在这个字节数上。由于若干技术原因，实际内存占用会更高，因此要在这之上留出缓冲。把这个 flag 设为「你希望使用的 RAM 的三分之二」是安全的。

> 💡 **译注**：这里说的「heap」是 Go runtime 管理的那块内存，而 RSS 还包含 runtime 自身的元数据、goroutine 栈、以及 GC 之后尚未归还给操作系统的空闲页。所以 `target-heap-size` 从来不是 RSS 的上限，它只是 GC 的调节目标；把目标定成物理内存的 2/3，留出的那 1/3 就是给这些「看不见的」部分。同理，1.6.1 把 `GOGC` 默认值从 100 降到 40，本质是让 GC 更早、更频繁地触发——堆峰值变低，代价是 GC 占用的 CPU 上升。换句话说，这是一次用 CPU 换内存的默认值调整，如果你的实例本来就 CPU 紧张，需要重新评估。

`GOGC` 环境变量的默认值已设为 40，而不是它原本的 100。这会降低内存占用，代价是多消耗一些 CPU。

一个值得重点标记的特性是加入了实验性的 remote read 支持，允许从长期存储以及其他系统把数据读回来。此前内建的、实验性的「写入 Graphite / OpenTSDB / InfluxDB」支持已被移除，转而采用实验性的 remote write 接口。这些能力现在通过[示例远程存储适配器](https://github.com/prometheus/prometheus/tree/master/documentation/examples/remote_storage/remote_storage_adapter)提供，该适配器同样可以通过 remote read 从 InfluxDB 读取。

就通用功能与改进而言，有几个亮点：

- 新增 Joyent Triton 服务发现。
- Promtool 增加了一个针对 `/metrics` 页面的 linter。
- 新增了存储、告警与规则评估相关的指标。
- checkpoint 与时序维护的影响被降低。
- 大量 UI 改进。

就 bug 修复而言：联邦（federation）现在在没有设置 `instance` label 时会暴露一个空的 `instance` label，因此如果你在用 `honor_labels`，就不会再把 Prometheus 自身的 `instance` label 误收进来。

完整变更列表见[发布说明](https://github.com/prometheus/prometheus/releases/tag/v1.6.1)。

## Prometheus 2.0

2016 年 7 月，Prometheus 以 1.0 发布到达了一个重要里程碑。此后加入了大量新特性，例如新的服务发现集成和我们实验性的远程 API。我们同时也意识到，基础设施领域的新发展——尤其是 [Kubernetes](https://kubernetes.io/)——让被监控环境变得显著更加动态。不出意料，这也给 Prometheus 带来了新挑战，我们在它的存储层识别出了性能瓶颈。

过去几个月里，我们一直在设计并实现一套新的存储方案来应对这些瓶颈，整体上展现出可观的性能提升。它也为热备份（hot backup）这类特性铺平了道路。

这些改动如此根本，以至于合并它们将触发一次新的主版本发布：Prometheus 2.0。

除存储之外的重要特性与变更也计划在其稳定版发布前完成。不过今天，我们先发布一个 Prometheus 2.0 的早期 alpha，以启动新存储的稳定化流程。

[发布包](https://github.com/prometheus/prometheus/releases/tag/v2.0.0-alpha.0)与 [Docker 镜像](https://quay.io/repository/prometheus/prometheus?tab=tags)现已可用。如果你对新存储的运作机制感兴趣，务必读一下那篇深入内部原理的博文。

这个版本无法使用旧的存储数据，也不应替代现有的生产部署。要运行它，数据目录必须为空，并且除 `-storage.local.retention` 之外的所有现有存储 flag 都必须删除。

例如，之前是：

```bash
./prometheus -storage.local.retention=200h \
  -storage.local.memory-chunks=1000000 \
  -storage.local.max-chunks-to-persist=500000 \
  -storage.local.chunk-encoding=2 \
  -config.file=/etc/prometheus.yaml
```

之后是：

```bash
./prometheus -storage.local.retention=200h -config.file=/etc/prometheus.yaml
```

这是一个非常早期的版本，崩溃、数据损坏以及一般性 bug 都在预期之内。请把它们提交到[我们的 issue tracker](https://github.com/prometheus/prometheus/issues)，帮助我们走向稳定版。

该 alpha 版本中，实验性的远程存储 API 处于禁用状态。抓取会暴露 timestamp 的目标（例如联邦的 Prometheus 服务器）目前也还不能工作。存储格式是破坏性的，并且会在后续 alpha 版本之间再次改变。我们计划在接近稳定版时给出从 1.0 到 2.0 的升级路径文档。

## Prometheus roadmap

过去两年 Prometheus 的社区与项目都获得了显著增长，核心团队始终面向未来。以下是 Prometheus 的三个高层 roadmap 目标：

1. 实现并评估通用远程存储接口的读路径。配合已存在的通用写路径，这将允许任何人在 Prometheus 背后构建自己的远程存储，包括通过 Prometheus 用 PromQL 把数据查回来。
2. 改进时序索引，使 Prometheus 能更高效地在更长时间跨度上处理更大的时序数量。
3. 争取让 Prometheus 的指标交换格式成为 IETF 标准。这方面已有早期工作在推进，但尚无明确结果。

## 总结

- 1.6.1 的升级动作集中在内存配置：拿到新 flag 之后，`memory-chunks` / `max-chunks-to-persist` / `chunk-encoding` 要一起删掉，只留 `target-heap-size`，并按「RAM 的 2/3」折算。
- remote read 的加入和三种内建远端写入的移除是同一件事的两面：远端存储从此只有 remote write / remote read 一条通用通道，形态交给外部 adapter 决定。
- 2.0 的 alpha 不是「新版本」，而是「新存储的试验品」：空数据目录 + 精简 flag + 接受崩溃与格式反复，这三条同时成立才谈得上试。
- 联邦场景要留意 `instance` label 的那个修复：它改变的是 `honor_labels=true` 时最终落到时序上的 label 集合，升级后建议回归一次联邦查询。
- 三条 roadmap 里最容易误读的是第 3 条——「争取成为 IETF 标准」在当时只是早期工作，不是已承诺的交付物。
