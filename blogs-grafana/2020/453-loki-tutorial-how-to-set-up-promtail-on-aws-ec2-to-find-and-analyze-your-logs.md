# Loki 教程：在 AWS EC2 上部署 Promtail，查找并分析你的日志

> 原文标题：Loki tutorial: How to set up Promtail on AWS EC2 to find and analyze your logs
> 原文链接：https://grafana.com/blog/loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs/
> 发布日期：2020-07-14

---

## 核心要点

- 教程用 Loki 1.5.0 的 `promtail-linux-amd64`，在 Amazon Linux 2（`t2.micro`）上从零搭一条「EC2 → Promtail → Loki → Grafana」的日志链路，全部用 `aws ec2` CLI 手工创建资源。
- Promtail 复用 Prometheus 的 `scrape_configs`，靠 `ec2_sd_config` 自动发现本机，再用三段 `relabel_configs` 决定「打哪些标签、抓哪些文件、只保留本机」。
- `relabel_configs` 里用 `__meta_ec2_private_dns_name` 生成 `__host__` 标签，与 HOSTNAME 比对不一致就丢弃目标——这是防止所有 EC2 实例互相抓日志的关键一行。
- 先用 `--dry-run` 验证配置：Promtail 不会真的推送，也不会推进已读文件位置，可以在不影响线上日志的前提下看清「哪一行、带哪些标签」会被发送。
- 结尾用 `{zone="us-east-2"}` 与 `{unit="promtail.service"}` 两条 LogQL 验证链路，并可通过 journald 抓取 systemd 服务日志。

## 导读

这篇回答的是一个很具体的问题：日志散落在几十台 EC2 上，怎么在不额外引入一整套日志平台的前提下把它们集中起来查。做法是给每台机器装一个 Promtail，用 EC2 服务发现自动识别「我在哪台机器上、属于哪个 zone、叫什么名字」，把 `/var/log` 下的文件连同这些标签一起推给 Loki，再在 Grafana 里用 LogQL 按标签过滤。读完你能拿到一条可以照抄的完整路径：创建实例与安全组、写配置、干跑验证、注册成 systemd 服务、最后在 Explore 里查。文中也顺带暴露了 2020 年的两个现实约束——Promtail 的 `entry_parser` 已废弃、必须改用 `pipeline_stages`；以及 EC2 安全组默认全关，3100 端口要自己开。

---

Amazon Elastic Compute Cloud（AWS EC2）是云端运行应用最流行的方式之一，但想找到某台实例的日志往往很费劲。这正是 Loki 能帮上忙的地方。借助 Loki 的聚合能力，你可以把所有虚拟机的日志集中到一个地方；再借助它的搜索能力，快速找到并分析这些日志。这是在云部署里建立可观测性的好办法。

