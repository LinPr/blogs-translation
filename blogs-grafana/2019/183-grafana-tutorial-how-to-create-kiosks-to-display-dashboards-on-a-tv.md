# Grafana 教程：如何做一个把仪表盘投到电视上的 kiosk

> 原文标题：Grafana Tutorial: How to Create Kiosks to Display Dashboards on a TV
> 原文链接：https://grafana.com/blog/grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv/
> 发布日期：2019-05-03

---

## 核心要点

- Grafana 本身就能把 dashboard 和 playlist 铺满一块大屏，但官方文档对「怎么把它变成一台永不关掉的电视」几乎没写，这篇教程就是补这个空。
- `grafana-kiosk` 是一个单文件二进制，负责两件事：先按指定方式登录拿到会话，再把浏览器拉起来指向目标 URL。
- 它支持三种登录方式：`local`（本地账号）、`anon`（服务端开了匿名模式，`play.grafana.org` 就是这么用的）、`gcom`（Hosted Grafana 账号）。
- `--kiosk-mode` 有 `full`（全屏，连 Grafana 自带导航一起隐掉）和 `tv`（隐藏顶部导航但保留时序控件）两档，配 playlist URL 可以直接开播。
- 硬件上首选 Raspberry Pi：装好系统、`apt-get install unclutter` 隐藏鼠标指针，从 `bin/` 里挑对应架构的二进制拷到 `/usr/bin` 即可，同一套命令在标准 Linux 和 macOS 上也能跑。
- 已知缺口是 OAuth2 登录尚未支持。

## 导读

这篇教程回答一个非常具体的问题：手上有一台闲置的树莓派或一块电视，怎么让 Grafana 的仪表盘自己挂上去、不用人每天去点登录。作者的路径是写一个小工具 `grafana-kiosk`，把「登录」和「开浏览器」这两步自动化。读完你会知道这个工具能做什么、在树莓派上要装的唯一一个额外依赖是什么、三条命令分别对应哪种 Grafana 部署形态，以及 kiosk 与 kiosk-tv 两种模式的实际差别。

---

## Grafana Kiosk [grafana-kiosk](https://github.com/grafana/grafana-kiosk)

Grafana 有个很好用的能力：把 dashboard 和 playlist 投到一块大电视上。

但讲清楚怎么做的文档很稀薄，这既促成了这篇教程，也促成了把整个流程自动化。

