# 有问必答：Grafana 社区最热门的几个问题解答

> 原文标题：Ask Us Anything: The Most Popular Grafana Community Questions Answered!
> 原文链接：https://grafana.com/blog/ask-us-anything-the-most-popular-grafana-community-questions-answered/
> 发布日期：2019-07-11

---

## 核心要点

- 把 `grafana.db` 复制到新实例并重启 `grafana-server` 就能迁移，前提是 `grafana.ini` 配置一致，且复制后必须修正文件属主：`chown grafana:grafana grafana.db`。
- 新建用户的入口不在普通配置里，而在 Configuration 菜单下的 Server Admin → Users 标签页，邀请（invite）并非唯一方式。
- 当指标值恒为 1、真正信息全在 label 里时（如 `cadvisor_version_info`、`kubernetes_build_info`），可在 Singlestat panel 把 Options → Value Stat 设为 `name`，再用 Legend format `{{version}}` 把指定的 label 显示成「值」。
- 这三个问题分别对应 Grafana 的三种日常操作：库级迁移、用户管理、把 label 当数据用——都是文档里散落、社区里高频的细节。

## 导读

这篇是 Grafana 社区热问的第一批整理，回答了三个具体到可以照着做的操作问题：怎么把整个 Grafana 迁移到另一台服务器、怎么手工建用户、以及怎么让「值恒为 1 的信息类指标」显示出真正有用的版本号。三个答案都很短，但都踩在容易走错的地方——迁移漏了文件属主就起不来、建用户找错菜单就以为只能靠邀请、label 显示不当就以为 PromQL 无能为力。读完你能直接复现这三套操作，也能理解 `_info` 类指标为什么长成这样。

---

