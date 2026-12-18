# 更快、更小的 checkpoint：File Log receiver 现在使用 protobuf

> 原文标题：Faster, smaller checkpoints: the File Log receiver now uses protobuf
> 原文链接：<https://opentelemetry.io/blog/2026/filelog-protobuf-checkpoints/>
> 发布日期：2026-10-28

---

## 核心要点

- 这是一次纯粹的内部实现优化，对用户完全透明，但收益相当显著
- 单个文件的检查点从 1,818 B 降到 1,186 B
- 因此升级是平滑的：不需要手动迁移，第一次保存后旧文件自然被替换
- 每次都要把上述结构编码成 JSON 文本
- filelog receiver 需要记住「读到哪了」，才能在 Collector 重启后从断点继续，避免重复或丢失

## 导读

如果你在 [File Log receiver][filelog] 中启用了 `storage` extension，Collector 每次轮询日志文件时都会写入一份 checkpoint。这份 checkpoint 是 receiver 记住「读到哪里」的方式，使得重启后既不丢日志也不重复日志。多年来，这个 checkpoint 的格式一直是 JSON。（全文分 4 个小节展开。）

---

从 OpenTelemetry Collector Contrib v0.164.0 起，checkpoint 一律以 protobuf 写入。在我们的基准测试中，保存 checkpoint 快了近 5 倍，加载快了 5 倍以上，而 checkpoint 本身小了约 35%。

> 💡 **译注**：checkpoint（检查点）在这里指的是 filelog receiver 维护的「读取位点」记录。它不是日志内容本身，而是「每个文件读到了第几字节」的游标。写入频率取决于 `poll_interval`（默认 200 ms），因此它是 Collector 自观测与资源开销中容易被忽视的一环。

## 为什么 checkpoint 值得优化

File Log receiver 会为每个被跟踪的文件保留一小段记录：由文件前若干字节构成的指纹、读取偏移、记录序号、文件属性，以及一些用于刷出半行内容的状态。配置了 storage 后，整个列表会在每个轮询周期结束时序列化并写入 storage extension，receiver 停止时还会再写一次；而读回只在 receiver 启动时发生一次。

在默认 `poll_interval` 为 200 ms 的情况下，这意味着每秒写入 5 次，只要 Collector 在运行就一直如此。在 Kubernetes 节点上若有数百个容器日志文件，每一次写入都要序列化数百条记录。

2025 年 10 月，[有用户反馈](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/43266)：一个使用 `file_storage` 采集 Kubernetes 日志的 Collector，其资源占用明显高于做类似工作的 Fluent Bit。profiling 显示，出乎意料多的 CPU 花在了 checkpoint 的 JSON 编码上。

## JSON vs protobuf

当数据需要给人看时，JSON 很棒。但 checkpoint 除了 receiver 自己没人读，所以 JSON 是在为一个用不上的能力付出代价。

最大的开销是文件指纹——每个文件的前 1,000 字节。JSON 无法承载原始字节，因此这些字节被转成文本，体积增大约三分之一，并且每次保存和加载都要重新做一遍转换。此外，每条记录都重复相同的字段名，数字与时间戳也以文本形式写出。

protobuf 是紧凑的二进制格式。它按原样存储指纹，用小的数字 tag 替代字段名，并把数字保持为数字。对单个被跟踪的文件，checkpoint 从 1,818 字节降到 1,186 字节，写入与读取所需的工作量也小得多。

