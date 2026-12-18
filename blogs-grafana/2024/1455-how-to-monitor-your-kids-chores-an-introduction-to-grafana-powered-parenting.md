# 如何监控孩子的家务：Grafana 驱动的育儿入门

> 原文标题：How to monitor your kids’ chores: An introduction to Grafana-powered parenting
> 原文链接：https://grafana.com/blog/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/
> 发布日期：2024-04-02

---


## 核心要点

- 当告警触发时，这条名叫 Roboparent Notifications 的升级链会在 15 分钟内通知整个 Slack 频道三次
- %3Aquality(90)%2F&w=3840&q=75)
- 房间状态（或所要求的房间状态）为 0 表示未收拾，为 1 表示已收拾
- 我确定：如果用实际房间状态减去所要求的房间状态，任何 = 0 的值都表示房间合规
- 如果阈值低于 1，说明他的房间不合规，于是我就生成一条告警

## 导读

我是两个男孩 Benjamin 和 Ethan 的骄傲父亲，他们每天都想收拾房间，但并不总能成功。我也是 Grafana Labs 的一名高级解决方案工程师（Senior Solutions Engineer）—— 这自然让我想到：能不能用 Grafana 来解决这个长期挑战？（全文分 8 个小节展开。）

---

具体来说，我着手在 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 里监控孩子们收拾房间的进度，并在他们没收拾房间时自动通知他们。这个任务的成果，被我和我妻子 Elizabeth（亲切地）称为 *Roboparenting*（机器人育儿）。

本文会完整走一遍我是怎么搭出这套 Roboparenting 方案的，包括：

- 如何创建带动态元素的 Slack 消息，并让它们调用一个用 Python 写的自定义 endpoint。
- 如何把 endpoint 交互产生的事件数据记录进 MySQL 数据库。
- 如何用 Python 为 Prometheus 写一个自定义 exporter，并用 Grafana Agent 把指标与日志发到 Grafana Cloud。
- 如何用 Grafana IRM（含 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) 与 [Grafana Incident](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/?pg=blog&plcmt=body-txt)）生成告警并把告警路由到 Slack。

*注意：以上这些我都是用 Grafana Cloud 的免费套餐完成的。如果你还没有免费的 Grafana Cloud 账号，可以* *[今天注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**。*

我也会聊一点我是怎么说服两个男孩参与这个项目的（幸运的是，考虑到他们对技术天然的兴趣，这并不太难）。开始吧。

## 设置告警以记录房间状态

我需要一个 UI 来发告警、记录孩子们房间的状态。我用 Slack 做公司沟通，另外还有一个个人 workspace，已经在用于其他一些家庭自动化。我觉得它很适合作为通知与设置状态的主 UI，因为一天中大部分时间我都把它开在笔记本上。

我做了一些早期调研，发现用 [Block Kit](https://api.slack.com/block-kit) 构建一条交互式 Slack 消息并不太难。之后我加了一些 [slash command](https://api.slack.com/interactivity/slash-commands)，它们会调用我的 endpoint 来发送事件、获取状态（下面会详细讲）。

我最终做出来的消息长这样：

%3Aquality(90)%2F&w=3840&q=75)

这里我得先停一下，承认一点：当然，要让这样一套 Roboparenting 方案生效，你必须真的*得到孩子的回应*。在我家，Benjamin 和 Ethan 都很喜欢技术。他们总问我做什么工作、Grafana 能干什么。这个项目是展示这些的一个有趣方式，而且说实话，孩子们并不介意每天早上上学前收到这些通知（不过要坦白：我常常得在另一个房间催他们回应）。更重要的是，我和妻子一直有个共识：每个人在家务里都有一份角色要扮演。我们足够幸运，能以每周零花钱以及滑雪、山地骑行、旅行之类的体验来奖励孩子。对我们来说，这套 Roboparenting 方案是跟踪他们表现、简化每日提醒的好办法。

好，现在回到技术细节。

当孩子们点击 Slack 消息里的按钮时，会调用我的 webhook，下面会讲到。

这条消息存储在一个 JSON 对象里，可以从多种原生 SDK 发送。其中有些需要付费 Slack 套餐才能用，但用 curl 命令发一个 JSON 对象是免费的。我的家庭自动化喜欢用免费服务，所以这就是我选择的消息发送方式。

%3Aquality(90)%2F&w=3840&q=75)

