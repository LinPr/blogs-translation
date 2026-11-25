# 如何在 Grafana 中可视化工作流与业务流程：Graphviz panel 介绍

> 原文标题：How to visualize workflows and business processes in Grafana: Introducing the Graphviz panel
> 原文链接：https://grafana.com/blog/how-to-visualize-workflows-and-business-processes-in-grafana-introducing-the-graphviz-panel/
> 发布日期：2026-08-11

---


## 核心要点

- DOT 自上世纪 80 年代末就存在了，它包括
- 1. Builder 模式：点击添加节点与边，完全不用写代码
- 2. Code 模式：直接写 DOT，拥有完全控制，包括 ${service} 这样的 dashboard 变量，让一张图能按环境切换
- 3. Query 模式：数据驱动的模式，查询结果中的某一列返回 DOT 字符串，于是图本身由你的数据生成
- 四种布局引擎，面向不同用例：dot 用于层级化的自上而下（或从左到右）流向，neato 与 fdp 用于自我有机排布的高度互联网络，circo 用于环形/放射状关系

## 导读

就这样。你不必摆放任何一个方框，也不必画任何一条箭头。Graphviz 读取那段描述，然后替你完成布局——处理间距、对齐与箭头走线。如果你重命名一个节点、增加一个分支，或者在中间插入一个步骤，布局会自动重排。这就是它的魔法所在：图的布局是从代码自动推导出来的。（全文分 1 个小节展开。）

---

DOT 自上世纪 80 年代末就存在了，它包括：

- **四种布局引擎**，面向不同用例：`dot` 用于层级化的自上而下（或从左到右）流向，`neato` 与 `fdp` 用于自我有机排布的高度互联网络，`circo` 用于环形/放射状关系。
- **丰富的节点与边样式**，包括形状、颜色、类 HTML 标签、record 结构，以及用于分组的 cluster/subgraph。
- **rank 方向控制**（自上而下、从左到右等），于是同一张图能以最易读的方向流动。

而对 Grafana 来说最重要的一点是：**这个 panel 把你的实时数据绑定到那张图上。**

### 使用 Graphviz 的三种方式

Graphviz panel 在你所在的任何位置与你相遇，主要有三种访问方式：

1. **Builder 模式**：点击添加节点与边，完全不用写代码。非常适合第一次草图。
2. **Code 模式**：直接写 DOT，拥有完全控制，包括 `${service}` 这样的 dashboard 变量，让一张图能按环境切换。
3. **Query 模式**：数据驱动的模式，查询结果中的某一列返回 DOT 字符串，于是图本身由你的数据生成。基础设施即代码、服务注册表与依赖图基本可以自己把自己画出来。

而且因为 DOT 是众所周知的语言，[Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=how-to-visualize-workflows-and-business-processes-in-grafana-introducing-the-graphviz-panel&plcmt=in-text) 在理解和执行相关命令上已有扎实基础。你可以用自然语言描述想要的流程，让 Assistant 来写 DOT，于是一步就能从白板走到 dashboard。

来看一些例子，了解你实际能可视化什么。

## Grafana 中 Graphviz 的示例图类型

### 图类型 1：支付流程

**适合谁：** 金融服务与电子商务团队，或者任何有多步骤交易管线的团队。

这是那张"看见你的业务"的图。它是一个从左到右的流程，展示一笔支付如何穿过你的系统，每个节点的颜色反映该步骤的健康度：绿色代表健康，黄色表示已出现性能问题的早期迹象，橙色表示某个队列正在积压。一眼就能让运维负责人看清钱卡在哪里。


