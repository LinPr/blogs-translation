# 宣布两项新的 Cloud Native Heroes 挑战赛

> 原文标题：Announcing Two New Cloud Native Heroes Challenges
> 原文链接：https://www.cncf.io/blog/2025/03/31/announcing-two-new-cloud-native-heroes-challenges/
> 发布日期：2025-03-31
> 原文作者：CNCF

---

## 核心要点

- CNCF 新增两场 Cloud Native Heroes Challenge，目标是帮助击退专利蟑螂 Lower48 IP, LLC 针对 Shopify 主张的两件美国专利。
- 两场赛事独立参赛、独立评奖：可只参加其中一场，也可两场都参加，两场都参加就有两次获奖机会。
- 奖励包括周边、KubeCon + CloudNativeCon 门票，以及最高 3,000 美元现金；所有参赛者都能拿到一件 Cloud Native Hero T 恤。
- 需要提交的是「现有技术（prior art）」：能证明专利所描述的方法在申请日之前就已公开存在的英文材料。
- 可接受的证据类型很宽：开源文档与 release notes、文章与书籍、会议演讲记录、产品手册、标准与规范文档，以及更早优先日的其他专利。
- 已被列在赛事说明「known references」标签页里的材料不能再提交，重复提交无效。

## 导读

这是 CNCF 与 Unified Patents 合作开展的专利蟑螂阻击项目的第三次公开征集，这次针对的是 Lower48 IP, LLC 起诉 Shopify 时主张的两件专利：一件讲树与符号串之间的数据转换（优先日 2005-02-27），一件讲把数据库内容转成层次化树结构再做查询（优先日 2005-04-28）。文章逐字列出了两件专利的权利要求 1，因为参赛者提交的现有技术必须覆盖其中的**全部**要素。参与方式是把符合条件的历史材料提交到 Unified Patents 的赛事页面，CNCF 同时提供参与指南、Slack 频道与 1:1 辅导。如果你知道某个 2005 年前后就已经存在的解析器、编译器或数据库实现做过类似的事，这篇公告就是它在找的东西。

*帮我们击退一个专利蟑螂——它主张「复杂层次化数据的操作」与「层次化数据的分析」是 2005 年发明的。*

