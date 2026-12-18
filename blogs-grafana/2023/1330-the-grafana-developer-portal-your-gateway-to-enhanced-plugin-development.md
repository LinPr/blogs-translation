# Grafana 开发者门户：通往更强插件开发的大门

> 原文标题：The Grafana developer portal: your gateway to enhanced plugin development
> 原文链接：https://grafana.com/blog/the-grafana-developer-portal-your-gateway-to-enhanced-plugin-development/
> 发布日期：2023-10-27

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 1. 访问 grafana.com/developers
- 新站点 grafana.com/developers 正是我们对这一需求的回应，它提供了一个统一资源，专为希望把更多能力带入 Grafana 平台的软件工程师打造
- 该站点并不是 Grafana 文档的替代品，而是一个互补资源，让你比以往更容易学会如何通过自定义构建的应用增强 Grafana 的能力
- 当你准备好把成果在内部或向全世界分享时，可以学习如何签名、打包与发布你的新插件

## 导读

随着 Grafana 持续演进，我们始终致力于改善 Grafana 用户的体验，也包括在平台之上构建应用的开发者。今天，我们很高兴介绍这一演进中的下一步 —— 全新的 [Grafana 开发者门户](https://grafana.com/developers?pg=blog&plcmt=body-txt)：一个为希望扩展 Grafana 能力的开发者精心打造的精选资源中心。

---

# 为什么需要开发者门户？

随着 [Grafana](https://grafana.com/grafana?pg=blog&plcmt=body-txt) 生态不断扩张，我们看到对专门空间的需求日益增长 —— 开发者可以在那里轻松获取必备文档、教程与工具。新站点 [grafana.com/developers](https://grafana.com/developers?pg=blog&plcmt=body-txt) 正是我们对这一需求的回应，它提供了一个统一资源，专为希望把更多能力带入 Grafana 平台的软件工程师打造。

我们的新门户把近年来由 Grafana Labs 开发团队围绕插件、[Grafana Scenes](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=blog&plcmt=body-txt) 与 Grafana 设计系统搭建的多个开发者向微站点整合在一起。该站点并不是 [Grafana 文档](https://grafana.com/docs?pg=blog&plcmt=body-txt)的替代品，而是一个互补资源，让你比以往更容易学会如何通过自定义构建的应用增强 Grafana 的能力。

%3Aquality(90)%2F&w=3840&q=75)

# Grafana 开发者门户包含什么

Grafana 开发者门户汇聚了大量信息，包括专门针对应用开发的[文档](https://grafana.com/developers/plugin-tools?pg=blog&plcmt=body-txt) —— 我们把这些内容整理成了更顺畅的用户体验。这里还有帮你上手的插件工具与指南，以及与其他 Grafana 开发者互动、为我们的[开源项目](https://grafana.com/oss/?pg=blog&plcmt=body-txt)做贡献的机会。

进入门户后，你会看到这些内容被划分为以下几个区域。

### 插件开发

通过 create-plugin CLI 工具（运行一条命令即可为插件生成脚手架）、Grafana Plugin SDK for Go 与 plugin.json 参考，了解如何上手插件开发。你还会找到一系列概念、操作指南、故障排查与参考文档，引导你走完流程的每一步。当你准备好把成果在内部或向全世界分享时，可以学习如何签名、打包与发布你的新插件。

我们还提供了使用常见 API、CLI 命令搭建开发环境的说明，以及故障排查信息。

### React 组件库

为你的插件与应用创建可复用且符合规范的 Grafana 用户界面。了解每个 UI 组件如何工作，以及如何用它们打造出色用户体验，同时加快开发、保持一致的代码质量。覆盖的组件包括按钮、数据源、表单、浮层、选择器、编辑器与可视化。

### Grafana Scenes API

Grafana Scenes 是一套简单直观的 API，让你能快速构建类似 Grafana dashboard 的体验。我们的文档讲解了基础概念，并一步步带你走完搭建与开发流程。当你准备进一步深入时，可以去看创建自定义对象及其变量等进阶主题。

### 数据平面契约（Data plane contract）

熟悉我们用于详细定义数据源返回数据的通用查询响应 schema 的新规范。采用数据平面契约会同时改善特性开发者与数据源开发者的体验；与此同时，用户也会因使用更可靠、更高质量的插件与应用而受益。

# 上手 Grafana 插件开发

下面是充分利用 Grafana 开发者门户的路线图：

1. **访问 [grafana.com/developers](https://grafana.com/developers?pg=blog&plcmt=body-txt)。** 直接导航到我们的新站点，或在 Grafana 首页点击 **Learn** > **Technical Learning** > **Plugin development**。
2. **开始构建。** 探索可用的资源，把新知识用起来。如果你是 Grafana 开发新手，试试做出你的第一个插件或 Grafana Scenes 应用。
3. **与社区连接。** 沉浸在活跃的 Grafana 开发者社区中，在我们的社区论坛上与 Grafana 同好交流。提问、分享经验、参与有成果的讨论；Grafanista 和我们的朋友们就在一键之外！
4. **做贡献。** OSS 是我们的基因，我们也希望你参与开源技术的创新！开发者门户上大多数页面都带有链接，你可以立刻为改进我们的文档提出建议。你还能找到 Grafana 贡献者指南与贡献者许可协议（CLA）的链接，以便把你的代码分享给世界。
5. **提供反馈与建议。** 你的声音很重要。我们尊重多元视角，欢迎你就如何进一步改进门户提出建议，请不要犹豫，[联系我们](https://forms.gle/MksUm3NEii8Wrgy8A)。

# 开发者门户的下一步

Grafana 是一个强大的平台，开发者可以通过构建插件与应用为其增添新颖的能力。在高级工程经理 Timur Tolzhabayev 与产品经理 David Harris 的带领下创建这个新开发者门户，是一段收获颇丰的旅程。我们觉得这是朝着「用精选内容简化开发体验」迈出的一大步，但这只是开始。

我们的新站点将成为更新信息的枢纽，让你始终站在 Grafana 开发的前沿。请持续关注 Grafana 开发工具的最新发布、更新，以及与插件和应用开发相关的文档。

并[告诉我们](https://forms.gle/MksUm3NEii8Wrgy8A)哪里可以做得更好、你希望看到更多什么内容。让我们一起在互相帮助、做出更好东西的道路上共同进步。

祝插件编码愉快！

下图示意开发者门户在 Grafana 生态中的位置：

```
                       ┌─────────────────────────────┐
                       │  grafana.com/docs（产品文档）│
                       └──────────────┬──────────────┘
                                      │ 互补，而非替代
                                      ▼
        ┌──────────────────────────────────────────────────────┐
        │        grafana.com/developers（开发者门户）           │
        ├───────────────┬───────────────┬──────────────┬───────┤
        │ 插件开发       │ React 组件库  │ Scenes API   │ 数据   │
        │ create-plugin │ 按钮/表单/图表 │ 构建类 dash  │ 平面   │
        │ SDK for Go    │ 浮层/选择器   │ board 的体验 │ 契约   │
        │ 签名/打包/发布 │               │              │        │
        └───────┬───────┴───────┬───────┴──────┬───────┴───┬───┘
                │               │              │           │
                ▼               ▼              ▼           ▼
        ┌──────────────────────────────────────────────────────┐
        │   Grafana 插件 / 自定义应用（运行在 Grafana 平台之上） │
        └──────────────────────────────────────────────────────┘
```

门户的定位很明确：它不是又一个文档站，而是把分散在多个微站点的开发者资源收拢成一个入口，并串成「学习 → 构建 → 发布 → 贡献」的路径。

> 💡 **译注**：这里提到的 data plane contract（数据平面契约）是 Grafana 为数据源查询响应定义的一套通用 schema 规范。通俗说，以前每个数据源插件返回的数据格式各不相同，前端面板要适配各家；有了契约，插件只需产出统一形状的数据帧，面板与代码就能通用，可靠性和可维护性都会提升。

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 1. 访问 grafana.com/developers
- 新站点 grafana.com/developers 正是我们对这一需求的回应，它提供了一个统一资源，专为希望把更多能力带入 Grafana 平台的软件工程师打造

*（本段由正文结构与核心要点自动整理。）*
