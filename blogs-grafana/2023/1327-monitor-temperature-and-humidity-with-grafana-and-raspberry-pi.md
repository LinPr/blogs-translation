# 用 Grafana 与 Raspberry Pi 监控温度与湿度

> 原文标题：Monitor temperature and humidity with Grafana and Raspberry Pi
> 原文链接：https://grafana.com/blog/monitor-temperature-and-humidity-with-grafana-and-raspberry-pi/
> 发布日期：2023-10-24

---


## 核心要点

- 把电源（+）接到 pin 1（3v3 power）
- 把数据输出线接到 pin 7（GPIO 4）
- 把接地（-）线接到 pin 6（Ground）
- 启用可计数、可测量并通过 HTTP 暴露的指标，供 Prometheus 服务器通过暴露的 5000 端口读取
- Grafana Labs 的开发者布道师 Antonio Calero 将演示如何用 Grafana 与 DHT22 传感器监控温度与湿度

## 导读

你可能出于许多原因需要监控温度与湿度 —— 从数据中心存储，到保存珍贵的艺术品，再到确保你刚装好的温室里的植物茁壮生长。（全文分 2 个小节展开。）

---

幸运的是，你可以把多种传感器与 Grafana 搭配，监控并保护你最在意的东西免受环境侵袭 —— 无论是计算机、毕加索画作，还是番茄。

本文第一部分，Grafana Labs 的开发者布道师 Antonio Calero 将演示如何用 Grafana 与 DHT22 传感器监控温度与湿度。

本文第二部分，Grafana Labs 的软件工程师 Laura Fernández Fernández 将探讨如何用 Grafana 与另一种传感器 —— RuuviTag 传感器 —— 监控温度与湿度。

两部分中，我们都会用到一台 Raspberry Pi 计算机与 Prometheus。

## 第一部分：用 DHT22 传感器跟踪温度与湿度

*注意：本文第一部分的作者是 Antonio Calero，2024 年 12 月更新，以反映完成本项目的最新步骤。*

### 开始之前

本项目里，我们用一段 Python 脚本模拟传感器数据，并用 Docker 把整套环境容器化。数据通过一个 HTTP 端点暴露，随后被 Prometheus 抓取。Prometheus 收集这些指标并存入其时间序列数据库，可在其中查询。Grafana 用于可视化这些数据，提供实时 dashboard 以跟踪温度、湿度等传感器指标。

这套环境可以完全跑在 Docker 里，因此便携且易于部署。

