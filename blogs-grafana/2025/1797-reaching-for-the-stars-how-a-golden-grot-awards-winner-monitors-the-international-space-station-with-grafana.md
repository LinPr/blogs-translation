# 伸手摘星：一位 Golden Grot Awards 获奖者如何用 Grafana 监控国际空间站

> 原文标题：Reaching for the stars: How a Golden Grot Awards winner monitors the International Space Station with Grafana
> 原文链接：https://grafana.com/blog/reaching-for-the-stars-how-a-golden-grot-awards-winner-monitors-the-international-space-station-with-grafana/
> 发布日期：2025-07-19

---


## 核心要点

- Ruben 是 2025 Golden Grot Awards 个人组的获奖者，也是我们首位两度获奖的选手
- Dashboard 里有一个小部件，你可以输入自己的位置，然后知道空间站什么时候会飞过，这样你就能在它从 250 英里高空传来的熟悉地貌影像中看到它
- 里面有人在里面工作，带着和我一样的、成为宇航员的梦想在冒着生命危险，对吧，所以我决定把这块加进去
- 和许多小男孩一样，Ruben Fernandez 打小就梦想去太空
- 虽然最终成了工程师而不是宇航员，但他对两者的热情，让他又拿下一个获奖的 Grafana dashboard

## 导读

和许多小男孩一样，Ruben Fernandez 打小就梦想去太空。虽然最终成了工程师而不是宇航员，但他对两者的热情，让他又拿下一个获奖的 Grafana dashboard。（全文分 2 个小节展开。）

---

