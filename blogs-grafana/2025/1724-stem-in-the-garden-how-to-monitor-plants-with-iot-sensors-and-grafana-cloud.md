# 花园里的 STEM：如何用 IoT 传感器与 Grafana Cloud 监控植物

> 原文标题：STEM in the garden: how to monitor plants with IoT sensors and Grafana Cloud
> 原文链接：https://grafana.com/blog/stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud/
> 发布日期：2025-04-19

---


## 核心要点

- 为了向女儿解释波特率，我用了这个比喻："想象你在和最好的朋友说话，你们约定每秒说 9600 个字母
- 接着我按 IoT with Arduino and Grafana GitHub 仓库里的说明，在笔记本上搭好 Arduino IDE，包括添加对 ESP32 开发板的支持
- ESP32 S3 DevKitC 开发板，用于处理从传感器收到的输出
- VCC 引脚接 3.3V 引脚
- 作为 Grafana Labs 的高级开发者布道师，我一直在寻找机会，用有趣且贴近生活的方式把技术概念介绍给我 8 岁的女儿

## 导读

作为 Grafana Labs 的高级开发者布道师，我一直在寻找机会，用有趣且贴近生活的方式把技术概念介绍给我 8 岁的女儿。她从去年开始迷上园艺，所以在最近的 STEM 周里，我决定用园艺作为切入点，向她介绍 IoT、监控与可观测性的概念。（全文分 6 个小节展开。）

---