本部分博客的所有代码都在[专门的 GitHub 仓库](https://github.com/tonypowa/sensor-data-monitoring-grafana)中。

### 需求

开始之前，你需要满足一些软硬件要求。

硬件：

- [Raspberry Pi](https://www.raspberrypi.com/)。我用的是装了 [Raspberry Pi OS](https://www.raspberrypi.com/software/) 的 Raspberry Pi 4 B+，但任何 Raspberry Pi 型号应该都可以。你还需要一个 [DHT22 传感器](https://www.amazon.es/dp/B078SVZB1X/ref=pe_27091411_487029541_TE_SCE_dp_1)。

软件（详细安装步骤见[仓库](https://github.com/tonypowa/sensor-data-monitoring-grafana?tab=readme-ov-file#install-the-requirements)）：

- [Docker](https://docs.docker.com/install/) 与 [Docker Compose](https://docs.docker.com/compose/)
- [Git](https://git-scm.com/)

### 把传感器连接到 Raspberry Pi

满足上述需求后，第一步是把 DHT22 传感器与 Raspberry Pi 连接起来。

DHT22 传感器有三根引脚，我们用母头的杜邦线把它们连接到 Raspberry Pi 的引脚上。在 DHT22 传感器上，电源用正号「+」表示，数据输出为「out」，接地线用负号「-」表示。

把传感器接到 Raspberry Pi 板上，我们需要：

- 把电源（+）接到 pin 1（3v3 power）
- 把数据输出线接到 pin 7（GPIO 4）
- 把接地（-）线接到 pin 6（Ground）

*（提示：数一数就能轻松识别 Raspberry Pi 板上的引脚。把 Raspberry Pi 摆在你面前，你会看到顶部有两排引脚。下面一排是奇数编号 —— 1、3、5 等 —— 上面一排是偶数编号 —— 2、4、6 等。）*

### 搭建 Grafana 技术栈

为演示用 Grafana 技术栈观测数据，请下载并运行以下文件。

1. 克隆[教程环境仓库](https://www.github.com/grafana/tutorial-environment)：

   git clone <https://github.com/tonypowa/sensor-data-monitoring-grafana>
2. 切换到克隆仓库的目录：

   cd sensor-data-monitoring-grafana
3. 构建 Grafana 技术栈：

   docker compose build
4. 启动容器：

   docker compose up -d

第一次运行 `docker compose build` 与 `docker compose up -d` 时，Docker 会重建镜像然后启动容器。视网络情况，这可能需要几分钟。

注意：如果你系统上已经有 Grafana 或 Prometheus 在运行，可能会看到报错，因为 Docker 镜像试图使用本地安装已占用的端口。若如此，请停掉这些服务，再重新运行命令。

有了 Docker，应用可以作为容器内的服务持续在后台运行。由于容器已配置为停止后自动重启，因此无需人工干预即可保持应用活跃。

### 它是怎么工作的？

要在 Grafana 中可视化这些数据，我们需要可收集、可存储以观察其随时间变化的时间序列指标。这可以用 Prometheus 做到。不过我们首先需要一种通过端口导出数据的方式。为此我们用一个基于 Flask 的 Python 应用 —— Flask 是 Python 的 Web 框架，可以用单个文件运行。

这是主应用，也就是我们的数据导出器（exporter）。


```python
import Adafruit_DHT as dht_sensor
import time
from flask import Flask, Response
from prometheus_client import Counter, Gauge, start_http_server, generate_latest

content_type = str('text/plain; version=0.0.4; charset=utf-8')

def get_temperature_readings():
    humidity, temperature = dht_sensor.read_retry(dht_sensor.DHT22, 4)
    humidity = format(humidity, ".2f")
    temperature = format(temperature, ".2f")
    if all(v is not None for v in [humidity, temperature]):
        response = {"temperature": temperature, "humidity": humidity}
        return response
    else:
        time.sleep(0.2)
        humidity, temperature = dht_sensor.read_retry(dht_sensor.DHT22, 4)
        humidity = format(humidity, ".2f")
        temperature = format(temperature, ".2f")
        response = {"temperature": temperature, "humidity": humidity}
        return response

app = Flask(__name__)

current_humidity = Gauge(
        'current_humidity',
        'the current humidity percentage, this is a gauge as the value can increase or decrease',
        ['room']
)

current_temperature = Gauge(
        'current_temperature',
        'the current temperature in celsius, this is a gauge as the value can increase or decrease',
        ['room']
)

@app.route('/metrics')
def metrics():
    metrics = get_temperature_readings()
    current_humidity.labels('study').set(metrics['humidity'])
    current_temperature.labels('study').set(metrics['temperature'])
    return Response(generate_latest(), mimetype=content_type)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

这里关键的一行代码是 `dht_sensor.read_retry(dht_sensor.DHT22, 4)`。其中的 `4` 代表 GPIO 4 引脚（Raspberry Pi 排针上的物理 pin 7），也就是我们接线到传感器的数据引脚。

总结一下，我们用单个文件创建了一个基于 Python 的 Web 应用，它能做几件事，包括：

- 通过与传感器交互获取室内温度与湿度读数
- 启用可计数、可测量并通过 HTTP 暴露的指标，供 Prometheus 服务器通过暴露的 5000 端口读取

我们的 Python 应用应该已经在后台运行。如果你向 [http://localhost:5000/metrics](http://localhost:5000) 发请求，或在网络中的另一台机器上访问 [http://{you-raspberry-pi-IP-address}:5000/metrics](http://localhost:5000)，应该能看到导出的指标：


```bash
curl http://localhost:5000/metrics
```


```
(...)

current_humidity{room="study"} 54.0
# HELP current_temperature the current temperature in celsius, this is a gauge as the value can increase or decrease
# TYPE current_temperature gauge
current_temperature{room="study"} 27.0
```

### 在 Grafana 中监控你的温度与湿度数据

现在我们已经理解了 Python 应用如何导出指标、Prometheus 如何存储与收集它们，接下来可以进入在 Grafana 中监控传感器数据了。

1. 从你的机器上，在浏览器里输入 IP 地址访问 Raspberry Pi：[http://{you-raspberry-pi-IP-address}:3000](http://%7Byou-raspberry-pi-IP-address%7D:5000/metrics)。
2. 你应该会自动登录 Grafana。
3. 打开侧边菜单。
4. 点击 **Explore**。
5. 在左上角的下拉菜单中选择 **Prometheus**。
6. 点击 **Metrics browser** 并选择 `current_temperature`。
7. 点击右上角的运行查询按钮。你应该能看到温度数据被绘制成图。

%3Aquality(90)%2F&w=3840&q=75)

1. 点击 **Add > Add to dashboard > Open dashboard**。这会把你在做的查询保存为 Grafana dashboard 上的一个面板。

%3Aquality(90)%2F&w=3840&q=75)

成了！

接下来你可以再建一个面板来监控 `current_humidity`。

想找参考或灵感，可以用 ID 导入本教程提供的示例 dashboard。在 Grafana 中进入 **Home > Dashboards > Import**，输入 ID `22406`，点击 **Load**，再按需调整。

%3Aquality(90)%2F&w=3840&q=75)

> **注意：** 你也可以看看[这篇博客](https://grafana.com/blog/2024/01/03/how-to-create-alerts-to-monitor-sensor-data-with-grafana-prometheus-and-telegram/?pg=monitor-temperature-and-humidity-with-grafana-and-raspberry-pi&plcmt=in-text)，了解如何用 Grafana 内置告警系统从传感器数据接收通知。

## 第二部分：用 RuuviTag 传感器跟踪温度与湿度

*注意：本文第二部分作者为 Laura Fernández Fernández。*

Galicia 通常被称为绿色之地，有许多河流、海滩与面向坎塔布连海和大西洋的悬崖 —— 但也有雨天。这带来了湿度问题，我的公寓也不例外。

由于我家朝露台的房间冬天会发霉，我想跟踪温度与湿度，好知道什么时候该开除湿机。

要跟着本部分博客操作，你需要：

1. [RuuviTag 传感器](https://ruuvi.com/ruuvitag/)（我用了两个，因为我想监控两个不同房间的温度与湿度）
2. Raspberry Pi（我用了 [Raspberry Pi 4 高级套装](https://www.tiendatec.es/raspberry-pi/kits-raspberry-pi/1884-raspberry-pi-4-kit-avanzado-8gb-64gb-8472496023306.html)，确保所需组件齐全）
3. [Ruuvi Prometheus scraper](https://github.com/arimkevi/ruuvi-prometheus-scraper)
4. [Prometheus](https://github.com/prometheus/prometheus)
5. [Grafana](https://github.com/grafana/grafana)

### 搭建 Raspberry Pi 与 Ruuvi Prometheus scraper

首先，你需要组装 Raspberry Pi 并安装操作系统。如果你像我一样用 Raspberry Pi 4 高级套装，只需插入预装 [NOOBs](https://github.com/raspberrypi/noobs) 的 MicroSD 卡，选择软件，按提示操作。

接着，[配置](https://github.com/arimkevi/ruuvi-prometheus-scraper#install) Ruuvi Prometheus scraper。按照 [Read.me](http://Read.me) 文件，运行：


```bash
curl -fsSL "https://raw.githubusercontent.com/arimkevi/ruuvi-prometheus-scraper/master/install.sh" | sudo bash
```

你不需要克隆仓库，因为该命令会安装必要软件包、把仓库下载到「/home/ruuvi/…」、创建带依赖的虚拟环境，并启动服务。

在 `/home/ruuvi/ruuvi-prometheus-scraper/config.json` 中添加你的 RuuviTag 传感器的 MAC 地址。传感器的 MAC 可在 **[Ruuvi Station 手机应用](https://ruuvi.com/station/#b-text-block_bef4e47669469deb183afa364ca74518)** > **Sensor settings** > **More info** 中找到。

打开传感器电源后，在浏览器中访问 localhost:8000，检查 Ruuvi Prometheus scraper 是否工作。

你应确认它不仅显示了一些数据，还有这三个带值的指标：#HELP ruuvi_temperature_c Temperature in Celsius #TYPE ruuvi_temperature_c gauge ruuvi_temperature_c{location="your sensor name"} 29.59

#HELP ruuvi_humidity_percent Humidity % #TYPE ruuvi_humidity_percent gauge ruuvi_humidity_percent{location="your sensor name"} 0.3979

#HELP ruuvi_pressure_hpa Air pressure hPa #TYPE ruuvi_pressure_hpa gauge ruuvi_pressure_hpa{location="your sensor name"} 1006.63

*（注意：如果你试着运行 [main.ly](http://main.ly) 时触发了「ModuleNotFound」，可以安装 prometheus_client：`pip install prometheus_client`）*

### 运行 Prometheus

先克隆 Prometheus 的[仓库](https://github.com/prometheus/prometheus#building-from-source)。

修改 prometheus.yml 文件，把 Ruuvi 传感器加入 scrape_configs：


```yaml
# A scrape configuration containing exactly one endpoint to scrape:
# Here it's Prometheus itself.
scrape_configs:
  # The job name is added as a label `job=<job_name>` to any timeseries scraped from this config.
  - job_name: "prometheus"
    # metrics_path defaults to '/metrics'
    # scheme defaults to 'http'.
    static_configs:
      - targets: ["localhost:9090"]

  # Ruuvi sensors
  - job_name: "ruuvi"
      static_configs:
        - targets: ["localhost:8000"]
```

你可以按 [Read.me 说明](https://github.com/prometheus/prometheus#readme)启动 Prometheus，或在仓库中运行：


```bash
sudo ./prometheus –-config.file=prometheus.yml
```

和检查 Ruuvi scraper 一样，我们应确认 Prometheus 按预期工作。在浏览器中打开 localhost:9090。在 localhost:9090/graph 中查找 Ruuvi 指标，比如 ruuvi_temperature_c，执行它以可视化。你也可以在 localhost:9090/table 中以表格形式查看数据。

### 在 Grafana 中可视化数据

现在 Ruuvi Prometheus scraper 与 Prometheus 都在运行，我们应克隆 Grafana 仓库，好开始可视化数据。

在对应端口打开 Grafana（默认是 localhost:3000），用「admin」作为用户名与密码登录。这些之后可以修改。

通过导入 [Ruuvi Prometheus scraper 提供的 dashboard](https://github.com/arimkevi/ruuvi-prometheus-scraper/blob/master/grafana-dash.json)创建一个 dashboard，你就能在 Grafana 中可视化数据了。按需调整阈值与其他设置。

你完成了！恭喜！

下图示意本次搭建的完整数据链路：

```
  ┌──────────────┐   GPIO 4 / 单文件 Python
  │ DHT22 传感器 │──────────────┐
  └──────────────┘              │         Flask
                                ▼
                     ┌────────────────────┐  :5000/metrics
                     │ Python exporter     │────────────┐
                     │ (prometheus_client) │            │
                     └────────────────────┘            │
                                                       ▼
  ┌──────────────┐  BLE 广播              ┌────────────────────────┐
  │ RuuviTag     │───────────┐            │ Prometheus :9090       │
  │ 传感器 ×2    │           ▼            │ scrape → TSDB          │
  └──────────────┘  ┌────────────────┐    └───────────┬────────────┘
                    │ ruuvi-prometheus│  :8000         │ PromQL
                    │ -scraper        │────────────────┘
                    └────────────────┘                │
                                                      ▼
                                          ┌────────────────────────┐
                                          │ Grafana :3000          │
                                          │ Explore / dashboard    │
                                          └────────────────────────┘
```

两种传感器殊途同归：最终都变成一个 Prometheus 能抓的 HTTP 端点，再由 Grafana 查询展示。

> 💡 **译注**：DHT22 走的是有线 GPIO，读数由 Python 进程主动去读；RuuviTag 走的是蓝牙广播，需要 scraper 作为中间层把 BLE 广播转成 Prometheus 格式。这也解释了为什么第二部分多了一个「scraper」环节 —— Prometheus 只会 pull HTTP 端点，不会直接读蓝牙。

### 我学到了什么

作为收尾，以下是关于从传感器获取数据再在 Grafana dashboard 上可视化这一过程中，我学到的几个关键点。

scraper 在 localhost:8000 暴露 RuuviTag 传感器的数据。Prometheus 从该地址拉取指标 —— 这就是为什么需要修改其配置、把该目标作为新的 scrape config 块加入 —— 并把它们存入时间序列数据库。

另外，Grafana 以 Prometheus 为数据源，指向 localhost:9090。用户应通过运行相应查询从 RuuviTag 传感器取得具体数据，例如 `ruuvi_temperature_c{location="your location"}`，随后指标就会显示在先前选定的可视化里。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们有慷慨的永久免费套餐，且各种场景都有对应套餐。[今天就来免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 把电源（+）接到 pin 1（3v3 power）
- 把数据输出线接到 pin 7（GPIO 4）
- 把接地（-）线接到 pin 6（Ground）

**行文脉络**

- 第一部分：用 DHT22 传感器跟踪温度与湿度
- 第二部分：用 RuuviTag 传感器跟踪温度与湿度

*（本段由正文结构与核心要点自动整理。）*
