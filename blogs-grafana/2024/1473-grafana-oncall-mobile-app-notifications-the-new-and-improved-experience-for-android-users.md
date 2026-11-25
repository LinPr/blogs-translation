# Grafana OnCall 移动 App 通知：Android 用户全新升级体验

> 原文标题：Grafana OnCall mobile app notifications: The new and improved experience for Android users
> 原文链接：https://grafana.com/blog/grafana-oncall-mobile-app-notifications-the-new-and-improved-experience-for-android-users/
> 发布日期：2024-04-20

---


## 核心要点

- 希望你喜欢 Grafana OnCall 移动 App 面向 Android 的这一改进，它随 App 的 1.15.1 版本发布
- iOS 把「关键通知必须响」做成了平台保证；Android 把决定权拆散到多个设置与厂商实现里，所以 App 必须自己把路径打通
- 但 App 开发者必须自己做定制开发才能实现这一点，并没有开箱即用的方案
- 它提供 iOS 与 Android 两个版本，包含一系列功能与通知设置，让值班体验更轻松、更直观——尽在掌握之中
- 我们会介绍一些最新改进，它们提升了 Grafana OnCall 移动 App 的可靠性，也特别改善了使用 Android 设备的值班工程师的日常体验

## 导读

Grafana OnCall 移动 App 是值班工程师监控并响应关键系统事件的重要工具。它提供 iOS 与 Android 两个版本，包含一系列功能与通知设置，让值班体验更轻松、更直观——尽在掌握之中。（全文分 4 个小节展开。）

---

但我们清楚，对值班工程师而言，平稳运行与潜在灾难之间的差别，就在于能否在*正确*的时刻通知到*正确*的人——而通往无缝通知送达的道路一直有挑战，在 Android 设备的多元生态中尤其如此。

