r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\llm_engine.py
@Author  : 刘欣然
@Date    : 2026-06-11 16:08:28
@Desc    : 大模型业务逻辑封装引擎
"""

from openai import AsyncOpenAI
from config.settings import settings
from loguru import logger

class LLMEngine:
    def __init__(self):
        """初始化大模型客户端，全局复用这一个连接池"""
        self.client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL 
        )
        self.model_name = settings.LLM_MODEL_NAME

    async def generate_recommendation(self, book_title: str, author: str) -> str:
        """
        生成书籍推荐语
        """
        prompt = f"你是一个资深的书评人。请为《{book_title}》（作者：{author}）写一段大约50字的简短、吸引人的推荐语。如果不知道这本书，请根据书名推测可能的内容并给出泛用性推荐。"
        
        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "你是一个严谨且富有文采的AI阅读助手。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=150
        )
        
        return response.choices[0].message.content.strip()
    
    async def generate_json_response(self, prompt: str) -> str:
        """
        专门用于强制大模型返回 JSON 字符串的底层工具方法。
        不涉及任何具体业务，纯粹的格式限定。
        """
        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "你是一个数据清洗助手。你必须且只能输出合法的 JSON 格式数据，不要输出任何其他解释性文字，不要使用 Markdown 代码块包裹。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1, # 温度调低，保证输出极其稳定
            # 针对支持 response_format 的模型（如硅基流动/OpenAI），强制指定 JSON 模式
            response_format={"type": "json_object"} 
        )
        
        return response.choices[0].message.content.strip()