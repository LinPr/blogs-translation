# Theia Scientific 与 Volkov Labs 如何用 Grafana 和 AI 分析科学图像

> 原文标题：How Theia Scientific and Volkov Labs use Grafana and AI to analyze scientific images
> 原文链接：https://grafana.com/blog/how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/
> 发布日期：2022-04-30

---

## 核心要点

- 传统数字显微工作流是「点击—拖拽—点击」的重复劳动，单次实验可能耗数秒到数小时；Theiascope™ 把它压成一次点击触发 AI 分析。
- 关键决策是**不再维护两套前端**：把 AI 模型管理与图像采集界面整体搬进 Grafana，用自定义插件承载，而不是让实验时在两个应用之间来回切。
- 架构是「1 个 data source + 5 个 panel」：Theia API Data Source 负责模型管理、采图与量化，Acquisition / Model Management / Navigation / Vision / Time 五个面板各自独立。
- 采集到的帧流式写入 PostgreSQL，再由 REST API 读出来在 dashboard 上展示，因此 UI 可按用户、按显微镜、按实验逐级定制。
- 因为国立实验室和高校的设备常处于受限网络，所有社区面板与数据源都被打进同一个应用内，避免外部依赖拉不下来。
- 从原型到可用版本用了不到两个月，已在 University of Michigan、Idaho National Laboratory 和 Argonne National Laboratory 投产验证。

## 导读

这是一个「把 Grafana 当应用框架用」的案例：不是用它看图，而是用它当显微镜的操作台。Theia Scientific 做科学仪器边缘计算，Volkov Labs 做 Grafana 定制插件，两边合起来做出 Theiascope™ 平台。文章的价值不在于 AI 多聪明，而在于它示范了当 Grafana 的 data source / panel 插件模型被推到极限时，哪些地方够用、哪些地方得自己补（环境变量数据源、时间同步面板都是这么来的）。

---

*Dr. Christopher Field 是 Theia Scientific 的联合创始人、总裁兼首席研究员。他受过分析化学与仪器方向的正式训练，专长于科学软硬件设计、为物联网（IoT）与传感器融合应用部署嵌入式 Linux 设备，以及为细胞分析开发计算机视觉与图像处理流水线。*

*Mikhail Volkov 是 Volkov Labs 的创始人兼 CEO，该公司开发面向 Grafana 的开源与商业定制插件。*

点击、拖拽、点击。用显微镜的研究人员、技术员和工程师都熟悉这个鼠标动作。这个简单的重复动作可能带来重大的结果：判断一位病人是否患病、判断电厂用的结构钢是否有缺陷，或者判断一条产线是否在制造有瑕疵的芯片。连续的点击和拖拽可能持续数秒，也可能持续数小时——这既是任何定量数字显微工作流的优点，也是它的诅咒。我们因此能够评估周围的世界，但这个过程重复且终究是繁重的劳动。

近来，人们一直在努力把数字显微工作流改造成「一次点击就释放一个 AI 算法」。在材料科学里，它可能是寻找纳米尺度上的缺陷，比如多余或缺失的材料；在医学研究里，它可能是在 MRI 中找到一个肿瘤细胞。帮助自动驾驶汽车在眨眼间发现并量化特征的，正是同一类算法。这些工作已经证明，达到接近人的表现是可行的；但到目前为止，还没有一个广泛可用的方案真正实现科学图像的「一键 AI 分析」——也没有任何一个方案能在显微镜运行的同时提供实时的量化和可视化。

