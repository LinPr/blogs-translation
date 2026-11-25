# Grafana 4.1 发布

> 原文标题：Grafana 4.1 Release
> 原文链接：https://grafana.com/blog/grafana-4-1-release/
> 发布日期：2017-01-12

---

## 核心要点

- 4.1.0 距 4.0 只隔了很短时间，大部分改动来自社区 PR，官方把它定位为「社区推着走」的一次快速迭代。
- 最受期待的功能是**共享 tooltip**：把鼠标悬停在任一面板上，所有面板同时弹出同一时间点的 tooltip；仪表盘设置里可开关，或按 `CTRL + O` / `CMD + O` 在「默认 / 共享 tooltip / 共享 crosshair」三态间循环。
- 面板新增 **help text**：在 General tab 用 Markdown 写说明，面板左上角出现小图标，悬停即显示，适合给同事解释「这个指标为什么长这样」。
- CloudWatch 数据源支持在配置页直接填 `access key` 与 `secret key`，不再要求操作者能访问 Grafana 所在机器的文件系统；保存后界面不再回显明文。
- 通知渠道补上 VictorOps 与 OpsGenie，Elasticsearch 数据源支持 5.x。
- 唯一的破坏性变更：**Elasticsearch 1.x 不再支持**，须升到 2.x 或 5.x。

## 导读

这篇是 Grafana 4.1.0 的发布公告，回答的是「4.1 相比 4.0 到底多了什么、升级会不会踩坑」。结论是：没有架构级改动，亮点集中在两块——共享 tooltip 让多面板仪表盘第一次能「横向对读」，CloudWatch 凭证可以脱离服务器文件系统配置。读完你会知道共享 tooltip 怎么切、help text 怎么写，以及升级前必须确认的 Elasticsearch 版本下限。

---

Grafana v4.1 现已[开放下载](/grafana/download?pg=grafana-4-1-release&plcmt=in-text)。新版本包含大量改进，其中绝大多数来自 pull request。4.1.0 能在 4.0 之后这么快发布，全靠 Grafana 社区和所有贡献者。向大家竖个大拇指！

## 发布亮点