我写了一个 bash 脚本，把它加进 Linux 服务器上的 crontab。Benjamin 和 Ethan 各自每天在自己的频道里收到自己的 Slack 消息。你可以在[这个 GitHub 仓库](https://github.com/uvmskier/roboparent_bash)里找到这些 bash 脚本。

## 用于接收 Slack 事件的 webhook

我先用 Python 的 Flask 写了一个 webhook，接收来自 Slack 的事件并把它们写入一个日志文件。最终版本可以在[这个 GitHub 仓库](https://github.com/uvmskier/roboparent_webhook)里查看。

我原以为这就满足需求了，因为我跟踪的事件是一种状态，而不是指标。我最初的计划是通过为日志创建 recorded query，把日志变成指标。

%3Aquality(90)%2F&w=3840&q=75)

我遇到的问题在于：最近一次状态 ——「已收拾」或「未收拾」—— 没有把基于一天中时段所要求的状态考虑进去。例如，我才不在乎半夜到早上他们出门上学之前这段时间房间里有没有收拾。我还想让工作日与周末的早晨有不同的要求时间。我需要一种能力，把这些日志事件与一些条件逻辑结合起来。

最好的方案是自己写一个自定义 exporter，我同样用 Python 写了它。（exporter 的更多细节稍后再说。）我把事件以及一部分配置存在 MySQL 数据库里。

我用于接收 Slack 事件的主 Python 函数是 `roboparentEvent`。

这个函数会写入 MySQL 里一张叫 **roboparentevent** 的表。

%3Aquality(90)%2F&w=3840&q=75)

这张表每天会被 crontab 执行的一个 bash 脚本清空并填入 `NewDay` 事件，该脚本调用的方法是 `resetEventTableAndSnooze`。