这项工作在 [#45097](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/45097) 落地，并在 [#52037](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/52037) 中成为 checkpoint 唯一的写入方式。在将其永久化之前，我们向在生产环境使用的用户征询了反馈，没有收到任何问题报告。

两种格式的差异示意如下：

```
   ┌───────────────────────── checkpoint 记录 ─────────────────────────┐
   │  fingerprint(1000B)  │ offset │ recordNum │ attrs │ partialState  │
   └──────────────────────────────────────────────────────────────────┘

   JSON 编码                                 protobuf 编码
   ┌────────────────────────────────┐       ┌──────────────────────────┐
   │ {                              │       │ 0x0A 0xE8 0x07 <1000B>   │
   │   "fingerprint": "AAECAw...",  │       │ 0x10 0x80 0x02           │
   │   "offset": 12345,             │  ──▶  │ 0x18 0x2A                │
   │   "record_num": 42,            │       │ 0x22 ...                 │
   │   "attributes": {...}          │       │                          │
   │ }                              │       │  字段名 → 数字 tag        │
   └────────────────────────────────┘       │  字节   → 原始字节        │
     · 字段名每记录重复                       │  数字   → 二进制 varint   │
     · 字节转义为文本（+33% 体积）             └──────────────────────────┘
     · 数字/时间戳以文本存储                    · 无重复字段名
     · 每次存/取都要重新编解码                  · 无需字节↔文本转换

         1,818 B / 文件                           1,186 B / 文件   (-35%)
```

## 数字

我们使用了 `pkg/stanza/fileconsumer` 中与 checkpoint 代码相邻的基准测试。每个基准测试为 1、10、100 和 1,000 个文件构造贴近真实的元数据（每个文件含 1,000 字节指纹与五个文件属性），并保存到内存 storage。我们用同一个二进制分别以 JSON 和 protobuf 编码交替运行，各 10 轮，并用 `benchstat` 比较结果。

测试机器是一台共享云虚拟机（4 vCPU Intel Xeon @ 2.80 GHz，linux/amd64，Go 1.26.0）。绝对数字在你的硬件上会不同，但这里真正重要的是比值。

### 时间

| 1,000 个文件的操作 | JSON     | Protobuf | 变化     |
| ---------------------- | -------- | -------- | ------- |
| 编码（Save）            | 15.38 ms | 3.21 ms  | -79.15% |
| 解码（Load）            | 28.18 ms | 5.01 ms  | -82.22% |
| 往返（Round trip）      | 44.04 ms | 8.54 ms  | -80.61% |

改进幅度与被跟踪文件数量无关。从单个文件到 1,000 个文件，protobuf 都比 JSON 快 4 到 6.5 倍：

![折线图：protobuf 相比 JSON 在 1、10、100、1,000 个被跟踪文件时的加速倍数。Decode 从 6.5x 到 5.6x，round trip 从 4.8x 到 5.2x，encode 从 4.1x 到 4.8x。](<https://opentelemetry.io/blog/2026/filelog-protobuf-checkpoints/checkpoint-speedup-by-files.png)

编码是最关键的数字，因为它每次轮询都要执行。直观地看：在每秒 5 次保存、1,000 个被跟踪文件的情况下，JSON 每秒仅花在 checkpoint 上就消耗约 77 ms CPU；改用 protobuf 后降到约 16 ms。这部分 CPU 被还给了 Collector，用于解析和导出日志。

### 体积与内存

| 1,000 个文件      | JSON      | Protobuf  | 变化     |
| ------------------ | --------- | --------- | -------- |
| 存储的 checkpoint  | 1.740 MiB | 1.139 MiB | -34.58%  |
| 每次 Save 的分配量 | 5.807 MiB | 2.919 MiB | -49.74%  |

在我们测试的每个文件数量下，checkpoint 都小了约 35%，这意味着 `file_storage` 每秒 5 次写入磁盘的数据更少。每次保存的内存分配也减半，因此 GC 的负担更轻。

有一个小的取舍：protobuf 每次保存的分配次数多了约 10% 到 13%，因为每条记录在 marshal 前都要转换成 protobuf message。但这些分配更小，总分配字节数仍然减半，所以实际上仍是净收益。

## 你需要做什么

什么都不用做。Collector 启动时仍会读取现有的 JSON checkpoint，并在下一次保存时改写成 protobuf，因此升级是透明的，读取偏移不会丢失。

`polls_to_archive` 设置所使用的归档采用相同编码，因此也享有同样的改进。

如果升级后 checkpoint 出现任何异常，请在 [#43266](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/43266) 下留言。

[filelog]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/701867a218d0590a3e95c920388b7fb65aa3dd1d/receiver/filelogreceiver

---

## 总结

**关键结论**

- 这是一次纯粹的内部实现优化，对用户完全透明，但收益相当显著
- 单个文件的检查点从 1,818 B 降到 1,186 B
- 因此升级是平滑的：不需要手动迁移，第一次保存后旧文件自然被替换

**行文脉络**

- 为什么 checkpoint 值得优化
- JSON vs protobuf
- 数字
- 你需要做什么

*（本段由正文结构与核心要点自动整理。）*
