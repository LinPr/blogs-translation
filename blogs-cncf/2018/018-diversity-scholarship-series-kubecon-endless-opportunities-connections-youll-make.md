# 多元化奖学金系列：KubeCon——无尽的机会，以及你会结识的人

> 原文标题：Diversity scholarship series: KubeCon – endless opportunities and the connections you’ll make
> 原文链接：https://www.cncf.io/blog/2018/02/15/diversity-scholarship-series-kubecon-endless-opportunities-connections-youll-make/
> 发布日期：2018-02-15
> 原文作者：Cheryl Fong（新罕布什尔大学 UNH 计算机科学专业学生）

---

## 核心要点

- 作者 Cheryl Fong 是新罕布什尔大学（UNH）计算机科学专业学生，靠 CNCF 多元化奖学金参加了 KubeCon + CloudNativeCon North America 2017；她接触 Kubernetes 的路径是「操作系统 → 容器 → 编排」，身边没有任何人能指路。
- 全程最困扰她的不是技术，而是「我是不是占了别人的名额」这种冒名顶替感——她甚至到了会场都还在想这个问题。
- 真正解掉这个心结的是 Day 0 的 EmpowerHer 活动（约 100 名女性参加）：一位没有大学学历、在重视多元的 WP Engine 工作的与会者的自述，让她意识到自我怀疑是普遍现象而非个人缺陷。
- 她记录的三次偶遇都发生在非正式场合：机场 1 号巴士上搭话认识 Docker/Kubernetes maintainer Marcos Liljedhal、一起吃鸡翅时遇到 NYU 教授 Justin Cappos（TUF 项目负责人）、以及 EmpowerHer 结束时被误认成另一个人而聊起来的 Takuya Noguchi。
- Justin Cappos 介绍的 TUF（The Update Framework）针对的是软件更新链路里的薄弱环节：防数据篡改、防密钥泄露，这正是后来供应链安全议题的前身。
- 她的结论是贡献不一定要写代码：从文档开始是进入 Kubernetes 社区成本最低的入口。

## 导读

这是一篇奖学金获得者的长篇参会手记，回答的问题是「一个自学者如何在一个人人看起来都比自己强的社区里找到位置」。结论分两层：心理上，冒名顶替感要靠「听到别人也有同样的感觉」来化解，而不是靠攒够技术再上场；方法上，真正的机会都藏在议程之外——巴士、餐台、会后聚会这些没有议题表的场合。读完你能看到 2018 年初 Kubernetes 社区的剖面：一位学生、一位 maintainer、一位大学教授、一位自费从东京飞来的 Cloud Native Ambassador，他们的交集并不是某场演讲，而是愿意先开口。文中 TUF 的片段还提供了一条线索：今天被反复讨论的供应链安全，在那时已经是 CNCF 托管项目里的课题。

---

