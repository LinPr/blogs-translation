# SkySilk Cloud Services 如何用 Grafana 仪表盘做监控

> 原文标题：How SkySilk Cloud Services uses Grafana dashboards
> 原文链接：https://grafana.com/blog/how-skysilk-cloud-services-uses-grafana-dashboards/
> 发布日期：2020-02-28
> 原文作者：Stefano Mitchell（SkySilk Cloud Services 客户支持工程师）

---

## 核心要点

- SkySilk 用 Grafana 仪表盘维护「区域系统健康」的全局视图，办公室甚至常驻一台电视循环展示本地区域的 dashboard。
- 他们不只对内用：通过 Grafana API 把实时分析与报表数据直接推给客户自己的 dashboard。
- Grafana 与 Icinga Web 2 集成，把性能指标与主机状态、系统服务指标放在同一页，排障时不必在多个系统间来回翻。
- dashboard 的主要用途是下钻定位根因，尤其是网络类问题，并配合 alert 让团队及时响应。
- SkySilk 提供一键模板，用户可直接拉起一台已装好 Grafana 的机器，省掉自行搭建监控栈的时间。

## 导读

这是一篇客户案例：一家小型云主机服务商怎么把 Grafana 用在真实业务里。结论不是「Grafana 很好用」这种空话，而是三个具体做法——办公室电视常驻展示区域健康、用 API 把数据嵌进客户面板、和 Icinga Web 2 拼成单页排障视图。读完你能拿到的是「监控工具如何嵌进既有运维流程」的一个可抄的样板，以及为什么把主机状态和性能指标放在同一页能省下真正的排障时间。

---

团队能否快速拿到指标，与问题能否被快速解决之间的相关性，早就不是什么秘密了。以清晰、高效的方式展示准确的监控指标，能帮助团队在告警和问题出现时实时响应。

SkySilk Cloud Services 是一家云服务提供商，内部用 Grafana 仪表盘来维持对区域系统健康的整体把握。这套[自由且开源的软件](https://www.skysilk.com/blog/2019/new-linux-vps-hosting-templates/)让数据源的分析与监控既高效又好看。我们甚至到了这个程度：在办公室里放一台电视，专门展示本地区域的 dashboard。

## 实时分析与监控

「Grafana 对我们来说是一个无价的工具，用来监控内部基础设施、健康状况以及用户侧的正常运行时间，」SkySilk Cloud Services 的项目经理 Matt A. 说。「我们在一台托管于 SkySilk 服务器的 Grafana 上跑 dashboard，用来监控 SkySilk 内部发生的事情；同时也用 Grafana API，把特定的实时分析与报表信息直接送到用户自己的 dashboard 上。它干净的 UI 设计以及所提供的灵活功能，已被证明是我们日常业务中不可或缺的一部分。」

SkySilk 不仅在办公室内用 Grafana 仪表盘监控服务与性能，也用它下钻、定位某些问题的根因，主要是网络相关的问题。这些 dashboard 会和告警搭配使用，让团队保持信息同步、能够快速响应。我们把 Grafana 与 Icinga Web 2 集成，把性能指标和主机状态、系统服务指标显示在一起。这套组合让排查大多数工单所需的相关信息都能收在一个页面上：少花时间找信息，多花时间修该修的东西。

> 💡 **译注**：这里的价值不在「集成」本身，而在**故障时的信息寻址成本**。传统排障是「Icinga 里看到主机 DOWN → 猜是网络还是负载 → 切到 Grafana 看网卡丢包/延迟曲线 → 再切回去确认服务状态」，每切一次就要重新对一遍时间轴和主机名，而这两步的时间对齐恰恰最容易出错。把两个数据源画在同一页、共用同一时间轴之后，判断「是网络抖动导致的探活失败，还是服务真的挂了」从多次跳转变成了同屏对比——这才是「单页」的意义。

{{< figure src="/images/posts/grafana/357-how-skysilk-cloud-services-uses-grafana-dashboards/01-usage-topology.svg" caption="一套自托管 Grafana 同时供三个消费方使用：办公室大屏、经 API 取数的客户面板，以及与 Icinga Web 2 拼成一页的排障视图。" >}}

这也解释了为什么「同一套 dashboard」比「三套定制页面」更划算：数据源和告警规则只维护一份，三个消费方各自只决定怎么看。

## 简洁与社区

在 SkySilk Cloud Services，我们是开源的坚定支持者，包括鼓励用户[分享自己的想法、项目和 App](https://www.skysilk.com/blog/2019/user-spotlight-developer-community/)。这也是我们愿意公开自己内部如何使用开源技术的原因。

我们希望把托管平台做得简单，让任何技能水平的用户都能轻松部署和管理机器。

Grafana 的开源社区可以用它为无限多的场景搭出漂亮、优雅的 dashboard。正因如此，SkySilk 提供了一键模板，让用户能快速部署一台跑着 Grafana 的机器。少花时间搭分析与监控，就多花时间用 Grafana 及其庞大的插件目录去开发你的下一个好项目。

SkySilk 一直很期待看到社区成员的项目，也邀请你[在 Discord 上](https://invite.gg/SkySilk)分享。

SkySilk Cloud Services 是一家「精品式」云服务提供商，提供简单、可扩展且价格可负担的云计算方案。我们的社区里有开发者、企业、玩家、教育工作者、学生，以及 Linux 爱好者。因此，SkySilk 提供的工具覆盖了整个技术栈。

---

## 总结

- **这套用法的核心是把监控变成「公共信息」**：一台常驻电视把区域健康从某个人的浏览器标签页变成整个办公室的共享背景，问题不再依赖某个人恰好打开面板才被发现。
- **Grafana 在这里是产品的一部分，不只是运维工具**：通过 API 把指标投进客户 dashboard，监控直接变成了对外的服务体验，这要求 API 层的权限与查询成本被认真对待。
- **多数据源同页的价值取决于时间轴是否对齐**：Icinga 的主机状态是离散事件、性能指标是连续曲线，二者放在一张图上才有对比意义，否则只是把两个系统并排摆着。
- **适用边界**：这是一篇案例介绍，不含架构细节、版本号或性能数据；想复制这套做法，还需要自己解决 Icinga 数据源接入、告警路由和电视端只读看板的权限问题。
- 一句话：Grafana 在这家小云厂商手里干的是「把分散的健康信号收进一块屏」的活。
