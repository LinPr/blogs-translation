# KubeCon + CloudNativeCon North America 2024 同场活动深度解析：ArgoCon

> 原文标题：KubeCon + CloudNativeCon North America 2024 co-located event deep dive: ArgoCon
> 原文链接：https://www.cncf.io/blog/2024/10/31/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-argocon/
> 发布日期：2024-10-31

---

## 核心要点

- ArgoCon 于 **2024 年 11 月 12 日**在犹他州盐湖城举办，与 KubeCon + CloudNativeCon North America 2024 同场，一天、多 track。
- Argo Project 由 **4 个相关但彼此独立的工具**组成，覆盖面远超 GitOps，还包含平台工程、AI、CI/CD 等场景。
- ArgoCon 首届举办于 **2021 年**（线上），2022 年在加州 Mountain View 计算机历史博物馆线下单办，**2023 年起**成为 KubeCon 北美与欧洲的固定同场活动，每年两届。
- 本届独家内容是 **Argo Project 纪录片**的预告放映，完整版随后在 KubeCon 期间首映。
- 目标听众是基础设施管理、AI 工作流、DevOps 工程师与发布经理；想「把 Kubernetes 运维化」的人基本都能对号入座。
- 入场方式是在注册 KubeCon 时勾选 **all access pass**；活动结束后有一场 networking 环节。

## 导读

这是 CNCF 为 ArgoCon 写的活动预告，回答四个问题：这一天讲什么、谁来听最划算、今年有什么新东西、参会前要不要做功课。三位联合主席强调的核心信息是：Argo 不只是 GitOps 工具，四个子项目分别对应不同的交付与运维场景，所以议程刻意塞满了终端用户案例。文章还交代了 ArgoCon 从 2021 年纯线上、2022 年单场线下，到 2023 年起跟随 KubeCon 双洲巡回的演进路径。如果你只有一天时间在盐湖城挑同场活动，这篇能帮你判断 ArgoCon 是否值得占用那一格日程。

---

*联合主席：Christian Hernandez、Dan Garfield、Tim Collins*

*2024 年 11 月 12 日*

*犹他州盐湖城*

Argo Project 由 4 个相关但彼此独立的工具集组成。所以它不只是关于 GitOps，而是覆盖平台工程、AI、CI/CD 以及通用云原生管理等广泛用例。我们努力把尽可能多的终端用户故事塞进这场活动，以促进社区参与和想法交流。无论是想了解别人在做什么，还是纯粹为了 networking，[ArgoCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/argocon/) 的独特之处在于：它能为来自不同行业、不同背景的人提供各种主题的演讲。

> 💡 **译注**：这里说「4 个工具集」指的是 Argo CD（声明式 GitOps 持续交付）、Argo Workflows（容器化任务编排/DAG）、Argo Rollouts（渐进式发布：金丝雀、蓝绿）和 Argo Events（事件驱动触发器）。把它们当成同一个产品的四个模块是常见的误解——它们各自有独立的 CRD、控制器和发布节奏，只是共享「以 Kubernetes 为运行底座、以 Git 为事实来源」的设计哲学。这也解释了为什么 ArgoCon 的议程会横跨 CI/CD、AI 训练流水线和平台工程三个看似不相关的领域：听众其实来自四条不同的产品线。

ArgoCon 从 2021 年就开始了！最初 ArgoCon 是一场线上活动，首届于 2021 年举办。ArgoCon 2021 取得成功之后，我们办了一场由 CNCF 主办的独立活动：ArgoCon 2022 在加州 Mountain View 的计算机历史博物馆线下举行。从 2023 年起，ArgoCon 成为 KubeCon 北美和欧洲的同场活动。每年举办两次、每次多个 track，这本身就说明了 Argo Project 的受欢迎程度。

### **哪些人参加这个活动收获最大？**

对基础设施管理、AI 工作流感兴趣的人，以及 DevOps 工程师和发布经理。实际上，由于 Argo Project 的工具集跨越多个用例，演讲主题非常多样。必须说一句：如果你热衷于把 Kubernetes 运维化（operationalizing），那你一定应该来看看 ArgoCon。

### **今年有什么新东西？**

今年我们为大家准备了一个非常特别的惊喜：我们将放映 Argo Project 纪录片的预告片，完整版将在 KubeCon 期间首映。今年在盐湖城的参会者可以在首映之前先看到一支特别版 teaser。

### **这一天会是什么样？**

活动在盐湖城与 KubeCon 同场举办。最好的参会方式是在注册 KubeCon 时加上「all access pass」。活动为期一天、多个 track，所以你在当天有充足的选择。活动结束后会有一场 networking 环节，你可以和其他人见面、建立联系，聊聊当天的内容。

### **参会前需要先做功课吗？**

一定要去[项目主页](https://argoproj.github.io/)看看，熟悉每个工具以及它们各自关注的重点。有时间的话，把能找到的教程过一遍。

### **找到你的社区！**

我们很兴奋能让 ArgoCon 的势头继续下去！办这样一场活动，是整个社区大量努力累积的结果。没有无数人的帮助，我们不可能办成这样的活动。这真的是一场*为*社区而办的活动，我们期待所有参会者的到来。

*本文由 Christian Hernandez 提交，他与其他联合主席一样，非常期待 [Argo 纪录片](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/experiences/#inside-argo-a-documentary-film-world-premiere)的首映。*

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon North America 2024。

---

## 总结

- **这是一篇活动预告，不是技术长文**：有效信息是时间（11 月 12 日）、地点（盐湖城）、形式（一天多 track）与入场方式，没有具体议题清单。
- **Argo 不等于 Argo CD**：官方在这里特意强调「4 个独立工具集」，是为了把受众从 GitOps 群体扩展到 AI 工作流、发布管理和平台工程。
- **ArgoCon 的形态演进**是一条可参考的社区活动路径：线上首发 → 单场线下 → 绑定 KubeCon 双洲巡回，跟着大会流量走。
- **多 track 单日**意味着必须在同一时段做取舍，参会前先读议题、按「终端用户案例优先」筛选更划算。
- **纪录片首映**是本届的差异化卖点，属于社区叙事投入，与技术议程无关。
- 一句话概括：如果这一天只挑一场同场活动，且你的工作涉及 Kubernetes 上的交付与编排，ArgoCon 的终端用户案例密度值得占用这一格日程。
