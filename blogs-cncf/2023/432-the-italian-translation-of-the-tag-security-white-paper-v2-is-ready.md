# TAG Security 白皮书 v2 意大利语译本发布

> 原文标题：The Italian translation of the TAG Security White Paper v2 is ready!
> 原文链接：https://www.cncf.io/blog/2023/06/19/the-italian-translation-of-the-tag-security-white-paper-v2-is-ready/
> 发布日期：2023-06-19
> 原文作者：Annalisa Gennaro（SparkFabrik）

---

## 核心要点

- CNCF TAG Security 白皮书第二版（v2）的意大利语译本于 2023 年 5 月完成，PDF 直接托管在 `cncf/tag-security` 仓库里对外发布。
- 翻译由 SparkFabrik 牵头完成：7 位译者、4 位来自 SIGHUP 与 ControlPlane 的审校，另有 TAG Security 的 Andrés Vega 全程支持。
- TAG-Security 产出的是「资源」而非「标准」——白皮书刻意保持 vendor-neutral / vendor-agnostic，同时面向云原生团队与技术决策者（含 CISO）两类读者。
- 做多语言译本的动机是降低门槛：让对英语没把握的人也能进入社区并完成 onboarding，因为 CNCF 的使命是让云原生「无处不在」。
- 术语一致性由 CNCF Glossary 项目兜底，它是 Business Value Subcommittee 下持续更新的活文档。

## 导读

这是一篇社区投稿，宣布 CNCF 安全技术咨询组（TAG-Security）安全白皮书 v2 的意大利语译本正式可用。文章用三段回答三个问题：TAG-Security 是什么、为什么需要一份专门讲安全的白皮书、为什么值得再做一份意大利语版本。它不谈具体技术方案，价值在于把「白皮书为什么要写得厂商中立」和「为什么翻译本身就是一种社区建设」这两件事讲清楚，并在末尾列出全部译者和审校名单——对想参与本地化的人来说，这就是一份可复制的项目模板。

---

## 什么是 TAG Security

CNCF 安全技术咨询组（Security Technical Advisory Group，TAG-Security）致力于推动协作，发现并产出各类资源，让云原生生态中的运维人员、管理员、开发者和终端用户能够获得安全接入、策略控制与安全保障。

按照它的愿景，未来运维人员、管理员和开发者都能自信地创建新的云原生应用。他们使用云技术时清楚理解其中的风险，并且有能力验证自己的安全策略决策确实体现在已部署的软件里。

TAG-Security 期望的是一个「默认安全」（secure by default）的工具生态：它能简化云原生运维人员、管理员和开发者的使用体验，涵盖系统安全、通用词汇、开源库与协议。

> 💡 **译注**：TAG 是 Technical Advisory Group（技术咨询组）的缩写，属于 CNCF 治理结构里的「建议渠道」而非「标准制定机构」——这也是为什么它的产出叫 white paper（白皮书）而不是 specification。理解这个定位很重要：白皮书里的建议没有强制约束力，但它由社区共识产生，是后续做安全评审、写内部规范时最常被引用的共同基线；厂商可以各自实现，但不能声称「不符合 CNCF 标准」。

## 为什么要有一份专门讲安全的白皮书？

要回答这个问题，得把视野放宽到更大的背景。技术产业已经转向那些被视为「云原生」的开发和部署模式。与此同时，技术、产品、标准和解决方案的生态在不断扩张，令决策者难以跟上复杂设计的演进。CISO 这个角色尤其如此——它的职责就是在这样一个动态变化的领域中阐明业务价值主张，而且这份责任还在持续演化。另一方面，云原生模式也推动了现代工作流在消费与采纳方式上的变化，而这些工作流本身就鼓励把安全实践集成进来。

这份白皮书的目标，是以尽可能 vendor-neutral（厂商中立）和 vendor-agnostic（不绑定特定厂商）的方式把这一切讲清楚，从而同时支持云原生团队与技术决策者。

## 为什么还要做一份意大利语译本？

因为文档是基础性的，而用不同语言提供文档，能够打破那些对英语不够自信的人面前的进入门槛。它也让更多第一次接触我们社区、以及社区想要传播的知识的人更容易完成上手（onboarding）：CNCF 的使命是让云原生无处不在。

TAG 在自己的工作中会引用 [Glossary](https://github.com/cncf/glossary)（术语表）——它是 Business Value Subcommittee（#marketing-business-value on the [CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf)）的一个项目，目前仍在开发中，定位为一份持续更新的活文档（living resource），*super partes* 且 vendor agnostic，归属于一个当前正在定义的 Cloud Native Learning Journey。

我们都希望这些努力能对各类正在接触云原生开发的组织有所助益。

[**点此下载意大利语版云原生安全白皮书！**](https://github.com/cncf/tag-security/blob/main/security-whitepaper/v2/CNCF_cloud-native-security-whitepaper-it-May2023-v2.pdf)

## 致谢

**译者：** Paolo Mainardi（[SparkFabrik](https://www.sparkfabrik.com/en/)，TAG Security）、Daniele Monti（[SparkFabrik](https://www.sparkfabrik.com/en/)）、Andrea Panisson（[SparkFabrik](https://www.sparkfabrik.com/en/)）、Giuseppe Arancio（[SparkFabrik](https://www.sparkfabrik.com/en/)）、Filippo Merante Caparrotta（[SparkFabrik](https://www.sparkfabrik.com/en/)）、Marcello Testi（[Cartografos](https://github.com/cncf/cartografos)）、Annalisa Gennaro（[SparkFabrik](https://www.sparkfabrik.com/en/)、[Glossary](https://glossary.cncf.io/)、[Cartografos](https://github.com/cncf/cartografos)、[KCD](https://community.cncf.io/events/details/cncf-kcd-italy-presents-kubernetes-community-days-italy-2023/)、[Ambassador](https://www.cncf.io/people/ambassadors/)）

**审校：**

Luca Bandini（[SIGHUP](https://sighup.io/)）、Matteo Bisi（[SIGHUP](https://sighup.io/)）、Edoardo Vacchieri（[SIGHUP](https://sighup.io/)）、Marco De Benedictis（[ControlPlane](https://control-plane.io/)）

**特别感谢** [Andrés Vega](https://www.linkedin.com/in/avegaarias/)（TAG Security）在这段旅程中给予的巨大帮助！

## 总结

- **这是一次本地化项目的完整样板，不是技术文章。** 7 位译者 + 4 位审校 + 1 位上游支持者的角色分工，说明一份几十页的安全白皮书靠一个人翻不完，必须按章节切分、双人复核、再回灌到上游仓库。
- **白皮书的价值来自「中立」。** 原文反复强调 vendor-neutral 与 vendor-agnostic，因为读者里有 CISO 这类要为选型背书的人——只要文档偏向某家产品，它在企业内部的参考价值就归零。
- **术语表是整个体系的地基。** 引用的 CNCF Glossary 是 Business Value Subcommittee 的活文档，翻译时对齐术语表既能减少各语言译本之间的漂移，也能反过来给术语表补充本地表达。
- **翻译是社区增长手段，不是文档附属品。** 文章把「多语言」直接和 onboarding、和 CNCF「让云原生无处不在」的使命挂钩——这是判断要不要投入本地化资源时的依据。
- **想复用的路径很清楚：** 拿上游仓库里的 PDF 与源文件 → 按章节领翻译 → 组织 3–4 名审校 → 把成品 PDF 提交回 `cncf/tag-security` 仓库，通过 PR 公开可查。