- **Graph**：支持共享 tooltip——悬停在任意一张图上，所有图同时显示 tooltip。[#1578](https://github.com/grafana/grafana/pull/1578)、[#6274](https://github.com/grafana/grafana/pull/6274)
- **Victorops**：新增 VictorOps 通知集成 [#6411](https://github.com/grafana/grafana/issues/6411)，感谢 [@ichekrygin](https://github.com/ichekrygin)
- **Opsgenie**：新增 OpsGenie 通知集成 [#6687](https://github.com/grafana/grafana/issues/6687)，感谢 [@kylemcc](https://github.com/kylemcc)
- **Cloudwatch**：可以在数据源配置页直接指定 access key 与 secret key [#6697](https://github.com/grafana/grafana/issues/6697)
- **Elasticsearch**：新增对 Elasticsearch 5.x 的支持 [#5740](https://github.com/grafana/grafana/issues/5740)，感谢 [@lpic10](https://github.com/lpic10)
- **Panel**：新增面板帮助文本（help text）。[#4079](https://github.com/grafana/grafana/issues/4079)，感谢 [@utkarshcmu](https://github.com/utkarshcmu)
- [完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)

### 共享 tooltip

「所有面板同时显示同一时间点的 tooltip」是 Grafana 社区提了很久的需求，我们非常高兴终于把它发出来了。你可以在 dashboard settings 菜单里开启或关闭共享 tooltip，也可以按 `CTRL + O` 或 `CMD + O` 在默认、共享 tooltip、共享 crosshair 三种模式之间循环切换。

三种模式的差别在于「跟着鼠标走的是什么」：

{{< figure src="/images/posts/grafana/033-grafana-4-1-release/01-tooltip-modes.svg" caption="三种 tooltip 模式：默认只有被悬停的面板弹值；共享 tooltip 让所有面板在同一时间点一起弹值；共享 crosshair 只画竖线、不弹值。" >}}

> 💡 **译注**：这三者是互斥的全局模式，而不是每个面板各自的开关，原因是它们改变的是「面板之间的对齐方式」——共享 tooltip 的价值在于把同一时刻的 CPU、延迟、错误率并排放在一起看，如果允许逐面板开关，读者反而会看到一半有一半没有、对不齐。共享 crosshair 是它的轻量版本：只同步一条竖线、不逐个渲染 tooltip，所以面板很多（比如一屏 20 个）时不必为每次悬停都重算 20 份 tooltip 内容——代价是你得自己扫一眼各个面板的纵轴。

### 面板帮助文本

你可以在任意面板的 General tab 里设置帮助文本。帮助文本使用 Markdown，因此可以更好地排版，并链接到能提供更多信息的外部站点。

带帮助文本的面板，左上角会有一个小指示图标。把鼠标悬停在图标上即可显示帮助文本。

> 💡 **译注**：help text 用的是 Markdown 而不是纯文本，是因为它的典型用途不是「解释这个字段是什么」，而是运维交接：写下查询口径（比如「错误率 = 5xx / 全部请求，已排除健康检查」）、数据延迟预期、以及指向 runbook 的链接。它存在 dashboard JSON 里随面板一起导出，所以在「仪表盘即代码」的流程里，这些说明能跟着版本一路走下去，而不是留在某个人脑子里。代价是它在编辑模式之外只读——想看怎么查的，还是得进 panel edit。

### 更简单的 Cloudwatch 配置

在 Grafana 4.1.0 中，你可以直接在数据源配置页为 Cloudwatch 数据源填写 `access key` 和 `secret key`。这样一来，即使无法访问 Grafana 运行所在的文件系统，也能使用 Cloudwatch 数据源。

{{< figure src="/images/posts/grafana/033-grafana-4-1-release/02-cloudwatch-credentials.svg" caption="CloudWatch 凭证的两条来源：4.0 及之前只能靠服务器上的凭证文件或实例角色，4.1 起可以直接在数据源配置页填写、存进 Grafana 数据库。" >}}

`access key` 与 `secret key` 一旦保存，用户就无法再查看它们。

> 💡 **译注**：「保存后不可查看」不是 UI 偷懒，而是要把密钥当作 write-only 字段来对待：Grafana 存的是可解密的形式（否则每次查询时没法拿去签名），但接口只回「已配置」而不回明文，这样即使有人拿到只读的 Grafana 账号、或者翻到 dashboard 的分享页，也导不出这个 AWS 凭证。反过来说，这也意味着密钥轮换没有「改一下」的路径——只能在配置页重新填一遍，并顺手检查是否有别人还在用旧 key。

### 升级与破坏性变更

Elasticsearch 1.x 不再受支持，请升级到 Elasticsearch 2.x 或 5.x。除此之外，Grafana 4.1.0 没有其他破坏性变更。

### Changelog

新功能、变更与 bug 修复的完整清单见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

### 下载

前往 [v4.1 下载页](/grafana/download?pg=grafana-4-1-release&plcmt=in-text) 获取下载链接与安装说明。

### 致谢

衷心感谢所有通过提交 PR、报告 bug 和提供反馈来参与贡献的 Grafana 用户！

---

## 总结

- **4.1 的实质增量是「多面板可读性」，不是新数据源**：共享 tooltip 让一屏十几个面板第一次能横向对读，这是 4.0 到 4.1 最值得升级的理由。
- **三种 tooltip 模式是全局的**：在 dashboard settings 里选，或按 `CTRL + O` / `CMD + O` 循环；面板数量多时优先用共享 crosshair，避免一次悬停触发全量重绘。
- **CloudWatch 凭证从「机器」挪到了「应用」**：这既降低了接入门槛，也把密钥责任从服务器管理员转给了 Grafana 管理员——记得它只能重填、不能查看，轮换要靠流程。
- **升级前先查 Elasticsearch 版本**：1.x 直接不支持，是 4.1.0 唯一的破坏性变更；仍在 1.x 上的集群得先做 ES 升级，再升 Grafana。
- 一句话：4.1 是一次由社区 PR 堆出来的体验升级，没有改架构，但改掉了「仪表盘只能逐块看」和「配 CloudWatch 必须登上那台机器」两个长期别扭之处。
