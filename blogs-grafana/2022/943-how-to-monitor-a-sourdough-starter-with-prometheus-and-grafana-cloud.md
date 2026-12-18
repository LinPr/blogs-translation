# 用 Prometheus 和 Grafana Cloud 监控酸面团酵头

> 原文标题：How to monitor a sourdough starter with Prometheus and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/
> 发布日期：2022-06-10

---

## 核心要点

- 用一块 ESP32 开发板 + DHT11 温湿度传感器 + HC-SR04 超声波距离传感器，就能把酵母罐里的温度、湿度、酵头高度变成时序指标。
- 数据不再进 InfluxDB，而是直接写进 **Grafana Cloud 托管的 Prometheus**（底层由 Grafana Mimir 存储），在 Grafana 里出图并设告警。
- 高度是用「罐盖到酵头顶面」的距离反推的：HC-SR04 量程 2cm–4m、精度约 3mm，酵头体积翻倍时距离明显变化。
- 整套固件依赖 8 个 Arduino 库，其中 PrometheusArduino、PromLokiTransport、SnappyProto 都由 Ed Welch 编写，负责在 ESP32 上完成写入。
- 免费 Grafana Cloud 账号自带 10K metrics 额度，这个项目的数据量远低于上限。
- 关键告警是「酵头体积翻倍或开始回落」——那正是该喂养的信号。

## 导读

这是一篇把可观测性工具用到厨房的动手教程：作者在新冠封控期间养了酸面团酵头，先做了个 InfluxDB 版本，这次改造成 ESP32 → Grafana Cloud 托管 Prometheus → Grafana 的链路，并登上了 *Make* 杂志。文章按硬件接线、Arduino IDE 配置、库依赖、烧录上传、Grafana 建面板、物理装配的顺序一步步走完，读完你可以照着复现一套。真正有迁移价值的部分不是面包，而是「一个资源受限的微控制器如何直接向 Prometheus 兼容后端写入数据」这件事在各处的取舍。

一个嵌入式设备要直接写托管时序库，链路其实只有四段：

![传感器读数由 ESP32 采集，经 Arduino 库直接写入 Grafana Cloud 托管的 Prometheus 兼容后端，Grafana 再从同一实例里查询出图并触发告警。](/images/posts/grafana/943-how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/01-pipeline.svg)

两年前，我[在这个博客上坦白过一件事](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud&plcmt=in-text)：我就是封控期间在家做面包的那批人之一——甚至还自己养了一罐酸面团酵头。

