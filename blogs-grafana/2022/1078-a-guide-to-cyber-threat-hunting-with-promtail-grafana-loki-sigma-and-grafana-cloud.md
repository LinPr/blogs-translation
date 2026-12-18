# 用 Promtail、Grafana Loki、Sigma 和 Grafana Cloud 搭建威胁狩猎流程

> 原文标题：A guide to cyber threat hunting with Promtail, Grafana Loki, Sigma, and Grafana Cloud
> 原文链接：https://grafana.com/blog/a-guide-to-cyber-threat-hunting-with-promtail-grafana-loki-sigma-and-grafana-cloud/
> 发布日期：2022-12-16

---

## 核心要点

- 威胁狩猎的瓶颈不在采集而在**检测逻辑的复用**：Sigma 用统一的 YAML 描述「什么日志算可疑」，`pySigma-backend-loki` 负责把它翻译成 LogQL，一条规则可跨组织共享。
- 完整链路只需四个环节：Sysmon 产生 Windows 事件 → Promtail 用 `windows_events` 采集 → Loki 存储 → Grafana Explore 用 LogQL 检索；文中全部命令可直接复现。
- 转换命令固定为 `sigma convert -t loki -p sysmon -p loki_promtail_sysmon <rule.yml>`，两个 `-p` 负责把 Sigma 字段名映射成 Promtail 实际打出的字段，缺一不可。
- `sigma list targets` 的输出表里，Loki 是少数**不需要 processing pipeline** 的目标（与 Splunk、Elasticsearch 不同），因为把 JSON 事件拍平成字段的工作由 LogQL 的 `json` / `logfmt` 阶段完成。
- 验证规则是否真的生效，用 `attrib +s .\Downloads\fake_path\non_existing_file.exe` 触发一条 Sysmon 事件即可——指向不存在的路径同样会被记录。

## 导读

安全团队想回答的问题很具体：我的系统有没有被蓄意攻击？日志里其实有这个答案，但难点在于「哪些日志模式值得怀疑」这件事本身需要沉淀和共享。Sigma 就是为此而生的开放规则格式，社区维护着覆盖 Windows、Linux、macOS 的庞大规则库。这篇文章是官方给出的端到端演练：从装 Sysmon、配 Promtail 采集 Windows 事件日志，到用 sigma-cli 把一条具体规则转成 LogQL 并在 Grafana Cloud 里跑出结果，每一步都有可粘贴的命令。读完你可以照着搭出一条最小可用的威胁狩猎链路，并理解转换器里 pipeline 参数为什么重要。

---

事实是：Grafana Labs 的安全运营（Security Operations）团队*非常*喜欢日志。

日志是可观测性的关键支柱之一，原因很多——它们塞满了细节，能在出问题时帮我们诊断「为什么」。当这些信息与一连串倒霉事无关，而是与一个试图伤害我们的对手有关时，这一点尤其成立。这种情况下，日志能救场，帮我们回答一个（更让人不安的）问题：我的系统是否已经被蓄意攻击攻陷？

