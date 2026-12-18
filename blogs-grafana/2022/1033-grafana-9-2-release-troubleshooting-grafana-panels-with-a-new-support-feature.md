# Grafana 9.2 发布：用新的支持功能排查 Grafana 面板问题

> 原文标题：Grafana 9.2 release: Troubleshooting Grafana panels with a new support feature
> 原文链接：https://grafana.com/blog/grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature/
> 发布日期：2022-10-18

---

## 核心要点

- Grafana 9.2 在 **Panel menu > More** 下新增 **Get help** 入口，一键把出问题的面板打包成可发送的快照。
- 快照里包含面板的 JSON 模型、**查询响应数据（敏感数据已随机化）**、全部可视化设置，以及复杂 transformation 的**变换前 / 变换后**数据。
- 快照是**独立、可导入**的 dashboard，Grafana Labs 支持团队能原样导入自己的开发环境复现，取代过去多轮「请再提供一些信息」的往返。
- 求助渠道有三条：Grafana 帮助系统内的工单、`support@grafana.com`、以及把快照贴进 GitHub issue。
- 该功能同时覆盖 Grafana OSS、Grafana Cloud、Grafana Enterprise。

## 导读

面板出问题时的支持流程，长期是「描述 → 索要信息 → 再描述」的循环：用户说不清、支持团队看不到现场，双方都在消耗时间。Grafana 9.2 把这件事改成「把现场打包带走」——用一个向导生成包含面板配置与查询数据的快照，直接交给支持团队导入复现。这篇短文交代了这个入口在哪、快照里有什么、以及它在支持侧的用法。读完后你会知道遇到面板问题时该点什么，以及为什么快照比截图有用得多。

---

你在 Grafana dashboard 里做 panel 时踩过坑吗？为了帮你解决这类问题，目前针对 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 的支持流程往往要来回好几轮、反复向你索要更多信息。这个过程很慢，对用户和支持团队都是折磨；而且在拿不到相似数据的情况下，问题本身就很难复现。

在 [Grafana 9.2 发布](https://grafana.com/blog/2022/10/11/grafana-9.2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more/?pg=grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature&plcmt=in-text)里，我们引入了[新的面板帮助功能](https://grafana.com/docs/grafana/latest/troubleshooting/send-panel-to-grafana-support/?pg=blog&plcmt=body-txt)，目的是让 dashboard 编辑者能更清楚地把问题说给支持团队听。现在，当你的任何可视化出现问题时，可以把面板的 JSON 模型发给 Grafana Labs 技术支持并请求协助。你发出的面板包含查询响应数据（敏感数据已随机化！）和全部可视化设置。这能消除排查面板问题时的一部分摩擦。

## Grafana 面板：在 Grafana 9.2 中如何求助

进入 **Panel menu** > **More**，会看到一个新增的 **Get help** 菜单项。点开后会启动一个向导，生成可以发给支持团队的数据快照——既可以作为 GitHub issue 提交，也可以通过 Grafana 的帮助系统发送（工单可通过 [Grafana portal](https://grafana.com/auth/sign-in/?pg=grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature&plcmt=in-text) 提交，或发到 [support@grafana.com](mailto:support@grafana.com)），从而更好地沟通任何面板问题。

这个向导会生成一个独立的 Grafana dashboard，里面包含全部原始数据、一些概览信息，但最重要的是出问题那一刻的结构长什么样、配置是什么。你也可以把快照下载下来，附在求助 issue 里。对于带复杂 transformation 的复杂面板，这些快照还会同时提供变换前和变换后的数据。

在接收端，Grafana Labs 支持团队看到的就是用户眼前的画面，并且有一种简单的方式把该 dashboard 复制、导入到一个新实例里，以便在我们的开发环境中重现问题。有了这个新的 Grafana 面板帮助选项，Grafana Labs 支持团队能够更顺畅地复现、诊断并修复问题。

> 💡 **译注**：为什么是「发快照」而不是「发截图 + 文字描述」？面板问题的成因几乎总是落在三样东西的交叉点上：查询语句、transformation 链、字段配置（field config / overrides）。这三者任意一个参数不同，用户看到的图和截图上的图就不是同一个东西，所以只发截图等于发了一张无法复现的证据。反过来，快照把「配置 + 数据」一起带走，支持团队在本地导入就能得到逐像素一致的现场，一次往返顶过去五轮问答。至于数据为什么要随机化——因为真实查询结果里常含用户 ID、URL、金额这类敏感值；随机化保留的正是复现所需的形状（标签结构、数值分布、时间戳），去掉的是不该外流的原始值。

## 了解更多 Grafana 9.2

关于 Grafana 9.2 的完整新特性列表，请查看 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)，或 [What's New in Grafana 9.2 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-2/?pg=blog&plcmt=body-txt)。

也欢迎到 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature&plcmt=in-text)讨论这些新特性、新工作流，或者聊聊怎么把这些变化用到你的 dashboard、查询和可视化里。

如果你是第一次接触 Grafana，可以点播我们免费的「[Getting started with Grafana](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=blog&plcmt=body-txt)」网络研讨会。

*你现在就可以[下载 Grafana 9.2](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v92&pg=grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature&plcmt=in-text)，或者在 [Grafana Cloud](https://grafana.com/get/?utm_source=blog&utm_campaign=v92&pg=grafana-9-2-release-troubleshooting-grafana-panels-with-a-new-support-feature&plcmt=in-text) 上试用 Grafana 9.2——它有慷慨的永久免费额度，也有适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！升级安装的更多信息请参考[升级 Grafana 文档](https://grafana.com/docs/grafana/latest/setup-grafana/upgrade-grafana/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **入口**：**Panel menu > More > Get help**，Grafana 9.2 起提供，OSS / Cloud / Enterprise 通用。
- **内容**：面板 JSON 模型 + 查询响应数据（敏感值随机化）+ 全部可视化设置；复杂 transformation 还附变换前后两份数据。
- **形态**：一个独立、可下载、可导入的 dashboard 快照——这是它能被复现的关键，而不是一张截图。
- **边界**：它优化的是「排查面板问题」这一段，不改变你已有的工单渠道（portal、`support@grafana.com`、GitHub issue）。
- 一句话：把现场打包交给对方，永远比用语言描述现场更省时间。
