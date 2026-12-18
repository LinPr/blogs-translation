# 看看美国国防部怎么部署 Grafana 技术栈

> 原文标题：A look at how the U.S. Department of Defense deploys the Grafana stack
> 原文链接：https://grafana.com/blog/a-look-at-how-the-u-s-department-of-defense-deploys-the-grafana-stack/
> 发布日期：2022-02-05

---

## 核心要点

- 2021 年 9 月，美国国防部（DoD）的 Iron Bank 正式授权 Grafana、Grafana Enterprise 与 Grafana Loki，覆盖 **10 万名**从事涉密与非涉密 DoD 软件工作的员工和承包商，无需再走额外审批与安全认证。
- DoD 不只把 Grafana 技术栈跑在业务系统和云上，还跑在**喷气式飞机**与**物理隔离（air-gapped）环境**里；团队甚至要在「60 年机龄的飞机」上运行 Kubernetes。
- Loki 的聚合/联邦能力让 DoD 可以自行决定哪些数据留在边缘、哪些汇到中心，再按角色（persona）定制两侧的仪表盘。
- 潜艇这类场景必须全栈部署在边缘，飞机则可以边缘采集、中心聚合与可视化——混合边缘计算模型的价值就在这里。
- 两位对话者认为 AI/ML 能否落地取决于「信任」，而信任来自长期的 API-first 基础与自动化普及。

## 导读

这是一篇 ObservabilityCon 2021 政府专场对话的要点整理，对话双方是美国空军前首席软件官 Nicolas Chaillan 与 Grafana Labs 全球解决方案工程副总裁 Steve Mayzak。主题是 DoD 用 Grafana 技术栈做可观测性的路径，内容包括 Iron Bank 授权之后的变化、边缘设备从「店里终端」变成「飞机坦克潜艇」意味着什么，以及他们对 AI/ML 与自动化未来的判断。文章是访谈摘录而非技术教程，价值在于呈现极端环境下对工具的要求：小体积、可离线、能分层聚合。

---

2021 年 9 月，美国国防部（DoD）的 Iron Bank 正式授权 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)、[Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 与 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，让 **10 万名**从事涉密与非涉密 DoD 软件工作的员工与承包商可以轻松选用并立即[部署 Grafana Labs 软件](https://grafana.com/blog/2021/09/29/the-u.s.-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers/?pg=a-look-at-how-the-u-s-department-of-defense-deploys-the-grafana-stack&plcmt=in-text)，不必再走额外的审批与安全认证流程。

> 💡 **译注**：Iron Bank 是美国国防部 Platform One 项目下的容器镜像仓库，它的意义不在「存镜像」，而在「预先合规」——镜像一旦通过它的安全加固与审批，DoD 内部各项目再取用时就无需重复做认证。这正是文中所说「无需额外审批」的来源，也是为什么一次授权能同时影响 10 万人：它把合规成本从「每个项目各做一遍」变成了「集中做一次」。对企业读者来说，这相当于内部的金牌基础镜像仓库。

在 [ObservabilityCon 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=body-txt) 上，我们举办了[有史以来第一场政府专场](https://grafana.com/go/observabilitycon/2021/bringing-cloud-native-observability-us-federal-government/?pg=blog&plcmt=body-txt)，美国空军前首席软件官 [Nicolas Chaillan](https://www.linkedin.com/in/nicolaschaillan/) 与 Grafana Labs 全球解决方案工程副总裁 Steve Mayzak 一起讨论了 DoD 借助 Grafana 走过的可观测性之路。在这场覆盖面很广的对话中，他们还谈到了从边缘计算到 AI 与机器学习未来的种种话题。

![ObservabilityCon 2021 政府专场对话](https://a-us.storyblok.com/f/1022730/748d3e2671/obscon21-government-session.png/m/filters:format(webp):quality(90)/)

下面是其中几个亮点：

## 关于 DoD 如何部署 Grafana 技术栈

「我们并不只是把这套技术栈用在业务系统和云上。」Chaillan 说。DoD 的用户还把 Grafana 技术栈跑在喷气式飞机上和物理隔离（air-gapped）环境中，并在细粒度与全局两个层面收集他们需要的全部遥测数据。

「Grafana 给了你聚合与联邦的能力。」他说，「借助 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，你可以决定哪些数据放在边缘、哪些聚合到中心。然后你可以在两侧都加上恰当层级的仪表盘，一路做到按角色（persona）定制仪表盘。」

## 关于混合边缘计算

对商业企业来说，边缘设备可能是店内终端或信标。Chaillan 解释说，对 DoD 而言，边缘设备是机体、坦克和潜艇这类东西。「我们得在 60 年机龄的飞机上运行 Kubernetes。」Chaillan 说。他解释说，混合边缘计算模型提供了 DoD 用户适配各种用例所需的灵活性。以潜艇为例，边缘侧必须是全栈；而飞机可以在边缘采集数据，再把数据聚合与可视化放到中心位置。「有能力在更小的体积和非传统 CPU 上运行部分能力，这是必不可少的。」Chaillan 说。由于 Loki 也能运行在小体积、低资源的环境中，这项技术同样被用在水下和大气层中。

## 关于 AI 与机器学习的未来

随着 AI 与机器学习能力走向成熟，Chaillan 和 Mayzak 都认为，围绕这些技术建立信任将是成功的关键——而且前面还有大量开发工作要做。在 Grafana Labs，「我们在这个行业里已经用 API-first 打了很久的地基，而要想实现自动化，这是必需的。」Mayzak 解释说。

而当自动化在其他行业变得越来越普遍，人们在使用这些技术时也会更有安全感。「它变得越好，你就越信任它。」Chaillan 指出。

在对话收尾时，Mayzak 和 Chaillan 分享了他们在可观测性演进中最期待看到的东西。尽管各组织在让可观测性战略走向成熟方面还有大量工作要做——这需要在培训、人员配置和团队管理上换一套思路——Chaillan 认为前景仍然值得期待。「令人兴奋的是，」Chaillan 说，「我们才刚刚踏上这段旅程的起点。」

*观看[完整场次](https://grafana.com/go/observabilitycon/2021/bringing-cloud-native-observability-us-federal-government/?pg=blog&plcmt=body-txt)，了解更多上述话题，以及他们关于开源的伦理影响、单体与微服务架构之间如何权衡的讨论。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的所有场次现在都可以点播观看。*

## 总结

- **授权带来的变化**：Iron Bank 一旦授权，10 万 DoD 人员取用 Grafana、Grafana Enterprise、Loki 就不必逐项目重做安全认证——合规从分散走向集中。
- **部署面之广**：业务系统、云、喷气式飞机、物理隔离环境，甚至水下；「在 60 年机龄的飞机上跑 Kubernetes」是这套方案必须面对的极端约束。
- **边缘与中心的取舍**：潜艇要全栈在边缘，飞机可以边缘采集 + 中心聚合。Loki 的小体积、低资源特性使它成为能同时覆盖两侧的选择。
- **按角色定制**：受访者强调的不只是「能采集」，而是两侧都能挂上合适层级的仪表盘，并可按 persona 定制。
- **容易被忽略的前提**：AI/ML 的讨论最终落回「信任」与 API-first，说明在 DoD 这类环境里，自动化的门槛首先是可审计、可预期，而不是模型能力本身。
