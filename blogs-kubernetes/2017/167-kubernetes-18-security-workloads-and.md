# Kubernetes 1.8：安全、工作负载与功能纵深

> 原文标题：Kubernetes 1.8: Security, Workloads and Feature Depth
> 原文链接：https://kubernetes.io/blog/2017/09/kubernetes-18-security-workloads-and/
> 发布日期：2017-09-29

---

## 核心要点

- RBAC 在 1.8 中晋级 stable（GA），集群管理员可以通过 Kubernetes API 动态定义角色并强制执行访问策略。
- NetworkPolicy 新增出向（egress）流量过滤的 beta 支持，补上此前「只拦入向流量」的缺口。
- Workload API 以 `apps/v1beta2` 组版本整体晋级 beta，包含 Deployment、DaemonSet、ReplicaSet、StatefulSet 四个对象的当前版本。
- CronJob 晋级 beta，夜间 ETL 这类批处理作业从此有了原生的调度对象。
- Kubelet 的 TLS 证书轮换进入 beta，自动轮换让安全集群的日常运维明显变轻。
- 据 Redmonk 统计，财富 100 强企业中 54% 已在以某种形式运行 Kubernetes。

## 导读

这是 Kubernetes 2017 年的第三个版本发布公告。1.8 的叙事重点不再是「又加了哪些功能」，而是三件事：安全能力（RBAC、Network Policy、TLS 证书轮换）从可用走向可依赖；Workload API 以 `apps/v1beta2` 统一组版本、为 GA 铺路；以及社区在流程、架构与治理模型上的成熟。读完之后你应当清楚：哪些能力在 1.8 已经可以放心上生产，哪些还停留在 alpha 值得提前试水，以及这个项目在工程流程上正在补齐什么。

---

