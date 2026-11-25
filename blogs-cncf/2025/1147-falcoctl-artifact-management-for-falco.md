# Falcoctl：Falco 的制品管理

> 原文标题：Falcoctl: Artifact Management for Falco
> 原文链接：https://www.cncf.io/blog/2025/03/10/falcoctl-artifact-management-for-falco/
> 发布日期：2025-03-10
> 原文作者：Nigel Douglas

---

## 核心要点

- Falco 的规则文件与插件现在可以打成 **OCI artifact**，用 `falcoctl` 推送到任意 OCI 兼容仓库——官方仓库是 GitHub Packages（`ghcr.io`）。
- `falcoctl artifact install` 默认装 **latest**，但支持浮动 tag：`0` 指向最新的 0.x.x，`0.5` 指向最新的 0.5.x，适合在自动化里跟随小版本。
- 一条 `registry push` 命令需要显式声明 `--type rulesfile`（或 plugin）与 `--version`，因为 OCI manifest 里的 artifact type 与 tag 是分开记录的。
- `--config /dev/null` 的用法说明 push 可以脱离本地配置独立执行；反过来，daemon 模式则依赖 `/etc/falcoctl/falcoctl.yaml`。
- 规则即 artifact 的直接收益是版本化与可回溯：规则回滚变成换一个 tag，而不是在服务器上手工改文件。
- 区分两个概念：**所有 package 都是 artifact，但并非所有 artifact 都是 package**，OCI 规范管的是前者。

## 导读

Falco 的检测能力靠规则文件驱动，而规则文件长期是以「从 GitHub 下载一个 YAML、scp 到 `/etc/falco/`」的方式分发的——这在单机上没问题，在上百个节点上就变成了运维噩梦：你不知道哪台机器跑的是哪个版本的规则，也不知道上周是谁改的。这篇文章介绍 `falcoctl` 如何把规则与插件当成 OCI artifact 来管：用容器仓库做分发、用 tag 做版本、用 CI 做生成。文章是一份动手向的教程，从 `--help` 开始，一步步走到 push、search、install 与 daemon 自动更新。

---

