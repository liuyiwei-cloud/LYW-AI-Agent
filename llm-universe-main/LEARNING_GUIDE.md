# LLM Universe 学习指南：从零到构建你的第一个 RAG 应用

> 本指南基于对 `datawhalechina/llm-universe` 项目的深度代码扫描和文档分析生成。
> 项目路径：`D:\GitHub\llm-universe-main`

---

## 一、项目全局总结

### 1.1 这个项目讲了什么？

**一句话概括**：这是一个面向零基础开发者的「大模型应用开发」实战教程，手把手教你用 LangChain 框架 + 大模型 API + 向量数据库，搭建一个属于自己的**个人知识库问答助手**（RAG 应用）。

RAG（Retrieval Augmented Generation，检索增强生成）的核心思路是：**先从知识库里检索出与用户问题相关的内容，再把这些内容喂给大模型，让大模型基于检索到的内容来回答问题**。这样做的好处是：大模型不会瞎编（减少"幻觉"），且回答有据可查。

### 1.2 核心知识模块一览

| 章节 | 模块名称 | 关键技术 | 核心解决的问题 |
|:---:|---------|---------|--------------|
| C1 | LLM 基础与认知 | LLM 概念、RAG 原理、LangChain 框架 | "大模型是什么？怎么开发应用？" |
| C2 | LLM API 调用 | OpenAI / 文心 / 星火 / 智谱 GLM API | "如何用代码调用大模型？" |
| C3 | 知识库搭建 | Embedding 向量化、数据清洗切片、Chroma | "如何把文档变成可检索的向量？" |
| C4 | 构建 RAG 应用 | LangChain 检索链、Streamlit Web 部署 | "如何把 LLM + 知识库串成完整应用？" |
| C5 | 评估与优化 | Bad Case 分析、量化评估、Prompt 调优 | "如何让应用越用越准？" |
| C7 | 高级 RAG 技巧（进阶中） | 多类型文档处理、分块优化、混合检索 | "如何把 RAG 做到生产级？" |

### 1.3 项目目录结构

```
llm-universe-main/
├── .env                     # API 密钥配置文件（需自行填写）
├── requirements.txt         # Python 依赖清单
├── README.md                # 项目说明
├── notebook/                # 学习核心：Jupyter Notebook 源码
│   ├── C1 大型语言模型 LLM 介绍/
│   ├── C2 使用 LLM API 开发应用/
│   ├── C3 搭建知识库/
│   ├── C4 构建 RAG 应用/
│   ├── C5 系统评估与优化/
│   └── C7 高级 RAG 技巧/
├── docs/                    # Markdown 文档（在线阅读版）
├── data_base/               # 知识库源文件 + 向量数据库
│   ├── knowledge_db/        # 知识库原始文档（PDF、MD、JSON 等）
│   └── vector_db/chroma/    # Chroma 向量数据库持久化文件
└── figures/                 # 文档配图
```

---

## 二、循序渐进的学习路径

上面的路线图展示了五个阶段的先后顺序，下面详细解释每个阶段学什么、以及为什么这样排序。

### 第一阶段：LLM 基础认知与环境搭建（C1）

**学什么**：大模型的基本概念（什么是 LLM、什么是 Transformer、Scaling Law）、RAG 的核心原理、LangChain 框架的作用、以及本地开发环境搭建。

**关键文件**：`notebook/C1 大型语言模型 LLM 介绍/C1.md`

**为什么先学这个**：在动手写代码之前，你需要知道"大模型应用"的全貌。C1 中有一张开发流程图，展示了从"确定目标 → 设计 Prompt → 搭建知识库 → 构建检索链 → 评估迭代"的完整链路。先建立全局认知，后续每一步才有方向感。同时，环境配置是所有后续章节的前置条件。

### 第二阶段：LLM API 调用与 Prompt 工程（C2）

**学什么**：四种大模型 API 的申请和调用方法（ChatGPT、文心一言、讯飞星火、智谱 GLM），以及 Prompt Engineering 的核心技巧（System Prompt、Temperature 参数、提示模板设计）。

**关键文件**：`notebook/C2 使用 LLM API 开发应用/C2.ipynb`

**与第一阶段的关系**：C1 让你理解了"大模型是什么"，C2 解决"怎么用代码跟大模型对话"。这是整个项目的"发动机"——后面的 RAG 应用最终也要通过 API 调用大模型来生成回答。

**重要概念解释**：
- **Temperature**：控制大模型输出随机性的参数。值接近 0 → 保守稳定（适合知识问答）；值接近 1 → 有创意发散（适合写文案）。本项目知识库助手统一设为 0。
- **Prompt**：给大模型的输入指令；**Completion**：大模型的返回结果。

### 第三阶段：知识库搭建 —— Embedding 与向量数据库（C3）

**学什么**：词向量/文本向量的概念、使用 Embedding API 将文本转为向量、数据读取与清洗（PDF、Markdown、JSON 等）、文本切片（chunking）、使用 Chroma 搭建向量数据库并持久化存储。