我还注意到有机器人在扫我的 endpoint，所以我决定防止未授权使用。我装了 [Python Slack SDK](https://slack.dev/python-slack-sdk/) 库，并给我每个 endpoint 都加上下面这段请求头处理。


```
##slack_signing_secret is loaded from a secrets file

#########authorize the request############
    timestamp = request.headers['X-Slack-Request-Timestamp']
    slack_payload = request.form

    signatureVerifier = signature.SignatureVerifier(slack_signing_secret,signature.Clock())

    calculated_signature = signatureVerifier.generate_signature(timestamp=timestamp,body=slack_payload)

    isValid = signatureVerifier.is_valid(slack_payload,timestamp,calculated_signature)

    if (isValid == False):
        return 'Unauthorized', 400
    #########end authorize the request########
```

上面这段代码用的是 Slack 提供的标准做法：用我这个应用专属的 signing secret 对消息体做哈希，以验证请求是否被授权。这个手法还会用到当前时间，以防重放攻击。

*注意：我的 exporter 与 webhook 在 Debian Linux 上以 systemd 运行。创建自定义服务的说明在* *[这里](https://www.tecmint.com/create-systemd-service-linux/)**。*

## 查询房间状态

我写了一个叫 `getRoomStatus` 的方法，它查询 **roboparentevent** 表，按创建时间升序根据 `eventname` 评估事件。一些基本逻辑会根据最后一个事件（`NewDay`、`SuccessfulCleanup`、`FailedCleanup` 或 `Snoozed`）判断房间是否已收拾。

我在 exporter 里用了 `getRoomStatus` 方法（稍后解释），也在 slash command 里用了它（同样稍后解释）。

## 免打扰（snooze）功能

我很快就意识到，当我们去度假，或者某个孩子在外过夜时，需要把通知 snooze 掉。我建了一张叫 **snooze** 的表，带一个字段记录孩子与 snooze 日期。我写了一个叫 `setSnooze` 的方法，它会删除已有的 snooze 记录、往 **snooze** 表里插一条新的 snooze 记录，并往 **roboparentevent** 表里插一个事件。

## Slack 里的 slash command

如前所述，我希望能在 Slack 里通过 slash command 设置状态、查看状态。这相当直接。你只要在 API 工具里定义一个 slash command，并给它配置 URL、参数与用法提示即可。

%3Aquality(90)%2F&w=3840&q=75)

Slack SDK 提供了把 webhook 响应作为消息返回给频道的能力。

## 自定义指标 exporter

我用 prometheus\_client Python 库写了一个自定义 exporter，参考的是[这些说明](https://prometheus.github.io/client_python/collector/custom/)。

我的指标如下：

- `ROBOPARENT_NUMBER_OF_KIDS`：这个主要是好玩，是我上手时写的第一个指标。
- `ROBOPARENT_REQUIRED_ROOM_STATUS`：每个孩子所要求的房间状态，取决于星期几以及他们出门上学的时间。我用了一个叫 `kid` 的 label 来区分 Benjamin 与 Ethan。
- `ROBOPARENT_ROOM_STATUS`：每个孩子房间的实际状态。同样，我用 `kid` 这个 label 来区分两人。

我创建了一条 recorded query 把 `ROBOPARENT_REQUIRED_ROOM_STATUS` 与 `ROBOPARENT_ROOM_STATUS` 结合起来。这样我就能提取想要的数据了。

%3Aquality(90)%2F&w=3840&q=75)

房间状态（或所要求的房间状态）为 0 表示未收拾，为 1 表示已收拾。我确定：如果用实际房间状态减去所要求的房间状态，任何 >= 0 的值都表示房间合规。

举几个例子：

|  |  |  |
| --- | --- | --- |
| 实际房间状态 (A) | 所要求的房间状态 (B) | 合规状态 (A-B) |
| 1 | 1 | 0 |
| 0 | 0 | 0 |
| 0 | 1 | -1 |

这是我在客户需要把指标在 Grafana 里组合并做计算时使用的一项**有效技术**。当数据来自两个不同数据源时它尤其有用。不过，我的数据来自同一个源，而且我可以自由地自定义生成的指标。结果就是，我发现这个设计有以下取舍，而我不愿接受它们：

- 相比直接在 Python 方法或函数里实现，把它存在 Grafana Cloud 里有点复杂。既然我有能力自定义我的应用，我决定把这段逻辑挪到 exporter 里。
- Grafana Cloud 当前版本不允许在 recorded query 创建之后编辑它。你必须删掉再重建。你也无法查看正在生成这些指标的查询。
- recorded query 还会导致每个孩子一个独立的指标名 —— 例如 `ROBOPARENT_ROOM_COMPLIANCE_[kid]` —— 而不是一个指标名配 label，例如 `ROBOPARENT_ROOM_COMPLIANCE{kid=[kid]}`。既然我可以通过自定义代码做出更可扩展的方案，我决定这对我的应用来说是更好的设计。

我最终的设计加了一个叫 `ROBOPARENT_ROOM_COMPLIANCE` 的指标，为每个孩子使用 label。

exporter 的完整代码在这里：


```
import time
from prometheus_client import start_http_server
from prometheus_client.core import GaugeMetricFamily, REGISTRY
from prometheus_client.registry import Collector

import pythonmysql

class CustomCollector(Collector):
    def collect(self):
        self.myDBObject = pythonmysql.PythonMySQL()
        kids = self.myDBObject.getNumKids()
        ROBOPARENT_NUMBER_OF_KIDS_GAUGE = GaugeMetricFamily("ROBOPARENT_NUMBER_OF_KIDS", 'Roboparent Number of Kids', value=kids)
        yield ROBOPARENT_NUMBER_OF_KIDS_GAUGE

        ROBOPARENT_REQUIRED_ROOM_STATUS = GaugeMetricFamily("ROBOPARENT_REQUIRED_ROOM_STATUS", 'Roboparent required room status', labels=['kid'])

        ROBOPARENT_ROOM_STATUS_GAUGE = GaugeMetricFamily("ROBOPARENT_ROOM_STATUS", 'Roboparent room status for each kid',labels=['kid'])
        ROBOPARENT_ROOM_COMPLIANCE_GAUGE = GaugeMetricFamily("ROBOPARENT_ROOM_COMPLIANCE", 'Roboparent room compliance for each kid',labels=['kid'])
        #get all kid records so we know what room statuses to query and what metrics to publish
        kidRecords = self.myDBObject.getAllKidRecords()
        for (name) in kidRecords:
            #set room status and required room status in the guage
            roomStatus = self.myDBObject.getRoomStatus(name[0])
            ROBOPARENT_ROOM_STATUS_GAUGE.add_metric([name[0]],roomStatus)
            requiredRoomStatus = self.myDBObject.getCurrentRequiredRoomStatus(name[0])
            ROBOPARENT_REQUIRED_ROOM_STATUS.add_metric([name[0]],requiredRoomStatus)

            #if the room status is greater than or equal to the required room status, set compliance to 1, if not, set it to 0
            if(roomStatus >= requiredRoomStatus):
                ROBOPARENT_ROOM_COMPLIANCE_GAUGE.add_metric([name[0]],1)
            else:
                ROBOPARENT_ROOM_COMPLIANCE_GAUGE.add_metric([name[0]],0)
        yield ROBOPARENT_ROOM_STATUS_GAUGE
        yield ROBOPARENT_ROOM_COMPLIANCE_GAUGE
        yield ROBOPARENT_REQUIRED_ROOM_STATUS

if __name__ == '__main__':
    start_http_server(5002)
    REGISTRY.register(CustomCollector())
    while True:
        time.sleep(30)
```

## 在 Grafana Cloud 里可视化数据

我的仪表盘相当简单，因为我的数据来自单一数据源，不用对指标做任何计算。

%3Aquality(90)%2F&w=3840&q=75)

