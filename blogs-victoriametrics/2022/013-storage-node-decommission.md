# 如何从 VictoriaMetrics 集群中下线一个 vmstorage 节点

> 原文标题：How to Decommission a vmstorage Node from a VictoriaMetrics Cluster
> 原文链接：https://victoriametrics.com/blog/storage-node-decommission/
> 发布日期：2022-08-04

---


## 核心要点

- 2 个 vminsert、2 个 vmselect、3 个 vmstorage 节点
- 1. 从 vminsert 的节点列表中移除 vmstorage A 2. 等待一个 retention 周期 3. 从集群中移除 vmstorage A
- 2. 搭一个专用的 vmselect 节点，让它只知道我们想移除的那个 vmstorage 节点（vmstorage A）
- 3. 使用 vmctl 原生导入/导出从面向 vmstorage A 的 vmselect 读取数据，并把数据写回 vminsert 节点
- 4. 这个过程会产生重复数据

## 导读

2 个 vminsert、2 个 vmselect、3 个 vmstorage 节点；1. 从 vminsert 的节点列表中移除 vmstorage A 2. 等待一个 retention 周期 3. 从集群中移除 vmstorage A；2. 搭一个专用的 vmselect 节点，让它只知道我们想移除的那个 vmstorage 节点（vmstorage A）。全文分 2 个小节展开。

---

## **问题**

我们需要优雅地从 [VictoriaMetrics 集群](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)中移除一个 vmstorage 节点。每个 vmstorage 节点都包含自己那一部分数据，从集群中移除该 vmstorage 节点会在图表中造成空洞（因为复制不在本文讨论范围内）。

> 💡 **译注**：VictoriaMetrics 集群中数据按 series 的 hash 分片存放到各个 vmstorage 节点，节点之间**不共享**存储，也不自动迁移数据。因此「下线一个节点」并不等于「关掉进程」——那样做会直接丢失该节点上那 1/3 的历史数据，查询会在图表上出现空洞。本文给出的两个方案，本质区别在于：让缺失的数据随着 retention 自然过期（方案一），还是主动把数据搬走（方案二）。

## **示例部署**

我们有一个 VictoriaMetrics 集群：2 个 vminsert、2 个 vmselect、3 个 vmstorage 节点。我们想优雅地从集群中移除 `vmstorage A`。

