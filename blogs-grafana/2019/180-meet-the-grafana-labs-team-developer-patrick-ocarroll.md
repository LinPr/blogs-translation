# 认识 Grafana Labs 团队：开发者 Patrick O'Carroll

> 原文标题：Meet the Grafana Labs Team: Developer Patrick O’Carroll
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-developer-patrick-ocarroll/
> 发布日期：2019-04-27

---

## 核心要点

- Patrick O'Carroll 常驻斯德哥尔摩（CET 时区），在 Grafana Labs 同时做 UX/UI 设计和前端开发。
- 当时他手上的两件事：新版 drilldown links 的设计，以及一项 Grafana 样式改造 epic——从 SCSS 迁移到 emotion、把组件重新对齐到 4px 网格、清理无用变量和类。
- 他的 GitHub 账号是 [ijin08](https://github.com/Ijin08)，不用 Twitter。
- 编码习惯很朴素：需要专注时在安静环境里写代码，缩进用空格。

## 导读

这是 Grafana Labs 团队介绍系列中的一篇，形式是固定的问卷，没有技术论证。它能提供的价值是背景信息：2019 年 Grafana 前端正在做的样式体系迁移（SCSS → emotion、4px 网格）在一位开发者视角里是什么样子。读完你大致能知道当时 Grafana 的前端技术栈在往哪个方向走，以及团队里设计与开发是同一个人的职责。

---

随着 Grafana Labs 不断成长，我们希望你能认识那些正在打造你所用功能的团队成员。下面是本周的团队档案。

## 认识 Patrick！

**姓名：** Patrick O'Carroll

```
    Grafana Labs Developer Patrick O'Carroll
```

**当前所在地/时区：** 我在斯德哥尔摩，CET 时区。

**你在 Grafana Labs 做什么？** 我做 UX/UI 设计和前端开发。

**你参与哪些开源项目？** 我在给 [Grafana](https://github.com/grafana/grafana) 项目做贡献。目前手上的工作包括新版 drilldown links 的设计，以及一个 Grafana 样式相关的 epic——我们正在从 scss 迁移到 emotion，按 4px 网格重新调整组件样式，并清理掉未使用、不必要的变量和类。

> 💡 **译注**：emotion 是一个 CSS-in-JS 库，样式写在组件代码里而不是独立的 `.scss` 文件里，好处是样式和组件同生共死、不会被全局作用域污染；代价是运行时开销和调试方式都变了。文中提到的一切（drilldown links、4px 网格、清理变量）都发生在 Grafana 6.x 时期，是后来 Grafana 前端全面转向 React + emotion 的早期阶段。

**你的 GitHub 和 Twitter 账号是什么？** 我不用 Twitter。我的 GitHub 账号是 [ijin08](https://github.com/Ijin08)。

**空闲时间你喜欢做什么？** 我喜欢做饭、玩微缩战棋和游泳。但去年秋天当了父亲之后，这些爱好很多都先搁下了。

**你理想的编码环境是什么样的？** 如果我真的需要专注，我更喜欢在安静的环境里写代码。

**你是《权力的游戏》里的哪个角色？** Davos Seaworth。

**你最近一口气刷完的剧是什么？**《The Last Kingdom》。讲丹麦人和撒克逊人争夺英格兰的剧，挺好看。不过丹麦人的服装看着确实有点滑稽。

**空格还是 Tab？** 空格。

## 总结

- 这是一篇人物档案，不含技术结论；可参考的是它侧面记录的时间点——2019 年 Grafana 前端正从 SCSS 迁往 emotion。
- 4px 网格、CSS-in-JS、清理遗留变量这三件事是同时推进的，说明这是一次系统性的样式重构，而不是零散修补。
- 设计与前端开发由同一人负责，是当时小团队的典型分工方式。
