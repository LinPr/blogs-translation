# 我的 CNCF 导师计划与开源之旅

> 原文标题：My journey of CNCF mentorship and open source
> 原文链接：https://www.cncf.io/blog/2023/12/22/my-journey-of-cncf-mentorship-and-open-source/
> 发布日期：2023-12-22

---

## 核心要点

- 起点选在 Kubernetes 文档而非核心代码：第一个 PR 是修一处标注错误的 `kubectl` 命令（kubernetes/website#42086），走完 EasyCLA 与数周评审后合入。
- 找项目的路径是 CNCF 的 mentoring 仓库 → LFX 导师计划 → Karmada（多 Kubernetes 集群管理平台），任务定为补齐 Karmada 的 API 文档。
- 方案被否了两轮：现成的 swagger 转文档工具只输出 HTML（Docusaurus 只吃 Markdown），且部分已停止维护；自研 Go 脚本又带来长期维护负担。
- 最终答案是复用 Kubernetes API docs generator，改造后从代码库直接生成文档，产物上线到 karmada.io 的 API 分类页。
- 申请材料是简历、cover letter 加若干问答，几周后收到录取邮件；文末给出 6 条提高录取概率的建议，核心是「先贡献，再申请」。

## 导读

这是一篇个人经历，但它的实用价值在于把「怎么进入一个大型开源项目」拆成了可复制的步骤：从文档这种低风险入口切入，用一次被合入的 PR 建立可信度，再顺着 CNCF 的官方渠道找到带薪导师项目。技术部分同样有参考意义——一个看似简单的「把 swagger 变成文档站」的任务，卡点不在写代码，而在渲染格式与长期维护成本，最后靠复用上游工具解决。作者也坦白了导师计划真正的产出：不是一段可交付的代码，而是与资深工程师协作的能力，以及对一个社区做事方式的熟悉。

---

## 走进开源世界

2023 年夏天，我决定跳进开源世界，作为学生拿一些真实的软件开发经验。我有 DevOps 背景，于是决定为 GitHub 上的 Kubernetes 做贡献。但它的复杂度把我推到了一个更可控的起点——为 Kubernetes 文档做贡献。

## 我的第一个 Pull Request

带着决心，我加入了 Kubernetes 社区的 Slack，并在 GitHub 上搜索适合新手的 issue。一处标注错误的 `kubectl` 命令吸引了我的注意，于是——成了，我把它修好了（[这里是那个 pull request](https://github.com/kubernetes/website/pull/42086)）。在签署 EasyCLA、经历数周的评审之后，成功来敲门了——看到自己的第一个贡献被合入，那种兴奋感无可比拟。

> 💡 **译注**：为什么建议从文档而不是代码开始？文档仓库的评审标准是「事实正确、表述清楚」，不需要你先理解调度器或 CRI 的实现细节，因此反馈回路短、被合入的概率高。而一次合入记录本身就是后续申请导师计划时最有力的凭证——它证明你能走完 CLA、CI、review 这一整套流程。

## 寻找导师

作为新人，我需要一位导师。于是我联系了 Kubernetes 社区里的几位朋友，并偶然在 GitHub 上发现了 [CNCF mentoring 仓库](https://github.com/cncf/mentoring)——一个汇集机会的宝贵资源。

## 探索导师机会

在 CNCF 的仓库里，我找到了 LFX 导师计划，它的时间安排与我的日程完全吻合。创建 LFX 账号后，我浏览了各个项目，认定 [Karmada](https://karmada.io/)——一个多 Kubernetes 集群管理平台——与我的兴趣和技能最为匹配。我申请的任务是为它补充 API 文档。

## 我申请 LFX 导师计划的过程

申请流程包括提交简历、一封 cover letter，以及回答几个问题。几周后，一封邮件到了，通知我被 Karmada 的 LFX 导师计划录取。

## 项目启动

我的导师 [Zhen Chang](https://github.com/XiShanYongYe-Chang) 和 [Hongcai Ren](https://github.com/RainbowMango) 在 Slack 上联系了我。我们的任务是补充 Karmada 的 API 文档。手里有一个 swagger 文件，又在 [Docusaurus](https://docusaurus.io/)（站点所用的工具）上碰到了麻烦，我们开始寻找理想的文档方案。

我们试了各种从 swagger 文件生成 API 文档的工具，但没有一个能完美满足需求。Docusaurus 只支持 Markdown 格式的文档，而那些工具生成的是 HTML 格式。这些工具还有另一个问题：其中一些已经不再维护了。于是我们决定自己写一个 Go 脚本，把 swagger 文件转成 API 文档。

但自研脚本又引出了未来维护的顾虑。这促使我的导师介绍了 [Kubernetes API docs generator](https://github.com/kubernetes-sigs/reference-docs/tree/master/gen-apidocs)。在 [Chaosi](https://github.com/chaosi-zju) 的协助下，我们改造了这个工具以适配 Karmada 的需要，成功地从代码库本身生成了 API 文档。结果是：[API 文档](https://karmada.io/docs/next/category/karmada-api/)上线了。

> 💡 **译注**：这里的关键决策不是「哪个工具生成得最快」，而是「谁来维护它」。一次性脚本能在几天内交出成果，但会在半年后变成没人敢动的黑盒；复用上游已被 Kubernetes 自身验证过的生成器，等于把维护责任部分转移给了上游社区。评估自研 vs 复用时，把「两年后的维护成本」算进去，结论往往就变了。

## 导师计划的收获

与资深工程师协作，是这段导师经历中最亮眼的部分。参与讨论、学习实用技能——从读懂 swagger 文件到用 Go 写脚本——都让我的体验更丰富。导师计划同时也提供了很好的社交机会。

我发现 Karmada 社区非常友好、乐于接纳新人。我确实有计划在 Karmada 做更多贡献，也希望社区能继续帮助我的开源贡献之路。

## 给未来学员的建议

以下是一些能提高你被选中概率的建议。

1. 掌握基础：Git、GitHub、分支与 pull request。
2. 培养对开源的真实热情。
3. 选一个你热爱的项目，并坚持下去。
4. 在申请之前先做贡献，以提高成功率。
5. 保持活跃于开源社区。
6. 拥抱学习的过程。

## 最后的话

这段导师经历是宝贵的学习机会，它强调的是个人成长，而不是一段类似打工的体验。不要羞于向导师提问；完成之后，你会更有能力做出有影响力的开源贡献。对学生来说，这段旅程会为你打开认识优秀的人、获得真实软件开发经验的门——远胜于只是跟着一步步的教程做。

感谢阅读！有任何问题？欢迎在下面留言。让我们[在 LinkedIn 上连接](https://www.linkedin.com/in/mohammedaffan7/)，我一直乐于与其他开源爱好者扩展人脉。一起成长！

## 总结

- **入口选择决定成功率**：从文档仓库切入，反馈快、门槛低，一次合入即可作为后续申请的凭证。
- **找机会要走官方渠道**：CNCF mentoring 仓库汇总了 LFX 等计划，按自己的时间与技能筛选，比盲目投递有效。
- **真实任务的卡点常不在编码**：Karmada 的 API 文档最终受制于「渲染格式」与「长期维护」两个非功能约束，复用上游生成器才是正解。
- **导师计划的产出是能力而非交付物**：与资深工程师协作、熟悉社区运作方式，比多写几行代码更值钱。
- **「先贡献再申请」是最强的信号**：6 条建议里，只有这一条能直接把「感兴趣」变成「已验证」。
