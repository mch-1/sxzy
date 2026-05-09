"""
智能文化平台 - 完整版
集"知识库、智能导览、文化问答、内容生成、路线推荐、互动quiz"于一体
"""

import json
import os
import re
from typing import Optional, Dict, List, Any
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests

# ==================== 配置 ====================
API_KEY = "sk-165ab09e62e94f41abc7ba4b5ed46a01"
API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

# 高德地图天气API配置
AMAP_KEY = "0b5cf9dddd5bf69c0381efbc0e8f8283"
AMAP_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"

app = FastAPI(
    title="智能文化平台",
    version="2.0.0",
    description="地方非遗与传统文化的智能平台 - 知识库 | 智能导览 | 文化问答 | 内容生成 | 路线推荐 | 互动quiz"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据加载 ====================
def load_knowledge_base():
    """加载知识库数据"""
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.json")
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)

KB = load_knowledge_base()

# ==================== 请求/响应模型 ====================
class ChatRequest(BaseModel):
    message: str
    context: Optional[str] = None

class GenerateRequest(BaseModel):
    topic: str
    content_type: str = "article"
    length: str = "medium"

class RouteQuery(BaseModel):
    days: Optional[int] = None
    difficulty: Optional[str] = None
    region: Optional[str] = None

class SmartRouteQuery(BaseModel):
    """智能路线查询"""
    departure: Optional[str] = None        # 出发地
    destination: Optional[str] = None       # 目的地/想去的地方
    start_date: Optional[str] = None       # 出发日期
    duration: Optional[int] = None          # 游玩天数
    preferences: Optional[str] = None      # 个人偏好（美食/摄影/文化/休闲等）
    difficulty: Optional[str] = None        # 难度偏好（轻松/适中/挑战）
    budget: Optional[str] = None            # 预算（经济/中等/豪华）
    travelers: Optional[str] = None         # 同行人（独自/情侣/家庭/朋友/团队）



# ==================== 阿里千问API调用 ====================
def call_qwen(prompt: str, system_prompt: Optional[str] = None, retries: int = 3) -> str:
    """调用阿里千问API"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    payload = {
        "model": "qwen-plus",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 3000
    }
    
    for attempt in range(retries):
        try:
            response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except requests.exceptions.Timeout:
            if attempt < retries - 1:
                continue
            return "AI服务响应超时，请稍后重试。"
        except requests.exceptions.ConnectionError:
            return "无法连接到AI服务，请检查网络。"
        except Exception as e:
            return f"服务暂时不可用：{str(e)[:100]}"
    return "AI服务繁忙，请稍后重试。"

# ==================== 知识库检索 ====================
def search_knowledge(keyword: str) -> List[Dict]:
    """多维度搜索知识库"""
    results = []
    keyword_lower = keyword.lower()
    
    # 搜索非遗项目
    for item in KB.get("非遗项目", []):
        score = 0
        if keyword_lower in item.get("名称", "").lower(): score += 10
        if keyword_lower in item.get("位置", "").lower(): score += 5
        if keyword_lower in item.get("文化背景", "").lower(): score += 3
        if any(keyword_lower in p.get("姓名", "").lower() for p in item.get("关联人物", [])): score += 5
        if score > 0:
            results.append({"type": "非遗项目", "data": item, "score": score})
    
    # 搜索民俗故事
    for item in KB.get("民俗故事", []):
        score = 0
        if keyword_lower in item.get("名称", "").lower(): score += 10
        if keyword_lower in item.get("内容", "").lower(): score += 5
        if score > 0:
            results.append({"type": "民俗故事", "data": item, "score": score})
    
    # 搜索传统技艺
    for item in KB.get("传统技艺", []):
        score = 0
        if keyword_lower in item.get("名称", "").lower(): score += 10
        if keyword_lower in item.get("文化内涵", "").lower(): score += 3
        if score > 0:
            results.append({"type": "传统技艺", "data": item, "score": score})
    
    # 搜索文化百科
    for item in KB.get("文化百科", []):
        score = 0
        if keyword_lower in item.get("名称", "").lower(): score += 10
        if keyword_lower in item.get("简介", "").lower(): score += 5
        if score > 0:
            results.append({"type": "文化百科", "data": item, "score": score})
    
    # 按相关性排序
    results.sort(key=lambda x: x["score"], reverse=True)
    return results

# ==================== 格式化输出 ====================
def format_heritage_response(item: Dict, include_guide: bool = False) -> str:
    """格式化非遗项目回答"""
    crafts = item.get("工艺流程", {})
    response = f"""
