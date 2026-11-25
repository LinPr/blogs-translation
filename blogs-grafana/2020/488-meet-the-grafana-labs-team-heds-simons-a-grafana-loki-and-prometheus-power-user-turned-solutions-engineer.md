# 认识 Grafana Labs 团队：Heds Simons，从 Grafana、Loki、Prometheus 重度用户到解决方案工程师

> 原文标题：Meet the Grafana Labs team: Heds Simons, a Grafana, Loki, and Prometheus power user turned solutions engineer
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-heds-simons-a-grafana-loki-and-prometheus-power-user-turned-solutions-engineer/
> 发布日期：2020-08-29

---

## 核心要点

- Heds Simons 是 Grafana Labs 的 Solutions Engineer（解决方案工程师），与 Account Executive 搭档，负责从客户痛点倒推产品方案。
- 这是他二十多年工程生涯里第一个 Solutions Engineer 岗位，此前他带领过一个小型 SRE 团队。
- 他 2020 年 1 月初带家人从英国移民到加拿大，现居 Vancouver Island 上的 Metchosin，按太平洋标准时间（PST）工作，GitHub handle 是 `hedss`。
- 他长期参与 balena 的 OSS IoT 生态（曾是该公司员工），该生态被收录进 2020 年的 GitHub Arctic Code collection。
- 业余身份是养蜂人和家庭主厨，用一台带压缩机的 Lello Musso Lussino 冰淇淋机做了六年冰淇淋。

## 导读

这篇是 Grafana Labs「周五团队介绍」系列的一篇人物访谈，回答的是一个很实际的问题：Solutions Engineer 这个岗位到底做什么，和通常理解的售前有什么不同。答案的落点是「先用透产品，再和客户一起设计方案」——作者本人正是从 Grafana、Prometheus、Loki 的重度用户转身做了这个角色。读完你能看清这类岗位的一天由哪些事拼成、需要什么背景，也能顺带了解 2020 年 Grafana Labs 团队的地域分布和开源参与方式。

---

Grafana Labs 还在持续扩张，我们希望你能认识一下团队成员。下面是本周五团队介绍的最新一篇。

## 认识一下 Heds！

**姓名：** Heds Simons

**目前所在地 / 时区**

我和家人在 1 月初从英国移民到加拿大，现在住在 Vancouver Island 上的 Metchosin。我所在的位置相当靠西，按太平洋标准时间工作。

**你的 GitHub handle 是什么？**

我的 GitHub handle 是 [hedss](https://github.com/hedss)。

**你在 Grafana Labs 做什么？**

我很幸运地成为一名 Solutions Engineer。这是一类面向客户的工程师，会和 Account Executive（客户经理）搭档，先弄清潜在客户正在经历的需求和痛点，再找出 Grafana Labs 产品能消除这些痛点的方式。他们和潜在客户一起为客户设计解决方案（所以才叫「解决方案」工程师），凭借自己作为产品「power user」的专业能力，大幅提升客户的体验。

Solutions Engineer 要戴好几顶帽子：平常的一天可能是写一篇某个主题的博客；和潜在客户沟通、帮他们跑一次产品试用；与工程或支持团队对接，确保 feature request 被收集、问题被解决；也可能是打磨自己的产品技能。

> 💡 **译注**：Solutions Engineer 之所以在开源商业化公司里存在，是因为产品的能力边界太宽——客户真正纠结的通常不是「买不买」，而是「我这套架构怎么接进去」，这件事销售讲不清，工程团队又不可能长期驻场。于是需要一个自己写过 exporter、调过 PromQL 的人，把客户的具体拓扑翻译成产品组合。作者反复强调「power user 经验」，原因就在这里：这个岗位卖的不是功能清单，而是「我踩过你即将踩的坑」。

我在带领一个小型 SRE 团队时用过 Grafana、Prometheus 和 Loki，正是那段经历让我充分理解了它们的潜力，也让我非常想加入 Grafana Labs 团队。这是我第一个 Solutions Engineer 岗位——此前我已经做了二十多年工程师——我非常享受。

**你为哪些开源项目做贡献？**

我为 balena 的 OSS IoT 生态贡献了很多（部分原因是我曾是那里的员工），这个生态是 2020 年 GitHub Arctic Code collection 的一部分。我还在做一个监测蜂箱的 IoT 系统（不过这些仓库目前是私有的），希望今年晚些时候能开源。

**空闲时间你喜欢做什么？**

我是游戏的铁杆爱好者，桌游、电子游戏、跑团都算，但我也喜欢和家人一起徒步、划独木舟。我是家里的主厨，喜欢在厨房里试新想法。最后，我还是个很投入的养蜂人（apiarist），不过我没能把蜂群带到加拿大，所以现在在帮这一带的朋友把他们的蜂群养起来。

**你最喜欢的新玩意儿或科技玩具是什么？**

我刚买了一台 Lello Musso Lussino 冰淇淋机。我做冰淇淋、雪葩和 sorbet 大约六年了（水平还不错），终于决定下决心买台机器，把自己的水平再提一档。它带一个压缩机能冻住搅拌桶，所以不用像食品加工机的冰淇淋配件那样等一整夜把它冻凉。唯一的问题是，我做太多了，现在冷冻室快没地方了。

**工作时你怎么进入状态？**

Solutions Engineer 一天里通常要参加很多客户会议，所以必须相当有条理。能在前一晚为第二天做好准备，早上一边听点氛围音乐一边处理邮件和 Slack 消息，能帮我进入一个「舒服的状态」——我清楚知道什么时候该做什么。好的一天，就是结束时能知道一切都按计划走完了。

**你工作中最棒的部分是什么？**

能和很多有意思的人聊他们的基础设施和架构，并且能提出帮到他们、让他们日子更好过的办法。帮客户解决问题是种很棒的感觉。

**你最喜欢的食物？**

泰式绿咖喱鸡。

**你最近一口气刷完的是什么？**

我儿子最近到了能看《星球大战》前六部的年龄，所以我们用几个周末把它们连着刷完了。

**你希望拥有（或者已经拥有）什么超能力？**

我对自己现在这样就挺满意！

**你从人生清单上划掉的最后一项是什么？**

移民到加拿大！

---

## 总结

- **这个岗位的核心资产是「用过」而不是「讲过」**：Solutions Engineer 的可信度来自自己运维过 Grafana、Prometheus、Loki，而不是来自演示话术。
- **它确实是个复合岗**：写博客、跑试用、收集 feature request、跟工程/支持对接，都在同一个工作日里，所以组织能力是隐性门槛。
- **「power user 转 SE」是一条可复制的路径**：作者的动机来自带 SRE 团队时的实际使用体验，这类转岗对熟悉产品的人比对纯销售背景的人更顺。
- **不要把人物访谈当技术文档读**：这篇没有任何配置或版本细节，它的信息价值在岗位定义和团队工作方式上。
- 一句话：Grafana Labs 2020 年的打法，是把最懂产品的用户直接变成和客户一起设计方案的人。
