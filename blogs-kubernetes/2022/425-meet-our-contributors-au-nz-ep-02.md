# 走近贡献者：APAC 地区（澳新地区）

> 原文标题：Meet Our Contributors - APAC (Aus-NZ region)
> 原文链接：https://kubernetes.io/blog/2022/03/16/meet-our-contributors-au-nz-ep-02/
> 发布日期：2022-03-16

---

## 核心要点

- 这是「Meet Our Contributors」APAC 系列的第二期，采访了澳大利亚与新西兰地区的 4 位贡献者：Caleb Woodbine、Dylan Graham、Hippie Hacker、Nick Young。
- 4 人切入上游项目的路径各不相同：合规/基础设施（Caleb、Hippie）、文档与社区支持（Dylan）、Contour 与 Gateway API（Nick），说明进入 Kubernetes 社区没有唯一入口。
- Caleb 直言当地教育落后约 8 年以上，新西兰更倾向于外包而不是培养本地云原生人才，因此 CloudNative NZ 这类社区活动的价值在于补上技术教育缺口。
- Hippie 的关键建议是结对编程：两个人对同一份工作的「异花授粉」效果，往往超过一条 PR comment 或 approve 能带来的影响。
- Nick Young 认为最好的起点就是「开始贡献」，非工作时间的投入长期会在工作中回报；活跃一段时间后你会发现自己在回答问题，再然后就成了专家。

## 导读

这一期把镜头对准澳新地区，四位受访者分别处在贡献者阶梯的不同位置：有人从 conformance 工作组做起，有人从文档起步，有人主导过 LTS 工作组，有人是 Gateway API 子项目的 maintainer。他们几乎都提到了同一个障碍——「大型项目一开始让人不知所措」——以及同一个解法：找一件具体的、小的任务开始做，并且尽量和别人一起做。文章最后给的建议不是技巧，而是心态：持续出席、主动接任务、必要时求助。

---

