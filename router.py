#!/usr/bin/env python3
"""
SmartRouter - 智能 LLM 路由决策模块
只负责路由决策，不处理网络请求
"""

import os
import re
from typing import Optional, List, Dict, Any

# ===== 配置 =====
NEW_API_URL = os.environ.get(
    "NEW_API_URL", "http://127.0.0.1:30080/v1/chat/completions"
)
NEW_API_KEY = os.environ.get("NEW_API_KEY", "")

# ===== 模型配置 =====
# 免费/便宜优先，贵的放后面
MODELS = {
    # 免费/包月优先
    "simple": [
        "MiniMax-M2.5",  # 免费包月
        "GLM-5",  # 免费包月
        "SSY-DeepSeek-V3.2",  # SSY 便宜
        "SSY-GLM-5",  # SSY 便宜
    ],
    "medium": [
        "MiniMax-M2.5",  # 免费包月
        "GLM-5",  # 免费包月
        "SSY-Gemini-3-Flash",  # SSY 便宜
        "SSY-Kimi-K2.5",  # SSY 便宜
    ],
    "complex": [
        "MiniMax-M2.5",  # 免费包月，强
        "GLM-5",  # 免费包月
        "SSY-GPT-5.2",  # SSY 额度
        "SSY-Gemini-3-Flash",  # SSY 便宜
        "SSY-Kimi-K2.5",  # SSY 便宜
    ],
    "reasoning": [
        # 推理强
        "SSY-DeepSeek-V3.2",  # SSY 推理强
        "DeepSeek-V3.2",  # 官方
        "MiniMax-M2.5",  # 免费也能用
    ],
    "premium": [
        # 贵的模型，需要手动指定
        "claude-opus-4-6",  # Claude Opus
        "claude-opus-4-6-thinking",
    ],
}

# 获取所有已知模型列表
ALL_KNOWN_MODELS = set()
for models in MODELS.values():
    ALL_KNOWN_MODELS.update(models)

# ===== 关键词配置 =====
REASONING_KEYWORDS = [
    "prove",
    "theorem",
    "derive",
    "step by step",
    "chain of thought",
    "calculate",
    "solve",
    "math",
    "equation",
    "proof",
    "logical",
    "reasoning",
    "analyze",
    "compare",
    "contrast",
    "证明",
    "定理",
    "推导",
    "逐步",
    "思维链",
    "计算",
    "解",
    "数学",
    "方程",
    "推理",
    "分析",
    "比较",
    "对比",
    "思考",
]

CODE_KEYWORDS = [
    "function",
    "class",
    "import",
    "def",
    "async",
    "await",
    "const",
    "let",
    "var",
    "return",
    "```",
    "code",
    "programming",
    "debug",
    "error",
    "fix",
    "implement",
    "api",
    "database",
    "函数",
    "类",
    "代码",
    "编程",
    "调试",
    "错误",
    "修复",
    "实现",
    "接口",
    "数据库",
    "算法",
    "脚本",
]

CREATIVE_KEYWORDS = [
    "write",
    "story",
    "poem",
    "article",
    "blog",
    "creative",
    "essay",
    "novel",
    "script",
    "song",
    "lyrics",
    "draft",
    "写",
    "创作",
    "故事",
    "诗",
    "文章",
    "创意",
    "小说",
    "脚本",
    "歌词",
    "写作",
]

TECHNICAL_KEYWORDS = [
    "technical",
    "architecture",
    "system",
    "design",
    "protocol",
    "specification",
    "documentation",
    "engineering",
    "技术",
    "架构",
    "系统",
    "设计",
    "规范",
    "文档",
    "工程",
]

SIMPLE_KEYWORDS = [
    "hello",
    "hi",
    "hey",
    "weather",
    "time",
    "date",
    "what is",
    "who is",
    "how is",
    "thank",
    "thanks",
    "你好",
    "问候",
    "天气",
    "时间",
    "日期",
    "什么是",
    "谁",
    "嗨",
]