然而，在日志里搜索[失陷指标](https://en.wikipedia.org/wiki/Indicator_of_compromise)（IOC）并不是件轻松的事。新的[战术、技术与过程](https://azeria-labs.com/tactics-techniques-and-procedures-ttps/)（TTP）不断涌现，攻击者也往往刻意隐藏自己的活动。

有一个项目专门帮助安全团队识别可疑甚至恶意活动，那就是[开源的 Sigma 项目](https://github.com/SigmaHQ/Sigma)。Sigma 是一种通用的结构化格式，用来共享「如何在日志文件中识别这类活动」的方法。用他们自己的话说：Sigma 之于日志文件，就像 [Snort](https://www.snort.org/) 之于网络流量、[YARA](https://virustotal.github.io/yara/) 之于文件。热情的 Sigma 社区持续创建并扩充着一个[庞大的规则库](https://github.com/SigmaHQ/sigma/tree/master/rules)，覆盖 Windows、Linux、MacOS 以及许多其他产品。

但 Sigma 规则不能直接用来查询你的日志。要做到这一点，你需要一个翻译器——用 Sigma 的话说是一个后端库——来把 Sigma 规则转换成对应的查询语言，例如 [Grafana Loki 的 LogQL](https://grafana.com/docs/loki/latest/logql/log_queries/)。

这正是我们安全团队一直在做的事。在 [pySigma 项目](https://github.com/SigmaHQ/pySigma)的基础上，我们构建了 [pySigma Grafana Loki 后端](https://github.com/grafana/pySigma-backend-loki/)，它接收你关心的 Sigma 规则，产出可以直接用来在你的基础设施和服务上查找可疑活动的 LogQL 查询。

那么，该如何开始用日志搜索入侵行为？首先，你得确保正确的日志正被送进 [Grafana Loki](https://grafana.com/oss/loki/)。大多数 Sigma 规则针对的是 [Windows 日志数据](https://github.com/SigmaHQ/sigma/tree/master/rules/windows)，所以我们下面会一步步演示：如何用 Sysmon 产生日志数据、用 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/) 采集数据、把数据存进 Loki，再用 Sigma 规则在 [Grafana Cloud](https://grafana.com/products/cloud/) 中查询它们。

下图是这条链路的全貌：

![Sysmon 把 Windows 事件写入事件日志，Promtail 以 eventlog 方式读取并通过 push API 送进 Loki，最后在 Explore 里用 LogQL 检索。](/images/posts/grafana/1078-a-guide-to-cyber-threat-hunting-with-promtail-grafana-loki-sigma-and-grafana-cloud/01-threat-hunt-pipeline.svg)

### 日志组件安装与配置

首先，你至少需要一台能产生有用日志数据的 Windows 设备。[Sysmon 项目](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon)在这个场景里被普遍使用，而且当它搭配一份强力的配置时尤为有效，比如[这个项目](https://github.com/SwiftOnSecurity/sysmon-config)，由大家最喜欢的 Twitter 名人 [SwiftOnSecurity](https://twitter.com/SwiftOnSecurity/) 维护（和 Taylor 没关系……我们猜）。

下载 [Sysmon](https://download.sysinternals.com/files/Sysmon.zip) 和[配置文件](https://raw.githubusercontent.com/SwiftOnSecurity/sysmon-config/master/sysmonconfig-export.xml)，把 Sysmon 安装包解压到一个合适的位置，并把配置文件移到同一目录。然后就可以在管理员终端里执行下面的命令来安装 Sysmon 服务。（如果你的 Windows 设备还是 32 位，请使用 `Sysmon.exe`！）接受 Sysmon 的条款之后，它会建立一个常驻的 Sysmon 服务，并使用你指定的配置。

```
> cd path\to\Sysmon\folder\
> .\Sysmon64.exe -i .\sysmonconfig-export.xml

System Monitor v14.12 - System activity monitor
...
Sysmon64 started.
```

装好 Sysmon 后，打开 [Windows 事件查看器](https://learn.microsoft.com/en-us/shows/inside/event-viewer)就能快速确认事件已经在被记录。在左侧的树里依次进入 Applications and Services Logs > Microsoft > Windows > Sysmon > Operational，你应该能看到相关的 Sysmon 事件已经出现在日志中。

## 聚合层的设置、安装与配置

到这里，日志数据已经在 Windows 上产生并落盘了。接下来要把这些数据送进 Grafana Loki。

本文我们用 Promtail 把数据传到 Grafana Cloud，当然也可以用自托管的 Grafana 和 Loki 实例做到同样的事。如果你还没有 Grafana Cloud 实例，可以[创建一个免费账号](https://grafana.com/auth/sign-up/create-user/)，按（很简单的）步骤搭好自己的 Grafana 栈。

Grafana 和 Loki 跑起来之后，需要安装并配置 Promtail，让它能把采集到的数据安全地写进 Loki。安装 Promtail 相对简单：从 [Loki 的 GitHub 仓库](https://github.com/grafana/loki/releases)下载最新版本。在[最新 release](https://github.com/grafana/loki/releases/tag/v2.7.1) 页面展开 **Assets** 列表，下载对应版本的 Promtail（我们用的是最新 2.7.1 release 里的 [promtail-windows-amd64.exe.zip](https://github.com/grafana/loki/releases/download/v2.7.1/promtail-windows-amd64.exe.zip)）。把下载的压缩包解压到你选定的目录即可。

至于 Promtail 的配置，Grafana Cloud 可以[自动生成一份模板配置文件](https://grafana.com/docs/grafana-cloud/data-configuration/logs/collect-logs-with-promtail/)。在你的 Grafana Cloud 实例里，点击左侧菜单的 **Integrations and Connections** 闪电图标，再点页面顶部的 **Custom data** 按钮，然后从下方选项中选择 **Hosted logs**。为 API key 取个名字并点击 **Create API key**，一份示例 `config.yaml` 会立刻出现，内容大致如下：

```yaml
server:
    http_listen_port: 0
    grpc_listen_port: 0

positions:
    filename: /tmp/positions.yaml

client:
    url: https://$API_user:$API_key@logs-prod-008.grafana.net/api/prom/push

scrape_configs:
    - job_name: system
      static_configs:
          - targets:
                - localhost
            labels:
                job: varlogs
                __path__: /var/log/*.log
```

把生成的文本复制保存为 `config.yaml`，放在你解压 Promtail 的同一个目录里。你大概已经注意到，这份模板里包含的是采集 Linux 日志的配置，所以下一步就是把它改成采集 Windows Sysmon 数据。用你喜欢的文本编辑器，把从 `scrape_configs:` 开始的内容替换成下面这段 YAML：

```yaml
scrape_configs:
    - job_name: windows
      windows_events:
          use_incoming_timestamp: false
          bookmark_path: "./bookmark.xml"
          eventlog_name: "Microsoft-Windows-Sysmon/Operational"
          labels:
              job: windows
```

这样 Promtail 的配置就准备好了。在解压 Promtail 的目录里打开一个管理员终端，用下面的命令启动它：

```
> & .\promtail-windows-amd64.exe '-config.file' '.\config.yaml'
```

假设一切顺利，稍等片刻你应该会看到终端输出，结尾类似这样：

```
level=info ts= caller=main.go:171 msg="Starting Promtail" version="(version=HEAD-1b627d8, branch=HEAD, revision=1b627d880)"
level=warn ts= caller=promtail.go:220 msg="enable watchConfig"
```

让这个 Promtail 进程保持运行，并做几个动作来产生一些日志数据（比如打开一两个网页，或者在另一个终端里跑几条命令），然后回到 Grafana Cloud 实例验证日志数据是否到达：

- 进入 **Explore** 页面（左侧菜单里的指南针图标）
- 在左上角的下拉菜单中选择对应的 Loki 实例（名字形如 **grafanacloud-$instance_name-logs**）
- 用 **Label filters** 下拉菜单构造一个查询：`job` 标签等于 **windows**
- 点击右上角的 **Run query** 按钮

如果一切正常，很快你就能看到以 JSON 编码的 Windows Sysmon 日志数据。

## 用 Sigma 搜索 Grafana Loki

到这一步，Windows Sysmon 日志已经在产生、Grafana 栈已经就绪、事件数据也进了 Loki。现在可以开始搜索这些日志了。

要把 Sigma 规则转换成 Loki 查询，你需要安装 Python 和 Git，然后用它们安装 sigma-cli。接着下载你关心的 Sigma 规则，用 sigma-cli 转换其中一条，再到 Loki 里执行搜索，验证它确实能用。

首先，确认你装的是较新版本的 [Python](https://www.python.org/downloads/)（3.8 或更高）和 [Git](https://gitforwindows.org/)，并把两者都加入 PATH，方便后续步骤直接调用。如果你现在才安装它们，之后可能需要新开一个终端让 PATH 生效；而首次安装 Python 有时需要完整重启才能正常工作。

Python 和 Git 都装好后，用下面的命令安装带 Loki 支持的 sigma-cli：

```
> pip install git+https://github.com/grafana/sigma-cli.git
```

验证是否成功，可以执行下面的命令查看 sigma 能转换成哪些格式：

`> sigma list targets`

| 标识符 | 目标查询语言 | 是否需要 processing pipeline |
| --- | --- | --- |
| splunk | Splunk | 是 |
| insightidr | Rapid7 InsightIDR | 否 |
| qradar | IBM QRadar | 否 |
| elasticsearch | Elasticsearch Lucene | 是 |
| opensearch | OpenSearch Lucene | 是 |
| loki | Grafana Loki | 否 |

如果一切顺利，你应该能在表格最后一行看到 Loki。

现在有了 sigma-cli，还需要一些规则来转换。最大的公开 Sigma 规则库由 SigmaHQ 社区维护在 GitHub 上，可以用 Git 下载：

```
> git clone https://github.com/SigmaHQ/sigma.git
```

本文只演示如何把[一条具体的 Sigma 规则](https://github.com/SigmaHQ/sigma/blob/master/rules/windows/process_creation/proc_creation_win_attrib_system_susp_paths.yml)（针对 `attrib` 命令的可疑用法——攻击者可能借此在关键目录里隐藏文件）转换成 Loki 查询，并在 Sysmon 日志数据里找到相关记录：

```
> sigma convert -t loki -p sysmon -p loki_promtail_sysmon sigma\rules\windows\process_creation\proc_creation_win_attrib_system_susp_paths.yml
Parsing Sigma rules  [####################################]  100%
{job=~"eventlog|winlog|windows|fluentbit.*"}
| json | label_format Message=`{{ .message | replace "\\" "\\\\" | replace "\"" "\\\"" }}`
| line_format `{{ regexReplaceAll "([^:]+): ?((?:[^\\r]*|$))(\r\n|$)" .Message "${1}=\"${2}\" "}}`
| logfmt | event_id=1 and (Image=~`(?i).*\\attrib\.exe` or OriginalFileName=`ATTRIB.EXE`) and CommandLine=~`(?i).*\ \+s.*` and (CommandLine=~`(?i).*\ %.*` or CommandLine=~`(?i).*\\Users\\Public\\.*` or CommandLine=~`(?i).*\\AppData\\Local\\.*` or CommandLine=~`(?i).*\\ProgramData\\.*` or CommandLine=~`(?i).*\\Downloads\\.*` or CommandLine=~`(?i).*\\Windows\\Temp\\.*`) and (CommandLine=~`(?i).*\.bat.*` or CommandLine=~`(?i).*\.ps1.*` or CommandLine=~`(?i).*\.vbe.*` or CommandLine=~`(?i).*\.vbs.*` or CommandLine=~`(?i).*\.exe.*`) and (CommandLine!~`(?i).*\\Windows\\TEMP\\.*` or CommandLine!~`(?i).*\.exe.*`)
```

这条命令让 Sigma 输出 Loki 格式的查询（`-t loki`），并使用两个不同的 pipeline（`-p`）把规则里的字段名转换成 Promtail 实际产出的字段。以 `{job=~` 开头的输出可以整段复制。

> 💡 **译注**：为什么必须传两个 `-p`？Sigma 规则用「通用字段名」（如 `Image`、`CommandLine`）描述检测逻辑，而不同采集器落到 Loki 的标签与字段名并不相同：`sysmon` pipeline 负责 Sigma 语义到 Sysmon 事件字段的映射，`loki_promtail_sysmon` pipeline 则负责 Sysmon 事件到 Promtail 输出结构的映射（例如把 Windows 事件 XML 拍平成 logfmt）。少传一个，生成的查询里就会出现 Loki 中根本不存在的字段名，查询语法正确但永远匹配不到数据——这类「静默失效」是威胁狩猎里最危险的一种错误，因为零结果既可能代表安全，也可能代表规则没生效。

下图示意转换过程：

![sigma-cli 用 -t 选目标语言、用 -p 选字段映射 pipeline，产出能直接粘进 Explore 的 LogQL。](/images/posts/grafana/1078-a-guide-to-cyber-threat-hunting-with-promtail-grafana-loki-sigma-and-grafana-cloud/02-sigma-to-logql.svg)

要用这条查询做搜索，回到 Grafana Cloud 的 **Explore** 页面，用右侧的切换开关把查询模式从 **Builder** 改成 **Code**。把生成的查询粘贴到文本框里（覆盖原有内容），再点右上角的 **Run query** 按钮搜索你的日志。假设你的 Windows 环境里没有异常活动，这条查询应该什么也查不到。

但我们很容易验证查询确实有效（虽然不建议在生产系统上这么做）。回到 Windows 终端，确认 Promtail 命令还在运行，执行下面的命令产生一些值得关注的日志数据（指向不存在的路径同样会产生一条相关的 Sysmon 记录）：

```
> attrib +s .\Downloads\fake_path\non_existing_file.exe
```

等几秒，让日志数据有时间到达 Grafana Cloud，然后重新点 **Run query** 执行刚才的测试查询。如果一切顺利，你刚生成的日志记录应该会出现在结果里。

### Sigma 与 Grafana Loki 的下一步

本文我们探讨了如何在日志数据中识别可疑与入侵活动的相关概念，并介绍了 Sigma 格式，把它作为共享检测规则的一种方式。我们演示了一条端到端流程：如何用 Sysmon 产生与安全相关的 Windows 日志数据，Promtail 如何采集这些数据并推送到 Grafana Cloud 中运行的 Loki，以及 Sigma 规则现在如何被转换成 Loki 查询，进而用来搜索日志、发现基础设施中的潜在入侵。

后续文章中，我们会展示如何结合 [Grafana Alerting](https://grafana.com/products/alerting/) 使用 Sigma 规则，在规则被触发时通知你。我们也会探索更多可以用 Grafana Loki 和 Sigma 来监控安全事件的系统。

我们也很想听听你使用这些工具的经验！如果有任何意见或建议，欢迎发到 [Grafana 社区论坛](https://community.grafana.com/)、[Grafana Labs 社区 Slack](https://grafana.slack.com/)，或者[我们的 GitHub 仓库](https://github.com/grafana/pySigma-backend-loki)。

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手 metrics、logs、traces 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/)**！*

---

## 总结

- **规则与查询语言解耦**是这套方案的核心价值：Sigma 规则描述「检测什么」，后端库负责翻译成 LogQL，因此同一条规则可以跨组织、跨环境复用，而不必每人重写一遍查询。
- **采集侧的关键是 `windows_events` 采集配置**：`eventlog_name` 必须精确写成 `Microsoft-Windows-Sysmon/Operational`，`bookmark_path` 用来记录读取位置，避免重启后重复或漏读。
- **转换结果不是终点，验证才是**：先跑一次确认零结果，再人为制造一条匹配事件（`attrib +s` 指向不存在路径）确认查询能命中，才能排除「字段名不匹配导致永远查不到」这种静默失效。
- **字段名对齐靠 pipeline，不靠手改**：`-p sysmon` 和 `-p loki_promtail_sysmon` 分别解决两层命名差异，缺任何一个都会让查询语法正确但结果为空。
- **Loki 在这条链路上省掉了一层**：因为它不需要 processing pipeline（与 Splunk、Elasticsearch 不同），JSON/logfmt 解析直接由 LogQL 的 `| json`、`| logfmt` 阶段完成，规则转换更简单，但也意味着查询阶段的计算成本更高。
