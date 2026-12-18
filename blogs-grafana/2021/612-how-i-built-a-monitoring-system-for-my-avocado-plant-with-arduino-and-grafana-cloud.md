# 我用 Arduino 和 Grafana Cloud 给牛油果搭了一套监控系统

> 原文标题：How I built a monitoring system for my avocado plant with Arduino and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-i-built-a-monitoring-system-for-my-avocado-plant-with-arduino-and-grafana-cloud/
> 发布日期：2021-03-09

---

## 核心要点

- 一棵 ESP32 开发板 + 4 个传感器模块，就能把**株高、气温、空气湿度、土壤湿度、光照**五个量全部采到。
- 存储侧同时用了 **Graphite 和 Loki**，并为两者各建一个 API key；Grafana Cloud 免费层给的 10,000 series 和 50GB 日志对这个项目绰绰有余。
- 编程只是「读传感器 → 组数据 → 带 API key 推送到两个后端」三步，`setup()` 跑一次、`loop()` 反复跑，整份 sketch 放在 GitHub 上。
- 关键的工程细节不在代码里而在接线上：土壤湿度传感器的 VCC 故意接到 GPIO 17 而不是电源脚，目的是**防电极电解腐蚀**。
- 8×8 LED 点阵把状态直接显示在花架上——土壤干了或温度越界就出哭脸，条件合适才是笑脸，不需要打开 Grafana 也能一眼看到。

## 导读

这篇是一次 Grafana hack day 的产物：作者想给自己「喜欢但不会养」的牛油果做一套监控，于是把问题拆成「该测哪些量」「用哪些硬件」「数据往哪存」「怎么在 Grafana 里看」四步。结论很朴素——DIY IoT 监控的难点不是云，也不是仪表盘，而是先想清楚哪几个变量能真正描述这棵植物的状态，剩下的部分用一块 ESP32 和 Grafana Cloud 免费层就够了。读完你能拿到一份完整的物料清单、一份可抄的引脚表和接线思路，以及一个判断：什么时候该用 Graphite 存指标、什么时候该把数据丢进 Loki。

---

几个月前，在 Grafana 的 hack days 期间，我做了自己的第一套监控方案：[酸面团发酵监控系统](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/)。搭起来特别有意思，我也很享受这个过程。所以当下一场 Grafana hack day 临近时，我开始琢磨：下一套监控系统做点什么好？我想多了解什么？想在哪些方面做得更好？说实话，我没费什么劲就想到了——我环顾四周，它们就在那儿：我那些心爱的植物，我确实喜欢它们，但也确实不知道怎么照顾它们。于是我决定尽我所能去理解它们，做一套**植物监控系统**。具体来说，是给我的牛油果做监控。

## 要监控什么？

每次开始一个监控项目，我都会先写下一张变量清单，列出那些能让我更了解目标系统的量。在这个项目里，就是植物的对外表现，以及它生长的环境。我的目标是尽量多列，然后再判断哪些真的可测、哪些是我有能力做出来的。这次我打算监控：

- **植株高度**
- **气温**
- **空气湿度**
- **土壤湿度**
- **光照条件**

## 硬件

搭建这套牛油果监控系统，我用到了：

- 1 块 **ESP32 WiFi Bluetooth 4MB Flash UNO R3** 开发板
- 1 个 **HC-SR04** 超声波测距传感器，测植株高度
- 1 个 **DHT22** 传感器模块，测环境温湿度
- 1 个 **土壤湿度（Soil Moisture）** 传感器模块，测土壤含水量
- 1 个 **TEMT6000** 光照传感器，测光照强度
- 1 块 **LED display MATRIX MAX7219**，把植物当前状态直接显示在监控系统上
- 1 块 **25 点面包板**
- 若干 **M-F 杜邦线**
- 1 根 **micro USB 线**
- 1 个 **USB 充电器**

你还需要：

- 1 个 **植物花架**，把所有东西组装起来，构成这套监控系统

## 软件