所有 stat panel 都用了 value mapping，根据指标值显示不同颜色的文字。

%3Aquality(90)%2F&w=3840&q=75)

我用一张 state diagram 来可视化房间状态、所要求的房间状态与房间合规状态。

## 生成告警通知

我给每个孩子各配了一条告警规则。这条告警规则对 `ROBOPARENT_ROOM_COMPLIANCE` 指标跑一个基本查询，用 `Benjamin` 作为 label，这样只返回 Benjamin 的合规指标。如果阈值低于 1，说明他的房间不合规，于是我就生成一条告警。下面是 Benjamin 的告警规则示例：

%3Aquality(90)%2F&w=3840&q=75)

我加了一段基本的 annotation，它会包含在告警摘要里。

%3Aquality(90)%2F&w=3840&q=75)

默认通知策略会把我 Grafana Cloud 实例上的所有告警都路由到 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)

我还给每个孩子建了单独的路由，这样他们的告警会进不同的 Slack 频道。下面的截图展示了我是如何查看告警 payload、判断是哪个孩子产生的告警、再路由到相应频道的。

%3Aquality(90)%2F&w=3840&q=75)

当告警触发时，这条名叫 **Roboparent Notifications** 的升级链会在 15 分钟内通知整个 Slack 频道三次。

%3Aquality(90)%2F&w=3840&q=75)

我们正处于采用的早期阶段，所以你能看到 Benjamin 和 Ethan 三次告警全都错过，我不得不手工设置状态。

%3Aquality(90)%2F&w=3840&q=75)

展望未来，等我们收集到更多数据之后，我想用 [Grafana SLO](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/introduction/?pg=blog&plcmt=body-txt) 做一张 SLO 仪表盘。再说一次，我们还在采用的早期阶段，仍在摸索最合适的告警方式与时机，以确保每个人每天早上都会响应。谁知道呢 —— 等我们达成一份双方都能接受的服务等级协议，我甚至可能引入绩效惩罚或奖金 😉。

