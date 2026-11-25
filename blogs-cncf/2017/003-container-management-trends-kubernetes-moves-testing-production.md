# 容器管理趋势：Kubernetes 走出测试环境，进入生产

> 原文标题：Container management trends: Kubernetes moves out of testing and into production
> 原文链接：https://www.cncf.io/blog/2017/01/17/container-management-trends-kubernetes-moves-testing-production/
> 发布日期：2017-01-17
> 原文作者：Sarah Conway

---

## 核心要点

- CNCF 在 CloudNativeCon + KubeCon（2016 年 11 月 8–9 日）现场回收 170+ 份问卷，73% 的受访者来自技术公司而非企业 IT。
- 对 Kubernetes 的投入承诺从 2016 年 3 月 Google 调查的 48% 升到 11 月的 83%，八个月涨 35 个百分点。
- 生产环境中的 Kubernetes 部署在八个月内接近三倍；同期开发/测试环境的使用也在增长。
- 部署地点迁移明显：Amazon 托管稳步增长，Google Cloud 与 Microsoft Azure 的托管量在八个月内都翻倍，自建从工作站转向数据中心刀片机。
- 容器总量同步放大：小于 50 个的部署增长 27%，大于 250 个的翻倍；12% 的受访者部署超过 1000 个容器，另有 19% 超过 5000 个。

## 导读

这是 CNCF 第一次给容器管理市场「量体温」：借 CloudNativeCon + KubeCon 的现场做问卷，再把它和 Google 在 2016 年 3 月、6 月做的两次 Kubernetes 调查放在一起比对。结论是容器管理在八个月里跨过了一道门槛——Kubernetes 从「用不用」的讨论变成了「怎么用到生产」，生产环境部署接近三倍，托管地点从开发者工作站搬到数据中心和公有云。读完你会拿到五组可直接引用的数字，以及一个比数字更重要的判断：这些数字来自已经对 Kubernetes 感兴趣的样本，它衡量的是采用深度，不是市场份额。文末还附了 2017 年 2 月太平洋西北 Roadshow 与 3 月柏林站的报名信息与折扣截止日。

---

