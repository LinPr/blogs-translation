# 值得一看：更多公开的 Grafana 仪表盘

> 原文标题：Worth a Look: More Public Grafana Dashboards
> 原文链接：https://grafana.com/blog/worth-a-look-more-public-grafana-dashboards/
> 发布日期：2019-07-31

---

## 核心要点

- 这是 2019 年第二期「公开仪表盘」盘点，收录四个把真实生产数据挂在网页上的组织：Fermilab、Open Science Grid、Smart Energy Informatics Lab 和 catalystBIT。
- Fermilab 把 HEPCloud 的资源分布做成公开仪表盘——HEPCloud 负责为粒子物理实验从商业云、社区云、网格联邦和高性能计算机中调配算力。
- Open Science Grid 一年交付超过 10 亿 CPU 小时，覆盖全美 100 多个站点（含 Fermilab），并公开了大量 Grafana 仪表盘，其中包括按学科分类的那一张。
- 印度孟买的 Smart Energy Informatics Lab 用公开仪表盘实时展示其在一间智慧教室综合体里测得的用电数据。
- 斯德哥尔摩的 catalystBIT 把「智能」楼宇里从空间温度到安防摄像头的数据汇总起来，用 Grafana 做楼宇分析可视化，并提供在线 demo。
- 前作是 2019 年 5 月的公开仪表盘盘点，以及 6 月对 GitLab「极其透明」的公开仪表盘的专门拆解。

## 导读

这篇是系列盘点的第二期，篇幅很短，本质是一份带链接的清单：四个把内部运营数据直接摊开给公众看的组织，从高能物理实验室到商业楼宇分析厂商。它的价值不在于技术细节，而在于示范——Grafana 的公开仪表盘长什么样、公开到什么粒度、对外能起到什么沟通作用。读完你可以顺着链接去看真实的生产仪表盘，也可以想想自己团队有哪些指标可以公开。

---

几个月前，我们写过一些 [Grafana 仪表盘](https://grafana.com/blog/2019/05/16/worth-a-look-public-grafana-dashboards/)，它们被大型组织出于各种原因公开出来，里面是真实的在线数据。之后我们又跟进写了一篇，深入看了 [GitLab 的公开仪表盘](https://grafana.com/blog/2019/06/24/a-look-inside-gitlabs-public-dashboards/)——一家自称「荒谬地透明」的公司。

看 Grafana 用户如何搭建可视化总是很有意思，所以我们决定再做一期盘点。去看看这些仪表盘，找点灵感。

> 💡 **译注**：这里的「公开仪表盘」不是截图或示例数据，而是直接嵌在官网上的 Grafana 页面，刷新就拉到真实生产指标。它对内是运维窗口，对外是一种信任表达——把系统真实状态交给访客自查，同时也意味着指标命名、单位、阈值这些原本只有内部人看得懂的东西必须重新设计成人人能读懂的形态。

## Fermilab

[Fermilab](http://www.fnal.gov/) 是美国能源部设在伊利诺伊州的国家实验室，专攻高能粒子物理。它的项目之一是 [HEPCloud](https://hepcloud.fnal.gov/)——一个为粒子物理实验调配计算资源的平台，资源来自商业云、社区云、网格联邦以及高性能计算机。实验室在自家网站的 Grafana 仪表盘上展示 [HEPCloud 的资源分布](https://fifemon.fnal.gov/hcf/d/BVpZaF9mk/hepcloud-resource-summary?refresh=5m&orgId=1)。

## Open Science Grid

[Open Science Grid](https://opensciencegrid.org/) 是美国一个面向数据密集型研究的分布式计算联盟，帮助科研项目获得全国 100 多个站点（包括 Fermilab）上的高吞吐计算与存储资源。OSG 一年交付超过 10 亿 CPU 小时，该组织公开了大量 Grafana 仪表盘，其中包括下面这张展示所服务的不同科学领域的图。

## Smart Energy Informatics Lab

[Smart Energy Informatics Lab](http://seil.cse.iitb.ac.in/) 是印度孟买的一个实验室，研究聚焦于基于 IoT 的建筑节能方案。该组织分享了[公开的 Grafana 仪表盘](http://seil.cse.iitb.ac.in/our-interventions/)，实时可视化其在孟买 Kanwal Rekhi 信息技术学院（KReSIT）搭建的一处智慧教室综合体的用电情况。

## catalystBIT

[catalystBIT](https://catalystbit.com/smart-buildings/) 总部位于瑞典斯德哥尔摩，为商业地产提供商业智能技术：它从「智能」楼宇里的 IoT 传感器采集并汇总各类数据——从空间温度到安防摄像头——再用 Grafana 仪表盘把这些楼宇分析数据可视化。可以去看看该公司的[演示](https://catalystbit.com/demo/)，以及这段展示仪表盘的视频。

## 把你的仪表盘放上来！

有哪个仪表盘让你特别自豪？[在 Twitter 上](https://twitter.com/grafana)分享给我们，说不定会出现在下一期盘点里。

## 总结

- 四个案例覆盖了公开仪表盘的典型用途：科研设施的资源调度（Fermilab）、联盟级基础设施的产出统计（OSG）、IoT 能耗监测（SEIL）、商业产品的能力演示（catalystBIT）。
- 公开数据的粒度值得注意：Fermilab 公开的是资源分布，OSG 公开的是按学科切分的算力去向，都是对外可解释、又不暴露敏感细节的维度。
- 对打算公开自家仪表盘的团队，这篇的实际建议隐含在案例里：选那些对访客有意义的聚合维度，而不是把内部运维面板原样搬出去。
- 这是系列第二期，前两篇分别是公开仪表盘总览和 GitLab 公开仪表盘的专门拆解，可以连起来看形成完整图景。