╔══════════════════════════════════════════════════════════════╗
║  📜 {item['名称']}                                              ║
║  🏷️ {item.get('级别', '非物质文化遗产')}                           ║
╚══════════════════════════════════════════════════════════════╝

🏛️【文化背景】
{item.get('文化背景', '')}

👤【关联人物】
"""
    for person in item.get("关联人物", []):
        response += f"   ★ {person['姓名']}（{person['时代']}）\n"
        response += f"     {person['贡献']}\n\n"
    
    response += "\n📜【历史故事】\n"
    for i, story in enumerate(item.get("历史故事", []), 1):
        if "时间" in story:
            response += f"   {i}. 【{story['时间']}】{story['事件']}\n"
        else:
            response += f"   {i}. {story.get('event', story.get('事件', ''))}\n"
    
    if crafts:
        response += f"\n🔨【工艺流程】{crafts.get('核心工艺', '')}\n"
        response += f"   共{crafts.get('工序数', '多')}道工序：\n"
        for step in crafts.get("主要工序", [])[:6]:
            response += f"   {step['步骤']}. {step['名称']}：{step['描述']}\n"
        if len(crafts.get("主要工序", [])) > 6:
            response += f"   ... 等共{len(crafts.get('主要工序', []))}道工序\n"
        if crafts.get("说明"):
            response += f"\n   说明：{crafts['说明']}\n"
    
    if "地域特色" in item:
        region = item["地域特色"]
        response += f"""
🎯【地域特色】
   📍 位置：{item.get('位置', '未知')}
   🎁 特产：{', '.join(region.get('特产', [])[:5])}
   🍜 美食：{', '.join(region.get('美食', [])[:5])}
   🏞️ 景点：{', '.join(region.get('景点', [])[:3])}
"""
        if region.get('交通'):
            response += f"   🚄 交通：{region['交通']}\n"
    
    if "传承现状" in item:
        response += f"\n📊【传承现状】\n   {item['传承现状']}\n"
    
    if include_guide and "相关视频" in item:
        response += f"\n🎬【相关资源】\n   📹 {item.get('相关视频', '')}\n"
        if "预约体验" in item:
            response += f"   🎫 {item.get('预约体验', '')}\n"
    
    return response

def format_folklore_response(item: Dict) -> str:
    """格式化民俗故事"""
    return f"""
╔══════════════════════════════════════════════════════════════╗
║  📖 {item['名称']}                                              ║
╚══════════════════════════════════════════════════════════════╝

{item.get('内容', '')}

📍 流传地区：{item.get('流传地区', '全国')}
"""

def format_craft_response(item: Dict) -> str:
    """格式化传统技艺"""
    response = f"""
╔══════════════════════════════════════════════════════════════╗
║  🎨 {item['名称']}                                              ║
╚══════════════════════════════════════════════════════════════╝

📜【起源】
   {item.get('起源', '不详')}

📖【文化内涵】
   {item.get('文化内涵', '')}

"""
    if "主要结法" in item:
        response += f"🔧【主要技法】\n   {', '.join(item['主要结法'])}\n"
    if "主要流派" in item:
        response += f"🏛️【主要流派】\n   {', '.join(item['主要流派'])}\n"
    return response

def format_encyclopedia_response(item: Dict) -> str:
    """格式化文化百科"""
    response = f"""
╔══════════════════════════════════════════════════════════════╗
║  📚 {item['名称']}                                              ║
║  🏷️ {item.get('分类', '文化百科')}                                 ║
╚══════════════════════════════════════════════════════════════╝

{item.get('简介', '')}

"""
    if "主要内容" in item:
        response += f"📌【主要内容】\n   {', '.join(item['主要内容'])}\n"
    if "主要书体" in item:
        response += f"🖌️【主要书体】\n   {', '.join(item['主要书体'])}\n"
    if "相关非遗" in item:
        response += f"\n🔗【相关非遗】\n"
        for n in item['相关非遗']:
            response += f"   • {n}\n"
    return response

def format_route_response(route: Dict) -> str:
    """格式化路线推荐"""
    response = f"""