制品管理（artifact management）指的是对软件开发过程中产生的核心组件进行存储、组织与保护的过程。[**Cloudsmith**](https://cloudsmith.com/blog/artifacts-vs-packages-what-is-the-difference) 把 artifact 定义为开发生命周期中产出的有形结果，包括编译后的源码、库、可执行文件与配置文件。

**artifact 的例子**

artifact 覆盖的软件组件范围很广，比如 JAR 文件、二进制、Docker 镜像这类编译产物。它也包括 YAML 与 JSON 这类配置文件，以及 Helm chart、Python wheel、npm module 这类包与依赖。

如果没有一个集中化的系统，这些 artifact 会变得杂乱无章，进而带来低效与安全风险。这正是制品管理对 [**Falco**](https://www.cncf.io/projects/falco/) 这类 CNCF 项目至关重要的原因——它们要处理规则文件、插件等多种 artifact。通过 [**falcoctl**](https://github.com/falcosecurity/falcoctl) 做有效的制品管理，可以自动化 Falco 规则的存储、版本化与分发，从而让 DevOps 流水线更顺畅。falcoctl 是一个命令行工具，专门用来简化这些组件的处理，保证部署与维护的效率。

下面的输出展示了 Falcoctl 如何与 artifact 交互，让用户能够有效地管理规则与插件。

```
❯ falcoctl --help

     __       _                _   _
    / _| __ _| | ___ ___   ___| |_| |
   | |_ / _  | |/ __/ _ \ / __| __| |
   |  _| (_| | | (_| (_) | (__| |_| |
   |_|  \__,_|_|\___\___/ \___|\__|_|
									
	
The official CLI tool for working with Falco and its ecosystem components.

Usage:
  falcoctl [command]

Available Commands:
  artifact    Interact with Falco artifacts
  completion  Generate the autocompletion script for the specified shell
  help        Help with any command
  index       Interact with index
  registry    Interact with OCI registries
  tls         Generate and install TLS material for Falco
  version     Print the falcoctl version information
```

借助 falcoctl，用户可以在特定仓库里搜索已有的 artifact。这些仓库以兼容 Open Container Initiative（[**OCI**](https://opencontainers.org/)）标准的格式存放 artifact，因此 falcoctl 可以与任何符合 OCI 规范的仓库无缝交互。Falco artifact 的官方仓库是 GitHub Packages。

完成配置之后，就可以用下面的命令搜索可用的 artifact：

```
❯ sudo falcoctl artifact search falco

INDEX        	ARTIFACT   	TYPE     	REGISTRY	      REPOSITORY
falcosecurity	falco-rules	rulesfile	ghcr.io 	      falcosecurity/rules/falco-rules

❯ sudo falcoctl artifact search kubernetes

INDEX           ARTIFACT        TYPE            REGISTRY        REPOSITORY
falcosecurity   k8saudit        plugin          ghcr.io         falcosecurity/plugins/plugin/k8saudit
falcosecurity   k8saudit-rules  rulesfile       ghcr.io         falcosecurity/plugins/ruleset/k8saudit
```

> 💡 **译注**：为什么规则文件要费这么大劲塞进容器仓库？因为 OCI 规范在 1.1 版本之后不再只服务镜像，它定义了一套通用的 artifact 模型：一个 manifest 描述若干个 layer，`artifactType` 字段说明这是什么（这里就是 `rulesfile`），而 tag 只是一个可变的指针。这带来的直接好处是：容器仓库本来就有鉴权、复制、保留策略、按 digest 拉取、回收站这些企业级能力，规则文件复用它，等于白拿了一整套分发基础设施。相比之下，S3 上的 YAML 只有「存」没有「版本」，也没有「谁签发了这个版本」的概念。

整条链路可以概括成下图：

{{< figure src="/images/posts/cncf/1147-falcoctl-artifact-management-for-falco/01-artifact-flow.svg"
    caption="falcoctl 把规则文件与插件作为 OCI artifact 推送到仓库，安装时按 index 解析依赖再拉取落地到 /etc/falco，Falco 从本地目录加载规则。" >}}

## 搭建一个 Falcoctl Artifact

我们来把一个规则文件推送到 OCI 仓库。首先创建一个规则文件：

```
cat << 'EOF' | sudo tee ./custom_rules.yaml
- list: falco_binaries
  items: [falcoctl]
EOF
```

登录仓库，然后把这一份规则文件推上去。

```
nigel@falco:/etc/falcoctl# falcoctl registry auth basic nigel_registry -u 'nigel' -p 'password'
2025-02-28 13:34:43 INFO  Login succeeded registry: nigel_registry user: nigel
```

OCI 仓库虽然常被等同于容器镜像存储，但它的能力远不止于此。它支持各种符合 OCI 规范的 artifact；随着采用度提高，我们很可能会看到它成为贯穿开发生命周期、管理各类软件组件的标准做法。

```
export OCI_ARTIFACT_VERSION=latest
export OCI_REGISTRY=nigel_registry
export OCI_REPOSITORY=nigel_repo/falco-rules
export RULESET_FILE=custom_rules.yaml

falcoctl registry push \
    --config /dev/null \
    --type rulesfile \
    --version ${OCI_ARTIFACT_VERSION} \
    ${OCI_REGISTRY}/${OCI_REPOSITORY}:${OCI_ARTIFACT_VERSION} \
    ${RULESET_FILE}
```

推送单份规则文件之后，这个 artifact 的输出如下：

```
2025-02-28 13:35:19 INFO  Preparing to push artifact
                      ├ name: nigel_registry/nigel_repo/falco-rules:latest
                      └ type: rulesfile
2025-02-28 13:35:19 ERROR open custom_rules.yaml: no such file or directory 

nigel@falco:/etc/falcoctl# cd 
nigel@falco:~# falcoctl registry push     --config /dev/null     --type rulesfile     --version 

${OCI_ARTIFACT_VERSION}     ${OCI_REGISTRY}/${OCI_REPOSITORY}:${OCI_ARTIFACT_VERSION}     ${RULESET_FILE}
2025-02-28 13:35:19 INFO  Preparing to push artifact
                      ├ name: nigel_registry/nigel_repo/falco-rules:latest
                      └ type: rulesfile
2025-02-28 13:35:19 INFO  Parsing dependencies from:  rulesfile: custom_rules.yaml
2025-02-28 13:35:19 WARN  No dependencies were provided by the user and none were found in the
                      │   rulesfile.
2025-02-28 13:35:19 INFO  Parsing requirements from:  rulesfile: custom_rules.yaml
2025-02-28 13:35:19 WARN  No requirements were provided by the user and none were found in the
                      │   rulesfile.
2025-02-28 13:35:19 INFO  Pushing layer d5c35695420a 
2025-02-28 13:35:20 INFO  97c38f4c17c8: layer already exists                                    
2025-02-28 13:35:20 INFO  Pushing layer c891d7815e0a 
2025-02-28 13:35:20 INFO  Artifact pushed                                                       
                      ├ name: nigel_registry/nigel_repo/falco-rules:latest
                      ├ type: rulesfile
                      └ digest: sha256:c891d7815e0a30a1a73e026aea4603503b0a12df9bc8b7efc38f61de2d77bd6b
```

注意最后一行输出的 `digest`：它才是这个 artifact 版本的真实身份，而 `latest` 只是指向它的浮标。也就是说，`push` 成功后你得到的是一个可被 pinpoint 的内容地址。

## 安装你的第一个 Artifact

我们可以把 [**默认 Falco 规则文件**](https://github.com/falcosecurity/rules/blob/main/rules/falco_rules.yaml) 作为第一个 artifact 安装。

```
❯ sudo falcoctl artifact install falco-rules

 INFO  Reading all configured index files from "/root/.config/falcoctl/indexes.yaml"
 INFO  Resolving dependencies ...
 INFO  Installing the following artifacts: [ghcr.io/falcosecurity/rules/falco-rules:latest]
 INFO  Preparing to pull "ghcr.io/falcosecurity/rules/falco-rules:latest"
 INFO  Pulling ad24f8acf278: ############################################# 100%
 INFO  Pulling 0d3705a4650f: ############################################# 100%
 INFO  Pulling 0957c1ef3fe4: ############################################# 100%
 INFO  Artifact successfully installed in "/etc/falco"
```

## 给 Artifact 做版本控制

默认使用最新版本，但也可以指定 tag 安装某个特定版本，例如：

```
❯ sudo falcoctl artifact info falco-rules

REF                                    	TAGS  
ghcr.io/falcosecurity/rules/falco-rules	0.0.0 0.1.0-rc1 0.1.0 0.1.0 latest
```

官方 artifact 包含浮动 tag，让你可以动态引用版本。例如 **0** 指向最新的 0.x.x 版本，而 **0.5** 指向最新的 0.5.x 版本。

你也可以直接在 GitHub Packages 上浏览可用的不同版本与 tag [[**点这里**](https://github.com/falcosecurity/rules/pkgs/container/rules%2Ffalco-rules)]。对于希望自动更新、始终使用某个包最新版本的组织，Falcoctl 的 daemon 模式可以定期检查 artifact 仓库并自动安装新版本。这项功能可以在 /etc/falcoctl/falcoctl.yaml 清单中配置。

随着软件系统复杂度提升，有效的包管理变得必不可少。[**Cloudsmith**](https://cloudsmith.com/product) 这类平台对多种包与容器类型提供有力支持，具备**原生的入口与出口（ingress and egress）**，可以保证对开发与生产环境中已部署 artifact 的完整可见性。

就 **Falco 与 falcoctl** 而言，官方的 **Falco 仓库**使用 [**GitHub Packages**](https://github.com/orgs/falcosecurity/packages)，任何公开 GitHub 仓库都可以免费使用。可以把 package 理解为结构化的打包体，其中同时包含**编译后的代码与说明其如何被使用的元数据**。虽然所有 **package** 都是 artifact 的一种，但并非所有 **artifact** 都算 **package**。

## 结论

有了 **falcoctl**，用户现在可以把 Falco 规则当作 **OCI artifact** 来修改，从而更容易在**私有或公开的容器仓库**中存储、获取与管理它们。这种方式提升了**灵活性、安全性与版本控制能力**，让 DevOps 团队有一套**结构化且可靠**的方式来管理关键的安全组件。

**Falco 社区**认识到必须走在不断演进的安全威胁之前。通过采用 **OCI artifact**，maintainer 建立了一套**更高效、更可扩展也更可控**的 Falco 规则管理与分发体系。关于把 Falco 规则集成进 **GitOps 工作流**的更多细节，请查看[**官方博客文章**](https://falco.org/blog/gitops-your-falco-rules/)。要探索**通用制品管理（Universal Artifact Management）**如何增强云原生安全与运维，请访问这篇 [**Cloudsmith 博客文章**](https://cloudsmith.com/blog/why-you-need-an-artifact-management-platform-for-best-in-class-software-delivery)。

---

## 总结

- **规则即 artifact，价值在于「可寻址」。** `push` 完成后真正重要的是 manifest 的 `digest`，`latest` 只是指向它的可变指针；想精确复现某次故障排查时的规则集，就用 digest 钉死，而不是用 tag。
- **push 必须显式声明 type 与 version。** `--type rulesfile` 决定 manifest 的 `artifactType`，`--version` 决定 tag；两者都不从文件名推断，因为「这是一份规则」这件事无法从 YAML 内容里可靠识别。
- **浮动 tag 是给自动化用的。** `0` 跟随最新的 0.x.x、`0.5` 跟随最新的 0.5.x，配合 daemon 模式就能做到「规则随上游发布自动更新」，而不必自己写一个轮询脚本。
- **依赖与要求是两层不同的东西。** push 日志里 `dependencies` 与 `requirements` 分别解析：前者是这个 artifact 自身依赖的其他 artifact，后者是加载它所需的 Falco 版本或插件。报出 `WARN ... none were found` 只说明这份规则没声明，不代表有问题。
- **daemon 模式要管的是配置文件。** 自动更新由 `/etc/falcoctl/falcoctl.yaml` 驱动；一旦开启，规则内容就不再由你直接编辑，版本漂移的排查入口也从「这文件是谁改的」变成「这份配置允许更新到什么范围」。
- **别把 artifact 与 package 混用。** OCI 规范管的是通用 artifact；package 是其中带结构化元数据的一类。理解这个包含关系，才能明白为什么容器仓库能装下规则文件这种「非容器」的东西。
