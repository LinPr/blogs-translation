# Loki 迈向 GA 之路：0.2.0 版本

> 原文标题：Loki’s Path to GA: Version 0.2.0
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-version-0-2-0/
> 发布日期：2019-08-13

---

## 核心要点

- 0.2.0 是 Loki 的第二个 beta，发布于 2019 年 8 月 2 日；距离 0.1.0 拖了很久，原因是发布流程本身没做好。
- 最大的变化来自性能：查询时改为从 chunk store 拉取标签，从而可以把内存中的 chunk 保留期调低，消除了查询导致的 OOM。
- log pipeline 新增一个用 Go 模板语言改写字符串值的 stage，时间戳解析开始支持 Unix 单调递增时间戳、以及缺年份或缺时区的日期。
- 新增 Docker 插件与 systemd journal 读取能力，但打包问题未解决，当时只能自行编译 promtail 才可用。
- 发布节奏目标改为每两周到每周一次；构建与发布工具同时支持多架构容器镜像与预编译二进制。

## 导读

这篇是 Loki 维护者 Owen 对 0.2.0 版本的复盘：先坦白为什么隔了两个月才发版，再逐项列出性能、pipeline、客户端、发布工具四类改动，最后给出后续节奏。它回答的问题是「0.1.0 到 0.2.0 之间到底发生了什么」，结论是这一版的核心价值在查询内存占用的下降，而不是新特性堆叠。读完你能知道 Loki 早期把力气花在了哪里，以及为什么「发版流程」本身会被当成一项工程任务来做。

---

## 为什么拖了这么久！？

8 月 2 日星期五，Loki 迎来了第二个 beta 版本，一个迟到了很久的 0.2.0。为什么花了这么长时间？很大一部分是我自己的问题。在 0.1.0 时我做了一些工作，把发布流程建了起来，之后就把注意力放到别的事情上，于是改进这个流程的事被搁到了次要位置。这段时间里，我心里一直想着「等我把流程改好再发新版本」，于是一直在推迟。

对我们所有人来说幸运的是，[sh0rez](https://github.com/sh0rez) 出现在这个项目里，并且[暑假加入了 Grafana Labs](https://grafana.com/blog/2019/08/09/meet-the-grafana-labs-team-tom-braack/)，对我们的发布流程做出了很大贡献。事情重新回到正轨，可以开始更频繁地发布 Loki 了。

那么相比 0.1.0 有什么变化？很多！看[已合并的 PR](https://github.com/grafana/loki/pulls?utf8=%E2%9C%93&q=is%3Apr+is%3Apr+merged%3A2019-06-03..2019-08-02+) 时，我很快意识到数量多到没法逐个点名。我尽力把比较重要的改动汇总进了 [changelog](https://github.com/grafana/loki/blob/master/CHANGELOG.md#020-2019-08-02)，这里再说其中一部分。

## 有什么新东西？

### 性能

我想我最兴奋的是 [cyriltovena 做的性能改进工作](https://github.com/grafana/loki/pulls?utf8=%E2%9C%93&q=is%3Apr+831+782+713+521)。他先从「支持从 chunk store 拉取标签」入手，这让我们可以把内存中 chunk 的保留期配置得更短。接着他深入研究了 chunk 是如何被加载、内存是如何被分配的，确保查询不再引发 Out Of Memory 问题。有了这些改进，查询性能有了显著提升，最明显的是 Loki 的内存占用（原文此处是一张内存占用对比图，抓取时链接已损坏，故略去）。

### 特性

[日志处理 pipeline](https://grafana.com/docs/loki/latest/clients/promtail/pipelines) 继续变得更健壮。新增了一个 stage，可以用 Go 的模板语言操作字符串值。时间戳解析也做了改进，支持 Unix 单调递增时间戳，也支持没有年份或没有时区的日期（这在很多 syslog 格式里很常见）。

fluent 插件遇到了一些麻烦：一个命名冲突被解决了，另外还有依赖更新和 bug 修复。

新增了一个 [Docker 插件](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)，同时也支持读取 systemd journal。（这次改动还有一些打包问题没解决，所以目前只有[自己编译 promtail](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/) 才能用。）

[loki-canary](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/) 应用被引入，用来帮我们监控 Loki 存储日志的准确性。

日志的实时 tailing 和 [logcli](https://grafana.com/docs/loki/latest/getting-started/logcli) 也在持续改进。

另外正如开头提到的，构建与发布工具做了大幅改进，既简化了 Makefile，也能自动生成多架构容器镜像和预编译二进制。

> 💡 **译注**：这个版本最值得记住的技术点，是「标签从 chunk store 取」这件事为什么能省内存。Loki 的索引只存标签到 chunk 的映射，chunk 本身在对象存储；如果查询路径必须把 chunk 连同其标签一起常驻内存，内存就随活跃 stream 数线性上涨，一旦查询扇出变大就会 OOM。把标签改成按需从 chunk store 读取后，内存里只保留热数据，用一点读取延迟换回可控的常驻内存——这是 Loki 后续「索引与 chunk 分离」设计的早期伏笔。

## 接下来是什么？

更频繁的发布！我们继续推动 Loki 走向第一个 GA 版本，为了配合这个过程，我们把目标定在每两周到每周发布一次，具体取决于改动量。这应该能确保所有特性和贡献都体现在 changelog 里，也让人更容易跟上项目正在经历的快速改进。

社区方面的工作也在推进，最近给项目补上了[治理文档](https://grafana.com/docs/loki/latest/community/governance/)，并且计划启动定期的社区电话会议。

## 感谢！

非常感谢每一位为 Loki 做出贡献的人。GitHub 和 Slack 上的社区参与度让我们无比兴奋，也对未来充满期待。

去看看 [GitHub 发布页](https://github.com/grafana/loki/releases/) 吧，你可以在那里开始使用 Loki 0.2.0，并订阅所有新版本的发布通知！

## 总结

- 0.2.0 的实质收益是内存与查询稳定性，不是功能数量；「从 chunk store 取标签 + 降低内存 chunk 保留期」是这一版的主线。
- pipeline 的字符串模板 stage 和时间戳解析放宽（Unix 单调递增、缺年份/缺时区）解决的是真实日志格式的兼容问题，尤以 syslog 为典型。
- Docker 插件与 systemd journal 支持在这一版还不能开箱用，打包问题未解决，只有自行编译 promtail 的人能吃到——升级前务必确认自己的安装方式。
- 「发版慢」的根因被明确归到流程而非代码，这也是后来改成双周/每周发布、并把多架构构建自动化的原因。
- 读这类版本复盘时，changelog 与 PR 列表才是事实来源，正文只是摘要；不要把它当完整的兼容性说明。
