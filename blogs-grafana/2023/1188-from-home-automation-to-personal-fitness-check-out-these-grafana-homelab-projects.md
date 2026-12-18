# 从家庭自动化到个人健身：来看看这些 Grafana homelab 项目

> 原文标题：From home automation to personal fitness: Check out these Grafana homelab projects
> 原文链接：https://grafana.com/blog/from-home-automation-to-personal-fitness-check-out-these-grafana-homelab-projects/
> 发布日期：2023-05-16

---


## 核心要点

- Grafana 社区成员——包括我们自己的 Grafana Labs 工程师——已经找到了监控一切的方法，从酸面团酵头到自家 Tesla Model 3 的充电状态，不一而足
- 下个月来参加 GrafanaCON 2023（我们一年中最大的社区活动），一起探索 homelab 项目与 Grafana 的创意用法
- Grafana 用户不断探索把仪表盘能力用起来的新颖方式——而且，在有些情况下，他们还会把灵感带回家
- Homelab 与个人项目是实验 Grafana 的理想场景
- 它们常常能激发远超办公室四壁的 Grafana 使用场景灵感

## 导读

Grafana 用户不断探索把仪表盘能力用起来的新颖方式——而且，在有些情况下，他们还会把灵感带回家。

---

Homelab 与个人项目是实验 [Grafana](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt) 的理想场景。它们常常能激发远超办公室四壁的 Grafana 使用场景灵感。Grafana 社区成员——包括我们自己的 Grafana Labs 工程师——已经[找到了监控一切的方法](https://grafana.com/blog/2022/12/30/grafana-dashboards-in-2022/?pg=blog&plcmt=body-txt)，从[酸面团酵头](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=from-home-automation-to-personal-fitness-check-out-these-grafana-homelab-projects&plcmt=in-text)到[自家 Tesla Model 3 的充电状态](https://grafana.com/blog/2022/06/02/how-to-monitor-a-tesla-with-grafana-cloud/?pg=from-home-automation-to-personal-fitness-check-out-these-grafana-homelab-projects&plcmt=in-text)，不一而足。

那为什么就此打住呢？

下个月来参加 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)（我们一年中最大的社区活动），一起探索 homelab 项目与 Grafana 的创意用法。GrafanaCON 将于 6 月 12 日至 6 月 14 日直播，其中包含覆盖多种有趣项目的场次，包括在 LED 点阵屏上可视化 Grafana 数据、用树莓派实现家庭自动化，以及用 Grafana Cloud 追踪个人健身目标。（毕竟，不然你还能怎么为铁人三项做准备？）

> 💡 **译注**：**homelab** 指爱好者在家自建的小型实验室——通常是一台或几台 NAS、迷你主机、树莓派，跑着 Proxmox、Docker、Kubernetes，用来折腾各种自托管服务。它之所以是 Grafana 的天然试验场，是因为这里数据源零碎（温湿度传感器、NAS、路由器、UPS、健身手环）、成本敏感、且允许随便破坏，是练手仪表盘设计与采集链路的绝佳环境。

这类项目在监控链路上的典型形态非常一致：

```
   家庭 / 个人场景数据源                 采集与存储              可视化
   ┌───────────────────┐          ┌──────────────────┐   ┌──────────────┐
   │ 温湿度传感器      │          │ Prometheus /     │   │ Grafana      │
   │ 智能家居中枢      │──push──▶ │ InfluxDB /       │──▶│ dashboard    │
   │ 树莓派 GPIO       │          │ Grafana Cloud    │   │ （自建或云） │
   │ 健身手环 / 跑步   │          │                  │   └──────────────┘
   │ 车辆 API / 电表   │          └──────────────────┘
   └───────────────────┘
          零散、异构、量小                 统一成 metrics / logs
```

homelab 项目的共同点是：数据源五花八门，但一旦收敛成时序数据，剩下的问题就和生产环境里的监控一模一样了。

---

## 总结

**关键结论**

- Grafana 社区成员——包括我们自己的 Grafana Labs 工程师——已经找到了监控一切的方法，从酸面团酵头到自家 Tesla Model 3 的充电状态，不一而足
- 下个月来参加 GrafanaCON 2023（我们一年中最大的社区活动），一起探索 homelab 项目与 Grafana 的创意用法
- Grafana 用户不断探索把仪表盘能力用起来的新颖方式——而且，在有些情况下，他们还会把灵感带回家

*（本段由正文结构与核心要点自动整理。）*
