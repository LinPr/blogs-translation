# 用自定义 Grafana 仪表盘和 MQTT 插件可视化实时 CAN 转 USB 数据

> 原文标题：Visualize real-time CAN-to-USB data via custom Grafana dashboards and the MQTT plugin
> 原文链接：https://grafana.com/blog/visualize-real-time-can-to-usb-data-via-custom-grafana-dashboards-and-the-mqtt-plugin/
> 发布日期：2024-11-09

---


## 核心要点

- 例如，一条 CAN 总线上有几百个（甚至几千个）唯一参数是很正常的——其中一些可能以超过 500 Hz 的频率广播
- CANmod.router：接入 4 路 CAN 总线，通过 CAN 或 USB 输出
- 这通常通过支持 CAN 转 USB 流式传输的设备加上软件/API 工具来完成
- MQTT topic 定义为「[COM 端口]/[消息名]」，所以每个数据源和每条 CAN 消息都有唯一引用
- CANmod.gps：测量 GPS/IMU 数据，通过 CAN 或 USB 输出

## 导读

*Martin Falch 是 CSS Electronics 的共同所有人兼销售与市场负责人，CAN 总线数据方面的专家。Martin 与各行业（汽车、重载、海事、工业）的终端用户——通常是 OEM 工程师——紧密合作。他热衷于数据可视化，一直在推动 CANedge/CANmod 与 Grafana 仪表盘通过多种数据源的集成。*（全文分 2 个小节展开。）

---