下图把整套 Roboparenting 方案的数据流串起来看：

```
  ┌─────────────┐   ① 每天早上 cron 发消息
  │ bash 脚本    │ ───────────────────────▶ Slack（Block Kit 按钮）
  │ + crontab   │                                    │
  └─────────────┘                                    │ ② 孩子点按钮
                                                     ▼
                                          ┌──────────────────────┐
                                          │ Flask webhook        │
                                          │ 校验 Slack 签名       │
                                          │ roboparentEvent()    │
                                          └──────────┬───────────┘
                                                     │ ③ 写事件
                                                     ▼
                                          ┌──────────────────────┐
                                          │ MySQL                │
                                          │  roboparentevent 表   │
                                          │  snooze 表            │
                                          └──────────┬───────────┘
                                                     │ ④ 每次抓取时读
                                                     ▼
                                          ┌──────────────────────┐
                                          │ 自定义 exporter       │
                                          │ :5002 /metrics       │
                                          │ → ROOM_STATUS        │
                                          │ → REQUIRED_ROOM_     │
                                          │   STATUS             │
                                          │ → ROOM_COMPLIANCE    │
                                          └──────────┬───────────┘
                                                     │ ⑤ Grafana Agent
                                                     ▼
                                          ┌──────────────────────┐
                                          │ Grafana Cloud        │
                                          │  告警规则（阈值 < 1）  │
                                          │  通知策略 → OnCall    │
                                          │  升级链 15 分钟 ×3    │
                                          └──────────┬───────────┘
                                                     │ ⑥ 再次回到 Slack
                                                     ▼
                                          Slack 频道（按 kid 分路由）
```

注意这里有个闭环：**入口是 Slack，出口也是 Slack**。孩子在 Slack 里点按钮产生状态，告警最终又回到 Slack 去催他们 —— 这正是这套方案在家里能真的被用起来的原因。

> 💡 **译注**：几个技术要点。第一，`ROBOPARENT_ROOM_COMPLIANCE = ROOM_STATUS - REQUIRED_ROOM_STATUS >= 0` 这种「用减法把状态比较变成可告警的数值」的做法很常用，本质是把布尔判定编码成 0/1 gauge，因为没有原生布尔类型的指标。第二，原文提到的 **recorded query**（录制查询）是 Grafana Cloud 预计算指标的机制，它把一条 PromQL 的结果物化成新的指标，适合跨数据源计算，但代价就是原文列出的三点：不可编辑、不可查看源查询、以及无法用 `by (kid)` 保持单指标名。第三，`prometheus_client` 的 **CustomCollector** 每次 `collect()` 被调用时都会重新查库，所以 `while True: time.sleep(30)` 只是保活，真正的数据刷新发生在 Prometheus/Grafana Agent 来抓取的那一刻 —— 这一点常被误解为「每 30 秒更新一次指标」。第四，`GaugeMetricFamily` 的第二个参数是 `documentation` 字段，在 `/metrics` 输出里会变成 `# HELP` 行，写不写都不影响抓取。第五，这套方案里 Slack 只是「人机界面」，真正的数据权威在 MySQL —— 想让这套东西在真实生产里可靠，需要保证 webhook 的幂等与事件顺序。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 当告警触发时，这条名叫 Roboparent Notifications 的升级链会在 15 分钟内通知整个 Slack 频道三次
- %3Aquality(90)%2F&w=3840&q=75)
- 房间状态（或所要求的房间状态）为 0 表示未收拾，为 1 表示已收拾

**行文脉络**

- 设置告警以记录房间状态
- 用于接收 Slack 事件的 webhook
- 查询房间状态
- 免打扰（snooze）功能
- Slack 里的 slash command
- 自定义指标 exporter
- 在 Grafana Cloud 里可视化数据
- 生成告警通知

*（本段由正文结构与核心要点自动整理。）*
