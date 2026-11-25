# Grafana 4.1 Beta 发布

> 原文标题：Grafana 4.1 Beta Release
> 原文链接：https://grafana.com/blog/grafana-4-1-beta-release/
> 发布日期：2016-12-22

---

## 核心要点

- v4.1.0-beta1 在 4.0 之后很快推出，改进绝大多数来自社区提交的 pull request。
- Graph 面板支持 **shared tooltip**：鼠标悬停在任意一张图上时，同一 dashboard 的所有图在同一时间点一起弹出数值框（#1578、#6274）。
- 新增 **VictorOps**（#6411）与 **OpsGenie**（#6687）两个通知集成，告警可以直接进入值班与升级流程。
- **CloudWatch** 数据源可以在配置页直接填 `access key` 和 `secret key`（#6697），不必再让 Grafana 进程能读到主机上的凭证文件。
- **Elasticsearch 5.x** 获得支持（#5740）；同时 **Elasticsearch 1.x 被彻底移除**，这是本版唯一的破坏性变更。
- Panel 可以写 **Markdown 帮助文本**（#4079），有帮助文本的面板左上角带一个小图标，悬停即显示。

## 导读

这篇是 4.1 beta 的发布说明，回答的是「4.0 之后这一个月社区都往里塞了什么」。结论是四条真正影响日常使用的改动：多图联动的 shared tooltip、让值班系统接入的 VictorOps/OpsGenie、不再依赖主机文件系统的 CloudWatch 凭证配置，以及 Elasticsearch 5.x 支持。对升级者唯一需要注意的是 Elasticsearch 1.x 被移除——用 1.x 做数据源的实例必须先升 ES，再升 Grafana。读完你能判断这次 beta 值不值得跟进，以及自己的环境会不会卡在那条破坏性变更上。

---

Grafana v4.1 Beta 现在[可以下载了](/grafana/download?pg=grafana-4-1-beta-release&plcmt=in-text)。新版本包含大量改进，而且其中大部分来自 pull request。能在 4.0 之后这么快就放出 4.1.0-beta1，全靠 Grafana 社区和所有贡献者。给你们点个大赞！

## 版本亮点