**关键文件**：`notebook/C3 搭建知识库/C3.ipynb`、`notebook/C3 搭建知识库/zhipuai_embedding.py`

**与第二阶段的关系**：C2 让你能调用大模型，但大模型本身不知道你私有的知识。C3 解决"如何把你的文档变成大模型能理解的向量数据"。这一步是 RAG 的"地基"——没有知识库，检索就无从谈起。

**重要概念解释**：
- **Embedding**：把文本转换成一串数字（向量），使得语义相近的文本在向量空间中距离也近。这样就能通过"算距离"来实现语义检索。
- **Chroma**：一个轻量级向量数据库（类似一个专门存向量、查向量的 SQLite），适合初学者。比传统数据库的文本搜索更懂"语义"。

### 第四阶段：构建 RAG 应用 —— LangChain + Streamlit（C4）

**学什么**：将多种大模型接入 LangChain 框架、构建检索问答链（RetrievalQA Chain）、Prompt 模板设计、使用 Streamlit 快速搭建 Web 交互界面。

**关键文件**：`notebook/C4 构建 RAG 应用/C4.ipynb`、`notebook/C4 构建 RAG 应用/streamlit_app.py`

**与第三阶段的关系**：C3 把知识库建好了，C4 把"知识库检索"和"大模型生成"串成一条完整的链路。具体流程是：用户提问 → 从向量库检索相关文档片段 → 将片段拼入 Prompt → 调用 LLM 生成回答 → 通过 Streamlit 展示给用户。至此，你的第一个 RAG 应用就跑起来了。

**重要概念解释**：
- **LangChain**：一个帮你把"大模型 + 数据源 + 提示模板 + 输出解析"像积木一样拼起来的开发框架，省去大量胶水代码。
- **LCEL（LangChain Expression Language）**：LangChain 的链式语法，用 `|` 管道符连接组件，类似 Unix 管道。例如 `chain = prompt | model | output_parser`。
- **Streamlit**：一个用纯 Python 快速搭建 Web 应用的库，几行代码就能把命令行脚本变成带界面的网页应用。

### 第五阶段：系统评估与优化迭代（C5）

**学什么**：大模型应用的评估方法论（人工评估 → 自动评估）、Bad Case 的发现与分析、针对生成部分的 Prompt 优化、针对检索部分的知识库优化。

**关键文件**：`notebook/C5 系统评估与优化/C5.ipynb`

**与第四阶段的关系**：C4 跑通了 Demo，但效果可能不理想——回答不准、检索不到、产生幻觉。C5 教你如何系统地"找问题 → 改 → 再验证"，让应用从"能用"变成"好用"。

**重要概念解释**：
- **Bad Case**：应用表现不好的具体案例。RAG 优化的核心就是不断找 Bad Case，分析是检索出了问题还是生成出了问题，针对性修复，并确保修复后不引入新的退化。

---

## 三、具体实操行动指南（Action Items）

### 3.1 环境配置

#### 第一步：安装 conda（已有可跳过）

如果你还没有 conda 环境，Windows 下下载安装 [Miniconda](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe)，安装后在 Anaconda Prompt 中验证：

```bash
conda --version
```

#### 第二步：创建虚拟环境

```bash
conda create -n llm-universe python=3.10
conda activate llm-universe
```

> 项目推荐 Python 3.10，因为部分依赖（如 `spark-ai-python`）对此版本兼容性最好。

#### 第三步：安装依赖

```bash
cd D:/GitHub/llm-universe-main
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> `-i https://pypi.tuna.tsinghua.edu.cn/simple` 是清华镜像源，加速国内安装速度。
>
> `requirements.txt` 中的核心依赖说明：
>
> | 依赖包 | 用途 |
> |-------|------|
> | `langchain` (0.3.0) | LLM 应用开发框架，项目核心 |
> | `langchain-openai` | LangChain 对 OpenAI 的封装 |
> | `langchain-chroma` | LangChain 对 Chroma 向量库的封装 |
> | `zhipuai` | 智谱 GLM 官方 SDK |
> | `qianfan` | 百度文心千帆 SDK |
> | `spark-ai-python` | 讯飞星火 SDK |
> | `python-dotenv` | 读取 `.env` 文件中的环境变量 |
> | `streamlit` | Web 应用部署 |
> | `unstructured` / `pymupdf` | 多格式文档读取（PDF、Markdown 等） |

#### 第四步：安装 Jupyter（用于运行 Notebook）

