# 认识 AWS CloudWatch 集成：Grafana Cloud 第一个全托管集成

> 原文标题：Introducing the AWS CloudWatch integration, Grafana Cloud’s first fully managed integration
> 原文链接：https://grafana.com/blog/grafana-aws-cloudwatch-integration/
> 发布日期：2021-11-18

---

## 核心要点

- Grafana Cloud 推出 AWS CloudWatch 指标集成，是第一个「全托管」集成：抓取与存储都由 Grafana 代劳，用户不必自己跑 Grafana Agent 或任何 exporter。
- 与 CloudWatch 插件的关键差异是数据是否落地：插件每次查询都直连 CloudWatch API、不存数据；集成用开源 exporter 持续拉取并以 Prometheus 格式存储，后续查询不再产生额外费用。
- 因为数据以 Prometheus 格式存储，查询改用 PromQL，可以直接写 `aws_ec2_cpuutilization_maximum{region="eu-west-2", scrape_job="myEC2Job"}` 这类表达式；插件则提供自己的查询界面，无需写表达式。
- 授权走 AWS 账号委派（assume role），不用共享 access key 和 secret key；配置可用 CloudFormation、Terraform 或手工完成。
- 一个 job 可指定要采集的服务、区域和 AWS 账号，支持多个账号分 job 组织数据，并靠标签自动发现（tag auto discovery）覆盖已打标签的所有资源。
- 随集成预置 EC2、EBS、S3、Lambda、RDS 五套仪表盘，安装即可看数据。

## 导读

这篇文章回答的是「CloudWatch 已经有插件了，为什么还要一个集成」。差别在于数据归属：插件是每次查询都回源 CloudWatch，集成则把指标持续拉进 Grafana Cloud 存成 Prometheus 格式，于是查询变快、能写 PromQL、能配告警，而且不必自己运维采集端。文章给出了完整的开通流程——建 job、用 AWS 账号委派授权、选服务、开始抓取——以及配套的五套仪表盘。读完你能判断该用插件还是集成，并知道开通时要准备什么。

---

在 Grafana Labs，我们一直在构建集成，让你不管选用哪些工具或软件，都能比以往更容易地观测自己的系统。

今天我们要聊聊 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 里最新可用的集成：[AWS CloudWatch](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-cloudwatch/?pg=blog&plcmt=in-text) 指标集成。它是我们第一个全托管集成，能让你简单地把数据接入 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 并做可视化。

## AWS CloudWatch：插件与集成的区别

AWS CloudWatch 是监控你在云上预置的资源、理解其用量、利用率和性能的强大工具。事实上，CloudWatch 是如此重要的 AWS 服务监控工具，以至于它早已是 Grafana 最受欢迎的核心数据源插件之一。

有了 CloudWatch 集成，你现在只需点几下，就能快速轻松地把 AWS 指标导出到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。

要判断集成还是插件更贴合你的场景，关键是理解两者的差异：

- **插件**让你直接从 CloudWatch API 查询指标和日志，但它不存储任何数据，所以每次查询都靠向 CloudWatch 实时请求来解析。
- **集成**则利用一个开源 exporter 持续拉取 CloudWatch 指标，并以 Prometheus 格式存储，供你之后再查询，且不产生额外费用。
- 由于集成把指标存成 Prometheus 格式，查询就交给强大的 Prometheus 查询语言（[PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)），你可以直接写 `aws_ec2_cpuutilization_maximum{region="eu-west-2", scrape_job="myEC2Job"}` 这类熟悉的表达式。相比之下，插件自带一套查询界面来过滤指标和日志，因此不需要你写查询表达式。

下图对比两条查询路径的差异：

![插件路径每次查询都回源 CloudWatch API 且不落数据；集成路径由开源 exporter 持续拉取并写入 Grafana Cloud 的 Prometheus 存储，之后的查询与告警都在本地完成。](/images/posts/grafana/794-grafana-aws-cloudwatch-integration/01-plugin-vs-integration.svg)