你需要安装 [Arduino IDE](https://www.arduino.cc/)，这个开源电子平台把硬件和软件都做得很好上手。Arduino 负责编译代码并把固件上传到板子上。我装的是 1.8.10 版，因为更新的版本在我用的 OS Big Sur 上会报错，而 1.8.10 跑得很好。

如果你的系统无法自动识别 USB 串口，大概还需要装 [CP210x USB to UART Bridge VCP Driver](https://www.silabs.com/products/development-tools/software/usb-to-uart-bridge-vcp-drivers)。

### 配置 Grafana Cloud

下一步是把数据库和 Grafana 准备好。我选了 [Grafana Cloud](https://grafana.com/products/cloud/)，它自带托管的 Grafana、[Grafana Loki](https://grafana.com/oss/loki/) 和 Graphite，正好覆盖存储与可视化。它的[免费层](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/)提供 Graphite 指标的 10,000 个 series 和 Loki 的 50GB 日志，对这套监控方案来说绝对够用。

我去[注册了 Grafana Cloud](https://grafana.com/auth/sign-up/create-user)，建了一个新账号。账号一配好，就能看到自己的 portal，里面是托管的 Grafana、Loki 和 Graphite 实例。

到这一步，我还为 Loki 和 Graphite 各建了 API key，用来把这套监控系统的指标推送到这两个数据库里。

> 💡 **译注**：为什么同一个系统要拆成 Graphite 和 Loki 两个后端？因为这两类数据在存储层的假设完全不同。Graphite 是纯粹的数值时序库，写入时按 `metric.path value timestamp` 的格式落盘，天然适合「每 10 秒一个温度读数」这种稠密、定量的数据，查询时做聚合与降采样都很便宜。Loki 则只索引标签、不索引正文，适合「某时刻发生了一件事」这种稀疏的文本记录，成本低到可以敞开写。把温度和「土壤湿度传感器读数异常」这类事件塞进同一个库，要么让时序库承担文本存储，要么让日志库承担高频数值写入，两头都不划算。分开存，再在 Grafana 里用同一个时间轴对齐，是这类 DIY 项目最省事的分工。

## 接线

现在开始把东西拼起来。下面是所有传感器和输出的引脚接法：

因为我的输入输出数量超过了电源脚和接地脚的数量，所以还用上了那块 25 点面包板。我把面包板接到 **vcc 脚**和 **gnd 脚**上，等于多做出 3 组 gnd 和 vcc，供后面的输入输出使用。

### LED 点阵 MAX7219

8x8 LED 点阵通常用来显示简单图形或文字。我决定用它来显示植物的状态：如果植物处于理想条件，点阵上就是一个笑脸；反过来，如果土壤干了，或者温度太低、太高，就显示一个哭脸。

**引脚：**

- VCC 脚接面包板上的 5V
- DIN 数据输入脚接板子上的 5 号脚
- CS 片选脚接板子上的 13 号脚
- CLK 串行时钟脚接板子上的 12 号脚
- GND 脚接面包板上的 GND

### DHT22 传感器模块

这是一个非常基础、便宜的传感器，由两部分组成：一个湿度传感器和一个热敏电阻。这里用它测量牛油果所处环境的温度和湿度。

**引脚：**

- VCC 脚接板子上的 3.3V
- DATA 脚接板子上的 27 号脚
- GND 脚接面包板上的 GND

### TEMT6000 光照传感器

这个光照传感器用来探测牛油果周围环境的亮度。TEMT6000 测的是照度（illuminance），单位是 lux。它的用法非常直观：电流越大表示越亮，电流越小表示越暗。

**引脚：**

- VCC 脚接板子上的 5V
- SIG 输出电压脚接板子上的 34 号脚
- GND 脚接板子上的 GND

### 土壤湿度传感器

土壤湿度传感器是这个项目里最重要的传感器之一。它能告诉我植物的土是湿还是干，帮我判断什么时候该浇水。

**引脚：**

- VCC 脚接 17 号脚（我没有用 vcc 脚，是为了防止腐蚀）
- SIG 输出电压脚接板子上的 16 号脚
- GND 脚接板子上的 GND

> 💡 **译注**：为什么 VCC 要接 GPIO 而不是电源脚？因为这类电阻式土壤湿度探头工作时是给两根电极加直流电压、测它们之间的电导率。电极长期泡在潮湿土壤里通电，会发生电解腐蚀——阳极那根探针几个月就会被蚀穿，读数漂移、最后彻底失效。把 VCC 接到 GPIO 17 上，程序就可以只在采样前几百毫秒给它供电、读完立刻拉低，占空比降到 1% 以下，寿命能延长一个数量级。这是这类廉价探头「用一年就坏」和「用三年还好」的分界线，也是作者把这条写进引脚表的真正原因。

### HC-SR04 超声波距离传感器

超声波传感器用声呐判断到物体的距离，精度高、读数稳定，量程 2 cm 到 400 cm。我用它来测植株高度。

**引脚：**

- VCC 脚接面包板上的 5V
- TRIG 发送信号脚接板子上的 25 号脚
- Echo 接收信号脚接板子上的 26 号脚
- GND 脚接面包板上的 GND

## 编程

传感器和开发板都就位之后，我开始写程序：从传感器取数，再把它发给 Graphite 和 Loki 数据库。我用 Arduino IDE 把程序上传到开发板，所以第一步是用 microUSB 线把 ESP32 连同所有传感器接到电脑上。

### 步骤 1：让 Arduino IDE 支持你的 ESP32 开发板

ESP32 连上电脑之后，打开 Arduino IDE。因为我用的是 ESP32 而不是 Arduino 板，需要先添加一份支持 ESP32 的板子定义。在 Arduino > Preferences 里，我把 <https://dl.espressif.com/dl/package_esp32_index.json> 这个 URL 加到 **Additional Boards Manager URLs** 输入框。这份开源的板子定义让 IDE 具备编写 ESP32 程序的能力。

然后，在 Tools > Boards > Boards Manager 里添加 ESP32 board manager。

最后，在 Tools > Boards 里选择 **DOIT ESP32 DevKit**。这一步告诉 Arduino IDE：编译固件时用哪个板型配置和基础库，以及怎么把它烧进板子。别忘了在 Tools > Port 子菜单里选上新的 COM 口。

### 步骤 2：添加库

这个项目我用到了以下库：

- [DHT sensor library by Adafruit](https://github.com/adafruit/DHT-sensor-library)
- [Adafruit Unified Sensor by Adafruit](https://github.com/adafruit/Adafruit_Sensor)
- [NTP Client by Fabrice Weinberg](https://github.com/arduino-libraries/NTPClient)
- [HCSR04 by Martin Sosic](https://platformio.org/lib/show/2968/HCSR04)

这些库我都是在 Sketch > Include Library > Library Manager 里装的。进入下一步之前，务必先把这些库装好。

### 步骤 3：写程序

Arduino 原生支持一种叫 Arduino Programming Language（APL）的语言，本质上是构建在 C++ 之上的一套框架。用 APL 写的程序叫 sketch，扩展名是 `.ino`。每个 Arduino 程序都必须包含两个特殊函数，它们属于每一个 sketch：`setup()` 和 `loop()`。`setup()` 在 sketch 启动时只被调用一次；`loop()` 则会被反复调用，是大多数 sketch 的心脏。

完整的 sketch 可以从我的 [GitHub](https://github.com/ivanahuckova/avocado_monitoring) 下载。仓库里有两个重要文件：**avocado_monitoring.ino** 和 **config_template.h**。前者是程序本体，里面带详细注释，说明每一段在做什么；后者存放变量和 API key。如果你打算做一套自己的监控系统，下载这个仓库，把 **config_template.h** 改名为 **config.h**，然后替换成你自己的变量和 API key。

### 步骤 4：把程序上传到 ESP32 并运行

现在可以把程序传到 ESP32 上了。在 Arduino IDE 里打开 avocado_monitoring.ino，点一下 **Upload** 按钮（指向右的那个箭头）就行了。

一切配置正确之后，很快我就能看到数据源源不断地进入 Graphite 和 Loki 数据库。

![整套系统的数据链路：ESP32 在 loop() 里轮询四类传感器，把读数带上 API key 分别推给 Graphite 和 Loki，再由托管的 Grafana 查询出来渲染成面板。](/images/posts/grafana/612-how-i-built-a-monitoring-system-for-my-avocado-plant-with-arduino-and-grafana-cloud/01-data-flow.svg)

## 在 Grafana 里可视化数据

数据一开始往 Graphite 和 Loki 流动，就可以在 Grafana 里做可视化了。我打开注册 Grafana Cloud 时配好的 Grafana 实例，开始创建 dashboard。一共做了两块，如果你想直接用同样的面板，可以把我的 dashboard JSON 模型复制粘贴到[这里](https://gist.github.com/ivanahuckova/184e79b97ab20dbd0784e510b4e04ce7)和[这里](https://gist.github.com/ivanahuckova/cb778968460b877f57e9760f0650ae93)。

## 把监控系统装到花架上

接下来是最后、也是最动手的一步。👷‍♀️ 我用热熔胶枪把监控系统粘到了花架上，不过你完全可以自由发挥，设计自己的方案。

写这篇博客，我是想说明：给几乎任何东西做一套监控系统，都不一定困难或复杂。希望你也试一试，并[告诉我效果如何](https://twitter.com/ivanahuckova)。或者，如果你决定去做另一套监控系统、另一个 IoT 项目，我也非常想听。

---

## 总结

- **先定变量，再定硬件。** 作者的第一动作不是买板子，而是列清单：株高、气温、空气湿度、土壤湿度、光照。清单决定了要买四种传感器，也决定了 `loop()` 里要读哪几个引脚；反过来先买硬件再想测什么，多半会买错。
- **免费层足够跑完这类项目。** Graphite 的 10,000 series 和 Loki 的 50GB 日志，对比「一棵植物每 10 秒五个读数」的量级是数量级上的富余，DIY 项目不必一上来就考虑成本。
- **防腐靠接线，不靠代码。** 土壤湿度探头把 VCC 挪到 GPIO 17 上做间歇供电，是整套硬件里唯一真正影响寿命的决定；漏掉这一步，探头会在几个月内报废，而且失效过程是渐进的，很容易被误读成「土真的干了」。
- **两套后端各管一类数据。** 免费层把额度分成 Graphite 的 10,000 series 与 Loki 的 50GB 日志两笔，作者也是分别建 API key 分别写入；Grafana 只负责在同一根时间轴上把它们对齐。
- **别忽略本地反馈。** LED 点阵让「现在是否正常」不需要打开任何网页就能看到——这是监控系统里最容易被跳过、却最常被使用的那个出口。
- 一句话：DIY 监控的真正门槛是「想清楚测什么」，云、SDK 和仪表盘都已经是现成的。
