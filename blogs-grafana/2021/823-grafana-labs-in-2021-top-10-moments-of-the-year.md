# Grafana Labs 的 2021：年度十大时刻

> 原文标题：Grafana Labs in 2021: Top 10 moments of the year
> 原文链接：https://grafana.com/blog/grafana-labs-in-2021-top-10-moments-of-the-year/
> 发布日期：2021-12-28

---

## 核心要点

- 1 月推出 Grafana Cloud 永久免费层：含 50GB Loki 日志、10,000 series Prometheus 指标、50GB Tempo traces、3 个 Grafana 看板用户。
- 4 月把 Grafana、Loki、Tempo 三个核心开源产品从 Apache 2.0 切到 AGPLv3，插件、agent 与部分库仍留在 Apache。
- 6 月发布的 Grafana 8.0 带来统一告警、实时流式与细粒度访问控制；全年新增 22 个数据源插件、吸引 374 位贡献者。
- 6 月收购负载测试工具 k6，8 月完成 2.2 亿美元 C 轮融资、估值达 30 亿美元。
- Tempo 从发布到 1.0 只用了 8 个月，年内累计摄入 39 万亿个 span，是上一年的 26 倍。
- 企业栈补齐日志与追踪两块：Grafana Enterprise Logs（由 Loki 驱动）与 Grafana Enterprise Traces（由 Tempo 驱动）；11 月发布 Grafana OnCall beta。

## 导读

这是 Grafana Labs 对 2021 年的年度盘点，按时间顺序串起十件对产品和社区影响最大的事：免费层、改协议、GrafanaCONline、Grafana 8.0、收购 k6、C 轮融资、OnCall、Tempo 1.0、企业栈扩容、内部黑客松。它更像一份「这一年我们做了什么」的公开账本，能帮读者快速定位 Grafana 可观测性栈中每一块的来龙去脉与关键数字。本文不含技术细节，适合作为理解后续各产品年度回顾的背景材料。

---

一起回顾那些定义 Grafana Labs 又一个精彩年份的版本发布、产品、社区故事与重大公告。

## 1. 发布 [Grafana Cloud 的永久免费层](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

