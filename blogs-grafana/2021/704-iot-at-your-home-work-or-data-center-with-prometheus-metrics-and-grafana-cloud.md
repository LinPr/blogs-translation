# 用 Prometheus 指标和 Grafana Cloud 做家庭、办公室或数据中心的 IoT 监控

> 原文标题：IoT at your home, work, or data center with Prometheus metrics and Grafana Cloud
> 原文链接：https://grafana.com/blog/iot-at-your-home-work-or-data-center-with-prometheus-metrics-and-grafana-cloud/
> 发布日期：2021-07-20

---

## 核心要点

- 整套硬件成本可以压到 50€ 以内；如果只用 ESP32 开发板配 BME 280 而不是更贵的 BME 680，单台可以做到 20€ 以下。
- 接线只有四根：3.3V、GND、GPIO21 接 SDA、GPIO22 接 SCL，走 I2C；其余引脚全部忽略。
- 软件链路是 Arduino IDE 烧写 Kraken 固件 → ESP32 连 WiFi → 把 BME680 的温湿度、气压、空气质量指数推给 Grafana Cloud 托管的 Prometheus → Grafana dashboard 展示与告警。
- 项目仓库附带 alert 规则，覆盖 ASHRAE 55 的推荐值以及 A1–A4、B、C 各类环境等级，从最高等级的数据中心一直到牛棚都能套用。
- 露点告警是防霉的实用技巧：房间温度只要比露点高 2–3°C，就不会长霉；接近露点时要么加热空气，要么除湿。
- 焊接环节的三条硬要求：用无铅焊锡、助焊剂要用得比你以为的多得多、烙铁温度别低于 320°C。

## 导读

这是一篇从零开始的动手教程，回答的是「我想给自己所在的物理空间做监控，最快怎么上手」。作者用 Grafana Labs 黑客松的时间把老项目 Kraken 更新到现代硬件，选中 Bosch BME680 这颗能同时测温度、湿度、气压和空气质量指数的传感器，配上 ESP32 开发板，走 I2C 四线连接，固件烧进去之后数据就直接进了 Grafana Cloud 的 Prometheus。文章把采购清单、焊接注意事项、Arduino IDE 配置、代码改动点、dashboard 导入和告警选择全部列了出来，照着做一两个小时能跑通。读完你能拿到一条完整可复现的「传感器 → 指标 → 面板 → 告警」路径，也会知道哪些环节最容易翻车（串口权限、WiFi 凭据、`instance` 命名）。

---