[](https://victoriametrics.com/blog/storage-node-decommission/decommission-node-1.webp)

下图示意当前集群拓扑与数据分布：

```
                     ┌───────────┐        ┌───────────┐
   写入 ────────────▶│ vminsert  │        │ vminsert  │
                     │    #1     │        │    #2     │
                     └─────┬─────┘        └─────┬─────┘
                           │                    │
              ┌────────────┼────────────────────┤
              │            │                    │
        ┌─────▼─────┐ ┌────▼──────┐      ┌──────▼────┐
        │vmstorage A│ │vmstorage B│      │vmstorage C│   ← 各持有 1/3 的数据
        │  1/3 数据 │ │  1/3 数据 │      │  1/3 数据 │
        └─────┬─────┘ └─────┬─────┘      └─────┬─────┘
              │             │                  │
              └─────────────┼──────────────────┘
                            │
                     ┌──────▼──────┐      ┌────────────┐
                     │  vmselect   │─ ─ ─▶│  vmselect  │
                     │     #1      │      │     #2     │
                     └─────────────┘      └────────────┘
                            │
                            ▼
                        查询请求
```

### **方案一**

[](https://victoriametrics.com/blog/storage-node-decommission/decommission-node-2.webp)

1. 从 vminsert 的节点列表中移除 `vmstorage A`
2. 等待一个 retention 周期
3. 从集群中移除 `vmstorage A`

**注意**：请预期现有 vmstorage 节点（`vmstorage B` 与 `vmstorage C`）的资源占用会升高，因为它们现在需要处理全部入向数据。

**优点**：实现简单

**缺点**：你可能需要等待很长时间

```
   时间轴 →

   T0                     T0 + retention              结束
    │                           │                      │
    ▼                           ▼                      ▼
 ┌──────────────────┐    ┌──────────────────┐   ┌──────────────────┐
 │ 从 vminsert 移除 │    │ A 上不再有新写入 │   │ 从集群移除 A     │
 │ vmstorage A      │    │ 旧数据按 retention│   │ 此时 A 已无有效  │
 │                  │    │ 逐步过期清理     │   │ 数据，删除安全   │
 └──────────────────┘    └──────────────────┘   └──────────────────┘
        │                        │
        └── 期间 B/C 承担全部 ────┘
            入向写入负载
```

### **方案二**

[](https://victoriametrics.com/blog/storage-node-decommission/decommission-node-3.webp)

1. 从 vminsert 的节点列表中移除 `vmstorage A`（与方案一相同）。
2. 搭一个专用的 vmselect 节点，让它只知道我们想移除的那个 vmstorage 节点（vmstorage A）。我们需要这个 vmselect 节点来把数据从 vmstorage A 迁移到集群中的其他 vmstorage 节点。
3. 使用 [vmctl 原生导入/导出](https://docs.victoriametrics.com/victoriametrics/vmctl/victoriametrics/)从面向 `vmstorage A` 的 vmselect 读取数据，并把数据写回 vminsert 节点。4. 这个过程会产生重复数据。
4. 在 vmselect 节点上开启[去重](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#deduplication)。
5. 从集群中移除 `vmstorage A`。

**注意**：请预期现有节点（`vmstorage B` 与 `vmstorage C`）的资源占用会升高，因为它们现在需要处理全部入向数据。

**优点**：下线 vmstorage 节点更快。

**缺点**：过程比方案一复杂。如果要迁移数百 GB（或更多）数据，vmctl 的导入/导出过程可能需要调优。

*提示*：[downsampling](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#downsampling) 能减少集群中的数据量；经过 downsampling 之后，vmctl 迁移需要传输的数据更少、耗时更短。

下图示意方案二的数据迁移路径：

```
                        ┌──────────────────────────────────────┐
                        │            集群（迁移后）            │
                        │  ┌───────────┐      ┌───────────┐    │
   ① 从 vminsert 移除 A │  │vmstorage B│      │vmstorage C│    │
      （停止新写入）    │  │  (含 A 的 │      │  (含 A 的 │    │
                        │  │   历史数据)│      │  历史数据) │    │
                        │  └─────▲─────┘      └─────▲─────┘    │
                        │        │                  │          │
                        │     ┌──┴──────────────────┴──┐       │
                        │     │       vminsert         │       │
                        │     └──────────▲─────────────┘       │
                        └────────────────┼─────────────────────┘
                                         │ ③ 写回（会产生重复）
                                         │
                     ┌───────────────────┴───────────────────┐
                     │               vmctl                   │
                     │      native export → native import    │
                     └───────────────────▲───────────────────┘
                                         │ ③ 读取
                              ┌──────────┴──────────┐
                              │ 专用 vmselect       │
                              │ 仅配置 vmstorage A  │
                              └──────────▲──────────┘
                                         │
                              ┌──────────┴──────────┐
                              │     vmstorage A     │  ← ②预先搭建
                              │     （待下线）      │
                              └─────────────────────┘

   ④ 在 vmselect 上开去重，消除 ③ 产生的重复 sample
   ⑤ 数据迁移完成后，从集群中彻底移除 vmstorage A
```

我们相信这些内容对你有帮助！

欢迎在下方提交评论，告诉我们你的实践情况，或提出任何问题。

---

## 总结

**关键结论**

- 2 个 vminsert、2 个 vmselect、3 个 vmstorage 节点
- 1. 从 vminsert 的节点列表中移除 vmstorage A 2. 等待一个 retention 周期 3. 从集群中移除 vmstorage A
- 2. 搭一个专用的 vmselect 节点，让它只知道我们想移除的那个 vmstorage 节点（vmstorage A）

**行文脉络**

- **问题**
- **示例部署**

*（本段由正文结构与核心要点自动整理。）*
