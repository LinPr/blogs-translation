# 2024 年云原生开发安全现状

> 原文标题：The state of security in cloud native development 2024
> 原文链接：https://www.cncf.io/blog/2024/09/26/the-state-of-security-in-cloud-native-development-2024/
> 发布日期：2024-09-26

---

## 核心要点

- The Linux Foundation 调研 200 家组织：84% 认为自己的云原生应用比两年前更安全，76% 表示其应用开发「大部分」或「几乎全部」已是云原生。
- 自评「明显更安全」的组织和自评「基本没变」的组织，差距不在态度而在动作：自动化安全测试 82% vs. 42%，漏洞扫描与修复 75% vs. 34%，合规检查 66% vs. 27%。
- 最大挑战是「跟上新兴威胁」（49%），其次是软件与基础设施复杂度（37%），时间约束与安全部署/运维各 35%。
- 泄露发生最多的位置是云基础设施与服务（40%），其后是配置与密钥管理（25%）、应用运行时环境（23%）。
- IBM《2024 数据泄露成本报告》给出的平均泄露成本为 488 万美元，这是「为什么必须左移」的量化前提。
- KubeCon + CloudNativeCon North America 2024 有 25 场专门讲安全的议程。

## 导读

这篇文章把一份 200 家组织的问卷结果摊开来看：云原生到底让安全变好了还是变糟了？答案是有条件的「变好了」——但这个「更好」并非来自云原生本身，而是来自那些把 SAST、SCA、WAS、密钥管理、自动化测试都真正跑起来的团队。文章最有价值的部分是那张对照表：自评「明显更安全」的一组在八项安全实践上全线领先，且领先幅度在合规检查和漏洞修复上接近 2.5 倍。读完你能拿到判断自己组织水位的一把尺子，以及一份「还没做就该补」的清单。

---

今年早些时候，The Linux Foundation 调研了 200 家组织，了解他们如何应对云原生应用开发中的安全问题。

在安全事件频率和影响都在上升的当下——根据 *IBM 的《2024 数据泄露成本报告》*，一次泄露的平均成本已达 488 万美元——看看云原生从业者自认为在多大程度上掌控了这件常常像西西弗斯推石头一样的安全工作，是很有启示意性的。毕竟，安全焦虑已经普遍到有人专门整理出了[「2024 年让你失眠的 35 条安全统计」](https://www.techtarget.com/whatis/34-Cybersecurity-Statistics-to-Lose-Sleep-Over-in-2020)这样的清单。连美国政府都在 *《2024 年美国网络安全态势报告》* 中发出了直白的警告：「现在已经很清楚，被动的事后姿态无法跟上快速演进的网络威胁和动态变化的技术格局。」

在 11 月于犹他州盐湖城举办的 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) 上，安全同样是核心议题，共有 25 场会议专门讨论这个主题（后文还会展开）。

### **从云原生谈起**

先说个积极的开头：84% 的组织表示自己的云原生应用比两年前更安全，76% 表示其应用开发有「很大一部分」或「几乎全部」是云原生。那些承认自己「几乎全部」采用云原生技术的公司，也最有可能（54%）报告其应用*明显更安全*。

为什么这些组织觉得自己安全得多？显然是因为他们做了更多测试。这些「明显更安全」的组织运行静态应用安全测试（SAST）的比例远高于其他组——69% 对 55%（后者是自评安全态势两年基本没变的公司）。「明显更安全」组做软件成分分析的可能性也比「没变」组高出 22 个百分点（67% 对 45%），运行 Web 应用扫描（WAS）的可能性高出 25 个百分点（63% 对 38%）。

这些「明显更安全」的组织还在做每家企业都应该做的事：他们勾选了安全评估「必做项」里的所有复选框。

- 80% 做代码审查，对照组 59%
- 69% 做配置管理，对照组 52%
- 81% 管控 CI 与部署安全，对照组 48%
- 65% 做密钥管理，对照组 45%
- 63% 更新依赖，对照组 45%
- 82% 做自动化安全测试，对照组 42%
- 75% 做漏洞扫描与修复处理，对照组 34%
- 66% 做合规检查，对照组 27%

下图把其中六项实践按两组并排对比，差距一目了然：

{{< figure src="/images/posts/cncf/944-the-state-of-security-in-cloud-native-development-2024/01-practice-gap.svg"
    caption="自评「明显更安全」与「两年基本没变」两组在六项高频安全实践上的采用率对比，差距最大的是合规检查与漏洞扫描修复。" >}}

### **挑战是什么？**

近一半（49%）以云原生为重的组织表示，他们最大的安全挑战是跟上新兴威胁，这个数据与更大的趋势一致。其他问题包括软件与基础设施的复杂度（37%）、时间约束以及安全部署与安全运维（后两项各 35%）。

企业在哪些环节遭遇过泄露？多数受访者（40%）认为是云基础设施与服务，其次是配置与密钥管理（25%）、应用运行时环境（23%），以及数据存储/管理与用户访问/身份管理（各 22%）。

> 💡 **译注**：这份调研的回答是自评（self-reported），不是外部审计。它的价值在于横向对比——同一批问卷下，「更安全」与「没变」两组在具体动作上的分布差异，比绝对百分比更能说明问题。把 84% 直接当成「市面上八成企业已经安全」来读，会高估整个行业的实际水位。

完整报告[在此阅读](https://www.linuxfoundation.org/hubfs/Research%20Reports/lfr_cloudnative_security24_101424a.pdf?hsLang=en)。

### **是时候给你的组织调一调安全实践了？**

如果这些数据让你开始思考，KubeCon + CloudNativeCon North America 2024 有 25 场专门聚焦安全的深度会议，你可以先把建议全部吸收一遍，再在会场走廊的交流中收获更多好点子。下面是一小部分你可以期待的内容：

[在 GitOps 中防止权限提升](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)

[如何统一 OpenID Connect](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)

[让服务网格更安全](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)

[如何借助 WASM 保护云原生应用](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)

[「为什么完美的合规是真实安全的敌人」](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)

别等——[今天就注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon North America 2024。

## 总结

- **「云原生更安全」是有条件的结论**：84% 的人这么认为，但同一批数据里，另一个组的自评是「两年没变」。差异来自实践密度，不是来自是否上云。
- **八项实践里最值得先补的是自动化与合规**：自动化安全测试（82% vs. 42%）和合规检查（66% vs. 27%）的差距最大，也是最能靠流水线一次性固化的两项。
- **威胁情报跟不上是最大痛点（49%）**，这个问题无法靠加一个扫描器解决，只能靠缩短从「新 CVE 出现」到「全量资产重新评估」的时间。
- **泄露热点在云基础设施与配置密钥，而不在应用代码**：40% 与 25% 的占比说明，扫描容器镜像远远不够，IAM、网络策略与密钥管理才是主战场。
- 一句话：这份调研的用处不是给自己打分，而是拿它当 checklist，逐条问「这一项我们跑起来了吗」。