╔══════════════════════════════════════════════════════════════╗
║  🗺️ {route['名称']}                                              ║
╚══════════════════════════════════════════════════════════════╝

⏱️ 建议游玩：{route.get('天数', 2)}天 | 难度：{route.get('难度', '初级')} | 适合：{route.get('适合人群', '所有人')}
💰 预算参考：{route.get('预算参考', '待定')}

🗓️【行程安排】
"""
    for day in route.get("路线", []):
        response += f"\n   Day {day['天数']} - {day['主题']}\n"
        for i, spot in enumerate(day.get("景点", []), 1):
            response += f"      {i}. {spot}\n"
    
    if "特色体验" in route:
        response += f"\n✨【特色体验】\n"
        for exp in route.get("特色体验", []):
            response += f"   ★ {exp}\n"
    
    if "美食推荐" in route:
        response += f"\n🍜【美食推荐】\n   {', '.join(route['美食推荐'][:5])}\n"
    
    if "住宿建议" in route:
        response += f"\n🏨【住宿建议】\n   {', '.join(route['住宿建议'])}\n"
    
    if "注意事项" in route:
        response += f"\n⚠️【注意事项】\n   {route['注意事项']}\n"
    
    return response

def format_quiz_response(quiz: Dict, question_num: int) -> str:
    """格式化Quiz题目"""
    response = f"""
╔══════════════════════════════════════════════════════════════╗
║  🎯 文化小测验 第{question_num}题                                  ║
╚══════════════════════════════════════════════════════════════╝

📝 {quiz['问题']}

"""
    for i, option in enumerate(quiz['选项'], 1):
        response += f"   {i}. {option}\n"
    
    return response

# ==================== API路由 ====================

@app.get("/")
async def root():
    """首页信息"""
    return {
        "name": "智能文化平台 v2.0",
        "version": "2.0.0",
        "description": "集知识库、智能导览、文化问答、内容生成、路线推荐、互动quiz于一体",
        "features": [
            "📚 知识库 - 10+非遗项目、5+民俗故事、3+文化百科",
            "🗺️ 路线推荐 - 6条精选文化旅游路线",
            "🤖 智能问答 - 五大维度深入解答",
            "📝 内容生成 - AI创作文章/故事/路线",
            "🎯 文化quiz - 互动答题学文化",
            "🎧 智能导览 - 语音文字双模式"
        ],
        "stats": {
            "非遗项目": len(KB.get("非遗项目", [])),
            "民俗故事": len(KB.get("民俗故事", [])),
            "文化百科": len(KB.get("文化百科", [])),
            "路线推荐": len(KB.get("路线推荐", [])),
            "知识quiz": len(KB.get("文化quiz", []))
        }
    }

# -------- 知识库 --------
@app.get("/api/heritage")
async def get_heritage_list(category: Optional[str] = None):
    """获取非遗项目列表"""
    items = KB.get("非遗项目", [])
    if category:
        items = [i for i in items if i.get("类别") == category]
    return [
        {"id": item["id"], "名称": item["名称"], "类别": item.get("类别", ""), "级别": item.get("级别", "")}
        for item in items
    ]

@app.get("/api/heritage/{item_id}")
async def get_heritage_detail(item_id: str):
    """获取非遗项目详情"""
    for item in KB.get("非遗项目", []):
        if item["id"] == item_id:
            return item
    raise HTTPException(status_code=404, detail="项目未找到")

@app.get("/api/folklore")
async def get_folklore_list():
    """获取民俗故事列表"""
    return KB.get("民俗故事", [])

@app.get("/api/encyclopedia")
async def get_encyclopedia_list():
    """获取文化百科列表"""
    return [
        {"id": item["id"], "名称": item["名称"], "分类": item.get("分类", "")}
        for item in KB.get("文化百科", [])
    ]

# -------- 搜索 --------
@app.get("/api/search")
async def search(query: str = Query(..., description="搜索关键词")):
    """综合搜索"""
    results = search_knowledge(query)
    return {
        "query": query,
        "total": len(results),
        "results": [
            {"type": r["type"], "score": r["score"], "data": r["data"]}
            for r in results[:10]
        ]
    }

# -------- 智能问答 --------
@app.post("/api/chat")
async def chat(request: ChatRequest):
    """智能问答（核心功能）"""
    message = request.message.strip()
    
    # 1. 知识库搜索
    kb_results = search_knowledge(message)
    
    if kb_results:
        first_result = kb_results[0]
        item = first_result["data"]
        item_type = first_result["type"]
        
        if item_type == "非遗项目":
            formatted = format_heritage_response(item, include_guide=True)
        elif item_type == "民俗故事":
            formatted = format_folklore_response(item)
        elif item_type == "传统技艺":
            formatted = format_craft_response(item)
        elif item_type == "文化百科":
            formatted = format_encyclopedia_response(item)
        else:
            formatted = str(item)
        
        if len(kb_results) > 1:
            formatted += f"\n\n💡 还有{len(kb_results)-1}个相关结果："
            for r in kb_results[1:5]:
                name = r['data'].get('名称', r['data'].get('名称', '未知'))
                formatted += f"\n   • {name}（{r['type']}）"
        
        return {
            "answer": formatted,
            "source": "knowledge_base",
            "count": len(kb_results),
            "type": item_type
        }
    
    # 2. AI增强回答
    system_prompt = """你是一个专业的地方文化与非物质文化遗产顾问。

