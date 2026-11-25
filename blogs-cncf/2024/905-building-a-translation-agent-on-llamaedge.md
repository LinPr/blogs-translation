# 在 LlamaEdge 上构建一个翻译 Agent

> 原文标题：Building a translation agent on LlamaEdge
> 原文链接：https://www.cncf.io/blog/2024/08/26/building-a-translation-agent-on-llamaedge/
> 发布日期：2024-08-26

---

## 核心要点

- Andrew Ng 的 agentic translation 思路——让多个小模型分工协作——在 **LlamaEdge + WasmEdge 0.13.5** 上可直接落地：整个 agent 只依赖一个 OpenAI 兼容接口，默认指向 `http://localhost:8080/v1`。
- 换模型不需要改 agent 代码，只需替换服务端 `--nn-preload` 加载的 GGUF 文件并改 `--prompt-template`，文中依次试了 **Llama-3-8B**、**Gemma-2-9B**、**Phi-3-medium-128k** 三个模型。
- 上下文窗口是硬约束：agent 要求全文塞进上下文，Llama-3-8B 与 Gemma-2-9B 都用 `--ctx-size 4096`，只能处理短文；Phi-3-medium-128k 用 `--ctx-size 128000`，可译整本书长度的中文文章。
- 质量对比结论：**Gemma-2-9B** 语言最自然、适合正式且带历史文化层次的文本；**Llama-3-8B** 事实基本准确但语言生硬，还会丢小节标题、遗留未译段落；**Phi-3 128k** 长文一致性最好，但会把「文华殿」误译成「又名紫禁城」。
- 最终产物是**单个可分发应用**：推理运行时是 `.wasm` 二进制，跨主流 CPU 与 GPU 设备运行，适合把带模型的翻译应用直接发到边缘设备。

## 导读

把一句话丢给 ChatGPT 翻译，和把一本书翻译好，是两件不同的事——后者需要拆段、保证术语一致、还要在目标语言里读起来自然。Andrew Ng 的 translation-agent 用「多智能体接力」的思路解决这个问题：让小模型分别负责初译、反思、改进，效果超过单个大模型。这篇 Second State 的文章把该 agent 跑在 LlamaEdge 上，用三个不同规模的本地模型（Llama-3-8B、Gemma-2-9B、Phi-3-medium-128k）做同一件翻译任务，并把质量差异如实写了出来。读完你能拿到一套可复现的本地部署命令，也能判断「本地小模型翻译」目前能到什么水准、在什么边界的文本上会翻车。

---

