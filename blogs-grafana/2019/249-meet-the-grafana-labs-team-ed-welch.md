# 认识 Grafana Labs 团队：Ed Welch

> 原文标题：Meet the Grafana Labs Team: Ed Welch
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-ed-welch/
> 发布日期：2019-08-24

---

## 核心要点

- Ed Welch 是 Grafana Labs 的软件工程师，当时全部精力都投在 Loki 项目上，GitHub 与 GitLab 账号都是 `slim-bean`（祖父给他起的外号）。
- 他自述「基本不用社交媒体」，唯一的 Twitter 账号是 9 年前为了吐槽 3ware 硬盘阵列才注册的——一个典型的运维出身的工程师画像。
- 业余爱好全是动手类：打排球、徒步、遛狗、折腾家庭自动化；刚拿到 Raspberry Pi 4，准备扩充家里那支「树莓派舰队」。
- 他把 Raspberry Pi Zero 接到日产 Leaf 的 CAN 总线上采集车辆数据并控制充电，这是 2019 年家庭 lab 圈子里很典型的玩法。
- 编辑器阵营答案是 spaces 而非 tabs，理由很实在：多数编辑器把 tab 展开成 4 个空格会让缩进过深，而他懒得改设置。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一期，主角是 Loki 团队早期的核心工程师 Ed Welch。文章用问答形式交代了他的位置、职责、开源参与、硬件爱好和一些无关紧要但很有辨识度的生活细节，本质上是一份「人」的快照而不是技术文档。读完你能知道 Loki 早期是谁在写、这位工程师的技术趣味落在哪里，以及为什么同一位作者会写出隔壁那篇用树莓派跑 OSSEC + Loki 的家庭安全监控文章。

---

随着 Grafana Labs 不断壮大，我们希望你能认识这些正在打造你所用产品的团队成员。以下是本周五团队介绍的最新一期。

## 认识 Ed！

**姓名：** Ed Welch

*（原文配图：Grafana Labs 软件工程师 Ed Welch）*

**当前所在地/时区：** 纽约州罗切斯特，东部时间（EST）。

**你在 Grafana Labs 做什么？** [Loki 项目](https://grafana.com/oss/loki?pg=meet-the-grafana-labs-team-ed-welch&plcmt=in-text)的软件工程师！

**你为哪些开源项目做贡献？** 把 Loki 算上吗？;) 这些天我大部分时间都花在 Loki 上，但只要有机会，我就会继续完善我的家庭气象站，代码在 [GitLab](https://gitlab.com/slim-bean) 上。

**你的 GitHub 和 Twitter 账号是？** 在 GitHub 和 GitLab 上都能用 `slim-bean` 找到我，这是我祖父很多年前给我起的外号。虽然我一般避开社交媒体，但看起来我确实在大概 9 年前注册过一个 [twitter 账号](https://twitter.com/edapted)，好让我能对着 3ware 吼两句——它毁了我那一天。

**空闲时间你喜欢做什么？** 我打排球、去徒步、遛狗，还会试着把家里自动化起来。

**你最喜欢的新玩意儿或科技玩具是什么？** 终于弄到了一块 [Raspberry Pi 4](https://grafana.com/blog/2019/08/22/homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi/?pg=meet-the-grafana-labs-team-ed-welch&plcmt=in-text)，很期待把它加进我家那支到处跑的 Pi 舰队。我最近还买了一辆纯电的日产 Leaf，并在 CAN 总线上接了一块 Raspberry Pi Zero，好采集车辆数据并控制充电。后续会有更多内容！

**空格还是制表符？** 空格，但只是因为多数编辑器里 tab 的默认展开宽度是 4 个空格，会让缩进太深，而我又懒得改。

> 💡 **译注**：这篇访谈里的细节，其实对应着 2019 年 Grafana Labs 的一条工程习惯：先在自家网络里把问题跑通，再把够用的小工具提炼成产品能力。`slim-bean` 这个 ID 在 Loki 早期的提交历史里非常密集，而他名下的 `ossec-metrics` 这类几十行的辅助程序，正是为了「让数据能进 Loki」而写的——隔壁那篇用树莓派跑 OSSEC + Loki 的文章就是同一个人写的，等于把自己家的部署过程直接当成了产品示范。至于 CAN 总线那个项目，它属于典型的车载数据采集玩法：树莓派通过一块 CAN 控制器接上车辆的广播帧，因此能读到车速、电池状态这类公开信号，并在充电时做阈值控制。

## 总结

- 这是一篇人事向的团队介绍，价值在于记录了 Loki 早期核心开发者是谁、技术趣味在哪，而不是技术细节本身。
- 他的路径是典型的「自家网络里长出来的需求」：先有家庭 lab 的真实痛点，再有小工具，最后被提炼进 Loki 的产品能力。
- 文中所有硬件（Raspberry Pi 4、Pi Zero、日产 Leaf 的 CAN 总线）都是 2019 年的语境，价格与型号只能作数量级参考。
- 想跟进他的工作，看 `grafana/loki` 仓库即可；`slim-bean` 名下的几个小仓库更适合当「怎么把数据塞进 Loki」的参考实现。
- 与前一篇 OSSEC 家庭安全监控文章对照着读，能看清「作者本人怎么用自己的产品」这件事——这也是 Grafana Labs 早期博客最有说服力的部分。