本文中，我们会介绍一些最新改进，它们提升了 [Grafana OnCall 移动 App](https://grafana.com/docs/oncall/latest/manage/mobile-app/?pg=grafana-oncall-mobile-app-notifications-the-new-and-improved-experience-for-android-users&plcmt=in-text) 的可靠性，也特别改善了使用 Android 设备的值班工程师的日常体验。现在他们可以安心了：设备会在尊重他们（偶尔）需要的宁静的同时，为真正关键的事件开例外。

*还没装 Grafana OnCall 移动 App？现在就去下载* *[iOS 版](https://apps.apple.com/us/app/grafana-oncall-preview/id1669759048)* *或* *[Android 版](https://play.google.com/store/apps/details?id=com.grafana.oncall.prod)**。*

## iOS 与 Android 的勿扰模式对比

在介绍我们近期对 OnCall 移动 App 做的改进之前，先理解 iOS 与 Android 在勿扰模式（Do Not Disturb，DND）上的差异会很有帮助。

### iOS 范式：一帆风顺

iOS 处理勿扰模式下关键通知的方式相当简洁。Apple 的生态提供简单直接的设置，关键通知在任何 iOS 设备上都能有效、稳定地送达。无论 iOS 设备处于何种状态，任何进来的关键通知都会播放声音并展示给用户。

### Android 范式：复杂的交响乐

Android 的勿扰模式与 iOS 差别很大——甚至可以说有点令人困惑。

有一个设置允许 App「忽略/覆盖勿扰模式」，但它主要作用于视觉层面：它确保通知能被看到，却不一定能被听到。

通知声音反而由设备上的铃声模式（ringer mode）控制，该模式可以是正常、振动或静音：

如果铃声模式被设为振动或静音，那么默认情况下通知不会发出任何声音。

为绕过这一点，Android 另外还有一个「勿扰模式权限/访问」设置。这项权限允许 App 修改你设备上的铃声模式（以及音量）。

把*忽略勿扰模式*与*勿扰模式权限*两个设置组合起来，App 就能像在 iOS 上那样推送关键通知。但 App 开发者必须自己做定制开发才能实现这一点，并没有开箱即用的方案。

对 Grafana OnCall 这类 App 来说，这个区别至关重要——在这里，可听见的告警和通知本身同样关键。

#### OEM 差异与勿扰模式的复杂性

除此之外，Android 生态里还有众多原始设备制造商（OEM），每家都在 Android API 上加入自己的风味。这种多样性虽然是优势，却给「保证各设备行为一致」带来了复杂性，尤其是在覆盖勿扰模式功能时。

例如，部分设备有物理开关控制铃声模式，这就让通过程序修改铃声模式变得不可能。

在某些设备上，当用户启用勿扰模式时，所有声道音量都会被自动设为静音；而在另一些设备上，只会改变通知声音声道的音量。

下图对比两种平台在「勿扰模式下能否发出声音」上的行为差异：

```
              iOS                              Android
  ┌────────────────────────────┐   ┌──────────────────────────────────┐
  │ DND on                     │   │ DND on                           │
  │  critical notification     │   │  ignore DND      → 可见，不响    │
  │  → 一定响铃并展示          │   │  ringer mode     → 决定是否响铃  │
  │                            │   │  DND permission  → 允许改铃声模式│
  │ 行为一致，无分支           │   │  OEM 差异 + 物理开关 → 分支众多  │
  └────────────────────────────┘   └──────────────────────────────────┘
      一条路径                          多个变量叠加
```

iOS 把「关键通知必须响」做成了平台保证；Android 把决定权拆散到多个设置与厂商实现里，所以 App 必须自己把路径打通。

## 突破沉默

最初，为了在 Android 上克服这些挑战，Grafana OnCall 移动 App 会关闭静音模式、通过程序把铃声模式设为正常，并提高通知声道的设备音量（这是收到通知时的默认声音声道）。

这在送达 OnCall 告警上确实有效，但这一做法无意中让*所有* App 都能发出吵闹的通知、打扰用户的宁静——远非理想。

经过深入调研与开发，我们的团队开创了一套更精细的方案。闹钟声音声道（alarm sound channel）——通常用于叫醒用户或提醒重要事件——成为了希望的灯塔。

通过把关键通知导入这个声道而不是默认的通知声音声道，我们既能尊重用户偏好，又能确保关键告警穿透沉默。

下图示意新旧两条通知路径的差别：

```
   旧方案                                新方案
  ┌──────────────────────────┐      ┌──────────────────────────┐
  │ OnCall 通知              │      │ OnCall 关键通知          │
  │   → 关闭静音模式         │      │   → alarm channel        │
  │   → 铃声模式设为 normal  │      │   → 无视 silent mode     │
  │   → 提高 notification 音量│     │                          │
  │ 副作用：全部 App 都能吵  │      │ 副作用：无，其余仍静音   │
  └──────────────────────────┘      └──────────────────────────┘
```

两者都能把告警送达，区别在于是否会连带解除其他 App 的静音。

## 闹钟声道的妙处

你可能会问，为什么是闹钟声道？它的独特优势在于天然能够忽略 Android 设备上的静音模式设置。这意味着即使设备被设为静音，我们的通知依然有声音，确保重要告警被听见而不只是被看见。

这也意味着用户设置不被妥协。采用闹钟声道让我们能够尊重用户偏好。设备对其余一切仍保持静音，把打扰降到最低却不漏掉真正重要的事。

利用闹钟声道需要一些创新的技术调整，为此我们开发了一个专门服务于该用途的自定义通知音频播放器。这一改造确保在需要告警时，声音与音量设置经过优化；而在收到非关键告警时，仍遵循默认的通知设置。

## 我们期待你的反馈！

希望你喜欢 Grafana OnCall 移动 App 面向 Android 的这一改进，它随 App 的 1.15.1 版本发布。

另外，如果还有其他能改善你与团队值班体验的功能，我们很想听你说。你可以发邮件到 [mobile-support@grafana.com](mailto:mobile-support@grafana.com)，或在我们 [Grafana Community Slack 频道](https://grafana.slack.com/archives/C02LSUUSE2G)留言。

我们也希望你能帮助塑造 OnCall 移动 App 的未来。想抢先体验新功能、帮我们打磨值班体验的话，可以加入 [iOS](https://testflight.apple.com/join/mGMAjYml) 或 [Android](https://play.google.com/apps/testing/com.grafana.oncall.prod) 的内测团队。感谢你的反馈！

> 💡 **译注**：Android 的 notification channel（通知渠道）机制要求 App 为不同类型的通知注册独立声道，Android 8.0 起用户还能逐个声道配置。闹钟声道（`AudioAttributes.USAGE_ALARM`）原本给闹钟类应用使用，系统允许它在静音模式下发声，这正是 Grafana OnCall 借它绕过 DND 的技术依据。

---

## 总结

**关键结论**

- 希望你喜欢 Grafana OnCall 移动 App 面向 Android 的这一改进，它随 App 的 1.15.1 版本发布
- iOS 把「关键通知必须响」做成了平台保证；Android 把决定权拆散到多个设置与厂商实现里，所以 App 必须自己把路径打通
- 但 App 开发者必须自己做定制开发才能实现这一点，并没有开箱即用的方案

**行文脉络**

- iOS 与 Android 的勿扰模式对比
- 突破沉默
- 闹钟声道的妙处
- 我们期待你的反馈！

*（本段由正文结构与核心要点自动整理。）*
