# Grafana 如何帮助 DIFFERENCE Foundation 可视化医疗数据，抗击一场全球大流行

> 原文标题：How Grafana is helping the DIFFERENCE Foundation visualize medical data in their fight against a global pandemic
> 原文链接：https://grafana.com/blog/how-grafana-is-helping-the-difference-foundation-visualize-medical-data-in-their-fight-against-a-global-pandemic/
> 发布日期：2020-12-15

---

## 核心要点

- 荷兰非营利组织 DIFFERENCE Foundation 把代谢功能障碍视为「最初的全球大流行」——它影响全球近四分之一人口，可引发肥胖、糖尿病等多种疾病。
- 其旗舰项目 Meterbolic 是一间移动血液实验室：订阅者用手机 App 测量并追踪自己的血液激素，无需到实验室，结果很快以易读格式返回。
- 早期可视化用 d3js、Plotly、Julia plots，最终换到 Grafana，决定性理由有两个：开箱即用的登录与用户权限，以及「颜值」。
- Grafana 在 Meterbolic 里的核心用途是把胰岛素、C 肽、葡萄糖、甘油三酯等指标叠在同一张图，并叠加「正常范围」曲线，让受试者自己看懂测量含义。
- 他们用 Grafana 时关掉了 `disable_sanitize_html`，从而能在面板里运行任意代码（如 d3js 原生图表），代价是必须靠防火墙兜底。
- 下一步诉求是让 Grafana 更好地支持「偶发测量」而非连续时间序列：一次食物激发试验的十几次测量属于同一次诊断流程，应共享同一个 `series id_number`。

## 导读

这篇是一个医疗健康领域的落地案例，回答的是「Grafana 能不能用来展示人体的代谢数据，而不只是服务器指标」。结论是能，而且带来了意外的用户价值：把患者的测量曲线与正常范围叠在一张图上，数据就从「一堆数字」变成了「一个能读懂的故事」。读完你会看到他们的完整链路——移动血检设备与可穿戴设备产生离散、低频的数据，Julia 后端负责计算，Grafana 负责呈现与注释——也能看到这套方案的两处真实妥协：为跑 d3js 原生图表而关闭 HTML 净化，以及时间序列模型对「偶发测量」的结构性不适配。

---