我们最近在 Grafana Labs 办了一场黑客松。任何想参加的人都可以拿到几天不受日常工作打扰的时间，去做自己在更广的 Grafana 社区和/或 Grafana Labs 商业产品中认为有意义的事。这让我得以投入一些时间到 [Kraken](https://github.com/RichiH/kraken) 上——这是一个用于读取各类传感器的项目——并把它更新到适配现代硬件和库。

本文聚焦 [Bosch BME 680](https://www.bosch-sensortec.com/products/environmental-sensors/gas-sensors/bme680/)，它是一颗集成传感器，可以测量空气温度、相对湿度、环境压力和[空气质量指数](https://en.wikipedia.org/wiki/Air_quality_index)。它非常适合作为入门项目，既好玩又能立刻带来实际收益。无论是监控你的家庭办公室、酒窖，还是任何其他你想了解情况的房间或区域。

本文是按 [Grafana Cloud](https://grafana.com/products/cloud/?pg=iot-at-your-home-work-or-data-center-with-prometheus-metrics-and-grafana-cloud&plcmt=in-text)（我们全托管的可观测性平台）来写的，但你也可以把它用在本地 Prometheus 上。如果你还没在用 Grafana Cloud，我建议你试一试。免费套餐覆盖 metrics、logs、traces 和 dashboard；而据我了解到的内部信息，「永久免费、市场上最慷慨的额度」这个说法是真能站得住脚的。如果这听起来有意思，可以[在这里注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

*注：我们对小节标题收到了一些疑问。它们大多取自[互联网梗](https://en.wikipedia.org/wiki/All_your_base_are_belong_to_us)。*

## 先把 BOM 备齐（Somebody set up us the BOM）

虽然我们*咳*可能*咳*在某个时点准备了个惊喜，但本文里我用的都是现成元件，几乎不需要焊接。如果你想在家跟着做，需要准备这些东西：

- USB 电源（用你的电脑也行，但这样选位置就没那么自由了）：5€
- 质量过得去的 Micro-USB 线：2€
- ESP32-PICO-D4 开发板（其他板子也可以；这只是我手头正好有几块的那种）：8–15€
- Bosch BME 680：原装的大约 10–20€
- 或者，Bosch BME 280：2€
- 四根软排线/面包板跳线（长度随你偏好，插头/插座取决于你的硬件）：1€

最坏情况下，整套东西应当不超过 50€。如果你只需要一块 ESP32 板子，并用 BME 280 代替更贵的 BME 680，那么单台成本应该能控制在 20€ 以下。建议每种元件都至少买两个以上。随着时间推移你会发现传感器有更多用途；而且万一弄坏或弄丢了什么，你也不至于卡在等零件上。

## 动手接线（Let's get physical）

如果你需要焊接又不会，网上有大量教程。如果你没有烙铁，或者你的烙铁不工作，[PINECIL](https://pine64.com/product/pinecil-smart-mini-portable-soldering-iron/) 是不会错的选择，品质好、价格极佳。从我个人经验出发，最重要的几点是：

1. 用无铅焊锡。这不是军用或航天设备，而铅是有毒的。含铅焊锡不值得你拿健康去换。这一点没有讨论余地。
2. 买一支助焊笔，或者一管焊膏。用得比你认为需要的更多，然后再加一点。
3. 焊接时不要在附近放食物或饮料。
4. 焊完之后清理工作台面并彻底洗手。
5. 多用助焊剂。
6. 用现代焊锡时，如果烙铁头温度低于 320°C，你会很痛苦。
7. 不，那还不够多的助焊剂。再多用点。

助焊剂就像大蒜。加得比你觉得合理的量还多，然后再加一点。

首先，如果你的 BME 模块上的排针不是预焊好的，先把它们焊上。

BME 680：

BME 280：

如果你手上有多个同类元件，那强烈建议给它们一个身份标识。市面上有高质量的记号笔，能可靠地写在不锈钢之类的表面上，非常有用。我自己有一支黑色的 Pica Classic 533 和一支白色的 Pica 532，至少每周都会用到。给它们编个号就是给身份了，从 1 开始往上数：

然后就简单地把线接上。如果你像我一样等了几周才等到短的跳线，你的装置大概会像下面这样……如果你运气好、手上有短一些的线，那你的会比我的好看。

连接本身非常简单。从 ESP 的角度看，你需要连接：

- ESP32 上任意一个 3.3V 引脚接到传感器的 3.3V
- ESP32 上任意一个 ground 引脚接到传感器的 ground
- ESP32 的引脚 21 接到传感器的 SDA
- ESP32 的引脚 22 接到传感器的 SCL

其他引脚一律忽略。

BME 680：

BME 280：

接好之后，就该给 ESP32 烧固件了。这个项目我一直用 [Arduino IDE](https://www.arduino.cc/en/software)。虽然这个 IDE 在某些方面确实有点笨重，但它为这类项目提供了最广的库生态。以后的文章里，我也许能分享一套更集成的、用于批量部署大量传感器的工作流。

克隆 <https://github.com/RichiH/kraken/>，用 Arduino IDE 打开 `bme_680`。

下图是数据从传感器到面板的完整链路：

![BME680 通过 I2C 挂在 ESP32 上，Kraken 固件把读数推给 Grafana Cloud 托管的 Prometheus 远端写入端点，探索视图、dashboard 与 alert 规则都读同一份序列。](/images/posts/grafana/704-iot-at-your-home-work-or-data-center-with-prometheus-metrics-and-grafana-cloud/01-iot-pipeline.svg)

## 配置 Arduino IDE

1. 添加对 ESP32 开发板的本地支持：打开「File」->「Preferences」，把 <https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_dev_index.json> 复制到「Additional Board Manager URLs」里。

1. 从「Tools」->「Board」->「ESP32 Arduino」中选择正确的板子：

1. 从「Tools」->「Upload Speed」->「115200」中选择串口速率：

1. 从「Tools」->「Port」中选择正确的端口。在 Linux 上，正确的端口看起来像 `/dev/ttyUSB?`。`dmesg` 可以帮你找到对的那个。在某些系统上，你可能需要把用户加到 `modem` 之类的用户组；如果全都不行，在单用户系统上你可以直接用 `chmod 777 /dev/ttyUSB*`。不推荐这么做，但它确实管用，而且重启或重新插拔设备就会复位。

## 克隆，克隆，克隆代码

1. 克隆 <https://github.com/RichiH/kraken/>
2. 用 Arduino IDE 打开 `bme_680`。
3. 选中 `config.h` 标签页。
4. 把 `WIFI_SSID` 和 `WIFI_PASSWORD` 改成你本地环境的值。

## 收到信号了（We get signal!）

1. 按照 <https://github.com/grafana/diy-iot/blob/main/README.md#sending-metrics> 的说明，拿到 Grafana Cloud 的用户 ID 填到 `GC_USER`，以及 API key 填到 `GC_PASS`。
2. 选中 `bme_680` 标签页。
3. 找到 `instance`，把所有条目替换成对你来说有意义的名字。
4. 打开「Tools」->「Serial Monitor」打开串口监视器。

1. 用「Sketch」->「Upload」编译并部署你的代码。这一步会自动编译。

现在是验证的好时机：看串口监视器的输出。你的 ESP32 应该会连上 WiFi，然后开始循环采集并发送数据。

## 主屏幕上线（Main screen turn on!）

做了这么多，来点 dashboard 吧？

1. 用 Grafana Cloud 的 Explore 模式确认你真的收到了数据：

1. 进入 Grafana Cloud 的 Panel Import。

1. 以文件方式导入 <https://github.com/RichiH/kraken/blob/main/bme_680/kraken-bme680-mixin/dashboards/kraken_bme680.json> 这个 dashboard，或者直接复制粘贴原始 JSON。

下面这一步对站点运维人员是可选项：从 <https://github.com/RichiH/kraken/tree/main/bme_680/kraken-bme680-mixin/alerts> 里选择 alert。我为 ASHRAE 55 推荐值，以及 A1、A2、A3、A4、B、C 各类都创建了 alert。这些应该足以覆盖从最高等级数据中心到牛棚的各种场景。如果你在欧洲、按 EN 50600 运营或认证，你可以自行评估需求，并选择对齐任意一套 ASHRAE 包络。

你还会在里面找到一条针对露点的 alert。如果你的房间可能会潮湿发霉，这一条很有用：只要室内温度比露点高 2–3°C，就永远不会长霉。如果温度接近露点，要么给空气加热，要么把湿气排出去。两种做法都有效，而且你会在露点曲线上立刻看到效果。

最后一步也是最重要的一步：享受它。

和往常一样，最后说一句：我们正在尽可能快地招人。如果你觉得不限主题的黑客松很有意思，而且 Grafana 总体上听起来是个不错的工作去处，[来看看我们提供了什么](https://grafana.com/about/careers/?pg=iot-at-your-home-work-or-data-center-with-prometheus-metrics-and-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：这篇教程里最容易踩的坑不是硬件，而是 `instance` 这个标签。Kraken 固件把 `instance` 写进每条 metric 的标签集，而 Prometheus 的序列身份由「指标名 + 完整标签集」决定。如果你部署三个传感器却都留着默认的 `instance` 值，它们会写进同一条序列，三个房间的读数互相覆盖，面板上看到的是一条跳来跳去的曲线而不是三条曲线——症状很像「传感器坏了」，实际是标签撞了。这也是为什么作者特意在第 3 步让你改 `instance`，并且建议一次多买几个元件、给它们编号：编号对应标签值，物理实体和时序身份才能一一对上。

---

## 总结

- **BME680 与 BME280 的差价买的是空气质量**：BME280 只测温度、湿度、气压，BME680 多了气体电阻（可换算成空气质量指数）。如果只关心温湿度和机房环境包络，BME280 的 2€ 完全够用，没必要为不需要的信号多花十几欧。
- **I2C 四线是最小可行接线**：3.3V、GND、SDA、SCL。接错通常不烧板子但读不到数据，先查 SDA/SCL 有没有接反、有没有共地。
- **成本大头在开发板和传感器，不在线材**：整套 50€ 是上限价，按 BME280 + ESP32 算 20€ 以内就能出一台；真正的隐性成本是反复采购和调试时间，所以一次多买几个。
- **告警规则按环境等级预置好了，但要选对档**：ASHRAE 的 A1–A4、B、C 对应不同允许范围，数据中心和住宅该用的档位不同，套错档位会得到一堆无意义告警或者干脆不告警。
- **露点比湿度更值得盯**：相对湿度受温度影响剧烈波动，露点反映的是空气里实际的水汽量。维持室温比露点高 2–3°C 是一个可以直接执行的防霉判据。
- **这是入门项目，不是生产方案**：单板 WiFi + 无本地缓冲，网络抖动时会丢点；要长期稳定采集，需要考虑 ESP32 侧的重试与缓存，或者换成有线/工业级网关。
