# 基于 Python 的企业 Web 访问日志分析与可视化系统立项文档

## 1. 项目基本信息

项目名称：基于 Python 的企业 Web 访问日志分析与可视化系统

项目类型：数据分析与处理综合课程设计代码实现部分

项目方向：嵌入式开发方向

核心主题：Web 访问日志分析

实现边界：本项目只完成课程设计中需要写代码的部分，不包含前端页面、不引入数据库、不负责课程报告正文撰写，但会生成可供报告使用的清洗数据、统计结果和可视化图片。

## 2. 立项背景

课程设计要求围绕指定主题完成数据准备、预处理、描述性统计、多维分析、可视化展示和分析模型构建。当前组别对应主题为 Web 服务器日志分析，数据类型为半结构化访问日志数据。

现有 `archive` 目录中包含 8 个 CSV 文件，总大小约 16.67 MB，符合课程要求中十余 MB 级别的数据规模。数据内容虽然不是单一传统 Apache/Nginx 日志，但整体属于企业 Web 访问、安全审计、身份认证、DNS 解析和终端网络行为相关日志。为保证主题一致性，项目将以 Web 访问代理日志为主数据源，其余日志作为多源辅助数据。

## 3. 数据源规划

项目读取 `archive` 目录中的全部 CSV 文件。为增强主题一致性，代码层会维护一套逻辑数据集命名映射，不直接改变原始数据含义。

| 原始文件 | 逻辑数据集名称 | 项目定位 |
| --- | --- | --- |
| `zscaler_proxy.csv` | `web_access_proxy_log` | 核心 Web 访问日志，承担主分析任务 |
| `cisco_umbrella_dns.csv` | `web_dns_query_log` | Web 域名解析与访问类别辅助分析 |
| `aws_cloudtrail.csv` | `web_cloud_api_audit_log` | 云端 Web/API 审计辅助分析 |
| `okta_system_log.csv` | `web_identity_auth_log` | Web 身份认证与登录行为辅助分析 |
| `proofpoint_email.csv` | `web_email_url_security_log` | 邮件 URL 与 Web 安全辅助分析 |
| `crowdstrike_network.csv` | `web_endpoint_network_log` | 终端网络连接辅助分析 |
| `crowdstrike_process.csv` | `web_endpoint_process_log` | 终端进程行为辅助分析 |
| `crowdstrike_registry.csv` | `web_endpoint_registry_log` | 终端配置变更辅助分析 |

核心分析以 `zscaler_proxy.csv` 为主，因为它包含时间、用户、客户端 IP、服务器 IP、主机名、URL、请求方法、响应码、请求大小、响应大小、耗时、User-Agent、URL 分类等字段，最贴近 Web 访问日志分析主题。

## 4. 项目目标

1. 构建一个稳定的 Python 后端批处理流水线，能够一条命令完成数据读取、清洗、分析、建模和结果导出。
2. 对全部原始 CSV 执行基础清洗，输出规范化后的清洗数据。
3. 对核心 Web 访问日志执行重点分析，包括访问趋势、响应码分布、请求方法分布、热点域名、URL 分类、流量大小、访问耗时和用户/IP 行为。
4. 使用统计分析和机器学习方法识别异常访问或高负载访问行为。
5. 生成可直接用于课程报告和答辩展示的图表、统计表和模型结果文件。
6. 保留 FastAPI 接口层扩展位置，使后续可以在不重写分析核心的前提下接入前端。

## 5. 不做内容

本阶段不实现前端页面。

本阶段不引入 MySQL、PostgreSQL、SQLite 等数据库。

本阶段不做用户登录、权限管理、在线任务调度和复杂部署。

本阶段不负责课程报告正文撰写，只提供报告可引用的代码产物、图表和统计结果。

## 6. 推荐总体架构

采用 Python 批处理后端 + 可选 FastAPI 接口层的架构。

第一阶段以批处理后端为主，保证稳定运行和结果可复现。第二阶段如需展示系统，可在现有服务层外包装 FastAPI 接口，不改变核心分析代码。

```text
archive 原始数据
  -> 数据加载
  -> 数据清洗
  -> 特征工程
  -> 描述性统计
  -> 多维分析
  -> 可视化生成
  -> 聚类/异常检测
  -> 结果导出
```

## 7. 目录结构设计

计划目录结构如下：