就像一罐好的酸面团酵头——那种让面包发起来的含酵母混合物（我喜欢 [King Arthur Flour 的配方](http://kingarthurflour.com/recipes/sourdough-starter-recipe.)）——我对做面包的热爱只增不减。而监控酵头生长过程的乐趣，同样与日俱增。

作为 Grafana Labs 的软件开发工程师，加上天生好奇，当我第一次听说可以给酵头做一套监控系统时，就非要试一试。我的方案受 Christine Sunu 做的 [sourd.io](https://www.sourd.io/) 启发。整个过程我玩得很开心，于是在 Grafana Labs 博客上和大家分享，最近这份作品还上了 *Make* 杂志。

一套酸面团监控系统能帮你追踪酵头的温度、湿度和高度。我的装置用一块 ESP32 开发板，从贴在酵母罐盖上的传感器采集数据。测酵头高度用的是超声波距离传感器，测温湿度用的是 DHT11。

在早先那套装置里，我用 InfluxDB 存数据、用 Grafana Cloud 做看板。为了这篇博客和 *Make* 杂志，我把装置升级了：现在采集到的数据会送进 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里的 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——那个存储 Prometheus 指标的开源时序数据库——然后在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里以漂亮的图表呈现。在 Grafana 中，你可以观察指标随时间的变化，甚至可以设置告警，提醒你什么时候该喂酵头了。

> 💡 **译注**：这里有个容易被忽略的架构变化——从「自建 InfluxDB + Grafana Cloud 做图」改成「数据直接写进托管 Prometheus」。前者需要自己维护一个带认证、备份、容量规划的数据库；后者把这层运维交给了托管服务，代价是设备端必须按 Prometheus 的写入协议（remote write / push）发数据，而不是任意的 HTTP POST。这也是为什么后文的库清单里会出现 SnappyProto——Prometheus remote write 的请求体是 Snappy 压缩的 protobuf。

## 酸面团酵头监控：装置搭建

### 安装软件

第一步，在电脑上安装 [Arduino IDE](https://www.arduino.cc/)。我用的是 1.8.10 版，因为新版本在 macOS Monterey 上会报错。Arduino 论坛里推荐用 1.8.10 作为解决方案，对我确实有效。

第二步，如果你的操作系统无法自动识别 USB 串口，多半需要装 [CP210x USB to UART Bridge VCP Driver](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers)。这个驱动的作用是让电脑能和 ESP32 开发板通信。同样地，我这边是 macOS Monterey，必须手动装。

### 配置 Prometheus 数据库

接下来很关键的一步，是准备一个用来存放传感器数据的数据库。这个项目里我们用 Grafana Cloud。

先打开 [Grafana Cloud 注册页](https://grafana.com/auth/sign-up/create-user?pg=how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud&plcmt=in-text)，创建一个免费账号，它自带 10K metrics 额度和用于可视化的 Grafana。账号建好之后，你就能看到控制台，里面有托管的 Grafana 和 Prometheus 实例。

完成后，点击 Prometheus 卡片旁边的 **Send Metrics** 按钮，创建一个新的 API key。把这个 API key 和 User 信息一起记下来，稍后我们会用它们把数据发到数据库。

### 把传感器接到开发板

#### DHT11 传感器

DHT11 是一款非常基础、便宜的传感器，由两部分组成——一个湿度传感器和一个热敏电阻。它可以用来测量酵头所处环境的状况。

如果你买的是 DHT11 模块，会看到 3 个或 4 个引脚。4 脚版本里有一个引脚不会被用到。买到 4 脚版本也不用担心——你多半只是单买了一个裸传感器。我也遇到过这种情况，这问题很好解决：第三个引脚不接就行。

我们按下面的方式接线：

- Vcc 引脚接开发板的 3.3V
- 数字引脚接开发板的 32 号引脚
- Gnd 引脚接开发板的 Gnd

#### HC-SR04 传感器

HC-SR04 超声波传感器提供 2cm–4 米的测量范围，精度约 3mm。它用来测量酵头距离罐盖有多远，从而算出它的上涨和/或回落。HC-SR04 有 4 个引脚，按下面的方式接 ESP32：

- Vcc 引脚接开发板的 5V
- Trig 引脚（发送信号）接开发板的 4 号引脚
- Echo 引脚（接收信号）接开发板的 5 号引脚
- Gnd 引脚接开发板的 Gnd

## 给酸面团监控系统写程序

接下来你需要写一个程序并上传到开发板，它负责从传感器取数并发给 Prometheus 兼容的数据库。用 microUSB 线把 ESP32（连同已接好的传感器）连到电脑上。

### 配置 Arduino IDE 以支持 ESP32

打开 Arduino IDE。如果你用的是 ESP32 而不是 Arduino 板，需要添加一份板级定义来支持 ESP32。进入 **Arduino > Preferences**，在 **Additional Boards Manager URLs** 输入框里加上 <https://dl.espressif.com/dl/package_esp32_index.json>。这份开源板级定义提供了对 ESP32 编程的支持。

然后进入 **Tools -> Boards -> Boards Manager**，添加 ESP32 的 board manager。

接着在 **Tools -> Boards** 里选择 ESP32 Pico Kit 板。这告诉 Arduino IDE 在编译固件镜像时该用哪套 profile 和基础库，以及如何把它烧进板子。确认一下 **Tools -> Port** 子菜单里已经选中了新的 COM 口。

### 添加库

这个项目要用到以下库：

- DHT sensor library by Adafruit
- HCSR04 by Martin Sosic
- Adafruit Unified Sensor by Adafruit
- ArduinoBearSSL by Arduino
- ArduinoHttpClient by Arduino
- PrometheusArduino by Ed Welch
- PromLokiTransport by Ed Welch
- SnappyProto by Ed Welch

进入 **Sketch -> Include Library -> Library Manager** 把它们全部装上。继续下一步之前，请确认八个库都已安装。

### 创建程序

你可以从 [GitHub](https://github.com/ivanahuckova/sourdough_monitoring_grafana) 下载这个 sketch。目录里有两个重要文件：*config.h* 和 *sourdough_monitoring_grafana.ino*。第一个文件存放变量，第二个是主程序。

**文件 config.h** 在这里填你的变量：

- Wi-Fi 名称和密码，让 ESP32 能连上网络
- 你的 user id，填到 GC\_PROM\_USER
- 你的 API key，填到 GC\_PROM\_PASS

**文件 sourdough\_monitoring\_grafana.ino** 下面是程序代码，注释里说明了每一段的作用。

## 把程序上传并运行到 ESP32

现在把一切串起来。

点击打开按钮（向上的箭头），选 **Open**，找到 **sourdough\_monitor\_grafana.ino** 并打开。

然后进入 **Tools -> Serial Monitor** 打开串口监视器。它能让我们看到开发板输出的调试信息。把底部端口速率设为 115200。

最后，用 IDE 窗口顶部工具栏里的 **Upload** 按钮（向右的箭头）编译并上传程序到 ESP32。

上传完成后，串口监视器会显示：

- 启动过程和 Wi-Fi 连接情况
- 提交指标的结果

如果一切配置正确，你很快就能在 Prometheus 兼容数据库里看到进入的数据。

## 在 Grafana 里可视化酵头监控数据

数据已经在往 Prometheus 流了，接下来在 Grafana 里做可视化。在 Grafana Cloud 页面上点 **Log In** 即可打开 Grafana。

接着我们创建看板。点击 **Create dashboard**、**Add a new panel**，选择你的 Prometheus 数据源。如果你不熟悉 Prometheus 查询语言，可以点开 **Metrics** 浏览器，直接挑选想要的指标。

### 把监控装置装到酵母罐上

接下来是动手环节。下面的做法只是我把电子件装进罐子的方式，肯定有更好的方案，你可以随意发挥。

取下罐盖，小心地开两个孔：一个在盖子中央，给超声波传感器；另一个稍小的孔开在旁边，给 DHT11。

把超声波传感器放进 HC-SR04 支架里，然后粘到盖子上方。用双面胶把 DHT11 贴在盖子内侧，让它朝向罐内。

用热熔胶把 ESP32 小心地粘到 HC-SR04 支架顶部。注意只粘在 ESP32 支撑的延伸部分上，不要把胶打到板子本身。

装好之后就是这样！把它放在厨房（或任何你放酵头的地方），插上 USB 充电器。

*注：拍完这张照片后，我加了一个用塑料瓶剪出来的罩子，避免酵头因为盖子上的孔而变干。*

## 怎么看 Grafana 看板

Grafana 里的数据会告诉你更多关于酵头生长环境以及酵头本身的信息。图表里可以看到罐内的温度和湿度，它们可能和房间里的条件不同。温度越高，酵头长得越快，你喂它的频率也越高。

此外，我一直在观察酵头的高度：当它体积翻倍或开始回落时，我就知道该喂了。我其实在 Grafana 里设了告警，在这些情况发生时会通知我。

非常希望你去试一试，然后告诉我效果如何！另外，如果你有一些好玩有趣的 IoT 点子，我会 **非常** 想听。直接在 [@ivanahuckova](https://twitter.com/ivanahuckova?lang=en) 上给我发消息吧。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 和看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **链路极短**：传感器 → ESP32 → Prometheus 兼容后端 → Grafana，中间没有网关或自建数据库，设备直接说写入协议。
- **高度是间接量**：超声波测的是到罐盖的距离，指标的价值来自「距离随时间的变化」，而不是绝对值，所以面板要画趋势而不是当前读数。
- **库是关键依赖**：Arduino 这边真正干活的是 PrometheusArduino + PromLokiTransport + SnappyProto 三件套，缺一个都写不进去；换别的后端时要先确认对应的传输库存在。
- **免费额度够用**：单设备、每分钟级采样，离 10K metrics 的上限很远，这类个人项目不必自建 Prometheus。
- **告警比看板更有用**：人会忘记看图表，但「体积翻倍或开始回落」的告警能直接告诉你该喂了——同一套告警机制在真实系统里就是「资源饱和」「错误率抬升」这类信号。
