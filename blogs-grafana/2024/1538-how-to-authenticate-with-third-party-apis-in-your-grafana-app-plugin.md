# 如何在 Grafana 应用插件中与第三方 API 完成认证

> 原文标题：How to authenticate with third-party APIs in your Grafana app plugin
> 原文链接：https://grafana.com/blog/how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin/
> 发布日期：2024-07-26

---


## 核心要点

- 1. 传输中（In transit）：确保始终使用 HTTPS，以保证通信安全
- 2. 静止时（At rest）：使用 Grafana 的 SecureJsonData 插件配置来安全存储 API key 等敏感数据
- 3. 最小化可见范围：利用 Grafana 插件架构中的 Resources 特性作为访问第三方 API 请求的中介
- 要避免这些风险，就必须为 API 凭证实施健壮的安全措施，并确保与第三方服务之间的通信是加密的
- Grafana 提供了一种机制，可以在插件配置中用安全 JSON 数据字段存储 API key 或密码等敏感信息

## 导读

无论是用于 synthetics 监控、大语言模型，还是其他用例，Grafana 应用插件都是增强整体 Grafana 体验的绝佳方式。这些自定义体验所需的数据可以来自各种来源，包括嵌套的数据源。不过，它们也可能来自第三方 API——而这类 API 通常需要认证才能访问。（全文分 3 个小节展开。）

---

本篇博文将一步一步说明：在开发 Grafana 应用插件时，如何安全地对第三方 API 完成认证。读完之后你将理解如何安全地处理认证，确保在与第三方 API 交互的全过程中敏感凭证都受到保护。