```text
project/
  archive/
    *.csv
  src/
    __init__.py
    config.py
    main.py
    data_loader.py
    cleaner.py
    feature_engineering.py
    analyzer.py
    visualizer.py
    modeler.py
    exporter.py
    logger.py
  api/
    __init__.py
    app.py
    routes.py
  output/
    cleaned/
    charts/
    reports/
    logs/
  requirements.txt
  README.md
```

`src` 是核心批处理后端。`api` 是预留接口层，初期可以只保留最小可用结构或暂不启动。`output` 是全部运行结果的指定输出位置。

## 8. 模块职责

### 8.1 配置模块 `config.py`

统一维护输入目录、输出目录、数据集命名映射、图表样式、分析参数和模型参数。后续修改路径或阈值时，不需要改动业务模块。

### 8.2 数据加载模块 `data_loader.py`

负责读取 `archive` 中的 CSV 文件，检查文件是否存在，记录数据量、字段数、文件大小和读取状态。读取失败时给出明确错误信息。

### 8.3 数据清洗模块 `cleaner.py`

负责字段名规范化、时间字段转换、数值字段转换、空值检查、重复行处理、异常类型修正和基础数据质量报告生成。

### 8.4 特征工程模块 `feature_engineering.py`

对核心 Web 访问日志构造分析字段，例如日期、小时、星期、总流量、请求大小分组、响应大小分组、耗时等级、是否高耗时访问、域名类型等。

### 8.5 统计分析模块 `analyzer.py`

负责描述性统计和多维聚合分析，包括访问量趋势、响应码分布、请求方法分布、URL 分类分布、热点域名、Top 用户、Top IP、流量统计、耗时统计和相关性分析。

### 8.6 可视化模块 `visualizer.py`

负责生成 PNG 图片，包括访问趋势折线图、响应码柱状图、请求方法分布图、URL 分类 TopN 图、热点域名 TopN 图、耗时分布图、流量箱线图、相关性热力图和异常检测结果图。

### 8.7 模型分析模块 `modeler.py`

负责构建轻量级分析模型。推荐优先实现 Isolation Forest 异常检测，也可以补充 KMeans 聚类。模型输入以请求大小、响应大小、耗时、访问频次等数值特征为主，输出异常标记、异常分数或访问行为簇标签。

### 8.8 结果导出模块 `exporter.py`

负责将清洗后的 CSV、统计表、模型结果、图表索引和运行摘要写入 `output` 目录，保证结果结构稳定，便于报告撰写人员引用。

### 8.9 日志模块 `logger.py`

负责记录运行过程，包括开始时间、结束时间、读取文件、生成文件、异常信息和关键统计摘要。日志输出到 `output/logs/`。

### 8.10 接口预留层 `api/`

保留 FastAPI 接口层，用于后续前端扩展。接口层只调用 `src` 中已经封装好的服务函数，不直接写分析逻辑。

初步预留接口包括：

| 接口 | 方法 | 用途 |
| --- | --- | --- |
| `/health` | GET | 检查后端是否可用 |
| `/run-analysis` | POST | 触发完整分析流程 |
| `/summary` | GET | 返回运行摘要和关键统计结果 |
| `/charts` | GET | 返回已生成图表清单 |
| `/outputs/{filename}` | GET | 下载指定结果文件 |

这些接口先作为架构预留，不影响批处理主流程。

## 9. 输出产物设计

运行完成后，所有结果写入 `output`。

```text
output/
  cleaned/
    web_access_proxy_log_cleaned.csv
    web_dns_query_log_cleaned.csv
    web_cloud_api_audit_log_cleaned.csv
    web_identity_auth_log_cleaned.csv
    web_email_url_security_log_cleaned.csv
    web_endpoint_network_log_cleaned.csv
    web_endpoint_process_log_cleaned.csv
    web_endpoint_registry_log_cleaned.csv
  charts/
    traffic_trend_by_hour.png
    response_code_distribution.png
    request_method_distribution.png
    top_url_categories.png
    top_hostnames.png
    duration_distribution.png
    traffic_size_boxplot.png
    correlation_heatmap.png
    anomaly_detection_result.png
  reports/
    dataset_overview.csv
    data_quality_report.csv
    web_access_summary.csv
    top_users.csv
    top_client_ips.csv
    top_hostnames.csv
    model_result.csv
    run_summary.json
  logs/
    pipeline.log
```

## 10. 分析内容设计

### 10.1 数据准备与预处理

读取全部 CSV 文件，统计每个文件的数据量、字段数和文件大小。

