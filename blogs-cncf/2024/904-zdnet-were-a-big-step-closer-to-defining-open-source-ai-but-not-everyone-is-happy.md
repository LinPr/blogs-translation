# ZDNet：定义「开源 AI」又近了一大步，但并非人人都满意

> 原文标题：ZDNet: “We’re a big step closer to defining open source AI – but not everyone is happy”
> 原文链接：https://www.cncf.io/blog/2024/08/23/zdnet-were-a-big-step-closer-to-defining-open-source-ai-but-not-everyone-is-happy/
> 发布日期：2024-08-23

---

## 核心要点

- Open Source Initiative（OSI）发布**开源 AI 定义草案 0.0.9**，首次把「模型与权重/参数」明确纳入 AI「系统」范畴：所有组件都必须达到开源标准，而不只是其中一部分。
- 训练数据从「必需」降级为「有益」：草案把数据分为**开放、公开、不可共享的非公开**三类，只要求披露与说明，不强制开放，以规避法律与隐私风险。
- 许可证评估清单被**从定义正文中拆出**，与 Model Openness Framework（MOF）对齐；MOF 把模型开放程度分为三级，级别越高开放组件越完整。
- 反对声音来自 AWS 首席开源技术策略师 Tom Callaway：现行草案无法保证用户「运行、复制、分发、研究、修改、改进」AI 系统的**无限制权利**。
- OSI 计划在 **2024 年 10 月的 All Things Open** 大会上给出稳定版本；参与共建方包括 Linux Foundation、Microsoft、Google、Amazon、Meta、Hugging Face、Apache 基金会、Wikimedia、Creative Commons 与 ITU 等。

## 导读

软件有 Open Source Definition（OSD）作为二十多年的判定标尺，AI 却一直缺一把。Meta 的 Llama 3.1 之类的模型被厂商称作「开源」，但权重、数据、训练代码大多不齐，OSI 因此起草了开源 AI 定义。草案 0.0.9 的三个关键动作是：把模型和权重纳入「系统」、把训练数据从必需项降级为可披露项、把许可证清单拆给 MOF 去做分级评估。这篇 ZDNet 报道梳理了草案的变化、Linux Foundation 对 MOF 三级的解释，以及 AWS 一方对「用户自由」的质疑。读完你会知道这场定义之争到底在争什么，以及 2024 年 10 月之前还会有哪些变数。

---

已故的约翰·F·肯尼迪有过一句名言，套用到这件事上正合适：我们选择去定义开源 AI，不是因为它容易，而是因为它困难；因为这个目标足以凝聚并检验我们最好的精力与技艺。