```
digraph payment_flow {
  rankdir=LR;
  bgcolor="transparent";
  node [shape=box style="rounded,filled" fontname="Inter" fontcolor="white" penwidth=0];
  edge [color="#8e8e8e" fontname="Inter" fontsize=10 fontcolor="#c7c7c7"];

  Checkout     [label="Checkout\n1,240 tx/min"       fillcolor="#73BF69"];
  Authorize    [label="Authorization\n99.2% success"  fillcolor="#73BF69"];
  Fraud        [label="Fraud Check\np95 420ms"         fillcolor="#FADE2A"];
  Settlement   [label="Settlement\n1,180 tx/min"       fillcolor="#73BF69"];
  Payout       [label="Payout\nclearing"               fillcolor="#73BF69"];
  Review       [label="Manual Review\n8 queued"        fillcolor="#FF9830"];

  Checkout -> Authorize [label="1.2k/min"];
  Authorize -> Fraud    [label="99.4%"];
  Fraud -> Settlement   [label="99.4%"];
  Fraud -> Review       [label="0.6%" color="#FF9830"];
  Settlement -> Payout;
}
```

下面是一张 `payment flow` 图，使用 Graphviz panel、`dot` 引擎、从左到右的 rank 方向。这里的颜色是写死的，以便你看出思路；但在真实 panel 里，每个节点的 `fillcolor` 由某个指标（如成功率、延迟或队列深度）的阈值驱动，于是流程图会随状况变化而重新着色。边的标签携带实时吞吐量。

下图示意上面这段 DOT 生成的支付流程结构：

```
  ┌──────────┐   ┌───────────────┐   ┌────────────┐   ┌────────────┐   ┌────────┐
  │Checkout  │──▶│Authorization  │──▶│Fraud Check │──▶│Settlement  │──▶│ Payout │
  │1,240 tx/ │   │99.2% success  │   │p95 420ms   │   │1,180 tx/min│   │clearing│
  │min       │   │               │   │  （黄色）  │   │            │   │        │
  └──────────┘   └───────────────┘   └─────┬──────┘   └────────────┘   └────────┘
       ✔ 绿           ✔ 绿                  │ 0.6%
                                            ▼
                                     ┌──────────────┐
                                     │Manual Review │
                                     │8 queued（橙）│
                                     └──────────────┘

  边标签：1.2k/min → 99.4% → 99.4% ／ 0.6% 分流到人工审核
  真实 panel：fillcolor 由指标阈值驱动，而非写死
```

> 💡 **译注**：Graphviz panel 的价值不只在"能画图"，而在于它把三种模式对齐到了三种成熟度的工作方式上——**Builder 模式**给人第一次草图（不用写代码）、**Code 模式**给需要精细控制与变量化的人（`${service}` 这类 dashboard 变量让同一张图按环境切换）、**Query 模式**则是真正的分水岭：**一行查询返回 DOT 字符串，图由数据生成**。这意味着当服务注册表或 IaC 变化时，图会自动跟着变，不需要人工同步——这解决了架构图最大的实际问题（几乎所有的架构图在画完的第二天就过期了）。几个值得记住的技术点：① **`rankdir=LR`** 控制流向（`LR` 左到右、`TB` 上到下），层级流程（如流水线）通常用 `TB`，业务流程用 `LR` 更符合阅读习惯。② **四种引擎的取舍**：`dot` 适合有明确层级的 DAG（支付流程、CI 流水线），`neato`/`fdp` 适合没有天然层级、靠物理模型自我排布的网络拓扑，`circo` 适合环状关系。选错引擎图会显得很乱，这是最常见的踩坑。③ 颜色驱动是这套方案的灵魂：把 `fillcolor` 绑到指标阈值上（绿/黄/橙对应健康/早期劣化/积压），于是这张图从"架构示意"变成"业务健康视图"——运维负责人不需要读指标，只看得见"钱卡在哪个环节"。④ 节点 label 里用 `\n` 换行承载两行信息（如 `Checkout` + `1,240 tx/min`），是让节点同时表达"是什么"和"现在怎么样"的常用手法。

---

## 总结

**关键结论**

- DOT 自上世纪 80 年代末就存在了，它包括
- 1. Builder 模式：点击添加节点与边，完全不用写代码
- 2. Code 模式：直接写 DOT，拥有完全控制，包括 ${service} 这样的 dashboard 变量，让一张图能按环境切换

**行文脉络**

- Grafana 中 Graphviz 的示例图类型

*（本段由正文结构与核心要点自动整理。）*