我们很高兴推出 2 场新的 [Cloud Native Heroes Challenge](http://cncf.io/heroes) 竞赛：通过帮助我们抵御专利蟑螂、保卫生态，你可以赢得周边、一张 KubeCon + CloudNativeCon 门票，和/或 3,000 美元现金奖。

我们正在征集信息，用以无效化专利蟑螂 Lower48 IP, LLC 针对 Shopify 主张的 2 件不同的美国专利。每件专利对应一场独立竞赛，各有各的奖项。你可以只参加其中一场而不参加另一场，但如果两场都参加，你就有 2 次获奖机会！

继续读下去，了解这些竞赛以及如何参赛。

**第一场竞赛与被挑战的专利**

第一件被挑战的专利（US-7681177-B2）涉及一种在层次化结构（尤其是树与符号串）之间转换数据的方法与系统，目标是简化对复杂层次化数据的操作。我们正在征集现有技术，用以无效化该专利的权利要求 1，其原文如下：

> 1. 一种方法，包括：由处理器执行指令以：按照树与符号串之间的关联（所述关联包含最多两种或更多种分组符号类型），把一个或多个表示树的电数字信号转换为一个或多个表示对应符号串的电数字信号，所述一个或多个符号串按照符号串与数值之间的关联而与一个或多个对应数值相关联；以及对表示所述一个或多个符号串的所述一个或多个信号进行操作，以按照所述符号串与数值之间的关联，提供一个或多个表示结果符号串的电数字信号，该结果符号串与一个结果数值相对应，其中所述结果数值表示对所述一个或多个对应数值所做的一次算术运算。

该专利的优先日是 2005 年 2 月 27 日。更多信息见 [’77 竞赛参赛页](https://patroll.unifiedpatents.com/contests/nejqD8M975WrKxFTY)与 [’77 专利信息](https://portal.unifiedpatents.com/patents/patent/US-7681177-B2)。

**第二场竞赛与被挑战的专利**

第二件被挑战的专利（US-11100070-B2）聚焦于操作与分析层次化数据的方法与系统，尤其是通过转换成树结构来实现。我们正在征集现有技术，用以无效化该专利的权利要求 1。权利要求 1 的全文如下：

> 1. 一种查询数据库或其一部分的方法，包括：从一个或多个物理存储设备访问指令，以供一个或多个处理器执行；由所述一个或多个处理器执行从所述一个或多个物理存储设备访问到的指令；在至少一个所述物理存储设备中存储信号值（包括数值型信号值），这些信号值是由所述一个或多个处理器执行所访问的指令而产生的，其中所述一个或多个物理存储设备还存储该数据库或其一部分；其中所访问的指令用于通过一个或多个与该数据库或其一部分中的内容相对应的数值型信号值，把该数据库或其一部分转换为层次化结构树的形式；其中执行所述转换指令包括：通过所述一个或多个数值型信号值生成所述层次化结构树，该层次化结构树包含由二进制数字信号和/或状态构成的电子内容；并且其中执行所述转换指令包括：通过至少一个数值型信号值向该数据库或其一部分发起查询，以取出该数据库或其一部分中的内容。

该专利的优先日是 2005 年 4 月 28 日。更多信息见 [’70 竞赛参赛页](https://patroll.unifiedpatents.com/contests/FupbzXSAj9HHcfWvv)与 [’70 专利信息](https://portal.unifiedpatents.com/patents/patent/US-11100070-B2)。

**征集现有技术**

[「现有技术」（prior art）](https://www.cncf.io/heroes/#what-is-prior-art)是一个法律术语，指在专利申请之前就已存在的技术知识。现有技术可以用来无效化或削弱专利蟑螂的专利：只要能证明被主张的发明在提交专利申请时已经存在、并不「新颖」，就够了。

如果你知道任何公开可得的材料，能够证明上述发明**全部要素**的相关技术在 **2017 年 9 月 26 日**（被挑战专利的优先日）之前就已经存在，请把这些证据作为「现有技术」提交到本竞赛。但请注意，已列在[赛事说明](https://patroll.unifiedpatents.com/contests/mJ5QT4wkDCCjhy9xb)「known references」标签页中的材料不符合条件，不能在本竞赛中提交。

可作为现有技术提交的材料示例包括：

- 开源文档，包括 release notes
- 文章、书籍及其他出版物
- 技术会议演讲的书面记录
- 产品手册或产品说明
- 标准与规范文档
- 任何其他在被挑战专利优先日之前就已公开存在的（英文）文档
- 优先日早于被挑战专利优先日的其他专利

**参与说明**

关于参赛的详细步骤，请见我们的[参与说明](http://cncf.io/heroes/participation-instructions)与 [Heroes Challenge 项目主页](http://cncf.io/heroes)，并可从[本竞赛页面](https://patroll.unifiedpatents.com/contests/mJ5QT4wkDCCjhy9xb)进入。请注意，奖项种类丰富，且所有参赛者都会获得一件免费的 Cloud Native Hero T 恤。

如果你有疑问，或希望预约一次 1:1 辅导——由 Heroes Challenge 团队的一位成员带你走完参赛流程的任一环节——请在 CNCF Slack 的 [#heroes-challenge](https://cloud-native.slack.com/archives/C07UZJRHZPY) 频道留言，或发邮件至 [heroes@cncf.io](mailto:heroes@cncf.io)。

**知道现有技术但不想参赛？**

如果你愿意告知我们现有技术但不想参赛，请发邮件至 [heroes@cncf.io](mailto:heroes@cncf.io)。

**关于 Cloud Native Heroes Challenge 的共同主办方**

CNCF 与 [Unified Patents](https://www.unifiedpatents.com/) 共同主办本项目。Unified Patents 自 2019 年起就是 Linux 基金会在专利蟑螂威慑方面的合作伙伴，也是***唯一***一家采用进攻性、社区驱动策略来威慑专利蟑螂的组织。

**其他相关文章**

[从首届 Cloud Native Heroes Challenge 的获奖者那里学习](https://www.cncf.io/blog/2025/01/22/meet-the-winners-of-our-first-cloud-native-heroes-challenge/)

[宣布 Cloud Native Heroes Challenge](https://www.cncf.io/blog/2024/11/12/announcing-the-cloud-native-heroes-challenge/)

[CNCF 与 Unified Patents 合作，以社区驱动的方式保护开源免受专利蟑螂侵扰](https://www.cncf.io/blog/2024/09/16/cncf-and-the-linux-foundation-partner-with-unified-patents-on-a-community-driven-approach-to-safeguard-open-source-innovation-from-patent-trolls/)

> 💡 **译注**：为什么开源社区要花力气去找二十年前的旧文档？因为专利无效的举证责任在「证明它当时不新」，而不在「证明它现在没用」。这两件专利的优先日都在 2005 年，而权利要求 1 描述的其实是编译器前端和数据库里极其常见的操作——把树结构序列化成符号串、再对符号串做算术。这类「把某个早已存在的通用技术搬到新场景上」的专利，一旦被主张，防守方往往要付出远超诉讼标的的律师费去逐条比对。提前把现有技术沉淀到公开可检索的渠道（`patroll.unifiedpatents.com` 的赛事页面就是为此设计），等于给整个生态建了一份可复用的防御档案。这也是为什么证据类型允许是「任何公开文档」——在专利法里，一份 2003 年的产品手册和一篇论文的证明力是同等的。另需说明：上文两段权利要求原文为英文法律文本，此处译文仅供理解，提交现有技术时请比对赛事页面上的英文原文；原文本身对优先日的两处表述（2005 年与 2017 年）也互相矛盾，需以赛事页面为准。

## 总结

- **目标明确**：两场竞赛分别对准 US-7681177-B2 与 US-11100070-B2 的权利要求 1，证据必须覆盖该权利要求中的**全部**要素，只命中一部分不算无效。
- **两场独立**：可任选其一或全参加，两场都参加就是两次获奖机会，奖项也是分开的。
- **证据门槛低、范围宽**：开源文档、release notes、会议演讲记录、产品手册、标准文档、更早的专利都算，只要是在优先日之前公开存在的英文材料。
- **有排除项**：赛事说明里「known references」已列出的材料不能重复提交，提交前要先核对。
- **日期口径自相矛盾，需回页面核对**：正文写两件专利优先日为 2005 年 2 月与 4 月，征集段落却写「2017 年 9 月 26 日之前」。这两个说法在原文里就对不上，提交前必须到 Unified Patents 赛事页面确认目标专利的实际优先日。
- **不想参赛也能帮忙**：把线索直接发到 `heroes@cncf.io` 同样会被采纳。
