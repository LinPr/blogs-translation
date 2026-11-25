# 从 Kubernetes 安全到云原生应用安全

> 原文标题：From Kubernetes security to cloud native application security
> 原文链接：https://www.cncf.io/blog/2023/01/27/from-kubernetes-security-to-cloud-native-application-security/
> 发布日期：2023-01-27

---

## 核心要点

- 70% 的安全专业人员与工程团队难以真正实现「左移」——工具堆得越多，反而越阻碍在开发阶段解决安全问题。
- 55% 的组织每周或更频繁地发布代码，18% 每天多次发布；这个节奏让以静态环境为前提的传统安全工具失效。
- 美国数据泄露的平均成本已达 905 万美元；Log4j 零日漏洞影响数亿应用与设备；数据隐私罚款累计达 8.88 亿美元。
- 2021 年软件供应链攻击增长超过 300%，开源与第三方代码中每年发现 2 万以上 CVE，95% 以上的组织在关键 IT 负载中使用开源软件。
- 把安全塞进耗时的「闸门」检查点是一种反模式；正确做法是让它嵌入既有 CI/CD 工作流，在开发与测试期观测运行中的应用。
- 有效的开发者安全工具必须提供可关联、可排序、可行动的洞察（用法信息、堆栈、依赖、镜像、Web 接口），否则只会制造告警疲劳。

## 导读

大多数组织在云原生安全上的第一反应是「再加一个扫描工具」，结果是一组彼此重叠、松耦合的工具链，横跨开发与生产，谁都不负责把问题真正修掉。这篇文章梳理了这种反模式的成因：发布节奏快到传统静态安全工具跟不上，而开发者又缺少在编码阶段就能用的上下文。作者给出的方向不是新工具，而是把安全观测嵌进已有的 CI/CD 流程，并让每一条告警都自带可执行的上下文。

---