- 登录
  - 到一台 Grafana 服务器（本地账号）
  - 到一台启用了匿名模式（anonymous-mode）的 Grafana 服务器（<https://play.grafana.org> 用的就是这种方式）
  - 到一台 Hosted Grafana 实例（可以在 [https://grafana.com](https://grafana.com/?pg=grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv&plcmt=in-text) 免费注册一台）
- 切到 kiosk 或 kiosk-tv 模式
- 展示该用户的默认 dashboard
- 展示指定的 dashboard
- 立即启动一个 playlist（启用 inactive 模式）

此外还提供一个 initialize 选项，用来为 Raspberry Pi Desktop 配置 LXDE。

最终效果大致如下（注意这些截图里包含了 virtualbox 的窗口）：

一台 kiosk 全屏展示 <https://play.grafana.org> 上的默认 dashboard：

一台 kiosk 在 TV 模式下展示 <https://play.grafana.org> 上的某个指定 dashboard：

一台 kiosk 在普通模式下展示另一个 dashboard：

一台 kiosk 在全屏下播放 <https://play.grafana.org> 上的 playlist：

一台 kiosk 使用 Hosted Grafana 登录：

一台 kiosk 使用本地账号登录：

## 上手

这套方案用一台 Raspberry Pi 作为 kiosk 的显示端。它很适合用来展示 dashboard，配置也简单。这个「launcher」也可以用在其他跑 Linux 或 MacOS X 的设备上（Arduino、NUC 等）。

你也可以用虚拟机试：RPD 可以跑在 virtualbox 里。这些命令在 MacOS X 上同样能跑。

下图是这个工具在整条链路上所处的位置——它不参与取数，只负责在开机后把浏览器带到正确的页面和会话状态：

![grafana-kiosk 只做两件事：按指定方式登录拿到会话，然后拉起一个 kiosk 模式的浏览器指向目标 URL；渲染和取数仍然由 Grafana 前端完成。](/images/posts/grafana/183-grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv/01-flow.svg)

### Raspberry Pi 2 & 3

任何 Raspberry Pi 都能用；不过这套只在 v2 和 v3b+ 上测过（以及 MacOS X Mojave）。

想用虚拟机测试，可以下载当前版本的 [Debian Stretch with Raspberry Pi Desktop](https://www.raspberrypi.org/downloads/raspberry-pi-desktop)。

如果是真机，用 [Raspbian Stretch with desktop and recommended software](https://www.raspberrypi.org/downloads/raspbian/)。

[Raspbian Stretch with desktop](https://downloads.raspberrypi.org/raspbian_latest) 和 [Raspbian Stretch Lite](https://downloads.raspberrypi.org/raspbian_lite_latest) 也可以用。完整安装版自带了你快速跑起来需要的一切。

照常用 iso 写 sd 卡。macOS 下 [Etcher.io](https://www.balena.io/etcher/) 很好用。

### 安装 “Unclutter” 工具

启动 Pi，开一个终端窗口。

应用 “unclutter” 用来把鼠标指针藏起来。用这条命令安装：

```
sudo apt-get install unclutter -y
```

### 在 Pi 上启用并启动 SSH

```
sudo systemctl sshd enable
sudo systemctl sshd start
ip addr
```

记下上面输出的 ip 地址。

### SSH 登进 Pi

这一步可以跳过，但通过 ssh 远程操作 Pi 方便得多。

接着 `ssh` 进 Pi：

```
ssh pi@ipaddress
```

如果你没改过，默认密码是 `raspberry`。

### 克隆 Git 仓库

接下来克隆 git 仓库。

```
git clone https://github.com/grafana/grafana-kiosk
```

从 grafana-kiosk/bin 里拷出对应架构的二进制。会是下面之一：grafana-kiosk.linux.armv5、grafana-kiosk.linux.armv6、grafana-kiosk.linux.armv7。

```
sudo cp bin/grafana-kiosk.linux.armv7 /usr/bin/grafana-kiosk
```

另外还有可在标准 Linux 和 MacOS 上跑的二进制：grafana-kiosk.darwin、grafana-kiosk.linux.amd64、grafana-kiosk.linux.386。

## 试一试

下面是几条可以拿来玩玩的命令。

这条会把浏览器带到 <https://play.grafana.org> 上的一个 playlist，全屏 kiosk 模式：

```
/usr/bin/grafana-kiosk --URL https://play.grafana.org/playlists/play/1 --login-method anon --kiosk-mode full
```

在本地用 Docker 跑 Grafana？试试这个：

```
/usr/bin/grafana-kiosk --URL https://localhost:3000 --login-method local --user admin --password admin --kiosk-mode tv
```

有 Hosted Grafana 账号？试试下面这条，把实例名、用户名和密码替换成你自己的：

```
/usr/bin/grafana-kiosk --URL https://GCOM_ACCOUNT.grafana.net --login-method gcom --user GCOM_USER --password GCOM_PASSWORD --kiosk-mode full
```

> 💡 **译注**：为什么必须是「先登录、再开浏览器」而不是反过来？因为 kiosk 场景下没人坐在屏幕前输入密码，而这个工具的做法是先用 Grafana 的 HTTP API 换到一个会话 Cookie（`local` 走 `/login`、`gcom` 走 Grafana.com 的 OAuth 流程、`anon` 干脆什么都不做），然后把 Cookie 交给浏览器。换句话说，它把「人手动登录」这一步编译进了启动参数里。这也解释了它为什么不支持 OAuth2 登录之外的更多花样——每多一种认证方式，就多一套需要用代码模拟的交互流程，而 kiosk 的账号通常是最低权限的只读 Viewer，不值得为它做太复杂的认证。

## 收尾

希望这篇教程和这个工具能让 kiosk 多起来。做出来了就在 Twitter 上晒一晒。

## TODO

- 支持 OAuth2 登录

## 参考

- [https://grafana.com/docs/guides/whats-new-in-v5-3/#tv-and-kiosk-mode](https://grafana.com/docs/guides/whats-new-in-v5-3/?pg=grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv&plcmt=in-text#tv-and-kiosk-mode)
- [https://grafana.com/docs/reference/playlist/](https://grafana.com/docs/reference/playlist/?pg=grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv&plcmt=in-text)

## 总结

- TV 与 kiosk 模式是 Grafana 5.3 起就有的能力，缺的从来不是功能，而是一条「开机即用」的落地路径；`grafana-kiosk` 补的正是这条路径。
- 整个方案的依赖面极小：一个系统包（`unclutter`，只为隐藏鼠标指针）、一个二进制、几条环境变量式的命令参数。树莓派之外，NUC、标准 Linux、macOS 都能复刻。
- 三种 `--login-method` 对应三种部署形态，选错会直接卡在登录页：自建用 `local`，公开实例用 `anon`，Grafana Cloud / Hosted Grafana 用 `gcom`。
- `--kiosk-mode` 的 `full` 与 `tv` 不是同义词：`full` 连 Grafana 自己的时间选择器等界面元素一起隐藏，`tv` 保留这些控件但去掉顶部导航。墙上的大屏用 `full`，需要偶尔切时间范围的用 `tv`。
- 最容易踩的坑是拿 x86 的二进制去 arm 机器上跑，或者漏掉 `unclutter` 导致屏幕上永远停着一个鼠标箭头——后者不影响功能，但一眼就能看出「这是台没收拾干净的机器」。
- 2019 年的这个版本还不支持 OAuth2 登录，如果组织的 Grafana 强制 OAuth，就得继续用本地服务账号。