我们用一层「真正有用」的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text) 永久免费套餐开启了这一年。这套业界最慷慨的免费全托管可观测性栈包含 50GB [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 日志、10,000 series 的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 指标、50GB [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) traces，以及 3 个 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 看板用户名额。

## 2. 将[核心开源产品重新授权为 AGPL](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

4 月，我们宣布 Grafana、Grafana Loki 和 Grafana Tempo 将从 Apache License 2.0 迁移到 Affero General Public License（AGPL）v3。插件、agent 以及部分库仍保持 Apache 许可。

「[AGPLv3](https://opensource.org/licenses/AGPL-3.0) 是一个[经 OSI 批准的许可证](https://opensource.org/licenses/alphabetical)，满足自由与[开源](https://opensource.org/osd)软件的全部标准，」Grafana Labs 联合创始人兼 CEO Raj Dutt 在随公告发布的[问答](https://grafana.com/blog/2021/04/20/qa-with-our-ceo-on-relicensing/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)中表示。「开源是我们的立身之本，我们相信采用 AGPLv3 能让我们的社区和用户继续享有自公司创立以来就一直拥有的自由与开源软件核心自由。」

> 💡 **译注**：这里换的不是「是否开源」，而是「开源在什么边界内生效」。AGPLv3 与 Apache 2.0 的关键差异在第 13 条：如果修改后的程序以网络服务形式对外提供，就必须向使用者提供对应源码。对于 Loki、Tempo 这类天生以「托管服务」形态交付的产品，这条约束决定了第三方能不能拿去做闭源的托管分叉——这才是选择 AGPL 而非 Apache 的实际意义，插件、agent 留在 Apache 则是为了不拖累集成方的采用成本。

## 3. 举办 [GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)

由于仍然无法面对面相聚，我们在 6 月再次把 GrafanaCONline 带到世界各地的屏幕上，举办了 20 多场在线直播、演示、工作坊，而最重要的是来自社区成员的故事。除了关于 Grafana Labs 产品与服务的[一系列激动人心的公告](https://grafana.com/blog/2021/06/08/grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)，我们还看到了用 Grafana 看板[为太空中的天文学家导航](https://grafana.com/blog/2021/07/13/how-astronomers-use-grafana-dashboards-to-read-the-stars-and-their-data-on-the-sofia-airborne-observatory/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)、帮助远程工作者[养成更好的居家办公习惯](https://grafana.com/go/grafanaconline/2021/grafana-wfh-habits/?pg=blog&plcmt=in-text)，以及[追踪疫情的影响](https://grafana.com/blog/2021/07/01/using-grafana-academics-created-a-next-level-dashboard-tracking-the-impact-of-covid-19-in-romania/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)——当时 COVID-19 正在罗马尼亚肆虐。

## 4. 发布 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

Grafana 8.0 发布时最受关注的功能包括：[统一告警系统](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)；新增与改进的可视化；[实时流式](https://grafana.com/blog/2021/06/28/new-in-grafana-8.0-streaming-real-time-events-and-data-to-dashboards/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)；以及让企业客户能确保组织内每个人都拥有恰当访问级别的细粒度访问控制。

Grafana 的观感也焕然一新：用户界面得到改进；Enterprise 版支持数据源查询缓存，看板加载更快；初始下载体积大幅缩减，启动与加载性能更好。全年我们还新增了 22 个[数据源插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)，并吸引了 374 位 Grafana 贡献者。

## 5. 收购 [k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

今年 GrafanaCONline 上的一个重大公告，是 Grafana Labs 收购 k6——这家总部位于斯德哥尔摩的创业公司打造了面向工程团队的开源负载测试工具。有了 k6（[Grafana 团队长期是它的用户](https://grafana.com/blog/2021/08/23/how-we-use-the-k6-load-testing-tool-for-developing-grafana/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)），我们为开放、可组合的 Grafana 可观测性栈补上了可扩展的测试能力。用户可以从[免费的 Grafana Cloud 试用](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)（参见第 1 条）开始，也可以用 [k6 的开源版本](https://k6.io)完整观测运行中的测试。

> 💡 **译注**：把负载测试并进可观测性栈，解决的是「压测时看不到内部指标」这个断层。以前压测工具只输出自身视角的延迟与错误率，服务端到底哪一段慢得靠另外一套工具查；k6 与 Grafana Cloud 打通后，压测指标和 Prometheus、Traces 落在同一时间轴上，才能把「外部观测到的抖动」和「内部某个 span 变慢」直接对起来。

## 6. 完成 [2.2 亿美元 C 轮融资](https://grafana.com/about/press/2021/08/24/grafana-labs-raises-220m-to-accelerate-global-adoption-and-development-of-open-source-visualization-and-observability-platform/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

8 月，Grafana Labs 宣布完成 2.2 亿美元 C 轮融资，公司估值达到 30 亿美元。与我们[在 2019 年](https://grafana.com/blog/2019/10/24/what-24-million-means-for-our-open-source-community/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)和[2020 年](https://grafana.com/blog/2020/08/17/introducing-the-grafana-accelerator-program-one-of-the-investments-were-making-in-the-community-after-raising-50-million/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)的融资一样，[这一轮资金](https://grafana.com/blog/2021/08/24/how-were-supporting-the-success-of-our-community-and-customers-with-our-recent-funding-rounds/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)将让我们专注于加速开源可观测性平台的开发，并支持社区与客户取得成功。

这对世界各地的 Grafanistas 意味着什么？「有了这一轮新资金，我们很兴奋能继续这段旅程，帮助你重新定义现代可见性与可观测性对你的意义，」Raj 在公告发布时表示。「感谢你们一直激励着我们。」

## 7. 推出 [Grafana OnCall](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

在第二届年度 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上，我们推出了 [Grafana OnCall](https://grafana.com/products/cloud/features/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text#grafana-oncall)，这是一款易用的工具，通过更简洁的工作流和面向开发者的界面，帮助减少 on-call 管理中的重复劳动。

Grafana OnCall 源自 Grafana Labs 对 Amixr Inc. 的收购，让 DevOps 与 SRE 团队更高效地协作、优化 on-call 流程，并最终更快地发现和解决故障。Grafana OnCall 以 beta 预览形式在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 的免费与付费套餐中提供，使用户能受益于它与我们全托管可观测性栈的深度集成。

## 8. 发布 [Tempo 1.0](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

我们的开源追踪方案 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 从发布到 v1.0 只用了八个月。这印证了我们投资开源、持续交付用户所需能力的承诺。用户的回应也很直接：截至目前我们已摄入 39 万亿个 span，比去年增长了 26 倍。

## 9. 用 [Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=in-text) 与 [Grafana Enterprise Traces](https://grafana.com/docs/enterprise-traces/latest/?pg=blog&plcmt=in-text) 扩展 Grafana Enterprise Stack

[Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 现在由 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=in-text)、[Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text)，以及两项新产品——[Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text) 和 [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text) 组成。

![Grafana Enterprise Stack 的组成：可视化、指标、日志、追踪四项产品并列，共用同一套 Grafana 界面与权限模型。日志与追踪两项分别复用开源版的 Loki 与 Tempo 作为存储内核。](/images/posts/grafana/823-grafana-labs-in-2021-top-10-moments-of-the-year/01-enterprise-stack.svg)

Grafana Enterprise Logs 由 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text) 驱动，在日志索引与存储上有独特且高性价比的做法。借助 GEL，组织内所有人都能访问与其相关的全部日志数据；有特定安全策略或身处受监管行业的公司，则可以用内置的 Grafana 界面轻松管理权限与设置，把所需资源授权给具体个人，而不牺牲成本。

同理，许多公司无法把 traces 存在公有云上，需要一个能自托管的方案，这就是 Grafana Enterprise Traces 的用武之地。GET 由 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 驱动，利用 Tempo 的扩展能力，在读取路径上追踪 100% 的请求而不会击穿预算。

## 10. 举办[公司史上首次全员黑客松](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)

因为创新从不停歇。我们在 6 月和 12 月各留出一周，让 Grafanistas 释放创造力、跳出框框思考（但通常还在一个 panel 之内）。在[首次黑客松](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)期间，常规排期与交付整体后推一周，让参与者能专注于自己的项目。

许多团队大胆地跨职能组队（比如销售配工程和 IT；产品市场配解决方案工程；UX 配研发），却能无缝地一起构思、构建并解决与产品、社区和业务相关的技术难题。最终大奖在全员大会上投票产生，其他团队则获得了[最佳集成/插件](https://grafana.com/blog/2021/10/22/grafana-hackathon-2021-meet-the-alchemists/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)、最佳 Pitch 等奖项。

现在我们很期待 2022 年会带来什么！

*我们也非常希望你能加入我们的团队，因为 Grafana Labs 正在招聘！我们是一支全远程团队，成员分布在全球 6 大洲 40 多个国家。* *[在这里查看我们的职位空缺](https://grafana.com/about/careers/?pg=grafana-labs-in-2021-top-10-moments-of-the-year&plcmt=in-text)**。*

## 总结

- **这一年的主轴是「把栈拼齐」**：指标（Prometheus）、日志（Loki）、追踪（Tempo）、负载测试（k6）、告警值班（OnCall）逐块归位，加上 Grafana Cloud 免费层做入口，形成一条从「免费用起来」到「企业自托管」的完整路径。
- **协议变更需要看边界**：AGPLv3 只作用于 Grafana、Loki、Tempo 三个核心产品本体，插件、agent、部分库仍在 Apache 2.0。评估合规影响时，先确认自己用的是「产品本体」还是「周边集成件」。
- **数字背后是节奏**：Tempo 从发布到 1.0 只用八个月，全年摄入 39 万亿 span（26 倍增长）；加上 374 位贡献者、22 个新插件、一次 2.2 亿美元融资，2021 年的投入明显集中在「把产品面铺开」，而非深挖单一产品。
- **企业版补齐的是部署约束**：GEL 与 GET 存在的理由不是功能更多，而是让需要自托管、受监管或有安全策略的组织能在同一套 Grafana 界面上管日志与追踪的权限与成本。
