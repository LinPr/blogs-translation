# CNCF Ambassador 回顾云原生计算基金会的十年

> 原文标题：CNCF Ambassador’s reflections on 10 years of the Cloud Native Computing Foundation
> 原文链接：https://www.cncf.io/blog/2025/11/06/cncf-ambassadors-reflections-on-10-years-of-the-cloud-native-computing-foundation/
> 发布日期：2025-11-06

---

## 核心要点

- 作者 Dotan Horovits 从 2015 年 8 月 CNCF 成立当月的博客写起，十年后回看：CNCF 已从「一个新的开放标准化倡议」成长为 **200 多个项目、30 多个毕业项目**的生态。
- 2016 年 5 月 Prometheus 加入 CNCF 是关键节点；它此后成为云原生监控的事实标准，并在近期发布 **3.0 大版本**。
- 生态扩张的领域已从 Kubernetes 与 DevOps 溢出到 FinOps、平台工程、混沌工程等，作者直言今天看 [CNCF Landscape](https://landscape.cncf.io/) 会有点「应接不暇」。
- Kubernetes 在 2024 年满十岁（CNCF 内部叫 **kuberTENes**）；CNCF 十周年则被叫作 **cTENcf**。
- 作者以 OpenTelemetry（CNCF 中**活跃度第二**的项目）为长期主线，并在 OTel 下发起专注 CI/CD 可观测性的新 SIG。
- 2023 年 CNCF 重整 Ambassador 计划，作者成为正式 Ambassador，并连任至 2026 年。

## 导读

这是一篇个人视角的十年回顾，不是技术文章，但它意外地好用：作者把自己十年间的博客当成时间戳，串出了 CNCF 从「标准化容器」的抽象愿景，到 Prometheus 加入、Kubernetes 赢得编排之战、再到 200 多个项目铺满 Landscape 的完整脉络。它能帮你理解一件事——云原生不是一个产品品类，而是一套项目之间互相补位、逐步把 Kubernetes 从「能跑」推到「能承载关键生产负载」的协作结果。如果你只想知道结论：技术会换代，社区不会。

---

> *「Cloud Native Computing Foundation（CNCF）是一个新近在 Linux Foundation 之下成立的开放标准化倡议，使命是为云原生应用与服务提供基于开源软件（OSS）的标准参考架构。」*

这是我[十年前那篇博客](https://horovits.wordpress.com/2015/08/13/cloud-native-computing-foundation-standardize-cloud-containers/)的开头，写于 2015 年 8 月（那时我还在 WordPress 上写博客）。

而后势头一路延续。八个月后，我很兴奋地分享[ Prometheus 加入了 CNCF](https://horovits.wordpress.com/2016/05/18/prometheus-joins-google-kubernetes-in-cloud-native-computing-foundation-cncf/)。此后 Prometheus 成了云原生监控的事实标准，并在最近随着期待已久的 [3.0 大版本](https://medium.com/@horovits/prometheus-3-0-unveiled-highlights-from-promcon-europe-2024-1c5edca32c87)发布抵达了一个重要里程碑。

更多项目陆续跟进，加入 CNCF 为 Kubernetes 补齐运行关键生产负载、并大规模管理这些负载所需的能力，覆盖可观测性、安全与网络等方面。这个生态把 Kubernetes 加固成了容器编排的事实标准——还记得十年前我们还有 Docker swarm、Mesos、Nomad 吗？事实上，就在去年我们刚庆祝了 [Kubernetes 十周年](https://medium.com/@horovits/kubernetes-turns-10-a-fireside-chat-with-kelsey-hightower-on-its-impact-and-future-475bbc7137a4)（在 CNCF 内部我们叫它 kuberTENes）。

自那以后，CNCF 成长到 200 多个处于不同成熟阶段的项目，其中 30 多个已毕业。领域也从 Kubernetes 及其紧邻的 DevOps 圈子，扩展到远为宽广的主题，从 FinOps 到平台工程、再到混沌工程。事实上，如今看[CNCF Landscape](https://landscape.cncf.io/) 多少会让人有点应接不暇。

我从 OpenTelemetry 创立之初就一路陪着它——它是 CNCF 中活跃度第二的项目。我第一次站上 KubeCon 的讲台，其实就是一个 [OpenTelemetry 演讲](https://www.youtube.com/watch?v=qE1ggEmvz2Y&list=PLPFMHjhoDntsPHFHTN1d4H-U3G8zRlJ-p&index=1)。我甚至还在 OpenTelemetry 下发起了[一个新的 SIG（special interest group），专注 CI/CD 可观测性](https://www.cncf.io/blog/2024/11/04/opentelemetry-is-expanding-into-ci-cd-observability/)。

> 💡 **译注**：CI/CD 可观测性之所以值得单开一个 SIG，是因为传统 OTel 的观测对象是「运行中的服务」，而流水线的失败发生在「构建与部署过程」里——它的 trace 边界不是 HTTP 请求，而是从 commit 到镜像落库的整条链路。若不做约定，每个 CI 厂商都会自造一套 span 语义，跨工具的流水线诊断就无从谈起。SIG 的价值就在于先把 Semantic Conventions 定下来。

从 CNCF 成立起，我为它宣传了多年——演讲、运营[本地 CNCF chapter、组织 Kubernetes Community Days](https://horovits.medium.com/celebrating-israels-first-kubernetes-community-days-a-look-at-the-history-of-our-cncf-community-37d80ad2197a)，以及更多。2023 年 CNCF 重整了 Cloud Native Ambassadors 计划，我很荣幸成为正式的 CNCF Ambassador。此后我又连任了若干任期，一直到 2026 年。与来自世界各地的云原生专家和爱好者同行，是荣幸也是乐趣。后来我换过工作，但 Ambassador 这个角色，以及我与云原生社区之间的连接，是我一直带着并珍视的东西。

回望这十年的旅程，最触动我的不只是 CNCF 旗下项目与技术在数量上的增长，还有驱动这一切的社区的力量。对我来说，CNCF 从来都不只是一堆工具的集合——它是一场运动，由协作、开放，以及对构建软件未来的共同热情塑造。能为这个故事出一份力，我感到幸运；我也很期待看到云原生创新在下一个十年如何展开。为 CNCF 的十周年干杯（在 CNCF 内部我们叫它 cTENcf）。🥂

---

## 总结

- **十年主线是「补位」**：Kubernetes 只解决编排，可观测性、安全、网络、FinOps 这些能力是靠一个个后来加入的项目补齐的，生态才因此能承载关键生产负载。
- **赢家不是一开始就注定的**：十年前同场竞争的还有 Docker swarm、Mesos、Nomad，最终让 Kubernetes 胜出的除了自身能力，还有围绕它形成的项目网络。
- **Prometheus 是标志性案例**：2016 年 5 月加入，此后成为监控事实标准，3.0 大版本落地意味着这套十年前的设计仍在演进。
- **社区角色是长期行为**：作者从写博客、演讲、运营本地 chapter，到 2023 年成为正式 Ambassador 并连任至 2026 年，这条路径没有捷径。
- **规模本身成了问题**：200 多个项目、30 多个毕业项目，Landscape 已经「让人应接不暇」——这是生态繁荣的副作用，也是后来者选型的真实成本。
- 一句话：技术会换代，把项目之间连接起来的那个社区不会。