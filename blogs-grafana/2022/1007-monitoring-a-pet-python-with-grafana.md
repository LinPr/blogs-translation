# 用 Grafana 监控一条宠物蟒蛇

> 原文标题：Monitoring a pet python with Grafana
> 原文链接：https://grafana.com/blog/monitoring-a-pet-python-with-grafana/
> 发布日期：2022-09-10
> 原文作者：Paul Leroy、Astri Leroy

---

## 核心要点

- 目标是把爬宠箱（vivarium）的温湿度约束变成可告警的对象：皇家蟒需要 **50–70% 湿度**、**25±1°C 到 31±1°C** 的温度梯度，失控几小时就足以损害蛇的健康。
- 数据链路是 **8 个 DHT22 → ESP32 Thing → MQTT（Mosquitto）→ Node-RED → InfluxDB → Grafana**；Grafana 配置存 MySQL，前面套 Google IAP 做认证。
- 传感器按 **上/下、左/右、前/后** 八个位置布点，只用一个 ESP32 采集八路输入，其中「左上前」这一个点最接近地面热点，用来做趋势图。
- 告警分两类处理：温度是**立即闭环**问题，交给 Node-RED 自动控制加热灯；湿度**没有直接控制手段**，必须告警给人，这是整套系统存在的主要理由。
- 用 InfluxDB 的 `test` 数据点做「心跳」：它消失就意味着 Node-RED 挂了，从而把「数据缺失」和「数值越界」两种故障区分开。
- 树莓派上的 InfluxDB 在大查询下会明显变慢（SD 卡瓶颈），因此关键面板只查最近 **5 分钟**并做 `aggregateWindow`。

## 导读

这是一篇「用可观测性工具解决生活问题」的实录：作者和女儿为了让宠物蟒蛇 Pretzel 活得好，把爬宠箱的温湿度变成一条完整的指标管道——八个传感器、一个 ESP32、MQTT、Node-RED、InfluxDB，最后落到 Grafana 与 Slack 告警。文章真正有价值的地方不在工具清单，而在它如何处理「温度可以自动闭环、湿度只能叫人」这一现实约束，以及如何用一个人造心跳点区分「设备挂了」和「环境越界」。读完之后你能把这套分层思路迁移到任何「传感器 → 指标 → 告警 → 动作」的场景。

---

> 说明：原文含多张截图（传感器照片、传感器布点、Node-RED 流程、InfluxDB bucket 视图、Grafana 仪表盘、加热灯控制、移动端 UI 等），staging 抓取时图片链接已损坏、无法还原，故本文未收录；数据链路与响应路径改由下方示意图说明。

*Paul Leroy 是一位资深 IT 顾问，拥有 20 多年技术经验，背景是工业电气工程。他持有当前可考的全部七项 Google Cloud 认证。Paul 在 Big Data 与 Analytics 领域使用过多种技术，包括 Tableau、Cloudera 和 Alteryx。他运行着一个本地部署的 10 节点树莓派 K3S 集群，用它在家里监控和控制各种系统（其中包括一个爬宠箱）。业余时间他喜欢摄影和潜水（有时同时进行）。*

*Astri Leroy 正在读中学，目标是将来从事兽医或工程方向（还有充足时间做决定）。她是 Pretzel 的自豪主人，也参与了爬宠箱的搭建——至少焊接了一半的传感器到板子上，并构建了工作流。她的爱好包括美术和 Minecraft——顺序不一定如此。空闲时她会响应 Grafana 告警 ;P*

有趣的故事：2020 年夏天，我女儿 Astri 决定要养一只宠物。她对 Minecraft 的喜爱让美西螈（游戏某些生物群系里能找到）成为第一选择，但作为第一只宠物它并不理想（参见：pH 值、水温、喂养）。

