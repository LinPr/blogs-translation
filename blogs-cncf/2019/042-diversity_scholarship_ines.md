# 多元化奖学金系列：我的 2019 年 KubeCon + CloudNativeCon 欧洲大会体验

> 原文标题：Diversity scholarship series: My KubeCon & CloudNativeCon Europe Experience 2019
> 原文链接：https://www.cncf.io/blog/2019/06/14/diversity_scholarship_ines/
> 发布日期：2019-06-14
> 原文作者：Ines Cheikhrouhou（Agyla DevOps 与云顾问）

---

## 核心要点

- 作者以 CNCF 多元化奖学金（diversity scholarship）获得者身份参加了 2019 年巴塞罗那 KubeCon + CloudNativeCon 欧洲大会，文章记录的是个人体验而非技术总结。
- 会前一天的 AWS container day 是她的主要收获之一：App Mesh（基于 Envoy Proxy）、CloudWatch Container Insights、在 Kubernetes 上跑机器学习工作流与 kubeflow、以及 `eksctl` 集群创建工具。
- 主题演讲让她第一次把「CNCF 项目全景」和具体维护者对应起来；她特别提到 Cheryl Hung 等女性演讲者对她的影响。
- 对她改变最大的是 Networking and Mentoring 环节：与 Nikhita、Hippie Hacker、carolynvs 同桌，当场提交了人生第一个 PR。
- 她对「参与开源」的认知从「一群聪明人在共享 GitHub 账号上写我看不懂的代码」，变成「一个鼓励你、帮你、让你拿出最好状态的社区」。
- 文末按项目列了一份 2019 年大会话题清单，可当作当时云原生技术栈的快照：OpenTelemetry、CNAB、containerd、CRI-O、Linkerd、Rook、Jaeger、Envoy SDS、Fluent Bit、Grafana Loki、gRPC 负载均衡、Helm、Calico、SPIRE、GitOps、Serverless。

## 导读

这是一篇个人视角的大会纪实，价值不在技术细节，而在于它记录了一个此前「不敢自信地谈 Kubernetes」的工程师，如何在四天里被社区接住。文中提到的技术点都停留在名词层面（App Mesh、kubeflow、eksctl、Loki、SPIRE 等），但那份清单本身有史料价值——它正好是 2019 年上半年云原生生态的横截面，OpenTelemetry 刚作为 OpenTracing 与 OpenCensus 的合并继任者出现，GitOps 与 Serverless 还是「新趋势」。读完你能感受到 CNCF 奖学金项目想解决的真实问题：不是学费，而是「我这样的人是否属于这里」。

---

你好，我叫 Ines，是幸运地被邀请以多元化奖学金（diversity scholar）身份参加巴塞罗那 Kubecon + CloudNativeCon 的人之一。

首先，我想感谢 CNCF 给了我这个改变人生的机会。

收到邮件时我非常开心，也很兴奋能遇到那种喜欢一直待在电脑前的人。这极大地激励我去了解 Kubernetes 更多的技术细节，尤其是核心项目。然而我没想到的是，这场活动远不止于此。它给了我想要的全部动力，也给了我想要的全部技术信息与知识。

我在 KubeCon 的第一天是同期举办的 AWS container day，这对我来说是完美的选择，因为我平时就用 AWS，也想更深入地挖掘它以及其他云原生项目。

那一整天我学到很多 AWS 与 Kubernetes 相关的新东西，或者更简单地说，是其他云原生工具的新东西。

对我来说最大的发现之一是基于 Envoy Proxy 的 App Mesh，以及一些用于可观测性的高级服务，比如 CloudWatch Container Insights。

除此之外，我还了解到在 Kubernetes 上做机器学习开发工作流的巨大好处，以及 kubeflow 的优势。而最主要的收获，是那个著名的 `eksctl` CLI，它能让你以简单的方式创建集群。

第一天的结束非常成功，它让我觉得自己属于这些聪明又鼓舞人的人。我还趁机游览了美丽的巴塞罗那。

第二天换到了另一个地方，主会场 Fira Gran Via，那是一座巨大的建筑。组织得非常好，每个角落都能找到当天的日程安排。

这一天以一场完美的主题演讲开始，我们从每天做这些项目的人那里了解了几乎所有 CNCF 项目的细节，我也听到了几位最好的演讲者，比如 Dan Kohn、Bryan Liles，尤其是 Cheryl Hung——一位给我很大启发的女性。看到所有这些作为演讲者参与的女性，让我想更努力地工作，希望有一天也能站上那个舞台。

