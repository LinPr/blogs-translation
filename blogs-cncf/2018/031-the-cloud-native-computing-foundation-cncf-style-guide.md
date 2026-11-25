# 云原生计算基金会（CNCF）风格指南

> 原文标题：The Cloud Native Computing Foundation (CNCF) style guide
> 原文链接：https://www.cncf.io/blog/2018/09/04/the-cloud-native-computing-foundation-cncf-style-guide/
> 发布日期：2018-09-04
> 原文作者：Dee Kumar

---

## 核心要点

- CNCF 在这份指南里定下的核心一条是：面向所有 CNCF 线上与印刷出版物的规范写法为「open source」与「cloud native」，**不加连字符**。
- 依据是语义而非词典：Merriam-Webster 把「open-source」列为形容词，Chicago Manual of Style 建议「名词+形容词」作定语时加连字符，但 CNCF 认为「cloud native technology」「open source project」里整个短语已作名词使用，不构成需要连字符的复合形容词。
- 大小写规则：两个词都应小写，除非出现在组织名中（如 Cloud Native Computing Foundation、Open Source Initiative）；句首与标题仍按标准大小写规则处理。
- 当时 CNCF 托管 26 个项目，每个项目有自己的大小写写法，不能一概而论。
- 项目与计划的 logo 在 cncf/artwork 仓库，提供 3 种格式（PNG/SVG/AI）× 3 种版式（horizontal/stacked/icon）× 3 种版本（color/black/white），多数 logo 因此至少有 27 个文件。
- 2024 年该指南已迁移，官方指向 GitHub 上的最新版。

## 导读

这篇短，但它回答的是一个会出现在每一次对外沟通里的具体问题：写「cloud native」还是「cloud-native」。CNCF 的选择是不加连字符，并把判断依据讲得很清楚——不是因为词典这么写，而是因为在这两个短语里整体已经当名词用，加连字符反而割裂了语义。除此之外，这篇还顺手给出三条工程上的配套约定：小写规则、项目名各自的大小写、以及 logo 资产的命名与格式矩阵。读完你能直接判断自己文档里那几十处写法要不要改，也能理解为什么 CNCF 仓库里一个 logo 会有二十多个文件。

---

**\*2024 更新**：请参阅 [GitHub 上的最新版风格指南](https://github.com/cncf/foundation/blob/master/style-guide.md)。

风格指南用来为你所创作的内容确立语气与格调。风格指南的内容可以包括 logo、字体、颜色与文本。它确立一致的格式，为写作设定标准。这些是指导原则而非硬性规则。风格指南是贯穿各类沟通渠道时使用的工具。

在线上与印刷媒体中，「cloud native」与「open source」这两个短语，加连字符和不加连字符的写法都存在。Merriam-Webster 把该短语列为「open-source」，作形容词；Chicago Manual of Style 则建议，当「名词 + 形容词」构成的复合词放在名词前作定语时要加连字符。

但「cloud native technology」与其含义结合得太紧，整个短语实际上充当一个名词。「open source project」同理。按这个逻辑，「cloud native」与「open source」不是需要加连字符的复合形容词。因此，此后 CNCF 所有线上与印刷出版物，我们都将「open source」与「cloud native」确立为规范写法。

这两个词应小写，除非它们出现在组织名称中，例如 Cloud Native Computing Foundation 与 Open Source Initiative。句首与标题仍适用标准的大小写规则。

> 💡 **译注**：这一条对中文写作者的实际影响是「别提笔就加连字符」。中文正文里出现这两个词时，正确形式是 `cloud native`、`open source`，不要写成 `cloud-native`、`open-source`。但要注意指南自身的适用范围：它约束的是 CNCF 的出版物，而不是某个项目的代码标识符。所以你会看到仓库名、环境变量、API 字段里仍然使用连字符（例如 `cloud-native` 作为目录名），这并不违反风格指南——标识符遵循的是代码规范，正文遵循的是文字规范。判断方法是问自己：这个词是给读者读的句子，还是被程序解析的字符串。

**CNCF 项目名称的大小写**：CNCF 当时托管 26 个项目，每个项目有自己的大小写写法。你可以在 <https://www.cncf.io/projects/> 查看这些项目。

所有 CNCF 托管项目与计划的 **logo** 都可在 <https://github.com/cncf/artwork/> 获取。我们准备了三类格式（PNG/SVG/AI）、三种版式——horizontal（也叫横版）、stacked（更接近方形）、icon（不含名称的方形图标），以及三种版本（color/black/white）。所以多数 logo 至少有 27 个版本。

你可以在 <https://github.com/cncf/foundation/blob/master/style-guide.md> 查看 CNCF 风格指南。我们很高兴与社区分享这份指南。欢迎就 CNCF 风格指南提出反馈，联系方式：info@cncf.io。

## 总结

- 结论只有一条：正文里写 `cloud native`、`open source`，不加连字符，且两个词都小写。
- 这条规则的边界是「出版物正文」，不覆盖代码标识符、仓库名与配置字段；在这些地方连字符照旧。
- 组织名例外：Cloud Native Computing Foundation、Open Source Initiative 保持原有大小写。
- 项目名不能套用统一规则——26 个项目各有各的写法（例如 etcd 全小写、gRPC 有特定大小写），引用前应去项目官网核对，而不是凭感觉写。
- 引用 logo 时优先用 SVG（可无损缩放）与 color 版；深色背景下才用 white 版，否则在浅色页面上 white 版会看不见。
