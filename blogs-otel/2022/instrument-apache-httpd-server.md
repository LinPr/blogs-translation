# 学习如何用 OpenTelemetry 为 Apache HTTP Server 做插桩

> 原文标题：Learn how to instrument Apache Http Server with OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/>
> 发布日期：文中未注明

---

## 核心要点

- CentOS 上 Apache HTTP Server 的默认着陆页会显示"Testing 123..."，如下所示
- 现在，访问 [localhost:9004/index.html][]。你应该看到类似这样的内容
- mod_php5.c_handler 消耗了约 1 秒，这构成了请求整体耗时的一部分
- 触发构建命令以在 docker 镜像内生成包[^1]
- 将包 opentelemetry-webserver-sdk-x64-linux.tgz 解压到 /opt 目录

## 导读

如果你正在使用 Apache HTTP Server，并且迫切需要一些可观测性工具来监控你的 Web 服务器，[Apache HTTP Server 的 OpenTelemetry 模块][opentelemetry module for apache http server] 正是你的不二之选：它能追踪进入服务器的请求，并捕获许多模块（包括 `mod_proxy`）在此类入站请求中的响应时间。借此你将获得每个模块的分层时间消耗。本文将演示 Apache HTTP Server 的 OpenTelemetry 模块的监控能力，并提供该模块的快速入门指南。（全文分 3 个小节展开。）

---

## OpenTelemetry 模块入门

### 构建模块

开始使用 Apache HTTP Server 的 OpenTelemetry 模块非常简单，你只需要 docker 引擎和 git。从 GitHub 下载源代码，然后在 CentOS7 上构建 docker 镜像[^1]：

```sh
git clone https://github.com/open-telemetry/opentelemetry-cpp-contrib
cd  instrumentation/otel-webserver-module
docker compose --profile centos7 build
```

这些命令会下载所有必需的依赖，构建 Apache HTTP Server 的 OpenTelemetry 模块，并将其安装到 docker 镜像中。

**注意**：上述命令可能需要约 1 小时才能完成。

构建完成后，运行 docker 镜像，输入以下命令[^1]：

```sh
docker compose --profile centos7 up -d
```

上述命令在一个名为 `webserver_centos7` 的 docker 容器中启动 centos7 镜像，同时启动 OpenTelemetry Collector 和一个 Zipkin 后端。

Apache HTTP Server 的 OpenTelemetry 模块将被配置并安装到目标位置，Apache HTTP Server 将随 OpenTelemetry 模块一起启动。

### 在后端查看 span

如 [docker-compose.yml][] 中所述，`webserver_centos7` 监听 9004 端口，Zipkin 监听 9411 端口，OpenTelemetry Collector 监听 4317 端口。

要向 Apache HTTP Server 发送请求，你可以在终端使用 curl（`curl localhost:9004`），或在任意浏览器中访问 [localhost:9004][]。CentOS 上 Apache HTTP Server 的默认着陆页会显示"Testing 123..."，如下所示：

![Testing](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/testing.png)

现在，可以在 Zipkin 后端查看 trace 和 span。要查看它们，请在浏览器中访问 [localhost:9411][]，然后点击 **Run Query** 按钮。以下是 Zipkin UI 显示 Apache HTTP Server 发出的 span 的截图。

![Span-List](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/span-list.png)

这显示了已被触发到 Apache HTTP Server 的查询或端点列表，例如 `/noindex/css`。

要查看详情，点击任意 **SHOW** 按钮。以下是 Zipkin UI 显示 span 层级的截图。

![A screenshot from the Zipkin UI showing the span hierarchy](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/span-hierarchy.png)

上图显示，作为此请求的一部分，`mod_proxy`、`mod_proxy_balancer` 和 `mod_dav` 参与了请求处理，并显示了每个模块所消耗的时间。

## 模块级细节有何裨益？

为展示模块级细节的益处，我们将在一个 PHP 脚本中引入人为延迟，看看延迟如何在 Zipkin 后端中呈现。需要执行以下步骤。

- 登录容器并安装 PHP 模块。

  ```sh
  docker exec -it webserver_centos7 /bin/bash
  yum install php -y
  ```

- 在 `/etc/httpd/conf/httpd.conf` 中添加 `AddType application/x-httpd-php .html`，如下所示：

  ![Php-Config](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/php-config.png)

- 在 `**/var/www/html**` 目录中创建一个名为 `index.html` 的文件，并添加以下内容

  ```html
  <!doctype html>
  <html>
    <head>
      <title>PHP Test Page</title>
    </head>

    <body>
      <?php echo date('h:i:s') . "<br />"; echo "Introduce delay of 1 seconds" .
      "<br />"; sleep(1); echo date('h:i:s'); ?>
    </body>
  </html>
  ```

- 重启服务器：

  ```sh
  httpd -k restart
  ```

- 现在，访问 [localhost:9004/index.html][]。你应该看到类似这样的内容：

  ![Php-Response](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/php-response.png)

- 现在，可以在 Zipkin 后端查看 trace 和 span。要查看它们，在浏览器中输入 [localhost:9411][]，点击 **Run Query** 按钮。要查看详情，点击 `/index.html` 对应的 **SHOW** 按钮。

  ![Span-Delay](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/span-delay.png)

- 我们可以看到，`mod_php5.c_handler` 消耗了约 **1 秒**，这构成了请求整体耗时的一部分。

