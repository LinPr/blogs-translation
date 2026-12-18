# 用 Podman 部署 Grafana 技术栈

> 原文标题：How to deploy the Grafana stack using Podman
> 原文链接：https://grafana.com/blog/how-to-deploy-the-grafana-stack-using-podman/
> 发布日期：2022-09-09

---

## 核心要点

- Podman（Pod Manager）是一个无守护进程（daemonless）、支持 rootless 容器的开源容器引擎，CLI 与 Docker 完全兼容，可直接 `alias` 成 `docker`。
- 部署整套 LGTM（Loki、Grafana、Tempo、Mimir）只需两条命令：`git clone` 示例仓库，然后 `podman play kube grafana-stack.yaml` 一次拉起一个含 4 个容器的 pod。
- `podman play kube` 接受 Kubernetes 风格的 YAML——这是 Podman 相对 `docker run`/docker-compose 的关键差异，配置文件既能在单机跑，也能直接搬到 K8s 集群。
- 需要放行的端口共 10 个：`3000`（Grafana）、`3100`（Loki）、`4317`/`4318`（Tempo 的 OTLP gRPC/HTTP）、`9009`、`9095`、`9096`、`9097`、`9411`（Tempo 的 Zipkin）、`14268`。
- 起完之后在 Grafana 里手工加三个数据源即可用：Mimir/Prometheus、Loki、Tempo，全部指向本机已放行的端口。

## 导读

想在单机上快速验证整套可观测性栈，Docker 不是唯一答案：Podman 免守护进程、可 rootless，而且能直接吃 Kubernetes 的 pod YAML。这篇文章给出一条最短路径——装 Podman、`podman play kube` 一个 YAML 就把 Grafana、Mimir、Loki、Tempo 四个容器一次性拉起来，再用 `firewall-cmd` 放行端口，最后在 Grafana 里配好三个数据源。读完你能得到一套可用于本地开发或 POC 的完整栈，也能理解为什么这个 YAML 之后可以直接搬到 K8s 上。

---

> 说明：原文含若干截图（`podman ps` 输出、数据源配置界面），staging 抓取时图片链接已损坏、无法还原，故本文未收录；关键结构改由下方示意图说明。

你可能会问：Podman 到底是什么？

