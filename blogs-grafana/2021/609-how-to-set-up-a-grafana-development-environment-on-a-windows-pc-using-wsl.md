# 如何在 Windows PC 上用 WSL 搭建 Grafana 开发环境

> 原文标题：How to set up a Grafana development environment on a Windows PC using WSL
> 原文链接：https://grafana.com/blog/how-to-set-up-a-grafana-development-environment-on-a-windows-pc-using-wsl/
> 发布日期：2021-03-04

---

## 核心要点

- Grafana 的开发环境只跑 Linux，Windows 上要靠 WSL 补出这一层：装 WSL + 一个 Linux 发行版（作者实测 Ubuntu 18.04），Docker 则装在 Windows 侧、按 WSL 发行版逐个启用，并且必须 WSL2。
- 工具链版本是硬要求：Go 1.15、Node.js LTS 14.15.5（用 NVM 管版本）、Yarn、Docker，全部在 Linux 终端里装，不要一半装在 Windows 一半装在 WSL。
- **绝对不要用 `go get` 拉 Grafana 源码**，新版 Go 的行为和 Grafana 仓库结构不兼容，只能 `git clone`。
- Grafana 由前后端两部分组成，必须分别启动：后端 `make run`，前端先 `yarn install --pure-lockfile` 再 `yarn start`，最后访问 `http://localhost:3000`，默认账号 `admin` / `admin`。
- 数据源不用手工配：`cd devenv && ./setup.sh` 会自动建好名为 **gdev-** 的数据源和 **gdev dashboards** 目录，`make devenv sources=influxdb,loki` 则按需拉起 Docker Compose 数据库。

## 导读

这篇是一份 Windows 开发者的 Grafana 上手清单，回答的是「我的机器只有 Windows，怎么把 Grafana 跑起来并开始贡献代码」。结论很直接：用 WSL 造出 Linux 运行时，把 Go、Node、Yarn、Docker 全部装进 Linux 这一侧，然后前后端两个进程分别起。读完你会得到一条从装 WSL 到看到登录页、再到一键拉起 influxdb / loki 测试数据源的完整路径，以及几个 Windows 特有的坑——尤其是 `go get` 不能用来拉源码、以及跨两个环境装依赖导致的「命令找不到」。

---

Grafana 的开发环境运行在 Linux 上，所以大多数工程师会在自己的机器上装 Linux。

