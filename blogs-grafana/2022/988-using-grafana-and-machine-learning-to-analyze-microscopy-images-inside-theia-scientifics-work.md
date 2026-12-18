# 用 Grafana 和机器学习分析显微图像：走进 Theia Scientific 的工作

> 原文标题：Using Grafana and machine learning to analyze microscopy images: Inside Theia Scientific’s work
> 原文链接：https://grafana.com/blog/using-grafana-and-machine-learning-to-analyze-microscopy-images-inside-theia-scientifics-work/
> 发布日期：2022-08-13

---

## 核心要点

- 在 GrafanaCONline 2022 上，Theia Scientific 与 Volkov Labs 展示了用 Grafana + 机器学习做**实时显微图像分析**的方案，部分场景把人工成本降低了 **80%**。
- 传统流程完全手工：在一张图上画框、计数、测量，单张图最长要花 **20 分钟**，再乘以成千上万张图和多个实验批次。
- 分析结果的上报时间从「数年或数月」压缩到**几秒**，因为缺陷计数和尺寸分布随图像采集实时更新在 dashboard 上。
- 方案核心是 **Theiascope** 概念：把边缘计算设备、机器学习模型和 Web 技术组合起来，从而在**没有互联网接入**的实验室里也能用上熟悉的云式交互。
- 部署规模已到 **11 台**边缘计算设备挂在一台显微镜上，等于同时跑 11 个模型、出 11 个 dashboard；Theia 应用插件由 data source 加多种 panel 组成。
- 选 Grafana 的理由被 Field 概括为三点：可视化、可定制、异构数据源。

## 导读

这是一篇会议演讲的现场报道：Theia Scientific 的 Chris Field 和 Volkov Labs 的 Mikhail Volkov 在 GrafanaCONline 2022 上讲了一个非常具体的工业/科研场景——电子显微镜下自动识别并统计缺陷。它的价值不在于「AI 很酷」，而在于把约束讲得很清楚：显微镜常常在断网的机房里，人眼标注一张图要 20 分钟，而科学家早就会用浏览器。于是技术选型被这些约束反向决定了：模型跑在边缘设备上，界面用 Grafana，数据源保持异构。文中的三个数字——80% 成本、20 分钟、11 台设备——基本可以概括这套方案的全部卖点。

---

在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上，Theia Scientific 的总裁、管理成员兼首席开发者 Chris Field，以及 Grafana 专家、Volkov Labs 创始人兼 CEO Mikhail Volkov，共同做了一场[演讲](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)，主题是用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 和机器学习[做实时显微图像分析](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)。

实时显微图像分析，指的是用 PC、iPad 或相机等数字设备在显微镜上采集图像，然后由研究人员在图上统计某些特征的数量或测量它们的尺寸。这项技术既用于制造和质量控制，也用于学术研究等场景。

Field 解释说，把机器学习、计算机视觉和 Grafana 三者结合起来，他们实现了工作流自动化，从而能对显微图像做实时（也叫「live」）分析。在某些场景下，这让人工成本降低了 80%，并让分析结果在几秒内交付，而不是等上几年或几个月。

## 看见未来

Field 先展示了他们期望的实时显微图像分析未来是什么样子。

右边是一张来自电子显微镜的图像。红色的框被自动画在显微镜控制软件之上，用来统计黑点的数量并测量其大小。左上角的面板显示正在检查的样本中有多少缺陷，左下角的面板则显示缺陷尺寸随时间增长的情况——这些正是研究人员可能会关注的细节。

Field 说，目前显微图像分析是一个「手工、费力、耗时又枯燥的过程」。框是手画的，这意味着在一张图里完成计数、测量和细节标注最多要花 20 分钟——而这还要乘以多个实验批次里的成千上万张图像。

他接着解释说，显微图像分析在工作流和环境上还有其他独特挑战，其中之一是有些显微镜就放在没有互联网接入的地方。不过，既然人们都熟悉怎么用浏览器和云，他们便据此设计了一套独特的方案。他说，他们的目标是把边缘计算设备与机器学习和 Web 技术结合，「这样我们既能获得熟悉云基础设施带来的好处，又能在封闭环境里做到这一切」。

