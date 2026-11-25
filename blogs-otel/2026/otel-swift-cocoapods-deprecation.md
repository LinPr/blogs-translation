# OpenTelemetry Swift 的 CocoaPods 弃用通知

> 原文标题：CocoaPods Deprecation Notice for OpenTelemetry Swift
> 原文链接：<https://opentelemetry.io/blog/2026/otel-swift-cocoapods-deprecation/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Swift 团队宣布将弃用 CocoaPods 支持，推荐所有用户迁移至 Swift Package Manager (SPM)
- 此决定基于 CocoaPods 官方将项目转入维护模式，且 CocoaPods trunk 即将变为只读
- 弃用后，已发布的 CocoaPods 版本仍可使用，但新版本、新功能、Bug 修复和安全更新将仅通过 SPM 发布
- 维护多个包分发系统增加了维护负担，而 SPM 已成为 Apple 生态的标准依赖管理工具
- 团队呼吁用户尽快规划迁移，并欢迎社区反馈迁移挑战和工具缺口

## 导读

正如 [CocoaPods Support Plan](https://blog.cocoapods.org/CocoaPods-Support-Plans/?ref=jsdelivr-blog.ghost.io) 和 [CocoaPods Spec Repository](https://blog.cocoapods.org/CocoaPods-Specs-Repo/) 公告所述，CocoaPods 项目正在转入维护模式，cocoapods trunk 仓库将在几个月内变为只读。（全文分 5 个小节展开。）

> 💡 **译注**：trunk 是 CocoaPods 的中心化 spec 索引，`pod trunk push` 把 podspec 提交到它，用户执行 `pod install` 时解析的正是这份索引。它一旦只读，就等于关掉了所有新版本的发布入口——已发布的 podspec 仍能被解析、旧版本仍可安装，但再也推不上新的。所以这个决定不是「维护者偷懒」，而是上游基础设施先关闸。

---

OpenTelemetry Swift 维护者计划对 `opentelemetry-swift` 和 `opentelemetry-swift-core` 下发布的所有 pod 弃用 CocoaPods 支持。

Swift Package Manager（SPM）现已成为所有新集成的推荐与首选安装方式。

我们鼓励现有的 CocoaPods 用户开始规划迁移到 SPM。

## 为什么做这项变更？

维护多套包分发系统会显著增加维护者和贡献者的运维负担。

此外，CocoaPods 生态本身已宣布对其基础设施与维护模型做出重大调整，令开源项目的长期支持日益困难。相应地，最近维护所有 podspec、断断续续的上传问题，以及其他与 CocoaPods 相关的麻烦，使得 CocoaPods 支持对我们而言绝不是一份轻松的承诺。

近年来，Swift Package Manager 已成为 Apple 生态中的标准依赖管理方案，也是 Apple 官方首选的包管理器。

把精力集中在 Swift Package Manager 上，我们可以：

- 降低发布与维护复杂度
- 提升发布可靠性
- 简化贡献者工作流
- 更好地对齐 Apple 开发生态的方向
- 把更多维护者和贡献者的时间花在 SDK 改进上，而不是分发工具与问题分诊

## 时间线

各项里程碑仍在讨论中，但大致如下：

| 里程碑                          | 日期                               |
| ------------------------------- | ---------------------------------- |
| 弃用公告发布                    | 7 月                               |
| 推荐迁移期开始                  | 2026 年 8 月 31 日                  |
| 最后一次发布到 CocoaPods         | 不晚于 2026 年 9 月 30 日           |
| CocoaPods 支持结束              | 2026 年 12 月 2 日                  |

## 对现有用户意味着什么？

1. 现有的 CocoaPods 集成会继续可用。
1. 一旦 CocoaPods 支持正式终止：
   1. 此前发布的版本仍可访问。
   1. 不会再有新的 SDK 版本发布到 CocoaPods。
   1. 仓库中的 `.podspec` 会保留，直到另行通知。
   1. 新功能、bug 修复和安全更新只能通过 Swift Package Manager 发布获取。
   1. 贡献者不会投入资源去调查或解决仅与 CocoaPods 集成相关的问题。

## 推荐迁移路径

我们建议尽快迁移到 Swift Package Manager。

Swift Package Manager 已被完全支持，并将是今后唯一的分发方式。

从 CocoaPods 迁移到 SPM 并不复杂；社区里有现成的指南和文档可供参考。

## 反馈

我们理解有些组织仍依赖基于 CocoaPods 的工作流。

在最终敲定“推荐迁移期”之前，我们希望就迁移难点、工具空白和运维顾虑听取社区反馈。

请通过 [GitHub Issues](https://github.com/open-telemetry/opentelemetry-swift/issues/new)、CNCF Slack 的 [#otel-swift](https://cloud-native.slack.com/archives/C01NCHR19SB) 分享反馈，或加入我们每周的 [SIG 会议](https://groups.google.com/a/opentelemetry.io/g/calendar-swift)。

---

## 总结

**关键结论**

- OpenTelemetry Swift 团队宣布将弃用 CocoaPods 支持，推荐所有用户迁移至 Swift Package Manager (SPM)
- 此决定基于 CocoaPods 官方将项目转入维护模式，且 CocoaPods trunk 即将变为只读
- 弃用后，已发布的 CocoaPods 版本仍可使用，但新版本、新功能、Bug 修复和安全更新将仅通过 SPM 发布

**行文脉络**

- 为什么做这项变更？
- 时间线
- 对现有用户意味着什么？
- 推荐迁移路径
- 反馈

*（本段由正文结构与核心要点自动整理。）*