CNCF 提供了 103 份多元化奖学金，资助开发者与学生参加 [KubeCon + CloudNativeCon North America 2017](http://events17.linuxfoundation.org/events/kubecon-and-cloudnativecon-north-america)。本文由奖学金获得者 Cheryl Fong 撰写，她是[新罕布什尔大学（UNH）](https://unh.edu/)计算机科学专业的学生，分享她参会听讲、认识社区的经历。

**前言：**

作为 Kubernetes 社区里相当新的成员，我与社区的互动体验是压倒性的欢迎。通常我还没开口，帮助就已经递过来了。作为一句鼓励和感谢：请继续互相帮助，因为你们确实帮到了我。

**简短自我介绍：**

学习 Kubernetes 对我来说不是一条直路，它是我偶然撞上的——身边没有人听说过它，即使听说过，也不知道从哪儿开始。我是在学习操作系统的过程中，一头撞进了一个全是容器的世界，然后找到了 Kubernetes，也就是「编排容器的一种方式」！

作为大学生，同时兼顾课业和副业项目是有挑战的。学 Docker 和 Kubernetes 恰好是其中之一。找到这个平衡点很琐碎，但只要有练习、灵活性和动力，任何人都能做到！

[关于我是谁，这里有更多内容](http://universityinnovation.org/wiki/Cheryl_fong#Autobiography:)

**我是拿这份奖学金的合适人选吗？**

收到 KubeCon 奖学金时，我心里是矛盾的。作为一个刚上手 Docker 和 Kubernetes、大概既没多少实践也没有像样用例的人，这感觉像是中了彩票。

我当然为被选中而高兴，但也会想：我是不是拿走了别人宝贵的位置？「我到底是不是该来」的念头，直到我在会场里都还在。

不过，KubeCon [Day 0](https://spark.adobe.com/page/98Vrq05qeJUVT) 的 [EmpowerHer](https://kccncna17.sched.com/event/CUme/empowher-evening-event) 活动帮我把自我怀疑放到了一边。这个活动最多 100 名女性参加，氛围非常随意，我到的时候每个人都在深聊，还看不到男性在场。

那天晚上，我和一位我称之为「潜力小姐」的年轻女士一起走了一段自我成长的旅程。Miss Potential 举止专业，虽然没有大学学历，却在 [WP Engine](https://wpengine.com/)（一家非常重视多元与平等的公司）就职，却感到难以名状的不安。有意思的是，她拥有那种一眼看上去就很自信的气场。

正是在与活动上的女性、尤其是与更资深、职位更高的专业人士的群体交谈中，一个共同的主题浮现出来：「觉得自己不够格是常事，能改进的只有我们自己——管好情绪、知道自己不知道什么、然后继续学。」参加完这个活动，我感到自信提升了，也因为被这样确认而松了一口气，我相信 Miss Potential 也是。非常感谢组织这次聚会的人。

> 💡 **译注**：这段值得停下来看的是「冒名顶替感」（impostor syndrome）与开源社区的结构性关系。开源的评价体系是公开的——commit 数、star、被 merge 的 PR、会议演讲记录——这让新人的自我评估几乎完全建立在「可被他人看到的产出」上，而学习期的产出天然接近于零。于是「我不够格」不是心理问题，而是把公开指标当成了唯一尺度的结果。文中给出的解法不是「攒够资历再上场」，而是换一个参照系：与同处学习期的人对照。这也解释了为什么这类奖学金的价值远超一张门票——它把一批处在同一阶段的人放进同一个房间，让参照系重新校准。

**值得提及的人：**

参加这次大会的，是来自世界各地、才华横溢且目标明确的人。没有他们，KubeCon、Kubernetes 社区和 CNCF 不会是今天的样子。

以下不分先后、不表示偏好，我想提几个人，表达对他们为社区所做之事的欣赏与感谢，也希望他们继续做下去。这并不排除那些未被提到的人。

- [Marcos Liljedhal](https://twitter.com/marcosnils)

Marcos 是我遇到的第一个也要去 KubeCon 的人，在开往市中心的机场 1 号巴士上。如果我没有在下车前最后一分钟鼓起勇气跟他说话，我可能既不会遇到 Justin，第一次到奥斯汀也不会那么顺利。原来他也是奖学金获得者；更厉害的是，他是 Docker 和 Kubernetes 的 maintainer，还是 [Docker 与 Kubernetes 教程](https://labs.play-with-docker.com/#)（例如 [Play with Kubernetes](https://labs.play-with-k8s.com/)）的创造者。

- [Justin Cappos 教授](http://engineering.nyu.edu/people/justin-cappos)

遇到 Justin 纯属意外（他正好走到我和 Marcos 吃鸡翅的那张桌子前）。他是那种你跟他待着很放松、可以一起去泡吧的教授——那个寒冷的夜晚（[Day 2 与 Day 3](https://spark.adobe.com/page/I11RuMBIlkM7a)），我们和刚认识的几个人[在 Rainey Street 就是这么干的](https://kccncna17.sched.com/event/CUEd/all-attendee-party-join-us-on-rainey-street)。他在所有能想象的方面都很出色，把自己做的东西讲得极清楚，而且就是很好聊。

[Atoms of Confusion](https://atomsofconfusion.com/) 是他目前在 NYU 主导的项目之一，另一个是 [The Update Framework](https://github.com/theupdateframework)（TUF）：

一个提供防护的框架，用来抵御数据篡改、密钥泄露以及其他更隐晦的攻击，针对的是当今软件更新系统与签名策略中的薄弱环节。

[观看这个视频，了解 TUF 是什么以及怎么用。](https://youtu.be/JfAil-15YJw)

分享一段我喜欢的 Atoms of Confusion 例子：

[语句中的预处理器：](https://atomsofconfusion.com/data#preprocessor-statement)

```
int V1 = 1  
#define M1 1  
+1;
```

实际含义是：

```
int V1 = 1+1;  
#define M1 1
```

[更多例子可以在 Atoms of Confusion 的数据页找到](https://atomsofconfusion.com/data)。

- [Takuya Noguchi](https://twitter.com/tn961ir)

Takuya 是在 EmpowerHer 活动快结束时过来的几位男性之一。他从日本东京远道而来，也是奖学金获得者之一。我们的相遇很有意思：他以为我是他早先遇到的某个来自中国的女孩，于是就有了这段对话。

作为在业余时间给 Gitlab、Docker、Kubernetes 和 Prometheus 做贡献的人，他还把时间拉得更长（除此之外他有一份全职工作和四口之家），在东京为这些技术组织 meetup、做演讲、邀请嘉宾分享。事实上，他也是一位 Cloud Native Ambassador。

**以下是一些对我人生产生积极影响的人：**

特别感谢：

来自 [CoreOS](https://coreos.com/) 的 [Erica Von Buelow](https://kccncna17.sched.com/erica.vonbuelow)

Erica，你给我的远超我所求！

十分感谢：

来自 [Crowdfire](https://www.crowdfireapp.com/) 的 [Amanpreet Singh](https://twitter.com/) 与奖学金获得者、tweakbytes.com 的创造者 [Balakarhikeyan Raja](https://www.linkedin.com/in/balakarthikeyan-r-66b150a7)，两人都从印度远道而来，让我的 KubeCon 经历难以忘怀。

另外，感谢 Natasha Woods 帮我把这篇博文整理出来并发布到网上！

**最后的想法：**

KubeCon 不仅让我看到新技术、教会我新技巧与新技能、给了我动力、带来新体验，还让我接触到一个至今仍在联系的人脉网络。KubeCon 在各方面都以某种方式改善了我的生活。

如果你还没有[给 Kubernetes 做过贡献](http://github.com/kubernetes)，从文档开始是个不错的入口。[开源贡献](https://opensource.guide/)可以有很多形式，不一定要写代码。

亲爱的读者，如果你有兴趣申请 [KubeCon 的 CNCF 多元化奖学金](https://events.linuxfoundation.org/)，我建议你尽快动手！

我将用一个动态相册结束这篇博文，记录我个人在 KubeCon 看到的画面。**从 Day 0 到 Day 3 的体验走查：**

- [Day 0](https://spark.adobe.com/page/98Vrq05qeJUVT/)
- [Day 1](https://spark.adobe.com/page/LdBmV1ZTjwZvN/)
- [Day 2 & 3](https://spark.adobe.com/page/I11RuMBIlkM7a/)

## 总结

- 这篇手记最有价值的不是技术内容，而是一份诚实的过程记录：入场前的自我怀疑、会场里的二次怀疑、以及被同类经历化解的具体路径。
- 奖学金的分配逻辑值得注意：103 份名额中最初只有 30 份，追加的 73 份把「够不够格」的门槛从履历转向了潜力——作者的入选本身就是这个判断的证据。
- 机会的实际分布不服从议程表：三次关键相遇分别发生在机场巴士、餐台和会后活动，共同点只是「先开口」。
- TUF 的出现是一条时间线线索：2018 年初「软件更新链路里的签名与密钥」已是 CNCF 托管项目，几年后它会以供应链安全的名字成为主流议题。
- 对自学者的可操作建议只有一句：把「写代码」从贡献的定义里拿掉。文档、教程、答疑同样是被需要的工作，而且进入成本最低。
