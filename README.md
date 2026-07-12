# 企业 Web 访问日志分析与可视化系统

本项目只实现课程设计中的代码部分：读取 `archive` 目录中的 CSV 日志数据，完成清洗、统计分析、图表生成和异常检测，并将结果写入 `output`。

当前不做前端，不使用数据库。`api/` 目录只预留 FastAPI 接口层，后续需要展示页面时可以复用同一套分析逻辑。

## 运行方式

PyCharm 中推荐直接右键运行根目录的：

```text
run_analysis.py
```

它会先清空 `output/cleaned`、`output/reports`、`output/charts`、`output/logs`，再重新生成所有结果，最后自动打开根目录的 `index.html`。

如果只想在命令行运行后端流水线：

```bash
python -m src.main --input archive --output output
```

如果命令行运行时也希望先清空历史输出：

```bash
python -m src.main --input archive --output output --clean-output
```

运行成功后会生成：

- `output/cleaned/`：清洗后的 CSV 数据
- `output/reports/`：数据概览、质量报告、统计表、模型结果和运行摘要
- `output/charts/`：课程报告可引用的 PNG 图表
- `output/logs/`：流水线运行日志

## 可选接口层

如需启用 FastAPI 接口，先安装可选依赖：

```bash
pip install -r requirements.txt
```

然后运行：

```bash
uvicorn api.app:app --reload
```

当前核心验收以批处理命令为准。