这个成果就是 Theiascope 概念。

![Theiascope 的分工：显微镜图像先落到同一现场的边缘设备上做推理，模型结果再作为数据源被 Grafana 查询和使用，整个过程不需要外网。](/images/posts/grafana/988-using-grafana-and-machine-learning-to-analyze-microscopy-images-inside-theia-scientifics-work/01-theiascope-flow.svg)

用 Grafana 作为平台，让这个构想变成了现实。在解释为什么 Grafana 是这个项目的首选时，Field 说：「可视化、可定制、异构数据源。对我来说，这就意味着 Grafana。」

随后 Volkov 接管了演讲，介绍了 Theia 应用插件——它由若干 data source 和多种 panel 组成。他先展示了这个应用长什么样：一个首页 dashboard，上面能看到模型管理、任务管理、日历，以及 CPU、GPU 和磁盘使用率。

（原文此处为 Theia 应用首页 dashboard 的截图。）

## 演示

为了展示这个应用在采集过程和实时流式传输中的表现，两人用了纽约和东京的实时摄像头画面，以及一个 YOLO COCO 模型（GitHub 上可获取），它能识别 80 类物体，比如汽车、人、公交车。

一个 Grafana panel 显示正在被识别出的物体类型，同时若干时间序列面板持续跟踪模型的运行效果以及它看到了多少种不同物体。接着 Field 演示了他如何回到 dashboard 里，对模型里发生的事情做深入分析。

Volkov 仔细讲了「panel 的力量」，并进一步说明了他们为什么为 Theiascope 选择 Grafana。重点特性包括：可以选择浅色或深色界面（「这对科学家所处的不同工作环境非常友好」）、能轻松地实时导出文件，以及高度可定制的特性。

## 实际部署

Theia Scientific 已经把这套平台部署到多个地方，其中包括 Argonne National Laboratory——他们在那里把 11 台边缘计算设备挂在了一台显微镜上。这意味着他们可以同时运行 11 个模型，并拥有 11 个带相关信息的 dashboard。

影响是显著的：「这就像有 11 个研究生坐在那里，拼命地围着那些黑点画小方框，」Field 说。

想了解更多关于 Theia 应用的内容，可以看 Field 和 Volkov 最近的那篇[博客文章](https://grafana.com/blog/2022/04/29/how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/?pg=using-grafana-and-machine-learning-to-analyze-microscopy-images-inside-theia-scientifics-work&plcmt=in-text)。

> 💡 **译注**：为什么这套方案非得「边缘 + Web UI」而不是「上传到云再分析」？因为电子显微镜这类设备通常位于受控实验室，出于保密或物理隔离根本不接外网，而图像产生的速率又不允许先落盘、再人工搬运。于是模型必须跟着显微镜走，跑在本地边缘设备上；但科学家对「浏览器里点几下就能看图表、导出文件」这套交互已经很熟，界面层反而应该沿用云时代的习惯。Grafana 在这里扮演的正是这个「本地部署、云式体验」的界面层——它把边缘设备上的模型输出当成普通数据源来查询，所以不必为封闭环境重新发明一套可视化。

---

## 总结

- **约束决定架构**：显微镜在断网环境、科学家熟悉浏览器、图像量大到人工标注不可行——这三条约束共同推出了「边缘设备跑模型 + Grafana 做界面」的组合，而不是常规的云端推理。
- **收益是数量级的**：单图人工标注最长 20 分钟，自动化后缺陷计数与尺寸分布实时刷新，部分场景人工成本降 80%，结果交付从数月/数年变成几秒。
- **Theia 应用插件 = data source + panel**：首页 dashboard 覆盖模型管理、任务管理、日历和 CPU/GPU/磁盘利用率，说明它管理的不只是结果图表，还有整条「模型生命周期」。
- **横向扩展靠堆边缘设备**：Argonne 那台显微镜挂了 11 台设备，等于 11 个并发模型和 11 块 dashboard，用硬件换并行度。
- **选型理由值得记住**：可视化、可定制、异构数据源。前两条是体验，第三条才是它能在科研场景落地的前提——同一个界面里既要接模型输出，也要接设备指标。
