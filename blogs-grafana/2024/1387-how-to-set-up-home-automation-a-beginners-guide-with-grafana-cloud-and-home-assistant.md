# 如何搭建家庭自动化：Grafana Cloud 与 Home Assistant 入门指南

> 原文标题：How to set up home automation: A beginner's guide with Grafana Cloud and Home Assistant
> 原文链接：https://grafana.com/blog/how-to-set-up-home-automation-a-beginners-guide-with-grafana-cloud-and-home-assistant/
> 发布日期：2024-01-11

---


## 核心要点

- 例如，我希望在某个 Ring 家庭安防传感器电量很低（< 20%）时被提醒，这样能在电池耗尽前换掉
- 我把从这段经历中学到的一切做成了一场 GrafanaCon 2023 分享
- 如果它们运行正常，你就可以打开 Home Assistant 首页：访问 Raspberry Pi 的 IP 地址/URL，后面加上 Home Assistant 的端口号（8123）
- 手动安装（可行，但基本靠自己支持）
- 你可以通过查看当前正在运行的容器快速验证安装是否成功

## 导读

我第一次听说 Home Assistant，是因为上一份工作的经理分享说：他用家庭自动化让 Alexa 在妻子起床准备出门时播报天气，以此讨她欢心。之后，他给我们展示了他那些很酷的 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) dashboard —— 他把整套家庭自动化系统可视化在自家地下室的屏幕上。（全文分 4 个小节展开。）

---

事有凑巧，不久之后我就有机会为 Grafana Labs 工作，并开始用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 搭建自己的家庭自动化环境。（如果你还没有账号，可以[在这里免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）用我已经拥有的设备，我从零起步，达到了家庭自动化的中级熟练水平，并配上相应的 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)。

我把从这段经历中学到的一切做成了一场 [GrafanaCon 2023 分享](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)。本文会为那场分享中涉及的概念提供一份分步指南，让你能借助几台智能设备把家可视化并监控起来。你甚至可能做出这样的 dashboard：

%3Aquality(90)%2F&w=3840&q=75)

## 家庭自动化入门

开始之前，这是你需要的硬件清单：

- Raspberry Pi 3 或 Raspberry Pi 4
- Wi-Fi 路由器
- 一些智能设备 —— 我会用智能插座（Wemo/Belkin）、智能开关（Meross）、恒温器（Ecobee）、安防系统（Ring）、一台 HP 打印机和一台 MacBook

我在陈述显然的事实，但从架构上说，你所有的智能设备（包括 Raspberry Pi）都需要连接到家里的 Wi-Fi 路由器。本质上，Raspberry Pi 应该能与所有智能家居设备通信。（如果效果更好，你甚至可以把 Raspberry Pi 接到路由器的以太网口。）下面是我家环境的样子：

%3Aquality(90)%2F&w=3840&q=75)

## 为家庭自动化搭建 Home Assistant、MQTT、Prometheus 与 Grafana Cloud

这一节我会深入讲安装与配置细节。按下面的步骤清单操作。

### Home Assistant

这个项目里我会用 [Home Assistant](https://www.home-assistant.io/) 作为主要的家庭自动化软件。它是一款免费开源的家庭自动化软件，被设计成智能家居设备的中央控制系统，注重本地控制与隐私。

这家公司[推荐了几种不同的安装方式](https://www.home-assistant.io/installation/) —— 我会用 Raspberry Pi 的「[Install Home Assistant Container](https://www.home-assistant.io/installation/raspberrypi#install-home-assistant-container)」选项。下面是我使用的 docker run 命令：你可以复制它，并填入你自己的时区与存储目录。


```
docker run -d \
--name homeassistant \
--privileged \
--restart=unless-stopped \
-e TZ=America/Toronto \
-v /home/pi/homeassistant:/config \
--network=host \
ghcr.io/home-assistant/home-assistant:stable
```

如果你想复制粘贴上面的代码，这里是需要填入你自己的时区与存储目录的位置：

%3Aquality(90)%2F&w=3840&q=75)

你可以通过查看当前正在运行的容器快速验证安装是否成功。

%3Aquality(90)%2F&w=3840&q=75)

如果它们运行正常，你就可以打开 Home Assistant 首页：访问 Raspberry Pi 的 IP 地址/URL，后面加上 Home Assistant 的端口号（8123）。

%3Aquality(90)%2F&w=3840&q=75)

Home Assistant 一旦启动运行，就会自动开始发现并识别你网络上的部分智能设备（以及不那么智能的设备 🙂）。我的实例自动找到了家里的路由器和三星电视。