用 CloudWatch 指标集成，你不需要自己运行 [Grafana Agent](https://github.com/grafana/agent) 或某个特定 exporter。你只需通过 AWS 账号委派，授权 Grafana 去抓取你的 CloudWatch 指标。（这是什么、怎么设置，下面会讲！）除存储数据外，指标采集（抓取）也一并被接管，进一步降低运维复杂度。

把指标导出到 Grafana Cloud 本身就非常有用，但这只是故事的一半。和所有集成一样，我们打包了一批预置仪表盘，安装完成后你可以立刻开始可视化你的服务、讲出你的可观测性故事。

## 设置 AWS CloudWatch 集成

我们快速走一遍安装流程，看看这个集成怎么工作。

在 Grafana Cloud 的引导菜单里进入 Integrations Management 视图，选择 CloudWatch Metrics 集成。

在集成里，你可以创建任意数量的「job」——一组配置，规定从哪些服务、哪些区域、哪个 AWS 账号采集。这样你可以把数据按 job 逻辑切分，并抓取任意数量的 AWS 账号，把数据组织得更好。

创建 job 的过程中，Grafana 需要被授予访问你账号里 CloudWatch 数据的权限。为此我们使用 AWS 账号委派，它让 Grafana 能扮演一个只能访问你 CloudWatch 数据的角色，而无需共享 access key 和 secret key。（想深入了解其原理，可以看[这份文档](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_cross-account-with-roles.html)。）

要配置账号委派，你可以使用我们提供的任一基础设施即代码方案：CloudFormation 和 Terraform。我们建议选那个能融入你现有环境的，因为它们不仅把流程自动化，还让你能追踪所创建的资源。不过，如果你不想用 CloudFormation 或 Terraform，直接选「手动」，它会给出如何手工配置账号委派的细节。

完成后，记得测试连接，确认一切配置正确！

给 job 起个名字，然后从可用服务中选择要开始抓取的对象。所选服务中所有打了标签的资源，都会通过标签自动发现被自动抓取。

最后点击 Create 提交抓取 job。此时 Grafana 就会开始把你的 CloudWatch 指标导入 Prometheus。

> 💡 **译注**：这里「账号委派」指的是 IAM 的跨账号角色扮演：你在自己的 AWS 账号里建一个信任 Grafana 账号的角色，Grafana 用它自己的凭证去 `sts:AssumeRole` 换到临时凭证，再调 CloudWatch 的 `GetMetricData`。好处是长期凭证不出你的账号、权限可以被这个角色精确限定在 CloudWatch 只读，而且随时吊销角色即可切断访问。这也解释了为什么流程要求你「测试连接」——它会实际尝试扮演该角色，任何信任策略或外部 ID 配错都会在这一步暴露。

## 观测 AWS CloudWatch

配置好一个 job 后，也会有若干仪表盘被安装，让你能立刻查看正在被抓取的数据。

### EC2

可视化你的 EC2 实例，快速查看 CPU 利用率、网络流量、磁盘性能和系统检查等关键指标。

### EBS

监控 Elastic Block Storage 卷，快速了解其吞吐和带宽。

### S3

S3 仪表盘让你监控对象存储桶，跟踪其大小、数据量和对象数量。

在这里，你还能查看请求类指标，比如延迟和错误率。

### Lambda

通过查看关键的 RED 指标——调用次数、错误数和请求时长——来跟踪你的 Lambda 函数。

### RDS

通过可视化 CPU 利用率、连接数以及磁盘吞吐、IOPS 和可用性等关键指标，监控你的 RDS 实例健康度。

## 结论

希望这些仪表盘对监控你的 AWS 资源有帮助，但这只是开始！由于指标存储在你自己（托管）的 Prometheus 实例中，它们随时可用，你可以继续探索、构建更多可视化，并配置告警，确保在出问题时第一时间知道。

我们认为这个最新集成会让监控 AWS 服务变得更简单，不必再担心额外的运维复杂度——而这一切只需几个简单步骤。

更多细节，请查看我们的[文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-cloudwatch/?pg=blog&plcmt=in-text)，或观看我们在 ObservabilityCON 2021 上关于 Grafana 30 多个集成的[分享](https://grafana.com/go/observabilitycon/2021/metrics-solutions/?pg=blog&plcmt=in-text)，其中就包括 [AWS CloudWatch](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-cloudwatch/?pg=blog&plcmt=in-text)、[Kubernetes](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=grafana-aws-cloudwatch-integration&plcmt=in-text) 和 [Datadog](https://grafana.com/solutions/datadog/visualize/?pg=grafana-aws-cloudwatch-integration&plcmt=in-text)。

或者你也可以直接在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 里试一试 AWS CloudWatch 指标集成——这是上手指标、日志、链路和仪表盘最省事的方式。（想了解我们慷慨的永久免费额度和覆盖各种场景的方案，[现在就注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！）

未来我们会继续增加更多 AWS CloudWatch 服务和数据类型。同时，欢迎到 Grafana 社区 Slack 的 #integrations 频道分享你的想法和反馈。

---

## 总结

- **选择依据是「你要的是当下查看，还是长期留存」**：只想临时看一眼 CloudWatch 里的指标和日志，插件够用；需要历史数据、PromQL 查询、告警和看板复用时，才值得上集成。
- **集成托管掉的是采集与存储，不是配置责任**：Grafana 替你跑 exporter 和存储，但 job 的服务/区域切分、标签设计、保留策略仍由你决定，标签打得乱会直接体现在指标基数上。
- **账号委派比长期密钥更该是默认选项**：跨账号 assume role 让凭证不落地、权限可收窄、可随时吊销，这是接入 AWS 时的安全基线。
- **容易踩的坑**：忘记测试连接就提交 job，导致抓取静默失败；以及只给部分资源打标签，误以为「全部资源都在采集」而实际只覆盖了已打标签的那些。
- 五套预置仪表盘只是起点，数据已在 Prometheus 里，后续的可视化与告警需要你自己按服务继续搭。
