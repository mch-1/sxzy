# 🏛️ 智能文化平台

> 集"知识库、智能导览、文化问答、内容生成、路线推荐"于一体的非遗与传统文化智能平台

## ✨ 平台特色

### 🤖 智能问答
- **五大维度回答**：文化背景、关联人物、历史故事、工艺流程、地域特色
- **知识库检索**：内置丰富的非遗项目数据
- **AI智能增强**：接入阿里千问API，提供更深入的回答

### 📚 内置内容
- 🏺 **景德镇手工制瓷技艺**（72道工序）
- 🍵 **宜兴紫砂壶制作技艺**
- 🥂 **茅台酒酿制技艺**（12987工艺）
- 🎭 **川剧变脸**

### 🗺️ 功能模块
1. **智能问答** - 输入地名/非遗名称，深入了解文化知识
2. **非遗项目库** - 浏览国家级非物质文化遗产
3. **路线推荐** - 精选文化旅游路线
4. **内容生成** - AI生成文章、故事、路线规划

## 🚀 快速启动

### 方式一：一键启动（推荐）
```
双击运行 启动平台.bat
```

### 方式二：手动启动

1. **安装依赖**
```bash
pip install fastapi uvicorn python-dotenv requests pydantic python-multipart
```

2. **启动后端**
```bash
cd backend
python app.py
```

3. **打开前端**
```
直接用浏览器打开 frontend/index.html
```

## 📁 项目结构

```
culture-platform/
├── backend/
│   └── app.py              # FastAPI后端主程序
├── frontend/
│   ├── index.html          # 前端页面
│   └── styles.css          # 样式文件
├── data/
│   └── knowledge_base.json # 知识库数据
├── requirements.txt        # Python依赖
├── 启动平台.bat            # 一键启动脚本
└── README.md               # 说明文档
```

## 🔧 API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 首页信息 |
| `/api/heritage` | GET | 非遗项目列表 |
| `/api/heritage/{id}` | GET | 非遗项目详情 |
| `/api/search?q=` | GET | 搜索知识库 |
| `/api/chat` | POST | 智能问答 |
| `/api/generate` | POST | 内容生成 |
| `/api/routes` | GET | 路线推荐 |

## 💡 使用示例

### 智能问答
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "景德镇是什么样的地方？"}'
```

### 搜索非遗
```bash
curl "http://localhost:8000/api/search?q=紫砂"
```

### 内容生成
```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "景德镇陶瓷文化", "content_type": "article"}'
```

## 🎨 截图预览

### 智能问答界面
- 简洁美观的聊天界面
- 快捷问题按钮
- 实时加载状态

### 非遗详情页
- 五大维度完整呈现
- 文化背景、人物、历史
- 工艺流程详解
- 地域特色推荐

## 🔑 配置说明

### API Key
默认使用您提供的阿里千问API Key：
```
sk-165ab09e62e94f41abc7ba4b5ed46a01
```

如需更换，可在 `backend/app.py` 中修改：
```python
API_KEY = "your-api-key"
```

### 知识库扩展
编辑 `data/knowledge_base.json` 添加更多非遗项目。

## 📝 开发说明

- **后端框架**: FastAPI + Uvicorn
- **前端**: 原生 HTML/CSS/JavaScript
- **AI模型**: 阿里千问 qwen-plus
- **端口**: 8000

## 🌟 未来规划

- [ ] 增加更多非遗项目数据
- [ ] 支持图片识别非遗
- [ ] 添加AR导览功能
- [ ] 开发移动端APP
- [ ] 社区用户分享功能

---

**传承非遗 · 弘扬文化** 🏛️
