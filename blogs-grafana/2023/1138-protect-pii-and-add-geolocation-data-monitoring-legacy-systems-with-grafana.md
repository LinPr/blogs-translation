# 保护 PII 并补充地理位置数据：用 Grafana 监控遗留系统

> 原文标题：Protect PII and add geolocation data: Monitoring legacy systems with Grafana
> 原文链接：https://grafana.com/blog/protect-pii-and-add-geolocation-data-monitoring-legacy-systems-with-grafana/
> 发布日期：2023-03-15

---

## 核心要点

- 遗留系统（以 QMailToaster 为例）会生成含 PII 和 IP 地址的纯文本日志，且不会自动脱敏，必须在送入 Grafana Cloud 之前处理。
- 做法是用 Promtail 的 pipeline stages：`replace` 把 IPv4 和邮箱替换成加盐哈希，`geoip` 用 Maxmind GeoLite2 数据库把 IP 解析成国家、城市、ASN。
- 脱敏放在富化之前，先去掉可识别信息、再加上地理标签，这样落进 Loki 的数据既满足 GDPR / CCPA，又具备分析价值。
- GeoIP 解析依赖三件事：下载 GeoLite2-City 的 mmdb 文件、用 regex 把 IP 抽成标签、配置 `geoip` stage 的 `source` 与 `db_type`。
- 用一条 LogQL 按国家聚合计次，配合 geomap 面板就能画出恶意登录的地理热力图。
- 再叠加 Grafana Cloud Synthetic Monitoring 的全球探针，可以为 SMTP、POP3、IMAP 等协议产出 SLO / SLI 指标。

## 导读

遗留系统的日志往往既是最有价值的数据，也是最不敢往外送的数据——里面全是邮箱和 IP。这篇给出了一条完整、可复用的管道：Promtail 先做加盐哈希脱敏，再做 GeoIP 富化，最后用 LogQL + geomap 把「恶意登录来自哪里」画出来，并进一步接上 Synthetic Monitoring 补 SLO / SLI。虽然示例是 QMailToaster，但管道结构对任何输出含 PII 的日志系统都适用。

---

把遗留系统与现代监控工具对接时，经常会遇到麻烦，尤其是当它们生成的日志文件里含有个人可识别信息（PII）和 IP 地址的时候。

