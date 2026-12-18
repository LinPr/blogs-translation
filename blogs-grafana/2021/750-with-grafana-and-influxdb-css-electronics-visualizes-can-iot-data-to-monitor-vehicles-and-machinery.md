# CSS Electronics 用 Grafana 和 InfluxDB 可视化 CAN 物联网数据，以监控车辆与机械

> 原文标题：With Grafana and InfluxDB, CSS Electronics visualizes CAN IoT data to monitor vehicles and machinery
> 原文链接：https://grafana.com/blog/with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery/
> 发布日期：2021-09-22

---

## 核心要点

- CAN bus 是几乎所有车辆（重卡、乘用车、矿卡）和机械、船舶、无人机内部通信的协议，但原始数据只是「时间戳 + CAN ID + 数据字节」，必须用 **DBC 文件**解码才可读。
- CANedge 数据记录仪以 **MF4** 二进制格式落盘，可对接大量 CAN 工具，但**没有开箱即用的入库工具**——这是集成的核心难点。
- 解决方案是一条 Python 脚本：`fsspec` + `canedge_browser` 取文件 → `mdf_iter` 读成 pandas DataFrame → `can_decoder` + DBC 解码 → InfluxDB Python API 写入 → Grafana 查询。
- 选择 InfluxDB 的两个理由：**免费云 starter** 让初次上手很快，且**支持高频数据**（CAN 诊断场景需要）。
- 脚本可用任务调度器或 AWS Lambda / Azure trigger 做自动化，数据源既可以是本地磁盘也可以是 S3。
- 两个真实案例：Kverneland（收割机数据经 Azure Blob 与 trigger 自动入库，省掉现场跑一趟的成本）、HAVELSAN（无人地面车靠近 WiFi 时自动上传，异常时才下载日志做深度分析）。

## 导读

工业与车联网场景里有一类反复出现的困境：**数据在设备上，格式是专有的二进制，工具链是桌面的**，而你希望它变成一个可以远程查、可以告警、可以给非工程师看的看板。CSS Electronics 这篇讲的就是把这条断链接上的过程——不是造一个平台，而是写一段可自动化的 Python 脚本，把 MF4 里的原始 CAN 帧一步步变成 InfluxDB 里的时间序列。有价值的地方在于它把「五个具体障碍」和「每个障碍对应哪个 Python 模块」讲清楚了，这套拆解方式可以直接迁移到 Modbus、J1939 这类同样「原始帧 + 描述文件」的协议上。读完你能判断：什么时候该自己写脚本入库，什么时候该上现成的网关。

---

*Martin Falch 是 CSS Electronics 的共同所有者，负责销售与市场。他是「CAN bus」数据方面的专家，日常与汽车、重卡、海事、工业等不同行业的终端用户（通常是 OEM 工程师）密切合作。他热衷于开源软件，一直在推动 CANedge 与 InfluxDB 数据库、Grafana 远程信息处理看板的集成。*

