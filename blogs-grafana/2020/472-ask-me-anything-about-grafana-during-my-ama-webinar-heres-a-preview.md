# AMA 网络研讨会：关于 Grafana，什么都可以问我（附问题预览）

> 原文标题：Ask me anything about Grafana during my AMA webinar! (Here’s a preview)
> 原文链接：https://grafana.com/blog/ask-me-anything-about-grafana-during-my-ama-webinar-heres-a-preview/
> 发布日期：2020-08-08

---

## 核心要点

- Torkel 要开一场直播 AMA（Ask Me Anything），注册后会被引导到一张表单提交问题，主办方想用这招压低 MTTQA（问题被回答的平均等待时间）。
- Grafana 的早期设计原则来自一次「做减法」：把 Kibana 改造成时序/图表看板时嫌视觉噪声太多，于是删掉所有面板按钮和图标，留下「Don't get in the way of the data」。
- 想换掉登录页的「Welcome to Grafana」，得用 Grafana Enterprise v6.6+ 的白标（white labeling）功能，在 `grafana.ini` 里改，也可以用环境变量覆盖。
- 白标能改九处：应用标题、登录背景、登录 logo、侧边菜单顶栏 logo、footer 与帮助菜单链接、favicon、登录标题/副标题（v7.0+）、登录框背景（v7.0+）。
- 公司规模化之后最疼的两件事不是写代码，而是 issue triage / 社区支持，以及让新开发者与社区贡献者真正进入这个复杂领域。

## 导读

这篇是 AMA 直播的预热稿，回答的是「Grafana 的创始人怎么解释自己的产品与公司」。前半段是活动信息：注册、提问、压低 MTTQA。后半段用三个来自社区的真实问题，把结果摊开给你看——Grafana 为什么长成现在这种「几乎没有按钮」的样子，登录页的品牌元素具体怎么替换，以及项目做大之后工程侧到底被什么拖住。读完你能拿到一份白标可改项清单，也能理解 Grafana 的 UI 克制不是审美偏好，而是一个明确的产品假设：看板是被看的次数远多于被编辑的次数。

---

