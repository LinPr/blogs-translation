# 如何用 Grafana Cloud 大规模落地合成监控

> 原文标题：How to set up synthetic monitoring at scale with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud/
> 发布日期：2021-07-16

---

## 核心要点

- 单元测试与集成测试只能验证单个功能，合成监控（synthetic monitoring）补的是「模拟真实用户从外部访问」这一层，能在用户投诉前发现性能退化。
- 四类主要检查覆盖：应用级端到端（E2E）可用性、服务级可用性、地域性瓶颈、基础设施级可用性，Grofers 工程师称这组指标可直接用于定义围绕可用性与性能的 SLA。
- Grafana Cloud 的合成监控插件只按存储的指标计费，指标落在托管的 Prometheus 与 Loki 上，成本随用量而非探针数量增长。
- 整套配置在 Grafana 门户里点选完成，不需要终端、不需要写代码，官方演示的搭建时间是 5 分钟。
- 对跨多个国家部署的应用价值最大：同一份代码在不同地域可能因架构差异而局部故障，只有从各地发起的探针能定位这种「只在某地坏」的问题。

## 导读

这篇文章回答的是一个很具体的问题：应用已经在跑测试了，为什么还需要合成监控？答案是测试验证的是「代码对不对」，而合成监控验证的是「用户此刻能不能用」——它从外部模拟真实请求，把 DNS、TLS、CDN、地域路由这些不在代码里的环节也纳进来。文中 Grofers 工程师 Yashvardhan Kukreja 在 GrafanaCONline 2021 的分享里拆解了四类检查各自负责什么、为什么它们能直接当作 SLA 的 SLI，以及为什么大规模跨国部署时这类检查是必需品。读完你能判断自己的场景该不该引入合成监控、该配哪几类检查，以及 Grafana Cloud 这套方案的计费口径和上手成本。

---

单元测试和集成测试能让你看清一个应用的各个单项功能，但 Grofers 的软件开发工程师 Yashvardhan Kukreja 说：「有时候你需要某种监控或测试机制，它同时还要模拟用户的行为，来测试这个应用在真实世界里的真实用户面前会怎么工作、看起来是什么样。」

这正是[合成监控](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud&plcmt=in-text)的用武之地。合成监控让你从用户的视角监控系统，并主动改善性能。

在 GrafanaCONline 2021 上，Kukreja 展示了[在 Grafana Cloud 中使用合成监控插件的诸多好处](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=blog&plcmt=in-text)：既能拿到部署在全球各地的大规模应用的深度洞察，又能轻松搭出 dashboard。

主要的[合成监控检查](https://grafana.com/blog/2021/01/27/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/?pg=how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud&plcmt=in-text)（本质上是一组高层 API 检查）关注四个方面：应用级端到端（E2E）可用性、服务级可用性、地域性瓶颈，以及你所使用技术的设施级可用性。Kukreja 解释说：「这些合成监控检查合在一起，构成了一组极好的指标和服务级指标（SLI），可以用来定义围绕可用性与性能的 SLA。」

对于跨多个国家大规模运行的应用，合成监控尤为关键。Kukreja 说：「你的代码在整个应用里可能是一样的，但可能存在某些架构层面的问题，导致应用在美国出现故障或性能变差，而在印度却没有——举例来说。在这种场景下，正是这些合成监控检查向系统管理员发出告警，让他们去排查这些问题。」

> 💡 **译注**：这里的关键在于「从外部看」和「从内部看」的差别。应用自己上报的指标（QPS、错误率、P99 延迟）都是「服务觉得自己怎么样」，探针看到的是「用户实际经历了什么」——两者之间隔着 DNS 解析、TLS 握手、CDN 回源、地域路由、运营商链路。一次只在某个国家复现的故障，内部指标的曲线往往完全正常，因为服务本身确实没出错，是到达服务的路径出了问题。这也是为什么 Kukreja 说这些检查能直接当 SLI 用：它测的是用户可感知的结果，而不是组件自身的健康度。

市面上的有效工具很多，但 Kukreja 认为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud&plcmt=in-text) 里的合成监控插件是最好的。首先，Grafana Cloud 性价比高，对用户同时提供免费版和付费版套餐。（[在这里注册 Grafana Cloud 免费试用](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。）

「用了合成监控插件，你只为被存储的那些指标付费，」Kukreja 解释说，他也是 Grafana Labs 技术的长期用户。「在幕后，指标由 Grafana 托管的 [Prometheus](https://grafana.com/go/hosted-prometheus-monitoring/?pg=how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud&plcmt=in-text) 和 [Loki](https://grafana.com/oss/loki/?pg=how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud&plcmt=in-text) 存储，而这两者本身也非常划算。」

但毫无疑问，「Grafana Cloud 合成监控插件最大、最酷的一点是，你可以在五分钟内把整套东西搭起来，」Kukreja 说，他还用现场 demo 印证了自己的说法。「不需要终端，也不需要写代码来配置合成监控检查。只要打开 Grafana 门户，安装插件，然后配置检查就行了。」

Kukreja 说，最终你省下的不只是时间。「它还会自动给你一个非常出色的 dashboard，你可以用它来可视化，并从相当整体的视角获得关于合成监控检查的极佳洞察。」

*想进一步了解合成监控，并观看 Kukreja 的 5 分钟 demo，请[在这里观看完整场次](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=blog&plcmt=in-text)。GrafanaCONline 2021 的所有场次现在都可以点播。*

---

## 总结

- **补的是测试的盲区，不是测试的替代品**：单元测试和集成测试验证代码逻辑，合成监控验证「用户此刻从外部能否正常访问」，两者覆盖的故障面几乎不重叠。
- **四类检查对应四种故障模式**：应用级 E2E 看整体可用性，服务级看单个依赖是否退化，地域性看「只在某地坏」，基础设施级看底层技术栈的健康度。选检查时按你想回答的问题来挑，不要四类全配一遍再说。
- **跨国部署才真正体现价值**：单一地域的应用，内部指标基本够用；一旦同一份代码跑在多个区域，架构差异导致的局部故障只能靠各地探针发现。
- **成本口径是按存储的指标算**：探针发起的请求次数不等于账单，落地成 Prometheus 序列的指标才是。检查配得太密、维度（instance、job、地域）加得太多，都会推高活跃序列数。
- **5 分钟搭完的前提是接受它的默认形态**：探针位置、检查类型、dashboard 都是插件预置好的；要做多步骤登录流程、自定义断言这类复杂场景，仍然需要写 check 脚本。