在 CSS Electronics，我们开发工业级、易于使用的 CAN bus 数据记录仪。简单说，[CAN bus](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial) 是几乎在所有车辆内部传递基于消息的遥测数据所用的协议——[重型车辆](https://www.csselectronics.com/pages/j1939-data-logger-wifi-telematics-fleet-management)、[乘用车](https://www.csselectronics.com/pages/obd2-data-logger-sd-memory-convert)、[矿用卡车](https://www.csselectronics.com/pages/mining-vehicle-telematics-dashboard)等等。它也被广泛用于监控多种[机械设备](https://www.csselectronics.com/pages/canopen-data-logger)、[船舶](https://www.csselectronics.com/pages/marine-telematics-boat-data)、飞机、无人机和机器人。

终端用户通常是汽车设备制造商（OEM）的工程师，他们可能需要监控现场资产，以做分析、诊断问题，甚至实施[预测性维护](https://www.csselectronics.com/pages/predictive-maintenance-can-bus-iot)。

对其中许多用户来说，把 CAN 数据可视化很重要。为了支持这一点，我们决定让硬件与 Grafana 之间实现即插即用的集成。

下面我们会梳理遇到的关键挑战、如何解决它们、方案的主要收益，以及实际用例。想看到更多我们公开的 Grafana 看板 playground，可以看我们的[完整介绍文章](https://www.csselectronics.com/pages/telematics-dashboard-open-source)（里面链接了在线 demo），或者观看[我们的 webinar](https://www.youtube.com/watch?v=6FILz3SR53U)。

## 集成中要解决的几个关键挑战

在集成过程中，我们面临五个关键挑战：

### 1. 处理「原始」CAN bus 数据

我们的 CANedge 数据记录仪记录的是原始 CAN bus 数据。这类数据由带时间戳的「CAN ID」和「数据字节」组成。要让用户能看懂这些数据，必须通过合适的软件/API 工具和一个数据库文件（[DBC](https://www.csselectronics.com/pages/can-dbc-file-database-intro)）把它「解码」成人类可读的形式——DBC 文件里记录了如何解释某个特定应用（比如某款卡车或轿车）的数据。

> 💡 **译注**：为什么 DBC 这一步无法省略？CAN 帧本身只有两样东西：一个 ID 和最多 8 个字节，物理含义完全由载荷定义决定——同一个字节在不同车型上可能是车速、可能是油温，还可能按位拆成好几个布尔状态。DBC 就是这份「解码说明书」，它把每个信号的位置（起始位、长度）、字节序、缩放因子和偏移量写死。所以同一批原始日志，换一个 DBC 解出来的就是另一组信号；这也意味着 CAN 数据的「语义」不在设备里，而在随车型变动的外部文件里，这是入库流程必须先拿到 DBC 的原因。

### 2. 存储二进制日志文件

CANedge 以一种标准化的二进制日志格式 [MF4](https://www.csselectronics.com/pages/mf4-mdf4-measurement-data-format) 记录数据。这让它很容易与许多流行的 CAN bus 软件工具集成，但**没有**可以即插即用地把这类数据存进数据库的工具。

### 3. 从本地磁盘或 S3 处理数据

此外，用户在某些情况下需要从本地磁盘处理数据（比如从我们的 [CANedge1](https://www.csselectronics.com/products/can-logger-sd-canedge1) 记录下来的文件），另一些情况下则需要直接从 S3 服务器处理数据（比如由 [CANedge2](https://www.csselectronics.com/products/can-bus-data-logger-wifi-canedge2) 上传的文件）。两种情况下，方案都必须易于自动化。

### 4. 需要可定制

每个用户对更「高级」的数据处理都可能有独特需求，其中一部分无法通过数据库查询实现。

### 5. 没有中心化托管

最后，我们的商业模式有点特殊：我们不托管服务器，也不把方案作为服务提供。相反，我们让终端用户自己把一切搭起来。这对用户有很多好处，比如成本和数据控制权。但要让这行得通，方案就必须极其容易搭建。

## 我们的方案：用 Python 处理数据并推送到 InfluxDB

为了解决这些关键挑战，我们设计了一个简单、即插即用的[看板集成脚本](https://canlogger.csselectronics.com/canedge-getting-started/log-file-tools/browser-dashboards/)，它利用了我们免费的 Python API 模块。

下图是这个脚本的数据流：

![从原始 CAN 帧到看板：log 文件经 mdf_iter 转成 DataFrame，再由 can_decoder 结合 DBC 解出车速、转速等信号，最后经 InfluxDB Python API 落库供 Grafana 查询。](/images/posts/grafana/750-with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery/01-decode-pipeline.svg)

脚本的第一步是取回相关的日志文件。我们通过 [fsspec](https://github.com/intake/filesystem_spec) 和我们的 API 模块 [canedge\_browser](https://github.com/CSS-Electronics/canedge_browser) 实现这一点。这让我们可以按指定的时间段，以不依赖具体存储的方式，从本地磁盘和 S3 两处列出日志文件。

拿到这份日志文件清单后，脚本用我们的 MF4 迭代模块 [mdf\_iter](https://pypi.org/project/mdf-iter/) 把每个二进制文件加载成 pandas dataframe。

这份原始 CAN 数据的 dataframe 会连同相关的 DBC 文件一起交给我们的 [can\_decoder](https://github.com/CSS-Electronics/can_decoder) 模块，由 DBC 告诉模块该如何解释数据。输出是一个新的 dataframe，包含时间序列数据，比如车速、转速、[GPS 位置](https://www.csselectronics.com/products/gps-to-can-bus-gnss-imu)、[温度](https://www.csselectronics.com/products/thermocouple-to-can-bus)等。

最后，脚本通过 [InfluxDB Python API](https://github.com/influxdata/influxdb-client-python) 把解码后的 dataframe 推送到用户自己的 InfluxDB 数据库。数据推送完成后，就可以通过 Grafana 查询了。

虽然可以用 InfluxDB 之外的其它数据库，但我们发现它非常契合，尤其是因为——和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery&plcmt=in-text) 一样——InfluxDB 提供免费的云 starter，让初始搭建非常简单。InfluxDB 还支持高频数据，这在比如 CAN bus 诊断场景中很重要。

初次测试完成之后，脚本集成可以通过任务调度或 AWS Lambda 函数轻松自动化。

值得说明的是，实践中有很多种搭建方式。比如有些用户可能偏好使用 InfluxDB、Grafana 的云版本，或者两者都用云版本。另一些用户可能决定把一切自托管在本地机器或 AWS EC2 虚拟机上。同样，Python 脚本既可以通过任务调度器自动化，也可以通过触发函数（如 AWS Lambda、Azure trigger 等）自动化。

## Grafana 为什么适合做远程信息处理看板？

在我们看来，Grafana + InfluxDB 是搭建远程信息处理看板的绝佳组合，因为：

1. Grafana 提供了市面上视觉上最吸引人的自定义看板。
2. Grafana 整套方案可以在几分钟内搭好，不需要编码经验。
3. Grafana 和 InfluxDB 都提供[免费云 starter](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，缩短了「到惊艳」的时间。
4. 两个工具都是开源的，同时也提供付费云方案以便利。
5. Grafana 前端可以完全自定义，无需写代码。
6. 100 多个 Grafana 插件提供了很大的灵活性，比如 geomap 可视化。
7. Grafana 变量让前端用户可以在不同设备之间轻松切换。
8. Grafana 原生告警让用户可以设置阈值，从而快速获知设备问题。

## 来自客户的用例

今天，我们的许多用户把 Grafana 作为处理 CAN bus 数据的核心工具之一。其中一部分收录在我们的[用户案例研究](https://www.csselectronics.com/pages/can-bus-data-logger-case-studies)里。

国际农业设备制造商 [Kverneland](https://www.csselectronics.com/pages/isobus-data-logger-iso-11783) 通过 CANedge2 和 3G/4G 路由器上传收割机的 CAN 数据。数据被上传到他们自己的 Azure blob 存储（经由 MinIO S3 网关）。通过 Azure trigger 函数，看板集成脚本被自动化执行，从而让新数据能在 Grafana 中被可视化。这支持了多种用例，包括远程调试设备问题。「CANedge2 让我们有机会直接从现场获取海量数据，而不必亲自跑到那里——这为我们节省了大量时间与成本，」Kverneland 团队写道。「而在我们的 Linux 服务器上运行自动化脚本之后，我们就可以毫不费力地直接可视化和分析这些数据。」

另一个例子是 [HAVELSAN](https://www.csselectronics.com/pages/can-bus-dashboard-telematics)，一家在国防、仿真、IT、国土安全和网络安全领域提供端到端技术方案的公司。该团队使用 CANedge2 定期上传无人地面车辆的数据。当设备进入指定 WiFi 路由器的覆盖范围时，它会自动把 SD 卡上的数据推送到团队的 S3 服务器。数据被处理并推送到 InfluxDB，供 Grafana 可视化。当观察到异常数据模式时，团队会下载相关日志文件，通过其它软件工具做深入分析。

## 结论

总体而言，我们与 Grafana 和 InfluxDB 的集成对许多终端用户来说已被证明是改变游戏规则的。展望未来，我们看到了进一步集成 Grafana 各种看板特性的巨大机会，比如 8.0 版本中作为 [Grafana Live](https://grafana.com/docs/grafana/latest/live/?pg=with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery&plcmt=in-text) 一部分引入的实时流式方案——它会让设备诊断、云端指标存储和基于故障的日志采集变得更健壮、更顺畅。

---

## 总结

- **难点不在可视化，在「解码 + 入库」这两段**：Grafana 与 InfluxDB 都能在几分钟内跑起来，真正耗人力的是把 MF4 里的原始帧变成带语义的时间序列。
- **DBC 是整条链路的语义来源**：没有它，入库的只是一堆 CAN ID 和字节。这也意味着换车型、换设备就要换 DBC，DBC 的版本管理应该和日志文件一起规划。
- **解耦存储是关键设计**：用 `fsspec` 抽象文件系统，同一份脚本既能读本地 SD 卡也能读 S3，这让「边缘记录 + 云端处理」的模式不用写两套代码。
- **自动化时机很自然**：脚本跑通之后，接到任务调度器或云函数触发器上即可，没有额外的服务要部署——这正好匹配「不托管服务器」的商业模式。
- **容易踩的坑**：InfluxDB 侧要留意高频数据的写入方式与字段（field）类型一致性，同一字段在不同 log 文件里被解成不同类型会让查询失效；另外自托管场景下 Grafana 与 InfluxDB 的版本要一起规划。
- 一句话：这套方案的本质是「用一段可自动化的脚本，把设备上的专有二进制翻译成标准时间序列」——Grafana 只是这条链路最末端最省事的那一段。
