# 认识 Grafana Labs 团队：Malcolm Holmes！

> 原文标题：Meet the Grafana Labs Team: Malcolm Holmes!
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-malcolm-holmes/
> 发布日期：2020-02-08

---

## 核心要点

- Malcolm Holmes 是 Grafana Labs 基础设施（Infrastructure）团队的软件工程师，常驻英国 Stroud，时区 GMT。
- 他的工作不是替业务团队上线服务，而是提供别人上线服务所需的 Kubernetes 平台——Grafana Labs 里「所有开发团队都是 SRE」，各自管自己的软件。
- 团队的核心工具是 Jsonnet，以及 Grafana Labs 自研并开源的 [Tanka](https://tanka.dev/)——它用 Jsonnet 生成 Kubernetes 清单，是他们部署到集群的主要方式。
- 他是 Apache 软件基金会成员，曾是 Apache Lucene/Solr 项目的 committer（现已不活跃），近年主要给 Tanka 贡献代码。
- 业余用 OpenSCAD 做 3D 打印件（Prusa i3mk2s + MMU1），给自己打印了线缆支架、USB hub 和读卡器的固定件。

## 导读

这是一篇团队人物速写，回答的是「做 Grafana 底层平台的是个什么样的人」。信息量不在技术细节，而在于它顺带说明了 2020 年前后 Grafana Labs 的工程组织方式：基础设施团队只负责平台，业务团队自己当 SRE，两边靠 Jsonnet/Tanka 这套声明式工具衔接。读完你会知道 Tanka 为什么会被造出来——它就是为了让「每个团队自己管自己的服务」这件事在 Kubernetes 上可行。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在做你所用东西的团队成员。来看看最新一期周五团队档案。

## 认识 Malcolm！

**姓名：** Malcolm Holmes

**目前所在地/时区：** 我住在英国 Stroud（GMT）。

**你在 Grafana Labs 做什么？** 我是基础设施（Infrastructure）团队的成员。我帮忙维护和开发其他团队用来交付服务的基础设施。在 Grafana Labs，开发团队自己管自己的软件，我们人人都是 SRE。我们团队提供他们使用的 Kubernetes 基础设施。所以我们的很多工作都围绕改善开发团队的工作流展开。这涉及大量 Jsonnet 相关的工作，以及我们的新开源工具 [Tanka](https://tanka.dev/)——举例来说，我们重度使用它来部署到 Kubernetes 集群。

> 💡 **译注**：这段把「平台团队」的边界说得很清楚：基础设施团队交付的是 Kubernetes 集群和部署工作流，不是业务服务本身；业务团队自己 on-call、自己发布。这种分工成立的前提是有一套让非平台专家也能安全改集群配置的工具，而 Tanka 正是为此而生——它用 Jsonnet 把清单参数化、可复用，再通过 `tk apply` 直接对接集群，省掉了 Helm chart 那层模板渲染。换句话说，「人人都是 SRE」不是口号，是靠工具把变更成本压到各团队能自己承担的水平。

**你为哪些开源项目做贡献？** 我是 Apache 软件基金会的成员。很多年前我帮他们做基础设施，维护一个 Wiki 和他们的邮件列表。我是 Apache Lucene/Solr 项目的不活跃 committer。最近我一直在给 Tanka 贡献，也很高兴看到它越来越受欢迎。

**你的 GitHub 和 Twitter 账号是？** GitHub 是 [@malcolmholmes](https://github.com/malcolmholmes)。我不用 Twitter。

**空闲时间你喜欢做什么？** 太多了！在给我爸做一个 webapp。我还即将在当地开一门冥想课（我当佛教徒很久了——是时候了）。

**你最喜欢的新玩意或科技玩具是什么？** 我的 3D 打印机（一台 Prusa i3mk2s 加 MMU1，所以也不算新）。最近我在做 Grafana 的小玩意：打印了把线缆、USB hub、读卡器固定到桌上的支架。很好玩。我习惯用 OpenSCAD 设计，这对软件开发者来说真的很合适。

**你有什么值得炫耀的成就？** 我摸索出一套面向父母的冥想方法，看起来确实有效，但似乎还没进入冥想/正念这个圈子。方法在[这里](https://www.parentsmeditation.org)有描述。

**你有什么隐藏才能吗？** 可能有，但藏得太深我自己都不知道。哦，我能把手指掰成一字马。

**你最近 binge-watch 的是什么？** 我最近把《超感神探》（The Mentalist）全剧重看了一遍。我很喜欢 Patrick 表现出的那种玩世不恭——平静、以及显而易见的漠不关心。

**你希望拥有（或者已经拥有）什么超能力？** 在走到超市收银台时能想起自己忘了买什么的能力。如果我能琢磨出怎么做、再分享出去，我就能发财了！

**你最近从人生清单上划掉的一件事是什么？** 开始学功夫。才练了几个月，但真的很享受。

---

## 总结

- **这是一篇招聘/文化类内容，不是技术文**：它的实际作用是展示团队分工与人的侧面，不需要图表。
- **平台团队的职责边界值得记住**：基础设施团队交付 Kubernetes 平台与工作流，业务团队自己当 SRE、自己发布，这种模式对平台团队的产出物要求更高——必须是自助式的。
- **Tanka 的定位来自这段分工**：Jsonnet + `tk apply` 的组合是为了让各个开发团队能自己改清单，而不是每次变更都排队等平台团队。
- **Apache 背景解释了 Tanka 的设计取向**：作者长期在 Lucene/Solr 与 ASF 基础设施里做工程，这类经历通常偏好「配置即代码、可 review、可复现」的路径，而非图形化封装。
- 一句话：读这类档案的收益不在技术细节，而在于知道一个工具是被什么组织需求逼出来的。