当 HTTP 请求流经各个模块时，执行延迟或错误可能发生在参与请求的任何模块上。为了定位请求处理中任何延迟或错误的根因，模块级信息（如各模块的响应时间）将增强 Apache HTTP Server 的可调试性。

## 在目标系统中安装 OpenTelemetry 模块

要使用 Apache HTTP Server 的 OpenTelemetry 模块，请按照以下步骤提取包并将其安装到已安装 Apache HTTP Server 的目标系统上。

- 要克隆源代码，执行以下命令

  ```sh
  git clone https://github.com/open-telemetry/opentelemetry-cpp-contrib
  cd  opentelemetry-cpp-contrib/instrumentation/otel-webserver-module
  ```

- 触发构建命令以在 docker 镜像内生成包[^1]

  ```sh
  docker compose --profile centos7 build
  ```

  上述构建可能需要约 1 小时。这将在 CentOS 7 镜像上构建为 `apache_centos7`

- 构建完成后，就可以提取镜像了。我们需要启动容器，可以通过以下命令完成

  ```sh
  docker run -idt --name <container_name> apache_centos7 /bin/bash
  ```

  上述命令会运行容器，可以使用 `docker ps` 命令验证。

- 容器内生成的包位于 `/otel-webserver-module/build` 目录中。可以将其提取到主机系统：

  ```sh
  docker cp <container_name>:/otel-webserver-module/build/opentelemetry-webserver-sdk-x64-linux.tgz <target-directory>
  ```

  **注意：** 上述包应适用于任何具有 **x86-64** 指令集且 glibc 版本高于 2.17 的 Linux 发行版。截至撰写本文时，不支持其他架构。

- 将上述包连同 [opentelemetry_module.conf][] 一起传输到目标系统。

- 将包 `opentelemetry-webserver-sdk-x64-linux.tgz` 解压到 `/opt` 目录。

  ```sh
  tar -xvf opentelemetry-webserver-sdk-x64-linux.tgz -C /opt
  ```

- 现在，执行以下命令安装模块

  ```sh
  cd /opt/opentelemetry-webserver-sdk
  ./install.sh
  ```

- 对于 CentOS，Apache HTTP Server 配置通常位于 `/etc/httpd/conf/`。因此将 [opentelemetry_module.conf][] 复制到 `/etc/httpd/conf`。

- 编辑 `/etc/httpd/conf/httpd.conf`，在文件末尾添加 `Include conf/opentelemetry_module.conf`，如下所示：

  ![Conf](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/conf.png)

- 现在来看看 opentelemetry_module.conf 及其内容：

  - 以下 LoadFile 是随包提供的依赖库。

    ![LoadFile](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/loadfile.png)

  - 以下是 OpenTelemetry 模块的配置

    ![LoadModule](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/loadmodule.png)

    对于 Apache HTTP Server 2.2，需要使用 `libmod_apache_otel22.so` 而非 `libmod_apache_otel.so`

  - 以下指令必须为 ON 才能启用 OpenTelemetry 模块，否则模块将被禁用。

    ![enabled](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/enabled.png)

  - 由于该模块与 Collector 配合工作并以 OTLP 格式发送数据，因此以下指令是必需的。

    ![exporter](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/exporter.png)

    _ApacheModuleOtelExporterEndpoint_ 应指向 collector 的端点

  - ServiceNamespace、ServiceName 和 ServiceInstanceId 应通过以下指令提供。

    ![service](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/service.png)

  - 所有其他指令均为可选，本指南中保持默认即可

- 要验证 OpenTelemetry 模块是否正确启用到 Apache HTTP Server 中，输入 `httpd -M` 并查找 `otel_apache_module (shared)`

  ![verify-module](<https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/verify-module.png)

- 现在，重启 Apache HTTP Server，OpenTelemetry 模块即完成插桩。

> 💡 **译注**：本文涉及的 `opentelemetry-webserver-module` 是由 OpenTelemetry C++ 贡献（opentelemetry-cpp-contrib）项目提供的 Web 服务器模块，同时支持 Apache HTTP Server 和 NGINX，用于为入站 HTTP 请求生成分布式 trace，并将 span 通过 OTLP 协议发送到 Collector。

[^1]: `docker-compose` 已弃用。详见 [Migrate to Compose V2](https://docs.docker.com/compose/)。


[docker-compose.yml]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/blob/f6d29426ee9b4d6b476c09ca3cb9bed3cf23906f/instrumentation/otel-webserver-module/docker-compose.yml?from_branch=main
[localhost:9004]: http://localhost:9004
[localhost:9004/index.html]: http://localhost:9004/index.html
[localhost:9411]: http://localhost:9411
[opentelemetry_module.conf]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/blob/715bab89e061b23ad95856d5a50e72f3ac9a42cb/instrumentation/otel-webserver-module/opentelemetry_module.conf?from_branch=main
[opentelemetry module for apache http server]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/tree/5009fb7c0428ab7e3c18dd8eb283482ac77de932/instrumentation/otel-webserver-module?from_branch=main

---

## 总结

**关键结论**

- CentOS 上 Apache HTTP Server 的默认着陆页会显示"Testing 123..."，如下所示
- 现在，访问 [localhost:9004/index.html][]。你应该看到类似这样的内容
- mod_php5.c_handler 消耗了约 1 秒，这构成了请求整体耗时的一部分

**行文脉络**

- OpenTelemetry 模块入门
- 模块级细节有何裨益？
- 在目标系统中安装 OpenTelemetry 模块

*（本段由正文结构与核心要点自动整理。）*