因为许多组织最初关注的是「用哪种机制来扫描和分析应用代码与基础设施以获得[安全洞察](https://www.deepfactor.io/learn-how-to-evaluate-developer-security-platforms/)」，结果往往是一种[反模式](https://www.mckinsey.com/capabilities/mckinsey-digital/our-insights/ten-antipatterns-that-are-derailing-technology-transformations)：一套横跨开发与生产、彼此重叠且集成松散的复杂工具，实际上反而阻碍了工程团队在开发期间解决安全问题。而由于传统安全工具是为静态环境构建的，面对云原生应用开发动态且快速演进的特点，它们的效果并不理想。

因此，我们与 DZone 以及作者 [Samir Bewhara](https://samirbehara.com/) 合作发布了一份新白皮书，他是 Amazon Web Services 的高级云基础设施架构师。[《Cloud-Native Application Security: Patterns and Anti-Patterns》](https://www.deepfactor.io/cloud-native-application-security-patterns-and-anti-patterns/)探讨了云原生应用安全的关键挑战；演示了如何把安全构建进 CI/CD 流水线；回顾了 [OWASP Cloud Native Application Security Top 10](https://owasp.org/www-project-cloud-native-application-security-top-10/) 的重要性；并介绍了云原生安全的核心模式与反模式。

尽管云原生架构让组织能够构建并运行可扩展、动态的应用，但它并非没有挑战。根据云安全联盟（CSA）的数据，[70% 的安全专业人员](https://cloudsecurityalliance.org/artifacts/secure-devops-and-misconfigurations-survey-report/)与工程团队难以实现「[左移](https://www.youtube.com/watch?v=dFiqpornXXE)」，许多人无法识别反模式的形成，也无法理解／体会它对开发、成本、治理、文化等方面的更广泛影响。

不过，在回顾白皮书里那些反模式之前，先深入理解影响云原生应用全开发周期安全实施的各种行业趋势、挑战与「行动号召」是很有价值的。

## 认清范式转变

正如我们在对 [CNCF 年度报告](https://www.cncf.io/wp-content/uploads/2020/12/CNCF_Survey_Report_2020.pdf)的[解读](https://www.deepfactor.io/cncf-annual-survey-2021-a-valuable-resource-for-anyone-interested-in-cloud-native-technologies/)中所讨论的，55% 的受访者每周或更频繁地发布代码，其中 18% 每天多次发布。微服务的持续采用与落地，越来越让组织——以及遗留的应用安全工具——难以在整个开发过程中跟踪软件[漏洞](https://www.deepfactor.io/webinar-you-cannot-spot-all-vulnerabilities-with-only-static-code-scans-featuring-sophos-cto/)。然而，正如我们在与 [Frank Kim](https://www.sans.org/profiles/frank-kim/) 的[网络研讨会](https://www.deepfactor.io/webinar-devsecops-automation-for-cloud-native-security/)上学到的（他是 SANS 课程「[Cloud Security and DevSecOps Automation](https://www.sans.org/cyber-security-courses/cloud-security-devsecops-automation/)」的作者）：「实施 [DevSecOps](https://www.deepfactor.io/from-devops-to-devsecops-in-4-simple-steps/) 实践并使安全工具自动化的工程团队，会更早发现安全风险，节省开发者时间，加速发布周期，并交付更安全、更合规的代码。」

此外，安全事故——例如数据泄露、零日漏洞和隐私侵犯——的商业影响只会继续增长，这使得组织绝对有必要确保安全成为数字化转型与云原生应用开发的关键组成部分。无论你是 Solar Winds、Zoom，还是其他受数据泄露影响的众多公司之一，赌注都很高，后果从客户流失到破产不等。[美国企业数据泄露的平均成本为 905 万美元](https://www.ibm.com/reports/data-breach)，[Log4j 零日漏洞](https://www.deepfactor.io/log4j-vulnerability-the-latest-information-your-software-developers-need-to-know-about-log4shell/)影响着数亿应用与设备，而[数据隐私法规已带来 8.88 亿美元（USD）的罚款](https://www.deepfactor.io/log4j-vulnerability-the-latest-information-your-software-developers-need-to-know-about-log4shell/)。组织（字面意义上）再也负担不起忽视云原生开发所带来的动态变化。

## 让开发者具备安全意识

开发者知道怎么构建应用……但他们需要正确的工具、洞察、流程和[*文化*](https://www.deepfactor.io/forrester-report-developer-security-champions/)才能安全地构建。不幸的是，让工程团队承担安全开发的额外责任，是实施 DevSecOps 中最具挑战性也最关键的部分之一。根据 [SANS 2022 DevSecOps 调研：打造显著改善组织安全态势的文化](https://www.deepfactor.io/sans-2022-devsecops-survey/)，「管理层认同」是 DevSecOps 安全项目成功的头号因素。组织需要一套结构化的云采用方法，包括让领导者参与、[动员安全冠军](https://www.deepfactor.io/forrester-report-developer-security-champions/)，以及确保「安全」成为「完成定义」中不可分割的一部分。

此外，通过确保工程、安全和运维之间的对齐，开发者会被鼓励去「[提升技能](https://www.devopsinstitute.com/how-to-build-a-devsecops-program/)」，专注学习并实践那些有助于提升 Web 应用安全性的技术；更重要的是，让团队能更早地把安全移入设计与编码阶段。例如，[OWASP Cloud-Native Application Security Top 10](https://owasp.org/www-project-cloud-native-application-security-top-10/) 提供了关于云原生应用最突出安全风险、所涉挑战以及如何克服它们的信息。OWASP Top 10 鼓励这样的准则：把安全集成进 CI/CD 流水线、参数化查询、校验所有输入、实现错误处理、改进日志策略、利用安全框架的收益、保护静态数据并加密、减少敏感数据暴露、实现安全的访问控制，等等。

**全面、有优先级且可行动的洞察**

出于很多原因——最显著的是速度与灵活性——软件开发早已超越了单个开发者从零写代码的贡献。虽然用现有库组装应用、再用自定义代码把它们连起来已是常态，但这并非没有风险。例如，你知道吗：

- 全球 95% 以上的 IT 组织在关键任务 IT 负载中使用开源软件（OSS）。
- 2021 年软件供应链攻击增长超过 300%。
- 开源与第三方代码中每年发现 2 万个以上的通用漏洞与暴露（CVE）。

正如[开发者安全平台评估的五大标准](https://www.deepfactor.io/top-5-evaluation-criteria-for-developer-security-platforms/)中所讨论的，开源软件使用的增加——结合成熟 DevOps 流水线带来的敏捷与灵活——持续凸显出开发已经跑在安全前面的那些环节。因此，工程团队应当评估那些能观测运行中应用、为开发者提供带上下文且应用感知信息的工具。这可以包括使用信息、堆栈跟踪，以及横跨应用代码、依赖、容器镜像和 Web 接口的全面洞察。跨应用组件识别并关联漏洞与不安全代码，能帮助工程团队避免告警疲劳，让开发者发现、排序并修复最关键的安全风险。

**自动化安全测试**

当大多数工程团队想到采用 DevSecOps 时，跨开发与运维无缝集成并自动化安全是必备特性。然而，许多传统应用安全工具依赖耗时的「闸门」或检查点来交付反馈，给开发者带来额外开销与摩擦。（顺便说一句，这是反模式的一个绝佳例子！）脱离这种模式，对习惯了强迫开发者服从自己流程与工具的安全团队而言，实际上意味着一次重大转变。

然而，通过强调直接集成进既有 CI/CD 工作流与工具链的技术与支持系统，目标应当是「自动地」在开发与测试期间观测运行中应用的行为，从而提供安全洞察，而不要求工程团队浪费宝贵的开发时间在上下文中切换。事实上，回到前面那个挑战：让每个功能测试同时成为一次安全测试，有助于把 DevOps 的「[你构建它，你运行它](https://aws.amazon.com/blogs/enterprise-strategy/enterprise-devops-why-you-should-run-what-you-build/)」哲学延伸到发现与分诊安全漏洞上。

**知识就是武器**

我们在 Deepfactor 的使命，是帮助客户——例如 [Inspide](https://www.deepfactor.io/wp-content/uploads/2022/10/DeepFactor-Customer-Case-Study-Inspide.pdf)、[Cadent](https://www.deepfactor.io/wp-content/uploads/2022/05/DeepFactor-Customer-Story-Cadent.pdf) 等——在开发与测试早期自动化并加速发现和修复安全漏洞、供应链安全风险与合规问题的过程。然而，要释放安全云原生开发的全部潜力，重要的是认识前面提到的那些挑战、趋势与「行动号召」。这样做，组织才能准备好避开这份 DZone 白皮书中列出的常见反模式。更多信息，请继续在这里阅读：[Cloud-Native Application Security: Patterns and Anti-Patterns](https://www.deepfactor.io/cloud-native-application-security-patterns-and-anti-patterns/)。

> 💡 **译注**：为什么「闸门式」安全检查是反模式？因为在 CI/CD 里加一道阻塞式门禁，短期看是「强制」，长期看是「激励绕过」——开发者会为了合入代码去找例外、拆小 PR、甚至把失败的检查注释掉。更根本的问题在于反馈时机：闸门通常在流水线末端报错，此时修复成本最高，上下文（当时的意图、依赖版本、运行行为）也已经丢失。作者主张的替代方案不是「取消安全检查」，而是把它变成不阻塞的持续观测：在开发与测试环境里观察应用的运行时行为，把漏洞连同堆栈、调用链、实际是否被触达（reachability）一起回传，让开发者按真实风险排序处理。这也是 DevSecOps 与「安全团队加个扫描器」最本质的区别。

---

## 总结

- **问题不在工具数量，在工具结构**：横跨开发与生产的重叠工具链会分散责任，让「谁在开发期修掉这个问题」变得无人认领。
- **发布节奏是分水岭**：55% 每周发布、18% 每天多次发布，意味着以静态环境为前提的周期扫描已经跟不上代码变更的速度。
- **成本已经量化**：905 万美元的平均泄露成本、300%+ 的供应链攻击增长、每年 2 万+ CVE、8.88 亿美元隐私罚款——这些数字构成了「不能只靠流程约束」的论据。
- **文化先于工具**：SANS 数据指出「管理层认同」是头号成功因素；没有安全冠军与「完成定义」里的安全条款，工具再多也只是增加摩擦。
- **反馈要带上下文**：可关联的用法信息、堆栈与依赖关系，是把「一屏漏洞」变成「三个必须先修」的前提，否则只有告警疲劳。
- **一句话**：云原生安全的关键不是多一道闸门，而是少一次上下文切换。