[Grafana Labs 社区](https://community.grafana.com/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)有 600 多位来自世界各地的开发者，为我们的开源项目做贡献。他们时不时也会提出非常[好的问题](https://grafana.com/blog/2019/05/07/ask-us-anything-should-i-run-prometheus-in-a-container/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)：怎么上手 [Grafana](https://grafana.com/grafana?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)、怎么解决某个问题，或者各种功能的最佳实践该怎么落地。

下面是当下 Grafana [社区论坛](https://community.grafana.com/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)上最热门的三个问题——以及来自 [Grafana 团队成员](https://grafana.com/about/team/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)和其他开发者的回答。

## [问题 #1](https://community.grafana.com/t/backup-restore-grafana-server/121/3?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)

我们需要一种机制，让一份恢复出来的 `grafana.db` 副本能够在新的/另一台服务器上成功运行。这对于搭建镜像也有用，可以免去在服务器之间手工导入仪表盘的麻烦。

有什么好办法吗？——@daveselan

## 来自 Grafana Labs CGO 兼联合创始人 [Torkel Ödegaard](https://grafana.com/blog/2019/05/22/grafana-v6.2-released/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text) 的回答

如果你把 `grafana.db` 复制到新实例并重启 `grafana-server`，它就应该能工作。你还需要确认 `grafana.ini` 的配置是一致的。

复制完 `grafana.db` 文件之后，你必须确保它有正确的权限。

```
chown grafana:grafana grafana.db
```

> 💡 **译注**：这里真正容易出问题的是「SQLite 的库文件不只是数据」。`grafana.db` 默认是 SQLite 数据库，而 SQLite 在运行期依赖同目录下的 `-wal` 和 `-shm` 文件；只拷 `grafana.db` 时，如果源实例还在运行，最近写入的数据可能仍留在 WAL 里没合并进主库，结果就是「迁移过去了，但最近改的仪表盘不见了」。稳妥做法是先停掉源实例（或至少停 `grafana-server` 进程）再拷，或者把三个文件一起拷。另外 Grafana 的 Docker 镜像里 `grafana.db` 在 `/var/lib/grafana/` 下，容器内的 uid/gid 与你宿主机上的用户通常不匹配，`chown grafana:grafana` 这一步在容器场景要换成对应容器内的用户，否则表现为启动时报「unable to open database file」。

## [问题 #2](https://community.grafana.com/t/create-new-user/6726/3?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)

我是 Grafana 新手。我该怎么在 Grafana 里创建用户？

邀请（invite people）是设置新用户的唯一方式吗？——@tem

## 来自 Grafana Labs 前端开发者 [Patrick O'Carroll](https://grafana.com/blog/2019/04/26/meet-the-grafana-labs-team-developer-patrick-ocarroll/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text) 的回答

通过 Configuration 菜单进入 Server Admin。在 Users 标签页下，你可以创建新用户（下面两张原文截图省略）。

## [问题 #3](https://community.grafana.com/t/extract-labels-values-from-prometheus-metrics/2087?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)

各位好，我在这个问题上已经花了很多时间，但还是没找到解决办法。我们的 [Prometheus](https://grafana.com/oss/prometheus/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text) 实例存了一些有意思的指标，但相关信息是存在 label 里而不是指标值里：

```
cadvisor_version_info{beta_kubernetes_io_arch="amd64",beta_kubernetes_io_os="linux",dockerVersion="17.06.0-ce",instance="minion-005056b311e7",job="kubernetes-nodes",kernelVersion="3.10.0-514.26.2.el7.x86_64",kubernetes_io_hostname="minion-005056b311e7",osVersion="Debian GNU/Linux 8 (jessie)",vendor="vmware",virtualization_role="guest"}

kubernetes_build_info{beta_kubernetes_io_arch="amd64",beta_kubernetes_io_os="linux",buildDate="2017-01-12T04:52:34Z",compiler="gc",gitCommit="08e099554f3c31f6e6f07b448ab3ed78d0520507",gitTreeState="clean",gitVersion="v1.5.2",goVersion="go1.7.4",instance="minion-005056b369fc",job="kubernetes-nodes",kubernetes_io_hostname="minion-005056b369fc",major="1",minor="5",platform="linux/amd64",vendor="vmware",virtualization_role="guest"}
```

这两种情况下指标值都是 1，所以在我看来，没人在乎指标值，大家在乎的是 label。

有没有可能把这些值从指标里提取出来？我们想要一块仪表盘，能看到每个节点的 Kubernetes 和 Docker 版本。最佳方案是什么？——@Codecap

## 来自 Grafana 社区成员 [Dimitar Danev](https://community.grafana.com/u/dimitardanev/summary?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text) 的回答

在我的情况下，为了把 *v9.4.0* 显示到 Singlestat Panel 里，源数据是 *nodejs\_version\_info{group=“axsportal”,instance=“localhost:6600”,job=“prometheus”,major=“9”,minor=“4”,patch=“0”,version=“v9.4.0”} 1*

1. Data sources：确认已经把 Scrape interval 设为 60s
2. 在我的仪表盘里：Add row -> SingleStat -> Metrics 标签页 -> Query 填 `nodejs_version_info`。此时显示的值是 1
3. SingleStat -> Options -> Value Stat (name)
4. 回到 SingleStat 的 Metrics -> Legend format 填 `{{version}}`。你可以选 `nodejs_version_info` 这条查询的任意 label

> 💡 **译注**：为什么这类指标的值恒为 1？这是 Prometheus 生态里 `_info` 家族（也称 info metric）的固定约定：真正会变化的元信息（版本号、编译时间、内核版本）本身不适合做 value（它们不是可累加或可求和的数值），于是被编码成 label，而 value 恒为 1，只用来表明「这条序列存在」。这样你仍然可以用 `nodejs_version_info{version="v9.4.0"}` 做筛选、用 `count by (version)` 做统计。第 3 步的 Value Stat 换成 `name` 是关键：它让 Singlestat 不渲染数值，而是渲染 Legend 里格式化出来的字符串；而在较新版本的 Grafana 里 Singlestat 已被 Stat panel 取代，对应做法是把 Value 设成 `Name` 并把 Legend 设为 `{{version}}`。

Grafana Labs 的核心信条之一，是产品[一起构建才更好](https://grafana.com/blog/2019/06/17/how-grafana-labs-is-democratizing-metrics-now/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)。我们邀请你今天就来 Grafana [社区论坛](https://community.grafana.com/?pg=ask-us-anything-the-most-popular-grafana-community-questions-answered&plcmt=in-text)参与讨论，或者直接提个问题！

## 总结

- 迁移 Grafana 的最小可行集合是 `grafana.db` + 一致的 `grafana.ini` + 正确的文件属主；三者缺一，症状分别是「数据缺失」「面板行为异常」「服务起不来」。
- 拷库前先停写：只拷 `grafana.db` 而源实例仍在运行时，WAL 里未合并的写入会丢失，这是「迁移成功但最近改动没了」的典型原因。
- 建用户走 Server Admin → Users，不是 Configuration 里的普通用户设置；邀请只是其中一种路径，不是唯一路径。
- `_info` 类指标的值恒为 1 是设计约定而非数据缺陷，正确用法是把关心的 label 通过 Legend format 提升成「值」来展示，而不是试图对 value 做运算。
- Singlestat 在后续版本被 Stat panel 取代，但「Value → Name / Legend → `{{label}}`」这套思路是一脉相承的，遇到新版界面别以为是功能被删了。
