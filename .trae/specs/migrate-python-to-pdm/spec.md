# PDM Python Environment Spec

## Why
目前 Python 后端使用 `requirements.txt` 和传统的虚拟环境来管理依赖。使用 PDM (Python Development Master) 可以提供更现代、更可靠的依赖管理体验，支持 PEP 582/621 标准，并能够更好地锁定依赖版本和隔离项目环境。

## What Changes
- 使用 `pdm init` 在 `python_backend` 目录下初始化 PDM 项目。
- 将 `requirements.txt` 中的依赖迁移到 `pyproject.toml` 中。
- 删除不再需要的 `requirements.txt`。
- 更新 `.gitignore` 以包含 PDM 生成的文件（如 `.pdm-python`, `__pypackages__/` 等）。

## Impact
- Affected specs: 无直接影响。
- Affected code: `python_backend/requirements.txt` 被删除，新增 `python_backend/pyproject.toml` 和 `python_backend/pdm.lock`。

## MODIFIED Requirements
### Requirement: Python Environment Management
系统应该使用 PDM 而不是 `requirements.txt` 来管理 Python 依赖。

#### Scenario: Success case
- **WHEN** 用户或 CI/CD 系统想要安装 Python 依赖
- **THEN** 可以使用 `pdm install` 命令读取 `pyproject.toml` 并安全、快速地安装所有依赖。