%3Aquality(90)%2F&w=3840&q=75)

要手动添加智能家居设备，请按[这里记录的流程](https://www.home-assistant.io/getting-started/integration/)操作。

### MQTT

这是我家庭实验室里更重要的集成之一，我需要它把数据从 [Ring 家庭安防系统](https://ring.com/ca/en/security-system)里取出来。

如果你在 Home Assistant 网站上搜索 MQTT 集成，会出来好几个。我用的是[标准那个](https://www.home-assistant.io/integrations/mqtt/)。这一步的前置条件之一是在家庭网络中运行一个 MQTT broker。我从[这份指南](https://github.com/tsightler/ring-mqtt/wiki)了解到，MQTT broker 有三种可能的安装方式：

- **Home Assistant Add-on 安装**（供运行 Home Assistant OS 或 Home Assistant Supervised 的用户使用）
- **Docker 安装**（完全支持，且强烈推荐）
- **手动安装**（可行，但基本靠自己支持）

我选择了 **Docker 安装**，并按以下步骤把它跑起来：

- 在 Raspberry Pi 上**拉取 docker 镜像**：`docker pull tsightler/ring-mqtt`
- **运行初始设置命令。**这有助于与你的 Ring 账号建立认证。下载后续通信所需的 API key。

  **这是通用命令：** docker run -it –rm –mount type=bind,source=**<host\_path>**,target=/data –entrypoint /app/ring-mqtt/init-ring-mqtt.js tsightler/ring-mqtt

  **这是我实际使用的具体命令：**`docker run -it --rm --mount type=bind,source=/home/pi/ha-ring-mqtt,target=/data --entrypoint /app/ring-mqtt/init-ring-mqtt.js tsightler/ring-mqtt`
- 现在你的账号已认证并关联，用这条命令**运行 MQTT broker**：

  **通用命令：** docker run -it –rm –mount type=bind,source=**<host\_path>**,target=/data –entrypoint /app/ring-mqtt/init-ring-mqtt.js tsightler/ring-mqtt

  **我使用的具体命令：**`docker run -d --name ring-mqtt --restart unless-stopped --mount type=bind,source=/home/pi/ha-ring-mqtt,target=/data tsightler/ring-mqtt`

MQTT 有一个重要的配置修改：把 config.json（位于 host\_path 下）里的「mqtt\_url」字段从 localhost 改成承载 MQTT 的 Raspberry Pi 的 IP 地址 —— 这是因为我们是在 Docker 里运行它。这个修改建立了 IoT 设备与试图发布消息的 MQTT broker 之间的连通性。见下面的截图。

%3Aquality(90)%2F&w=3840&q=75)

完成之后，你应该能在 Integrations 里看到大部分 IoT 设备（看看下面 MQTT 图块里列出的 12 个设备与 60 个实体）以及 Overview HomeAssistant dashboard 中出现。我的看起来是这样：

%3Aquality(90)%2F&w=3840&q=75)

### Prometheus

如果你在 Raspberry Pi 上还没有安装 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 服务器，按下面的步骤快速装一个：

%3Aquality(90)%2F&w=3840&q=75)

如果你想在自己家里使用，这里是代码：


```
# Search for Prometheus packages
sudo apt-cache search Prometheus

# Install Prometheus
sudo apt-get install prometheus

# Verify Prometheus installation
sudo systemctl status prometheus

# Start Prometheus automatically on reboot
sudo systemctl enable prometheus
```

安装完成后，有一件事很重要：让 Home Assistant 服务器为它通过集成访问到的数据生成 Prometheus 指标。（详见这份 [Home Assistant Prometheus 集成文档](https://www.home-assistant.io/integrations/prometheus/)。）我通过编辑 /home/pi/homeassistant 下的文件修改了 Home Assistant 配置 —— 该目录会同步到 Home Assistant 容器里的 /config 目录。做法如下：

%3Aquality(90)%2F&w=3840&q=75)

之后，配置你的 Prometheus 服务器去抓取 Home Assistant 指标，像这样：

%3Aquality(90)%2F&w=3840&q=75)

### Grafana Cloud

你可以用 Grafana Cloud 存储 Home Assistant 指标，然后基于这些指标做 dashboard/告警。下面是把它们推送到 Grafana Cloud 做长期存储与分析的方法：

%3Aquality(90)%2F&w=3840&q=75)

## 用 Home Assistant 数据做 dashboard 与告警