Grafana 社区在全球有数万名开发者在使用我们的开源项目。时不时会有人在[社区论坛](https://community.grafana.com/?pg=ask-me-anything-about-grafana-during-my-ama-webinar-heres-a-preview&plcmt=in-text)里提出很好的问题：怎么上手 Grafana、某个问题怎么解、各种功能的 best practice 是什么。

我们决定压低你的 MTTQA（mean time to question answered，问题被回答的平均等待时间），于是办一场[直播「Ask Me Anything」](https://grafana.com/go/webinar/ama-session-torkel/?pg=blog&plcmt=body-txt)，由我来回答关于 Grafana 的问题。技术问题、UX、Grafana 的轶事掌故，真的什么都可以问！

[在这里报名](https://grafana.com/go/webinar/ama-session-torkel/?pg=blog&plcmt=body-txt)即可。注册完成后，你会被引导到一张表单去提交问题。

为了给 AMA 热身，我先从社区里挑几个问题在博客上回答。开始吧！

### 问题 1：Grafana 最初的设计灵感是什么？

当我开始琢磨把 Kibana 改造成一个面向时序与图表的看板工具时，我觉得视觉噪声太多了。比如每个面板上那一堆按钮就非常分散注意力。

所以当我构想一个面向时序与图表的看板时，我希望它更干净、更优雅，让人尽量不被数据之外的东西干扰。我把所有按钮和图标都删了。视图必须尽可能简单，因为这里的假设是：你看看板的次数，会远多于你构建和编辑看板的次数。这也意味着看板应该在大屏电视上看起来格外好看。

这成了 Grafana 的一条早期设计原则和哲学，公司成立早期我们就把它做成了一张海报：**Don't get in the way of the data**（别挡住数据）。（原文此处配了那张海报的图片。）

> 💡 **译注**：2014 年前后的 Kibana 3 是「每个面板都带一排编辑按钮」的形态，因为它的使用模型偏向「边看边改」。Grafana 反过来押注「只读消费」是主场景——看板更多挂在运维大屏（TV mode）上被人盯着看，而不是被人反复编辑。这个假设直接决定了后续一系列设计：行折叠、TV mode、`kiosk` 参数、面板标题在鼠标悬停时才显现。理解这一点，就能理解为什么 Grafana 至今在「编辑效率」上并不激进，而在「阅读时的信噪比」上非常偏执。

### 问题 2：怎么去掉登录 Grafana 时看到的那个「Welcome to Grafana」？

定制你的 Grafana 实例、去掉「Welcome to Grafana」很简单，你甚至可以用 Grafana 白标（white labeling）换上自己的或客户的 logo——该功能在 Grafana Enterprise v6.6+ 中提供。

Grafana Enterprise 在 `grafana.ini` 文件里提供白标选项。和所有配置项一样，你也可以用环境变量来设置它们。

可以修改的元素有：

- 应用标题（Application title）
- 登录背景（Login background）
- 登录 logo（Login logo）
- 侧边菜单顶栏 logo（Side menu top logo）
- footer 与帮助菜单链接（Footer and help menu links）
- favicon（显示在浏览器标签页上）
- 登录标题（若设置了登录 logo 则不显示，Grafana v7.0+）
- 登录副标题（若设置了登录 logo 则不显示，Grafana v7.0+）
- 登录框背景（Grafana v7.0+）

改完之后，你的登录页可以从默认的 Grafana 品牌样式，变成完全属于你自己品牌的样子（原文此处配了两张登录页对比截图）。

具体怎么实现，看文档：[how to implement white labeling](https://grafana.com/docs/grafana/latest/enterprise/white-labeling/?pg=ask-me-anything-about-grafana-during-my-ama-webinar-heres-a-preview&plcmt=in-text)。

> 💡 **译注**：白标之所以是 Enterprise 专属，是因为它解决的是「把 Grafana 当自己产品的一部分交付出去」的场景——OEM、SaaS 厂商、大客户定制门户。这类场景需要把上游品牌彻底抹掉，而这正是 OSS 版不能给的商业边界。工程上要注意的是 `grafana.ini` 的键名在 v7 里统一挂在 `[white_labeling]` 段下，且环境变量必须写成 `GF_WHITE_LABELING_APPLICATION_TITLE` 这种形式；登录标题与副标题「设了 logo 就不显示」的规则，是 v7.0 为了让 logo 版登录页不出现文字重复而加的。

### 问题 3：公司规模化之后遇到了哪些早期没有的工程问题？

Grafana 已经成为最大的开源项目之一，我们收到大量的 issue、feature request、bug report 和问题，不可能全部处理完。应对这种规模，持续在两方面挑战我们：一是找到更好的 issue triage 方案，二是找到更好的方式来做社区支持、让用户真正用得起来。

早期只有 Graphite 和 InfluxDB，帮用户解决这两个数据源的问题相当容易。现在我们支持了非常多数据源、非常多使用场景。挑战在于：当用户问的是你没有权限访问的数据源，或者某个你其实并不清楚其内部实现的 data source plugin 时，你很难给出真正靠谱的帮助。

另一个挑战是让开发者上手、让社区参与进来，因为这个领域太复杂了。怎么让人变成高频贡献者——我们试过开发者指南这类东西来改善。我们一直在找更有创意的办法，持续推进 advocacy，让用户既愿意贡献、也知道该怎么用 Grafana。

---

## 总结

- **AMA 的提问方式是「先注册、再填表」**：不是直播里现场举手，问题提前收集，主办方的目标是把回答等待时间压下来。
- **Grafana 的 UI 克制来自一个明确假设**：看板被看的次数远多于被编辑的次数，所以按钮、图标、边框都被判定为噪声；判断某个设计是否「像 Grafana」，可以先问它是否妨碍了数据本身。
- **品牌替换是付费能力**：`grafana.ini` 里的白标项属于 Grafana Enterprise v6.6+，OSS 版只能通过主题、`appSubUrl` 之类的手段绕，别指望改个配置就完事。
- **规模化的瓶颈在 triage 与 onboarding，不在功能开发**：数据源数量爆炸之后，「你自己不掌握那个后端」成为支持质量的天花板。
- 一句话：这篇的价值不在新闻，而在它顺手记录了 Grafana「少即是多」这一设计决策的原始动机。
