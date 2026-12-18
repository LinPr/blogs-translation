# 用 Fluent Bit 把 Windows 事件日志送到 ClickHouse

> 原文标题：Sending Windows Event Logs to ClickHouse with Fluent Bit
> 原文链接：https://clickhouse.com/blog/sending-windows-event-logs-to-clickhouse-with-fluent-bit
> 发布日期：2023-01-17
> 原文作者：Arnold van Wijnbergen

---

## 核心要点

- 一套 Windows 威胁狩猎栈可以只用四个部件搭起来：`winevtlog` 输入插件采集 EVTX 通道、Sysmon 提供内核级进程/网络/注册表事件、ClickHouse 的 `JSON` 类型存半结构化字段、Grafana 做可视化。
- Fluent Bit v2.0.6 的 `winevtlog` 输入直接读 `Microsoft-Windows-Sysmon/Operational` 和 `Security` 两个通道，`DB winevtlog.sqlite` 记录读取位点，避免重启后重复采集。
- 输出端的关键配置是 URI 里带 `async_insert=1`：日志场景下每秒大量小批量写入会产生过多 part，异步插入由服务端攒批，这是 Fluent Bit 接 ClickHouse 时的必选项。
- `JSON` 类型当时还是实验特性，自管实例要 `SET allow_experimental_object_type = 1`，ClickHouse Cloud 则要开工单让团队开启。
- 存储效率上的实测数字是：每条 Windows 事件原始约 200 字节，压缩后约 14 字节，压缩比约 1/14，与其他日志场景的测试结果一致。
- 性能瓶颈不在 ClickHouse 也不在 Fluent Bit——单台 Windows 2022 虚拟机用 `goeventgen` 压到约 3000 eps 就撞到 CPU 上限，而这两个组件本身都能撑到每秒数百万事件。

## 导读

这篇文章是一个威胁狩猎场景的实操记录：如何把 Windows 事件日志（以及 Sysmon 增强事件）通过 Fluent Bit 送进 ClickHouse，再用 Grafana 建成可查询、可视化的安全分析平台。作者按「环境准备 → 理解 Windows 事件日志模型 → 部署 Sysmon 与社区规则 → 配置 Fluent Bit 管道 → 建表 → 可视化 → 压测」的顺序推进，每一步都给出可复制的命令和配置，包括用 SysmonSimulator 造攻击事件、用 `goeventgen` 灌 28 GB 日志做压力测试。读完你能拿到一套完整的配置模板，以及一个关于数据建模的判断：评估阶段用 `JSON` 类型动态映射字段很方便，但生产环境应该把常用字段显式建模成强类型列并放进 `ORDER BY`。

---

