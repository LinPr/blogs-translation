# 如何在厨房里搭一块「进阶版」个人家庭 dashboard

> 原文标题：How to Set Up This Next-Level Personal Home Dashboard in Your Kitchen
> 原文链接：https://grafana.com/blog/how-to-set-up-this-next-level-personal-home-dashboard-in-your-kitchen/
> 发布日期：2019-10-30

---

## 核心要点

- 厨房大屏 dashboard 的目的不是「好看」，而是在做早饭、准备上班的几分钟里，把当天决策需要的信息一次呈现。
- 一块屏背后是四类完全不同的数据来源：Telegraf+InfluxDB 的本地主机指标、iframe 嵌入的外部页面、Varken 聚合的 Plex 媒体统计、Python 爬虫抓的七类账单。
- Grafana 6.4 默认禁止 iframe，需要关闭 HTML sanitization，并用自定义 CSS 的 `zoom` / `transform` 把外部页面缩放进面板。
- 摄像头链路最折腾：Annke DVR 只输出 RTSP，需经 ContaCam 转成 HTTP，把帧率压到 1 FPS 后带宽从约 10 MB/s 降到约 1 MB/s。
- 作者估算同样的信息人工巡一遍约 10.6 分钟，按每天看 10 次算，相当于每周省下约 17.6 小时的机械操作。

## 导读

这是一篇「用 Grafana 解决私人生活问题」的实战记录：作者把厨房里的一块大屏做成家庭运行状态的总控台，把主机指标、天气日历、Plex 媒体库、路由器上下行、监控摄像头和七张账单全部收进同一块 dashboard。文章逐类拆解每块面板的数据从哪里来、中间经过哪些组件、踩过哪些坑（DD-WRT 固件、RTSP 转 HTTP、iframe 的 CSS 缩放），最后用一组时间估算论证「值不值得」。读完你能拿到一份可照抄的家庭 dashboard 拓扑，以及几种把「非标准数据源」塞进 Grafana 的土办法——这些办法在企业里同样适用。

---

*我们是在一个 Grafana Experts Facebook 群里看到 Cameron 这块令人印象深刻的 dashboard 的，于是请他为我们拆解一下。*

---

当朋友和访客看到我厨房里这块个人家庭 dashboard 时，他们通常的评价是「真不错」「挺唬人的」。多数人也就到此为止了——它「很酷」……这话或许没错，*但那不是它的目的。*

你在这块 dashboard 上看到的是与我家日常运转相关的关键信息。我能在别处拿到这些信息吗？当然可以，完全能。但如果没有 Grafana，我就没法在一边做早饭、一边准备上班、一边跟家人道别的时候，抬眼一下就把这些信息一次性拿到。

这块 dashboard 的目的是让我*此刻*就掌握可用的最佳信息，从而在这一天里做出更好、更有依据的决定。另外还有一份安心感：有时候*一个决定并不需要现在就做*，而 Grafana 给我的一眼视觉确认，能让我带着少一点担心去过日子。

## 这篇拆解包含什么：

- 这些信息从哪来，怎么提取
- 这些信息为什么对我重要
- 在没有 Grafana 的情况下，我本来要怎么拿到这些信息
- 在没有 Grafana 的情况下，我本来要花多少时间去拿
- 我用什么设备和流程来提取这些信息

## 免责声明

讲我自己有经验、或者自己摸索出来的流程很容易，但有一点对我很重要，必须说明：和任何复杂的软件套件或定制化部署一样，我绝不假装自己对 Grafana 相关的一切都有全面的了解，我一直在持续学习 Grafana 及相关主题，以提升自己的理解。

我今天要讲的这块 dashboard，是大约两年时间里逐步演进出来的形态。随着我认知的进步，它很可能还会继续演进，所以它现在这个样子，以后可能再也见不到了。

## 关于平台跨兼容性

除了实时摄像头画面之外，你在这块 dashboard 上看到的一切以及所有相关组件，都能同时在 Windows 和类 Unix 系统上工作。

摄像头画面这一块，我用的是一个只在 Windows 上运行的软件套件（后面会详细讲）；不过我*非常*确信，其他平台上一定存在类似且同样容易获取的替代品。

## 我的背景

除了用 Apache 做过不少 PHP 部署和 Web 应用（得益于 Apache 的易获取与易用），我是一名 Microsoft Windows 系统管理员。因此，我所有跟 Grafana 相关的部署都跑在 Windows 机器上。