*说明：对刚接触 Grafana 的读者来说，在继续阅读本文之前，先了解我们的面板插件、数据源插件与应用插件之间的区别可能会有帮助。每种插件类型在 Grafana 生态中都有各自独特的用途与不同的能力。你可以在我们的*[开发者文档](https://grafana.com/developers/plugin-tools/key-concepts/plugin-types-usage?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text)*中找到各类型的详细概览。*

## 为什么需要与第三方 API 做安全认证

在集成第三方 API 时，保障连接安全、使用认证凭证来防止敏感数据被未授权访问至关重要。认证处理不当会让你面临多种风险，包括凭证泄露、中间人攻击、重放攻击、身份冒用与合规违规。举例来说，如果你把 API 认证凭证以明文直接存在前端组件里，然后用它们去调用第三方 API，就可能发生这些情况。

要避免这些风险，就必须为 API 凭证实施健壮的安全措施，并确保与第三方服务之间的通信是加密的。

## Grafana 应用插件中的安全 API 认证

虽然下面的步骤帮助你在 Grafana 应用插件内安全地对第三方 API 完成认证，但它们同样适用于后端数据源插件。

有几条最佳实践可以确保凭证被安全处理、插件不会在传输中或静止状态下暴露敏感信息：

1. **传输中（In transit）**：确保始终使用 HTTPS，以保证通信安全。
2. **静止时（At rest）**：使用 [Grafana 的 SecureJsonData](https://grafana.com/developers/plugin-tools/create-a-plugin/extend-a-plugin/add-authentication-for-data-source-plugins?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text#store-configuration-in-securejsondata) 插件配置来安全存储 API key 等敏感数据。
3. **最小化可见范围**：利用 Grafana 插件架构中的 [Resources 特性](https://grafana.com/developers/plugin-tools/key-concepts/backend-plugins/?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text#resources)作为访问第三方 API 请求的中介。这样前端就能安全地取到数据，而无需把凭证暴露给客户端。

### 处理 API key

Grafana 提供了一种机制，可以在插件配置中用安全 JSON 数据字段存储 API key 或密码等敏感信息。这些凭证是加密的，只能在服务端访问，从而确保它们不会暴露在浏览器中。

用 [Create Plugin CLI 工具](https://grafana.com/developers/plugin-tools/?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text#quick-start)初始化 Grafana 应用插件时，插件源码中会包含一个配置页面，其中带有存储安全凭证的示例。它位于 `src/components/AppConfig/AppConfig.tsx` 文件中。

你会看到有两项数据作为插件配置的一部分被存储：`apiUrl` 与 `apiKey`。

在配置页面的源码里，你会发现 **Submit** 按钮有一个 `onClick` 处理器，它调用 `updatePluginAndReload` 函数，如下所示：

```javascript
updatePluginAndReload(plugin.meta.id, {
                enabled,
                pinned,
                jsonData: {
                  apiUrl: state.apiUrl,
                },
                secureJsonData: state.isApiKeySet
                  ? undefined
                  : {
                      apiKey: state.apiKey,
                    },
              })
```

这次对 `updatePluginAndReload` 函数的调用会把用户在配置表单中的输入保存到插件的配置设置中。`apiUrl` 以普通 JSON 数据存储，而 `apiKey` 以安全 JSON 数据存储。这意味着应用插件的前端无法取到 `apiKey` 的原始值，因此它只能被插件的后端部分使用。这确保了你的 API 凭证保持私密与安全。

请记得运行你的开发用 Grafana 实例，并进入应用插件的配置页面，用你的第三方 API 凭证正确更新配置。

另外，出于开发目的，你可能想通过 `provisioning/plugins/app.yaml` 文件为插件配置填入默认值，如下所示。这会在每次 Docker 容器重启时，把插件配置的默认值设为该文件中填写的值。

如前所述，务必使用 HTTPS 来建立到你的 API 的安全连接。

### 创建一个 Resources 端点来调用第三方 API

Grafana 插件可以利用 Resources 功能让前端从插件后端获取任意数据。通过 Resources 端点暴露什么完全由你作为开发者决定，但在本例中，我们将用一个 Resources 端点从需要认证的第三方 API 获取数据。

应用插件中的 Resources 端点配置在 `pkg/plugin/resources.go` 文件里。该文件里有一个 `registerRoutes` 函数，定义了应用插件中可用的 Resources 端点。

要注册一个新端点，在 `registerRoutes` 函数中定义它即可，如下所示：

```go
func (a *App) registerRoutes(mux *http.ServeMux) {
    mux.HandleFunc("/ping", a.handlePing)
    mux.HandleFunc("/echo", a.handleEcho)
    mux.HandleFunc("/my-new-endpoint", a.handleMyNewEndpoint) // Newly registered endpoint
}
```

上面我们定义了一个新的 Resources 端点，前端可以通过插件的 Resources 路径访问它——例如 `/api/plugins/<your-plugin-id>/resources/my-new-endpoint`。

这个新端点被配置为由新函数 `a.handleMyNewEndpoint` 处理。我们必须实现这个函数（它是一个标准的 Go HTTP handler），以便在端点被调用时向前端返回数据。

下面看一个示例实现：它从插件配置中取得 API URL 与 API key，然后向第三方 API 发起一次带认证的 HTTP 请求，再把数据返回给客户端。

```go
func (a *App) handleMyNewEndpoint(w http.ResponseWriter, req *http.Request) {
    // Only allow HTTP GET calls
    if req.Method != http.MethodGet {
     http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
     return
    }

    // Get the Plugin context
    pCtx := httpadapter.PluginConfigFromContext(req.Context())

    // Get the API Key from the plugin’s secure JSON configuration data
    apiKey, exists := pCtx.AppInstanceSettings.DecryptedSecureJSONData["apiKey"]
    if !exists {
    http.Error(w, err.Error(), http.StatusInternalServerError)
    return
    }

    // Get the API URL from the plugin’s standard JSON configuration data
    var config pluginConfig
    if err := json.Unmarshal(pCtx.AppInstanceSettings.JSONData, &config); err != nil {
    http.Error(w, err.Error(), http.StatusInternalServerError)
    return
    }

    if config.ApiUrl == "" {
     return nil, errors.New("no api url configured")
    }

    // Define the full API endpoint to call (in this instance the /profile endpoint of the third-party API)
    apiUrl := fmt.Sprintf("%s/profile", config.ApiUrl)

    // Create a new HTTP request to the API
    client := &http.Client{}
    apiReq, err := http.NewRequest("GET", apiUrl, nil)
    if err != nil {
    http.Error(w, err.Error(), http.StatusInternalServerError)
    return
    }

    // Set the Authorization header using the API Key
    apiReq.Header.Set("Authorization", fmt.Sprintf("Bearer %s", apiKey))

    // Make the request
    apiResp, err := client.Do(apiReq)
    if err != nil {
    http.Error(w, err.Error(), http.StatusInternalServerError)
    return
    }
    defer apiResp.Body.Close()

    // Read the response body
    body, err := io.ReadAll(apiResp.Body)
    if err != nil {
    http.Error(w, err.Error(), http.StatusInternalServerError)
    return
    }

    // Write the response body as JSON for the caller to consume
    w.Header().Set("Content-Type", "application/json")
    w.Write(body)
}
```

上面的代码用插件配置调用需要认证的第三方 API 的 `/profile` 端点，并把数据返回给客户端。

请记住，要让这个新 Resources 端点生效，必须用 `mage -v build:linux` 命令重新构建插件的后端源码，然后用 Docker Compose 重启 Docker 容器。

### 从前端调用 Resources 端点

现在你的插件前端可以使用刚创建的 Resources 端点，从需要认证的第三方 API 获取数据了。

要调用 Resources 端点，使用 `getBackendSrv().fetch()` 函数，它属于 `@grafana/runtime` 包。我们还使用 `lastValueFrom` 函数，它由 `rxjs` 包提供。

示例如下：

```javascript
const response  = getBackendSrv().fetch({
  url: 'api/plugins/myorg-myplugin-app/resources/my-new-endpoint
});

const value = await lastValueFrom(response) as any;
console.log(value);
```

上面的代码会调用新的 Resources 端点，从响应中取值，并输出到浏览器的控制台。

## 如何进一步学习

按照上述步骤，你就能在 Grafana 应用插件中安全地对第三方 API 完成认证，确保集成不仅能干，而且安全。这种方法保护了敏感凭证，同时维护了数据流的完整性与安全性。

关于 Grafana 插件开发与 Resources API 的更多信息，请参考 [Grafana 开发者门户](https://grafana.com/developers/?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text)。此外，你也可以逛逛[我们的社区论坛](https://community.grafana.com/?pg=how-to-authenticate-with-third-party-apis-in-your-grafana-app-plugin&plcmt=in-text)，学习最佳实践并获得其他 Grafana 开发者的支持。

下图示意凭证如何留在服务端、前端只与 Resources 端点对话：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ 浏览器（前端）                                               │
  │   getBackendSrv().fetch('/api/plugins/<id>/resources/...')   │
  └───────────────────────────┬──────────────────────────────────┘
                              │  只传资源路径，不带 API key
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ Grafana 后端（插件后端插件进程）                             │
  │  ┌────────────────────────────────────────────────────────┐  │
  │  │ resources.go: registerRoutes → handleMyNewEndpoint     │  │
  │  │   ① DecryptedSecureJSONData["apiKey"]  ← SecureJsonData│  │
  │  │   ② JSONData → apiUrl                  ← 普通 JSON     │  │
  │  │   ③ Authorization: Bearer <apiKey>                     │  │
  │  └───────────────────────────┬────────────────────────────┘  │
  └──────────────────────────────┼───────────────────────────────┘
                                 │ HTTPS（必须）
                                 ▼
                    ┌────────────────────────────┐
                    │ 第三方 API                 │
                    │  /profile 等端点           │
                    └────────────────────────────┘

  关键点：apiKey 在 Grafana 后端解密使用，前端永远拿不到明文。
```

> 💡 **译注**：这套方案的安全边界完全建立在 **`secureJsonData` 只能由后端读取** 这一机制上。注意它和 `jsonData`（即文中的 `apiUrl`）的区别：后者以明文存库并可被前端读取，只适合放非敏感配置；前者加密存储，Grafana 只把解密后的值注入后端插件进程的 `DecryptedSecureJSONData`。也正因如此，前端绝不能直接 `fetch` 第三方 API——必须绕道 Resources 端点，让凭证留在服务端。这正是为什么「前端组件里直接写 API key」是明确的反面教材。

---

## 总结

**关键结论**

- 1. 传输中（In transit）：确保始终使用 HTTPS，以保证通信安全
- 2. 静止时（At rest）：使用 Grafana 的 SecureJsonData 插件配置来安全存储 API key 等敏感数据
- 3. 最小化可见范围：利用 Grafana 插件架构中的 Resources 特性作为访问第三方 API 请求的中介

**行文脉络**

- 为什么需要与第三方 API 做安全认证
- Grafana 应用插件中的安全 API 认证
- 如何进一步学习

*（本段由正文结构与核心要点自动整理。）*
