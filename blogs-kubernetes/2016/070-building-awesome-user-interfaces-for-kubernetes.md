# SIG-UI：为 Kubernetes 打造优秀用户界面的地方

> 原文标题：SIG-UI: the place for building awesome user interfaces for Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/04/building-awesome-user-interfaces-for-kubernetes/
> 发布日期：2016-04-20
> 原文作者：Piotr Bryk（Google）

---

## 核心要点

- Kubernetes 功能已经足够多（公有云/私有云/混合云/裸金属、Web 服务与批处理混合负载、零停机滚动更新），但把它们呈现成人能用的界面很难。
- SIG-UI 的使命是把所有 Kubernetes 图形界面的用户体验彻底改进，让这些界面同时服务 dev、ops 与资源管理者，并且对新人也足够直观。
- 此前的 UI 要么是绑死公司流程的内部工具，要么是只做 API 前端的专用界面，缺少一个可独立使用、也可作为厂商定制基座的通用 UI。
- Dashboard UI 项目由此启动，v1.0 已作为集群 addon 随 Kubernetes 一起发布，并在 KubeCon EU 上做过分享。
- 团队向用户发了问卷做优先级排序，收到 200 多份回答，直接塑造了 Dashboard 的路线图。
- 当前 Dashboard UI 已不再随 Kubernetes 以 addon 形式发布（这一点应作为历史背景阅读）。

## 导读

这篇文章是 Kubernetes SIG 系列介绍中的 UI 篇，回答的是「Kubernetes 的图形界面该由谁做、做成什么样」。作者的思路不是罗列功能，而是先摆出一个矛盾：Kubernetes 的能力越丰富，越难设计出一套既能对新人渐进式暴露概念、又能让专家有足够控制力的界面。文章给出的答案是一个专门的 SIG、一个通用的 Dashboard UI 底座、以及把用户问卷当作路线图输入的工作方式，并给出邮件列表、Slack 频道和例会三个参与入口。读完你能拿到 2016 年 Kubernetes UI 生态的格局判断，以及一条可复用的开源项目方法论：先做通用底座，再让厂商在它之上做定制。

---

***编者按：**本周我们聚焦 [Kubernetes Special Interest Groups](https://github.com/kubernetes/kubernetes/wiki/Special-Interest-Groups-(SIGs))；今天的文章由 SIG-UI 团队撰写，介绍他们的使命并展示他们所做的有意思的项目。*

Kubernetes 处理生产负载已经很久了（见[案例研究](http://kubernetes.io/#talkToUs)）。它跑在公有云、私有云、混合云以及裸金属上，能处理各种类型的负载（Web 服务、批处理以及混合型），并支持[零停机滚动更新](https://www.youtube.com/watch?v=9C6YeyyUUmI)。它把服务发现、负载均衡和存储抽象掉，使跑在 Kubernetes 上的应用不被某个特定云厂商或环境绑死。

Kubernetes 提供的丰富功能非常棒，但实现一个对用户友好、易于使用的界面却相当有挑战。所有功能该如何呈现给用户？我们怎样才能向新加入者逐步暴露 Kubernetes 的概念，同时又不削弱专家的能力？还有许多类似这样的挑战，是我们想解决的。这就是我们为 Kubernetes 用户界面成立一个 special interest group 的原因。

**认识 SIG-UI：为 Kubernetes 打造优秀用户界面的地方**

SIG UI 的使命很简单：我们要彻底改进所有 Kubernetes 图形界面的用户体验。我们的目标是做出这样的 UI——被开发者、运维和资源管理者在各种环境中使用，同时又足够直观，让刚接触 Kubernetes 的人也能理解和使用。

SIG UI 成员此前一直在各自独立地为 Kubernetes 做各种各样的 UI。到目前为止，我们看到的项目要么是与公司工作流紧耦合的内部定制工具，要么是专用的 API 前端。我们意识到，需要一个通用的 UI：它既能独立使用，也能作为厂商定制的标准基座。于是我们启动了 [Dashboard UI](http://github.com/kubernetes/dashboard) 项目。1.0 版本最近已经发布，并作为集群 addon 随 Kubernetes 一起提供。Dashboard 项目最近还在 [KubeCon EU 的一场演讲](https://www.youtube.com/watch?v=sARH5zQhovE)中亮相，我们对它的未来有相当大的计划！

|  |
| Dashboard UI v1.0 主界面，展示一个 Kubernetes 集群中运行的应用。 |

自 Dashboard UI 首次发布以来，我们一直在认真思考下一步做什么，以及 Kubernetes 的 UI 用户怎么看我们的计划。我们为此做了很多内部讨论，但最重要的是直接触达用户。我们设计了一份问卷，问了一些人口统计问题，以及用于排定用例优先级的问题。我们收到了覆盖各类用户角色的 200 多份回答，这些回答反过来塑造了 Dashboard UI 的[当前路线图](https://github.com/kubernetes/dashboard/blob/master/docs/devel/roadmap.md)。我们来自 LiveWyer 的成员把结果总结成了一张[漂亮的信息图](http://static.lwy.io/img/kubernetes_dashboard_infographic.png)。

**与我们联系**

我们相信协作是 SIG UI 成功的关键，因此邀请所有人来与我们联系。无论你是想反馈意见的 Kubernetes 用户、想开发自己的 UI，还是只想参与 Dashboard UI 项目的协作，都欢迎随时联系。联系方式有很多：

- 发邮件到 [sig-ui 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-ui)
- 在 [Kubernetes Slack](http://slack.k8s.io/) 上找我们聊天：#[sig-ui 频道](https://kubernetes.slack.com/messages/sig-ui/)
- 参加我们的例会：每两周一次的周三太平洋时间上午 9 点（对美洲友好），以及每周一次的中欧时间上午 10 点（对欧洲友好）。详情见 [SIG-UI 日历](https://calendar.google.com/calendar/embed?src=google.com_52lm43hc2kur57dgkibltqc6%40group.calendar.google.com&ctz=Europe/Warsaw)。

> 💡 **译注**：为什么一个「只做界面」的 SIG 值得存在？因为 Kubernetes 的核心 API 是给机器用的声明式接口，而「人怎么理解这个集群」是另一层独立问题：同一个 Deployment，新手需要看到「应用是否健康」，专家需要看到「滚动更新卡在哪个 ReplicaSet」。这类渐进式暴露无法从 API 自动推导出来，必须作为独立的产品问题来做需求收集与优先级排序——文中的 200 多份问卷就是这件事的具体做法。另外注意文中「作为 addon 随 Kubernetes 发布」是当时的形态，Dashboard 后来移出了主仓库、改为独立部署，插件式 addon 也不再是默认路径，引用这句话时要注明时间。

## 总结

- 文章指出的矛盾至今成立：能力越多的系统越需要精心设计的信息层级，否则功能会以平铺的方式压垮新用户。
- Dashboard UI 的定位是「通用底座 + 厂商定制基座」，这比每家各写一个内部 UI 更经济，也解释了它为什么能进入上游。
- 用问卷排优先级、并公开路线图，是开源项目把「用户想要什么」变成「团队做什么」的可复用做法。
- 「随 Kubernetes 作为 addon 发布」是 2016 年的分发形态，阅读后续资料时需注意 Dashboard 的分发方式已经变化。
- 三个参与入口（邮件列表、Slack、例会）里，例会的时间安排刻意照顾了美洲与欧洲两个时区，这是跨时区社区维持参与度的常见折中。
