# 如何用 Grafana 更快地构建机器学习模型

> 原文标题：How to build machine learning models faster with Grafana
> 原文链接：https://grafana.com/blog/how-scopeset-uses-grafana-to-build-machine-learning-models-faster/
> 发布日期：2022-09-28

---

## 核心要点

- ScopeSET 在欧空局（ESA）项目中把 Grafana 接进 ML 训练流水线，原始输入数据的分析时间**缩短了一半**。
- 之前的 CSV 可视化方案在约 **10 万行** 数据时浏览器就开始卡顿，而 Grafana 渲染 10 万行以上的曲线依然流畅。
- 集成成本极低：只是一段 Python 辅助函数，调用 [Grafana HTTP API](https://grafana.com/docs/grafana/latest/developers/http_api/) 拼出仪表盘链接，在 JupyterLab 里一键打开。
- 图表靠 Infinity 插件直接从 HDFS 存储的 HTTP 端点拉取 CSV，不需要把数据先导入时序数据库。
- 数据来自 CubeSAT MOVE-II 的 3 个板载温度传感器，采样率 2 秒、标称区间取一个月；标称区间的起止时间戳目前仍需手工填回 notebook。
- 因为不同异常场景需要不同的模型，单次分析提速会随调查次数被成倍放大。

## 导读

机器学习项目里最耗时的往往不是训练，而是「看数据、挑标称区间、标注」这类手工活。ScopeSET 要处理的是卫星装配、集成与测试阶段积累的多传感器时间序列，用 LSTM 做异常检测——第一步就必须人工圈出「一切正常」的时间窗。他们试过在 JupyterLab 里用 plotly 画图，10 万行左右浏览器就顶不住了。这篇讲的是他们怎么用一段几十行的 Python 代码把 Grafana 变成 notebook 的「大视野浏览器」：数据不动，只把视图交给 Grafana。读完你能拿到一个可直接复用的集成范式，也能看清这种「轻集成」的边界在哪里。

## 数据：分析卫星传感器

*Armin Müller 是 ScopeSET 的联合创始人。ScopeSET 专注于基于模型的系统工程领域的研发工作与工具集成，15 年多来持续为 ESA 与航空航天业界交付创新方案。*

训练机器学习模型很花时间，所以在 ScopeSET 我们一直在找加速这件事的办法。

我们用开源组件为技术型公司构建研发工具。在近期为欧洲空间局（ESA）做的一个研究项目里，我们需要分析时间序列数据，用来训练支持自动化异常检测的机器学习模型。

这些异常检测运行的结果随后会被放进已有的基于模型的系统工程（MBSE）数据语境中，尤其是 SysML 块图。这样一来，分析师、测试人员甚至非专家用户，都能比传统且未集成的方式更快地完成根因分析。

我们的 Web 平台提供导入与追踪功能，以及一些辅助工具。在尝试把若干个可视化工具塞进技术栈的过程中屡屡受挫之后，我们最终选定了 Grafana，并把完成数据输入分析所需的时间砍掉了一半。下面就是我们如何用 Grafana 简化并加速异常检测。

我们为这个项目拿到的部分测试数据，是一个 PostgreSQL 数据库，里面包含约三年的传感器测量数据，采集自 CubeSAT [MOVE-II 演示任务](https://www.move2space.de/MOVE-II/) 的装配、集成与测试（AIT）阶段——这个项目由 120 多名学生共同参与，设计了一颗小卫星，并于 2018 年发射入轨。最初，我们把这份数据转换成规范化的 CSV 文件，准备喂给一个有监督机器学习方法的学习步骤，叫作长短期记忆网络，也就是 [LSTM](https://en.wikipedia.org/wiki/Long_short-term_memory)。

在 LSTM 的这个阶段，重点是找出标称数据（nominal data）的时间区间。这些区间随后被送入模型准备环节，产出的模型用于向前预测若干步，再把预测数据与真实数据比较，从而检测异常。此外，这类分析通常包含多条时间序列、对应多种传感器测量。在我们的测试用例中，取自三个板载温度传感器的测量值，采样率 2 秒、标称区间选取时长一个月。

## 问题：缓慢的可视化工具

一开始我们用各种 CSV 可视化工具，有时甚至直接盯着原始 CSV 文件看，但很快意识到这种方式太耗时了。评估一种 ML 方法时，除了检出率和误报率之外，一个关键指标是训练一个模型需要多久。在有监督方法里，这既包括构建 ML 模型的计算时间，也包括必需的分类与标注工作量。

我们平台上另一个常用工具是 [JupyterLab](https://jupyter.org/)，因为它足够灵活，也因为所有分析脚本都是 Python 写的。Jupyter 的一个好处是，代码片段（也就是「cell」）的结果可以直接在 notebook 里渲染出来。所以很自然的第一步，就是用 [plotly](https://github.com/plotly/plotly.py) 这样的 Python 绘图库，为我们必须分析的时间序列数据渲染图表和子图。

但我们很快发现这条路扩展性不行——数据到 10 万行左右或更多时，显示 Jupyter notebook 的浏览器就变得相当迟钝。此时我们决定试试 Grafana，结果惊喜地发现，团队可以非常快地加载、渲染并缩放到我们正在调查的那些时间段。

> 💡 **译注**：这里的分水岭不是「谁画得更好看」，而是**渲染发生在前端还是后端**。plotly 在 notebook 里是把整份数据序列化进页面、由浏览器自己画，数据量一大，页面内存和主线程就顶不住；Grafana 把降采样和聚合下推到查询端，浏览器只拿到屏幕上那几百个点。判断一个可视化方案能不能扛住时间序列，看它在缩放时是否重查数据，比看它的示例图漂亮不漂亮有用得多。

## 解决方案：集成 Grafana

我们的平台由一组核心服务构成，包括具备大数据能力的 HDFS 存储、ETL（抽取、转换、加载）组件、分析脚本、Angular Web 前端，以及若干辅助工具。我们用一个小小的 Python 辅助函数，把 Jupyter notebook 的代码和 Grafana 连起来——它只用了一小部分 [Grafana HTTP API](https://grafana.com/docs/grafana/latest/developers/http_api/?pg=blog&plcmt=body-txt)，就能在 notebook 里点一下鼠标、把 HDFS 存储中的 CSV 文件渲染出来：

这个函数随后可以这样使用：

## 用 Grafana 仪表盘可视化异常检测

人工检视用的视图，可以在 notebook 里点击生成的链接打开：

要让这套流程生效，我们安装了 Grafana 的 [Infinity 插件](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)，它会直接从我们 HDFS 存储的某个端点加载 CSV 文件。

![ScopeSET 的集成路径：notebook 只负责调 HTTP API 拼出带时间窗的仪表盘 URL，数据由 Grafana 的 Infinity 插件回源从 HDFS 端点拉取，图表渲染在 Grafana 里完成。](/images/posts/grafana/1019-how-scopeset-uses-grafana-to-build-machine-learning-models-faster/01-integration.svg)

于是，领域专家想获取标称数据的时间区间时，现在可以轻松缩放到各个区域并圈出标称区间：

目前，这些区间——也就是起止时间戳——仍需手工填回用于训练 LSTM 模型的 Jupyter notebook。

此外，我们在 CSV 浏览器里加了一个 View in Chart 按钮，点一下就直接把加载好的 CSV 在 Grafana 里打开：

## 用 Grafana 在规模化时找到效率

仅靠 Grafana 的 HTTP API，我们就获得了一个便捷的集成点，把数据分析工具串了起来，帮助高效地圈定标称数据区间。Grafana 在渲染 10 万行以上数据时的性能和 UI 响应速度确实令人印象深刻，尤其是与其他方案和可视化库相比。

最终，我们用 Grafana 把分析原始输入数据的时间砍掉了一半。而由于不同的异常场景需要不同的机器学习模型，这项改进会在多次调查中产生乘数效应。

目前我们还没有研究如何加深这种集成，但有几个很有意思的方向值得考虑。例如，把 Grafana 扩展成可以直接选择时间区间并把它发送到 notebook 或配置文件——无论是把区间回传到我们的工具里，还是反过来用 Grafana 仪表盘去可视化异常检测的结果。

*想和社区分享你的 Grafana 故事和仪表盘？写信给我们：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

- **选可视化工具先问数据量**：plotly 在 notebook 里 10 万行就开始卡，不是库的问题，而是「整份数据进浏览器」这个模型的固有上限；Grafana 靠查询端聚合绕过了它。
- **集成可以很轻**：不需要数据管道改造，一段几十行的 Python 函数 + HTTP API 就完成了对接，唯一的额外组件是 Infinity 数据源插件。
- **让每个工具做它擅长的事**：JupyterLab 负责计算与建模，Grafana 负责人机交互式的数据检视，两者通过 URL 解耦，谁都不用迁就对方。
- **人工标注仍是瓶颈**：标称区间的起止时间戳还得手工回填，这是当前流程里最明显的未自动化环节，也是作者列出的下一步方向。
- **提速会被场景数量放大**：异常检测每种场景一个模型，单次分析省下的时间会按调查次数复利，这比「单次快一倍」听起来更有价值。