当用户询问地名或非遗项目时，请从以下五个维度进行详细回答：

1. 【文化背景】- 地理位置、民俗风情、名称由来
2. 【关联人物】- 历史名人、重大事件中的关键人物
3. 【历史故事】- 建制沿革、重大事件、传说典故
4. 【工艺流程】- 传统技艺、特产制作过程
5. 【地域特色】- 风景名胜、特色美食、文化符号

请用丰富、生动的语言描述，让用户仿佛身临其境般感受地方文化的魅力。

如果不确定某项信息，请诚实说明，不要编造。"""

    ai_answer = call_qwen(message, system_prompt)
    return {"answer": ai_answer, "source": "ai", "count": 0, "type": "ai"}

# -------- AI对话 --------
@app.get("/api/ai-chat")
async def ai_chat(
    message: str = Query(..., description="用户问题"),
    mode: str = Query("culture", description="对话模式: culture/guide/story/route")
):
    """AI对话（多种模式）"""
    modes = {
        "culture": "你是一个博学多才的地方文化专家，请用生动有趣的方式回答关于非遗、传统工艺、民俗文化的问题。",
        "guide": "你是一个专业的文化导游，请用简洁明了、富有感染力的语言介绍景点和文化。",
        "story": "你是一个会讲故事的人，请用引人入胜的方式讲述民间故事和传说。",
        "route": "你是一个资深的旅行规划师，请为用户推荐合理的旅游路线和实用建议。"
    }
    
    system_prompt = modes.get(mode, modes["culture"])
    answer = call_qwen(message, system_prompt)
    return {"answer": answer, "message": message, "mode": mode}

# -------- 内容生成 --------
@app.post("/api/generate")
async def generate_content(request: GenerateRequest):
    """内容生成"""
    topic = request.topic
    content_type = request.content_type
    
    prompts = {
        "article": f"请撰写一篇关于'{topic}'的详细介绍文章，包含文化背景、历史渊源、工艺特色、文化价值等内容。",
        "story": f"请讲述一个关于'{topic}'的民间故事或传说，要求情节生动、富有文化内涵。",
        "itinerary": f"请为'{topic}'设计一条文化旅游路线，包含每日行程、景点推荐、特色体验、美食住宿建议。",
        "introduction": f"请用通俗易懂的语言介绍'{topic}'，让普通读者也能理解和欣赏。",
        "poem": f"请为'{topic}'创作一首古风诗词或对联，要体现文化内涵和意境。",
        "quiz": f"请为'{topic}'设计3道有趣的文化知识问答题目，包含问题和选项。"
    }
    
    prompt = prompts.get(content_type, prompts["article"])
    
    system_prompt = """你是一个专业的文化旅游内容创作者。请生成高质量的内容：
