# 交互式数据分析系统

基于 Flask + Pandas + Plotly + Scikit-learn 的 Web 数据分析平台，支持完整的数据处理流程：**上传 → 清洗 → 可视化 → 机器学习分析 → 导出**。

## 项目结构

```
data_analysis_system/
├── run.py                     # 启动入口
├── config.py                  # 配置文件
├── app.py                     # Flask 应用工厂
├── requirements.txt           # Python 依赖
├── sample_data.csv            # 示例测试数据（500行）
├── modules/                   # 业务逻辑层（无 Flask 耦合）
│   ├── __init__.py
│   ├── utils.py               # 会话管理、数据持久化（pickle）
│   ├── data_io.py             # 文件读写、分页查询、导入导出
│   ├── data_cleaning.py       # 缺失值处理 + IQR/Z-Score 异常值检测
│   ├── visualization.py       # 6 种 Plotly 交互图表构建器
│   └── ml_analysis.py         # K-Means 聚类 + 线性回归
├── routes/                    # Flask Blueprint 路由层
│   ├── __init__.py
│   ├── main.py                # 首页、文件上传、数据预览（6 个路由）
│   ├── cleaning.py            # 数据清洗 API（4 个路由）
│   ├── visualize.py           # 可视化图表 API（2 个路由）
│   ├── ml.py                  # 机器学习分析 API（2 个路由）
│   └── export.py              # 数据导出 API（2 个路由）
├── templates/                 # Jinja2 模板（中文 UI）
│   ├── base.html              # 基础布局（Bootstrap 5 + Plotly.js CDN）
│   ├── index.html             # 首页：拖拽上传
│   ├── preview.html           # 数据预览：统计卡片 + 分页表格
│   ├── cleaning.html          # 数据清洗：缺失值 & 异常值双 Tab
│   ├── visualize.html         # 可视化：图表类型选择 + 参数配置
│   ├── ml_analysis.html       # 机器学习：K-Means & 线性回归双 Tab
│   ├── export.html            # 数据导出：格式/列/编码选择
│   └── error.html             # 错误页面（404/500）
├── static/
│   ├── css/
│   │   └── style.css          # 自定义样式
│   └── js/
│       ├── main.js            # 公共工具函数
│       ├── preview.js         # 分页表格 Ajax 加载
│       ├── cleaning.js        # 清洗操作交互
│       ├── visualize.js       # 图表生成、历史记录
│       ├── ml.js              # 机器学习表单处理
│       └── export.js          # 导出与下载
├── uploads/                   # 用户上传文件目录
└── data/user_files/           # 会话数据持久化目录
```

## 技术栈

| 层面 | 技术 |
|------|------|
| **后端框架** | Flask 3.x（Blueprint 模块化架构） |
| **前端框架** | Bootstrap 5（响应式布局）+ Plotly.js（交互图表） |
| **数据处理** | Pandas + NumPy |
| **可视化** | Plotly（6 种图表类型，支持缩放/悬停/下载） |
| **机器学习** | Scikit-learn（K-Means 聚类 + 线性回归） |
| **数据存储** | 文件系统（pickle 序列化，按会话 UUID 隔离） |

## 功能列表

### 数据管理
- ✅ CSV / Excel (.xlsx, .xls) 文件上传
- ✅ 多编码自动检测（UTF-8 → GBK → GB2312 → Latin-1）
- ✅ 拖拽上传交互
- ✅ 分页数据预览（统计卡片 + 可翻页表格）
- ✅ 列信息展示（类型、缺失值、唯一值）
- ✅ CSV / Excel 导出（可选列、编码、索引）

### 数据清洗
- ✅ 7 种缺失值处理方法：
  - 删除缺失值所在行
  - 均值 / 中位数 / 众数填充
  - 前向填充 / 后向填充
  - 自定义值填充
- ✅ 2 种异常值检测方法：
  - IQR 法（四分位距，可调倍数）
  - Z-Score 法（标准差，可调阈值）
- ✅ 4 种异常值处理方式：删除 / 截尾 / 均值替换 / 中位数替换
- ✅ 操作历史记录

### 数据可视化
- ✅ 6 种交互式图表：
  - 柱状图（支持横向/纵向）
  - 折线图（自动降采样）
  - 散点图（支持颜色分组）
  - 饼图（环形，自动合并小类为"其他"）
  - 直方图（可调分组数）
  - 箱线图（支持分组，含均值±标准差）
- ✅ 自定义 X/Y 轴列选择
- ✅ 图表标题自定义
- ✅ 图表历史记录（点击恢复）
- ✅ PNG 图片下载
- ✅ 大数据集自动聚合/降采样