[DIFFERENCE Foundation](https://difference.foundation/) 是一家位于荷兰的非营利组织，专注于设计、引导和资助关于代谢功能障碍的高度量化研究。该基金会把代谢功能障碍——它可引发肥胖、糖尿病以及许多其他疾病——视为「最初的全球大流行」，因为它影响着全球近四分之一的人口。

自 2018 年开始工作以来，DIFFERENCE 的主要目标之一就是拿出强有力的证据，说明生活方式因素（例如营养不良）对代谢健康的负面影响。同时，他们也想证明生活方式的改变（比如更健康的饮食与运动）在控制甚至逆转糖尿病这类疾病上的正面作用。

以数据为主导的方法对于引导社会与产业政策至关重要（这是他们的另一个目标），而这个组织正是借助 Grafana 做到这一点的。

Grafana 让人们能够——而且很容易——真正看见自己体内正在发生什么，也帮助临床医生和研究人员更深入地钻取数据，去寻找对抗代谢功能障碍的方法。

## 移动实验室

DIFFERENCE Foundation 的旗舰项目是 [Meterbolic](https://meterbolic.org/)——一间移动血液实验室，个人订阅者可以用智能手机 App 测量并追踪自己的血液激素。它的用户是临床医生、营养师和生物爱好者（biohacker），他们站在纠正这场代谢大流行的最前沿。无需到实验室，血液检测结果会以易读的格式快速送到用户手上。

早期，基金会用 d3js、Plotly 和 Julia plots 来可视化项目收集的数据，但需要一个更好的方案来帮助监控订阅者的健康数据。

「我们需要一个系统，让用户能安全地登录查看自己的数据，能自己编写 dashboard 和 panel，还得能让我们一头扎进各种兔子洞，」基金会创始人之一 Eric Smith 解释说。他的职责是把生物技术与信息技术、群体健康之间的点连起来。

一位同事向 Smith 提到了 Grafana，而他们选择它的一个重大理由很直接：「颜值太高了！」他说。

Grafana 很适合 Meterbolic 项目，因为项目的一部分工作是把特定分子（如 Insulin、C-Peptide、Glucose 和 Triglyceride）的曲线合并到同一张图里。它也帮助受试者轻松理解数据。「我们希望把正常（范围）曲线与受试者的曲线叠在一起，让受试者能简单理解测量值的含义。」

不过，Grafana 的吸引力并不只在好看。

Smith 说，基金会之所以被 Grafana 吸引，是因为它从一开始就易于使用。「Grafana 提供的是一套开箱即用的方案，」他说。「它支持登录与用户安全，而且我们喜欢这一点：开发者与普通用户都能轻松创建 panel 和复杂 dashboard、视图、注释（annotation）以及告警（alert）。」

{{< figure src="/images/posts/grafana/558-how-grafana-is-helping-the-difference-foundation-visualize-medical-data-in-their-fight-against-a-global-pandemic/01-data-flow.svg"
    caption="Meterbolic 的数据链路：血检设备与可穿戴设备产生离散低频测量，App 负责采集与用户隔离，Julia 后端算出代谢响应，Grafana 把曲线与正常范围叠加成受试者能读懂的图。" >}}

数据是离散且低频的：一次测量只有十几个点，因此链路的重心不在吞吐，而在「算得对、画得清、讲得明白」——Julia 负责算，Grafana 负责把结果和正常范围放在同一张图里。

## 血液这回事

Meterbolic 的数据是离散的、低数据量的。它直接来自自家 App，测量的是侧向层析试纸（lateral flow assay）和其他血检设备给出的血液检测结果。

目前，DIFFERENCE 对 Grafana 的核心用法是展示和解读血液中关键激素与分子（如葡萄糖和脂质）的响应。（这类似于把血糖值对 75g 葡萄糖溶液的响应画成曲线——几十年来这是一种标准临床检测。）

*Meterbolic dashboard*

「我们把这些标志物的值画成单指标图和混合图，从餐前开始，在之后的数小时里按间隔取值，」Smith 解释说。

这个 App 也用 dashboard 来画可穿戴设备的数据，比如连续血糖监测仪（continuous glucose monitor）。

「用户喜欢这些图色彩丰富、有现代感的 3D 外观，」Smith 说。「但最重要的是，它们之所以有用，是因为它们能向受试者或患者『讲一个故事』。」

最受欢迎的图是多分子的餐后响应曲线，以及 D3 Gauge——后者也出现在基金会的 App 里。

Smith 还指出，使用 Grafana 的「一大优势」是团队可以在[关闭 sanitize 设置](/docs/grafana/latest/administration/configuration/?pg=how-grafana-is-helping-the-difference-foundation-visualize-medical-data-in-their-fight-against-a-global-pandemic&plcmt=in-text#disable_sanitize_html)的情况下运行任意代码，这让他们「能在面板里做任何在 iframe 或浏览器里能做的事。我是从 Grafana 创始人 Torkel Ödegaard 的一篇帖子里学到的。」*[注：因为这不安全，只有在有防火墙的前提下才建议这么做。]*

他说，最近团队一直在写插件，「这样我们就能优雅地支持 d3js 之类的原生图表」。

Meterbolic 使用 Julia 语言做后端数据处理。「我们把计算结果回填成注释，标注到图上。」

基金会的管理层与 Grafana 维护者、Grafana 社区的互动体验非常好。「核心团队在为我们这个用例排优先级时非常响应、非常支持，」Smith 说。「最近我们在论坛上提了 issue，全局模板变量（global templating variables）的改进就被加速了，随后一个 bug 也很快修掉了。」

> 💡 **译注**：`disable_sanitize_html` 是 Grafana 配置里一个开关，关掉它意味着面板里注入的 HTML/JS 不再被过滤——这正是他们能塞进 d3js 原生图表的原因，也是它危险的原因：任何能编辑 dashboard 的人，理论上都能在该 dashboard 的查看者浏览器里执行脚本。所以他们补了一句「只在有防火墙时这么做」。这体现了 Grafana 的一个长期张力：插件与可视化扩展性越强，安全边界就越依赖部署方的网络隔离，而不是应用本身。

## 有健康意识的 observability

展望未来，Smith 希望 Grafana 能被更多地用在健康与康养行业。「我们希望与核心团队合作，让 Grafana 成为 observability 的零号地点（ground zero）。」

同时，Smith 希望 Grafana 的版本里能包含更多支持健康数据独特需求的工具。「在健康领域，测量是偶发的，不是连续的，」他解释说。

当某人做一次食物激发试验（food challenge，即在进食前后各做一次血检以评估代谢功能）时，临床医生会在数小时内通过大约十几次血液或其他体液的测量来评估患者的响应。这些数据构成一次完整的诊断过程，而这一次系列中的每次测量都会拥有相同的 `series id_number`。

「因此，可视化并不总是适合时间序列的做法，」Smith 说。「重要的是为每一次发作（episode）或每一组测量，在它们各自的时间线上给出独立的可视化。」

他说，他希望 Grafana 迈出的「最重要的一步」是从它基于时间序列的底座扩展出去，更便利地支持这类序列，并把它们——或它们的索引——展示在用户或临床医生的 dashboard 上。

## 用 Grafana 变得健康

今年，基金会的工作有了新的紧迫性：肥胖和/或糖尿病患者在感染 COVID-19 后发展为重症的风险更高。这一关联让 COVID-19 研究与 DIFFERENCE Foundation 格外相关。（该基金会的美国分支正在筹建中。）

基金会的未来计划包括整合 COVID 抗原与抗体检测，并把传染性数据与易感性的代谢数据结合起来。

「我们还在研究并开发对代谢响应曲线更深入的解读，借助新的生理学洞见和有意思的数学，」Smith 说。

---

## 总结

- **Grafana 的价值在「让人看懂」而非「存数据」**：把患者曲线与正常范围叠加，是把测量值转成可行动信息的关键一步，也是他们选型时「颜值」背后的实质。
- **选型理由是可运维性**：内置登录、用户安全、panel/annotation/alert 全套开箱可用，让一个非基础设施团队不必自建前端就能交付。
- **扩展性换安全**：关闭 `disable_sanitize_html` 才能在面板里跑 d3js 原生图表，但这必须用防火墙隔离兜底，不能当作默认做法。
- **时间序列模型是真实边界**：健康数据的「偶发、成组、同属一次诊断」与连续采样模型不匹配，需要按 episode 分组展示，这是他们最想推动的改进。
- 一句话：这是一个把 Grafana 从「服务器仪表盘」用到「人体仪表盘」的案例，也顺带暴露了时序数据模型在临床场景下的局限。
