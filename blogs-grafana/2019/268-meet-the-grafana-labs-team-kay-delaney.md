# 认识 Grafana Labs 团队：Kay Delaney

> 原文标题：Meet the Grafana Labs Team: Kay Delaney
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-kay-delaney/
> 发布日期：2019-09-27

---

## 核心要点

- Kay Delaney 是 Grafana Labs 的全栈工程师，主要工作对象是 Explore（Grafana 的临时查询界面），偶尔也改 Grafana 的其他部分。
- 除了 Grafana，她给 Slate 和 DefinitelyTyped 贡献过一些 bug 修复级别的代码。
- 她在爱尔兰戈尔韦（Galway）远程办公，只有 GitHub 账号 `kaydelaney`，没有 Twitter。
- 最近入手了一块 Raspberry Pi 4，打算把它做成「一体化家庭娱乐中心」，但还没抽出时间。
- 编码时几乎总是放音乐，但避开有歌词的曲目，偏好 house 这类节奏规整的电子乐或 Brian Eno、吉村弘这类氛围音乐。
- 代码风格对空格（spaces）有轻微偏好；最能让她进入状态的方式就是听音乐。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，访谈对象是全栈工程师 Kay Delaney。问答本身是生活化的（冰淇淋口味、在追哪部剧、超能力想要什么），但有几个回答能拼出这个团队的工作方式：主攻 Explore 说明她直接面对「用户在 Grafana 里临时查数据」这条最高频的动线；远程在爱尔兰、只用 GitHub 沟通，说明这个团队的分工天然是异步的；而「用节奏规整、无歌词的音乐来专注」也算是全栈工程师的常见共识。读完你能知道该在哪儿找到她、她负责哪块界面，以及这个团队招的是什么样的人。

---

随着 Grafana Labs 不断壮大，我们希望让你认识那些正在打造你所用功能的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Kay！

**姓名：** Kay Delaney

```
    Grafana Labs Software Engineer Kay Delaney
```

**当前所在地/时区：** 我现在住在爱尔兰的戈尔韦（Galway），我人生大部分时间都在这里度过。

**你在 Grafana Labs 做什么？** 我是全栈工程师，大部分时间在做 [Explore](https://grafana.com/docs/features/explore/?pg=meet-the-grafana-labs-team-kay-delaney&plcmt=in-text)，不过偶尔也会做 Grafana 的其他部分。

**你参与哪些开源项目？** 除了 Grafana，我也给 Slate 和 [DefinitelyTyped](https://github.com/DefinitelyTyped/DefinitelyTyped) 贡献过一点东西。没什么特别有意思的，都是 bug 修复之类的，但能参与别的开源项目总归是件好事！

> 💡 **译注**：Explore 是 Grafana 里专门用来「临时查一查」的界面，与 dashboard 相对——后者是长期存在、面向团队共享的固定视图，前者是一次性的探索动线，查询不落盘、用完即走。它同时要接 Prometheus（PromQL）、Loki（LogQL）、Elasticsearch 等多种数据源，并支持 Split view 并排对比，所以是 Grafana 里逻辑最复杂、也最容易被用户感知到快慢的一块界面。把它交给一名全栈工程师，意味着前后端的性能瓶颈都要自己想清楚。

**你的 GitHub 和 Twitter 账号是什么？** 没有 Twitter，不过在 GitHub 上可以找到我：[kaydelaney](https://github.com/kaydelaney)。

**你空闲时间喜欢做什么？** 看心情，但通常是在听音乐、和朋友一起看电影，或者玩点老游戏。

**你最喜欢的新玩意儿或科技玩具是什么？** 我最近弄到了一块 Raspberry Pi 4，希望把它搭成一个一体化的家庭娱乐中心。就差找出时间了……

**你喜欢在安静中写代码，还是戴着耳机听音乐/环境音，或者周围有人在说话？** 我几乎总是在放音乐的状态下写代码，但我觉得有歌词的东西有点分心，所以一般只听节奏规整的音乐，比如 house，或者像 Brian Eno、吉村弘（Hiroshi Yoshimura）那样的氛围音乐。

**写代码时你会做什么来进入「心流」？** 听音乐！

**最喜欢的冰淇淋口味？** 草莓！或者开心果……

**你最近一口气追完的是什么？** 我不太爱刷剧，不过最近在（慢慢地）看《继承之战》（*Succession*）第二季。

**空格还是制表符？** 我不太挑，但我觉得我对空格有一点点偏好。

**你希望拥有（或者已经拥有）什么超级能力？** 我一直觉得瞬移或者跟时间相关的能力很酷。能停下时间、想睡多久睡多久，那就太好了。

## 总结

- 这篇没有技术结论，价值在「人」：Grafana 的 Explore 由一名全栈工程师主责，说明这个界面横跨查询后端与前端渲染两端。
- 团队分布是彻底的远程异步：人在爱尔兰戈尔韦，对外只有 GitHub 一个入口，协作靠 PR 与 issue 而不是会议。
- 她给 DefinitelyTyped 提交 bug 修复这件事，侧面说明 Grafana 前端是 TypeScript 技术栈——DefinitelyTyped 正是社区维护的 TS 类型定义仓库。
- 想找她的工作成果，直接看 Grafana 仓库里 Explore 相关的改动，以及 GitHub 账号 `kaydelaney`。