def analyze_request(prompt: str, system_prompt: str = "") -> dict:
    """分析请求，返回评分结果"""

    text = (system_prompt + " " + prompt).lower()
    prompt_lower = prompt.lower()

    # 1. 推理关键词检测
    reasoning_score = sum(1 for kw in REASONING_KEYWORDS if kw.lower() in prompt_lower)

    # 2. 代码关键词检测
    code_score = sum(1 for kw in CODE_KEYWORDS if kw.lower() in text)

    # 3. 创意关键词检测
    creative_score = sum(1 for kw in CREATIVE_KEYWORDS if kw.lower() in text)

    # 4. 技术关键词检测
    technical_score = sum(1 for kw in TECHNICAL_KEYWORDS if kw.lower() in text)

    # 5. 简单请求检测
    simple_score = sum(1 for kw in SIMPLE_KEYWORDS if kw.lower() in prompt_lower)

    # 6. Token 估算
    estimated_tokens = len(prompt) // 4

    # 7. 多步骤检测
    multi_step = bool(
        re.search(r"\d+\.|首先|然后|最后|step|first|then|next", prompt_lower)
    )

    # 8. 问题数量
    question_count = prompt.count("?") + prompt.count("？")

    # 9. 长度检测
    is_long = len(prompt) > 200

    # ===== 计算总分 =====
    score = 0

    # 推理任务 - 最高优先级
    if reasoning_score >= 2:
        score = 3  # REASONING
        reason = f"推理关键词 x{reasoning_score}"
    # 代码任务
    elif code_score >= 2:
        score = 2  # COMPLEX
        reason = f"代码关键词 x{code_score}"
    # 长上下文
    elif estimated_tokens > 500:
        score = 2  # COMPLEX
        reason = f"长文本 ({estimated_tokens} tokens)"
    # 技术文档
    elif technical_score >= 2:
        score = 2  # COMPLEX
        reason = f"技术关键词 x{technical_score}"
    # 创意写作
    elif creative_score >= 1:
        score = 2  # COMPLEX
        reason = f"创意写作"
    # 长内容
    elif is_long:
        score = 2  # COMPLEX
        reason = f"长内容 ({len(prompt)} chars)"
    # 多步骤任务
    elif multi_step:
        score = 1  # MEDIUM
        reason = "多步骤任务"
    # 简单问答
    elif simple_score >= 1 and len(prompt) < 50:
        score = 0  # SIMPLE
        reason = f"简单请求"
    # 复杂问题
    elif question_count >= 3:
        score = 1  # MEDIUM
        reason = f"多问题 (x{question_count})"
    else:
        score = 1  # MEDIUM
        reason = "默认"

    # 映射到 tier
    tier_map = {0: "simple", 1: "medium", 2: "complex", 3: "reasoning"}
    tier = tier_map.get(score, "medium")

    # 置信度
    confidence = min(0.5 + score * 0.15, 0.95)

    return {
        "tier": tier,
        "confidence": confidence,
        "reasoning": reason,
        "estimated_tokens": estimated_tokens,
        "scores": {
            "reasoning": reasoning_score,
            "code": code_score,
            "creative": creative_score,
            "technical": technical_score,
            "simple": simple_score,
        },
    }


def select_model(tier: str) -> str:
    """根据 tier 选择模型"""

    tier_models = MODELS.get(tier, MODELS["medium"])
    return tier_models[0]  # 返回第一个模型


def _extract_text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        texts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(item.get("text", ""))
        return " ".join(texts)
    return ""


def _extract_messages_content(messages: List[Dict]) -> tuple:
    prompt = ""
    system_prompt = ""
    if not messages:
        return prompt, system_prompt
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            prompt = _extract_text_from_content(content)
            break
    for msg in reversed(messages):
        if msg.get("role") == "system":
            content = msg.get("content", "")
            system_prompt = _extract_text_from_content(content)
            break
    return prompt, system_prompt


def route(messages: List[Dict], model: str = "auto") -> str:
    if model == "smart-premium":
        return "claude-opus-4-6"
    if model not in ("auto", "smart-auto") and model in ALL_KNOWN_MODELS:
        return model
    prompt, system_prompt = _extract_messages_content(messages)
    if not prompt:
        return select_model("medium")
    analysis = analyze_request(prompt, system_prompt)
    return select_model(analysis["tier"])


def get_route_info(messages: List[Dict], model: str = "auto") -> dict:
    prompt, system_prompt = _extract_messages_content(messages)
    if model == "smart-premium":
        return {
            "model": "claude-opus-4-6",
            "requested_model": model,
            "tier": "premium",
            "confidence": 1.0,
            "reasoning": "手动指定 premium 模型",
            "prompt_preview": prompt[:100] if prompt else "",
        }
    if model not in ("auto", "smart-auto") and model in ALL_KNOWN_MODELS:
        return {
            "model": model,
            "requested_model": model,
            "tier": "manual",
            "confidence": 1.0,
            "reasoning": "手动指定已知模型",
            "prompt_preview": prompt[:100] if prompt else "",
        }
    if not prompt:
        analysis = {
            "tier": "medium",
            "confidence": 0.5,
            "reasoning": "无内容，使用默认",
        }
    else:
        analysis = analyze_request(prompt, system_prompt)
    selected_model = select_model(analysis["tier"])
    return {
        "model": selected_model,
        "requested_model": model,
        "tier": analysis["tier"],
        "confidence": analysis["confidence"],
        "reasoning": analysis["reasoning"],
        "prompt_preview": prompt[:100] if prompt else "",
    }


if __name__ == "__main__":
    test_cases = [
        ([{"role": "user", "content": "你好"}], "simple"),
        ([{"role": "user", "content": "什么是AI？"}], "simple"),
        ([{"role": "user", "content": "帮我写一首诗"}], "complex"),
        ([{"role": "user", "content": "证明勾股定理"}], "reasoning"),
        ([{"role": "user", "content": "写一个Python函数来排序数组"}], "complex"),
        (
            [
                {"role": "system", "content": "你是一个助手"},
                {"role": "user", "content": "分析比较这两个技术的优缺点"},
            ],
            "reasoning",
        ),
        ([{"role": "user", "content": "帮我调试这段代码"}], "complex"),
        ([{"role": "user", "content": "用中文写一篇小说"}], "complex"),
    ]
    print("SmartRouter 路由测试\n" + "=" * 60)
    for messages, expected in test_cases:
        result = get_route_info(messages)
        status = "✓" if result["tier"] == expected else "✗"
        prompt = messages[-1].get("content", "")[:20]
        print(
            f"{status} [{expected:8}] {result['tier']:8} | {result['model']:20} | {result['reasoning']} | {prompt}"
        )
