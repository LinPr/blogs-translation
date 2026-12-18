# 迁移到 packages.grafana.com

> 原文标题：Moving to packages.grafana.com
> 原文链接：https://grafana.com/blog/moving-to-packages-grafana-com/
> 发布日期：2019-01-06

---

## 核心要点

- Grafana 的 deb/rpm 包从第三方托管平台 packagecloud 迁到自有仓库 `packages.grafana.com`。
- 旧仓库 `packagecloud.io/grafana/stable` 于 **2019 年 1 月 7 日**停止工作，不修改配置就无法继续收到更新。
- 自有仓库直接提供 ARM 包，`armv7` 与 `arm64` 都可以装，覆盖 Raspberry Pi 等设备。
- 迁移只需改包管理器的仓库配置；原文没贴具体仓库行，而是把操作细节交给官方安装文档。
- 文档分两条路径：`Ubuntu/Debian` 与 `Centos/Redhat`，分别对应 deb 与 rpm 两种包格式。

## 导读

这是一篇只有几句话的运维通知，但它的后果比篇幅严重得多：2019 年 1 月 7 日之后，所有仍然指向 packagecloud 的 Grafana 安装配置都会静默地停止收到更新——`apt upgrade` 不会报错，只是再也升不上去。这篇短文要回答的就是「我要改哪一行」。除此之外它还有一个容易被忽略的产品信号：自有仓库让 ARM 包第一次成为一等公民，`armv7` 和 `arm64` 都能像 x86 一样直接装。读完你能拿到迁移的确切边界（哪个源失效、哪天失效）、该去查哪份文档，以及为什么 Raspberry Pi 用户在这件事上受益最大。

---

## 迁移到 [packages.grafana.com](http://packages.grafana.com?pg=moving-to-packages-grafana-com&plcmt=in-text)

## 引言

为了让你更轻松地拿到所需的 debian 与 rpm 包，我们正迁移到自己的仓库。

原来位于 [packagecloud](https://packagecloud.io/grafana/stable) 的仓库将于 2019 年 1 月 7 日停止工作，你必须更新自己的配置，更新才能继续生效。

## ARM 包

你们中有很多人把 Grafana 跑在 Raspberry Pi 或其他 ARM 设备上，现在你们终于可以像其他人一样直接从仓库拿到包了。`armv7` 与 `arm64` 都可用。加上这个仓库就行！

## 用法

你需要的所有信息都在文档里。

- [Ubuntu/Debian](https://grafana.com/docs/installation/debian/?pg=moving-to-packages-grafana-com&plcmt=in-text)
- [Centos/Redhat](https://grafana.com/docs/installation/rpm/?pg=moving-to-packages-grafana-com&plcmt=in-text)

> 💡 **译注**：为什么换成自有仓库就能顺带解决 ARM 包的问题？因为 packagecloud 这类托管服务对每个「包 + 架构」组合都有额外配置成本，而 Grafana 只需要维护自己的发布流水线——一旦发布流程里加上 `GOARCH=arm`/`arm64` 的构建步骤，暴露出去就是同一套 apt/yum 索引。更实际的一点是**静默失效**：旧的 `sources.list` 指向的 URL 返回 404 时，`apt-get update` 只会打印一行 `404 Not Found` 然后跳过该源，`apt-get upgrade` 依然显示「已是最新」——这就是为什么「不修改配置」的后果不是报错，而是永远停在旧版本。

## 总结

- 失效日期是 2019 年 1 月 7 日，要改的是仓库地址，不是安装方式；deb 与 rpm 各按对应文档改一处即可。
- 最危险的失败模式是静默：旧源失效不会让升级命令报错，只会让实例永远停在旧版本——迁移后值得回头确认这台机器上的 Grafana 是否真的还能升上去。
- ARM 支持是这次迁移的实质收益，`armv7` 与 `arm64` 并列提供，意味着树莓派这类设备可以和 x86 一样走同一条仓库安装路径。
- 这类「仓库地址变更」通知值得归档：多年后重装旧版本时，网上大量教程仍会给出已经失效的 packagecloud 地址。
