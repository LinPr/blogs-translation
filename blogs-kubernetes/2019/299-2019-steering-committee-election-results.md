# 2019 指导委员会选举结果公布

> 原文标题：2019 Steering Committee Election Results
> 原文链接：https://kubernetes.io/blog/2019/10/03/2019-steering-committee-election-results/
> 发布日期：2019-10-03

---

## 核心要点

- 2019 年选举是 Kubernetes 治理的一个里程碑：最初的 bootstrap 委员会整体转为 emeritus（荣休），委员会席位收敛到最终的 **7 席**，且全部成员都由社区选举产生。
- 四位候选人赢得两年任期并立即生效：Christoph Blecker、Derek Carr（Red Hat）、Nikhita Raghunath（Loodse）、Paris Pittman（Google）。
- 他们与 Aaron Crickenberger（Google）、Davanum Srinivas（VMware）、Timothy St. Clair（VMware）共同补齐 7 席；后三人的席位将在一年后的同一时间改选。
- 此后每届选举只改选 **3 到 4 人**，任期两年，形成滚动换届，避免委员会一次性整体换血。
- 本次共有 **377** 名选民投票，投票系统由 Cornell University 的 CIVS 提供。

## 导读

这篇文章短、信息密度高：它宣布了 Kubernetes 指导委员会 2019 年选举的最终结果，并交代了从此固定下来的治理规则——7 个席位、两年任期、每年只改选其中 3 到 4 席。文中列出了 4 位新当选成员与 3 位留任成员，向 bootstrap 委员会与荣休成员致谢，并给出了参与委员会工作的具体入口。读完之后你应该能说清 Kubernetes 的最高治理机构是怎么组成的、下一次换届是什么时候、以及普通贡献者可以通过什么渠道影响它。

---

[2019 年指导委员会选举](https://git.k8s.io/community/events/elections/2019)对 Kubernetes 项目来说是一个标志性的节点：最初的 bootstrap 委员会正式转为 emeritus（荣休），委员会规模也已收缩到最终分配的 7 席。指导委员会的所有成员现在都由 Kubernetes 社区完全选举产生。

往后，每届选举将选出 3 人或 4 人进入委员会，任期两年。

> 💡 **译注**：为什么是 7 席、为什么每年只改选 3 到 4 席？这是刻意的治理设计。如果 7 个席位同时到期重选，委员会可能在一次投票后彻底换人，项目治理的连续性与机构记忆都会断档；滚动换届让每次只有一半左右成员更替，新老成员始终共存，任何一届委员会里都有人经历过上一轮决策。席位固定为奇数，则是为了在需要表决时避免平票。

## 选举结果

Kubernetes 指导委员会选举已经结束，以下候选人胜出，获得两年任期并立即生效（按 GitHub handle 字母序排列）：

- **Christoph Blecker（[@cblecker](https://github.com/cblecker)），Red Hat**
- **Derek Carr（[@derekwaynecarr](https://github.com/derekwaynecarr)），Red Hat**
- **Nikhita Raghunath（[@nikhita](https://github.com/nikhita)），Loodse**
- **Paris Pittman（[@parispittman](https://github.com/parispittman)），Google**

他们与 Aaron Crickenberger（[@spiffxp](https://github.com/spiffxp)，Google）、Davanum Srinivas（[@dims](https://github.com/dims)，VMware）以及 Timothy St. Clair（[@timothysc](https://github.com/timothysc)，VMware）一起组成完整委员会。Aaron、Davanum 和 Timothy 占有的席位将在明年此时进入选举。

## 特别致谢

- 感谢最初的 bootstrap 委员会，他们建立了项目最初的治理结构，并主持了长达数年的过渡期：
  - Joe Beda（[@jbeda](https://github.com/jbeda)），VMware
  - Brendan Burns（[@brendandburns](https://github.com/brendandburns)），Microsoft
  - Clayton Coleman（[@smarterclayton](https://github.com/smarterclayton)），Red Hat
  - Brian Grant（[@bgrant0607](https://github.com/bgrant0607)），Google
  - Tim Hockin（[@thockin](https://github.com/thockin)），Google
  - Sarah Novotny（[@sarahnovotny](https://github.com/sarahnovotny)），Microsoft
  - Brandon Philips（[@philips](https://github.com/philips)），Red Hat
- 同时感谢其他荣休的指导委员会成员，社区感谢你们此前的付出：
  - Quinton Hoole（[@quinton-hoole](https://github.com/quinton-hoole)），Huawei
  - Michelle Noorali（[@michelleN](https://github.com/michelleN)），Microsoft
  - Phillip Wittrock（[@pwittrock](https://github.com/pwittrock)），Google
- 感谢所有站出来参选的候选人。希望每一届选举中，我们都有一批像你们这样愿意推动社区前行的人。
- 感谢投出选票的全部 377 名选民。
- 最后但同样重要：感谢 Cornell University 托管 [CIVS](https://civs.cs.cornell.edu/)！

> 💡 **译注**：CIVS 是 Cornell University 的 Condorcet Internet Voting Service。Kubernetes 选举没有采用「一人一票、得票最多者当选」的简单多数制，而是让选民对候选人排序，用 Condorcet 类方法汇总。原因是多人竞争同一批席位时，简单多数容易选出「反对者最集中」的人；排序投票能选出两两对比中最少被排斥的候选人，结果也更容易被落选方接受。

## 参与指导委员会的工作

你可以跟进指导委员会的[待办事项（backlog items）](https://github.com/kubernetes/steering/projects/1)，也可以通过在他们[仓库](https://github.com/kubernetes/steering)里开 issue 或提 PR 来表达意见。委员会每两周在[周三 20:00 UTC](https://github.com/kubernetes/steering) 开会，并经常参加 Meet Our Contributors 活动。你也可以通过他们的公开邮件列表 [steering@kubernetes.io](mailto:steering@kubernetes.io) 联系他们。

指导委员会会议：

- [YouTube 播放列表](https://www.youtube.com/playlist?list=PL69nYSiGNLP1yP1B_nd9-drjoxp0Q14qM)

## 总结

- **这次选举是治理成型的终点，不是起点**：bootstrap 委员会完成历史使命退场，7 席全部民选，Kubernetes 的顶层治理从「过渡安排」变成「稳定制度」。
- **席位与节奏是配套设计的**：7 席保证表决不出现平票，两年任期加每年改选 3 到 4 席保证滚动换届，避免治理层一次性断层。
- **关注下一次换届**：Aaron Crickenberger、Davanum Srinivas、Timothy St. Clair 的席位将在 2020 年同期改选，这是判断委员会构成走向的时间点。
- **参与门槛比想象中低**：委员会的双周会议、GitHub backlog、公开邮件列表对所有人开放，提案不必先成为委员会成员才能提出。
- **377 张选票对应的是一个仍在扩张的贡献者群体**：投票率与候选人数量是观察项目治理健康度的两个信号，比会议纪要更直观。