在 CSS Electronics，我们开发专业级、易用的 [CAN 记录仪、CAN USB 接口，以及传感器转 CAN 模块](https://www.csselectronics.com/pages/can-bus-hardware-products)。为此我们依赖 [CAN 总线](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial)——一种用于在[卡车](https://www.csselectronics.com/pages/j1939-data-logger-wifi-telematics-fleet-management)、[汽车](https://www.csselectronics.com/pages/obd2-data-logger-sd-memory-convert)、[船舶](https://www.csselectronics.com/pages/marine-telematics-boat-data)、[机器人](https://www.csselectronics.com/pages/canopen-data-logger)等内部通信传感器数据的协议。

我们的终端用户主要是在现代汽车、博世、约翰迪尔这类汽车或工业设备制造商工作的工程师。这些用户常常需要实时可视化设备数据，以诊断问题、监控性能，或在某些条件出现时检测并告警。这通常通过支持 CAN 转 USB 流式传输的设备加上软件/API 工具来完成。

然而，传统的 CAN-USB 流式处理软件在「用可定制仪表盘可视化实时数据」这件事上并不擅长，而这正是越来越多用户感兴趣的。

为了解决这个问题，我们使用了 Grafana 的 [MQTT 数据源插件](https://grafana.com/grafana/plugins/grafana-mqtt-datasource/?pg=visualize-real-time-can-to-usb-data-via-custom-grafana-dashboards-and-the-mqtt-plugin&plcmt=in-text)以及我们的 Python API，让用户能在不到五分钟内搭好自定义的 CAN-USB 流式仪表盘。

## CSS Electronics 的方案：Grafana + MQTT

开始之前，你需要一台能通过 USB 把 CAN 数据实时流式传到 PC，同时又能与开源 [python-can](https://github.com/hardbyte/python-can) 库集成的设备。

满足这些条件的产品很多，包括我们的 CANmod 系列：

- [CANmod.router](https://www.csselectronics.com/products/4x-can-bus-router-fd-converter-gateway-usb)：接入 4 路 CAN 总线，通过 CAN 或 USB 输出
- [CANmod.gps](https://www.csselectronics.com/products/gps-to-can-bus-gnss-imu)：测量 GPS/IMU 数据，通过 CAN 或 USB 输出
- [CANmod.temp](https://www.csselectronics.com/products/thermocouple-to-can-bus)：测量温度数据，通过 CAN 或 USB 输出
- [CANmod.input](https://www.csselectronics.com/products/analog-to-can-bus-digital-pulse)：测量模拟/数字/脉冲信号，通过 CAN 或 USB 输出

我们与 python-can 的集成让 CAN 总线接口的终端用户能通过简单的 Python 脚本实时收发原始 CAN 帧。进一步地，原始数据可以借助 DBC 文件解码成人类可读的信号/参数，比如温度和速度。[DBC 文件](https://www.csselectronics.com/pages/can-dbc-file-database-intro)就是一个文本文件，里面存有针对特定车型、如何把应用的原始 CAN 总线帧翻译过来的信息。

在 python-can 之上，我们写了一个小小的 `can2mqtt.py` 脚本（不到 100 行），让终端用户指定某个 CAN-USB 接口（以及一个 DBC 文件），对 CAN 数据流做实时的解码，并把解码后的参数转发到 MQTT broker。有了这套设置，用户就能用 MQTT 数据源插件在 Grafana 仪表盘里可视化数据。该脚本可以在我们设备的 Python API 文档中找到。

### 多设备与远程可视化

CAN-USB-MQTT 这套方案可以并行部署多次，以接入多个设备数据源。例如，你可能想可视化三个温度转 CAN 模块（[CANmod.temp](https://www.csselectronics.com/products/thermocouple-to-can-bus)）的数据。只要引用各自的 COM 端口并并行多次运行这个命令行脚本，就能轻松做到。MQTT topic 定义为「[COM 端口]/[消息名]」，所以每个数据源和每条 CAN 消息都有唯一引用。

在最简单的部署里，用户可以在同一台 PC 上跑起所有东西：

- 连接 CAN-USB 设备
- 运行 Python 脚本
- 部署 MQTT broker
- 在本地运行 Grafana

不过，通过端口转发把数据开放到本地 WiFi 网络或互联网上也很容易。这自然开启了远超临时分析的大量用例，因为数据现在可用于远程数据可视化、车联网（telematics）、预测性维护等等。

在 Grafana 内，仪表盘可以设置为只显示最近 X 秒的数据，从而在时序图、仪表盘（gauge）、stat 等可视化上呈现漂亮的实时视图。

### 管理复杂数据：变量、仪表盘拆分与告警

实时 CAN 总线数据可视化带来一些独特的挑战。

例如，一条 CAN 总线上有几百个（甚至几千个）唯一参数是很正常的——其中一些可能以超过 500 Hz 的频率广播。当然，不该用 MQTT 数据源插件同时可视化所有这些数据，因为那样根本无法分析，还会拖垮仪表盘性能。

相反，要用 [Grafana 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=visualize-real-time-can-to-usb-data-via-custom-grafana-dashboards-and-the-mqtt-plugin&plcmt=in-text)创建动态下拉菜单，用于选择在某些图上要可视化哪些信号。例如，仪表盘上可以有一个下拉菜单，让终端用户选择在某个面板中可视化哪个信号。这样，一个单面板仪表盘就能灵活地可视化数百个不同信号——同时保持简洁与高性能。

另一种管理数据的方式是为每一类分析创建单独的仪表盘。例如，工程师可能创建五个各自面向特定分析的仪表盘，每个都包含多个面板，以及按特定方式对比才有意义的信号。然后用户可以用 Grafana 的[仪表盘链接](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/manage-dashboard-links/?pg=visualize-real-time-can-to-usb-data-via-custom-grafana-dashboards-and-the-mqtt-plugin&plcmt=in-text)快速在仪表盘之间跳转。

处理海量数据时，自动检测某些事件可能也很有意义。遗憾的是，这无法直接通过 MQTT 数据源插件实现。不过你可以在承担集成工作的 Python 脚本里直接实现（并用插件以实时可视化作为通知的补充）。另一种选择是，市面上有多种基于 MQTT 的告警系统可以集成进现有工作流。

为了说明一些潜在用例，我们简要看两个常见场景。

## 搭建基于 CAN 的监控与告警系统

在很多生产、测试或开发场景中，你可能需要部署一个自动化脚本，记录原始 CAN 数据、解码它，并对数据中的某些模式作出反应。

例如，你可能有一个对温度敏感的工艺，这时可以部署一个或多个 CANmod.temp 单元测量温度，然后把数据流式传到 PC——并在越过某些阈值时发送告警。

或者，你可以用 CANmod.router 在汽车实验测试中记录 CAN 总线数据，并编写脚本，在某些预定义事件发生时发送特定的基于 CAN 的命令。数据可以通过 Grafana 和 MQTT 可视化，从而在脚本化反应之外，还能清晰地呈现告警条件。

### 在多个自定义仪表盘中可视化车辆数据

在汽车实验测试中，你常常需要可视化原型车上多条 CAN 总线的数据。追踪所有数据可能很复杂，而大多数 CAN-USB 软件工具提供的可视化选项很有限。

不过，有了我们给 Grafana 写的 MQTT 插件，你可以轻松部署自定义 Grafana 仪表盘来展示 CAN-USB 设备的数据。特别是，你可以创建各自针对特定车辆分析的自定义仪表盘，并在它们之间轻松跳转。

另外，你既可以在主机 PC 上本地部署，作为开发/诊断工具，也可以对 MQTT 数据流做端口转发以支持远程访问（例如分享给远程工程团队）。

下图示意 CAN-USB 到 Grafana 的数据链路：

```
  车辆 / 设备                  PC（本地）
  ┌──────────────┐   USB    ┌───────────────────────────────────────┐
  │ CAN 总线      │         │  can2mqtt.py（< 100 行）              │
  │  ┌─────────┐ │          │   python-can ──▶ 原始 CAN 帧          │
  │  │ 0x1A2…  │ │─────────▶│        │                              │
  │  └─────────┘ │          │        ▼  DBC 文件解码                 │
  │  CANmod.*    │          │   可读参数（温度 / 速度 / GPS）        │
  └──────────────┘          └────────────────┬──────────────────────┘
                                             │ publish
                                             ▼
                              ┌──────────────────────────────┐
                              │ MQTT broker                  │
                              │ topic = COM 端口/消息名       │
                              └──────────────┬───────────────┘
                                             │ subscribe
                                             ▼
                              ┌──────────────────────────────┐
                              │ Grafana + MQTT 数据源插件      │
                              │  最近 X 秒窗口 → 时序图 / gauge│
                              │  变量下拉选择信号              │
                              └──────────────────────────────┘
```

> 💡 **译注**：这个案例有意思的地方在于它把 Grafana 用在了「非运维」领域。关键在于 CAN 数据和指标数据的形态高度相似：都是「带时间戳的数值序列 + 一组标识」。MQTT 的 topic 结构（`COM3/EngineSpeed`）恰好能映射成 label，于是时序库那套「按标签筛选、按时间聚合」的能力就直接复用了。代价是 MQTT 插件只做「订阅并展示」，没有求值引擎，所以阈值判断必须放在 Python 侧或外部告警系统里——这也是文中明确指出告警不能直接用插件实现的原因。

*想把你的 Grafana 故事和仪表盘分享给社区？给我们写信：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

**关键结论**

- 例如，一条 CAN 总线上有几百个（甚至几千个）唯一参数是很正常的——其中一些可能以超过 500 Hz 的频率广播
- CANmod.router：接入 4 路 CAN 总线，通过 CAN 或 USB 输出
- 这通常通过支持 CAN 转 USB 流式传输的设备加上软件/API 工具来完成

**行文脉络**

- CSS Electronics 的方案：Grafana + MQTT
- 搭建基于 CAN 的监控与告警系统

*（本段由正文结构与核心要点自动整理。）*