- **Graph**：支持 shared tooltip，鼠标悬停在任意一张图上时，所有图一起显示 tooltip。[#1578](https://github.com/grafana/grafana/pull/1578)、[#6274](https://github.com/grafana/grafana/pull/6274)
- **VictorOps**：新增 VictorOps 通知集成 [#6411](https://github.com/grafana/grafana/issues/6411)，感谢 [@ichekrygin](https://github.com/ichekrygin)
- **OpsGenie**：新增 OpsGenie 通知集成 [#6687](https://github.com/grafana/grafana/issues/6687)，感谢 [@kylemcc](https://github.com/kylemcc)
- **Cloudwatch**：可以在数据源配置页指定 access key 与 secret key [#6697](https://github.com/grafana/grafana/issues/6697)
- **Elasticsearch**：新增 Elasticsearch 5.x 支持 [#5740](https://github.com/grafana/grafana/issues/5740)，感谢 [@lpic10](https://github.com/lpic10)
- **Panel**：为 panel 增加帮助文本 [#4079](https://github.com/grafana/grafana/issues/4079)，感谢 [@utkarshcmu](https://github.com/utkarshcmu)
- [完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)

VictorOps 与 OpsGenie 这两个新增集成落在告警链路的末端：alerting engine 判定进入 alerting 状态后，通知不再只是「发出去」，而是交给值班系统去排班、升级、等确认。

{{< figure src="/images/posts/grafana/032-grafana-4-1-beta-release/01-alert-notification-pipeline.svg" caption="告警通知链路：4.1 新增的 VictorOps / OpsGenie 渠道接在 alerting engine 下游，把「发出一条通知」升级成「进入值班与升级流程」。" >}}

### 共享 tooltip

「同时在所有面板上显示 tooltip」是 Grafana 里一个被提了很久的需求，很高兴终于能发布它。你可以在 dashboard settings 菜单里开关 shared tooltip，也可以按 `CTRL + O` 或 `CMD + O` 在 default、shared tooltip、shared crosshair 三种模式之间循环切换。

> 💡 **译注**：多面板 dashboard 上排查问题时，最费劲的一步是「对齐同一时刻」——CPU 曲线在 10:03 抖了一下，你得把鼠标移到另外五张图上逐个找 10:03 那个点。shared tooltip 把这个动作合并成一次悬停。Grafana 之所以同时保留 shared crosshair，是因为两者代价不同：tooltip 要在每张图上按同一个时间戳取值并渲染数值框，图一多就是满屏浮层，反而挡住曲线；crosshair 只同步一条竖线，不取值，适合几十张图拼成的大盘。三态循环而不是两个开关，就是为了让这两种粒度的联动互斥、不用记组合。

{{< figure src="/images/posts/grafana/032-grafana-4-1-beta-release/03-tooltip-modes.svg" caption="shared tooltip 的三种状态：default 各自为政，shared tooltip 所有图一起弹数值框，shared crosshair 只同步竖线不显示数值。" >}}

### Panel 的帮助文本

你可以在任意 panel 的 general tab 里设置帮助文本。帮助文本使用 Markdown，以便更好地排版，并能链接到提供更多信息的外部站点。

有可用帮助文本的 panel，左上角会显示一个小指示图标。把鼠标悬停在图标上即可显示帮助文本。

> 💡 **译注**：这条改动的价值在多人协作的 dashboard 上：指标含义、采集口径、正常区间、`avg` 与 `p95` 为什么差这么多，通常是散落在 wiki 或聊天记录里的口头知识。写到 panel 内部的好处是它跟着 dashboard 一起导出、导入、被复制，不会和面板本身脱节；代价是帮助文本只属于那一张 panel，dashboard 级的整体说明仍要另找地方放。

### 更省事的 Cloudwatch 配置

在 Grafana 4.1.0 里，你可以直接在数据源配置页用 `access key` 和 `secret key` 配置 Cloudwatch 数据源。这让那些无法访问 Grafana 所在文件系统的人也能使用 Cloudwatch 数据源。

`access key` 和 `secret key` 一旦保存，用户就无法再查看它们。

> 💡 **译注**：在此之前，Cloudwatch 数据源只能吃 AWS SDK 的默认凭证链——环境变量、`~/.aws/credentials`，或者 EC2 实例上挂的 IAM role。这三条路都要求你能碰到 Grafana 进程的运行环境。托管型部署（Grafana Cloud、别人代管的容器平台）恰恰碰不到，于是「想接 CloudWatch」直接变成「先让运维帮你往主机上塞凭证文件」。配置页填 key 把这一步挪到了 Web UI 里，权限从「文件系统访问」降级成「Grafana 里的数据源编辑权限」。而「保存后不可查看」是刻意的取舍：界面只保留一个占位符，不回显已存的值，所以换人或轮转密钥时必须整份重填一遍，别指望读回旧值再改。

{{< figure src="/images/posts/grafana/032-grafana-4-1-beta-release/02-cloudwatch-credentials.svg" caption="CloudWatch 凭证的两条路径：4.1 之前只能走主机上的凭证文件或 IAM role，4.1 起可以直接在数据源配置页填入，凭证加密落库且不再回显。" >}}

### 升级与破坏性变更

Elasticsearch 1.x 不再受支持。请升级到 Elasticsearch 2.x 或 5.x。除此之外，Grafana 4.1.0-beta1 没有破坏性变更。

> 💡 **译注**：为什么砍掉 1.x 而不是继续留着一个分支？因为 ES 的数据源实现要在同一份代码里同时伺候多套查询 DSL：1.x、2.x、5.x 之间的过滤与聚合写法一直在分叉，每加一个新特性都要在每个版本分支上验证一遍。而 1.x 的实例基本都停在不升级的老版本上，维护成本换不来收益。对运维的实际影响是升级顺序被固定死了：先把 ES 迁到 2.x/5.x，再升 Grafana；反过来做，dashboard 会在 Grafana 升级那一刻直接变成空图。

### 变更日志

新特性、变更与 bug 修复的完整清单，请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

### 下载

前往 [v4.1 下载页](/grafana/download?pg=grafana-4-1-beta-release&plcmt=in-text) 获取下载链接与安装说明。

### 致谢

非常感谢所有通过提交 PR、bug 报告和反馈参与贡献的 Grafana 用户！

---

## 总结

- **这版的实质增量是「联动」与「接入」**：shared tooltip 让多面板 dashboard 能按同一时刻读，VictorOps/OpsGenie 让告警能落进值班体系，其余多是配置体验的修补。
- **shared tooltip 不是万能的**：图多时满屏数值框会挡住曲线，此时用 `CTRL + O` 切到 shared crosshair 只同步竖线更实用；三态是互斥的，别指望同时开两种。
- **CloudWatch 凭证改动改变了权限边界**：从「能读主机文件」变成「能编 Grafana 数据源」，安全评审时要按后者重新评估谁能改监控配置；同时记住密钥保存后不可回读，轮转要整份重填。
- **升级顺序被 ES 版本卡住**：仍在用 Elasticsearch 1.x 的实例必须先升到 2.x 或 5.x，否则升到 4.1 后相关 panel 直接失效。
- **这是 beta**：发布说明本身没给 RC 或正式版时间表，生产环境建议等 4.1.0 正式版；急着用 shared tooltip 的话，先在非关键 dashboard 上试三态切换的手感。
- 一句话：4.1 把「看图」和「被告警找到」这两件事都往前推了一步，代价是甩掉了 Elasticsearch 1.x 这个历史包袱。