本教程讲解如何在 AWS EC2 实例上部署 [Promtail agent](https://github.com/grafana/loki/tree/master/docs/sources/clients/promtail)，并配置它把该实例的所有日志发送到 Loki 实例，从而让你的工作负载真正发挥作用。

## 前置条件

开始之前你需要：

- 一个 AWS 账号（含 `AWS_ACCESS_KEY` 和 `AWS_SECRET_KEY`）。
- 一个可从公网路由的 VPC。（如果需要创建，参考[这些说明](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-subnets-commands-example.html)。）
- 一个 SSH 公钥。（如果需要新建，参考[这些说明](https://confluence.atlassian.com/bitbucketserver/creating-ssh-keys-776639788.html)。）
- 已配置好的 [AWS CLI](https://aws.amazon.com/cli/)（运行 `aws configure`）。
- 一个已经配好 Loki 数据源的 Grafana 实例。

为了简化，我们使用 Grafana Cloud 的 Loki 和 Grafana 实例，但如果你跑的是自己的 Loki 与 Grafana，所有步骤完全一样。（可以[在这里](https://grafana.com/products/cloud/?pg=blog&cta=loki-promtail-tutorial&plcmt=in-text)获取 Grafana Cloud Loki 的 30 天试用。）

为了让学习过程更简单，下面所有操作都是手工执行。但在真实环境里，我们建议使用 [Terraform](https://www.terraform.io/)、[CloudFormation](https://aws.amazon.com/fr/cloudformation/)、[Ansible](https://www.ansible.com/) 或 [Chef](https://www.chef.io/) 这类自动化配置工具。

## 创建 EC2 实例

第一步，把 SSH 公钥导入 AWS，这样之后才能 SSH 到 EC2 实例。执行第一条命令：

```
aws ec2 import-key-pair --key-name "promtail-ec2" --public-key-material fileb://~/.ssh/id_rsa.pub
```

接下来创建一个[安全组](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_SecurityGroups.html)。记得记下返回的 group id，后面要用：

```
aws ec2 create-security-group --group-name promtail-ec2  --description "promtail on ec2" --vpc-id vpc-668d120f
{
    "GroupId": "sg-02c489bbdeffdca1d"
}
```

现在放通 SSH 和 [Promtail](https://github.com/grafana/loki/blob/d43f36b820a45712a85e157d5352f0aa9debe491/docs/clients/promtail/README.md) 服务端的入站访问：

```
aws ec2 authorize-security-group-ingress --group-id sg-02c489bbdeffdca1d --protocol tcp --port 22 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id sg-02c489bbdeffdca1d --protocol tcp --port 3100 --cidr 0.0.0.0/0
```

> 你不需要把这些端口开放给所有 IP。如上所示，你可以改成只允许自己的 IP 段。

我们选用 [Amazon Linux 2](https://aws.amazon.com/amazon-linux-2/) 实例，因为它最流行，但你可以随意选择自己的 AMI。

用下面的命令创建实例。注意记下 instance id：

```
aws ec2 run-instances --image-id ami-016b213e65284e9c9 --count 1 --instance-type t2.micro --key-name promtail-ec2 --security-groups promtail-ec2
```

为了后面更有意思，我们给实例打个标签（`Name=promtail-demo`）：

```
aws ec2 create-tags --resources i-041b0be05c2d5cfad --tags Key=Name,Value=promtail-demo
```

> 标签让你能从不同维度给 AWS 资源分类，比如按用途、归属人、环境。当你有很多同类资源时，这非常有用——你可以根据打好的标签快速定位某个特定资源。

最后拿到实例的公网 DNS：

```
aws ec2 describe-instances --filters "Name=tag:Name,Values=promtail-demo" --query "Reservations[].Instances[].NetworkInterfaces[].Association.PublicDnsName"
```

然后建立 SSH 会话：

```
ssh ec2-user@ec2-13-59-62-37.us-east-2.compute.amazonaws.com
```

## 配置 Promtail

首先用 `sudo -s` 确保以 root 身份操作。

接着下载、安装 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs&plcmt=in-text) 并赋予可执行权限：

```
mkdir /opt/promtail && cd /opt/promtail
curl -O -L "https://github.com/grafana/loki/releases/download/v1.5.0/promtail-linux-amd64.zip"
unzip "promtail-linux-amd64.zip"
chmod a+x "promtail-linux-amd64"
```

现在下载 [Promtail 配置文件](https://github.com/grafana/loki/blob/d43f36b820a45712a85e157d5352f0aa9debe491/docs/sources/clients/promtail/configuration.md)并编辑，别担心，我们会解释它的含义。

```
curl https://raw.githubusercontent.com/grafana/loki/master/docs/sources/clients/aws/ec2/promtail-ec2.yaml > ec2-promtail.yaml
vi ec2-promtail.yaml
```

**server** 段表示 Promtail 会把自己的 http server 绑定到 3100。Promtail 提供若干 HTTP 页面，用于排查服务发现与 target 的问题。

**clients** 段用于指向你的 Loki 实例。如果你用的是 Grafana Cloud，把 `<user id>` 和 `<api secret>` 换成你的凭据即可；否则把整个 URL 换成你的 Loki 实例地址（例如 `http://my-loki-instance.my-org.com/loki/api/v1/push`）。

[Promtail](https://github.com/grafana/loki/blob/d43f36b820a45712a85e157d5352f0aa9debe491/docs/clients/promtail/README.md) 使用与 [Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config) 相同的 [**scrape_configs**](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config)。这意味着如果你已经有 Prometheus 实例，配置会非常相似、很容易上手。

由于我们跑在 AWS EC2 上，我们希望使用 EC2 服务发现。它能抓取当前实例的元数据（甚至包括你自定义的标签），并把这些元数据附加到日志上。这样管理和查询日志都会容易很多。

记得把当前的 `region`、`access_key`、`secret_key` 替换为正确的值；你也可以改用 [AWS Role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) ARN。更多信息见 `ec2_sd_config` 的[文档](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#ec2_sd_config)。

最后，[`relabeling_configs`](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config) 段有三个用途：

1. 挑选你想附加到 target 上的、已发现的标签。在我们的例子里，保留 `instance_id` 作为 instance、标签 `Name` 作为 name、以及实例的 `zone`。可用标签的完整列表请查阅 Prometheus [文档](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#ec2_sd_config)。
2. 决定 Promtail 去哪里找日志。在我们的例子里，想包含 `/var/log` 下所有日志文件，用 glob `/var/log/**.log`。如果需要多个 glob，再加一个 job 即可。
3. 确保发现出来的 target 只属于 Promtail 当前所在的那台机器。做法是用输入的元数据 `__meta_ec2_private_dns_name` 生成 `__host__` 标签；如果它与当前的 HOSTNAME 环境变量不匹配，该 target 就会被丢弃。

> 💡 **译注**：第 3 点看着琐碎，却是这套配置里最容易出事的地方。`ec2_sd_config` 是「查 AWS API 列出账号下的实例」而不是「报告我自己是谁」，所以在任意一台机器上跑，它都能发现全部实例；不加 `__host__` 过滤，每台 EC2 上都会出现几十个 target，每个 target 都指向自己的 `/var/log`，于是同一份日志会被重复采集若干次。用 `__meta_ec2_private_dns_name` 与 HOSTNAME 比对，等于把「服务发现的全局视图」收敛回「本机视角」。另一个值得留意的是标签成本：Loki 只索引标签、不索引日志正文，标签越多、取值越分散，索引与 chunk 的分片压力就越大，所以原文只留了 instance、name、zone 三个低基数维度，而不是把整份 EC2 元数据全挂上去。

好，现在可以启动 Promtail 了！我们用 `--dry-run` 参数运行它，以确保一切正确——尤其是在你还在反复调配置的时候。这个模式下不用担心，Promtail 不会发送任何日志，也不会记住文件位置。

```
 ./promtail-linux-amd64 -config.file=./ec2-promtail.yaml --dry-run
```

如果一切正常，你会看到类似下面这样的日志行，显示「本该被发送到 Loki 的那一行日志」及其发现出来的标签：

```
2020-07-08T14:51:38 {filename="/var/log/cloud-init.log", instance="i-041b0be05c2d5cfad", name="promtail-demo", zone="us-east-2c"}   Jul 07 21:37:24 cloud-init[3035]: util.py[DEBUG]: loaded blob returned None, returning default.
```

如果你想查看现有的 target 和可用标签，可以通过实例分配的公网 DNS 访问 Promtail server：

```
open http://ec2-13-59-62-37.us-east-2.compute.amazonaws.com:3100/
```

例如下面这个页面就是服务发现页。它列出所有已发现的 target、各自可用的标签，以及被丢弃的 target 及其原因。

## 把 Promtail 配置为服务

现在 Promtail 配置正确了，我们通常希望它以 [systemd service](https://www.freedesktop.org/software/systemd/man/systemd.service.html) 的形式运行，这样在失败或实例重启时能自动拉起。

用 `vim /etc/systemd/system/promtail.service` 创建新服务，粘贴下面的服务定义：

```
[Unit]
Description=Promtail

[Service]
User=root
WorkingDirectory=/opt/promtail/
ExecStartPre=/bin/sleep 30
ExecStart=/opt/promtail/promtail-linux-amd64 --config.file=./ec2-promtail.yaml
SuccessExitStatus=143
TimeoutStopSec=10
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

重新加载 systemd，设为开机自启，然后启动 Promtail 服务：

```
systemctl daemon-reload
systemctl enable promtail.service
systemctl start promtail.service
```

用下面的命令确认服务运行正常：

```
systemctl status promtail.service -l

● promtail.service - Promtail
   Loaded: loaded (/etc/systemd/system/promtail.service; enabled; vendor preset: disabled)
   Active: active (running) since Wed 2020-07-08 15:48:57 UTC; 4s ago
 Main PID: 2732 (promtail-linux-)
   CGroup: /system.slice/promtail.service
           └─2732 /opt/promtail/promtail-linux-amd64 --config.file=./ec2-promtail.yaml

Jul 08 15:48:57 ip-172-31-45-69.us-east-2.compute.internal systemd[1]: Started Promtail.
Jul 08 15:48:57 ip-172-31-45-69.us-east-2.compute.internal systemd[1]: Starting Promtail...
Jul 08 15:48:57 ip-172-31-45-69.us-east-2.compute.internal promtail-linux-amd64[2732]: level=warn ts=2020-07-08T15:48:57.559085451Z caller=filetargetmanager.go:98 msg="WARNING!!! entry_parser config is deprecated, please change to pipeline_stages"
Jul 08 15:48:57 ip-172-31-45-69.us-east-2.compute.internal promtail-linux-amd64[2732]: level=info ts=2020-07-08T15:48:57.559869071Z caller=server.go:179 http=[::]:3100 grpc=[::]:35127 msg="server listening on addresses"
Jul 08 15:48:57 ip-172-31-45-69.us-east-2.compute.internal promtail-linux-amd64[2732]: level=info ts=2020-07-08T15:48:57.56029474Z caller=main.go:67 msg="Starting Promtail" version="(version=1.5.0, branch=HEAD, revision=12c7eab8)"
```

现在你可以在 Grafana 里用 [LogQL](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs&plcmt=in-text) 查询 `{zone="us-east-2"}`，验证 Loki 已经正确收到实例日志。

## 发送 systemd 日志

和 Promtail 本身一样，你的应用很可能也由 [systemd](https://github.com/grafana/loki/tree/master/production/helm/promtail#run-promtail-with-systemd-journal-support) 管理，而 systemd 通常把应用日志存在 [journald](https://www.freedesktop.org/software/systemd/man/systemd-journald.service.html) 里。Promtail 实际上支持从 [journald](https://www.freedesktop.org/software/systemd/man/systemd-journald.service.html) 抓日志，我们来配置一下。

编辑之前的配置（`vi ec2-promtail.yaml`），在 `scrape_configs` 段加上下面这块：

```
- job_name: journal
  journal:
      json: false
      max_age: 12h
      path: /var/log/journal
      labels:
          job: systemd-journal
  relabel_configs:
      - source_labels: ["__journal__systemd_unit"]
        target_label: "unit"
```

注意你可以用 [relabeling](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config) 把 systemd 的标签转换成你想要的形状。最后确认 journald 日志路径正确，某些系统上可能不一样。

> [下载最终的配置示例](https://grafana.com/docs/loki/latest/send-data/promtail/cloud/ec2/promtail-ec2-final.yaml?pg=loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs&plcmt=in-text)。

就这样！保存配置后，你可以 `reboot` 机器（或者只重启服务 `systemctl restart promtail.service`）。

回到 Grafana，在 Explore 里用 [LogQL](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs&plcmt=in-text) 查询 `{unit="promtail.service"}`，确认 Promtail 自己的日志也能查到。最后别忘了试试 [live tailing](https://grafana.com/docs/grafana/latest/features/datasources/loki/?pg=loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs&plcmt=in-text#live-tailing)，看日志被 Loki 摄入时实时滚动出现。

---

![EC2 上的 Promtail：服务发现先找出本机 target，relabel 决定保留哪些标签与文件，日志行再经 push API 送往 Loki，最终在 Grafana Explore 里用 LogQL 查询。](/images/posts/grafana/453-loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs/01-promtail-flow.svg)

## 总结

- **这条链路的关键不是 Promtail 本身，而是 relabel 那三件事**：选标签、选文件、只保留本机。尤其第三件——用 `__meta_ec2_private_dns_name` 生成 `__host__` 再与 HOSTNAME 比对——漏掉它，所有实例会互相抓取对方的 target，日志会被重复写入且标签混乱。
- **`--dry-run` 是必须走的一步**：它既不推送也不推进读取位置（offset），所以可以在正式上线前反复调 `scrape_configs`，不必担心污染 Loki 或漏掉日志。
- **配置文件是「活的」，要用当版本文档**：教程里的 `entry_parser` 在 1.5.0 启动日志里已经给出弃用警告，正确写法是 `pipeline_stages`；抄老配置时优先看对应版本的文档，而不是博客里的片段。
- **Promtail 自己也要能被观测**：把 journald 接进来后，用 `{unit="promtail.service"}` 查它自己的日志，是排查「为什么某台机器没有日志」的第一步。
- **安全组别照抄 `0.0.0.0/0`**：原文的 22 与 3100 全开只是为了演示方便，3100 端口暴露公网等于把服务发现页面和配置信息公之于众。
- 一句话：给每台 EC2 一个带标签的 Promtail，Loki 才能用 `{zone="..."}`、`{name="..."}` 这类标签把「哪台机器的日志」变成可查询的维度。