**作者与采访者：** [Anubhav Vardhan](https://github.com/anubha-v-ardhan)、[Atharva Shinde](https://github.com/Atharva-Shinde)、[Avinesh Tripathi](https://github.com/AvineshTripathi)、[Brad McCoy](https://github.com/bradmccoydev)、[Debabrata Panigrahi](https://github.com/Debanitrkl)、[Jayesh Srivastava](https://github.com/jayesh-srivastava)、[Kunal Verma](https://github.com/verma-kunal)、[Pranshu Srivastava](https://github.com/PranshuSrivastava)、[Priyanka Saggu](https://github.com/Priyankasaggu11929/)、[Purneswar Prasad](https://github.com/PurneswarPrasad)、[Vedant Kakde](https://github.com/vedant-kakde)

大家好 👋

欢迎回到 APAC 地区「Meet Our Contributors」博客系列的第二期。

本期将介绍来自澳大利亚与新西兰地区的四位杰出贡献者，他们在上游 Kubernetes 项目中扮演了多样化的领导与社区角色。

闲话少叙，我们直接进入正文。

> 💡 **译注**：文中反复出现的「贡献者阶梯」（contributor ladder）指 Kubernetes 社区的一套角色晋升路径：从提交 PR 的 contributor，到 member（org member，拥有仓库成员权限）、reviewer（可以对 PR 打 `/lgtm`）、approver（可以 `/approve` 并合并），再到子项目或 SIG 的 lead/maintainer。每一级的门槛不在代码量，而在于「社区是否信任你能独立判断」——这也是为什么本文几位受访者都强调持续出席例会和参与讨论，而不是只刷 PR 数量。

## [Caleb Woodbine](https://github.com/BobyMCbobs)

Caleb Woodbine 目前是 ii.nz 组织的成员。

他于 2018 年作为 Kubernetes Conformance 工作组成员开始为 Kubernetes 项目做贡献。那段经历是正向的，他得益于同样来自新西兰的贡献者 [Hippie Hacker](https://github.com/hh) 的早期指导。

此后他通过 `SIG k8s-infra` 和 `k8s-conformance` 工作组为 Kubernetes 项目做出了重要贡献。

Caleb 还是 [CloudNative NZ](https://www.meetup.com/cloudnative-nz/) 社区活动的联合组织者，这些活动旨在把 Kubernetes 项目的影响扩展到新西兰全国，以推动技术教育并改善就业机会。

> *APAC 需要更多外展活动，教育工作者和大学必须把 Kubernetes 捡起来，因为他们非常缓慢，落后了大约 8 年以上。新西兰往往宁愿付钱给海外，也不愿在本地培养掌握最新云技术的人才。*

## [Dylan Graham](https://github.com/DylanGraham)

Dylan Graham 是来自澳大利亚阿德莱德的一名云工程师。他自 2018 年起为上游 Kubernetes 项目做贡献。

他说，参与如此大规模的项目起初让人不知所措，但社区的友好与开放帮助他走了过来。

他从为项目文档做贡献开始，现在主要聚焦 APAC 地区的社区支持工作。

他相信，持续出席社区/项目会议、主动承担项目任务，并在需要时寻求社区指导，可以帮助有志于此的新开发者成为有效的贡献者。

> *成为大社区一份子的感觉真的很特别。我遇到了很多了不起的人，甚至在疫情之前还在现实中见过一些 :)*

## [Hippie Hacker](https://github.com/hh)

Hippie 作为战略倡议（Strategic Initiatives）承包商为 CNCF.io 工作了近 5 年以上，身在新西兰。他是 k8s-infra、API 一致性测试、云厂商一致性提交，以及 apisnoop.cncf.io 这些上游 Kubernetes 与 CNCF 项目领域的活跃贡献者。

他回忆起自己早期参与 Kubernetes 项目的经历，大约始于 5 年前，当时他所在的公司 ii.nz 演示了[用 PXE 从树莓派网络引导，并在集群内运行 Gitlab 来在服务器上安装 Kubernetes](https://ii.nz/post/bringing-the-cloud-to-your-community/)。

他描述自己的贡献体验：一开始试图一个人把所有重活干完，后来才看到集体贡献的好处——它减少了倦怠、实现了任务拆分，让人们能凭自己的节奏持续推进。

他建议新贡献者采用结对编程。

> *不同思路之间的异花授粉，以及两双眼睛盯着同一份工作，往往能产生比一条 PR comment 或一次 approve 放大得多的效果。*

## [Nick Young](https://github.com/youngnick)

Nick Young 在 VMware 工作，是 CNCF 入口控制器 Contour 的技术负责人。他从一开始就活跃于上游 Kubernetes 项目，最终成为 LTS 工作组的主席，在那里为用户关切发声。他目前是 SIG Network Gateway API 子项目的 maintainer。

他的贡献路径值得一提：他很早就开始接触 Kubernetes 项目的主要领域，这使他的成长轨迹不同于多数人。

他断言，新贡献者能做的最好的事就是「开始贡献」。如果贡献内容与本职工作相关，那当然很好；不过把非工作时间投入到贡献里，长期来看也会在工作上得到回报。他认为应当鼓励新贡献者——尤其是目前已经是 Kubernetes 用户的人——参与到更高层级的项目讨论中。

> *只要保持活跃并持续贡献，你就能走很远。活跃一段时间之后，你会发现自己能回答问题了；能回答问题就意味着别人会来问你，不知不觉间你就成了专家。*

---

如果你有推荐或建议我们接下来该采访谁，请在 #sig-contribex 告诉我们。非常感谢你的建议。我们也很高兴能有更多伙伴协助我们接触社区里更多优秀的人。

下一篇再见。在此之前，祝大家贡献愉快！👋

---

## 总结

- **入口不止一条**：合规、基础设施、文档、社区支持、具体子系统（Contour / Gateway API）都通向同一套贡献者阶梯，不必先「精通 Kubernetes」再开始。
- **最大的心理门槛是规模**：四位受访者都提到「一开始不知所措」，而破解方法不是先系统学习，而是找一个具体的小任务做完第一轮 review 循环。
- **结对编程被单独点名**：两人协作对同一份改动的收益，往往大于事后的一条 review 意见——这也是新手最容易被忽略的加速方式。
- **社区建设与代码贡献同等重要**：Caleb 与 Dylan 的工作重点是本地外展，因为澳新地区的瓶颈不在缺项目，而在缺教育供给与就业路径。
- **一句话概括**：他们的共同答案是把贡献当成一种持续出席的日常，而不是一次性的技能展示。