![fluentbit-windows-events.png](https://clickhouse.com/uploads/fluentbit_windows_events_f66ca162a7.png)

> 本文是 Arnold van Wijnbergen 的客座文章。Arnold van Wijnbergen 是云原生技术领域的顾问、架构师与主题专家，尤其专注可观测性方向。在阿姆斯特丹附近几乎每一场有意思的 Meetup 上都能碰到他，那些活动讨论 DevSecOps、云原生与持续交付等话题。

## 引言

本文延续「用 Fluent Bit 把日志数据送到 ClickHouse Cloud」这个系列。该系列之前的文章分别讲 [Nginx](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit) 和 [Kubernetes](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit) 日志，这一篇聚焦威胁狩猎场景。简单说，我们要说明为 Microsoft Windows 搭建高级日志分析有多容易。我们主要关心的数据源是 Windows 事件日志，它这些年来演进很大。我们还会用 SysInternals 出品的 Sysmon 扩展 Windows 日志的采集范围。目标是识别恶意或异常活动，并理解入侵者和恶意软件在我们的网络上是如何运作的。随着 ClickHouse 越来越成为接收日志的热门后端，这个组合堪称天作之合——尤其是配合 Fluent Bit 时，它提供了一种简单、开箱即用的相关数据采集方式。

你会学到 Windows 事件日志的基础知识、如何部署 Fluent Bit 做 Windows 事件日志采集，以及如何设计一个简单的 schema 把日志数据存进 ClickHouse。此外，你还会走一遍用社区模板配置 Sysmon 的步骤，以建立起高质量的事件追踪，并用 SysmonSimulator（另一个很棒的 Open Source 项目）模拟特定事件。

## 环境

- Microsoft Windows Server 2022
- Fluent Bit v2.0.6
- Sysmon v14.13
- SysmonSimulator v0.2

ClickHouse 方面，我们推荐试用无服务器的 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，它的免费试用额度相当宽裕，足够跟着本文做一遍。Developer 规格的服务就足以支撑文中的示例。所有步骤同样兼容大于 22.6 的自管版本。至于实际的可视化构建，我们会用 Grafana Cloud 搭配官方的 [ClickHouse 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)。

## Windows 事件日志基础

用过 Windows 的人都知道大名鼎鼎的 Windows 事件查看器（Event Viewer）。用 System、Application、Security 日志排查问题时，这是你必须掌握的标准工具之一。比较不为人知的是，多年来经典的日志模型（EVT 格式）已经演进成一套功能丰富的 `winevtlog.h`（EVTX 格式），如今有完整的 API 支持以及许多高级改进。它支持应用和服务专属的日志通道，像 Sysmon 这样的工具用的就是这些通道。

Fluent Bit 是一个支持该格式的数据采集器，能帮我们采集有用的日志，用来分析并识别潜在威胁。

## 用 Sysmon 事件检测安全威胁

除了丰富的审计策略之外，多数安全工程师更倾向用 Sysmon 来识别威胁。[Sysmon](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) 由 [SysInternals](https://learn.microsoft.com/en-us/sysinternals/)（现已并入 Microsoft）开发，通过一个设备驱动加一个常驻服务提供深入内核的能力。以给定配置安装之后，它就开始监控并记录系统活动，比如进程创建、网络连接、注册表操作等等。由于它平滑地接入 Windows 事件日志通道，我们可以很容易地用 Fluent Bit 把这些日志搬运进 ClickHouse。

最新版本可以在[这里](https://download.sysinternals.com/files/Sysmon.zip)下载。把 ZIP 解压到一个目录，比如 `C:\Tools\Sysmon`。

解压之后，就可以用默认配置开始安装了。

```powershell
sysmon.exe -accepteula -i
```

### 社区让 Open Source 走到一起

默认的 Sysmon 配置可以看作一个地基。幸运的是，社区成员、安全专家 SwiftOnSecurity（天哪，不是 Taylor Swift ;)）维护了一份高质量的事件追踪配置，对齐了 [MITRE ATT&CK® 矩阵](https://attack.mitre.org)中的技术。安装很简单——从 [github](https://github.com/SwiftOnSecurity/sysmon-config) 下载最新 release，然后应用配置即可。

```powershell
sysmon.exe -c sysmonconfig-export.xml
```

## 用 Fluent Bit 采集、处理并写入

很好，采集、处理和分发所需的组件都齐了。Fluent Bit 是 CNCF 毕业项目，也是基于简单配置文件运转的轻量级工具，很容易帮我们搭起一条处理所有已生成事件的数据管道。在这个场景里我们选择用 ZIP 包来部署 Fluent Bit，当然也可以用安装器或容器镜像。

先下载正确的安装包，比如[已发布的 ZIP 包](https://fluentbit.io/releases/2.0/fluent-bit-2.0.6-win64.zip)，然后解压。

```powershell
Expand-Archive .\fluent-bit-2.0.6-win64.zip C:\Tools
```

解压之后，就该扩展 `conf/fluent-bit.conf` 里的默认管道配置了。如下所示，我们要配置[输入](https://docs.fluentbit.io/manual/pipeline/inputs)、[过滤器](https://docs.fluentbit.io/manual/pipeline/filters)和[输出](https://docs.fluentbit.io/manual/pipeline/outputs)。

```ini
[INPUT]
    Name         winevtlog
    Channels     Microsoft-Windows-Sysmon/Operational,Security
    Interval_Sec 1
    DB           winevtlog.sqlite

[FILTER]
    Name nest
    Match *
    Operation nest
    Wildcard *
    Nest_under log

[OUTPUT]
    name http
    tls on
    match *
    host <<Your own ClickHouse Cloud Instance URL>>
    port 8443
    URI /?query=INSERT+INTO+<<Your Database>>.<<Your Table>>+FORMAT+JSONEachRow&async_insert=1
    format json_stream
    json_date_key timestamp
    json_date_format epoch
    http_user << For demo purposes you can use ‘default’ >>
    http_passwd <<Your own Password>>
```

关于输出配置的细节，尤其是 URI 参数，建议读一读我们之前关于 Fluent Bit 的[这篇](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit)和[这篇](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit)博客。

注意 URI 里用了 `async_insert=1` 这个设置。它会启用[异步插入](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)，是把 Fluent Bit 和 ClickHouse 搭配使用时一个很重要的配置项。更多细节见[这里](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry#clickhousesupport-2)。

> 💡 **译注**：为什么日志场景一定要开异步插入？ClickHouse 每次 `INSERT` 都会在磁盘上生成一个新的 part（不可变的数据片段），后台再不断合并。Fluent Bit 这类采集器按秒级、小批量地写，如果每次都同步落一个 part，几分钟就能堆出成千上万个碎片，合并线程根本追不上，查询也会因为要打开太多 part 而变慢。`async_insert=1` 把这层攒批搬到服务端：客户端只负责把数据丢过去，ClickHouse 按时间窗口或缓冲区大小合并成足够大的批次再落盘。代价是写入确认的语义变了——返回成功时数据可能还在缓冲区里，对「写成功就必须可查」的场景要额外考虑。

## 启动 ClickHouse 服务并建表

现在 Fluent Bit 已经准备好采集并转发日志了，接下来要部署 ClickHouse 并创建数据库。用 ClickHouse Cloud 的话，点几下创建一个服务就完成了。

![create-cloud-service.gif](https://clickhouse.com/uploads/create_cloud_service_99f5f2c68d.gif)

服务创建好后，点击 `Connect` → `View connection string` 就能看到连接信息。把这些信息复制到安全的地方，后面补全 Fluent Bit 的 Output 段时要用。

![copy-cloud-credentials.gif](https://clickhouse.com/uploads/copy_cloud_credentials_98d4c47b33.gif)

创建完成后，就可以建数据库本身了。这需要 ClickHouse Cloud 团队开启 [JSON 对象类型](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-semi-structured/)，因为它当时还是实验特性。开一张支持工单即可。

如果你跑的是自管实例，只需设置下面这个标志。

```sql
SET allow_experimental_object_type = 1
```

然后创建数据库。

```sql
CREATE DATABASE eventlogs;
```

开启 JSON 对象类型之后，就可以开始配置用来存储 Windows 事件日志数据的列了。你还可以选择性地把 `Computername` 之类的特定字段映射到显式列上，并使用更贴合 ClickHouse 的类型，比如 [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality)——通过减少 I/O 来提升压缩率和查询性能。这些映射出来的列还可以放进表的 [ORDER BY 键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro)，这对获得[最优查询性能](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry#optimizingperformance)至关重要。

出于评估目的，JSON 类型很有用，因为字段是动态映射的。但要记住，生产场景中应该把 JSON 对象类型的字段数限制得少一些。把预期会用到、且频繁查询的列保持为良定义的强类型列，并在 schema 里调优，才是最佳实践。详见[这里](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-other-approaches)，以及我们最近关于[构建可观测性方案](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry#clickhousesupport-2)的博客。

目前我们先保持简单，只加一个日志列。

```sql
CREATE TABLE eventlogs.jsonlogs
(
    timestamp DateTime,
    log JSON
)
Engine = MergeTree ORDER BY tuple()
```

注意这里 `ORDER BY` 键里没有任何列，而是用了 `tuple()`。生产环境我们建议在这里显式声明与你的访问模式相匹配的列。

现在可以补全 Fluent Bit 的 Output 段里的占位符了。别忘了之前保存的连接信息。

```ini
[OUTPUT]
    name http
    tls on
    match *
    host <<Your own ClickHouse Cloud Instance URL>>
    port 8443
    URI /?query=INSERT+INTO+eventlogs.jsonlogs+FORMAT+JSONEachRow&async_insert=1
    format json_stream
    json_date_key timestamp
    json_date_format epoch
    http_user << For demo purposes you can use ‘default’ >>
    http_passwd <<Your own Password>>
```

## 可视化 Windows 事件日志数据

到这里一切就绪。现在需要启动 Fluent Bit agent。我们用 CLI 启动，你也可以把它配置成[一个服务](https://docs.fluentbit.io/manual/installation/windows#windows-service-support)。

```powershell
./bin/fluent-bit -c conf/fluent-bit.conf
```

你会看到 Fluent Bit 向 ClickHouse 服务打开若干连接。可以用 Cloud SQL Console 看看数据是不是已经进来了。

```sql
SELECT * FROM eventlogs.jsonlogs;
```

![sql-console-results.png](https://clickhouse.com/uploads/sql_console_results_46eb836d5b.png)

另一种很好的取数方式是 `FORMAT JSONEachRow`，尤其当你用 ClickHouse 客户端并想在终端里用 `jq` 美化输出时。

```bash
~/clickhouse client --host <host> --secure --password <password> --query "SELECT *
FROM eventlogs.jsonlogs
LIMIT 1
FORMAT JSONEachRow" | jq
{
  "timestamp": "2023-01-17 12:51:01",
  "log": {
    "ActivityID": "",
    "Channel": "Microsoft-Windows-Sysmon/Operational",
    "Computer": "EC2AMAZ-LPA5TA4",
    "EventID": 1,
    "EventRecordID": 483,
    "Keywords": "0x8000000000000000",
    "Level": 4,
    "Message": "Process Create:\r\nRuleName: -\r\nUtcTime: 2023-01-17 12:50:59.303\r\nProcessGuid: {f51ddac1-99b3-63c6-bb01-00000000e100}\r\nProcessId: 5216\r\nImage: C:\\fluent\\fluent-bit-2.0.6-win64\\bin\\fluent-bit.exe\r\nFileVersion: 2.0.6.0\r\nDescription: Compiled with MSVC 19.29.30146.0\r\nProduct: Fluent Bit - Fast and Lightweight Logs and Metrics processor for Linux, BSD, OSX and Windows\r\nCompany: Calyptia Inc.\r\nOriginalFileName: -\r\nCommandLine: fluent-bit.exe  -c ../conf/fluent-bit.conf\r\nCurrentDirectory: C:\\fluent\\fluent-bit-2.0.6-win64\\bin\\\r\nUser: EC2AMAZ-LPA5TA4\\Administrator\r\nLogonGuid: {f51ddac1-8b43-63c6-6de9-0c0000000000}\r\nLogonId: 0xCE96D\r\nTerminalSessionId: 2\r\nIntegrityLevel: High\r\nHashes: MD5=4A19C3D18B025F49AA157FD2D360283A,SHA256=7511D65D0FB9FF2590C37E0C7C6150250A78E0D0BAFAB1473A97667AA5ADCA16,IMPHASH=654B204441EFA0776C100878702194C3\r\nParentProcessGuid: {f51ddac1-8d06-63c6-4d01-00000000e100}\r\nParentProcessId: 7720\r\nParentImage: C:\\Windows\\System32\\cmd.exe\r\nParentCommandLine: \"C:\\Windows\\system32\\cmd.exe\" \r\nParentUser: EC2AMAZ-LPA5TA4\\Administrator",
    "Opcode": 0,
    "ProcessID": 7536,
    "ProviderGuid": "{5770385F-C22A-43E0-BF4C-06F5698FFBD9}",
    "ProviderName": "Microsoft-Windows-Sysmon",
    "Qualifiers": "",
    "RelatedActivityID": "",
    "StringInserts": [
      "-",
      "2023-01-17 12:50:59.303",
      "{F51DDAC1-99B3-63C6-BB01-00000000E100}",
      "5216",
      "C:\\fluent\\fluent-bit-2.0.6-win64\\bin\\fluent-bit.exe",
      "2.0.6.0",
      "Compiled with MSVC 19.29.30146.0",
      "Fluent Bit - Fast and Lightweight Logs and Metrics processor for Linux, BSD, OSX and Windows",
      "Calyptia Inc.",
      "-",
      "fluent-bit.exe  -c ../conf/fluent-bit.conf",
      "C:\\fluent\\fluent-bit-2.0.6-win64\\bin\\",
      "EC2AMAZ-LPA5TA4\\Administrator",
      "{F51DDAC1-8B43-63C6-6DE9-0C0000000000}",
      "0xce96d",
      "2",
      "High",
      "MD5=4A19C3D18B025F49AA157FD2D360283A,SHA256=7511D65D0FB9FF2590C37E0C7C6150250A78E0D0BAFAB1473A97667AA5ADCA16,IMPHASH=654B204441EFA0776C100878702194C3",
      "{F51DDAC1-8D06-63C6-4D01-00000000E100}",
      "7720",
      "C:\\Windows\\System32\\cmd.exe",
      "\"C:\\Windows\\system32\\cmd.exe\" ",
      "EC2AMAZ-LPA5TA4\\Administrator"
    ],
    "Task": 1,
    "ThreadID": 7456,
    "TimeCreated": "2023-01-17 12:50:59 +0000",
    "UserID": "S-1-5-18",
    "Version": 5
  }
}
```

好奇 ClickHouse 推断出来的 JSON schema 长什么样？跑下面这条 SQL 就行。

```sql
DESCRIBE TABLE eventlogs.jsonlogs
FORMAT Vertical
SETTINGS describe_extend_object_types = 1

Row 1:
──────
name:               timestamp
type:               DateTime
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:

Row 2:
──────
name:               log
type:               Tuple(ActivityID String, Channel String, Computer String, EventID Int16, EventRecordID Int32, Keywords String, Level Int8, Message String, Opcode Int8, ProcessID Int16, ProviderGuid String, ProviderName String, Qualifiers String, RelatedActivityID String, StringInserts Array(String), Task Int16, ThreadID Int16, TimeCreated String, UserID String, Version Int8)
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:

2 rows in set. Elapsed: 0.001 sec.
```

### 用 Grafana 做数据可视化

现在可以基于 ClickHouse 里的数据构建可视化和仪表盘了。这里我们用 Grafana 的 ClickHouse 插件。该插件在 [Grafana Cloud](https://grafana.com/) 免费版里可用。把它添加为数据源，用之前的连接信息填配置即可。看到 **Save & Test** 通过，就说明数据源配好了。[这个视频](https://www.youtube.com/watch?v=Ve-VPDxHgZU)简单介绍了如何把 Grafana 连到 ClickHouse。

我们想展示的有意义的指标包括：各类 Sysmon 事件按 EventID 的计数（比如 DNS 事件是 22），以及 Security 通道里记录的审计失败（Audit Failure）占比。

为了方便，我已经做好一个示例仪表盘，放在我的 GitHub 上供[下载](https://github.com/qensus-labs/clickhouse-fluentbit-winlogs-sysmon)。

作为参考，下面是在 Grafana 的 Explorer 视图里执行的完整示例 SQL 查询：

```sql
SELECT
          timestamp AS log_time,
          log.Message AS Message,
          log.Channel AS Channel,
          log.Computer AS Computer,
          log.EventID AS EventID,
          log.TimeCreated AS TimeCreated,
          log.ActivityID AS ActivityID,
          log.EventRecordID AS EventRecordID,
          log.Keywords AS Keywords,
          log.Level AS SeverityLevel,
          log.Opcode AS OPcode,
          log.ProcessID AS ProcessID,
          log.ProviderGuid AS ProviderGuid,
          log.ProviderName AS ProviderName,
          log.Qualifiers AS Qualifiers,
          log.RelatedActivityID AS RelatedActivityID,
          log.StringInserts AS StringInserts,
          log.Task AS Task,
          log.ThreadID AS ThreadID,
          log.UserID AS UserID,
          log.Version AS Version
FROM eventlogs.jsonlogs LIMIT 100
```

![log-view-grafana-windows-events.png](https://clickhouse.com/uploads/log_view_grafana_windows_events_a1886403a4.png)

## 测试稳定性与性能

### 用 SysmonSimulator 模拟威胁狩猎场景

如果仪表盘上一直没数据、也没有潜在安全威胁出现，看着就不带劲。所以我们用 [Scarred Monk](https://github.com/ScarredMonk) 做的 [SysmonSimulator](https://rootdse.org/posts/understanding-sysmon-events/)。这个工具的二进制可以在[这里](https://github.com/ScarredMonk/SysmonSimulator/releases)下载。

这个模拟器与 Sysmon 配合，可以模拟多种潜在的安全威胁。为了获得最佳体验，你可以用 [SysmonSimulator](https://github.com/ScarredMonk/SysmonSimulator) 仓库里提供的[配置文件](https://github.com/ScarredMonk/SysmonSimulator/blob/main/SysmonSimulator-Config/SysmonSimulatorconfig.xml)。

请注意 Microsoft Defender 可能会把这个工具识别为潜在风险而拦截，你可能需要接受该风险，否则下载和执行都会被阻止。

```powershell
sysmon.exe -c SysmonSimulatorconfig.xml
```

启动模拟也很简单，带 `-all` 标志执行即可。同样为了方便，你可以用下面这行 PowerShell：

```powershell
While ($True -eq “True”) { ./SysmonSimulator -all}
```

启动模拟器进程之后，Grafana 里的仪表盘就会被更多有意思的数据填满。

![grafana_windows_events.png](https://clickhouse.com/uploads/grafana_windows_events_1e0584a222.png)

### 扩展性

为了验证方案的性能，我们还用了另一个工具来灌入高负载的 Windows 事件日志。处理 Linux 日志时我们更偏好用 [lignator](https://github.com/microsoft/lignator) 生成日志，但这里需要直接写入 Windows 事件日志。

为了自动化这个用例，我们用了 GitHub 上一个叫 [goeventgen](https://github.com/andrewkroh/goeventgen) 的工具，作者是 [Andrew Krohu](https://github.com/andrewkroh)。作为输入，你可以用一份庞大的日志行[集合](https://zenodo.org/record/3227177/files/Windows.tar.gz?download=1)来跑。这份集合大约 28 GB，非常适合做性能测试。

下载发布的二进制，解压出 `Windows.log` 之后执行下面的命令即可。

```powershell
.\goeventgen-amd64.exe -source TestSource -f .\Windows.log
```

执行后你会看到耗时和总处理事件数的汇总。在我们的测试实例上，大约跑到了 3000 eps——对一台小小的 Windows 2022 虚拟机来说已经不错了。这里最大的瓶颈是宿主机可用的 CPU 资源。对 ClickHouse 和 Fluent Bit 而言这个吞吐非常小，它们都能扩展到每秒数百万事件。

![完整链路：Sysmon 把内核事件写进 EVTX 通道，Fluent Bit 通过 winevtlog 采集、nest 过滤器把字段收拢到 log 对象，再以异步插入写进 ClickHouse，最后被 Grafana 和 ClickStack 消费。](/images/posts/clickhouse/blog-0828-sending-windows-event-logs-to-clickhouse-with-fluent-bit/01-flow.svg)

## 结论

这篇博客展示了用 ClickHouse、Grafana 以及 Fluent Bit、Sysmon 这类工具搭建一套 Windows 安全栈有多容易。我们介绍了 ClickHouse 用 JSON 类型实现的动态字段映射，并说明了它在什么场景下有用。除了搭建过程，我们还用 SysmonSimulator 模拟了潜在的安全威胁，最后用 Grafana 做可视化和细节下钻。此外，我们灌入了一大波事件流来验证性能与稳定性。在这场演练里，先撞到上限的不是 ClickHouse 也不是 Fluent Bit，而是 Windows 实例本身的资源。

算一下数字：我们声称每条事件平均约 14 字节，而存储一条 Windows 事件日志原本要 200 字节。也就是约 1/14 的压缩比，这与其他测试结果[一致](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry#compression)。这说明 ClickHouse 在日志存储上确实高效，能带来相当可观的成本节省！

总之可以得出结论：ClickHouse 是一个存储高效、面向列、查询性能强的日志数据库，并且能以极低的复杂度与其他工具集成。

## 总结

- **链路短是这套方案的优点**：Sysmon → EVTX 通道 → Fluent Bit（`winevtlog` 输入 + `nest` 过滤器）→ HTTP 输出 → ClickHouse → Grafana，中间没有 Kafka、没有独立解析服务，一台 Windows 机器加一个 ClickHouse 服务就能跑起来。
- **`nest` 过滤器是 schema 设计的一部分**：它把 Windows 事件那一大堆平铺字段收拢到 `log` 这个嵌套对象下，于是表结构可以只有 `timestamp` 和 `log JSON` 两列。不收拢的话，所有字段都会变成顶层列名，`JSON` 推断出来的结构会非常散。
- **`JSON` 类型要按阶段用**：评估期动态映射能省掉全部建模工作，但字段类型不稳定、压缩率也更差。生产环境应该把 `Computername`、`Channel`、`EventID` 这类高频过滤字段提成显式列，配 `LowCardinality`，并放进 `ORDER BY`——这一步直接决定查询是扫描全表还是只读几个 granule。
- **`ORDER BY tuple()` 是明示的临时方案**：没有排序键意味着按时间范围过滤时无法跳过任何数据。日志表的排序键通常应该以时间开头（如 `(Channel, timestamp)` 或 `(timestamp)`），这既是查询模式决定的，也是 TTL 高效过期的前提。
- **实测数字要看清边界**：1/14 的压缩比是「每条 200 字节原始事件」这个特定前提下的结果，换数据集会浮动；3000 eps 是单台 Windows VM 的 CPU 上限，不能拿来当作 ClickHouse 或 Fluent Bit 的吞吐结论。
- 一句话概括：Windows 安全日志的分析门槛不在数据库，而在「把哪些字段提成强类型列、把什么放进排序键」这两个建模决定上。
