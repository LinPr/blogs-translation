# 跑者与骑行者如何把 Garmin 设备同步到 Grafana Cloud，分析健身指标

> 原文标题：How runners and cyclists can sync Garmin devices to Grafana Cloud to analyze fitness metrics
> 原文链接：https://grafana.com/blog/how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics/
> 发布日期：2022-09-27

---

## 核心要点

- 用 Garmin 手表采集心率/速度/海拔等遥测，经 Connect IQ 应用通过 Bluetooth LE 转到手机，再由手机发起 HTTPS POST 打进 Grafana Agent。
- Grafana Agent 用 `integrations-next` 的实验特性开启 JSON 接收端点，充当**无状态监听层**；把容器丢到 Google Cloud Run 就得到可水平扩展的接入层。
- Agent 版本锁定在 `grafana/agent:v0.25.1`，需要同时开 `-enable-features integrations-next` 和 `-config.expand-env` 两个参数。
- 数据以 JSON log line 形式写入 Grafana Cloud Logs，再用 LogQL 的 `| logfmt | line_format | json | unwrap` 链条把日志「拗」成数值序列。
- 查询 `avg_over_time({app="lokiruns"} | ... | unwrap heartrate [2s]) by (user)` 得到按用户分组的实时心率曲线。
- 这套架构的适用范围远超运动数据：本质是「无联网能力的简单设备 + 有算力和网络的边缘设备 + 云端存储」的通用 IoT 范式。

## 导读

这篇文章表面上是两个跑步爱好者的玩具项目，实际上演示了一个非常典型的 IoT 接入架构：手表没有网络，手机有网络但没有长期存储，云端有存储但需要一个无状态的接入口。三个角色各司其职，中间的协议选择全部落在「能跑通就行」的实用主义上——BLE 传 JSON、HTTPS POST 进门、日志系统当时序库用。读完你会拿到一条完整的可复制链路（含 Dockerfile、`gcloud` 命令和 Monkey C 代码片段），也会看清用日志系统存指标这件事什么时候划算、什么时候该换 Prometheus remote write。

## 基础设定

嗨，我是 Emil，Grafana Labs 的一名解决方案工程师。如果你和我打过照面（IT 这个精彩的世界很小），你会知道我在企业软件与服务领域已经做了很久。有意思的是，日志文件分析的价值和洞察，直到最近才真正进入我的视野。

……好吧，也不完全是这样：2004 年前后，我认真考虑过开发一套系统，让我可以在浏览器里「tail」不同机器上的日志文件。我想，如果当年真做了，我现在应该已经发财了。但我会更快乐吗？不一定，因为真正让我快乐的是跑马拉松（当然不只是这个）。

多亏这份热爱，我最近又有了一个大想法：为什么不把日志分析和跑步结合起来？我的最终目标并不是提高配速之类的，纯粹是觉得好玩——而且在这个越来越互联的世界里，攒一点真实的 IoT 经验是好事。

[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 提供的能力正好适合这个项目。如果你还不了解 Loki：它是受 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 启发的开源、可水平扩展、高可用、多租户日志聚合系统，也是 Grafana Labs 的日志分析产品 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud Logs](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的底座。

这个 Loki 与跑步的混搭想法，来自我和好友兼跑友 Stefan 的一次讨论。Stefan，你自己介绍一下吧：

大家好，我叫 Stefan，和 Emil 一样是 Grafana Labs 的解决方案工程师。2004 年那会儿我肯定没想到过在浏览器里 tail 多机日志——那时候我还太小了！——但我得承认，在知道 Grafana Loki 之前，我在 SSH 会话里「tail」和「grep」日志的时间实在是太长了。另外，我也确实热爱跑步，虽然主要在奥地利阿尔卑斯山周边那些漂亮的越野小径上。

这篇文章里，我们会带你走一遍这个项目：从一个 IoT 传感器（我们的运动手表）采集指标（我们的心率），以 JSON 格式把这些指标写入，然后在 Grafana 仪表盘上做可视化。

我们使用的数据产生者是 Garmin 设备，它们在我们跑步时采集各种人体遥测数据。（骑行码表也可以。）不过更广泛的用例并不局限于这些设备和这类遥测。相反，这套架构是一个 IoT 范例，适用范围要广得多：**没有直连互联网能力的简单设备，与具备更强算力和互联网连接的边缘设备通信**。

在我们的例子里，简单设备是手表和码表，边缘设备是智能手机。放到现实世界中，它们可能是化工厂、车间或厨房电器里的传感器，用来监控、控制关键流程并发出告警——或者只是让操作员的日子好过一点。

## 搭建数据采集

由于我们希望对设备采集的数据做分析，我们决定把数据统一汇聚到云端。我们还需要一个可扩展的——也就是无状态的——基础设施，来监听来自边缘设备可能极为海量的数据。然后，还需要一个可扩展的层把数据持久化，并允许我们查询。

我们做的第一件事，是用 Garmin 的 CONNECT IQ 软件开发套件构建一个跑在智能手机上的设备应用。它从设备的传感器读取信息，发给我们部署的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/data-configuration/agent/?pg=blog&plcmt=body-txt)，由 Agent 把数据持久化到 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 中。

