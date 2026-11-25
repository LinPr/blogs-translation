# 认识 Grafana Labs 团队：Simon Crute，Grafana Cloud 与 Enterprise 的支持工程师

> 原文标题：Meet the Grafana Labs team: Simon Crute, a support engineer for Grafana Cloud and Enterprise
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-simon-crute-a-support-engineer-for-grafana-cloud-and-enterprise/
> 发布日期：2020-10-10

---

## 核心要点

- Simon Crute 是 Grafana Labs 支持工程师，属于 **follow-the-sun** 轮班团队，同时承接 Enterprise 客户的 Grafana 与可观测性问题和 Grafana Cloud 客户的 Hosted Grafana、Metrics、Logs 问题。
- 他在一家约 **3 万人**规模的企业 IT 公司做了近 **16 年** Linux SysAdmin，2020 年前后转投 Grafana Labs。
- 他不把自己算作开发者，但提交了人生第一个 GitHub PR：给 **Grafana Agent** 做 RPM 打包。
- 全职远程 + 重视工作生活平衡，是他眼中这份工作最好的部分；疫情后唯一的差别是家庭办公室要和妻子共用。
- 跑过 Snowdon、Scafell 和伦敦马拉松，伦敦成绩 **3:59:62**；接下来想走完英国 190 英里、14 天的 coast-to-coast 路线。

## 导读

这是一篇团队人物访谈，回答的是「在 Grafana Labs 做支持工程师是什么体验」。访谈对象 Simon Crute 负责 Grafana Cloud 与 Enterprise 两条产品线的客户问题，他把自己的路径讲得很具体：从传统企业的 Linux 运维，到云原生公司里跟 Grafana、Prometheus 生态打交道的支持岗。读完你能拿到的不只是一个人的履历，还有 2020 年 Grafana Labs 支持团队的工作方式——全球轮班、远程优先、以及「支持工程师也能给 Grafana Agent 提 PR」这种参与深度。

---

随着 Grafana Labs 不断壮大，我们希望你能认识我们的团队成员。下面是周五团队档案的最新一期。

## 认识 Simon！

**姓名：** Simon Crute

**当前所在地/时区**

BST/GMT：英国希思罗机场以西约一小时车程的一个小村庄。

**你在 Grafana Labs 做什么？**

支持工程师。我是 follow-the-sun 轮班团队的一员，处理 Enterprise 客户关于 Grafana 以及相关可观测性的一切问题，同时也帮助 Grafana Cloud 客户解决他们的 Hosted Grafana、Metrics 和 Logs 问题。

在一家离职时约有 30,000 名员工的大型企业 IT 公司待了将近 16 年之后，是时候换个环境了！

> 💡 **译注**：follow-the-sun（跟随太阳）是一种把支持班次按地理时区接力排布的模式——英国团队下班时，美洲或亚太团队接手，保证客户提的工单在 24 小时内总有人在处理。它对支持工程师的含义是：你面对的是全世界的时区、全世界的部署环境，排障信息必须能靠日志和文档复现，而不能靠「去机房看一眼」。这也是 Grafana Labs 这类远程优先公司天然的组织方式。

**你为哪些开源项目做贡献？**

在我过去做 Linux SysAdmin、现在做支持工程师的职业生涯里，我并不认为自己是个开发者。我能把脚本拼凑起来，但其中很少有好到值得分享的。很久以前，我曾为 OpenSUSE 发行版的 MythTV RPM 做过贡献，并短暂维护过一段时间。最近，我提交了人生第一个 GitHub PR，内容是给 Grafana Agent 做 RPM 打包。

**你的 GitHub 和 Twitter 账号是？**

GitHub：[simonc6372](https://github.com/simonc6372)。我不用 Twitter。

**空闲时间你喜欢做什么？**

过去 18 年左右，孩子占掉了我大部分空闲时间。如今除了在 Grafana Labs 的工作，我似乎还兼职当司机。

直到几年前我还是个热衷跑步的人，但伤病让这件事停了下来。我现在仍然是热心的 Fell Walker（对非英国读者来说，就是山丘/山地徒步），希望明年夏天能走完英国的 coast-to-coast 路线（190 英里，14 天）。

偶尔，你可能会在 Elite Dangerous 宇宙里的 Möbius PvE 私服群组中遇到我。

**这份工作最棒的部分是什么？**

为一家云领域的领先公司工作感觉很好。我要爬的学习曲线很陡，但我很享受。

全职远程办公，并且为一家懂得工作与生活平衡的公司工作，也很棒。疫情之前就很好，我可以在家里搭把手（洗衣服或者准备晚饭）。疫情在这方面没带来太大变化，只是我的家庭办公室更吵了，因为现在得和妻子共用！

**你最喜欢的食物是？**

我喜欢泰国菜和印度菜（至少是英国这边能吃到的那种版本）。尤其是外出就餐、每样都尝一点别人点的时候。我很幸运，妻子是个美食家，而且热爱做饭。封锁对我的腰围可不太友好！

**你最近一次刷剧刷的是什么？**

这可能会暴露我的年龄，但我通常不喜欢刷剧。看超过两三集，我就想换点别的。话虽如此，最近几周我迷上了 *Designated Survivor*，一看就是三四个小时！

**你希望拥有什么超能力？**

瞬间移动。开车跑遍全国去看家人实在太无聊了！

**你最大的成就是什么？**

很多人都跑过马拉松，但我真的为同一年跑完 Snowdon 山地马拉松和 Scafell 马拉松、第二年又跑完伦敦马拉松而感到骄傲。伦敦那个 3:59:62 的成绩也让我非常得意 ;-）

**你有什么隐藏技能吗？**

看不见已经在那儿放了好几个小时的东西有什么不对劲。我妻子会说这是一种缺陷，但我确信这是一种天赋。

---

## 总结

- **这是一份「支持岗说明书」而非技术文**：价值在于让人看到 Grafana Labs 支持团队的实际构成——全球轮班、同时覆盖 Cloud 与 Enterprise、问题范围从 Grafana 本身延伸到整个可观测性栈。
- **支持工程师的参与深度不止于回工单**：Simon 给 Grafana Agent 提交 RPM 打包 PR 这件事说明，支持侧离用户环境最近， packaging 这类「最后一公里」问题往往由他们先撞上、再回头修。
- **远程优先是这套模式的前提**：follow-the-sun 要成立，排障必须能在纯远程、纯文档化的条件下完成，这也是为什么这类团队特别看重可复现的日志与指标。
- **对求职者的隐含信号**：不要求你是开发者，但要求你能读脚本、能定位跨产品问题、能长期自我学习——「16 年运维 + 云原生」是一条被明确认可的转型路径。