macOS 本身就开箱支持 Linux，因此在 Mac 上启动开发环境很直接。（如果你用的是 Mac，请参考这篇[初级开发者如何为 Grafana 做贡献](https://medium.com/@ivanahuckova/how-to-contribute-to-grafana-as-junior-dev-c01fe3064502)的指南，里面讲了怎么在 Mac 上搭 Grafana 开发环境。）

相反，Windows 没有 Linux 环境，所以在 Windows 机器上开发软件会比较麻烦。但随着 Windows 上 [WSL](https://docs.microsoft.com/en-us/windows/wsl/about) 的出现，你现在可以直接在 Windows 上运行一个 GNU/Linux 环境。这篇博文就来讲怎么起步。

> **注意：** 想拿到 Grafana 搭建流程最新、最及时的信息，请看 GitHub 上的 [README](https://github.com/grafana/grafana/blob/master/contribute/developer-guide.md)。

## 安装依赖

在 Windows PC 上运行 Grafana 开发环境需要两类依赖：

1. Linux 运行时环境（WSL）
2. 开发（Dev）依赖

请通读一遍，确认所有依赖都已经装在系统上。

### Linux 运行时环境

> **注意：** 在开始安装 Linux 运行时环境之前，请注意你的机器必须运行在 UEFI BIOS 上，它开箱就支持虚拟化。

为了顺畅地搭起 Grafana 开发者环境，你需要在 Windows 机器上本地运行一个 Linux 环境。幸运的是，Windows Subsystem for Linux（WSL）允许你直接在 Windows 上运行原生的 Linux 命令行工具，与传统的 Windows 桌面和现代商店应用并存。

为了让 Grafana 和 Docker 在你的机器上高效运行，你需要安装 WSL 以及一个 Linux 发行版。Linux 发行版方面，我用 Ubuntu 18.04 做了几次试跑，效果不错。

安装说明请参考 [Microsoft WSL 安装指南](https://docs.microsoft.com/en-us/windows/wsl/install-win10)。

### 开发依赖

> **注意：** 建议使用 Linux 终端来安装开发依赖。

由于 Windows 10 同时运行着 Windows 和 Linux 两个环境，你很容易犯一个错：在其中一个环境里装了依赖，却从另一个环境去访问它。这是大多数 Windows 用户在搭建工作环境时遇到的主要问题。任何类型的应用或软件开发工作，都应该始终在 Linux 环境（WSL）里做。

要让 Grafana 在你的机器上跑起来，有几个必需的依赖要装：

- [Go（v1.15）](https://sal.as/post/install-golan-on-wsl/)。
- Node.js LTS（v14.15.5）：我建议用 Node 版本管理器来装 Node.js。[NVM](https://github.com/nvm-sh/nvm) 提供了管理 Node 版本的接口，安装指南见[这里](https://www.mrdemonwolf.me/blog/how-to-setup-nodejs-nvm-on-wsl/)。
- Yarn（`npm install -g yarn`）。
- [Docker](https://docs.docker.com/docker-for-windows/wsl/)：Docker 需要装在 Windows 上，但要为每个 WSL 发行版单独启用。它需要 WSL2 才能成功运行。如果你还没升级到 WSL2，建议把 WSL 升级到 WSL2。

## 下载 Grafana

> **警告：** 不要用 `go get` 下载 Grafana。近期版本的 Go 增加了一些行为，与 Grafana 仓库的结构不兼容。

在 Windows 机器上下载 Grafana 的步骤：

1. 打开终端，进入你想要的目录。按最佳实践，我通常会把所有软件项目克隆到一个中央目录里。
2. 运行 `git clone https://github.com/grafana/grafana.git`。这条命令会把 Grafana 下载到当前目录下一个新的 `grafana` 目录里。
3. 运行 `cd grafana` 进入该目录。
4. 用你喜欢的代码编辑器打开 Grafana 目录。如果你用 Visual Studio Code，运行 `code .` 就能在 VSCode 里打开 Grafana。

## 运行 Grafana

Grafana 由两大部分组成：前端和后端。要在你的机器上完整运行 Grafana 应用，必须同时启动前端和后端。

![开发栈的分层：Windows 提供虚拟化与 Docker，WSL2 提供 Linux 运行时和整条工具链，Grafana 自身则是 backend 与 frontend 两个独立进程，测试数据源再由 devenv 的 Docker Compose 拉起。](/images/posts/grafana/609-how-to-set-up-a-grafana-development-environment-on-a-windows-pc-using-wsl/01-dev-stack-layers.svg)

### 后端

在终端里运行 `make run`，启动后端 Web 服务器。记住，你可以先启动前端、再启动后端。

### 前端

在构建前端资源之前，需要先安装前端依赖。打开另一个终端，进入 Grafana 目录，运行：

`yarn install --pure-lockfile`

命令执行完之后，就可以开始构建源码了：

`yarn start`

Grafana 会以 <http://localhost:3000> 提供服务。你会看到登录页。默认凭据是：

```
username: admin
password: admin
```

首次登录时，系统会要求你修改密码。你可以选择跳过那个页面。

> 💡 **译注**：为什么非要开两个终端？Grafana 的后端是一个 Go 二进制，`make run` 编译并启动它，它负责 API、数据源代理和静态资源分发；前端是 TypeScript + React，`yarn start` 起的是一个 Webpack dev server，带增量编译和热更新。开发时你改 `.ts`/`.tsx`，靠 dev server 立即重建；改 `.go`，靠 `make run`（或它的 watch 模式）重启后端。两者之间靠 3000 端口上的代理衔接，所以少起一个，页面不是白屏就是接口 404。顺带一提，`--pure-lockfile` 表示不改写 `yarn.lock`——给上游贡献代码时这很重要，否则你的提交里会混进无关的依赖变动。

## 测试 Grafana

关于这一点，可以看 [Grafana 文档](https://github.com/grafana/grafana/blob/master/contribute/developer-guide.md#test-grafana)了解更多。

## 添加数据源

对开发者和贡献者来说有个好消息：你可以很容易地添加数据源并运行对应的数据库。文档在[这里](https://github.com/grafana/grafana/tree/master/devenv)，不过我会带你走一遍，并补充一些额外信息。

1. 第一步，把目录切换到 devenv。

   cd devenv
2. 在 devenv 里，运行 bash 命令 `./setup.sh`。这意味着运行 `./setup.sh` 会执行这个脚本（任何可执行的 bash 脚本都可以通过在前面加 `./` 来运行），它会在你的 Grafana 里配好若干数据源和 dashboard。数据源会被命名为 **gdev-**，dashboard 目录会被命名为 **gdev dashboards**。
3. 在终端里运行完这条命令后，重启 Grafana 服务（后端）。然后你应该就能看到变化了。

   ./setup.sh
4. 从 devenv 回到 Grafana 目录。

   cd ..
5. 运行 make 命令。

   make devenv sources=influxdb,loki

这条命令会生成一个 Docker Compose 文件，里面把指定的数据库配置好、可直接运行！

你也可以在 **grafana/devenv/docker/blocks** 里找到所有可用数据库的列表。

现在你已经搭好了环境，可以开始探索或为 Grafana 做贡献了！想了解更多[开始为 Grafana 项目做贡献](https://grafana.com/blog/2020/11/24/how-i-started-contributing-to-the-grafana-open-source-project/)的体验，以及 [Grafana 7.4](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/)引入的所有最新特性。

---

## 总结

- **WSL 是 Windows 上唯一的正路**：Grafana 的后端与构建脚本假设 Linux 语义（文件权限、路径分隔符、`make`），Windows 原生环境跑不通。
- **一个环境，一套依赖**：Go、Node、Yarn 装进 WSL，Docker 装 Windows 侧但按发行版启用——这种「一半一半」正是最容易踩的坑，出现 `command not found` 时先确认自己在哪个终端里。
- **必须 WSL2**：Docker 集成依赖 WSL2 的虚拟化；老机器先在 BIOS 里确认 UEFI 与虚拟化已开启。
- **两个进程、两个终端**：后端 `make run`、前端 `yarn start`，改后端要重启、改前端自动热更新，别把构建失败误判成代码问题。
- **devenv 是省时间的捷径**：`./setup.sh` 拿到预置数据源和面板，`make devenv sources=...` 按需起数据库，不必自己写 Compose 文件或手工点界面配数据源。
- 一句话：把 Windows 当宿主、把 WSL 当开发机，Grafana 就回到了它熟悉的 Linux 上。