我的专长是平面设计、前端设计、Wordpress 和 Joomla 这类 Web 框架，也接受过网络安全和 Windows Server 管理的正规培训。我还专长于业务自动化，这正是 Grafana 在我家里和工作中的日常流程里变得如此关键的原因。

我亲自监督过两个大型自研 Web 应用的开发和落地（两个都是 [ASP.Net](http://ASP.Net)），目前正在监督第三个——更大、更复杂的 Web 应用。

就 Grafana 而言，我把自己学到的、做出来的一切都分享出来。一部分原因是我为自己做到的事情感到自豪，另一部分原因是看到别人走上类似的路、做出此前没人做过的东西，会让我很高兴。

你可以[在这里](http://darkhat.me/resume/)看到我（略显过时的）简历。

你也可以[在这里](http://darkhat.me/artistic_resume/)看到同一份简历的哈利·波特风格版本。

## 这块 Dashboard

本篇拆解将以下面这块 dashboard 作为参照：

## 这些信息从哪来

下面具体讲我的信息源。请注意，上文 dashboard 图上标注的面板编号，是精确定位我在说哪块面板所必需的。

### Telegraf

*面板 4、6、8*

Telegraf 由 Influx Data 免费提供，很可能是你开始做 Grafana dashboard 之后接触到的第一个指标采集器。

它的设计目标是采集运行它的那台机器上的系统指标，比如 CPU 使用率、内存、硬盘空间以及各种 I/O 状态，并把这些指标上报给 InfluxDB，再由 Grafana 展示出来。

工作流：

*Telegraf ⇨ InfluxDB ⇨ Grafana*

下图是这条最小链路：

{{< figure src="/images/posts/grafana/286-how-to-set-up-this-next-level-personal-home-dashboard-in-your-kitchen/01-flow.svg" caption="Telegraf 负责采集主机指标并写入 InfluxDB，Grafana 只做查询与展示——这是整套家庭 dashboard 里最标准、也最容易复现的一段。" >}}

你可以[在这里](https://g-ee.alexsguardian.net/books/telegraf)看到一些相当全面的 Telegraf 安装与使用教程。

### HTML Iframe

*面板 1、2、5、10、18*

工作流：

*Iframe 来源 ⇨ Grafana*

这些面板用来嵌入来自外部来源的内容，不涉及任何 InfluxDB 查询。

出于安全隐患（iframe 内容可被用来做坏事），Grafana 6.4 默认不允许 iframe 被渲染出来。要让 HTML iframe 生效，你必须关掉 Grafana 设置文件里的 HTML sanitization。

为了让这些 iframe 在我的 dashboard 上正确显示，我写了一点自定义 CSS，通过 Zoom 和 Transform 这两个 CSS 类来缩小或放大 iframe 内容。下面是我用在天气面板上、让它能正确塞进 dashboard 的 CSS 示例（面板 #10）：

```
#embedweather {
    position: relative;
    left: 30px;
    top: 100px;
    zoom: 0.71;
    -moz-transform: scale(0.60);
    -moz-transform-origin: 0 0;
    -o-transform: scale(0.17);
    -o-transform-origin: 0 0;
    -webkit-transform: scale(0.65);
    -webkit-transform-origin: 0 0;
    width: 200px;
```

在上面的 CSS 示例里，我给天气 iframe 建了一个 ID，然后在该 ID 上挂 CSS 类，把这些类配置成调低或调高 iframe 的缩放与变换比例。

iframe 教程见[这里](https://g-ee.alexsguardian.net/books/grafana/page/externally-embedded-panels-%28clock-weather-radar-calendar-moon%29)。

> 💡 **译注**：这里的 `zoom` 与 `transform: scale()` 并不是「Grafana 的 iframe 功能」，而是浏览器渲染层面的补丁。iframe 里的页面有自己的视口宽度，你把 iframe 面板拉小，页面不会自适应，只会出现滚动条或大片留白；只有把内部内容整体缩放，才能塞进固定尺寸的面板。代价是模糊与点击坐标偏移，这也是为什么这种做法只适合「看一眼」的展示型面板。

### 用 Varken 采集 Plex 指标

*面板 3、7、13、14*

这些面板是给用 [Plex](https://www.plex.tv/) 的人准备的。Plex 允许你把 DVD 和蓝光电影 rip 到电脑上做数字化存储，然后通过一个很像 Netflix 的 Web 界面共享给家里成员。

工作流：

*Plex ⇨ Tautulli ⇨ Varken ⇨ InfluxDB ⇨ Grafana*

因为需要 Plex、Tautulli、Varken、Grafana 和 InfluxDB 这一整套，这无疑是本 dashboard 上最复杂的一组面板。东西很多，但一切打通、开始正常工作时，感觉非常棒。

各类安装教程见下：

[安装 Plex](https://support.plex.tv/articles/200264746-quick-start-step-by-step-guides/)（这套相当简单。）

[安装 Tautulli](https://github.com/Tautulli/Tautulli-Wiki/wiki/Installation)（稍微复杂一点。）

[安装 Varken](https://github.com/Boerderij/Varken/wiki/Installation)（目前还没有 Windows 教程——我正在写。：））

Varken 自带一块很好看的默认 dashboard，但我不需要上面所有面板，而且我想把 Varken 集成进我的自定义 dashboard。要做到这一点，你必须把 Varken dashboard 里的查询复制到你的自定义 dashboard，或者照着[这个教程](https://g-ee.alexsguardian.net/books/grafana/page/plex-data-panels-%28movie-count-bandwidth-recently-added-etc%29)手动配置。

### 路由器 Up/Down 指标

*面板 8.1、9*

工作流：

*路由器（DD-WRT）⇨ Prometheus ⇨ InfluxDB ⇨ Grafana*

这些面板通过 SNMP（Simple Network Management Protocol）输出，给我的路由器的 Up/Down 速率和 uptime 画图。这一项很难搞通，因为我研究到一半才发现：要让我这台路由器输出 SNMP 指标，必须刷第三方固件，而不是用路由器原生固件。

这挺让人沮丧的，因为据我所知——而且由于我经常和电信设备打交道，这一点一再被印证——*所有路由器和交换机都应该默认提供 SNMP 输出。*

事实证明，很多家用路由器并不是这样。在能从路由器取到 SNMP 指标之前，我得先想办法把原生固件换成能提供我需要的 SNMP 输出的替代固件。

为了做到这一点，我用了 DD-WRT 固件——它看起来是第三方固件里最流行、最成熟的一个牌子。

注意：租用的路由器（也就是你没买、从 ISP 租来的那种）不太可能有可用的 DD-WRT 发行版。

安装 DD-WRT 之前，你必须先查自己的路由器是否兼容，可以在[这里](https://dd-wrt.com/support/router-database/)查。（务必不要刷错固件，那可能把路由器变砖。）

刷好并配置完新固件、并用 [SolarWinds 的 MIB Walker](https://www.solarwinds.com/engineers-toolset/use-cases/mib-walk) 确认路由器已经在输出 SNMP 指标之后，我就准备好搭一个数据采集器把指标写进 InfluxDB 了。最后我选了 Prometheus 加 Prometheus SNMP Connector。

我目前还没有 Windows 上的 [Prometheus](/oss/prometheus/?pg=how-to-set-up-this-next-level-personal-home-dashboard-in-your-kitchen&plcmt=in-text) 或 Prometheus SNMP Connector 安装教程，不过 Alexander H. 写了一份 Docker 上的 Prometheus 安装教程，见[这里](https://g-ee.alexsguardian.net/books/prometheus/page/prometheus-in-docker)。

### 实时 HTTP 摄像头流

*面板 18*

用一台 Annke 8 口 DVR，我把输出的 RTSP 流转成了可以嵌进网页的 HTTP 流。

工作流：

*Annke DVR ⇨ ContaCam ⇨ Iframe ⇨ Grafana*

请注意，并不是所有 DVR 都有 RTSP 流。我用的是一台便宜的 Annke 8 口 DVR（从 [Amazon.com](http://Amazon.com) 买的），它默认就有 RTSP 流输出。我试过从别的 DVR 抓 RTSP 流，结果发现它们并不输出 RTSP 流。

把 RTSP 流直接嵌进浏览器并非不可能，但因为吞吐太高，做起来很困难，所以我决定先找办法把 RTSP 转成 HTTP。为此我用了 ContaCam，它装在我内网的 Windows 服务器上，完全免费。（虽然他们会请求捐赠，我确实给了几美元，因为 ContaCam 确实很好用。）

ContaCam 下载见[这里](https://www.contaware.com/contacam.html)。

把 DVR 的 RTSP 流拉进 ContaCam 之后，我就能打开 ContaCam 内置的 Web 服务器，把已经转好的 HTTP 视频流对外提供。注意，启用 ContaCam 的 Web 服务器仍然需要一个像 Apache 那样的 PHP 编译器——我的情况是用 Xampp 托管 PHP 文件，而 ContaCam 的 Web 文件必须放在 Apache 的 `htdocs` 目录里。做完这些，我就把每一路 HTTP 视频流分别嵌进 Grafana 里的 iframe。

视频质量基本不变，但帧率由 ContaCam 控制。为了保住内网带宽，我把帧率降到 1 FPS，这让 ContaCam 的吞吐从每秒 10 兆字节降到大约每秒 1 兆字节。

我的完整 ContaCam RTSP 转 HTTP 教程见[这里](https://g-ee.alexsguardian.net/books/grafana/page/embedding-dvr-video-streams-into-grafana)。

注意：ContaCam 不兼容 Unix/Linux。我随手 Google 了一下就找到几个类 Unix 的替代品，我相信其中至少有一个能做同样的事。

### Plex 电影海报展示

*面板 15*

Plex Movie Poster Display 是 "MattShack" 开发的第三方脚本，可以在 [GitHub 上下载](https://github.com/MattsShack/Plex-Movie-Poster-Display)。

工作流：

*Plex ⇨ PMPD ⇨ Iframe ⇨ Grafana*

Matt 这个巧妙的小脚本，原本是为大屏电视输出带完整电影海报的「最近添加」和「正在播放」信息。它有一个基于 Web 的管理后台和前端，我把它塞进 Grafana 的 iframe 里。

要让这个脚本工作，你的服务器上必须有某个版本的 Apache 在跑。我用的是 Xampp（我本来用完整的 Apache，后来发现根本不需要那么大的马力）。

### 待付账单与账单金额

*面板 12、16、17*

这些面板展示从需要登录的网页里提取的数据。在我的场景里，它们显示我每月的七张主要账单。

工作流：

*网站 ⇨ 爬虫 ⇨ InfluxDB ⇨ Grafana*

AT&T 网络的爬虫可以[在这里下载](https://github.com/alexandzors/g-ee/tree/master/Scripts/WebScrapers)。

我用 Python 写了几个 Web 爬虫，分别访问各个网页、登录、导航到「Total Due」页面，提取应还金额和到期日。就我的电力公司而言，我不仅提取到了应还金额和到期日，还提取到了一些其他有用的信息，比如去年同期用了多少千瓦时、本计费周期到目前为止用了多少 KWh、以及我的日均电费。（是的，我知道这很高，因此也很贵！）

这些爬虫在一天中指定的时间触发，自动把提取到的数据插入 InfluxDB，随后 Grafana 刷新并显示新的指标。

这些脚本大概有保质期。它们所爬的网页很可能在某个时点改版，导致脚本抓不到数据——那时我就得更新脚本，去适配网站的新配置。

其余脚本我会尽快上传到 GitHub。

下图是四类数据源汇到同一块屏的形态：

{{< figure src="/images/posts/grafana/286-how-to-set-up-this-next-level-personal-home-dashboard-in-your-kitchen/02-fanout.svg" caption="四类来源的接入方式差别很大：Telegraf 走标准写入，iframe 干脆没有查询，Varken 是多跳转换，账单靠定时爬虫——Grafana 只统一了消费端，没有也没打算统一生产端。" >}}

## 其他考虑

### 在 Windows 上随系统启动应用

上面这些流程、脚本和应用必须在 Windows 启动时自动起来。我可不想每次断电之后还要走到服务器跟前，把需要的程序一个个点开。

另外，你可以通过 BIOS 把服务器（Windows 或 Unix/Linux）配置成断电恢复后自动上电。

要在 Windows 启动时启动某个程序，点 开始 ⇨ 运行 ⇨ 输入 `Shell:startup` 回车——这时会打开一个文件夹。在这个文件夹里创建指向你希望随开机启动的程序的快捷方式即可。

做完这些，点 开始 ⇨ 运行 ⇨ 输入 `netplwiz` 回车，然后取消勾选「要使用本计算机，用户必须输入用户名和密码」这一项。

请注意，这并不太安全。把应用改成后台进程要好得多，只是稍微复杂一点。

### 把应用变成 Windows 后台进程

把应用改成后台进程能解决上面的问题，还能创造这样一个环境：你不需要登录 Windows 服务器，应用就能开始运行。

用[这个教程](https://www.howtogeek.com/50786/using-srvstart-to-run-any-application-as-a-windows-service/)把你的应用和脚本改成 Windows 后台服务。

## 这些信息为什么对我重要？

这块 dashboard 上的大部分信息都以某种方式与我、我的家庭或我的家人相关。但这些信息在手机或台式机上也能拿到，为什么要花这么大力气把它们整合成一眼可读的形态？

我有几个理由：

**这些信息全在一个地方。** 我不必登录好几个不同网页去消费这些信息，我只需要扭头。事实上，如果你数一数我在这里展示了多少个信息源，*我字面上得登录八个不同的网页和四台不同的电脑*——这还没算上「有时候我就是不想现在去取相关信息」这件事。我希望信息主动来找我。

**安全。** 看到监控摄像头画面带来的那份安心感，我们非常喜欢。事实上，等我们完成买房这个长期计划之后，我打算在我们在家的每一个主要房间都装一块 Grafana dashboard——而且我不必为了看监控画面而到处拉 BNC 线缆。

**我信息更充分了。** 在这块 dashboard 之前，我从来不是带着这些信息出门迎接新一天的。有时候我出门前会在手机上查一下天气，但很少，因此我并没有为这一天做好准备。另一些时候，我会被提醒该去交房租了、婚礼快到了、或者我的媒体服务器硬盘快满了——这些都是重要的事。对那些记性极好的人，我说声佩服！但我的记性不如从前了。

## 这块 dashboard 到底省了多少时间？

这里我只能做估算。先估我每天实际「看」这块屏的时间——假设 10 分钟，以及每天看多少次——假设 10 次。那就是每次 1 分钟，每周 70 分钟。

第二，估一下如果我从互联网上人工收集同样的信息要花多久。

这里有来自八个不同网页的信息，而且全都在登录表单之后。假设我登录一个网页要 20 秒，导航到我要的信息再花 5 秒，读这些信息再花 10 秒。那就是每页 35 秒，乘以 8 个网页 = 4.6 分钟跑完八个网页，而且还得假设我没被分心。

再加上登录我家里四台 PC 去看 CPU 使用率、内存使用率和磁盘空间，我算每台大约 1.5 分钟，合计 6 分钟。

总计，我现在人工过一遍这些信息要花 10.6 分钟——*一次*。乘以十（我估计每天实际看这块 dashboard 的次数），就是每天 1.76 小时、每周 17.6 小时。

显然我*实际上*绝不会真的花这么多时间去人工看这些指标。我大概干脆就不看了，但我不想那样。我想要这些信息现在就到手，而我不希望为此耗掉一辈子。

## 工作上的用法

除了上面描述的这块家庭 dashboard，我还把 Grafana 深度整合进了我的职业工作。我有一份朝九晚五的工作，长期人手不足、活多到做不完，如果没有 Grafana 带来的自动化和数据可视化，*我绝对没有办法高效完成我的工作。* 那基本是不可能的，除非我每周工作 100 小时以上。让我解释一下为什么。

我管理着我所在州几百处数字标牌安装点。这些屏幕大多数在本地，在城里或相对近的地方——基本都在开车可达范围内。很多在隔壁县，开车也许 30 分钟……还有些在三百英里之外。

过去两年，借助 Grafana、一套专有 VPN、一些巧妙的自动化以及四台大屏液晶电视，我能实时看到所有数字标牌安装点的状态。就是*此时此刻*那种实时。我能看出哪块屏幕挂了、哪块屏幕显示了错误的内容、远程电脑是否开机并正常工作、电视是开是关、或者它坏掉了需要派人去修。而这一切我都能坐在办公桌前完成，不必每天开车跑遍每个点位。

## 结语

提取、操作并可视化数据是一件很有意思的事。说「知识就是力量」的那个人说得对。而我现在开始琢磨：还有*哪些*指标可以用 Grafana 可视化出来，能立刻让我家受益？

## 总结

- 这套方案的本质是「消费端统一、生产端各显神通」：Grafana 只负责最后一步呈现，前面用什么采集、存储、转换都不限制——这也是它能覆盖家庭场景的原因。
- 最容易复现的是 Telegraf + InfluxDB 那一段；最难的是摄像头（RTSP→HTTP 需要额外的 Windows 软件）和账单（爬虫随页面改版必然失效）。
- 两个安全/稳定性坑要记住：关掉 HTML sanitization 才能用 iframe，这等于放开了 XSS 面；`netplwiz` 取消密码要求能让程序开机自启，但也等于取消了登录保护，更稳妥的做法是把程序注册成 Windows 服务。
- 时间估算（10.6 分钟/次 → 每周 17.6 小时）是作者自己的口径，属于说服性算法而非严谨测算：它假设人工路径要真正跑完 8 个网页 + 4 台 PC，而现实中多数人会选择不查。
- 这种做法在运维场景同样成立：把「分散在多个系统、多次登录才能看到的关键状态」收敛到一屏，价值不在炫技，而在减少「今天要不要去看一眼」的决策成本。