在这篇博客中，我会走过我和女儿最近搭建的 IoT 项目——用 [Arduino](https://www.arduino.cc/)、[Prometheus](https://prometheus.io/) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 监控我们植物的土壤湿度——并回顾一路上的乐趣。

无论你是否有绿手指，都可以读下去，在家搭起这个项目。你也可以查看我们的 GitHub 项目 [plant-monitoring](https://github.com/mdcruz/plant-monitoring)，找到本文的全部代码。

## 通过园艺理解 IoT

自 COVID-19 以来，我们买了几盆室内植物。有些长得很好，有些没能活下来。看起来我们要么浇太多水，要么浇太少。

为了开始向女儿解释 IoT，我让她想象每盆植物的土壤里都有一个小小的"绿手指助手"（也就是传感器），它能检测湿度水平，并在需要水的时候通知我们。听起来很酷，对吧？我解释说，IoT 就是这样——一种把包括传感器在内的物体连到互联网的方式，让它们能监控、通信，某些情况下还能自动采取行动，从而让我们的生活更轻松。

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们观察到土壤湿度传感器有两个金属部件，看起来像一把叉子。土壤湿润时，水帮助电流在两个金属部件之间轻松流动；土壤干燥时，电流就不那么通畅。

湿度传感器把这些信息以电信号形式传给一块开发板，比如 [Arduino](https://www.arduino.cc/) 或 [ESP32](https://www.espressif.com/en/products/modules/esp32)，后者扮演这个项目的大脑。

传感器接到开发板之后，可以有两种输出：

- **模拟输出（AO）**：输出是一个随湿度水平变化的数值。数值高表示土壤干燥，数值低表示土壤湿润。
- **数字输出（DO）**：土壤湿润时输出 HIGH，干燥时输出 LOW。

## 项目搭建

接下来就是动手搭建我们的 IoT 项目。我从 Grafana Labs 高级软件工程师 Ivana Huckova 的这个[牛油果监控项目](https://github.com/ivanahuckova/avocado_monitoring_grafana)获得灵感（外加大量 Google 搜索）。我还看了 GrafanaCON 2021 的一场演讲——[用 Grafana 做简单的 DIY IoT 项目](https://grafana.com/events/grafanacon/2021/diy-iot/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text)，由 Ivana 与 Grafana Labs 首席软件工程师 Ed Welch 主讲，看看用 Grafana 监控 IoT 装置的其它酷办法。

然后，这个项目需要买一些硬件：

- [土壤湿度传感器](https://www.amazon.co.uk/AZDelivery-Moisture-Hygrometer-Arduino-including/dp/B07V4KXZ35/ref=sr_1_5?crid=1NOGJ9PHG5Q39&dib=eyJ2IjoiMSJ9.VEKloFU6urkv5BXmo9Spi2kdq71GnTp1LQuROyWwM0B4zVIQxpY1UUHWF5APqybu7tYaQMoBN3Sj2hogf-Brp7P-VPn-31rAXMpumAIon5EUkBIVBzw4FrbY5KMrd22qZk04_eC6SH7XD1dCxQcPfd1cYhBQeEfkiJcWYI3kBMc7-uyWRxCwfoZE_A83jWupv5-LZULjD6kGVeTlRZSZZXPFfCSTNS8cpT-Ik0_jc_iDqlQLMtsXOyUw1xFFUdhR-6sb9JxJ-Dqdcy74Q2dwE3ca9gFv9UdXaVGik74E6YjYIJ7a9Yt3D8OY0mEVn4BJKv7L2eOz-Gjvas-W9x4qjuxicxYulTiZNdhqdGFF8emEjZdWwpquBU0sR4GKCIh3TbYQqz0qBQsS_QDSe26cvpoai6HdJG13fpCG4TmoGh4XU-pyIvLAmkqsWHbY45DN.4WGIEgR3MccWm23imIdCA-1yBHgR6JryFADbRQmSFoQ&dib_tag=se&keywords=soil%2Bmoisture%2Bsensor%2Barduino&qid=1742388917&sprefix=soil%2Bmois%2Caps%2C83&sr=8-5&th=1)
- [ESP32 S3 DevKitC 开发板](https://www.amazon.co.uk/ESP32-DevKitC-WROOM1-Development-Bluetooth/dp/B0CLD4QKT1/ref=sr_1_3?crid=WCB39PXEDR8S&dib=eyJ2IjoiMSJ9.9qzApprBe2BKFYZJ32VwzR7ssnWUufq5f8oHVupe1DA3kuT30fJ2FzrLXmWM2eojCGN3cTwqz7MzzoGkq1NKRZwLc9qJFrfbsLXTlf874qRWXfiG--s_945fXdfdgkzvpRcpRGtr6hqjMZ9z9h8wKyt_9Ct4SWeEeeF3gCo2Y-dLZy4TB3BCZYN1SyME5XPXnyZnxGGkhmrLOlnTNuKso2RToDU9xrQd1acLlW9JeKU.Z19BI5Jjz-rwRnz-Vwhvp703DqG8dSF51iPxPz9L4Xo&dib_tag=se&keywords=esp32+s3&qid=1742388963&sprefix=esp32+s3%2Caps%2C84&sr=8-3)，用于处理从传感器收到的输出
- [杜邦线](https://www.amazon.co.uk/Elegoo-120pcs-Multicolored-Breadboard-arduino-colorful/dp/B01EV70C78/ref=sr_1_5?crid=C3NSXKUSEA9O&dib=eyJ2IjoiMSJ9.nVag69geZdTr8O6ihOeW9kRJoRtwhk2BRB1IamOFqniAzR9Swbpr-nhtnaWjO8fq6fldInD18D2vc6p5CTif0mRlwz2V--9qmah89lTwJzKcGtu_0kRKtf300g2zo7vxZbv0_nqiI5qIruoEAQLFkde891tOXI7vPmBdRhzI9P3bX7u4OU2X4pAow0dOHAMXMXwWirY6GGZYP6_MpdBCyQcRG87SlWusNruYbFT4tDVy9rNE1gGlRPWyH5s4fql3Dq8ctxO0dk26hY3yUdoOTprO2xD-V43zl4QzBRREHXl_Pd5mjDy9xGjB_CkBmg0ryNIaXDKtXdzVuGcs4kmxHfwUxpjysmdQfrr5ZYHmI8JCErnp0aFugNwX7H-5UX_7Q4eMblHWcTJbqe-XkhL2FN1o5P6iblJiWjeVpXBYUa_e2OEYPEgOGZSpQtVEFg3c.7oK9ZxfNVrA2b8rr_jMB8UevXhRJoc34VrZM_y-pknM&dib_tag=se&keywords=jumper+cables+arduino&qid=1742389010&sprefix=jumper+cables+%2Caps%2C94&sr=8-5)，用于连接传感器与开发板
- [面包板](https://www.amazon.co.uk/MMOBIEL-Solderless-Breadboard-Prototype-Circuit/dp/B0CPJRSLDX/ref=sr_1_3_sspa?crid=1QE0FAH2A76QP&dib=eyJ2IjoiMSJ9.8t5Z1z3PieJxhv3FC400CVJyTNy0_2C9uEUpjWnQ2kgR8o7dRPDWCtXnRPTNgUYPOisYlgTpbJmFtd3FQjDmxaa9RfcgQNzBxrDeHxM5ttNmT3ysP1vjGgmTSCCgYBYaueddSLAR9JMiwR67fVrFp8GCzSw-ElZXW7DsBT7aXsh0ndIfEf1mr4tY7KOHD3X_Pp4OHTTdqTrofagJdhjSWsKI3xzWiGE98pIv7eVlU8WLsXC_ZcHp9e3wIWHQpqMa1xSvf5ilqM4VPs-yrhvtz1W_SWf5ACU2XeU-gTR8Dp0.GM7St9_ILLVeSvsVt6p1mvLYQIomfhiqrlaUphpzatI&dib_tag=se&keywords=breadboard&qid=1742835591&sprefix=breadboard%2Caps%2C102&sr=8-3-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&th=1)，用于插装元件
- 一根 USB-C 线，把开发板连到我的笔记本电脑

软件方面，我还得安装 [Arduino IDE](https://www.arduino.cc/en/software/)，这是一款用于编写、编辑并上传代码到开发板的开源软件。

### 把所有硬件连起来

现在东西都齐了，该把所有硬件拼起来，进入项目最激动人心的部分。

第一步是用杜邦线连接土壤湿度传感器的部件。之后我们把 ESP32 开发板插到面包板上。这一步是可选的，但在我们的例子里，把开发板插进面包板能让它更稳。

接下来，我们按以下引脚把湿度传感器连接到开发板：

- VCC 引脚接 3.3V 引脚
- GND 引脚接 GND 引脚
- AO 接 11 号引脚

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们还把湿度传感器直接插进了一盆刚浇过水的植物土里。

### 创建初始程序

硬件部分完成后，我用 USB-C 线把开发板连到笔记本。接着我按 [IoT with Arduino and Grafana](https://github.com/grafana/diy-iot?tab=readme-ov-file#setting-up-and-using-arduino-ide) GitHub 仓库里的说明，在笔记本上搭好 Arduino IDE，包括添加对 ESP32 开发板的支持。（注：Ivana 在[之前一篇博客](https://grafana.com/blog/2021/03/08/how-i-built-a-monitoring-system-for-my-avocado-plant-with-arduino-and-grafana-cloud/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text#the-programming)里也讲了这个过程。）

第一次迭代时，我想尽量保持简单，让女儿容易跟上。

在 Arduino IDE 里，我们新建了 `plant-monitoring.ino` 文件，并加入以下代码：

```
// Define the sensor pin and sensor variable
int sensorPin = 11;
int sensorValue = 0;
void setup() {
  // Initialize serial communication at 9600 baud rate
  Serial.begin(9600);
}
void loop() {
  // Read the analog value from the sensor
  sensorValue = analogRead(sensorPin);

  // Check if the soil is dry
  if (sensorValue > 500) {
    Serial.print(sensorValue);
    Serial.println(" - Status: Soil is too dry - time to water!");

  } else {
    Serial.print(sensorValue);
    Serial.println(" - Status: Soil is perfect!");
  }

  // Wait 5s before taking another reading
  delay(5000);
}
```

本质上，上面的代码定义了我们的传感器引脚。在 `setup` 函数里，我们以 9600 [波特率](https://en.wikipedia.org/wiki/Baud)初始化串口通信。在 `loop` 函数里，我们持续读取传感器提供的模拟值。如果传感器值高于 500，土壤就是干的；反之数值低，土壤就是湿的。

注意：为了方便测试，我们等 5 秒再读下一次湿度。你可以把这个值调大以延长间隔，避免湿度传感器过快腐蚀。

为了向女儿解释波特率，我用了这个比喻："想象你在和最好的朋友说话，你们约定每秒说 9600 个字母。如果你说得比 9600 多或少，你们的沟通可能就不那么清楚。"

### 运行程序

把代码上传到开发板并在 Arduino IDE 里打开串口监视器后，我们看到了这些消息：

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

把湿度传感器插进我们植物的土壤后看到这些日志，是个好迹象。把传感器拿出后，我们看到了这些消息：

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 妈妈，什么是可观测性？

项目搭好之后，下一步是向女儿解释监控与可观测性的概念——这里当然就是 Prometheus 与 Grafana 出场的地方。

我解释说，*监控（monitoring）* 是检查植物健康状况的一种方式。我们监控土壤湿度水平，如果太干就收到浇水告警。我们是在对情况、对植物的需求做出反应。

而 *可观测性（observability）* 则把监控提升到另一个层次。可观测性是理解"我们的植物健康为何随时间变化"的一种方式。它关乎查看全部数据、识别随时间出现的模式，并预测接下来会发生什么。比如，植物的土壤湿度是否在一天中的某个特定时段下降？我们是否需要把室温、湿度等其它因素纳入项目以支撑预测？可观测性会考虑所有这些以及其他内容，从而让我们能优化植物的生存环境。

接着我向女儿介绍了 Prometheus 与 Grafana，把它们作为监控与可观测性的事实标准平台。

## Prometheus：园丁

介绍 Prometheus 时，我让她想象一位想象中的园丁，他收集传感器数值并把它们都存进一个工具箱。我也告诉她，要从 Prometheus 取这些值，我们必须说它的语言：PromQL。

```
soil_moisture{monitoring_type="gabby_plant"}
```

Prometheus 会返回带时间戳的土壤湿度传感器值，这样我们就知道数值是什么时候采集的。下面是一个例子：

|  |  |
| --- | --- |
| **Time** | **Sensor value** |
| 2025-03-17 19:30:00 | 180 |
| 2025-03-17 20:00:00 | 200 |
| 2025-03-17 20:30:00 | 260 |

### 搭建 Grafana Cloud

对我来说，展示 Prometheus 最简单的方式是用免费额度注册一个 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号，它自带一个全托管的 Prometheus 实例。注册后我们被重定向到一个类似下图的落地页。

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 在 Arduino 中安装 Prometheus 库

为了让我们 Arduino 代码更容易连到 Prometheus，我们按照 [IoT with Arduino and Grafana GitHub 仓库](https://github.com/grafana/diy-iot?tab=readme-ov-file#using-loki-and-prometheus-libraries)的说明安装了额外库（见下图），过程相当直接。

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 配置 Prometheus

下一步是把我们的 Prometheus 实例信息存进配置文件，好让 Arduino 里的代码能连上 Prometheus。

为此我们按 IoT with Arduino and Grafana GitHub 项目中[发送指标](https://github.com/grafana/diy-iot?tab=readme-ov-file#sending-metrics)一节列出的全部步骤操作，最终得到一个名为 `config.h` 的新文件，内容如下（出于安全考虑省略了部分值）：

```
// Prometheus details
#define GC_PROM_URL "prometheus-prod-13-prod-us-east-0.grafana.net"
#define GC_PROM_USER "" // username
#define GC_PROM_PASS "" // token
#define GC_PROM_PATH "/api/prom/push"

#define GC_PORT 443

// Wifi details
#define WIFI_SSID     "" // WIFI name
#define WIFI_PASSWORD "" // WIFI password
```

我们还创建了另一个文件 `certificates.h`，其中包含一个可用于安全连接 Grafana Cloud 的证书。证书内容复制自 [prometheus-arduino](https://github.com/grafana/prometheus-arduino) GitHub 项目的[证书文件](https://github.com/grafana/prometheus-arduino/blob/main/examples/prom_02_grafana_cloud/certificates.h)。

这两个文件最终被引入我们的 `plant-monitoring.ino`（详见下文）。

### 更新初始程序

prometheus-arduino GitHub 项目也有一个如何把指标从 Arduino 发到 Prometheus 的代码示例。我们没有重造轮子，而是复制了这个示例并稍作更新以配合我们的代码。我记得女儿问我这算不算作弊，我回答："这在编程里相当正常。😅"

最终程序见[这里](https://github.com/mdcruz/plant-monitoring/blob/main/plant-monitoring.ino)。

把更新后的程序上传到开发板后，我们在串口监视器里看到了下面的日志。🙌🏻

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Grafana Cloud：可视化器

项目的最后一块是用 Grafana Cloud 把全部数据可视化。如果把 Prometheus 比作我们的园丁，我解释说 Grafana 就是我们酷炫的可视化器。它从 Prometheus 取传感器值并变成漂亮的图表，让这些数值更容易理解。

### 植物 Dashboard

我们用不同可视化类型创建了 dashboard，比如经典的[时间序列](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text)、[stat](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text)、[gauge](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/gauge/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text) 与 [text](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/text/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text) panel。因为 Prometheus 是 Grafana Cloud 的默认数据源，创建不同 panel 时我们只需选择正确的指标与标签值。

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

最终我们通过[配置值映射](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-value-mappings/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text)，根据数值打印不同文字，做出了下面这张 dashboard。🙌🏻

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 口渴植物告警

有 dashboard 看很好，但我们觉得在植物口渴时收到告警会更好。所以项目的最后一块是配置 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=stem-in-the-garden-how-to-monitor-plants-with-iot-sensors-and-grafana-cloud&plcmt=in-text)。

为此我们新建了一条告警规则，告警条件为"当查询结果高于 500"，确保只有在土壤湿度值高于 500 时才会告警。

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们还把告警关联到 dashboard 与时间序列 panel，作为告警是否触发的额外可视化指示。注意：你可以在[这个视频](https://www.youtube.com/watch?v=ClLp-iSoaSY)里了解更多关于这个流程的内容。

最后，我们创建了一个新的 contact point 来定义告警规则触发时告警该发到哪里。我们选择了 Telegram，并按说明[为告警配置 Telegram](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/configure-telegram/?pg=blog&plcmt=body-txt)。于是每当传感器值超过 500，我们就会在 Telegram 收到如下通知：

![](https://grafana.com/media/blog/2025/04/stem-garden/stem-garden-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 收尾

总的来说，这个土壤湿度传感器项目是一套很棒的入门套装，让女儿进一步了解 IoT 与 Grafana。她从零到一看到整个东西跑起来时兴奋极了，甚至把这个项目展示给了同学，大家都印象深刻。

通过向她介绍新的技术概念，她也更了解我的工作、以及我作为 Grafana Labs 开发者布道师在做些什么。

祝你种植愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意这个项目的完整数据链路：

```
   植物土壤            开发板                 托管后端              可视化
┌────────────┐    ┌──────────────┐      ┌────────────────┐   ┌──────────────┐
│ 湿度传感器 │    │ ESP32 S3     │      │ Grafana Cloud  │   │ Plant        │
│ 两片金属叉 │───▶│ AO → 引脚 11 │─WiFi▶│ remote_write   │──▶│ Dashboard    │
│ 湿=导电好  │    │ analogRead() │      │ 托管 Prometheus│   │ · Time series│
│ 干=导电差  │    │ >500 判为干  │      │ soil_moisture  │   │ · Stat/Gauge │
└────────────┘    └──────────────┘      │ {monitoring_   │   │ · Text       │
                                        │  type="gabby_  │   ├──────────────┤
                                        │  plant"}       │   │ Alerting     │
                                        └────────────────┘   │  >500 → 告警 │
                                                             │  → Telegram  │
                                                             └──────────────┘
```

> 💡 **译注**：文中用"园丁"与"可视化器"做区分，恰好对应了这两类系统的分工：Prometheus 负责**存储与查询**（时间序列数据库 + PromQL），Grafana 负责**呈现与告警**。这也解释了为什么代码里是 Arduino 直接 `remote_write` 到 Prometheus，而 dashboard 只要选对指标名与标签就能出图——Grafana 本身不存数据。

> 💡 **译注**：模拟输出（AO）与数字输出（DO）的区别是理解这类传感器的关键：AO 返回连续的 ADC 读数（本例 0–1023），可以设阈值、看趋势；DO 则由传感器板上的比较器直接给出 HIGH/LOW，适合"只看干湿"的场景。本文用 AO + 阈值 500，正是为了能在时间序列图上看到湿度逐渐下降的过程——这才让"预测何时需要浇水"成为可能，也就呼应了后文"监控 vs 可观测性"的差别。

---

## 总结

**关键结论**

- 为了向女儿解释波特率，我用了这个比喻："想象你在和最好的朋友说话，你们约定每秒说 9600 个字母
- 接着我按 IoT with Arduino and Grafana GitHub 仓库里的说明，在笔记本上搭好 Arduino IDE，包括添加对 ESP32 开发板的支持
- ESP32 S3 DevKitC 开发板，用于处理从传感器收到的输出

**行文脉络**

- 通过园艺理解 IoT
- 项目搭建
- 妈妈，什么是可观测性？
- Prometheus：园丁
- Grafana Cloud：可视化器
- 收尾

*（本段由正文结构与核心要点自动整理。）*
