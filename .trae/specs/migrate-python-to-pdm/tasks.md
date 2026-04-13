# Tasks
- [x] Task 1: 初始化 PDM 项目
  - [x] SubTask 1.1: 在 `python_backend` 目录下执行 `pdm init` 创建 `pyproject.toml`。
- [x] Task 2: 迁移依赖
  - [x] SubTask 2.1: 读取原 `requirements.txt` 中的依赖（`web3`, `python-dotenv`, `mcp`, `pytest`, `pytest-asyncio`, `langchain`, `langchain-openai`, `langgraph`）。
  - [x] SubTask 2.2: 使用 `pdm add` 命令将这些依赖安装并写入 `pyproject.toml`。
- [x] Task 3: 清理旧文件和更新 Git 配置
  - [x] SubTask 3.1: 删除原有的 `requirements.txt`。
  - [x] SubTask 3.2: 更新项目根目录或 `python_backend` 的 `.gitignore`，添加 `.pdm-python` 和 `__pypackages__/` 规则。

# Task Dependencies
- [Task 2] depends on [Task 1]
- [Task 3] depends on [Task 2]