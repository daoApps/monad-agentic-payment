# Safe 基础设施部署指南

本文档介绍如何使用 Docker Compose 部署 Safe (Gnosis Safe) 的基础设施，包括 Safe Transaction Service 等组件。

## 依赖准备

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)
- 一个支持 RPC 访问的区块链节点（例如本地的 Hardhat/Anvil，或者公共测试网/主网节点）

## 部署步骤

1. **克隆 Safe 基础设施仓库**
   
   Safe 团队提供了一个专门用于部署相关服务的仓库。可以通过以下命令克隆：
   ```bash
   git clone https://github.com/safe-global/safe-infrastructure.git
   cd safe-infrastructure
   ```

2. **配置环境变量**

   复制环境变量模板并根据需要进行修改：
   ```bash
   cp .env.example .env
   ```
   
   重要的环境变量说明：
   - `RPC_NODE_URL`: 你的 RPC 节点地址
   - 其他与 PostgreSQL、Redis 相关的配置（如非必要可保持默认）

3. **启动服务**

   使用 Docker Compose 启动所有必需的服务：
   ```bash
   docker-compose up -d
   ```
   
   这将启动以下核心组件：
   - PostgreSQL 数据库
   - Redis
   - Safe Transaction Service
   - Safe Events 索引器等其他微服务

4. **验证部署**

   服务启动后，可以访问 Transaction Service 的 Swagger UI 页面来确认其是否正常工作：
   ```
   http://localhost:8000/
   ```
   （具体端口取决于你在 `.env` 和 `docker-compose.yml` 中的配置，默认通常为 8000）。

## 注意事项

- 在生产环境中部署时，请务必更改默认的数据库密码和 API 密钥等敏感信息。
- 如果使用的是本地区块链节点（如 localhost:8545），需要注意 Docker 容器内访问宿主机服务的问题，可能需要将 `RPC_NODE_URL` 设置为 `http://host.docker.internal:8545` 或相应的网络地址。
