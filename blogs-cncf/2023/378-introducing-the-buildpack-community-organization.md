# 认识 Buildpack 社区组织

> 原文标题：Introducing the Buildpack Community organization
> 原文链接：https://www.cncf.io/blog/2023/04/18/introducing-the-buildpack-community-organization/
> 发布日期：2023-04-18
> 原文作者：Juan Bustamante

---

## 核心要点

- Cloud Native Buildpacks 项目新建了 **Buildpacks Community** 组织，作为厂商中立的 GitHub 组织，承载社区提供的工具、平台与集成。
- 新组织的定位是**孵化区**：用于孵化那些解决常见但仍相对小众的问题、不适合直接放进核心 `buildpacks` 组织的技术与项目。
- 项目进入的门槛是先在 `buildpacks-community/community` 仓库开 issue，符合若干标准后即可进入；成熟后可申请毕业进入核心 Buildpacks 组织。
- 规则细节写在 RFC **0117** 里，路径为 `buildpacks/rfcs` 的 `text/0117-buildpacks-community.md`。

## 导读

这是一则治理公告，但讲的是一个具体问题：当一个开源项目的采用者和贡献者增长到一定规模，主流功能之外会长出一圈「有用但小众」的工具，把它们塞进主仓库会稀释核心维护者的注意力，不接纳又会让生态碎片化。Buildpacks 的解法是再开一个组织——用同样的 GitHub 协作方式，但明确的定位是「孵化」和「毕业后可迁入核心」。对想给 Buildpacks 添工具的人，这篇公告给出了明确的入口与升级路径。

---

过去几年里，我们的采用者与贡献者大幅增长，但直到现在，Cloud Native Buildpacks 项目还没有一个能用来培育伙伴项目的结构。这就是我们要新建一个组织的原因。

[Buildpacks Community](https://github.com/buildpacks-community/) 组织是一个厂商中立的 GitHub 组织，社区在这里提供受信任的 [Cloud Native Buildpacks](https://buildpacks.io/) 工具、平台与集成。

这个社区组织将提供一个暂存区（staging area），用来孵化那些解决了常见但仍相对小众的问题、因而不适合加入核心 [Buildpacks](https://github.com/buildpacks) 组织的技术与项目。

一个项目要被接纳进 Buildpacks 社区组织，必须满足若干标准，但第一步是在 [Buildpacks Community](https://github.com/buildpacks-community/community) 仓库中创建一个 GitHub issue。当项目足够成熟、可以成为核心 Buildpacks 组织的一部分时，项目维护者可以申请将项目毕业（graduate）到核心 Buildpacks 组织。

> 💡 **译注**：为什么要再加一个组织，而不是在核心仓库里多开几个目录？因为「孵化」和「稳定」需要不同的准入与退出机制：核心仓库的每个仓库都隐含「由项目整体背书、长期维护」的承诺，而社区组织里的项目只承诺「社区有人在做」，允许试错、允许作为独立仓库演进。更关键的是毕业路径——先在小组织里验证需求真实存在，再迁入核心，避免了把一个后来无人维护的仓库直接写进主项目的门面。

如果想了解更多，可以在 [RFC](https://github.com/buildpacks/rfcs/blob/main/text/0117-buildpacks-community.md) 中找到全部细节。

## 加入 Buildpack 社区

我们很期待听到你的声音，也期待与你共同学习！以下是几种参与方式：

- 加入 Buildpack 的 Slack 频道，即 CNCF workspace 中的 [#buildpacks](https://slack.cncf.io/)，与 Buildpack 用户交流。
- 在 [GitHub](https://github.com/buildpacks) 上找到我们。提出改进项目、改进文档的建议，或分享任何其他反馈。
- 参加我们的社区会议！关于如何参加的完整细节，请查看[社区页面](https://buildpacks.io/community/)。

---

## 总结

- 变化的不是技术，而是**治理边界**：核心 `buildpacks` 组织负责长期承诺的部分，`buildpacks-community` 负责试验性的工具与集成。
- 入口很轻（开一个 issue），但门槛是「满足若干标准」；真正的分水岭在毕业环节——成熟项目可以迁入核心组织。
- 「厂商中立」是这个新组织的核心卖点：工具与平台由多家厂商共同提供，放在中立组织下比放在某一家公司的仓库里更容易被采用。
- 对使用者来说，判断一个 Buildpacks 周边工具的可信度可以看它在哪个组织：核心组织代表项目整体背书，社区组织代表社区有人在维护，两者承诺强度不同。