配合 [CloudNativeCon + KubeCon](http://events.linuxfoundation.org/events/cloudnativecon)（2016 年 11 月 8–9 日），云原生计算基金会（[CNCF](https://www.cncf.io/)）对参会者做了一次问卷调查。170 多位会议参会者完成了问卷，其中多数受访者（73%）来自技术公司（而非企业 IT 部门），包括云管理技术的供应商。

这项研究的目标是了解 Kubernetes 及其他容器管理平台的部署状况，以及容器部署的整体进展。

虽然这是 CNCF 第一次测量容器管理市场的温度，但把它与 Google 自己在 2016 年 3 月以及 2016 年 6 月两次 [Kubernetes 调查](http://blog.kubernetes.io/2016/04/container-survey-results-march-2016.html)对比，能看出这个领域的重要趋势。原始调查数据可从原文提供的下载链接获取（staging 抓取时该链接地址未保留，此处不代填）。

## 云管理平台

*容器管理平台的偏好*（原文此处为图表）

CloudNativeCon + KubeCon 的这次调查与 Google 的几次调查一样，目标人群都是对 Kubernetes 已有兴趣的人；尽管如此，观察容器管理市场这一细分在短短八个月里的变化仍然很有意思，包括：

- 对 Kubernetes 的投入承诺从 48%（Google 调查，3 月）增长到 83%（CloudNativeCon + KubeCon 调查）
- 从自研管理方式（Shell 脚本与 CAPS）持续转向商用现成（COTS）方案（Kubernetes、Docker Swarm、Mesos 等）

> 💡 **译注**：这组 48% → 83% 的数字最容易被误读，所以值得说清它的边界。两次调查的样本都是「已经关心 Kubernetes 的人」——一次是 Kubernetes 官方博客的读者，一次是自费飞到西雅图参会的 KubeCon 现场听众——都属于自我选择样本，因此它衡量的是**这批人内部采用深度的变化**，不等于 Kubernetes 在当时全部容器用户中的占有率。真正能跨样本比较的是趋势方向（同一人群里态度变了吗），而不是绝对水位。另一个隐含信息是：如果连兴趣人群里都有 17% 尚未承诺 Kubernetes，说明 2016 年底编排层的竞争（Swarm、Mesos、Nomad）仍未被判定结束。
>
> 另外，`CAPS` 是原文保留的缩写（container-as-a-service platforms，即把容器托管能力当作服务交付的一类平台），与后面的 `COTS`（commercial off-the-shelf，商用现成软件）构成一对：一端是团队自己写脚本、拼平台，另一端是直接采购成熟产品。这条迁移线才是本节的主线，比 83% 本身更能说明市场的成熟方式。

下图把这五组信号并排放在同一条时间轴上，左侧是唯一的绝对数值（承诺度），右侧是原文给出的相对变化（倍数与增幅），注意它们的量纲不同、不能相加。

{{< figure src="/images/posts/cncf/003-container-management-trends-kubernetes-moves-testing-production/01-survey-signals.svg" caption="CNCF 2016 年 11 月调查的五组信号：只有最上面一行是绝对占比，其余四行都是八个月内的相对变化，读的时候不要把它们混成同一个指标。" >}}

## 部署位置

CloudNativeCon + KubeCon 的调查还揭示了容器管理的其他成熟迹象，尤其是在本地环境与云平台上部署位置的变化：

*容器部署平台*（原文此处为图表）

值得强调的趋势包括：

- Amazon 上的托管逐步增长，而 Google Cloud 上的部署在仅仅 8 个月内翻倍
- 从 2016 年 3 月到 11 月，Microsoft Azure 上的托管量翻倍
- 在以本地环境为主的应用中，容器托管从*临时性*的工作站转向数据中心刀片机——这代表从纯实验性部署，走向更严肃的开发乃至生产环境（见下一节）。

## Kubernetes 在生产环境支撑容器

CloudNativeCon + KubeCon 调查中最值得关注的可观察趋势，毫无疑问是 Kubernetes 部署的成熟：既有更多受访者为开发测试投入 Kubernetes，也有生产环境中的 Kubernetes 在八个月里接近三倍。

*Kubernetes 从开发/测试向生产的迁移*（原文此处为图表）

## 容器使用量持续上升

不仅更多公司在产品与服务生命周期的各个阶段使用容器，它们整体上使用的容器数量也更多了：小规模部署（少于 50 个）上升 27%，而大规模部署（多于 250 个）翻了一倍以上。事实上，CloudNativeCon + KubeCon 调查中有 12% 的受访者表示部署了超过 1000 个容器，另有 19% 超过 5000 个。

*容器部署规模的增长*（原文此处为图表）

> 💡 **译注**：注意「12% 超过 1000 个」和「19% 超过 5000 个」这两个数字是**分别列出的、互不重叠的区间**，不是累积分布——否则 5000+ 的人数会多于 1000+，逻辑上不成立。原文用 "an additional 19%" 明确了这一点：两者相加 31% 的受访者已在千级以上的容器规模运行。这个数字之所以重要，是因为千级容器是很多调度系统与监控方案的分界线——单机 docker run、单集群手工运维在这个量级上开始失效，Kubernetes 的调度器、etcd 规模和 Service 抽象才真正派上用场。

## 即将举行的活动——来现场了解更多生产中的 Kubernetes

想进一步了解如何在生产环境使用 Kubernetes 和其他云原生技术？来参加我们即将举行的活动：[Cloud Native/Kubernetes 101 Roadshow: Pacific Northwest 2017](https://www.cncf.io/event/cloud-nativekubernetes-101-roadshow-pacific-northwest-2017)（2 月 7 日–2 月 9 日），或者 [CloudNativeCon + KubeCon Europe 2017](https://www.cncf.io/event/cloudnativecon-europe-2017)。

这趟三城培训之旅将依次落地波特兰、西雅图与温哥华，讨论云用户如何落地云原生计算。会现场讲解 Amadeus、LeShop、Produban/Santander 和 FICO 的真实 Kubernetes 用例。这些 30 美元的培训课，适合刚刚开始探索「把容器作为微服务架构的一部分来编排、而不是用 VM」的终端用户、开发者和学生。报名详情见[这里](https://www.cncf.io/event/cloud-nativekubernetes-101-roadshow-pacific-northwest-2017)。

CNCF 的旗舰会议 CloudNativeCon + KubeCon 将于 3 月 29–30 日在柏林举行。会议汇集来自多个开源云原生社区的顶尖技术人，推动云原生计算的教育与进步。企业 900 美元、个人 450 美元的[折扣注册](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-europe/attend/register)将于 2 月 3 日截止。

---

## 总结

- **这份调查真正的结论是「重心位移」，不是「占比」**：48% → 83% 的提升发生在同一类兴趣人群内部；而生产环境部署接近三倍、Azure 与 Google Cloud 托管各自翻倍，说明变化发生在使用深度而非用户基数上。
- **三条迁移线互相印证**：管理方式从 Shell 脚本/CAPS 走向 COTS，部署地点从工作站走向数据中心刀片与公有云，环境从测试走向生产。单看任何一条都可能只是噪声，三条同向才构成「成熟」的判断。
- **规模是分水岭**：>250 个容器的部署翻倍、31% 的受访者已在千级以上，这才是 Kubernetes 不可替代的区间——调度、服务发现、滚动升级在这个量级之前都可以用更土的办法糊过去。
- **引用这些数字时必须带上样本说明**：170+ 份问卷、73% 来自技术公司、现场自我选择样本。脱离这个前提去说「83% 的企业在用 Kubernetes」是常见误用。
- **别忽略邀请函性质**：本文同时是 2 月 Roadshow（$30 培训）与 3 月柏林站（企业 $900 / 个人 $450，2 月 3 日截止）的推广，数字服务的是一场仍在扩张的社区生意。