[Podman](https://github.com/containers/podman) 是 Pod Manager 的缩写，一个无守护进程的开源容器引擎，可作为 Docker 的替代品，并且支持 rootless 容器。Podman 可用于 Linux、Mac 和 Windows 操作系统。

在基于 RPM 的 Linux 发行版（如 Red Hat Enterprise Linux、CentOS、Rocky 或 AlmaLinux）上，它只需要一次简单的安装。它被设计用来运行符合 OCI 规范的容器镜像——也就是你用现有各种构建工具（Buildah、Docker，甚至 Podman 自身）构建出来的镜像。它甚至是一个功能完整的 Docker 直接替代品，由于 CLI 接口与 Docker 完全兼容，你完全可以把 `podman` 命令 `alias` 成 `docker`。

> 💡 **译注**：Podman 常被误解为「只是换了个名字的 Docker」，核心差异在架构：Docker 有一个常驻的 `dockerd` 守护进程，容器由它托管，客户端通过 socket 与它通信；Podman 没有守护进程，直接 fork/exec 出容器进程，容器就是当前用户的子进程。这带来两个实际后果——不需要 root 就能跑（rootless），以及可以用 systemd unit 或 `podman generate kube` 把容器生命周期交给系统管理。也正因为没有中心守护进程，「pod」这个概念必须由 Podman 自己实现，于是它选择了直接复用 Kubernetes 的 YAML 格式。

本文会向你展示：通过 Podman 用容器部署完整的 Grafana LGTM 技术栈——Loki、Grafana、Tempo 和 Mimir——有多么简单。下面描述的方案同样适用于 [OSS 用户](https://grafana.com/oss/?pg=blog&plcmt=body-txt)和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 用户。

## 服务器配置

我们从一台干净的主机开始，操作系统是上文列出的任意一种 Linux 发行版。首先更新随系统安装的软件包，然后重启，命令如下。

```
sudo dnf update -y && sudo reboot
```

接下来确认已经安装了 Podman，执行以下命令即可：

```
sudo dnf install -y podman 
```

## 部署 Grafana 技术栈

容器引擎装好后，就可以着手部署 Grafana 技术栈了。我们本可以用 *podman run* 命令逐个启动容器，就像使用 *docker run* 一样。甚至可以把 Docker `alias` 成 Podman，然后原样复用同样的命令。Podman 的真正好处在于：我们可以用与 Kubernetes 集群相同的 YAML 部署格式，创建包含多个容器的 Kubernetes 风格 pod。这个能力类似 docker-compose，但同时又与 Kubernetes 兼容！

我为今天的部署写了一个示例 YAML 文件，你可以在[这个 GitHub 仓库](https://github.com/CastawayEGR/grafana-stack-podman)中找到它，让部署变得非常快。要开始部署，先用下面的命令克隆上面的仓库。

```
git clone <https://github.com/CastawayEGR/grafana-stack-podman>
```

克隆完仓库后，进入 **grafana-stack-podman** 目录，用 Podman 加上所提供的 YAML 配置文件把容器拉起来。

```
podman play kube grafana-stack.yaml
```

用这个命令可以确认包含全部 4 个容器的 pod 正在运行。

```
podman ps
```

若一切顺利，终端里应该列出这 4 个容器，状态都是 `Up`。

接下来，我们用 `firewall-cmd` 把 Grafana、Grafana Mimir、Grafana Loki 和 Grafana Tempo 暴露出来。

```
sudo firewall-cmd --permanent --add-port={3000/tcp,3100/tcp,4317/tcp,4318/tcp,9009/tcp,9095/tcp,9096/tcp,9097/tcp,9411/tcp,14268/tcp} && sudo firewall-cmd --reload
```

下图示意这个 pod 里四个容器的连接关系与对外的端口划分：

![一个由 podman play kube 拉起的多容器 pod：Grafana 是唯一面向前端的入口（3000），它向下连接 Mimir、Loki、Tempo 三个存储/查询后端，数据从应用侧通过各个后端的写入端口进入。](/images/posts/grafana/1006-how-to-deploy-the-grafana-stack-using-podman/01-pod-topology.svg)

### 为 Grafana 配置数据源

Grafana、Grafana Mimir、Grafana Loki 和 Grafana Tempo 暴露之后，我们就可以打开 Grafana 了——访问运行 Grafana 那台机器的 IP 地址，末尾加上 `:3000`（原文示例写作 `http://192.168.10.10:3100`，按上下文应为 `3000`）。进入后用默认凭据登录：

用户名：`admin` 密码：`admin`

接下来，我们把指标、日志和 trace 存储作为数据源加进来。登录 Grafana 后，点击左下角的齿轮图标，再点击 **Add data source**。配置 Prometheus、Grafana Loki 和 Grafana Tempo 数据源时，填入我们刚才暴露的端口即可；保存后逐个点击 **Save & test**，应该会看到绿色的连通性提示。

就这样！你可以看到，无论用于本地测试/开发还是概念验证，通过单体部署方式用容器搭起整套 Grafana 技术栈有多简单。Grafana 技术栈启动并运行之后，我们就可以开始从系统和应用向这些后端发送指标、日志和 trace 数据——直接写入，或者使用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 之类的工具。

*想进一步了解 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt)，可以观看我们的点播网络研讨会「[Getting started with Grafana Enterprise and observability](https://grafana.com/go/webinar/getting-started-with-grafana-enterprise-and-observability-emea?pg=how-to-deploy-the-grafana-stack-using-podman&plcmt=in-text)」，或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&pg=blog&plcmt=body-txt)。*

---

## 总结

- **这套方案的价值不在「用 Podman 代替 Docker」，而在 YAML 的复用**：`grafana-stack.yaml` 是 Kubernetes 的 pod 清单，今天在笔记本上用 `podman play kube` 跑，明天可以 `kubectl apply` 到集群里，本地验证过的拓扑不必重写。
- **四个组件是「一个前端 + 三个后端」**：Grafana 只负责查询与展示，Mimir 存指标、Loki 存日志、Tempo 存 trace，三者各自独立监听端口，互不依赖。
- **端口放行是本教程最容易卡住的一步**：`firewall-cmd` 那条命令要一次放行 10 个端口，漏掉任何一个，Grafana 里的数据源测试就会报连接失败，而容器本身看起来是正常运行的。
- **它是单体（monolithic）部署，不是生产架构**：没有对象存储、没有多副本、没有认证，只适合本地开发、演示和 POC；真上生产需要按各项目的 scaled 模式拆分组件并配置持久化存储。
- **rootless 是 Podman 的卖点也是坑点**：默认情况下非 root 用户绑不了 1024 以下的端口（除非放开 `net.ipv4.ip_unprivileged_port_start` 或额外授权），所以栈里各组件都监听 `3000`、`3100` 这类高位端口，配数据源时不要按「标准端口」的直觉去填。