### 机器学习
- ✅ **K-Means 聚类分析**
  - 手肘法自动推荐最优 K 值
  - PCA 降维可视化
  - 聚类统计表（数量、占比、特征均值/标准差）
- ✅ **线性回归分析**
  - 训练集 / 测试集 R² 评分
  - MSE、MAE、RMSE 指标
  - 回归系数表（含影响方向可视化）
  - 实际值 vs 预测值散点图
  - 残差分布直方图

### Web 界面
- ✅ Bootstrap 5 响应式布局（PC + 移动端适配）
- ✅ 中文界面
- ✅ 导航栏高亮当前页
- ✅ Flash 消息自动消失
- ✅ Ajax 无刷新交互
- ✅ 加载状态提示
- ✅ 错误页面（404/413/500）

## 快速开始

### 环境要求

- Python 3.10+
- pip

### 安装

```bash
# 进入项目目录
cd data_analysis_system

# 安装依赖
pip install -r requirements.txt
```

### 运行

```bash
python run.py
```

浏览器访问 **http://127.0.0.1:5000**

### 测试数据

项目根目录下有 `sample_data.csv`（500 行销售数据，含缺失值和异常值），可直接上传测试完整流程：

```
上传 sample_data.csv → 预览数据 → 清洗缺失值 → 检测异常值
→ 生成可视化图表 → K-Means 聚类分析 → 线性回归 → 导出结果
```

## 数据流架构

```
用户上传文件
    │
    ▼
uploads/<uuid>/  ──read──►  pandas DataFrame
    │
    ▼
data/user_files/<uuid>/current.pkl  (pickle 持久化)
    │
    ├──► /preview      (只读)  ── 分页表格、统计信息
    ├──► /cleaning     (读写)  ── 缺失值处理、异常值处理 → 覆盖 pickle
    ├──► /visualize    (只读)  ── Plotly 图表 JSON → 浏览器渲染
    ├──► /ml           (只读)  ── K-Means / 线性回归 → 指标 + 图表
    └──► /export       (只读)  ── CSV / Excel 文件下载
```

**设计要点：**
- 每个用户通过 Flask Session 中的 UUID 隔离数据
- 只有清洗操作会修改持久化数据，其他模块均为只读
- Pickle 格式保留 DataFrame 的完整 dtype 信息

## 扩展建议（加分项）

- [ ] 数据库集成（SQLite/MySQL 替代 pickle 存储）
- [ ] 多用户登录与权限管理
- [ ] 自动化清洗规则配置
- [ ] 多算法对比 + 效果评估
- [ ] 用户自定义图表参数持久化
- [ ] 分析报告自动生成（PDF 导出）
- [ ] Docker 容器化部署

## 依赖

```
Flask>=3.1.0
pandas>=2.2.0
numpy>=2.2.0
openpyxl>=3.1.0
plotly>=5.24.0
scikit-learn>=1.6.0
scipy>=1.15.0
Werkzeug>=3.1.0
```

## 团队分工建议（5-6人）

| 角色 | 负责模块 | 说明 |
|------|----------|------|
| **后端架构** | `app.py`、`config.py`、`modules/utils.py` | Flask 工厂、配置、数据持久化 |
| **数据管理** | `modules/data_io.py`、`routes/main.py`、`routes/export.py` | 上传、预览、导出 |
| **数据清洗** | `modules/data_cleaning.py`、`routes/cleaning.py` | 缺失值、异常值处理 |
| **可视化** | `modules/visualization.py`、`routes/visualize.py` | 6 种图表生成 |
| **机器学习** | `modules/ml_analysis.py`、`routes/ml.py` | K-Means、线性回归 |
| **前端界面** | `templates/`、`static/` | HTML/CSS/JS 全部模板和静态资源 |

各模块通过 `utils.load_dataframe()` / `utils.save_dataframe()` 接口解耦，可并行开发互不冲突。

## 常见问题

**Q: 上传文件后提示"文件为空或无法解析"？**
A: 检查文件编码，CSV 文件建议使用 UTF-8 编码。系统会自动尝试 GBK、GB2312、Latin-1 编码。

**Q: 饼图/柱状图中文乱码？**
A: Plotly 使用 `Microsoft YaHei, SimHei` 字体，Windows 系统默认支持。Linux 需安装中文字体。

**Q: K-Means 报"有效数据行数不足"？**
A: 请先处理缺失值，确保所选特征列没有空值。至少需要 5 行有效数据。

**Q: 数据会保存多久？**
A: 默认 24 小时后自动清理。数据存储在 `data/user_files/` 目录下，按会话 UUID 隔离。