再次贴出我的 Grafana dashboard，它是我用来自 Home Assistant 的数据创建的。我可以看着它快速了解客厅温度、湿度水平、占用状况与 HVAC 风扇状态，以及家庭安防系统的各种统计。（dashboard 的 JSON 在[这里](https://github.com/navbahl/grafana-homeassistant)。）

%3Aquality(90)%2F&w=3840&q=75)

### 告警

[Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 让你能在系统出现问题后片刻就获知。例如，我希望在某个 Ring 家庭安防传感器电量很低（< 20%）时被提醒，这样能在电池耗尽前换掉。创建 Grafana 告警非常简单。只需按以下步骤：

在汉堡 Home 菜单下点击 **Alerts & IRM**。然后点击 **Contact points**。

%3Aquality(90)%2F&w=3840&q=75)

创建一条告警规则：导航到 **Alert rules** 区域，点击蓝色的 **New alert rule** 按钮。

%3Aquality(90)%2F&w=3840&q=75)

给告警添加一些 annotations 与 labels。

%3Aquality(90)%2F&w=3840&q=75)

最后，通过设置通知策略把告警规则与相应的动作绑定起来。

%3Aquality(90)%2F&w=3840&q=75)

现在你就全部就绪了！

## 最大的回报

我发现 Home Assistant 与 Grafana Alerting 的组合真的很有用 —— 尤其是当我即将出发去度一个拖了很久的（拜 Covid 所赐！😏）三周欧洲假期时。

我们前门和地下室入口的传感器都快没电了，而不像我前任经理，我并没有一块专用屏幕监控我的环境。但多亏 Grafana Alerting，我及时收到通知，在出发旅行前换好了电池。这给了我们急需的安心：外出期间家里会是安全的。

希望这份分步指南能帮你开启自己的家庭自动化之旅。

祝你好运！

下图把这套家庭实验室的数据链路完整串起来：

```
  智能设备层               中枢层                     存储与可视化
  ┌──────────┐
  │ Wemo 插座 │──┐
  ├──────────┤  │   ┌──────────────────┐
  │ Meross   │  │   │  Home Assistant  │   /api/prometheus
  │ 开关      │──┼──▶│  (Raspberry Pi)  │──────────────┐
  ├──────────┤  │   │  :8123           │              │
  │ Ecobee   │  │   └──────────────────┘              │
  │ 恒温器    │──┤            ▲                        ▼
  ├──────────┤  │            │ MQTT          ┌──────────────────┐
  │ Ring     │──┘            │               │   Prometheus     │
  │ 安防      │───────────────┘               │   (本地抓取存储)  │
  └──────────┘   ring-mqtt                    └────────┬─────────┘
                                                       │ remote_write
                                                       ▼
  ┌────────────────────────────────────────────────────────────┐
  │  Grafana Cloud Metrics (Mimir)                              │
  └───────────────────────────┬────────────────────────────────┘
                              │ PromQL
                              ▼
  ┌────────────────────────────────────────────────────────────┐
  │  Grafana：dashboard + Alerting（contact point / 通知策略）    │
  └────────────────────────────────────────────────────────────┘
```

注意 Ring 的数据走的是 MQTT 而非 Prometheus 直抓 —— 因为它本身不暴露指标端点，需要 `ring-mqtt` 做一层转换。

> 💡 **译注**：Home Assistant 的 Prometheus 集成会把每个实体的状态暴露成 metric（例如 `sensor.living_room_temperature` → `sensor_living_room_temperature`），因此「实体数量」和「指标数量」在这里是近乎一一对应的 —— 支持 60 个实体就意味着 Prometheus 会多出几十条时间序列。另外，文中 `--network=host` 让容器直接使用宿主机的网络栈，这既省去了端口映射，也正是后面 MQTT 配置必须把 `localhost` 改成 Raspberry Pi 真实 IP 的原因：在 Docker 网络里，`localhost` 指向的是容器自身。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 例如，我希望在某个 Ring 家庭安防传感器电量很低（< 20%）时被提醒，这样能在电池耗尽前换掉
- 我把从这段经历中学到的一切做成了一场 GrafanaCon 2023 分享
- 如果它们运行正常，你就可以打开 Home Assistant 首页：访问 Raspberry Pi 的 IP 地址/URL，后面加上 Home Assistant 的端口号（8123）

**行文脉络**

- 家庭自动化入门
- 为家庭自动化搭建 Home Assistant、MQTT、Prometheus 与 Grafana Cloud
- 用 Home Assistant 数据做 dashboard 与告警
- 最大的回报

*（本段由正文结构与核心要点自动整理。）*
