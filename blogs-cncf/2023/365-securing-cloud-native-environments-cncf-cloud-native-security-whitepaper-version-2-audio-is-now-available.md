# 保护云原生环境：CNCF 云原生安全白皮书第 2 版有声书现已发布

> 原文标题：Securing cloud native environments: CNCF Cloud Native Security Whitepaper version 2 audio is now available
> 原文链接：https://www.cncf.io/blog/2023/04/10/securing-cloud-native-environments-cncf-cloud-native-security-whitepaper-version-2-audio-is-now-available/
> 发布日期：2023-04-10
> 原文作者：Ragashree M C

---

## 核心要点

- CNCF 安全技术咨询小组（Security TAG）为其旗舰文档《Cloud Native Security Whitepaper》**第 2 版**发布了有声书，内容以 v2 正文为准。
- 有声书相对 v1 的增量集中在四处：**Secure Defaults – Cloud Native 8**、**SSDF v1.1 实践映射**、面向容器的 **ATT&CK 威胁矩阵**、以及**如何提交反馈**的说明。
- 这四项的共同点是把「原则」落到「可对照执行的清单」：默认安全给基线，SSDF 给研发流程，ATT&CK 给威胁建模，反馈机制给文档自身的迭代闭环。
- 音频托管在 SoundCloud 上，通勤、家务、健身、在家休息时都能听。
- 想参与安全 TAG，可从 `tag-security` 仓库的 charter 入手，并在 CNCF Slack 的 `#tag-security` 频道报到。

## 导读

这是一则发布通告，但增量信息不含糊：白皮书 v2 从纸面走到了音频，同时明确列出了 v2 相比 v1 新增的四块内容。对没时间通读白皮书的人来说，有声书解决的是「入口成本」；对已在做安全架构的人来说，值得关注的是那四项增量——它们分别回答「默认该配成什么样」「研发流程怎么对齐 SSDF」「威胁建模用什么框架」「发现文档有问题怎么反馈」。本文篇幅很短，读它的正确方式是把它当成一页索引，然后直接去听或去读原文。

---

CNCF 安全技术咨询小组（Security TAG）很高兴宣布，我们的旗舰文档《Cloud Native Security Whitepaper》**第 2 版**有声书正式发布。

随着越来越多的企业把业务迁移到云上，对强安全措施的需求从未如此迫切，及时了解最新的安全实践也成了必需。这份白皮书就如何保护组织的云基础设施给出了全面且可操作的建议。本次有声书的内容包含白皮书 v2 的各项进展，包括但不限于以下四项：

- **Secure Defaults – Cloud Native 8**：一份高层次[指南](https://github.com/cncf/tag-security/blob/main/security-whitepaper/secure-defaults-cloud-native-8.md)，讲述如何实现「默认即安全」的云原生应用。
- **SSDF v1.1 映射**：把 [NIST SSDF](https://csrc.nist.gov/publications/detail/sp/800-218/final) 的实践与任务，映射到云原生安全的应用生命周期上。
- **面向容器的 ATT&CK 威胁矩阵**：概述[威胁矩阵](https://attack.mitre.org/matrices/enterprise/containers/)如何提供一套结构，用来应用本文所述的各项建议。
- **如何提交反馈的指引**：反馈说明现已并入白皮书正文，并附有第一版发布后反馈如何收集与处理的简要总结。

有了有声书，获取这些有价值的信息变得更简单。无论是在日常通勤、做家务、在健身房锻炼，还是在家放松，你都可以听专家用清晰简洁的语言讲解云安全的复杂之处。

我们邀请你今天就听一听有声版，开始探索云安全的世界！如果你有兴趣参与 Security TAG，请查看 [tag-security/charter.md at main · cncf/tag-security (github.com)](https://github.com/cncf/tag-security/blob/main/governance/charter.md) 了解详情，并到 CNCF Slack 的 [#tag-security](https://cloud-native.slack.com/archives/CDJ7MLT8S) 频道来打个招呼。

音频托管在 [SoundCloud](https://soundcloud.com/user-769472014/sets/cncf-cloud-native-security-whitepaper-v2?si=4bb741bbc9c04d6bbeaa41773e0733c2&utm_source=clipboard&utm_medium=text&utm_campaign=social_sharing) 上。

> 💡 **译注**：为什么安全基线类文档要专门配一版有声书？因为白皮书这类 PDF 的实际读者分两类：一类是要按章节抄进内部规范的架构师，另一类是需要在会议上向他人解释「我们为什么这么做」的管理者。后者缺的不是文档，是「能在路上听完、并且能转述」的版本。同样值得注意的还有 v2 把「如何提交反馈」写进正文这件事——安全白皮书的价值取决于它跟得上威胁变化，而反馈机制正是让它保持更新的那条回路。

---

## 总结

- 这次发布的**形式**是有声书，**内容**是白皮书 v2；两者不要混为一谈，v2 的正文才是信息本体。
- 四项增量各有分工：Cloud Native 8 给默认配置基线，SSDF v1.1 给研发流程对齐，ATT&CK 容器矩阵给威胁建模框架，反馈指引给文档自身的迭代闭环。
- 「默认即安全」是四项里最可直接落地的一条——它把安全从「上线后加固」前移到「部署时就是安全的默认值」。
- 有声书降低的是获取门槛，不替代对照检查；真正要用白皮书做审计或合规论证，仍需回到正文与那份 PDF。
- 参与方式很轻：读 charter、进 `#tag-security` 频道，安全 TAG 的产出本身就是由社区贡献驱动的。
