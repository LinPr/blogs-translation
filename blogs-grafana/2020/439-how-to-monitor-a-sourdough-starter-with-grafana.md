# 如何用 Grafana 监控酸面团酵头

> 原文标题：How to monitor a sourdough starter with Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-a-sourdough-starter-with-grafana/
> 发布日期：2020-06-18

---

## 核心要点

- 这是一套完整的端到端 IoT 实践：DHT11 测温湿度、HC-SR04 超声波测酵头涨高、ESP32 采集并上传、InfluxDB Cloud 存储、Grafana 出图。
- 硬件成本极低：DHT11 + HC-SR04 + ESP32-PICO-KIT V4 + 7 根杜邦线 + micro USB 线与充电头，另需一个能开孔的罐子盖。
- 软件栈是 Arduino IDE 1.8.10（新版在 macOS Catalina 上报错）+ CP210x USB-UART 驱动 + InfluxDB Cloud（免费额度可存 30 天数据）。
- InfluxDB 侧要准备三样东西：一个 bucket、一个只写权限 token（给 ESP32）、一个只读权限 token（给 Grafana）。
- Grafana 侧的关键坑：InfluxDB 数据源本身不支持 token 认证，必须装 **Flux [BETA] data source** 插件，填 organization ID、bucket 和 token。
- 灵感来自 Christine Sunu 的 [sourd.io](https://www.sourd.io/)，作者强调这是她第一个 IoT 项目。

## 导读

这篇不是可观测性平台的功能介绍，而是一个把「传感器 → 微控制器 → 时序数据库 → 仪表盘」整条链路亲手搭一遍的教程，回答的问题是「一个没做过 IoT 的开发者，能不能用一个周末把物理世界的数据搬上 Grafana」。结论是能，而且路径很短：ESP32 采集、InfluxDB Cloud 免费额度存数、Grafana 用 Flux 插件查询。读完之后你不仅知道该买哪几个零件、引脚怎么接、Arduino IDE 要加哪个 board 定义，还能看清这套「设备直写云端时序库」的架构在真实项目里的分工——以及它牺牲了什么（没有本地缓冲、没有设备管理、token 直接写在固件里）。

---

> 由于一处编辑错误，本文早期版本的标题中提到了 [Prometheus](https://grafana.com/oss/prometheus/)。这个事实性错误已被更正，我们也增加了流程检查以避免今后再出现类似问题。

我得坦白一件事：我就是那种在新冠病毒封锁期间在家做面包的人。我甚至自己养了一罐酸面团酵头（sourdough starter）。

如果你不知道的话，starter 是一种用来让面包发酵的含酵母混合物（基本配方在[这里](https://www.kingarthurflour.com/recipes/sourdough-starter-recipe)）。它用面粉和水做成，但需要在一两周的时间里定期「喂养」并倒掉一部分，才能养到可用。整个过程要好几周，但最终绝对值得。

作为 Grafana Labs 的一名软件开发工程师，我又特别喜欢搞清楚身边的事物是怎么运作的，所以当我听说可以给酸面团酵头做一套监控系统时，我必须试一试。（据说这能提升酵头的品质和面包的口感。）于是在我们的 Hack Days 上，我决定把养酵头这件事推进到下一个层次。

我做这套系统的灵感来自 Christine Sunu 创建的 [sourd.io](https://www.sourd.io/)，它也是我参与的第一个 IoT 项目。整个过程我太享受了，所以想分享给所有人——尤其是那些想试试 IoT 开发的人。搭建其实很简单，我带你走一遍。

整套系统的数据链路如下：

{{< figure src="/images/posts/grafana/439-how-to-monitor-a-sourdough-starter-with-grafana/01-iot-flow.svg" caption="数据链路：DHT11/HC-SR04 采集后由 ESP32 带着 write token 写入 InfluxDB Cloud，Grafana 再通过 Flux 数据源用 read token 只读查询。" >}}

## 硬件

要搭这套酸面团监控系统，你需要：

- 1 个 DHT11 传感器模块，用于测量温度和湿度
- 1 个 HC-SR04 超声波距离传感器，用于测量酵头涨高
- 2 个 HC-SR04 固定座
- 1 块 ESP32-PICO-KIT V4 开发板
- 7 根 M-F 杜邦线
- 1 根 micro USB 线
- 1 个 USB 充电头

另外还需要：1 个中等大小的罐子装酵头，配一个可以开孔的盖子；一个能在盖子中间开孔的工具；热熔胶枪、强力胶或双面胶带（最好都有）。

## 软件

你需要安装 [Arduino IDE](https://www.arduino.cc/)，这是一个用来给 Arduino 兼容板编写并上传程序的平台。我装的是 1.8.10 版，因为更新的版本在我用的 OS Catalina 上会报错。1.8.10 工作正常。

如果你的操作系统无法自动识别 USB 串口，你大概需要安装 [CP210x USB to UART Bridge VCP Driver](https://www.silabs.com/products/development-tools/software/usb-to-uart-bridge-vcp-drivers)。（我在 OS Catalina 上就得装它。）这个驱动的作用，是让你的电脑能和 ESP32 开发板通信。

## 数据库搭建

下一个重要步骤是准备一个数据库来存传感器数据。我选了 InfluxDB 这个时间序列数据库，它对 IoT 项目来说通常是很热门的选择。你可以很方便地开一个 [InfluxDB Cloud](https://www.influxdata.com/products/influxdb-cloud/)，免费额度可以存 30 天数据。

InfluxDB Cloud 跑起来之后，你需要配置以下几样东西：

- 一个 bucket，即存放传感器时序数据的具名位置。我为酸面团数据专门建了一个叫 `arduino` 的 bucket。
- 一个对存储数据的 bucket 有写权限的 token，给监控系统用。
- 一个对存储数据的 bucket 有读权限的 token，给 Grafana 用。

> 💡 **译注**：这里为什么要拆成两个 token，而不是一个读写都行的？因为这两个 token 的使用场景风险完全不同：写 token 会被烧进 ESP32 的固件里，设备一旦被人拆开、或者固件被导出，泄露的就是它；读 token 只存在 Grafana 的数据源配置里，泄露了能看数据但不能伪造数据。InfluxDB 的 token 作用域是 per-bucket 的，所以「最小权限 + 按用途分权」在这里几乎不花成本——但反过来，只要有人拿到写 token，他就能往你的时序库里灌任意数据，把 dashboard 和告警一起带偏，这也是为什么这套架构在生产环境里通常还要在中间加一层网关。

## 接线

现在该把东西组装起来了。

**DHT11 传感器模块** 这是一个非常基础、非常便宜的传感器，由两部分组成：湿度传感器和热敏电阻。它可以测量酵头所处环境的温度和湿度。

如果你买的是 DHT11 模块，它会有三个引脚。如果你看到四个针脚也不用担心——你多半是买了一个裸传感器。我也遇到过这种情况，解决起来很简单：第三个引脚不用就行。

按下面的方式连接引脚：

- Vcc 引脚接板子上的 3.3V
- Digital 引脚接板子上的 pin 32
- Gnd 引脚接板子上的 Gnd

**HC-SR04 超声波距离传感器** 这个传感器提供 2cm 到 4m 的测量范围，精度大约 3mm。它用来测量酵头距离盖子的距离，从而算出涨高和/或回落。

HC-SR04 有四个引脚，接到开发板的方式如下：

- Vcc 引脚接板子上的 5V
- Trig 引脚（发送信号）接板子上的 pin 4
- Echo 引脚（接收信号）接板子上的 pin 5
- Gnd 引脚接板子上的 Gnd

## 编程

传感器和开发板就绪之后，你需要写一个程序：从传感器读取数据并发送到 InfluxDB。用 micro USB 线把连着传感器的 ESP32 板接到电脑上。

### 第 1 步：让 Arduino IDE 支持你的 ESP32 板

打开 Arduino IDE。如果你用的是我推荐的 ESP32 板（而不是 Arduino 板），你需要添加一个 board 定义来支持 ESP32。进入 Arduino > Preferences，把 URL *<https://dl.espressif.com/dl/package_esp32_index.json>* 加到 **Additional Boards Manager URLs** 输入框里。这个开源 board 定义让 IDE 具备给 ESP32 板编程的能力。

然后进入 Tools > Boards > Boards Manager，添加 ESP32 board manager。

接着在 Tools > Boards 里选择 ESP32 Pico Kit 板。这一步告诉 Arduino IDE：编译固件镜像时该用哪个 profile 和基础库，以及如何把镜像烧到板子上。确认在 Tools > Port 子菜单里你选中的是新的 COM 口。

### 第 2 步：添加库

这个项目要用到以下库：Adafruit 的 DHT sensor library、Adafruit 的 Adafruit Unified Sensor、Fabrice Weinberg 的 NTP Client、Martin Sosic 的 HCSR04。

进入 Sketch > Include Library > Library Manager 把它们全部装上。进入下一步之前，确认这些库都已安装。

### 第 3 步：写一个程序

Sketch 是 Arduino 对「上传到板子上并运行的代码单元」的称呼。你需要的 sketch 可以从我的 [github](https://github.com/ivanahuckova/sourdough_monitor) 下载。

在我创建的目录里，你会找到两个重要文件：**sourdough\_monitor.ino** 和 **config\_template.h**。第一个是你的程序，第二个用来存变量。

**文件 config.h：**

1. 把 config\_template.h 重命名为 config.h
2. 填入你的变量：

- 你的 WiFi 名称和密码，让 ESP32 能连上网
- 你的 InfluxDB 信息——host、organization id、token、bucket
- Root Certificate

**文件 sourdough\_monitor.ino：**

程序代码就是 [sourdough\_monitor.ino](https://github.com/ivanahuckova/sourdough_monitor)，里面逐段写了说明每一部分作用的注释。

> 💡 **译注**：为什么固件里要填 Root Certificate 而不是直接关掉证书校验？ESP32 走 HTTPS 连 InfluxDB Cloud 时，默认没有完整的根证书库；把根证书（CA 公钥）编译进固件，设备才能验证服务端证书确属 InfluxDB 而非中间人。反过来，把 TLS 校验关掉（不少网络教程的做法）会让同一局域网里任何人都能冒充服务端、顺手拿走 write token——对一个会把数据写进你库里的小设备，这是最不该省的一步。

### 第 4 步：把程序上传到 ESP32 并运行

让我们把这一切串起来！💪

点击打开按钮（向上的箭头），选 Open，找到你的 **sourdough\_monitor.ino** 文件并打开。

然后进入 Tools > Serial Monitor 打开它，这样你能看到板子输出的调试信息。把底部的端口速率设为 115200。

最后，用界面上的 Upload 按钮（指向右的箭头）编译并上传程序到 ESP32。

上传完成后，Serial Monitor 会显示：

- 启动与连接 WiFi 的过程
- 提交指标的返回结果

如果一切配置正确，你很快也会在 InfluxDB 里看到流进来的数据。

## 在 Grafana 里做数据可视化

数据已经在往 InfluxDB 里流之后，就该在 Grafana 里做可视化了。按[安装指南](https://grafana.com/docs/grafana/latest/installation/)把它装好。

遗憾的是，InfluxDB 数据源不支持 token 认证，所以你需要装 [Flux [BETA] data source](https://grafana.com/grafana/plugins/grafana-influxdb-flux-datasource) 插件。填好 organization ID、bucket 和 token，保存数据源。

接下来创建 dashboard。Flux 数据源带一个与其云控制台兼容的查询编辑器，你可以直接把 InfluxDB 查询编辑器里的语句复制粘贴过来。

## 罐子监控装置

该动手做手工了。👷‍♀️ 下面是我安装罐子的做法，但我相信一定有比这好得多的方式，请随意发挥。

罐子本身先放一边，因为这里全都是关于盖子的。在盖子中间小心地开一个 2cm x 5cm 的孔给 HC-SR04，再在旁边开一个小一点的孔给 DHT11。

把 HC-SR04 传感器装进一个 HC-SR04 固定座，再把第二个固定座叠在它上面。把这些带传感器的固定座粘到盖子上。用双面胶把 DHT11 粘到盖子上，让它朝向罐子内部。

用热熔胶小心地把 ESP32 板粘到 HC-SR04 固定座顶部。注意只粘 ESP32 板架住的那几处凸起部分，不要粘板子本身。

下面是它应该长成的样子。（后来我又用剪开的塑料瓶加了个罩子，防止酵头从盖子上的孔里干涸。）

把罐子放在厨房——或者你打算放酵头的任何地方——插上 USB 充电头。

现在你就可以加入酵头的原料，开始监控进度了。

用这个被监控的酵头烤出来的面包，是我到目前为止烤得最好的一次。我不能说这跟监控系统有关，因为我喂养酵头的方式并没有变，但它确实很好吃。

我真心希望你去试试，然后告诉我效果如何。另外，如果你有一些有趣好玩的 IoT 想法，我也非常乐意听！

---

## 总结

- **链路极短，适合练手**：传感器直连 ESP32、直写云端 InfluxDB、Grafana 只读消费，中间没有任何网关或缓冲，是理解「设备 → 时序库 → 面板」最省事的样本。
- **两个 token 是这套设计的权限边界**：写 token 烧在固件里、读 token 只在 Grafana 里，泄露面因此被拆开；生产场景若不接受把凭据写死在设备上，就要自己在中间加一层代理。
- **Grafana 侧必须走 Flux**：InfluxDB 插件不支持 token 认证，接 InfluxDB Cloud 只能用 Flux [BETA] 数据源，且查询要写成 Flux 而不是 InfluxQL——这是迁移时最容易踩的坑。
- **没有本地缓冲意味着断网即丢数**：ESP32 直接 POST 到云端，WiFi 中断期间的采样不会被补发；要留数据就得自己加 SD 卡或本地队列。
- **传感器选型决定数据含义**：HC-SR04 测的是距离，涨高是「罐口到酵头表面」的差值，换算依赖罐子的几何尺寸，换罐子等于换标定。
- 一句话：这是一篇用面包讲清楚 IoT 数据管道的教程，硬件与云端的分工比代码本身更值得记住。