Andrew Ng 教授的 [agentic translation](https://www.linkedin.com/posts/andrewyng_github-andrewyngtranslation-agent-activity-7206347897938866176-5tDJ/) 是一个很好的示范：如何协调多个 LLM「agent」共同完成单一任务。它让多个较小的模型（比如 Llama-3 或 Gemma-2）协同工作，产出比单个大模型（比如 ChatGPT）更好的结果。

这个[翻译 agent](https://github.com/andrewyng/translation-agent) 非常适合跑在 [LlamaEdge](https://github.com/LlamaEdge/LlamaEdge) 上。LlamaEdge 为多种模型和硬件加速器提供了[轻量](https://llamaedge.com/docs/llamaedge_vs_python)、[可嵌入](https://llamaedge.com/docs/llamaedge_vs_ollama)、[可移植](https://llamaedge.com/docs/llamaedge_vs_llamacpp)、且[原生支持 Docker](https://github.com/LlamaEdge/LlamaEdge/blob/main/docker/README.md) 的 AI 运行时。借助 LlamaEdge，你可以构建并分发内置了 LLM 与 prompt 的翻译应用，并让它们跑在边缘设备上。

下图是这套组合的调用栈：

{{< figure src="/images/posts/cncf/905-building-a-translation-agent-on-llamaedge/01-stack.svg"
    caption="agent 只依赖 OpenAI 兼容接口，换模型只需替换服务端加载的 GGUF 与 prompt-template，agent 代码不用动。" >}}

> 💡 **译注**：这里的「换模型只换服务端」之所以成立，是因为 translation-agent 走的是 OpenAI 的 `/v1/chat/completions` 协议，而 LlamaEdge 的 `llama-api-server` 实现了同一套接口。agent 侧只认 `OPENAI_BASE_URL` 与模型名字符串，因此模型规模、量化方式、跑在 CPU 还是 GPU 上，对上层都是透明的——这正是把「模型」和「应用」解耦的价值。

## LLM 翻译 Agent 简介

这个 LLM 翻译 Agent 的目标是让跨语言翻译既准确又高效。它使用开源 LLM 提供高质量译文，你可以用自己的微调模型，也可以用 Hugging Face 上的任意模型，比如 Meta 的 Llama 3。

> 关于启动与运行该 agent 的详细命令，请参阅 [GitHub – Second State/translation-agent](https://github.com/second-state/translation-agent/blob/use_llamaedge/step-by-step-use-LocalAI.md)。

先克隆 Translation Agent：

```
git clone https://github.com/second-state/translation-agent.git
    
cd translation-agent
git checkout use_llamaedge
```

接下来，我们在本地分别运行 Llama-3-8B、Gemma-2-9B 和 Phi-3-medium-128k，并在它们之上跑我们的 Translation Agent，以展示各自的翻译质量。我们用一个简单的翻译任务来对比它们的翻译能力。要在主流 GPU 与 CPU 平台上运行这些模型，需要先安装 [WasmEdge](https://github.com/WasmEdge/WasmEdge) 和 [LlamaEdge API server](https://github.com/LlamaEdge/LlamaEdge)。

```
curl -sSf https://raw.githubusercontent.com/WasmEdge/WasmEdge/master/utils/install_v2.sh | bash -s -- -v 0.13.5

curl -LO https://github.com/LlamaEdge/LlamaEdge/releases/latest/download/llama-api-server.wasm
```

此外还需要以下配置与前置条件才能运行 agent 应用：

```
export OPENAI_BASE_URL="http://localhost:8080/v1"
export PYTHONPATH=${PWD}/src
export OPENAI_API_KEY="LLAMAEDGE"

pip install python-dotenv
pip install openai tiktoken icecream langchain_text_splitters
```

## Demo 1：用 Llama-3-8B 运行翻译 Agent

先拿 Meta AI 那款很流行的 Llama-3 来跑翻译 agent。我们选最小的 8b 版本做演示。翻译任务是中译英，[源文本](https://hackmd.io/tdLiVR3TSc-8eVg_E-j9QA?view#Source-text)是一段中文短文，简要介绍中国古代皇家宫殿紫禁城。

### 步骤 1.1：在自己的设备上运行 Llama-3-8B

> 详细步骤见：[Run Llama-3-8B on your own device](https://www.secondstate.io/articles/llama-3-8b/#run-llama-3-8b-on-your-own-device)

下载 Llama-3-8B 模型的 GGUF 文件。模型体积为 5.73 GB，下载可能要等一会儿。

```
curl -LO https://huggingface.co/second-state/Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q5_K_M.gguf
```

然后用下面的命令为该模型启动一个 API server：

```
wasmedge --dir .:. --nn-preload default:GGML:AUTO:Meta-Llama-3-8B-Instruct-Q5_K_M.gguf \
  llama-api-server.wasm \
  --prompt-template llama-3-chat \
  --ctx-size 4096 \
  --model-name llama-3-8b
```

### 步骤 1.2：在 Llama-3-8B 之上运行 Translation Agent

在克隆下来的 agent 仓库里找到 `examples/example_script.py`，读一下代码。它告诉 agent 去哪里找你的文档、以及如何翻译。把模型名改成你正在用的那个，这里用的是 `llama-3-8b`；同时改成你想要的源语言与目标语言（这里源语言填 `Chinese`，目标语言填 `English`）。

```
import os
import translation_agent as ta
        
if __name__ == "__main__":
    source_lang, target_lang, country = "Chinese", "English", "Britain"
    
    relative_path = "sample-texts/forbiddencity.txt"
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    full_path = os.path.join(script_dir, relative_path)
    
    with open(full_path, encoding="utf-8") as file:
        source_text = file.read()
    
    print(f"Source text:\n\n{source_text}\n------------\n")
    
    translation = ta.translate(
            source_lang=source_lang,
            target_lang=target_lang,
            source_text=source_text,
            country=country,
            model="llama-3-8b",
    )
    
    print(f"Translation:\n\n{translation}")
```

接着，在克隆下来的仓库里能找到 `examples/sample-texts` 目录。把你要翻译的文件放进这个目录，并记下它的路径。这里我们把源文本命名为 `forbiddencity.txt`，所以文档的相对路径就是 `sample-texts/forbiddencity.txt`。

运行下面的命令，把文本文件翻成英文：

```
cd examples
python example_script.py
```

等几分钟，终端屏幕上就会出现[完整的译文](https://hackmd.io/tdLiVR3TSc-8eVg_E-j9QA?view#English-Translation-by-Llama-3-8B)。

## Demo 2：用 Gemma-2-9B 运行翻译 Agent

在 LlamaEdge 上跑 Translation Agent 的好处是：用户可以为不同的 agent 任务挑选并嵌入不同的 LLM。为了说明这一点，我们现在把翻译 agent 的模型从 Llama-3-8b 换成 Google 的 Gemma-2-9b——体量相近，但在许多语言相关基准上得分更高。

翻译任务与之前相同。[源文本](https://hackmd.io/tdLiVR3TSc-8eVg_E-j9QA?view#Source-text)是中文短文，简要介绍紫禁城这座古代皇家宫殿，目标是译成英文。

### 步骤 2.1：在自己的设备上运行 Gemma-2-9B

> 详细步骤见：[Run Gemma-2-9B on your own device](https://www.secondstate.io/articles/gemma-2-9b/)

下载 [Gemma-2-9B-it 的 GGUF 文件](https://huggingface.co/second-state/gemma-2-9b-it-GGUF)。模型体积 6.40 GB，下载可能要等一会儿。

```
curl -LO https://huggingface.co/second-state/gemma-2-9b-it-GGUF/resolve/main/gemma-2-9b-it-Q5_K_M.gguf
```

为模型启动 API server：

```
wasmedge --dir .:. --nn-preload default:GGML:AUTO:gemma-2-9b-it-Q5_K_M.gguf \
  llama-api-server.wasm \
  --prompt-template gemma-instruct \
  --ctx-size 4096 \
  --model-name gemma-2-9b
```

### 步骤 2.2：在 Gemma-2-9B 之上运行 Translation Agent

在克隆下来的 agent 仓库里找到 `examples/example_script.py`，读一下代码。它告诉 agent 去哪里找你的文档、以及如何翻译。把模型名改成你正在用的那个，这里用的是 `gemma-2-9b`；同时改成你想要的源语言与目标语言（这里源语言填 `Chinese`，目标语言填 `English`）。

```
import os  
import translation_agent as ta  
    
if __name__ == "__main__":
    source_lang, target_lang, country = "Chinese", "English", "Britain"
    
    relative_path = "sample-texts/forbiddencity.txt"
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    full_path = os.path.join(script_dir, relative_path)
    
    with open(full_path, encoding="utf-8") as file:
        source_text = file.read()
    
    print(f"Source text:\n\n{source_text}\n------------\n")
    
    translation = ta.translate(
            source_lang=source_lang,
            target_lang=target_lang,
            source_text=source_text,
            country=country,
            model="gemma-2-9b",
    )
    
    print(f"Translation:\n\n{translation}")
```

接着，在克隆下来的仓库里能找到 `examples/sample-texts` 目录。把你要翻译的文件放进这个目录，并记下它的路径。这里我们把源文本命名为 `forbiddencity.txt`，所以文档的相对路径就是 `sample-texts/forbiddencity.txt`。

运行下面的命令，把文本文件翻成英文：

```
cd examples    
python example_script.py
```

英文译文可以在[这里](https://hackmd.io/tdLiVR3TSc-8eVg_E-j9QA?view#English-Translation-by-Gemma-2-9B)查看。

## Demo 3：用长上下文的 Phi-3-Medium 运行翻译 Agent

Llama-3 与 Gemma-2 都是不错的 LLM，但它们的上下文窗口相对较小。agent 要求全部文本都能塞进 LLM 的上下文窗口，这就限制了它可翻译文章的篇幅。要解决这个问题，可以选一个上下文窗口很大的开源 LLM。这个 demo 里我们选 Microsoft 的 Phi-3-medium-128k，它有高达 128k 的上下文窗口（超过十万词，相当于好几本书的长度）。

两种窗口档位对应的可翻译范围差别很大：

{{< figure src="/images/posts/cncf/905-building-a-translation-agent-on-llamaedge/02-context-window.svg"
    caption="上下文窗口是可翻译文本长度的硬上限：4k 窗口只能处理短文，128k 窗口才能容纳整本书级别的文本。" >}}

我们拿[一篇介绍紫禁城与凡尔赛宫合作的长篇中文文章](https://hackmd.io/vuFYZTVsQZyKmkeQ3ThZQw?view#Source-text)，喂给由本地 Phi-3-medium-128k 驱动的 Translation Agent。

### 步骤 3.1：在自己的设备上运行 Phi-3-medium-128k

> 详细步骤见：[Getting Started with Phi-3-mini-128k](https://www.secondstate.io/articles/phi-3-mini-128k/)。

下载 [Phi-3-Medium-128k 的 GGUF 文件](https://huggingface.co/second-state/Phi-3-medium-128k-instruct-GGUF)。

```
curl -LO https://huggingface.co/second-state/Phi-3-medium-128k-instruct-GGUF/resolve/main/Phi-3-medium-128k-instruct-Q5_K_M.gguf
```

运行下面的命令，为该模型启动一个上下文窗口为 128k 的 API server：

```
wasmedge --dir .:. --nn-preload default:GGML:AUTO:Phi-3-medium-128k-instruct-Q5_K_M.gguf \
  llama-api-server.wasm \
  --prompt-template phi-3-chat \
  --ctx-size 128000 \
  --model-name phi-3-medium-128k
```

### 步骤 3.2：克隆并在 Phi-3-medium-128k 之上运行 Translation Agent

在克隆下来的 agent 仓库里找到 `examples/example_script.py`，读一下代码。它告诉 agent 去哪里找你的文档、以及如何翻译。把模型名改成你正在用的那个，这里用的是 `phi-3-medium-128k`；同时改成你想要的源语言与目标语言（这里源语言填 `Chinese`，目标语言填 `English`）。

```
import os  
import translation_agent as ta  
    
if __name__ == "__main__":
    source_lang, target_lang, country = "Chinese", "English", "Britain"
    
    relative_path = "sample-texts/long_article.txt"
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    full_path = os.path.join(script_dir, relative_path)
    
    with open(full_path, encoding="utf-8") as file:
        source_text = file.read()
    
    print(f"Source text:\n\n{source_text}\n------------\n")
    
    translation = ta.translate(
            source_lang=source_lang,
            target_lang=target_lang,
            source_text=source_text,
            country=country,
            model="phi-3-medium-128k",
    )
    
    print(f"Translation:\n\n{translation}")
```

接着，在克隆下来的仓库里能找到 `examples/sample-texts` 目录。把你要翻译的文件放进这个目录，并记下它的路径。这里我们把源文本命名为 `long_article.txt`，所以文档的相对路径就是 `sample-texts/long_article.txt`。

```
cd examples
python example_script.py
```

[翻译结果相当惊艳](https://hackmd.io/vuFYZTVsQZyKmkeQ3ThZQw?view#Source-text)，译文高保真地捕捉到了原文的细微差别与语境。

## 翻译质量评估

Llama-3-8B、Gemma-2-9B 和 Phi-3-medium 这三个模型，在把复杂的历史文化内容从中文翻成英文时表现出不同水平。

Llama-3-8B 的译文有效传达了事实内容，但语言时而生硬，可能说明它采取的是一种直译路线，没能完全适配习惯表达。它没有保留原文的小节标题与格式，还留下了一些段落未翻译。

与之相对，Gemma-2-9B 的译文相当准确，保住了这篇紫禁城简介的原意。它的英文流畅自然，显示出对源语言与目标语言语法结构的成熟把握。用词与句式的选择体现出很高的语言造诣，说明它可能很适合翻译正式的、带历史细节的文本。

Phi-3-medium-128k 能翻译整本书长度的中英文文本。它在处理大量复杂内容时表现稳健，显示出较先进的内存管理与上下文感知能力。即便文本长度显著增加，翻译质量依然保持一致，这说明 Phi 适用于需要大篇幅、细致翻译的项目。但它也会犯一些具体错误，比如在第一段里把「文华殿」误当成「又名紫禁城」。

总体来看，每个模型各有长处：Gemma-2-9B 胜在语言的精致度，Phi-3-medium-128k 胜在驾驭长文本的能力。

## 结论

[LlamaEdge](https://github.com/LlamaEdge/LlamaEdge) 提供了一条简便途径，把不同的开源 LLM 嵌入你的 agent 应用，充分利用它们针对特定任务微调出来的能力。最终应用可以被打包成单个程序分发，在主流 CPU 与 GPU 设备上运行。

---

## 总结

- **架构上只有一个接口**：agent 走 OpenAI 的 `/v1` 协议，服务端由 `llama-api-server.wasm` 提供，模型通过 `--nn-preload` 与 `--prompt-template` 指定，所以「换模型」等价于「换 GGUF + 换 prompt 模板」。
- **上下文窗口是第一约束**：Llama-3-8B 与 Gemma-2-9B 的 `--ctx-size 4096` 决定了它们只能译短文；要处理长文必须先换 128k 窗口的模型，这是选型时最先要确认的参数。
- **同等体量下质量差异明显**：Gemma-2-9B（6.40 GB）在语言自然度与历史文化文本的适配性上明显优于 Llama-3-8B（5.73 GB），说明参数量相近时训练数据的语言覆盖面比规模更关键。
- **长上下文不等于不出错**：Phi-3-medium-128k 在长文一致性上最好，却出现了把「文华殿」误译成「又名紫禁城」这类实体错误——这类错误靠加大窗口解决不了，需要术语表或后校验环节兜底。
- **容易踩的坑**：agent 要求全文塞进上下文，超长文本必须自行分块（仓库里用 `langchain_text_splitters`），否则会在切分处丢失上下文；另外三个 demo 的脚本除了 `model` 与文件路径几乎完全相同，复制时容易忘记同步修改。
- **为什么值得关注**：推理运行时是单个 `.wasm` 文件，模型与 prompt 可一起打包，这让「把翻译能力发到边缘设备或离线环境」成为可行的分发形态，而不是必须依赖云端 API。

一句话概括：LlamaEdge 把「选模型」变成配置项，而真正决定翻译体验的仍是上下文窗口与模型的语言训练质量。