统一字段名风格，转换时间字段，转换数值字段，检查缺失值和重复行。

对核心访问日志构造日期、小时、总流量、耗时等级等派生字段。

### 10.2 描述性统计分析

统计访问记录数、用户数、客户端 IP 数、主机名数、URL 分类数、响应码类别、请求方法类别、请求大小均值/中位数/方差/极差、响应大小均值/中位数/方差/极差、耗时均值/中位数/方差/极差。

### 10.3 多维数据分析

按时间维度分析访问趋势。

按响应码分析访问状态。

按请求方法分析 GET/POST 访问差异。

按主机名和 URL 分类分析热点访问目标。

按用户和客户端 IP 分析访问行为集中度。

按耗时和流量大小识别高负载访问。

### 10.4 可视化分析

生成适合报告展示的静态图片，统一图片尺寸、标题、坐标轴、中文字体兼容策略和文件命名。

### 10.5 模型构建

优先使用 Isolation Forest 识别异常访问记录。模型特征包括请求大小、响应大小、耗时、小时、用户访问频次、域名访问频次等。

模型结果输出异常标记和异常分数，用于说明哪些访问在流量、耗时或访问频次上偏离常规模式。

如需要更容易解释的模型，可补充 KMeans 聚类，将访问记录分为普通访问、高流量访问、高耗时访问等簇。

## 11. 技术选型

| 技术 | 用途 | 选择理由 |
| --- | --- | --- |
| Python | 主开发语言 | 适合课程要求和数据分析任务 |
| Pandas | 数据读取、清洗、聚合 | 对 CSV 和表格数据处理稳定 |
| NumPy | 数值计算 | 支撑统计指标和模型输入处理 |
| Matplotlib / Seaborn | 图表生成 | 可生成报告可用的静态图片 |
| Scikit-learn | 聚类/异常检测 | 能满足分析模型构建要求 |
| FastAPI | 预留接口层 | 后续接前端时扩展成本低 |
| pathlib / logging / argparse | 工程稳定性 | 便于路径管理、日志记录和命令行运行 |

## 12. 运行方式设想

批处理主入口：

```text
python -m src.main --input archive --output output
```

接口服务预留入口：

```text
uvicorn api.app:app --reload
```

第一阶段验收以批处理命令为准。接口服务只作为可扩展能力，不作为当前必须展示内容。

## 13. 稳定性设计

1. 所有路径集中配置，避免硬编码散落在各模块。
2. 输入文件缺失时给出明确错误，不静默失败。
3. 每个输出目录在运行前自动创建。
4. 每次运行覆盖或刷新本次结果，保证结果可复现。
5. 关键步骤写入日志，便于定位问题。
6. 数据类型转换失败时保留原始记录并记录异常数量。
7. 图表生成失败不影响其他统计结果导出，但会在运行摘要中记录失败图表。
8. 核心分析逻辑与接口层分离，后续加前端不需要重写批处理代码。

## 14. 验收标准

1. 可以从 `archive` 自动读取全部 8 个 CSV 文件。
2. 可以在 `output/cleaned` 生成全部清洗后的数据文件。
3. 可以在 `output/reports` 生成数据概览、质量报告、统计分析结果和模型结果。
4. 可以在 `output/charts` 生成不少于 8 张分析图片。
5. 可以完成至少一种分析模型，推荐异常检测模型。
6. 代码结构清晰，模块边界明确，能够通过一条命令完整运行。
7. 不依赖前端和数据库即可完成课程设计代码部分验收。
8. 保留 FastAPI 接口层扩展位置，后续可以接入前端展示。

## 15. 实施顺序

1. 搭建项目目录、依赖文件和配置模块。
2. 实现数据加载和文件命名映射。
3. 实现基础清洗和清洗数据导出。
4. 实现核心 Web 访问日志特征工程。
5. 实现统计分析和报告表导出。
6. 实现可视化图表生成。
7. 实现异常检测或聚类模型。
8. 实现运行摘要、日志和错误处理。
9. 预留 FastAPI 接口层。
10. 完整运行验证，检查输出文件是否齐全。

## 16. 最终推荐方案

本项目最终采用“Python 批处理后端为主、FastAPI 接口层预留、不做前端、不做数据库”的方案。

该方案工作量集中、主题清晰、稳定性高，能直接满足课程设计代码部分要求。它既能生成报告所需的清洗数据、统计表和图片，也给后续前端展示留出了接口扩展空间。