我们很高兴宣布 Kubernetes 1.8 正式发布，这是今年的第三个版本。1.8 是大量令人兴奋的改进与打磨在进行中的一个快照。除了功能层面的提升，我们还在整个项目范围内加大投入，让[流程](https://github.com/kubernetes/sig-release)更成熟、把[架构](https://github.com/kubernetes/community/tree/master/sig-architecture)规范化、并强化 Kubernetes 的[治理模型](https://github.com/kubernetes/community/tree/master/community/elections/2017)。成熟流程的演进清楚地表明项目的可持续性是一项核心关切，也正是它帮助 Kubernetes 在未来很长一段时间里保持活力与生命力。

## 安全成为焦点

Kubernetes 1.8 把[基于角色的访问控制](https://en.wikipedia.org/wiki/Role-based_access_control)（RBAC）的支持晋级为 stable。RBAC 让集群管理员可以[动态定义角色](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)，通过 Kubernetes API 强制执行访问策略。与此同时，通过[网络策略](https://kubernetes.io/docs/concepts/services-networking/network-policies/)过滤出向流量的能力进入 beta，补齐了此前只支持过滤入向 Pod 流量的短板。RBAC 与 Network Policy 是两件强有力的工具，用来在 Kubernetes 内部落实组织级与合规级的安全要求。

Kubelet 的传输层安全（TLS）[证书轮换](https://kubernetes.io/docs/admin/kubelet-tls-bootstrapping/)进入 beta。自动化的证书轮换让安全地运维集群变得轻松。

> 💡 **译注**：为什么这三件事被放在同一个「安全」标题下？因为它们解决的是同一个问题的三个面：**谁能调 API**（RBAC 鉴权）、**谁能连谁**（Network Policy 的网络层隔离）、**组件之间凭什么互信**（Kubelet 证书）。前两者管的是控制平面的准入与数据面的连通性，后者管的是节点身份的生命周期——证书过期或手工轮换出错是当时生产集群最常见的「半夜炸」原因之一，所以自动轮换的意义不亚于前面两项。

## 工作负载支持成为焦点

Kubernetes 1.8 把核心 Workload API 以 `apps/v1beta2` 的组和版本晋级为 beta。这个 beta 包含了 Deployment、DaemonSet、ReplicaSet 与 StatefulSet 的当前版本。Workload API 提供了一块稳定的地基：既方便把既有工作负载迁移到 Kubernetes，也方便开发原生面向 Kubernetes 的云原生应用。

对于考虑在 Kubernetes 上运行大数据工作负载的人，Workload API 现在让 Apache Spark 具备了[原生 Kubernetes 支持](https://apache-spark-on-k8s.github.io/userdocs/)。

批处理类工作负载，例如夜间的 ETL 作业，将受益于 [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) 晋级 beta。

[自定义资源定义](https://kubernetes.io/docs/concepts/api-extension/custom-resources/)（CRD）在 Kubernetes 1.8 中仍处于 beta。CRD 提供了一套强大的机制，用用户自定义的 API 对象来扩展 Kubernetes。CRD 的一个典型用法是通过 Operator 模式自动化复杂的有状态应用，比如[键值存储](https://github.com/coreos/etcd-operator)、数据库与[存储引擎](https://rook.io/)。随着稳定化工作的推进，可以预期 CRD 会持续增强，例如[校验（validation）](https://kubernetes.io/docs/tasks/access-kubernetes-api/extend-api-custom-resource-definitions/#validation)。

> 💡 **译注**：为什么要把四个控制器「打包」成一个 `apps/v1beta2`？此前 Deployment 在 `extensions/v1beta1`、StatefulSet 在 `apps/v1beta1`、DaemonSet 又在另一个组里，组版本各自演进，同一个语义要维护多套类型。按「工作负载」这一职责把它们收进同一个组版本后，升级路径变成一次迁移而不是四次迁移，也为后续整体晋 GA 留出了统一入口。

## 剧透在前

卷快照（volume snapshots）、PV 扩容（PV resizing）、自动污点（automatic taints）、优先级 Pod（priority pods）、kubectl 插件（kubectl plugins），一个都不少！

除了稳定既有功能，Kubernetes 1.8 还提供了一批 alpha 特性，用来预览新能力。

社区里的每个特别兴趣小组（SIG）都在持续交付各自领域内呼声最高的用户需求。完整清单请见[发行说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v180)。

### 获取方式

Kubernetes 1.8 可以[在 GitHub 上下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.8.0)。想上手 Kubernetes，可以从这些[交互式教程](https://kubernetes.io/docs/tutorials/kubernetes-basics/)开始。

## 发布团队

1.8 的[发布团队](https://github.com/kubernetes/features/blob/master/release-1.8/release_team.md)由微软的 Kubernetes Ambassador Jaice Singer DuMars 领导，由 14 名成员组成，负责从文档、测试、验收到功能完备性的发布全流程管理。

随着 Kubernetes 社区不断成长，我们的发布流程已经成为开源软件协作的一个精彩范例。Kubernetes 的用户数仍在快速增长。这种增长形成了正向反馈循环：更多贡献者提交代码，生态也就更加繁荣。

## 用户案例

根据 [Redmonk](http://redmonk.com/fryan/2017/09/10/cloud-native-technologies-in-the-fortune-100/) 的统计，财富 100 强企业中有 54% 正在以某种形式运行 Kubernetes，采用者遍布全球各个行业。社区近期的用户故事包括：

- Ancestry.com 目前保存着 200 亿条历史记录与 9000 万棵家谱树，是全球最大的消费级基因组 DNA 网络。迁移到 Kubernetes 之后，其 Shaky Leaf 图标服务的部署耗时[从 50 分钟缩短到 2 至 5 分钟](https://kubernetes.io/case-studies/ancestry/)。
- 智能家居设备与应用的提供商 Wink，将其[80% 的工作负载运行在 Kubernetes-Docker-CoreOS 的统一技术栈上](https://kubernetes.io/case-studies/wink/)，从而能够持续创新并改进产品与服务。
- 面向学生与教师沟通的应用 Pear Deck 把 Heroku 上的应用移植到 Kubernetes，得以在[多个不同集群中于 30 秒内](https://kubernetes.io/case-studies/peardeck/)部署完全相同的配置。
- 面向代理商与营销人员的社会化媒体管理平台 Buffer，有一个横跨十来个时区、由 80 人组成的远程团队。Kubernetes 提供了那种[流动的基础设施（liquid infrastructure）](https://kubernetes.io/case-studies/buffer/)：开发者可以创建一个应用、部署它，并按需水平扩展。

Kubernetes 帮到了你的团队吗？欢迎向社区[分享你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。

## 生态更新

9 月 11 日公布的 [Kubernetes 认证服务提供商](https://www.cncf.io/certification/kcsp/)（KCSP）是一批经过预先资质审核的[机构](https://kubernetes.io/partners/#kcsp)，它们在帮助企业成功落地 Kubernetes 方面有深厚经验。个人从业者现在可以[报名](https://www.cncf.io/certification/expert/)全新的 Certified Kubernetes Administrator（CKA）项目与考试，该考试要求在线上、有监考的实操环境中完成，考查在命令行里解决多个问题的能力。CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授搭建与配置一个真实 Kubernetes 集群所需的技能。

## KubeCon

欢迎在 12 月 6 日至 8 日前往奥斯汀参加 [KubeCon + CloudNativeCon](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america)，这是迄今为止规模最大的一次 Kubernetes 聚会。这场首屈一指的 Kubernetes 活动将包含技术演讲、案例研究、开发者深度解析、主题沙龙等丰富内容！完整的议程与讲师名单将于 9 月 28 日在[此处](http://events.linuxfoundation.org/events/kubecon-and-cloudnativecon-north-america/program/schedule)发布。优惠[注册](https://www.regonline.com/registration/Checkin.aspx?EventID=1903774&_ga=2.224109086.464556664.1498490094-1623727562.1496428006)将于 10 月 6 日截止。

## Open Source Summit EU

Kubernetes 1.8 特性发布负责人 Ihor Dvoretskyi 将于 10 月 23 日在布拉格举行的 Open Source Summit EU 上[介绍](https://osseu17.sched.com/event/C4AA)新特性与改进。注册[仍在开放](http://events.linuxfoundation.org/events/open-source-summit-europe/attend/register)。

## 参与方式

参与 Kubernetes 最简单的方式，是加入与你的兴趣契合的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有想向 Kubernetes 社区广播的内容？欢迎在每周的[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上发声，也可以通过下面的渠道：

- 感谢你持续的反馈与支持。
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）。
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)。
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态。
- 在 [Slack](http://slack.k8s.io/) 上与社区交流。
- [分享你的 Kubernetes 故事。](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

*编者按：本公告由 Aparna Sinha（Google）、Ihor Dvoretskyi（CNCF）、Jaice Singer DuMars（Microsoft）与 Caleb Miles（CoreOS）撰写。*

## 总结

- **安全三件套是 1.8 的主线**：RBAC GA 解决「谁能调 API」，Network Policy 的 egress beta 解决「谁能连出去」，Kubelet TLS 证书轮换 beta 解决「节点身份如何自证」。三者配合，才谈得上在集群内落地组织级安全策略。
- **`apps/v1beta2` 的价值在迁移成本**：把四个工作负载控制器收进同一个组版本，意味着未来一次升级就能覆盖全部有状态与无状态工作负载，而不是逐个对象各自升级。
- **预告的特性要先确认阶段**：原文把卷快照、PV 扩容、自动污点、优先级 Pod、kubectl 插件列为「抢先看」，另有若干 alpha 特性用于预览新能力；上线前请以 release notes 的 feature gate 状态为准。
- **CRD 仍是 beta**：1.8 中 CRD 继续停留在 beta，原文明确说校验（validation）等能力还在随稳定化逐步补齐——这意味着此时用 CRD 落地 Operator 要给自定义对象留出后续加校验的余地。
- **发布流程本身也是交付物**：14 人发布团队、SIG Release、SIG Architecture 与治理模型投票，这些「非功能」工作才是项目能长期高速迭代的前提。
