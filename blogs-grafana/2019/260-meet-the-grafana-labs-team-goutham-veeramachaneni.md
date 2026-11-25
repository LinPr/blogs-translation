# 认识 Grafana Labs 团队：Goutham Veeramachaneni

> 原文标题：Meet the Grafana Labs Team: Goutham Veeramachaneni
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-goutham-veeramachaneni/
> 发布日期：2019-09-14

---

## 核心要点

- Goutham Veeramachaneni 是 Grafana Labs 后端团队的软件工程师，主要写 [Cortex](https://github.com/cortexproject/cortex) 与 [Loki](https://github.com/grafana/loki)。
- 他的岗位有个不常见的安排：公司把「给 [Prometheus](https://github.com/prometheus) 上游提交代码」算进本职工作时间，而不只当业余贡献。
- 当时他的工作重心是 Cortex 的可扩展性与易用性——这两点恰好是后来 Cortex 走向 Grafana Mimir 时被反复强调的同一组命题。
- 他在印度的 Visakhapatnam 远程工作，时区 +5:30 GMT，每天沿海岸骑 35 公里。
- 他接触长途骑行很晚：16 个月前才开始骑车，之后就在欧洲完成了 1500 公里 bike-packing（柏林→斯德哥尔摩、布拉格→德累斯顿），其中 700 公里是独自骑完的。

## 导读

这是 Grafana Labs 2019 年「周五团队介绍」系列中的一篇，篇幅很短，形式是一组固定问答。它不提供技术方案，但给出两个有用的侧面信息：一是这家公司在 2019 年如何组织开源贡献——把 Prometheus 上游工作纳入工程师的正式职责；二是当时的重点产品线是 Cortex 与 Loki，以及团队对 Cortex 的具体诉求是「scale 与易用」。读完你能对 Cortex 向 Mimir 演进之前的产品重心有个时间点上的锚，也能顺带知道这位长期维护 Prometheus / Cortex / Loki 的工程师的工作方式。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打造你在用的这些东西的团队成员。下面是本周五团队介绍的最新一篇。

## 认识 Goutham！

**姓名：** Goutham Veeramachaneni

*（图：Grafana Labs 软件工程师 Goutham Veeramachaneni）*

**当前所在地 / 时区：** 我目前在印度一个叫 Visakhapatnam 的小城市附近工作，所以是 +5:30 GMT。那里有一段很漂亮的海岸线，我每天沿着它骑 35 公里。 :)

**你在 Grafana Labs 做什么？** 我是 Grafana Labs 后端工程团队的软件工程师，做 [Cortex](https://github.com/cortexproject/cortex) 和 [Loki](https://github.com/grafana/loki)。我也会抽一些时间给 [Prometheus 项目](https://github.com/prometheus)做贡献，这部分算在我的工作里。

**你给哪些开源项目做贡献？** 主要是 Prometheus、Cortex 和 Loki。目前我的重心在 Cortex，确保它能扩展、并且好用。

**你的 GitHub 和 Twitter 账号？** GitHub: [gouthamve](https://github.com/gouthamve)，Twitter: [putadent](https://twitter.com/putadent?lang=en)。（我知道这名字很怪！但那时候我还是个孩子，而且是 Steve Jobs 的粉丝。:P）

**空闲时间你喜欢做什么？** 骑车！我通常有一个周末是长途骑行（100 公里以上），然后回来就赖在沙发上不动了。以前我会和朋友见面看电影，总之就是出门。 :) 我最近还在欧洲做了一次 1500 公里的 bike-packing（柏林到斯德哥尔摩，然后布拉格到德累斯顿），其中有 700 公里是我一个人骑的。考虑到我 16 个月前才开始骑车，这真的是一段相当特别的经历！

**你喜欢安静地写代码、戴耳机听音乐或环境音写代码，还是周围有人说话时写代码？** 我会随便放点音乐写代码，不过更喜欢用音箱外放而不是戴耳机。在自己房间里远程工作挺有帮助的。:P

**你最近一次追剧追的是什么？** 我目前正在体会 *Star Trek: The Next Gen* 的好。天哪，我真不敢相信我这么晚才开始看。

> 💡 **译注**：为什么「把上游贡献算进本职时间」这件事值得单独提一句？因为 Cortex、Loki、Prometheus 三者是**互相咬合**的：Cortex 与 Loki 都复用了 Prometheus 的指标模型与查询语言，很多问题（标签处理、PromQL 语义、remote write 协议）的根因在上游而不在下游产品里。如果公司只允许工程师修自己仓库里的 bug，下游就只能靠 workaround 绕过；把上游时间纳入职责，等于承认「修上游比在下游打补丁更便宜」。这也是 Grafana Labs 后来能持续在 Prometheus 生态里出 Maintainer 的组织前提。

## 总结

- 这篇是一次团队介绍，没有技术细节；可用的信息是「2019 年 9 月时 Grafana Labs 的后端重点是 Cortex 与 Loki」，以及 Cortex 当时被明确要求的两件事：可扩展、易用。
- 「Prometheus 上游贡献计入本职」是一条值得注意的工程组织实践：它把跨仓库的修复成本内部化，避免下游长期靠 workaround 维护。
- 文中的个人细节（Visakhapatnam、每天 35 公里、16 个月前才开始骑行、1500 公里 bike-packing）都来自本人自述，属于访谈内容，不宜当作可核实的履历数据引用。
- 时区、远程工作、外放音乐这些细节只反映个人偏好，与团队工作方式无关，不必过度解读。
