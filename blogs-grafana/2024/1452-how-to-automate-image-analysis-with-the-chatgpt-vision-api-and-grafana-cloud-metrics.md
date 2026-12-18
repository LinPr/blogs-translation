# 如何用 ChatGPT vision API 与 Grafana Cloud Metrics 自动化图像分析

> 原文标题：How to automate image analysis with the ChatGPT vision API and Grafana Cloud Metrics
> 原文链接：https://grafana.com/blog/how-to-automate-image-analysis-with-the-chatgpt-vision-api-and-grafana-cloud-metrics/
> 发布日期：2024-03-28

---


## 核心要点

- 要在一段较长时间内记录车辆匹配数，我们建议把这个程序设置为每 3–5 分钟执行一次，与摄像头画面的刷新频率相匹配
- 如果你有问题或卡住了，欢迎到我们的社区论坛求助，或者联系我们的支持团队，我们会很乐意帮忙
- 供你的 AI agent 比对用的示例输入图片
- OpenAI 的 ChatGPT 拥有非凡的能力：处理自然语言、对用户的 prompt 进行推理，并生成像人一样的对话回应
- 然而，俗话说「一图胜千言」—— 而 ChatGPT 理解和回答关于图片的问题的能力，或许是更了不起的成就

## 导读

OpenAI 的 ChatGPT 拥有非凡的能力：处理自然语言、对用户的 prompt 进行推理，并生成像人一样的对话回应。然而，俗话说「一图胜千言」—— 而 ChatGPT 理解和回答关于图片的问题的能力，或许是更了不起的成就。（全文分 1 个小节展开。）

---