还有不容错过的一点，是 Lucas 和 Nikhita 那场著名的演讲，它在我的人生中标记了一个起点：贡献（contribution）。

我以前一直以为，那只是一群聪明人在一个共享的 GitHub 账号上给某个我大概看不懂的项目写代码。但它远不止于此，甚至与写代码无关——它创造的是一个家庭，一个由鼓励你、帮助你、启发你展现最好一面的人组成的家庭。它是关于分享与改进。

主题演讲之后，有太多我不想错过的分会场，还有一个巨大的赞助商展示区——如果你心里有问题、想找人演示、想要贴纸或 T 恤，那里是绝佳去处。我见到了很多人，看了很多演示，也了解到一些此前从未听说过的 CNCF 新项目。

同样令人愉快的是遇见 Joe Beda、Ali Saad、Arun Gupta、Janet Kuo 这样有才华的人，以及所有在很短时间内教了我们很多东西的演讲者。

> 💡 **译注**：文中反复出现的「contribution / 贡献」在 CNCF 语境里不等于提交代码。社区把贡献定义为文档、翻译、issue 复现、会议分享、用户组组织等一切可被记录的行为，`CONTRIBUTING.md` 与 `good first issue` 标签就是为降低这一步门槛而存在的。作者能在一场 mentoring 里当天提交第一个 PR，靠的正是这种被拆细的入口，而不是她突然学会了写 Go。

我还在第三天参加了 Networking and Mentoring 环节，那是我整场活动里最好的部分。我很幸运地与活动中遇到的三位最棒的人同桌：Nikhita、Hippie Hacker 和 carolynvs。他们把我带进了贡献的世界，讲了要遵循的步骤，教我从哪里开始，我甚至在那天提交了第一个 PR。

正是这样的人，以及整个社区对开源的热爱，让它变得有趣、让人愿意参与其中。我希望每一个像我一样、在某个时刻感到害怕或怀疑的人都知道：这里真的是一个安全的地方。

总的来说，KubeCon 对我来说是一次梦想般的体验。在这场大会之前，我无法自信地谈论 Kubernetes 或其他云原生项目。但在这场活动之后，我获得了很多知识，也遇到了很多愿意帮我的人。整个经历为我的个人成长和职业发展提供了很好的机会。我很兴奋能把这段经历分享给朋友，也被激励着开始成为社区的活跃成员。

说到这里，我期待 KubeCon + CloudNativeCon Europe 2020。谢谢 KubeCon + CloudNativeCon Europe 2019，谢谢 CNCF 给了这个了不起的机会。

以下是这场活动中你可能错过内容的简要汇总。先从 OpenTelemetry 开始——它是 OpenTracing 与 OpenCensus 项目的下一个大版本；CNAB 允许把多种格式及其工具链打包成单一构件；还有各种 Kubernetes operator；bezel 如何帮助简化 Kubernetes 应用的 CI/CD；containerd；CRI-O；用 Prometheus 做多集群可观测性的自动扩缩；Linkerd；在 Kubernetes 上用 buildkit 构建 Docker 镜像；以及出色的云原生存储编排器 Rook。

此外还有 Jaeger、它的 agent 与扩缩容；Envoy SDS 带来的安全增强；Fluentd 之后的新一代 Fluent Bit，用 Go 扩展你的日志管道；出色的 Grafana Loki 日志方案及它与现有可观测性工具的集成；多种负载均衡类型，例如 gRPC 负载均衡及其在服务网格中的好处；以及为 Kubernetes 对象提供网络能力的 Kubert VMs。

最后，还有明星项目 Helm、Prometheus 与 Kubernetes 的自定义指标、Calico 与 SPIRE 及其与 Envoy 的集成、新近流行的 GitOps 策略，以及云计算的 Serverless 未来。

## 总结

- 这篇文章的读者价值在「视角」而非「知识」：它展示了一个技术大会对个人的实际作用机制——不是听多少场演讲，而是在 mentoring 桌上被具体的人牵着走完第一次贡献。
- 文末的项目清单是 2019 年中期的生态切片：此时 OpenTelemetry 刚刚以「OpenTracing + OpenCensus 的下一版」身份亮相，尚未成为统一标准；GitOps、Serverless 还被归为「新趋势」。
- 适用边界：文中所有技术名词都只是提及，没有评测或对比，不要把它当作选型依据。
- 容易踩的坑：把「多元化奖学金」理解成单纯的差旅资助会低估它——它同时包含 mentoring 与社区接入，这部分才是复现门槛最高的环节。
