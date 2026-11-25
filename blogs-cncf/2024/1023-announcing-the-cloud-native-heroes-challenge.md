# 云原生英雄挑战赛启动公告

> 原文标题：Announcing the Cloud Native Heroes Challenge
> 原文链接：https://www.cncf.io/blog/2024/11/13/announcing-the-cloud-native-heroes-challenge/
> 发布日期：2024-11-13

---

## 核心要点

- CNCF 在 KubeCon + CloudNativeCon 北美 2024 上宣布启动 **Cloud Native Heroes Challenge**，这是一个针对专利流氓（patent troll）的悬赏计划。
- 参与方式不是写代码，而是帮社区找出**现有技术证据（prior art）**：证明涉诉专利在申请日当天「并不新颖」。
- 可用的证据形式包括开源文档（含 release notes）、已发布的标准与规范、产品手册、文章、博客、书籍等任何公开信息。
- Kubernetes 是专利流氓最常瞄准的项目，其他云原生开源项目同样在射程之内。
- 该项目由 CNCF 与 **Unified Patents** 联合主办——后者自 2019 年起就是 Linux Foundation 在专利流氓威慑上的合作伙伴。
- 首发活动为 **Inaugural Contest**，与主计划同日上线。

## 导读

这是一篇简短的公告，宣布 CNCF 启动一个以社区众包方式对抗专利流氓的项目。理解它的关键在一个法律概念：专利有效性取决于申请日当天该发明显然是否已存在，如果能证明「早就有人这么做了」，专利就失去武器化的基础。文章解释了为什么云原生社区特别适合做这件事——技术专家对自家领域的公开材料最熟悉。文末给出参与入口和两份相关文章链接。

---

今天在 KubeCon+CloudNativeCon 北美 2024 上，CNCF 宣布了 [Cloud Native Heroes Challenge](https://www.cncf.io/heroes)：一个专利流氓悬赏计划，云原生开发者与技术从业者可以通过帮助保护我们的生态免受专利流氓侵扰来获得周边礼品与奖品。

### **为什么我们需要保护生态免受流氓侵扰**

由于云原生开源的成功与广泛普及，专利流氓正越来越多地把它当作目标。Kubernetes 是被瞄准最频繁的项目，但其他云原生开源项目同样引起了流氓的注意。专利流氓是指不销售任何产品与服务的公司；它们***唯一***的商业活动就是购买专利，然后用专利诉讼威胁技术的采用者（[进一步了解专利流氓](https://www.trollingeffects.org/)）。

### **云原生技术从业者可以怎么帮忙**

社区成员可以通过提供证据，帮助我们去解除专利流氓的武装：证明流氓所持专利中描述的发明，在专利申请提交之时其实并不「新颖」。如果该发明在申请日并不「新颖」，那么由此产生的专利就是无效的。无效性证据可以中和或削弱流氓拿专利来对付我们社区的能力。

这类证明技术早已存在的证据——专利律师称之为「现有技术」（prior art）——可以是开源文档（包括 release notes）、已发布的标准或规范、产品手册、文章、博客、书籍，或任何公开可获取的信息。

我们技术社区的成员——作为云原生技术的领域专家——具备独特的能力，能帮我们找到击败流氓所需的现有技术。

> 💡 **译注**：专利流氓的商业模式依赖「诉讼成本 > 和解金额」这个不等式，而不是专利本身多强。所以对抗的关键不是反诉，而是让专利变得不值钱：一旦有人公开提交了申请日前的现有技术，USPTO 可以据此启动单方复审（ex post 审查），专利被无效后流氓手里就只剩一张废纸。这也是为什么「找证据」这件事的门槛落在领域专家而不是律师身上——只有懂行的人才知道某段 release notes 里其实已经描述过那个「发明」。

### **参与我们的首届挑战赛！**

Cloud Native Heroes Challenge 将是一系列众包式的现有技术竞赛，从今天启动的首届竞赛（Inaugural Contest）开始。想了解更多，请访问 [www.cncf.io/heroes](http://www.cncf.io/heroes)，并阅读[首届竞赛的说明](https://www.cncf.io/blog/2024/11/13/announcing-the-inaugural-contest-for-the-cloud-native-heroes-challenge/)。

### **关于 Cloud Native Heroes Challenge 的联合主办方**

CNCF 与 [Unified Patents](https://www.unifiedpatents.com/) 联合主办这个项目，后者自 2019 年起就是 Linux Foundation 在专利流氓威慑方面的合作伙伴。Unified Patents 是***唯一***采用进攻性、社区驱动策略来威慑专利流氓的组织。

### **其他相关文章**

- [Cloud Native Heroes Challenge 首届竞赛](https://www.cncf.io/blog/2024/11/13/announcing-the-inaugural-contest-for-the-cloud-native-heroes-challenge/)
- [CNCF 与 Unified Patents 合作，以社区驱动的方式保护开源免受专利流氓侵扰](https://www.cncf.io/blog/2024/09/16/cncf-and-the-linux-foundation-partner-with-unified-patents-on-a-community-driven-approach-to-safeguard-open-source-innovation-from-patent-trolls/)

---

## 总结

- **这是一条公告，不是一个技术方案**：它要动员的是领域专家的记忆与检索能力，而不是代码贡献。
- **核心机制是「现有技术」**：只要能在专利申请日之前找到公开的技术描述，专利就可能被判定无效；开源项目天然留下了大量带时间戳的公开痕迹（release notes、规范、邮件列表）。
- **为什么瞄准云原生**：项目成功且普及面广，意味着潜在「被告」多、和解金期望值高，因而成为专利流氓的优先目标。
- **参与门槛低但价值高**：一条准确的现有技术线索可能直接让一个针对整个生态的诉讼威胁失效。
- **后续动作**：阅读首届竞赛规则，并通过 www.cncf.io/heroes 提交线索。