[Open Source Initiative](https://opensource.org/)（OSI）执行总监 Stefano Maffulli 对我说，把[人工智能](https://www.zdnet.com/article/what-is-ai-heres-everything-you-need-to-know-about-artificial-intelligence/)（AI）这类软件与数据塞进现有的开源许可证体系，本身就是错配。「所以，」Maffulli 说，「我们需要为开源 AI 制定一套新定义。」

Firefox 的母组织 [Mozilla Foundation](https://foundation.mozilla.org/en/) 也持相同看法。

一位 Mozilla 代表解释说，大型科技巨头「在自家 AI 模型上，未必真正遵循了开源的全部原则」。此外，一套新定义「将帮助正在制定规则与法规的立法者，保护消费者免受 AI 风险之害」。

OSI 一直在勤勉地构建一份完整的开源 AI 定义，思路对标软件领域的 [Open-Source Definition](https://opensource.org/osd)（开源定义）。这项工作的紧迫性来自一个现实：越来越多公司宣称自己的 AI 模型是开源的，实际上根本算不上开放——[Meta 的 Llama 3.1](https://www.zdnet.com/article/meta-inches-toward-open-source-ai-with-new-llama-3-1/) 就是常被点名的例子。人们需要一个明确的判据，来判断[一个开源 AI 系统到底由什么构成](https://www.zdnet.com/article/why-open-source-is-the-cradle-of-artificial-intelligence/)。

[最新的 OSI 开源 AI 定义草案 0.0.9](https://opensource.org/open-source-ai-definition-draft-v-0-0-9) 有几处重要变化：

- **定义更清晰**：草案现在明确把模型与权重/参数认定为 AI「系统」的一部分，并强调**所有**组件都必须满足开源标准。这样一来，被要求符合开源原则的是整个 AI 系统，而不是其中某几块。
- **训练数据的定位**：训练数据是「有益的」，但不是修改 AI 系统的必需条件。这个取舍反映了共享数据的现实复杂性，包括法律与隐私顾虑。草案把训练数据分为开放数据、公开数据、不可共享的非公开数据三类，每类各有具体指引，用于提升透明度、帮助理解 AI 系统的偏见来源。
- **清单分离**：许可证评估清单已从定义主文档中拆出，与 [Model Openness Framework](https://arxiv.org/abs/2403.13784)（MOF，模型开放框架）对齐。拆开之后，定义文档可以专注讨论「什么算开源 AI」，而把细颗粒度的评估留给清单。

> 💡 **译注**：之所以要把「清单」从「定义」里拆出来，是因为两者的读者和更新节奏完全不同。定义是给立法者、社区和厂商看的价值判断，应当稳定、少改；许可证清单是给工程与法务做逐项核对的检查表，模型格式、数据条款一变就得跟着改。混在一个文档里，任何一处细微调整都会被误读成「定义变了」。

正如 [Linux Foundation](https://www.linuxfoundation.org/) 执行总监 Jim Zemlin 在 [KubeCon 与 Open Source Summit China](https://events.linuxfoundation.org/kubecon-cloudnativecon-open-source-summit-ai-dev-china/) 上详述的那样，MOF「是一种[帮助判断某个模型是否开放的方法](https://www.zdnet.com/article/how-open-source-is-steering-ai-down-the-high-road/)。它让人们可以给模型打分评级。」

Zemlin 补充说，MOF 内部设有三个开放等级。「最高的一级是开放科学式的定义：数据、用到的每一个组件、以及全部指令，都必须能让别人以完全相同的方式重建你自己的模型。二级是它的子集——并非所有东西都真的开放，但大部分是。到了三级，你会遇到数据可能拿不到、但描述数据集的元数据可以拿到的情况。这样你也能大致理解模型——尽管模型是开放的，数据并不全都可得。」

这三个等级——同样的思路也出现在训练数据分类里——会让一些开源纯粹主义者难以接受。随着「哪些 AI 与机器学习（ML）系统真正开放、哪些不是」的争论持续，围绕模型与训练数据的争吵还会不断出现。

开源 AI 定义的制定是与全球多方利益相关者协作完成的。参与者包括 Code for America、Wikimedia Foundation、Creative Commons、Linux Foundation、Microsoft、Google、Amazon、Meta、Hugging Face、Apache Software Foundation 以及联合国国际电信联盟（ITU）等众多机构。

OSI 举办了大量 town hall 与工作坊来收集意见，以确保定义具有包容性、能代表不同视角。这一过程目前仍在进行。

定义还将通过全球路演、以及从不同社区收集反馈与联署，继续打磨与完善。

OSI 的 Maffulli 清楚，并非所有人都会对这份草案满意。事实上，在这一版草案面世之前，AWS 首席开源技术策略师 Tom Callaway 就已在 [LinkedIn 上发文](https://www.linkedin.com/posts/spotfoss_at-some-point-between-now-and-all-things-activity-7230231722225758209-xFiC/)表示：「我坚信（开源界的许多许多人也坚信），当前的开源 AI 定义并不能准确保证 AI 系统保留用户运行、复制、分发、研究、修改和改进它们的无限制权利。」

如今草案已经公开，我相信其他人也会陆续发声。OSI 希望在 2024 年 10 月的 [All Things Open 大会](https://allthingsopen.org/)上给出定义的稳定版本。如果一切顺利，最终成果将是一份大多数人——即便不是所有人——都能认同的定义，它推动开源 AI 系统在透明度、协作与创新上前行。

---

## 总结

- **争的是一把尺子，不是一款产品**：OSI 要把软件领域二十余年的 OSD 逻辑迁移到 AI，而 AI 多出了权重、训练数据、训练代码三类客体，判定粒度必须先定义清楚。
- **草案 0.0.9 的三处实质让步**：把模型与权重纳入系统范围（更严），把训练数据降为可披露而非必需（更松），把许可证清单拆给 MOF 分级（更可操作）——一严一松一拆分，是妥协的产物。
- **MOF 三级是理解争议的钥匙**：一级要求完全可复现（数据、组件、指令齐备），二级是「大部分开放」，三级则允许数据不可得、只披露数据集元数据。越往下越接近产业现实，也越容易被纯粹主义者指为「伪开源」。
- **最尖锐的反对集中在「用户自由」**：Callaway 的质疑不是关于透明度，而是关于运行、复制、分发、研究、修改、改进这五项自由是否被法律条款真正保证——这也是软件 OSD 的原教旨条款在 AI 上的直接投影。
- **时间点值得关注**：稳定版计划在 2024 年 10 月的 All Things Open 公布，在此之前草案仍会因路演反馈而变动，现在据此做合规判断为时过早。
- **适用边界**：本文是一篇转述性报道，观点来自 OSI、Mozilla、Linux Foundation 与 AWS 各方，不代表 CNCF 立场；引用具体条款时应回到 OSI 草案原文核对。