1. 语言生动，富有感染力
2. 融入丰富的历史文化知识
3. 提供实用的旅游信息
4. 内容真实可信，不要编造"""
    
    result = call_qwen(prompt, system_prompt)
    return {"content": result, "type": content_type, "topic": topic}

# -------- 路线推荐 --------
@app.get("/api/routes")
async def get_routes(
    days: Optional[int] = Query(None, description="游玩天数"),
    difficulty: Optional[str] = Query(None, description="难度级别"),
    region: Optional[str] = Query(None, description="地区")
):
    """获取路线推荐"""
    routes = KB.get("路线推荐", [])
    
    if days:
        routes = [r for r in routes if r.get("天数") == days]
    if difficulty:
        routes = [r for r in routes if r.get("难度") == difficulty]
    if region:
        routes = [r for r in routes if region in str(r)]
    
    return routes

@app.get("/api/routes/{route_id}")
async def get_route_detail(route_id: str):
    """获取路线详情"""
    for route in KB.get("路线推荐", []):
        if route["id"] == route_id:
            return route
    raise HTTPException(status_code=404, detail="路线未找到")

@app.post("/api/routes/recommend")
async def recommend_route(query: RouteQuery):
    """智能路线推荐"""
    routes = KB.get("路线推荐", [])
    
    # 根据条件筛选
    if query.days:
        routes = [r for r in routes if r.get("天数") == query.days]
    if query.difficulty:
        routes = [r for r in routes if r.get("难度") == query.difficulty]
    if query.region:
        routes = [r for r in routes if query.region.lower() in str(r).lower()]
    
    if not routes:
        return {"message": "未找到符合条件的路线，请尝试其他条件。", "routes": []}
    
    return {
        "message": f"为您找到{len(routes)}条推荐路线",
        "routes": routes
    }

@app.post("/api/routes/smart-recommend")
async def smart_recommend_route(query: SmartRouteQuery):
    """AI智能路线推荐 - 基于用户偏好生成个性化路线"""
    
    # 先从知识库筛选基础路线
    routes = KB.get("路线推荐", [])
    matched_routes = []
    
    # 根据目的地匹配
    if query.destination:
        dest = query.destination.lower()
        for r in routes:
            route_str = json.dumps(r, ensure_ascii=False).lower()
            if dest in route_str:
                matched_routes.append(r)
    
    # 根据天数筛选
    if query.duration:
        matched_routes = [r for r in matched_routes if r.get("天数") == query.duration]
    
    # 根据难度筛选
    if query.difficulty:
        matched_routes = [r for r in matched_routes if r.get("难度") == query.difficulty]
    
    # 如果没有匹配，返回所有路线
    if not matched_routes:
        matched_routes = routes[:3]
    
    # 调用AI生成个性化推荐
    system_prompt = """你是一个专业的文化旅游规划师。请根据用户的需求，生成个性化的旅行路线推荐。

请用JSON格式回复，包含以下字段：
{
    "summary": "路线总览（1-2句话）",
    "highlights": ["亮点1", "亮点2", "亮点3"],
    "route": {
        "天数": 建议天数,
        "每日行程": [
            {
                "day": 1,
                "主题": "今日主题",
                "上午": "安排",
                "下午": "安排", 
                "晚上": "安排（可选）",
                "住宿": "推荐住宿",
                "tips": "小贴士"
            }
        ]
    },
    "budget_tips": "预算建议",
    "precautions": ["注意事项1", "注意事项2"],
    "cultural_experiences": ["文化体验1", "文化体验2"]
}

请确保回复是有效的JSON格式，不要包含其他内容。"""
    
    # 构建用户查询描述
    user_query_parts = []
    if query.departure:
        user_query_parts.append(f"出发地：{query.departure}")
    if query.destination:
        user_query_parts.append(f"目的地：{query.destination}")
    if query.duration:
        user_query_parts.append(f"游玩天数：{query.duration}天")
    if query.start_date:
        user_query_parts.append(f"出发日期：{query.start_date}")
    if query.preferences:
        user_query_parts.append(f"偏好：{query.preferences}")
    if query.difficulty:
        user_query_parts.append(f"难度偏好：{query.difficulty}")
    if query.budget:
        user_query_parts.append(f"预算：{query.budget}")
    if query.travelers:
        user_query_parts.append(f"同行人：{query.travelers}")
    
    user_query = "、".join(user_query_parts) if user_query_parts else "请推荐一条文化之旅路线"
    
    # 获取知识库中的非遗信息作为参考
    heritage_info = ""
    for item in KB.get("非遗项目", [])[:5]:
        heritage_info += f"- {item['名称']}（{item.get('位置', '全国')}）：{item.get('文化背景', '')[:100]}...\n"
    
    prompt = f"""用户需求：{user_query}