[Theia Scientific](https://www.theiascientific.com/)（科学仪器的边缘计算架构、数据分析与 AI 模型开发方面的专家）与 [Volkov Labs](https://volkovlabs.com/)（专做 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 定制插件开发的机构）联手来改变这一点。我们打造了 Theiascope™ 平台，其中包含一个专为 AI 增强显微设计的应用，让任何数字显微镜上都能做实时分析。

这个应用最初的原型是一个独立的 Web 应用，简单网站与 REST API 紧密集成，另起一个独立的 Grafana 实例负责可视化与作图。做实验时不停地在两个独立应用之间切换很不方便，于是 Theia Scientific 把 AI 模型管理和图像采集界面迁进了 Grafana，用一个统一界面换取更好的用户体验（UX）。

![密歇根大学的显微学专家在 Argonne National Laboratory 的 IVEM 设施现场访问](https://a-us.storyblok.com/f/1022730/7c37b91ec8/theia1.jpg)

*一位密歇根大学的显微学专家在 Argonne National Laboratory 的 IVEM 设施现场访问，左侧显示器上是电子显微镜的控制软件，右侧显示器上是用于实时图像分析与量化的 Theiascope™ 平台。*

## 方案架构

Theia 应用构建在 Grafana 平台之上。它提供了与 REST API 交互所需的全部工具与组件，并用自定义插件在 dashboard 面板中可视化结果。为了让 Grafana 原生的 dashboard 定制能力可用，所有组件被拆成独立的自定义面板。

图像通过各种现代浏览器都支持的 Web 协议采集；单帧图像被流式写入一个 PostgreSQL 数据库。随后，由 REST API 把采集到的图像和 AI 驱动的量化结果一起展示在可完全定制的 dashboard 中。这一组合让使用各种电子与光学数字显微镜的科学家和工程师，能够按用户、按显微镜、按实验来完全定制 UI。

下图是这条实时链路：

![Theiascope 的实时数据链路：帧经 Web 协议采集后写入 PostgreSQL，Theia REST API 读帧并做 AI 推理与量化，结果以 bounding box 叠加在 Grafana 面板里。](/images/posts/grafana/914-how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/01-data-path.svg)

![Theia Application 插件在 Grafana 中的架构图](https://a-us.storyblok.com/f/1022730/e763c53f98/theia-scientific-diagram.jpg)

为 Grafana 平台打造的 Theia 应用插件由 **Theia API Data Source** 和五个自定义面板组成。Theia API Data Source 负责管理 AI 模型（检测算法）、采集图像并执行 AI 驱动的量化：

- **Acquisition Panel** 从各种来源抓取图像，并发送给 Theia API Data Source 处理。
- **Model Management Panel** 用于上传、配置和启动不同系列与架构的 AI 模型，例如 YOLO、UNet 和 RCNN。
- **Navigation Panel** 用于回看和重放科学实验。
- **Vision Panel** 让用户看到采集到的图像，以及 AI 分析与量化的结果。
- **Time Panel** 用于检查和调整时间同步。

该应用提供若干个 dashboard，可以按用户、显微镜和/或实验轻松修改。

下图是这五块面板拼出来的整体形态：

![Theia 应用插件的组成：一个 data source 承担与 REST API 的全部交互，能力拆成五个可自由摆放的面板，因此每个用户都能拼出自己的操作台。](/images/posts/grafana/914-how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/02-plugin-anatomy.svg)

![用自定义面板构建的 Grafana dashboard：操作电子显微镜时同时跑三个 AI 模型，颜色编码由用户按实验和模型自行指定](https://a-us.storyblok.com/f/1022730/1fd3b211bd/theia3.png)

*Grafana 允许用自定义面板创建完全可定制的 dashboard。操作电子显微镜时同时运行三个不同的 AI 模型。结果的配色由用户按实验和 AI 模型专门指定。*

多数大学、国家实验室和工业环境对科学仪器与检测设备的网络连接都有严格限制。因此，所有社区面板和数据源都被整合进了 Theia 应用，以避免外部连接带来的问题。

Theia 应用使用了以下 Grafana 社区插件：

- [Calendar 插件](https://grafana.com/grafana/plugins/marcusolsson-calendar-panel/?pg=blog&plcmt=body-txt)，用来查看当月的实验排期。
- [Environment Data Source](https://volkovlabs.io/plugins/volkovlabs-env-datasource/)，用来从运行时环境中读取环境变量。

![首页的 Calendar 面板，可以查看当月使用 Theia 应用的各次显微实验](https://a-us.storyblok.com/f/1022730/1377563e3e/theia4.png)

*首页的 Calendar 面板，可以浏览当月使用 Theia 应用的各次显微实验。*

## 面板的能力

下面进一步拆解 Theia 的 Grafana 面板是怎么工作的，以及用户能用它们监控和观察什么。

### 模型管理与采集

在 Model Management 面板中，用户可以添加 AI 模型配置文件，并基于已添加和存储的配置文件创建模型运行时环境。该面板通过 Theia API Data Source 与 REST API 交互，把模型加载到设备的 GPU 上，以便做硬件加速的图像分析与量化。模型加载到 GPU 之后，就可以在运行任何数字显微镜的同时采集实验数据并得到量化结果。

选定模型后，用户会进入一个采集 dashboard，上面有按钮可以开始采集、并把图像流式送入运行在 GPU 上的 AI 模型。Acquisition 面板提供了若干参数与控制项，比如选择视场（FOV），以及为比例尺定位，从而把像素测量换算成工程单位。

*这里原本有一段动画，演示在运行 Theiascope™ 平台的 Grafana 应用里启动 AI 模型、开始图像采集，用于通用目标检测与图像量化。*

Model Management 面板允许用户管理多个同时运行的 AI 模型，在它们之间切换以实现流畅的图像采集。结果可以共享到远程显示器上，比如电视、办公室电脑，甚至平板或手机这样的移动设备。

![远程显示器上实时显示两个 AI 模型的实验结果](https://a-us.storyblok.com/f/1022730/622bb687a3/theia5.jpg)

*在 Argonne National Laboratory，显微学家操作电子显微镜时，来自两个 AI 模型的实验结果实时显示在远程屏幕上。*

### Vision 与 Navigation 面板

这两个面板是为回看与重放科学实验而开发的。在 Vision 面板中，用户查看已采集的图像，并把 AI 分析结果按所选模型以 bounding box 的形式叠加在图像上。

Navigation 面板提供了一排类似视频播放器的工具栏按钮。用户可以查看上一张、下一张、第一张和最后一张图像，带一个开始/暂停播放按钮，并按不同速度播放选定的时间区间（速度可在面板选项里调整）。

*Navigation 面板可以回看缺陷的生长过程，用于采集后的数据分析和科学发现。*

## 遇到的挑战

在开发过程中，我们在基于 Grafana 平台的分布式应用上遇到了一些挑战。

为了应对受限环境中连接设备的时间同步问题，以及 NTP 服务器不可用的问题，我们做了一个专门的 Time Synchronization 面板。它能显示出终端用户浏览器的时间与运行 Theia 应用的 GPU 边缘计算设备上系统时间之间的差异。未来版本中我们会改进这个面板，让它能调整边缘计算设备的系统时钟和时区。

把 Grafana 用于分布式和/或嵌入式应用是一个不常见的用法。正因如此，社区此前并未提供一些对部署在网络受限环境的边缘设备上至关重要的组件——而 Theiascope 平台正属于这类应用。使用尖端显微镜的研发实验室的运行环境也有同样的问题。我们遇到的一个具体问题是：dashboard 无法访问环境变量，因而无法识别设备、看到分配给设备的参数。为填补这个空白，我们开发了 [Environment Data Source](https://volkovlabs.io/plugins/volkovlabs-env-datasource/)，它把环境变量返回给 dashboard，以便展示或作为变量来取数据。

Theia 应用由多个容器组成，它们协同工作。其中一些容器会暴露 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标，但我们希望能更细致地观察正在运行的 AI 模型和资源使用情况，以便帮助客户排查出现的问题。我们正在开发额外的数据源，准备好之后会与社区分享。

> 💡 **译注**：注意这里踩的坑都和「Grafana 是被当作 SaaS 设计的」有关。标准部署里，dashboard 跑在 Grafana 服务端、数据源也在服务端，所以「设备本地有哪些环境变量」既不是数据源也不在浏览器里，只能自己写一个 data source 去读容器环境变量；同理 NTP 在隔离网络里不可用，才需要面板专门显示浏览器与设备之间的钟差。把 Grafana 当应用框架用，这类「平台假设」就是主要成本。

## 下一步

Theiascope™ 技术以及基于 Grafana 平台的 Theia 应用，已在 University of Michigan、Idaho National Laboratory 和 Argonne National Laboratory 的生产环境中成功验证。Grafana 的简洁性让用户能在几分钟内就自如地做实验。

Theia 原型设计完成后，应用只用了不到两个月就做出来——这也正是一个 Grafana 最小可用产品（MVP）应用插件的大致周期。我们会继续添加新特性，从 MVP 走向功能完整的平台，以便与传统的科学数据分析桌面应用竞争。

## 致谢

我们 Theia 的同事想感谢 University of Michigan-Ann Arbor、Idaho National Laboratory 和 Argonne National Laboratory 的员工与人员在现场访问和技术演示期间对我们的接待。特别感谢 Idaho National Laboratory 的 Lingfeng He 和 Laura Hawkins、Argonne National Laboratory 的 Wei-Ying Chen，以及 University of Michigan 的 Priyam Patki 和 Kai Sun，他们与我们合作在他们的电子显微镜上运行 Theiascope™ 技术，并给了我们大量用户反馈。我们还要感谢 University of Michigan-Ann Arbor 的 [NOME Lab](http://www.nomelab.com) 研究组的研究生 Kesley Green 和 Robert Renfrow，他们在 Argonne National Laboratory 现场访问期间帮助完成了电子显微镜实验。

本材料基于美国能源部科学办公室核能办公室 Award Number DE-SC0021936 支持的工作。

*想了解更多关于 Theia 的信息，可以看 [Field 和 Volkov 在 GrafanaCONline 2022 的分享](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)，时间是 6 月 15 日。*

*了解 GrafanaCONline 2022 的所有活动——并免费注册！——[点这里](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **把 Grafana 当应用框架，而不是看板工具**：data source 承载业务逻辑、panel 承载交互，这套插件模型足以支撑一台显微镜的操作台。
- **合并界面的收益很实际**：实验时在两个应用之间切换是真实的认知负担，迁进 Grafana 之后「看结果」和「做实验」在同一个屏幕。
- **拆成五个面板是关键设计**：每个面板只做一件事，用户按实验需要自由组合，同一套代码能适配不同显微镜与不同实验流程。
- **受限网络决定了架构**：所有社区插件内联打包、不依赖外网，这不是洁癖，而是国立实验室的硬约束。
- **平台假设就是迁移成本**：环境变量、NTP 时间同步这些「本该有」的能力，在边缘场景下都得自己补成插件。
- **两个月出 MVP**，这个数字可以作为评估「用 Grafana 做垂直应用」投入产出的参照点。

一句话概括：当研究设备的操作台被拆成「一个数据源 + 若干面板」，一次点击就能把 AI 分析接进显微镜的实时画面里。