本文会走一遍示例，演示如何用 ChatGPT 的视觉能力 —— 官方名称是 [GPT-4 with vision（即 GPT-4V）](https://platform.openai.com/docs/guides/vision) —— 识别图片中的物体，然后自动把结果作为指标画到 Grafana Cloud 里。在我们的示例中，会使用来自美国国家公园管理局（National Parks Service）的公开图片，但最终你可以把计算机视觉技术与 [Grafana Cloud Metrics](https://grafana.com/docs/grafana-cloud/send-data/metrics/?pg=blog&plcmt=body-txt) 用在你自己的独特场景里。

## 示例：统计进入黄石公园的车辆数

下面这个示例演示如何把图像分析的过程自动化 —— 这原本是一项耗时且需要人工完成的苦差事。基本上，我们将拥有一个「化身情报分析师的 AI agent」。

开始吧。

### 任务

我们想统计从北门（常被称为 Roosevelt Arch，罗斯福拱门）等待进入黄石国家公园的车辆数量。然后我们会把输出存成一条指标时间序列，这样就能在 Grafana Cloud 里用图表查看。

### 前置条件

- Ruby 的入门级编程能力
- [免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

### 提供的输入

- 供你的 AI agent 比对用的示例输入图片

  - [车辆 1](https://images.unsplash.com/photo-1616549972169-0a0d961c9905)
  - [车辆 2](https://images.unsplash.com/photo-1544601640-b256c49a192d)
- 一张会随时间刷新的待检图片

  - [黄石公园北门安全摄像头画面](https://www.nps.gov/webcams-yell/mammoth_arch.jpg)

### 过程

**Step 1：**初始化你的 OpenAI API 客户端。


```
@openai_client = OpenAI::Client.new(
  access_token: ENV["OPENAI_API_KEY"],
  organization_id: ENV["OPENAI_API_ORGANIZATION_ID"]
)
```

**Step 2：**准备你的 ChatGPT vision prompt。这些 prompt 告诉 ChatGPT 该如何处理所提供的图片。

注意我们提供了两张示例车辆的图片，希望 ChatGPT 去识别它们。第三张图来自黄石公园罗斯福拱门入口的安全摄像头。随着入口的新画面不断产生，第三张图每隔几分钟就会更新。最后，我们向 OpenAI 指定一个示例输出，它包含在一个机器可读的 JSON 对象里，键值结果为 `"matches"`。


```
system_context = "You are an expert image analyst capable of identifying patterns between images. You count a match when you find an object in the third image that looks like a car or truck from the first or second images. Only count a match if you're very confident a match exists."

user_messages = [
  { "type": "text", "text": "How many times does the object from the first or second       image appear in the third image? Be precise."},
  { "type": "image_url",
      "image_url": {
          "url": "https://images.unsplash.com/photo-1616549972169-0a0d961c9905",
        },
   },
  { "type": "image_url",
      "image_url": {
         "url": "https://images.unsplash.com/photo-1544601640-b256c49a192d",
   },
      },
      { "type": "image_url",
        "image_url": {
          "url": "https://www.nps.gov/webcams-yell/mammoth_arch.jpg",
        },
      }
    ]

example_output = '
  Example response object:
  {
    "matches": integer,
  }
'
```

**Step 3：**调用 ChatGPT vision API：`gpt-4-vision-preview`。


```
begin
  response = @openai_client.chat(
    parameters: {
      model: "gpt-4-vision-preview",
        messages: [
          { role: "system", content: system_context },
          { role: "system", content: example_output },
          { role: "user", content: user_messages }
          ],
        temperature: 0.4,
        max_tokens: 100
    })
rescue => err
      logger.fatal(err)
      return
else
  logger.info("OpenAI API response received and successfully processed")
  logger.info("Response:\n#{response}")
end
```

**Step 4：**保存来自 OpenAI 的响应，它应该是一个带单个键值对的 JSON 对象，例如 { `“matches”: integer` }。务必查看示例 prompt 的输入图片，以核实 ChatGPT 结果的准确性。


```
hash_results = {}
hash_results = JSON.parse(response.dig("choices", 0, "message", "content"))
```

**Step 5：**把 OpenAI 对示例图片的检查所得的 matches 结果推送到 Grafana Cloud Metrics。

我们用下面的 [Influx Line Protocol](https://grafana.com/docs/grafana-cloud/send-data/metrics/metrics-influxdb/push-from-telegraf/?pg=blog&plcmt=body-txt/#pushing-from-applications-directly) 格式一次写一条指标，Grafana Cloud 的后端会把它翻译成 Prometheus 指标。注意我们给出了指标名与 label 的约定，这样你就可以从这单个示例扩展出去，在同一张图里跟踪多个入口的指标。你可以在 Grafana Cloud 门户里找到 endpoint URL 以及所需的指标写入凭据。


```
#
# Save metric in the Influx Line Protocol format
#
metrics_payload = "nps_entrance,park=yellowstone vehicles=#{hash_results['matches']}"

#
# Push metric to Grafana Cloud using the Influx Line Protocol
#
begin
  uri = URI.parse(ENV['GRAFANA_CLOUD_METRICS_INFLUX_PROXY_ENDPOINT'])
  response = Net::HTTP.start(uri.host, uri.port, use_ssl: true) do |client|
    request                  = Net::HTTP::Post.new(uri.path)
    request.body             = metrics_payload
    request["Authorization"] = "Basic #{@grafana_base64_encoded_auth_token}"
    request["Content-Type"]  = "text/plain"
    client.request(request)
  end
rescue => err
   logger.fatal(err)
  return
else
  logger.info 'Grafana Cloud response:'
  logger.info response.code
  logger.info ''
 return
end
```

**Step 6：**访问你的 Grafana Cloud 实例，把这些指标随时间的变化画出来。我们建议先从 [Explore 页面](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)开始，然后从下拉列表里选择那条示例指标。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

要在一段较长时间内记录车辆匹配数，我们建议把这个程序设置为每 3–5 分钟执行一次，与摄像头画面的刷新频率相匹配。

就这样！想拿到这个示例的完整可运行代码 —— 使用 ChatGPT 视觉能力与 Grafana Cloud Metrics —— 请访问下面这个 [GitHub Gist](https://gist.github.com/jmarbach/a3acab424770c7fba5a5696ef81faaf1)。如果你想再进一步，监控你的 OpenAI 脚本的成本与资源占用，可以看看我们的 [OpenAI 集成](https://grafana.com/blog/2023/11/02/monitor-your-openai-usage-with-grafana-cloud/?pg=how-to-automate-image-analysis-with-the-chatgpt-vision-api-and-grafana-cloud-metrics&plcmt=in-text)。

下图把这条「图片 → 指标」的链路画出来：

```
   Yellowstone 摄像头（每几分钟刷新）
              │
              │  1. 下载当前帧
              ▼
   ┌───────────────────────────┐
   │ Ruby 脚本（每 3–5 分钟跑）  │
   │                            │
   │  2. 与两张示例车辆图一起    │
   │     发给 gpt-4-vision-      │
   │     preview                │
   │  3. 解析 {"matches": N}     │
   └─────────────┬─────────────┘
                 │  4. Influx Line Protocol
                 │     nps_entrance,park=yellowstone vehicles=N
                 ▼
   ┌────────────────────────────────────┐
   │ Grafana Cloud Metrics（Influx 代理） │
   │   转换为 Prometheus 指标            │
   └─────────────┬──────────────────────┘
                 │  5. PromQL 查询
                 ▼
   ┌───────────────────────────┐
   │ Grafana Explore / 仪表盘   │
   └───────────────────────────┘
```

注意 AI 在链路里只承担「看图数数」这一件事，输出被强制成机器可读的 JSON —— 这是把 LLM 接进监控管道的通用做法：**不信任模型的自然语言，只信任约定好的结构化字段**。

> 💡 **译注**：几个易踩的点。第一，`gpt-4-vision-preview` 是临时模型名，OpenAI 后来把它并入 `gpt-4o` 系列，脚本照抄会报模型不存在。第二，`temperature: 0.4` 对计数任务偏高 —— temperature 越低输出越确定，但**即使设为 0，视觉模型给出的计数也不保证可复现**，同一张图多次调用可能给出不同数字，所以这类指标适合看趋势而不是当作精确计数。第三，写进 Influx Line Protocol 的 `nps_entrance,park=yellowstone vehicles=N` 里，逗号前是指标名、逗号后是 label，`vehicles` 是字段名；Grafana Cloud 的 Influx 代理会把它转成 `nps_entrance{ park="yellowstone" }` 这样的 Prometheus 指标。第四，认证用的是 Basic auth，但传的是 base64 后的 `user:token`，与 Influx 协议本身无关。

如果你有问题或卡住了，欢迎到我们的[社区论坛](https://community.grafana.com/?pg=how-to-automate-image-analysis-with-the-chatgpt-vision-api-and-grafana-cloud-metrics&plcmt=in-text)求助，或者[联系我们的支持团队](https://grafana.com/auth/sign-in?pg=how-to-automate-image-analysis-with-the-chatgpt-vision-api-and-grafana-cloud-metrics&plcmt=in-text)，我们会很乐意帮忙。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 要在一段较长时间内记录车辆匹配数，我们建议把这个程序设置为每 3–5 分钟执行一次，与摄像头画面的刷新频率相匹配
- 如果你有问题或卡住了，欢迎到我们的社区论坛求助，或者联系我们的支持团队，我们会很乐意帮忙
- 供你的 AI agent 比对用的示例输入图片

**行文脉络**

- 示例：统计进入黄石公园的车辆数

*（本段由正文结构与核心要点自动整理。）*