选项二是蛇。我允许她养蛇的前提是，她必须围绕蛇做一番研究。最终她的选择缩小到玉米蛇（很好的入门蛇，但相当活跃）、[球蟒](https://en.wikipedia.org/wiki/Ball_python)，以及球蟒。作为一名 Python 开发者，我本人偏向 python。顾虑在于我们住在英国，这里比它的老家西非冷得多。蟒蛇需要 [50–70% 的湿度，以及爬宠箱内 25±1°C（77°F）到 31±1°C（87.8°F）的温度梯度](https://www.rspca.org.uk/adviceandwelfare/pets/other/royalpython?dclid=&gclid=Cj0KCQjwlK-WBhDjARIsAO2sErQCkIeLrOjM3iytDEXc4OQu0fF65i5eFriGfvUyttTOIi-xEUxHMbsaAiXiEALw_wcB)。

（继续之前有两点要说明：英国大多数皇家蟒是人工繁殖的，几乎没有非法交易；即便如此，我们还是在有信誉的商店购买的。第二点是，所有种类的蟒蛇都受不了寒冷，所以它们对当地的[三种](https://www.wildlifetrusts.org/how-identify/identify-snakes)蛇类都构不成威胁。不过它们价值相当高，因此育殖者很多。）

> 💡 **译注**：原文这里玩了个语言梗——ball python（球蟒）和 Python 语言同名，作者作为 Python 开发者因此「偏心」。皇家蟒（royal python）与球蟒其实是同一个物种（*Python regius*）的两个常用名，英国宠物市场惯用前者。文中反复出现 royal python 与 ball python，指的都是 Pretzel 这一条蛇。

在我们定下养一条宠物蟒之后——Astri 给它取名 Pretzel——我们需要一套监控系统，来支撑她照顾这条蛇的能力。这意味着系统必须便于移动、易于使用。额外的好处是：它给了我机会，把「我早晚得了解一下」清单上的几项技术划掉。

本文中，我会带你走一遍我们如何用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、InfluxDB、Mosquitto 和 Node-RED 把它搭起来。Astri 则参与了爬宠箱的搭建，焊接了至少一半的传感器到板子上，并构建了部分工作流。

## 起步

搭建这套系统需要不少零件：

- [Arduino IDE](https://www.arduino.cc/en/software)，用来给 ESP32 Thing 编程
- [K3s](https://k3s.io/)，用来跑 Kubernetes 集群（总得有个地方跑吧？）
- [MQTT](https://mosquitto.org/)，用来接收来自 ESP32 的消息
- [Nodered](https://nodered.org/)，用来处理消息并进行控制
- [InfluxDB](https://www.influxdata.com/influxcloud-trial/?utm_source=google&utm_medium=cpc&utm_campaign=2020-09-03_Cloud_Traffic_Brand-InfluxDB_INTL&utm_term=influxdb&gclid=Cj0KCQjwlK-WBhDjARIsAO2sErSWDg1U3KrhYxerSreAMowbkrRWik4gErTNZFJ-Rhop2e5ooZyo_zgaAiS6EALw_wcB)，用来存储数据
- [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)，用来监控并创建告警（说实话，你就是为这个来的）
- [MySQL](https://dev.mysql.com/)，用来存 Grafana 配置
- [Slack](https://slack.com/)，用来分发告警
- [Identity aware proxy](https://cloud.google.com/iap)，用来认证用户
- [Google Load Balancer](https://cloud.google.com/load-balancing/docs/https)，用于提供 CDN 与证书管理

我们选择 Kubernetes 作为方案的计算层，因为使用一个容错平台是合理的。而且这也让测试和替换方案的某一层变得非常简单。

### 高层架构

高层架构需要几块东西协同工作，核心要素是自动化。数据从传感器经 Node-RED 推入 InfluxDB。Grafana 的设置存储在 [MySQL](https://grafana.com/grafana/plugins/mysql/?pg=blog&plcmt=body-txt) 中，用户界面通过 identity aware proxy 访问——我想，Google 建的认证系统总比我建的强。我之前写过这件事，你可以去看[Grafana 借助 JSON web token 实现的出色集成能力](https://medium.com/@paulleroy/using-grafana-behind-the-google-identity-aware-proxy-a97dfedd3654)。

下图把这条链路串起来：

![上行为数据链路：8 路 DHT22 经 ESP32 发 MQTT 到 Node-RED，Node-RED 把温湿度写入 InfluxDB 的 snek bucket，Grafana 查询后出图并触发告警；下行是控制与通知：温度越界由 Node-RED 直接开关加热灯闭环，湿度越界则只能发 Slack 让人处理。](/images/posts/grafana/1007-monitoring-a-pet-python-with-grafana/01-data-path.svg)

### 传感器系统

传感器系统由一块 [ESP32 Thing](https://shop.pimoroni.com/products/sparkfun-esp32-thing?variant=43147900362) 和 8 个 [DHT22](https://thepihut.com/products/am2302-wired-dht22-temperature-humidity-sensor) 温湿度传感器组成。我用[这份指南搭建了模板](https://learn.sparkfun.com/tutorials/rht03-dht22-humidity-and-temperature-sensor-hookup-guide/all)，并修改代码以支持八路输入（上/下、左/右、前/后）而不是一路；MQTT 部分则参考了[这份指南](https://randomnerdtutorials.com/esp32-mqtt-publish-subscribe-arduino-ide/)。

### 控制系统

我需要构建一个自定义容器，因为我希望在容器被加载到集群之前就把必要的库预装好。当容器被配置为加载这些库时，启动时间会增加几分钟，所以我选择了预构建的容器镜像。

诀窍是在 [Google Cloud Build](https://cloud.google.com/build) 上为树莓派构建 ARM 容器，下面是我用的代码：

构建命令：（使用 Google Cloud Build 构建 ARM64 容器）

```
gcloud builds submit
--substitutions="_DOCKER_BUILDX_PLATFORMS"="linux/arm64",_REGISTRY_LOCATION
="europe-west1-docker.pkg.dev",_REGISTRY="pi-cluster",_REGISTRY_APPLICATION
="nodered",_BUILD_FILE="Dockerfile.NodeRedBase",_BUILD_CONTEXT="."
--config="cloudbuild.yaml"
```

Cloudbuild.yaml

```
steps:
    - name: 'gcr.io/cloud-builders/docker'
      args: ['run', '--privileged', 'linuxkit/binfmt:v0.7']
      id: 'initialize-qemu'
    - name: 'gcr.io/cloud-builders/docker'
      args: ['buildx', 'create', '--name', 'mybuilder']
      id: 'create-builder'
    - name: 'gcr.io/cloud-builders/docker'
      args: ['buildx', 'use', 'mybuilder']
      id: 'select-builder'
    - name: 'gcr.io/cloud-builders/docker'
      args: ['buildx', 'inspect', '--bootstrap']
      id: 'show-target-build-platforms'
    - name: 'gcr.io/cloud-builders/docker'
      entrypoint: 'bash'
      timeout: '2400s'
      args:
      - '-c'
      - |
        docker buildx build --platform $_DOCKER_BUILDX_PLATFORMS --tag $_REGISTRY_LOCATION/$PROJECT_ID/$_REGISTRY/$_REGISTRY_APPLICATION:latest \
        --tag $_REGISTRY_LOCATION/$PROJECT_ID/$_REGISTRY/$_REGISTRY_APPLICATION:$(date +%Y%m%d%H%M%S) --push -f $_BUILD_FILE $_BUILD_CONTEXT
timeout: '2400s'
options:
    env:
        - 'DOCKER_CLI_EXPERIMENTAL=enabled'
substitutions:
    _DOCKER_BUILDX_PLATFORMS: 'linux/amd64,linux/arm64'
    _REGISTRY_LOCATION: 'europe-west1-docker.pkg.dev'
    _REGISTRY: 'fixme'
    _REGISTRY_APPLICATION: 'fixme'
    _BUILD_FILE: 'Dockerfile'
    _BUILD_CONTEXT: '.'
```

Dockerfile.nodered

```
FROM nodered/node-red

# Copy package.json to the WORKDIR so npm builds all
# of your added nodes modules for Node-RED
# COPY package.json .
RUN npm install --unsafe-perm --no-update-notifier --no-fund --only=production
RUN npm install --no-audit --no-update-notifier --no-fund --save --save-prefix=~ --production

# You should add extra nodes via your package.json file but you can also add them here:
#WORKDIR /usr/src/node-red
RUN npm install node-red-node-smooth node-red-contrib-amqp node-red-contrib-bigtimer node-red-contrib-cron-plus node-red-contrib-filter \
node-red-contrib-google-cloud node-red-contrib-google-iot-core node-red-contrib-huemagic node-red-contrib-iot-in-gcp node-red-contrib-redis \
node-red-node-mysql node-red-node-base64 node-red-node-google node-red-node-mysql node-red-node-rbe node-red-node-tail node-red-node-stomp \
node-red-contrib-kubernetes-client node-red-node-feedparser node-red-contrib-influxdb node-red-node-irc node-red-contrib-slack \
node-red-contrib-slackbot node-red-contrib-sun-position node-red-node-rbe node-red-node-tail node-red-node-email node-red-node-irc \
node-red-node-twitter node-red-contrib-auth node-red-node-email node-red-node-feedparser node-red-node-twitter node-red-contrib-neo4j-bolt \
node-red-contrib-neo4j node-red-contrib-prometheus-exporter node-red-contrib-counter node-red-contrib-msg-speed node-red-contrib-web-worldmap \
node-red-contrib-telegrambot node-red-contrib-sendgrid node-red-contrib-proj4 node-red-dashboard node-red-node-geofence \
node-red-contrib-discord node-red-contrib-postgresql node-red-contrib-uuid node-red-node-snmp node-red-contrib-discord \
node-red-contrib-kafka-client \
node-red-contrib-smartthings \
node-red-contrib-zigbee2mqtt-devices \
node-red-node-mongodb google-auth-library \
# googleapis\
#node-red-contrib-zigbee
```

### 数据采集

来自 Node-RED 的数据被推入 InfluxDB。我把 InfluxDB 作为[容器](https://hub.docker.com/layers/influxdb/library/influxdb/2.2.0-alpine/images/sha256-773cd5c1c13206b041699ce85c15f102a47f2a873cd795e19bccc9a4fa611ad8?context=explore)运行——它的起步 manifest 相当可靠。应女儿的要求，我建了一个名为 "Snek" 的 bucket，它现在还在。Influx 里的数据是原始时序：八个位置，加上类型、湿度、温度。值只是一个浮点数，湿度是 0–100，温度单位是摄氏度。

另外还有三个我想追踪的数据点：两盏灯的状态，以及一个来自 Node-RED 的测试点。测试点给了我一个手段——它消失就告警，因此我能检测到 Node-RED 是否已经挂掉。反过来如果 Influx 挂了，我会在 Node-RED 里收到源告警。

在那个 Influx bucket 视图里，测试点是顶部那条蓝线；湿度区间落在 35–80 之间；温度紧贴 24–32 的窄带；底部那两条 0 和 1 的线则是两盏灯传感器的读数。

### 告警

这里的挑战是围绕正确的条件发出正确的告警。温度是一个即时的控制问题：即便只短时间波动过大，也会损害蛇的健康。自动控制系统足以应付这一点。但在当前的搭建中，湿度没有直接的控制手段，因此告警给人、由人来处理至关重要。

在这张仪表盘里，我们设置了关键面板，用来显示爬宠箱的湿度，以及热侧、冷侧（是的，蛇需要温度梯度，这样它才能移动到让自己舒适的位置）的温度，还有中间区域（那里没有传感器）的预测值。

这些图表追踪湿度和温度，用于告警所需的趋势分析。底部图表显示输入（以及数据中的空洞），还有 Influx 测试点（它告诉我数据究竟是缺在传感器侧还是 Node-RED 侧）。

瞬时值不需要在长时间段上做聚合。Influx 在大查询下似乎会变慢（SD 卡加树莓派的「福利」之一），所以限制关键图表的数据量是件好事。下面是这些图表的代码（过滤器可针对任意传感器调整）：

```
from(bucket: "snek")
  |> range(start: -5m, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] =~ /^vivarium\/sensor\/.*\/temperature$/ and r["_measurement"] =~ /left\/top\/front/)
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "mean")
```

监控其它部件也挺有意思，因为日光灯关掉会影响温度和湿度。同样，如果蛇在活动或者箱门被打开，也会大幅影响温湿度。这里你可以看到冷侧不够冷，但那是热浪期间室外温度带来的副产物。

左上前那个传感器给出的读数最接近地面最热点，因此它被用于趋势图，每个区域使用不同的过滤器。

```
from(bucket: "snek")
 |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
 |> filter(fn: (r) => r["_measurement"] =~ /^vivarium\/sensor\/left\/top\/front\/temperature$/ )
 |> map(fn: (r) => ({ r with _measurement: "temperature", _value: r._value}))
 |> aggregateWindow(every: 5m, fn: mean, column: "_value", createEmpty: true)
```

### 响应

调节温度相对简单，因为可以用一个简单的开关或调光器接在加热灯上实现。

### 移动端

借助 Node-RED 的 UI，我们做了一个简单的视图和控制系统，用于在温度过高、需要关掉加热器时介入。它也会提醒我在 Pretzel 的喂食时间晚于日落时把灯打开。如果蛇被独自留下几天，从互联网上控制就至关重要。

对于这个 UI 客户端，它只是流程的扩展，用来在界面上显示温度和湿度。不过我用的是开关的输入，而不是流程的输出，来表示灯是开是关。这意味着在发出开或关的信号之后，流程会等待 ESP32 返回确认，以验证控制信号确实发出去了。这样就从循环里去掉了一个未知量（灯到底开/关了吗？）。

就这样！所有这些要素合在一起，提供了我们所需的关于爬宠箱状况的全部信息。

## 后续工作

多亏了这套监控系统，Pretzel 过得很好，但有两个组件我并不太满意。第一个是我希望 Grafana 把告警发到控制系统里的一个 webhook，而不是依赖 Node-RED。Node-RED 很棒，但告警不是它的强项。问题在于 Grafana 要求 webhook 使用有效证书。我希望把它正规地建起来，而不是破坏安全性，所以我想把证书服务搭出来，确保它在大规模下也能工作。

我的第二个问题是 ESP32 Thing 的 Wi-Fi 有点不靠谱。它有很大的代码开销，而且连接建立与数据发布之间的延迟很长。所以我正在测试一个 RFM 设备，[Featherwing RFM69](https://learn.adafruit.com/radio-featherwing/using-the-rfm69-radio)。目前我把原型机放在兰花上做测量。

它将会搭配调光控制，而不是开关控制；原型机上已经能看到温度和湿度的实时面板。

有了监控蟒蛇的成功经验，我很期待看到这件事会发展成什么样。

*想把你的 Grafana 故事和仪表盘分享给社区？写信到 [stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

- **可观测性系统的价值取决于「告警之后能不能动」**：温度能闭环（Node-RED 直接控加热灯），湿度只能通知人，作者把这两条路径明确分开——这比把所有告警都塞进一个 Slack 频道要清醒得多。
- **人造心跳点是被低估的技巧**：一个由 Node-RED 定期写入 InfluxDB 的 `test` 点，把「管道断了」和「环境异常」区分开；没有它，缺失数据看起来和数值正常完全一样。
- **约束来自硬件，不是软件**：树莓派 + SD 卡让 InfluxDB 在大范围查询下明显变慢，于是关键面板只查 5 分钟并做 `aggregateWindow`——采样窗口的设计是被 I/O 逼出来的。
- **控制回路要等确认，不要信「已发送」**：移动端读的是开关输入（ESP32 回报的真实状态）而非流程输出，这样就不会出现「以为灯关了其实没关」的假象。
- **这套分层可以整体搬走**：传感器 → 消息总线 → 规则引擎 → 时序库 → 可视化与告警，任何「物理量 → 指标」的场景都能套用，换掉的只是最上层的 Grafana 面板内容。
- 一句话概括：把一个爬宠箱当成生产系统来运维，得到的是同样的一套纪律——采样、心跳、闭环、以及承认有些事只能叫人。