幸运的是，[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 本来就是为配合现代可观测性工具和数据源而构建的，因此监控遗留环境同样简单。为了说明这一点，我们将演示如何用 Grafana 监控遗留邮件服务 [QMailToaster](http://wiki.qmailtoaster.com/index.php/Main_Page)，既保护用户隐私，又给日志补上地理位置数据。我们还会更进一步，接入 [Grafana Cloud Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)，为 SRE 提供有价值的 SLO / SLI 指标。

虽然本文的步骤聚焦于这一个特定的遗留服务，但这些摄取与解析数据的技术可以套用到任何会生成含 [PII](https://www.dol.gov/general/ppii) 与 IP 地址日志文件的系统上。最终，这能帮你省下时间、保护用户隐私，并从遗留系统中获得有价值的洞察。

## 为什么必须对遗留系统日志中的 PII 做混淆

在当今的数字环境下，保护用户隐私至关重要。GDPR、CCPA 等法规对组织如何收集、存储和处理用户数据有严格规定。因此，组织必须落实安全措施，确保用户数据的机密性、完整性和可用性。放到遗留系统与现代监控工具的场景里，满足这些法规要求会带来不小的挑战。

像 QMailToaster 这样的遗留系统所生成的日志文件里常有 PII 和 IP 地址。举例来说，QMailToaster 包含 Vpopmail、Spamd、Simscan 和 Dovecot，每一个都会生成与认证、用户管理、垃圾邮件检测、邮件扫描和邮件投递相关的日志。

与现代系统不同，遗留系统通常不会自动混淆 PII 数据。因此，确保 PII 在送往 Grafana Cloud 这类工具之前已被混淆，就显得尤为关键。

除了更好的数据隐私，混淆 PII 并补充地理位置数据还能让收集到的数据更易于分析。把 IP 地址解析成地理信息之后，用户可以轻松了解自己的用户分布在什么位置、在跟哪些地区交互。对于全球化运营、或希望理解用户地理分布的企业来说，这能提供有价值的洞察。

> 💡 **译注**：这里的关键顺序是「先脱敏、后富化」。如果反过来先做 GeoIP 解析再哈希 IP，哈希后的值就再也无法反查地理信息；而如果只脱敏不富化，日志的排障价值又会大打折扣。把 GeoIP 标签（国家、城市、ASN）与哈希后的 IP 一起保留，等于在「不可回溯到人」的前提下保留了「可聚合到地区」的能力，这正是能同时满足合规与分析需求的原因。

## 如何把 QMailToaster 接入 Grafana Cloud

下面几节会走一遍如何用 [Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/?pg=blog&plcmt=body-txt) 把遗留系统的日志摄取进 Grafana Cloud。我们还会创建一个 dashboard，通过解析日志、并补充大洲 / 国家 / 城市等地理位置标签，来展示这些服务的整体健康与状态。

开始之前，先快速看一下各个服务及其生成的日志：

- **Vpopmail：** 一个 POP3/IMAP 服务器，用于存储用户账号。它生成与认证和用户管理相关的日志。
- **Spamd：** 一个垃圾邮件过滤器，用多种技术识别垃圾邮件。它生成与垃圾邮件检测相关的日志。
- **Simscan：** 一个内容过滤器，扫描邮件中的病毒、垃圾邮件及其他恶意内容。它生成与邮件扫描相关的日志。
- **Dovecot：** 一个 POP3/IMAP 服务器，提供邮件账号访问。它生成与认证和邮件投递相关的日志。

接下来深入看如何摄取并解析这些日志。

## 摄取 QMailToaster 日志

为了摄取 QMailToaster 的日志，我们使用 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=blog&plcmt=body-txt)——一个与 Grafana Cloud Logs 配合工作的日志采集与处理器，它也被打包在 Grafana Agent 中。Promtail 能从多种来源抓取日志、施加过滤，并把过滤后的日志发给 Grafana Loki——后者是 Grafana 的开源日志聚合系统，也是 Grafana Cloud Logs 的底座。Grafana Cloud Logs 采用流式处理架构，把日志数据存成一系列流（stream），从而能够实时快速查询与过滤。

日志以纯文本格式存储，每条日志一行。日志条目遵循特定格式，且不同组件之间会有差异。例如，一条来自 SMTP daemon 日志文件的样本可能长这样：

`Feb 22 09:00:03 mx vpopmail[1491701]: vchkpw-smtp: vpopmail user not found john@example.com@:192.168.1.1`

这条日志包含用户登录的信息，包括邮箱地址、尝试登录所用的 IP 地址，以及协议。为了摄取这条日志，我们使用 Promtail，它属于 Grafana Agent 的一部分。

## 混淆个人信息

日志文件可能包含 IP 地址、邮箱地址、主机名等 PII，这些信息或许不适合分享给他人，也可能违反 GDPR 等监管框架。为避免暴露这些信息，我们可以在把日志发送到集中式监控系统之前先做混淆或脱敏。

Promtail 有一个叫作 [pipeline stages](https://grafana.com/docs/loki/latest/clients/promtail/pipelines/?pg=blog&plcmt=body-txt) 的特性，可用于对日志行中的敏感信息做混淆。我们可以用它把 IP 地址和邮箱地址这类敏感信息替换成固定字符串或哈希值。

下面是一个用 Promtail 混淆 IPv4 地址和邮箱地址的示例。

```
pipeline stages:
  pipeline_stages:
    - replace:
        expression: '(\d{1,3}[.]\d{1,3}[.]\d{1,3}[.]\d{1,3})'
        replace: '*IP4*{{ .Value | Hash "salt" }}*'
    - replace:
        expression: '([\w\.=-]+@[\w\.-]+\.[\w]{2,64})'
        replace: '*email*{{ .Value | Hash "salt" }}*'
```

*（说明：我们计划把 GeoLocation 功能放在下一个 Promtail 版本中发布。）*

Promtail 很快会包含一个能把 IP 地址解析成城市、国家、ASN 等地理信息的功能。该功能将使用 Maxmind GeoIP2 数据库，注册一个免费账号即可从 [Maxmind 网站](https://www.maxmind.com/en/home)下载。

要使用这个功能，你需要下载 GeoIP2 数据库，并把它放在 Promtail 可访问的目录中。你还需要配置 regex 解析器，从日志条目中提取 IP 地址，并给该日志条目添加一个带有 IP 地址的标签。最后，你需要配置 GeoIP pipeline stage，让它使用这个含 IP 地址的标签来执行 GeoIP 查询。

下面的配置展示了如何让 Promtail 使用 GeoIP 定位功能：

```
scrape_configs:
- job_name: maillog
  pipeline_stages:
    - regex:
        expression: '(?P\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
    - geoip:
        db: "/mnt/config/GeoLite2-City.mmdb"
        source: "ip"
        db_type: "city"
  static_configs:
  - targets:
      - localhost
    labels:
      geoip_country_name:
      job: maillog
      __path__: /var/log/maillog
```

在这份配置里，我们为邮件日志文件定义了一个 `scrape_config`。我们用 regex 解析器提取日志条目中的 IP 地址，并给该条目添加名为 `ip` 的标签。随后用 `geoip` pipeline stage 对这个 ip 标签执行 GeoIP 查询，并把带位置信息的标签添加到日志条目上。执行这个 `pipeline_stage` 之后，Loki 中就会多出这些额外标签。例如，一个属于维也纳某服务提供商的 IP 地址，解析后会带上国家、城市、ASN 等标签值。

下图展示这条 pipeline 里各个 stage 的处理顺序与新增标签：

![Promtail pipeline：regex 先把 IP 抽成标签，replace 把 IP 与邮箱替换为加盐哈希完成脱敏，geoip 再基于 IP 标签补上地理标签，最终写入 Loki 供 LogQL 查询。](/images/posts/grafana/1138-protect-pii-and-add-geolocation-data-monitoring-legacy-systems-with-grafana/01-pii-pipeline.svg)

## 构建地图面板

借助 `geoip` pipeline stage 添加的标签，我们可以写一条 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 查询，统计一段时间内的尝试次数并按国家汇总。再结合 [geomap 插件](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt)，就能用这些值叠加热力图，可视化出恶意尝试主要来自哪个国家。

```logql
sum by(geoip_country_name) (count_over_time({filename="/var/log/maillog"} |~ `user not found|password fail` | __error__=`` [$__interval]))
```

就是这样。几步之后，你就能监控自己的遗留系统、获得更好的用户洞察，同时确保用户数据安全、公司保持合规。

## 下一步：「完成版」产品

电子邮件对企业和个人都是关键的沟通工具，它的可靠与安全运转至关重要。因此我想快速展示一下，还能用 Grafana Cloud 为遗留系统监控做些什么。

在持续监控这个假想邮件服务的健康与性能的过程中，我决定引入 Grafana Cloud Synthetic Monitoring 来生成 SLO / SLI 指标，并提升 dashboard 对 SRE 的实用价值。

新 dashboard 给出了邮件服务健康状况的整体视图，突出显示 SMTP、SMTPS、POP3、POP3S、IMAP、IMAPS 和 submission 上的任何问题或潜在隐患。借助遍布全球的 Grafana Cloud 合成探针，我们能够监控可用性与延迟，并在问题升级成全面故障之前及时发现。

但这不只是发现问题；我们还希望洞察所遇问题的根因。通过使用 Synthetic Monitoring，我们可以确定恶意登录尝试和垃圾邮件的来源，从而主动采取措施防止其再次发生。

总体而言，Grafana Cloud Synthetic Monitoring 提供的 SLO / SLI 指标，对提升邮件服务的可靠性与安全性极有价值。有了对服务健康和性能的全面视图，我们就能快速有效地采取行动，维持高标准并让用户满意。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- 遗留系统的日志「先脱敏、后富化」是这条管道的核心原则：哈希掉可识别信息，再保留可聚合的地理维度。
- 脱敏用 `replace` stage 配合 `Hash "salt"`：加盐是必要的，否则同一邮箱在全局可枚举的情况下仍可能被反推。
- GeoIP 富化需要三件事同时到位——mmdb 文件、regex 抽出的 IP 标签、以及 `geoip` stage 的 `source` / `db_type` 配置，缺一都不会产出地理标签。
- 分析价值来自聚合而非明细：`sum by(geoip_country_name)` 加 geomap 热力图，回答的是「攻击来自哪个国家」而不是「谁在攻击」。
- 想要 SLO / SLI，就在同一条数据链路上叠加 Synthetic Monitoring 的全球探针，从被动看日志转成主动测量可用性与延迟。
- 文中 GeoIP 功能当时尚未随 Promtail 发布，配置示例属于「即将可用」的写法，落地前需确认版本。