Ruben 是 [2025 Golden Grot Awards](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt) 个人组的获奖者，也是我们首位两度获奖的选手。这位 Dell Technologies 的首席工程师[去年曾获奖](https://grafana.com/blog/2024/05/31/monitoring-your-morning-commute-with-grafana-the-story-of-a-golden-grot-awards-winner/?pg=reaching-for-the-stars-how-a-golden-grot-awards-winner-monitors-the-international-space-station-with-grafana&plcmt=in-text)，作品是一个专注于导航他亚特兰大日常通勤的 dashboard；今年的参赛作品格局更大——大得多。

Ruben 做了一个监控[国际空间站](https://www.nasa.gov/international-space-station/)（International Space Station，ISS）的 dashboard，追踪各种实时数据并接入了实时画面，让他在人间就能重温儿时的梦想。

"我一直对太空充满热情，"Ruben 说。"我一直想当宇航员、想飞、想去太空，是 Grafana 给了我把热情和爱好结合起来的机会。"

观看下方视频直接听 Ruben 讲，或者继续阅读，了解更多关于他这个获奖 dashboard 的信息。

## 俯瞰视角

在 dashboard 顶部的一个 panel 里，Ruben 把它描述成一个"全面且可交互"的 ISS 追踪平台，"对 ISS 的当前位置、即将到来的可见过境机会、乘员信息以及飞船对接状态提供细致洞察，使其成为太空爱好者与专业人士的必备工具"。

他尤其满意的是把 ISS 实时画面和其它所有实时数据放在一起。

"我喜欢我的 dashboard，因为你有视频在展示真实的东西，可以跟我围绕它构建的 panel 做对照，"Ruben 说。"'空间站现在在哪？''正在飞过什么？''那边是白天还是黑夜？'所以你怎么把这些包装在一起，真的会让人一直待在数据前面看上好几个小时。"

Dashboard 里有一个小部件，你可以输入自己的位置，然后知道空间站什么时候会飞过，这样你就能在它从 250 英里高空传来的熟悉地貌影像中看到它。

"这让我觉得自己就在那儿，"他说。"当我看到它正在飞过的区域并认出来，'哦天，这是那个岛，这是那个国家'。而且这是真的，panel 告诉你的就是真的。是的，对我来说太空永远是个梦，所以让我觉得自己就在这个空间站上，感觉很棒。"

他甚至把站上乘员的信息也加了进去。

"有一阵子只是追踪，但后来我想到了宇航员，"Ruben 说。"不只是空间站在移动。里面有人在里面工作，带着和我一样的、成为宇航员的梦想在冒着生命危险，对吧，所以我决定把这块加进去。"

## 一位两度获奖者的感言

Ruben 是三年前作为 DevOps 工程师加入 Dell 时接触 Grafana 的。虽然他现在的工作中仍在用它，但他也作为业余爱好对 Grafana 产生了热情——无论他是想导航本地的高速公路，还是银河。

"这意义重大，"他说。"赢得这个奖，意味着我在做的事是用户喜欢的、社区喜欢的、Grafana [Labs] 喜欢的，这就是获奖最棒的地方。"

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图示意这个 ISS dashboard 的数据来源与 panel 布局：

```
      外部数据源                                              Grafana Dashboard
 ┌───────────────────────┐                          ┌──────────────────────────────────┐
 │ NASA / ISS 公开 API     │─── 当前位置(经纬度) ────▶ │ ① 说明 panel（"comprehensive…"）   │
 │  · 轨道位置            │─── 可见过境时间  ────────▶ │ ② ISS 实时视频流                  │
 │  · 过境预测            │─── 乘员名单     ────────▶ │ ③ 地理图 panel（当前所在位置）      │
 │  · 乘员信息            │─── 对接飞船状态  ───────▶ │ ④ 过境机会（输入你的位置）          │
 │  · 对接状态            │                          │ ⑤ 昼夜判断                       │
 └───────────────────────┘                          │ ⑥ 乘员信息                       │
                                                    │ ⑦ 对接状态                       │
 ┌───────────────────────┐                          └──────────────────────────────────┘
 │ ISS 视频流             │──────── 实时画面 ────────▶            ▲
 └───────────────────────┘                                       │
                                                    全部对照：视频 ←→ 数据 panel
```

> 💡 **译注**：这个 dashboard 之所以"让人看几个小时"，核心设计手法是**用真实影像给抽象数据做锚点**。单看经纬度坐标是没有体感的；但如果同一个页面上有实时视频在播，你就能立刻把"数字在跳"和"画面里正在飞过的陆地"对应起来。这是可视化设计里一个很有效的模式：**同源数据的多种表征并置，让读者自己完成交叉验证**。做基础设施监控时也可以借鉴——把指标曲线和原始日志/告警事件放在同一时间轴上。

> 💡 **译注**：注意 **ISS 数据其实都是"低频、公开、无 SLA"的第三方 API**，而不是典型的时间序列指标。这类数据接到 Grafana 里之所以能成立，靠的是两件事：一是 Grafana 对"任意数据源 + JSON/CSV/Infinity 类插件"的支持，二是**地理图（Geomap）panel** 这类非曲线可视化的存在。这也说明 Grafana 的定位不只是"指标大屏"，而是一个**通用的数据展示前端**——只要能把数据变成表或时间序列，就能画出来。

> 💡 **译注**：这篇是人物特写，没有技术细节，但有一个值得留意的点：Ruben 是**用工作中学到的工具做业余项目，然后业余项目反哺了他的职业声誉**。他是 Dell 的 principal engineer，日常在工作中用 Grafana 做 DevOps，业余做 ISS dashboard 拿了两次奖。对做可观测性的人来说，这类"把自己感兴趣的数据接进来画一画"的练习，其实是最快的 Grafana 熟练路径——因为你有内在动机去把 panel 调好。

---

## 总结

**关键结论**

- Ruben 是 2025 Golden Grot Awards 个人组的获奖者，也是我们首位两度获奖的选手
- Dashboard 里有一个小部件，你可以输入自己的位置，然后知道空间站什么时候会飞过，这样你就能在它从 250 英里高空传来的熟悉地貌影像中看到它
- 里面有人在里面工作，带着和我一样的、成为宇航员的梦想在冒着生命危险，对吧，所以我决定把这块加进去

**行文脉络**

- 俯瞰视角
- 一位两度获奖者的感言

*（本段由正文结构与核心要点自动整理。）*
