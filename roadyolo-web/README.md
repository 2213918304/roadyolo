# 路面病害智能监管系统

基于 YOLOv8x 的路面病害 AI 检测与多用户协同监管平台。

---

## 系统功能

| 模块 | 说明 |
|------|------|
| **智能检测** | 上传图片/视频/摄像头实时推流，YOLOv8x 自动识别7类路面病害并标注 |
| **地图监控** | 高德地图可视化，按严重程度彩色标注，支持热力图/聚合/飞行定位 |
| **病害管理** | 病害列表、状态流转（待处理→派单→维修→验收）、图片记录 |
| **任务工单** | 维修工单创建与派发，支持多角色（管理员/巡查员/维修工）权限 |
| **统计报告** | 趋势图、类型分布、区域排行、维修效率 ECharts 可视化 |
| **居民上报** | 无需登录的公众上报入口（`/report`），自动 AI 检测+定位 |
| **用户管理** | 多角色账号管理，支持启用/停用/修改权限 |

---

## 技术栈

**后端**
- Python 3.10+ / FastAPI / SQLAlchemy 2.0 (async)
- MySQL 8.0 / aiomysql
- YOLOv8x (ultralytics) / OpenCV
- JWT 鉴权 / WebSocket 视频流推帧

**前端**
- Vue 3 + TypeScript / Vite
- Element Plus / ECharts / 高德地图 JS API v2

---

## 快速安装（推荐）

### 前提条件

| 软件 | 版本要求 | 检查命令 |
|------|---------|---------|
| Python | 3.10+ | `python --version` |
| Node.js | 18+ | `node --version` |
| MySQL | 8.0+ | `mysql --version` |
| pip | 最新 | `pip --version` |

### 一键图形化安装

```powershell
# 在 roadyolo-web 目录下运行
python install.py
```

安装器界面将引导你完成：
1. 运行环境确认（端口、模型路径）
2. 数据库连接配置（支持连接测试）
3. 管理员账号设置
4. 高德地图 Key 配置
5. 自动安装依赖、初始化数据库、启动服务、打开浏览器

---

## 手动安装

### 1. 创建数据库

```sql
CREATE DATABASE roadyolo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 配置后端环境变量

复制 `backend/.env.example` 为 `backend/.env`，填写以下内容：

```env
SECRET_KEY=your-random-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=1440
MODEL_PATH=../../../runs/detect/roadyolo/weights/best.pt
DATABASE_URL=mysql+aiomysql://root:yourpassword@localhost:3306/roadyolo?charset=utf8mb4
AMAP_WEB_SERVICE_KEY=your-amap-key
DEMO_MODE=false
```

### 3. 安装后端依赖

```powershell
cd backend
pip install -r requirements.txt
```

### 4. 初始化数据库

```powershell
# 正式模式（只创建账号，数据由真实检测产生）
python seed.py

# 演示模式（写入100条大连市模拟病害数据）
python seed.py --demo

# 重置并重新初始化（会清空所有数据！）
python seed.py --reset --demo
```

### 5. 安装前端依赖

```powershell
cd frontend
npm install
```

### 6. 启动服务

**方式一：一键脚本**
```powershell
# 右键 start.ps1 → 用 PowerShell 运行
```

**方式二：分别启动**
```powershell
# 后端（新终端）
cd backend
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# 前端（新终端）
cd frontend
npm run dev
```

---

## 访问地址

| 地址 | 说明 |
|------|------|
| `http://localhost:5173` | 管理后台 |
| `http://localhost:5173/report` | 居民上报（无需登录） |
| `http://localhost:8001/docs` | 后端 API 文档 |

---

## 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 系统管理员 | `admin` | `admin123` |
| 巡查员 | `inspector1` | `123456` |
| 维修工 | `worker1` | `123456` |

> 安装完成后请立即修改默认密码

---

## 项目结构

```
roadyolo-web/
├── install.py          # 图形化安装器（入口）
├── start.ps1           # 一键启动脚本
├── README.md           # 本文档
├── backend/
│   ├── main.py         # FastAPI 应用入口
│   ├── seed.py         # 数据库初始化脚本
│   ├── config.py       # 配置管理
│   ├── .env            # 环境变量（安装后自动生成）
│   ├── models/         # SQLAlchemy 数据模型
│   ├── routers/        # API 路由（auth/detect/defects/tasks/users/stats）
│   ├── services/       # 业务服务（YOLOv8 推理）
│   ├── utils/          # 工具函数（JWT/密码）
│   └── uploads/        # 上传图片存储目录
└── frontend/
    ├── src/
    │   ├── views/      # 页面组件
    │   │   ├── Dashboard.vue       # 驾驶舱
    │   │   ├── Detect.vue          # 智能检测
    │   │   ├── MapView.vue         # 地图监控
    │   │   ├── Defects.vue         # 病害管理
    │   │   ├── Tasks.vue           # 任务工单
    │   │   ├── Stats.vue           # 统计报告
    │   │   ├── Users.vue           # 用户管理
    │   │   ├── ResidentReport.vue  # 居民上报
    │   │   ├── Login.vue           # 登录页
    │   │   └── Layout.vue          # 主布局
    │   ├── api/        # Axios API 封装
    │   ├── stores/     # Pinia 状态管理
    │   └── router/     # Vue Router 路由
    └── vite.config.ts  # Vite 配置（含代理）
```

---

## 病害类型说明

| 英文标识 | 中文名 | 默认严重级别 |
|---------|--------|------------|
| `Pothole` | 坑洞 | 紧急 |
| `Alligator Crack` | 龟裂 | 高危 |
| `Transverse Crack` | 横向裂缝 | 中等 |
| `Longitudinal Crack` | 纵向裂缝 | 中等 |
| `Transverse Patch` | 横向修补 | 轻微 |
| `Longitudinal Patch` | 纵向修补 | 轻微 |
| `Manhole Cover` | 井盖 | 轻微 |

---

## 常见问题

**Q: 点击视频检测没反应？**
A: 确认后端已启动（`http://localhost:8001/api/health` 返回 `{"status":"ok"}`），Vite 代理需要带 `ws: true`（安装器已自动配置）。

**Q: 地图不显示/显示白屏？**
A: 检查高德地图 Key 是否有效，确认 `MapView.vue` 中 `AMAP_KEY` 和 `AMAP_SEC` 已正确填写。

**Q: 病害列表空白？**
A: 通常是筛选参数传了空字符串导致后端 422 错误，已修复。也可检查浏览器 Network 面板确认请求状态。

**Q: 如何切换正式/演示模式？**
A: 运行 `python seed.py --reset` 清空演示数据进入正式模式；`python seed.py --reset --demo` 重置为演示模式。

**Q: 模型文件在哪里？**
A: 训练好的 `best.pt` 在项目根目录 `runs/detect/roadyolo/weights/best.pt`，`.env` 中 `MODEL_PATH` 指向该路径。
