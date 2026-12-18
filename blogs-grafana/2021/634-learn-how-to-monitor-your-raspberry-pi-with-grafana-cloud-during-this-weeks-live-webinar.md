# 本周直播：用 Grafana Cloud 监控你的树莓派

> 原文标题：Learn how to monitor your Raspberry Pi with Grafana Cloud during this week’s live webinar
> 原文链接：https://grafana.com/blog/learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar/
> 发布日期：2021-04-08

---

## 核心要点

- 免费 webinar 时间：2021 年 4 月 8 日 16:30 UTC，主题是「How to connect and monitor your Raspberry Pi with Grafana」，由 Grafana Labs 的讲者现场演示。
- 承诺的内容是「几分钟内跑起一个能用的 dashboard」，覆盖把数据接到 Grafana Cloud 的几种不同方式。
- 难点不在装 Grafana，而在接入：用 Grafana Agent 把树莓派接到 Grafana Cloud，再套上 integration 就能直接拿到预置的指标、dashboard 和告警。
- 推荐起步用的 integration 是 Linux integration，适合先跑通再扩展。
- 免费账号额度：Prometheus 或 Graphite 指标 10K series + 50GB 日志，永久免费。

## 导读

这篇是一则 webinar 预告，回答的是「手里有块树莓派，想监控它，从哪一步开始最省事」。结论是别从裸装 Grafana 起步：用 Grafana Agent 把树莓派接到 Grafana Cloud、再挂 Linux integration，预置的 dashboard 和告警就直接可用，几分钟能见效。读完你会知道这场直播具体讲什么、什么时候开始，以及在没有账号、没有集群的情况下，一条最小的上手路径长什么样。

---

[Raspberry Pi](https://www.raspberrypi.org/) 价格低、体积小，已经成了折腾各种软件实验的爱好者常用工具。在我们的博客上，也展示过一些用 Grafana 做监控的树莓派项目，比如[家庭实验室安全监控](https://grafana.com/blog/2019/08/22/homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi/?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)和[3D 打印监控](https://grafana.com/blog/2020/09/24/how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing/?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)。

想开始自己的监控项目，可以照着[这篇在树莓派上安装 Grafana 的教程](https://grafana.com/tutorials/install-grafana-on-raspberry-pi/?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)做。如果你不想走完整套安装流程，可以看看 [Grafana Cloud](https://grafana.com/products/cloud/?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)——它的定位就是最省事地开始做 dashboard、观察指标、日志与链路。当你[注册 Grafana Cloud 账号](https://grafana.com/signup/cloud/connect-account?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)，可以永久免费获得 10K series 的 Prometheus 或 Graphite 指标以及 50GB 日志。免费账号还附带一个不断增长的 integration 库（预置 dashboard 与告警），你可以很轻松地用 [Grafana Agent 连接并监控树莓派](https://grafana.com/blog/2021/01/26/how-to-connect-and-monitor-your-raspberry-pi-with-grafana-cloud/?pg=learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar&plcmt=in-text)。入门的好选择是 Linux integration。

如果你想了解更多，别错过我 4 月 8 日 16:30 UTC 主讲的免费 webinar——《[How to connect and monitor your Raspberry Pi with Grafana](https://grafana.com/go/webinar/how-to-connect-and-monitor-your-raspberry-pi-with-grafana/?pg=blog&plcmt=in-text)》。我会带你走一遍怎么在几分钟内搞出一个能用的 dashboard、把数据接到 Grafana Cloud 的所有不同方式，以及如何通过 integration 直接拿到预配置的指标、dashboard 和告警。希望你来！

> 💡 **译注**：这里值得注意的不是 webinar 本身，而是「integration」这个词在 Grafana Cloud 里的含义——它是一份打包好的「采集配置 + dashboard + 告警规则」，装上就同时有了数据和看图的方式。为什么这很重要：自建监控最耗时的部分从来不是画出面板，而是决定采哪些指标、阈值定多少、面板怎么排。integration 把这部分经验固化成可复用资产，代价是你得接受它对「该看什么」的判断。这也解释了文中为什么先推荐 Linux integration，而不是让你从空白 dashboard 开始。

---

## 总结

- **这一篇是流量入口，不是教程**：真正的技术信息只有一句话——用 Grafana Agent 接入、再用 integration 拿现成看板，其余都是链接。
- **免费额度足够跑通个人项目**：10K series 指标 + 50GB 日志是永久免费，不在「试用期」范畴，树莓派这种量级的指标远用不满。
- **Agent 与 integration 是两个不同层次**：Agent 负责把数据送出去，integration 负责告诉你看什么、什么时候该告警，两者要一起用才有「几分钟出 dashboard」的效果。
- **直播价值在于几种接入方式的对比**：文中说会讲「所有不同方式」，这恰恰是文档里最难写清楚的部分——选哪种取决于你的网络、是否已有 Prometheus、以及愿不愿意在设备上跑守护进程。
- 一句话：先把数据接上云、拿现成 integration 跑通，再回头考虑要不要自建，这是树莓派这类边缘设备最现实的上手顺序。