通常，Grafana Agent 的职责是抓取指标、监听 trace、读取日志文件；但它格外好用的地方在于，我们可以把它配置成同时[监听传入的 JSON 载荷](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/app-agent-receiver-config/?pg=how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics&plcmt=in-text)。这样一来，我们就有了一个无状态的监听器。

把 Agent 塞进容器、扔到 Google Cloud Run 上，我们就得到了一个无状态且可扩展的层。最后，我们把 Grafana Agent 配置成把数据发送到 Grafana Cloud Logs。

![三段式 IoT 接入链路：手表通过 BLE 把 JSON 交给手机上的 Connect IQ 应用，手机以 HTTPS POST 打到 Cloud Run 上的 Grafana Agent，Agent 再写入 Grafana Cloud Logs，最后由 Grafana 仪表盘用 LogQL 查询。](/images/posts/grafana/1018-how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics/01-iot-path.svg)

（如果你还没有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，[现在可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

## 把一切串起来

下面是你开始之前需要准备的东西：

- 一个 Google Cloud 账号
- 安装并完成认证的 Google Cloud SDK
- 已启用的 Google Cloud Run API
- 一个已创建的 Google Cloud Run 服务，名字记为 `$YOUR_GCP_CLOUDRUN_SERVICENAME`
- 给这个 Cloud Run 服务加四个环境变量：`API_KEY`、`URL`、`PASSWORD` 和 `USERNAME`
- Visual Studio Code
- 安装并配置好的 Garmin Connect IQ SDK（包括开发者密钥）

起步时，先构建一个包含 Grafana Agent 及其配置的 docker 容器：

`git clone <https://github.com/digitalemil/LokiRuns.git>`

切换到 LokiRuns 目录并构建容器。

Dockerfile：

```
FROM grafana/agent:v0.25.1

RUN apt-get update -y
RUN apt-get upgrade -y

COPY lokiruns-agent-config.yaml /opt

ENTRYPOINT /bin/agent -config.expand-env
-enable-features integrations-next
--config.file=/opt/lokiruns-agent-config.yaml
```

修改 `env.sh` 脚本以反映你的设置并执行它。它会要求你输入 `API_KEY`，这个 key 用于 Agent 认证设备。`API_KEY` 会被写入 Garmin 资源里的 strings.xml 文件。

```sh
#!/bin/sh

export VERSION=0.0.1
export PLATFORM=linux/amd64
export GCP_REPO=eu.gcr.io
export GCP_PROJECTID=$YOUR_GCP_PROJECTID

export CLOUDRUN_ENDPOINT=https://thegym.theblackapp.de/collect
read -p "Please insert the API_KEY shared by Grafana Agent
and device: " API_KEY
export API_KEY

sed "s@{CLOUDRUN_ENDPOINT}@$CLOUDRUN_ENDPOINT@g;
s@{API_KEY}@$API_KEY@g;"
garmin-connectiq/resources/strings/strings.xml.template
>garmin-connectiq/resources/strings/strings.xml
```

接下来，设置 Cloud Run 服务的环境变量。为此你需要 Grafana Cloud Logs 服务的详细信息。同时创建一个 `API_KEY`，我们后面把它称为 `PASSWORD`。

执行 `make.sh` 来构建并推送你的容器：

`emil@Emils-MacBook-Air LokiRuns % ./make.sh`

通过 Google Cloud 控制台或 gcloud 命令更新你的 Cloud Run 服务。它应该看起来大致如下：

```sh
gcloud run deploy $YOUR_GCP_CLOUDRUN_SERVICENAME \
--image=eu.gcr.io/$YOUR_GCP_PROJECTID/lokiruns-v0.0.1@$H
ASHASH_OF_YOURCONTAINER \
--region=europe-west4 \
--project=$GCP_PROJECTID \
 && gcloud run services update-traffic
$YOUR_GCP_CLOUDRUN_SERVICENAME --to-latest
```

你的设备需要和边缘设备通信，边缘设备需要和你的监听服务通信。这正是我们用 Garmin Connect IQ 的地方。Garmin 设备上的应用用 Monkey C 编写，在这个场景里，你只需要读取传感器数据，然后通过 Bluetooth LE 把 JSON 数据远程触发一次边缘设备（手机）上的 HTTPS POST。

下面是代码片段。这段代码在设备（比如手表）上执行，读取传感器的数据，然后创建一个包含这些数据的 WebRequest 对象，通过 Bluetooth 发送给已连接的手机并在手机上执行。HTTPS 调用的结果会再通过 Bluetooth 返回给设备。

```java
function onSensor(sensorInfo) {
       hr= sensorInfo.heartRate;
       speed= sensorInfo.speed;
       altitude= sensorInfo.altitude;
       heading= sensorInfo.heading;
       …
       var line = {
       "message" => logline,
       "level" => "info",
       "context" => labels ,
       "timestamp"=> dateString
       };

       var logs = {
         "logs" => [line]
       };
       var key=Ui.loadResource(Rez.Strings.API_KEY);

       var options = {
          :method => Communications.HTTP_REQUEST_METHOD_POST,
          :headers => { "Content-Type" =>   Communications.REQUEST_CONTENT_TYPE_JSON, "x-api-key" => key },
          :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_URL_ENCODED
      };
      var responseCallback = method(:onReceive);
      Communications.makeWebRequest(url, logs, options, method(:onReceive));
…
```

> 💡 **译注**：留意 `Communications.makeWebRequest` 这行的执行位置——它是**在手机上**跑的，不是在手表上。Monkey C 的这套 API 会把请求序列化后经 BLE 交给配对的手机代为执行，再把响应回传。这是 Garmin 生态里绕开「手表不能直连网络」的标准做法，也正是本文所谓「简单设备 + 边缘设备」分工的具体实现：真正发出 HTTP 请求的是手机，手表只负责产数据。

## 注意：如果你想测试上面的东西……

请从源码为你的设备构建可执行文件——否则我们没找到在设备上输入数据（URL 等）的好办法。设备上没有文本输入，这些值会是硬编码的。

打开 Visual Studio Code 并安装 Monkey C 扩展。

通过 SdkManager 下载 Connect IQ SDK（我们用的是 4.1.4）。

在 Visual Studio Code 中打开这个仓库的克隆，把 `garmin-connectiq` 文件夹加入 Workspace（菜单：File => Add Folder to Workspace）。然后从 Visual Studio Code 的命令面板选择「Monkey C: Build for Device」构建二进制文件。它会问你目标设备（把你的设备加到 `manifest.xml` 的 `iq:products` 下）和输出文件夹。

用 USB 线连接设备，它应该会在电脑上显示为一个卷。把二进制文件复制到这个卷上的 `Garmin/Apps` 目录。断开连接，一切就绪。

这个应用会以 `LokiRuns` 的名字作为一项 Activity 出现。在 Fenix 和 Forerunner 上，你按右上角的按钮，然后按三次 `Down`，直到高亮 `LokiRuns`。再按一次右上角按钮就会启动应用，很快你就能在 Grafana Cloud 栈里看到数据。

## 创建一个 Grafana 仪表盘

剩下唯一的事，就是搭一个漂亮的仪表盘来监控你的跑步指标！假设你已经是 Grafana 专家，我们这里保持简单，只把从日志里取出的几个指标拼成几个面板。

下面是我们用来按用户绘制心率随时间变化的面板：

```
avg_over_time({app="lokiruns"}
  | logfmt
  | line_format `{{.message}}`
  | json
  | unwrap heartrate [2s]) by (user)
```

基本上你需要做的是：

1. 选对日志流：`{app="lokiruns"}`
2. 去掉非 JSON 的部分（例如 `timestamp="2022-07-30 10:36:39 +0000 UTC" kind=log message="`），用 `| logfmt | line_format` 配合行模板 ``{{.message}}``
3. 用 `| json` 解析带传感器数据的 JSON 消息
4. unwrap 出数值，以便用于[聚合函数](https://grafana.com/blog/2021/01/11/how-to-use-logql-range-aggregations-in-loki/?pg=how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics&plcmt=in-text)：`| unwrap heartrate`
5. 按用户对时间区间求平均：`avg_over_time (... [2s]) by (user)`

你会得到类似下面这样的仪表盘。这里我们监控最后位置、心率随时间变化、配速随时间变化、速度随时间变化，以及最后的心率值。

查看这些指标，对分析你的跑步表现和当前体能状态很有帮助。在 Grafana 9.1 里，你甚至可以[把仪表盘设为公开](https://grafana.com/blog/2022/08/17/new-in-grafana-9.1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/?pg=blog&plcmt=body-txt)，如果你想把自己的最近一次跑程分享给教练、朋友或家人。

感谢阅读——祝你跑得快、骑得猛、练得久！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace 和仪表盘最省事的方式。我们有慷慨的永久免费额度，以及适配各种用例的付费方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **把「不能联网的设备」当约束而不是缺陷来设计**：手表负责采集、手机负责联网、云端负责存储，每一层都不需要知道下下层的存在，因此每层都能独立替换。
- **日志系统可以临时充当指标库**：Loki 本身不存数值，但 `| unwrap` 能在查询期把日志字段还原成数值序列，配 `avg_over_time` 做区间聚合。适合低频、结构简单的场景，代价是写入侧不做数值校验，查询侧每次都要解析。
- **接入层要无状态**：Agent 只做「收 JSON 就转发」，所以能直接跑在 Cloud Run 这种按请求扩缩的平台上；有状态的部分全部推给 Grafana Cloud。
- **安全边界在 API key 上**：`x-api-key` 由 Agent 校验，key 通过 `strings.xml` 编进设备固件——这意味着轮换 key 要重新刷固件，玩具项目可以接受，生产环境应当改成短期凭证。
- **这套模式可平移**：把 Garmin 换成任何「BLE/串口/私有协议 + 边缘网关」的工业设备，链路结构完全不变，区别只在协议适配层。