```bash
pip install jupyter -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3.2 前置准备：API Key 申请与配置

项目根目录下已有一个 `.env` 模板文件，你需要填写至少一个模型的 API Key。

**四种模型对比（选一个即可）**：

| 模型 | 申请地址 | 费用 | 推荐人群 |
|------|---------|------|---------|
| ChatGPT (OpenAI) | https://platform.openai.com/ | 付费 | 可科学上网的用户 |
| 文心一言 (百度) | https://console.bce.baidu.com/ | 付费 | 已有额度的用户 |
| 讯飞星火 | https://xinghuo.xfyun.cn/ | **新用户免费送 tokens** | 免费用户首选 |
| 智谱 GLM | https://open.bigmodel.cn/ | **新用户免费送 tokens** | 免费用户首选 |

**推荐选择：智谱 GLM**（免费额度充足，国内直连，项目代码中大量使用）。

申请到 API Key 后，打开项目根目录的 `.env` 文件，填入对应字段：

```env
# 如果你用 OpenAI
OPENAI_API_KEY = "sk-你的密钥"

# 如果你用智谱 GLM（推荐）
ZHIPUAI_API_KEY = "你的智谱密钥"

# 如果你用文心一言
QIANFAN_AK = "你的API Key"
QIANFAN_SK = "你的Secret Key"

# 如果你用讯飞星火
IFLYTEK_SPARK_APP_ID = "你的APPID"
IFLYTEK_SPARK_API_KEY = "你的APIKey"
IFLYTEK_SPARK_API_SECRET = "你的APISecret"
```

> **注意**：`.env` 文件已在 `.gitignore` 中，不会被提交到 Git，密钥安全。

### 3.3 首个任务：跑通你的第一个 Demo

#### 快速验证 API 是否可用（Hello World）

打开 Jupyter Notebook，运行第一个 Cell：

```bash
cd D:/GitHub/llm-universe-main
jupyter notebook
```

在浏览器中打开 `notebook/C2 使用 LLM API 开发应用/C2.ipynb`，找到对应你选择的模型的 Cell，运行以下代码即可验证：

```python
import os
from dotenv import load_dotenv, find_dotenv

# 读取 .env 中的 API Key
_ = load_dotenv(find_dotenv())

# 以智谱 GLM 为例
from zhipuai import ZhipuAI
client = ZhipuAI()
response = client.chat.completions.create(
    model="glm-4-plus",
    messages=[
        {"role": "user", "content": "你好，请用一句话介绍你自己"}
    ]
)
print(response.choices[0].message.content)
```

如果看到大模型的回复，说明 API 配置成功，环境就绪。

#### 完整 RAG 应用 Demo（终极目标）

当 API 验证通过后，你可以直接运行项目自带的 Streamlit 应用，体验完整的知识库问答：

```bash
cd D:/GitHub/llm-universe-main
streamlit run notebook/C4\ 构建\ RAG\ 应用/streamlit_app.py
```

浏览器会自动打开 `http://localhost:8501`，你会看到一个带聊天界面的知识库助手，可以向它提问关于「南瓜书」「强化学习入门指南」「Prompt Engineering」等问题（这些是 `data_base/knowledge_db/` 中预置的知识库文档）。

> **提示**：项目已预置了向量数据库文件（`data_base/vector_db/chroma/`），所以 Streamlit 应用可以直接加载已有向量库运行。如果你想用自己的文档重建知识库，需要学习 C3 章节的数据处理代码。

---

## 四、学习节奏建议

| 阶段 | 建议时长 | 完成标志 |
|:---:|:-------:|---------|
| C1 基础认知 | 1~2 小时 | conda 环境创建成功，`pip install` 无报错 |
| C2 API 调用 | 2~3 小时 | 成功用代码调用大模型并拿到回复 |
| C3 知识库 | 2~3 小时 | 成功将本地文档转为向量存入 Chroma |
| C4 RAG 应用 | 2~3 小时 | `streamlit run` 跑通，能在网页上问答 |
| C5 评估优化 | 1~2 小时 | 理解评估思路，能找出至少一个 Bad Case |

**总计约 8~13 小时**，即可从零掌握大模型 RAG 应用开发的核心全链路。

---

## 五、关键文件速查表

| 你想做的事 | 打开这个文件 |
|----------|-----------|
| 了解大模型概念 | `notebook/C1 大型语言模型 LLM 介绍/C1.md` |
| 配置 conda + pip 环境 | 同上文件的 `1.7 环境配置` 章节 |
| 调用 OpenAI API | `notebook/C2 使用 LLM API 开发应用/C2.ipynb` |
| 调用智谱 GLM API | 同上 Notebook，或 `notebook/C4 构建 RAG 应用/zhipuai_llm.py` |
| 使用 Embedding 向量化 | `notebook/C3 搭建知识库/C3.ipynb` |
| 智谱 Embedding 封装类 | `notebook/C3 搭建知识库/zhipuai_embedding.py` |
| 构建 RAG 检索问答链 | `notebook/C4 构建 RAG 应用/C4.ipynb` |
| Streamlit Web 应用 | `notebook/C4 构建 RAG 应用/streamlit_app.py` |
| 系统评估方法 | `notebook/C5 系统评估与优化/C5.ipynb` |
| 在线阅读完整教程 | https://datawhalechina.github.io/llm-universe/ |
| API 密钥配置 | 项目根目录 `.env` 文件 |