参考知识库中的非遗项目：
{heritage_info}

请根据用户需求和知识库信息，生成一条包含文化体验的旅行路线推荐。

要求：
1. 结合用户偏好和知识库中的非遗项目
2. 路线应包含具体的景点、美食、体验活动
3. 考虑季节因素（当前是{datetime.now().strftime('%Y年%m月')}）
4. 突出文化内涵和特色体验"""
    
    try:
        ai_response = call_qwen(prompt, system_prompt)
        
        # 尝试解析AI响应
        try:
            # 尝试提取JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                route_plan = json.loads(json_match.group())
            else:
                route_plan = {"summary": ai_response, "highlights": [], "route": None}
        except:
            route_plan = {"summary": ai_response, "highlights": [], "route": None}
        
        return {
            "success": True,
            "query": {
                "departure": query.departure,
                "destination": query.destination,
                "duration": query.duration,
                "preferences": query.preferences
            },
            "ai_recommendation": route_plan,
            "matched_routes": matched_routes[:3] if matched_routes else [],
            "message": "已为您生成个性化路线推荐"
        }
        
    except Exception as e:
        # 如果AI调用失败，返回基础路线
        return {
            "success": False,
            "message": "AI推荐暂时不可用，以下是为您筛选的路线",
            "matched_routes": matched_routes[:3] if matched_routes else routes[:3],
            "error": str(e)
        }

# -------- 收藏夹 --------
favorites = []

@app.get("/api/favorites")
async def get_favorites():
    """获取收藏列表"""
    return favorites

@app.post("/api/favorites")
async def add_favorite(item: Dict = Body(...)):
    """添加收藏"""
    if item not in favorites:
        favorites.append(item)
        return {"message": "收藏成功", "favorites": favorites}
    return {"message": "已收藏", "favorites": favorites}

@app.delete("/api/favorites/{item_id}")
async def remove_favorite(item_id: str):
    """移除收藏"""
    global favorites
    favorites = [f for f in favorites if f.get("id") != item_id]
    return {"message": "已取消收藏", "favorites": favorites}

# -------- 统计 --------
@app.get("/api/stats")
async def get_stats():
    """获取平台统计"""
    return {
        "非遗项目": len(KB.get("非遗项目", [])),
        "民俗故事": len(KB.get("民俗故事", [])),
        "传统技艺": len(KB.get("传统技艺", [])),
        "文化百科": len(KB.get("文化百科", [])),
        "路线推荐": len(KB.get("路线推荐", [])),
        "知识quiz": len(KB.get("文化quiz", [])),
        "收藏数": len(favorites)
    }

# -------- 天气查询 --------
def get_city_code(city_name: str) -> str:
    """获取城市编码（简化版）"""
    city_codes = {
        "北京": "110000", "上海": "310000", "广州": "440100", "深圳": "440300",
        "杭州": "330100", "南京": "320100", "苏州": "320500", "成都": "510100",
        "重庆": "500000", "西安": "610100", "武汉": "420100", "长沙": "430100",
        "郑州": "410100", "青岛": "370200", "大连": "210200", "厦门": "350200",
        "天津": "120000", "沈阳": "210100", "哈尔滨": "230100", "长春": "220100",
        "石家庄": "130100", "太原": "140100", "济南": "370100", "南昌": "360100",
        "合肥": "340100", "福州": "350100", "南宁": "450100", "贵阳": "520100",
        "昆明": "530100", "拉萨": "540100", "兰州": "620100", "西宁": "630100",
        "银川": "640100", "乌鲁木齐": "650100", "呼和浩特": "150100",
        "景德镇": "360200", "宜兴": "320200", "茅台": "520300"
    }
    return city_codes.get(city_name, "")

def get_weather_icon(weather: str) -> str:
    """获取天气图标"""
    weather_icons = {
        "晴": "☀️", "多云": "⛅", "阴": "☁️", "小雨": "🌧️", "中雨": "🌧️",
        "大雨": "⛈️", "暴雨": "⛈️", "雷阵雨": "⛈️", "小雪": "🌨️", "中雪": "❄️",
        "大雪": "❄️", "雾": "🌫️", "霾": "🌫️", "沙尘": "🌪️", "雾霾": "🌫️"
    }
    return weather_icons.get(weather, "🌤️")

@app.get("/api/weather")
async def get_weather(city: str = Query(..., description="城市名称")):
    """获取实时天气（高德API）"""
    city_code = get_city_code(city)
    
    if not city_code:
        # 尝试通过地理编码获取城市编码
        try:
            geo_url = f"https://restapi.amap.com/v3/geocode/geo?address={city}&key={AMAP_KEY}"
            geo_response = requests.get(geo_url, timeout=5)
            geo_data = geo_response.json()
            if geo_data.get("status") == "1" and geo_data.get("geocodes"):
                adcode = geo_data["geocodes"][0].get("adcode", "")
                if adcode:
                    city_code = adcode
        except:
            pass
    
    if not city_code:
        return {"error": f"未找到城市'{city}'的编码，请尝试输入更具体的城市名", "success": False}
    
    try:
        # 获取实时天气
        params = {"key": AMAP_KEY, "city": city_code, "extensions": "base"}
        response = requests.get(AMAP_WEATHER_URL, params=params, timeout=10)
        data = response.json()
        
        if data.get("status") == "1" and data.get("lives"):
            live = data["lives"][0]
            weather = live.get("weather", "未知")
            
            return {
                "success": True,
                "city": live.get("city", city),
                "weather": weather,
                "icon": get_weather_icon(weather),
                "temperature": live.get("temperature", "--"),
                "wind_direction": live.get("winddirection", ""),
                "wind_power": live.get("windpower", ""),
                "humidity": live.get("humidity", ""),
                "report_time": live.get("reporttime", ""),
                "tips": f"今日{weather}，气温{live.get('temperature', '--')}℃，{live.get('winddirection', '')}风{live.get('windpower', '')}级"
            }
        else:
            return {"error": "获取天气信息失败", "success": False, "info": data.get("info", "")}
    except Exception as e:
        return {"error": f"天气服务暂时不可用：{str(e)[:50]}", "success": False}

@app.get("/api/weather/forecast")
async def get_weather_forecast(city: str = Query(..., description="城市名称")):
    """获取天气预报（高德API）"""
    city_code = get_city_code(city)
    
    if not city_code:
        try:
            geo_url = f"https://restapi.amap.com/v3/geocode/geo?address={city}&key={AMAP_KEY}"
            geo_response = requests.get(geo_url, timeout=5)
            geo_data = geo_response.json()
            if geo_data.get("status") == "1" and geo_data.get("geocodes"):
                adcode = geo_data["geocodes"][0].get("adcode", "")
                if adcode:
                    city_code = adcode
        except:
            pass
    
    if not city_code:
        return {"error": f"未找到城市'{city}'", "success": False}
    
    try:
        # 获取天气预报
        params = {"key": AMAP_KEY, "city": city_code, "extensions": "all"}
        response = requests.get(AMAP_WEATHER_URL, params=params, timeout=10)
        data = response.json()
        
        if data.get("status") == "1":
            forecasts = []
            if data.get("forecasts"):
                for f in data["forecasts"][0].get("casts", []):
                    day_weather = f.get("dayweather", "未知")
                    forecasts.append({
                        "date": f.get("date", ""),
                        "week": f.get("week", ""),
                        "day_weather": day_weather,
                        "day_weather_icon": get_weather_icon(day_weather),
                        "night_weather": f.get("nightweather", "未知"),
                        "night_weather_icon": get_weather_icon(f.get("nightweather", "")),
                        "day_temp": f.get("daytemp", "--"),
                        "night_temp": f.get("nighttemp", "--"),
                        "day_wind": f.get("daywind", ""),
                        "night_wind": f.get("nightwind", ""),
                        "day_power": f.get("daypower", ""),
                    })
            
            return {
                "success": True,
                "city": city,
                "forecasts": forecasts
            }
        else:
            return {"error": "获取预报失败", "success": False}
    except Exception as e:
        return {"error": f"天气服务暂时不可用", "success": False}

# ==================== 启动 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
