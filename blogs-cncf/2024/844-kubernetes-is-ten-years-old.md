# Kubernetes 十岁了！

> 原文标题：Kubernetes is ten years old!
> 原文链接：https://www.cncf.io/blog/2024/06/07/kubernetes-is-ten-years-old/
> 发布日期：2024-06-07

---

## 核心要点

- 2014 年 6 月 6 日 Joe Beda 提交了 Kubernetes 的第一个 commit，十年后它已成为云原生的事实标准。
- 2016 年 3 月 10 日 Kubernetes 加入 CNCF，成为第一个托管项目；Prometheus 在几个月后成为第二个。
- 2018 年 Kubernetes 成为 CNCF 第一个毕业项目，Helm 同年入场。
- 到 2022 年，CNCF 调研中 96% 的组织表示正在使用或评估 Kubernetes。
- 十年累计：74,680+ 贡献者、314,188+ 次代码提交、263,906+ 个 PR、340 万+ 次贡献、7,812+ 家参与公司。
- 十周年庆祝活动（Meetup、线上活动）一直持续到 2024 年 6 月底。

## 导读

这是一篇纪念性短文，为 Kubernetes 十周年而写。文章没有技术细节，而是用一条时间线回顾：第一个 commit、加入 CNCF、第一个毕业项目、Helm 入场、96% 的组织采用率，最后落到一组社区协作的数字，以及 CNCF 为十周年准备的一系列线下活动。文中穿插了 Joe Beda、Tim Hockin 等早期参与者的原话，能帮读者感受「当年没人预料到它会长成这样」这件事。读完你会拿到一条十年脉络和一份可直接引用的社区规模数据。

---

2014 年 6 月 6 日，Joe Beda 向 Kubernetes 提交了[第一个 commit](https://github.com/kubernetes/kubernetes/commit/2c4b3a562ce34cddc3f8218a2c4d11c7310e6d56)，一个运动就此诞生。过去十年，Kubernetes 改变了世界。

> 💡 **译注**：Kubernetes 的「生日」定在 6 月 6 日，取的是仓库首次提交的时间，而不是 1.0 发布的时间——v1.0 直到 2015 年 7 月才发布。用首个 commit 作纪念日，强调的是「开源协作的起点」而非「产品可用的起点」，这也解释了为什么本文通篇讲的是社区与生态，而不是功能演进。

> “我不认为我们中任何人预料到 Kubernetes 会变成今天这样。”
>
> Joe Beda

> “有一个顿悟时刻：他们看到自己的工作负载跑起来了，并且和它产生了连接。这大概只花了一两分钟。而我们来自一个需要几小时甚至几天才能做到这件事的世界。”
>
> Lachlan Evenson（Microsoft 首席项目经理）

> “Kubernetes 周围有一场运动。而且不只是技术，还有它周围的社区。”
>
> Bassam Tabbara（Upbound CEO / 创始人）

> “我没见过在任何其他领域能复制出这样的事情。”
>
> Michelle Dhanani（Fermyon Technologies 创始成员）

> “今天的 Kubernetes 实际上已经无处不在。”
>
> Tim Hockin（Google Cloud 杰出软件工程师）

Kubernetes 十岁生日快乐！欢迎[观看完整视频](https://youtu.be/nAT9U1vJ8x0)，和我们一起庆祝！

## **我们是怎么走到这里的**

2016 年 3 月 10 日，[Kubernetes 加入 CNCF](https://www.cncf.io/announcements/2016/03/10/cloud-native-computing-foundation-accepts-kubernetes-as-first-hosted-project-technical-oversight-committee-elected/)。Prometheus [仅几个月后](https://www.cncf.io/announcements/2016/05/09/cloud-native-computing-foundation-accepts-prometheus-as-second-hosted-project/)也加入了。

Kubernetes 作为 CNCF 的一部分[庆祝了自己的第一个生日](https://www.cncf.io/blog/2016/07/21/happy-1st-birthday-kubernetes/)。

第二年，Kubernetes [庆祝了第二个生日](https://www.cncf.io/blog/2017/07/27/happy-second-birthday-kubernetes-retrospective/)，Joe Beda 也[讲解了它的内部机制](https://www.cncf.io/blog/2017/11/07/joe-beda-explains-inner-workings-kubernetes/)。

到了 2018 年，可以放心地说 Kubernetes 已经进入主流——好吧，[至少是《权力的游戏》粉丝眼中的主流](https://www.cncf.io/blog/2018/02/22/winter-not-delayed-hbo-uses-kubernetes-bring-us-game-of-thrones/)！同年晚些时候，Kubernetes 成为[第一个从 CNCF 毕业的项目](https://www.forbes.com/sites/janakirammsv/2018/03/07/kubernetes-becomes-the-first-project-to-graduate-from-the-cloud-native-computing-foundation/?sh=54df75854b8f)，Prometheus 紧随其后。而[包管理器 Helm](https://www.cncf.io/blog/2018/08/07/helm-the-package-manager-for-kubernetes/) 也在这一年登场。

接下来几年，Kubernetes 的采用持续加速。到 2020 年，对 [Kubernetes 101 入门教程](https://www.cncf.io/blog/2020/12/14/kubernetes-101-an-introduction/)的需求非常旺盛。到 2022 年，96% 的受访组织表示正在[使用或评估 Kubernetes](https://www.cncf.io/announcements/2022/02/10/cncf-sees-record-kubernetes-and-container-adoption-in-2021-cloud-native-survey/)。

而到 2023 年，可以放心地说，无论话题是安全、平台工程、可观测性还是存储，Kubernetes 都必然出现在每一场讨论中。

## **用数字说话**

自加入 CNCF 以来，Kubernetes 体验到了云原生协作的力量：

- 74,680+ 名贡献者
- 314,188+ 次代码提交
- 263,906+ 个 pull request
- 340 万+ 次贡献
- 7,812+ 家参与公司

今天，Kubernetes 是拥有全球社区的最大开源项目之一。但同样，别只听我们说。[去看视频](https://youtu.be/nAT9U1vJ8x0)，或者在你附近[找一场线下活动](https://www.cncf.io/kubertenes/)——它们会一直办到六月底。

## 总结

- **十年主线只有几步**：2014 年首个 commit → 2016 年加入 CNCF 成为第一个托管项目 → 2018 年成为第一个毕业项目 → 2022 年 96% 组织采用。Kubernetes 不是靠单点技术突破赢的，而是靠一步步把周边（Prometheus、Helm）也拉进生态。
- **数字值得记住的是量级**：7.4 万贡献者、31 万次提交、7,800 多家公司。这类项目已经不可能由单一厂商维护，治理结构比功能列表更关键。
- **「无处不在」的代价是默认可见性**：2023 年后 Kubernetes 出现在安全、平台工程、可观测性、存储的每一场讨论里，意味着它不再是需要单独论证的技术选型，而是讨论其他话题的默认底座。
- 这是一篇纪念文，没有技术论证；引用它时适合取时间节点与社区规模数据，不适合取技术结论。
