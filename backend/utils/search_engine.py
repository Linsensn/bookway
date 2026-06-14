import json
import hashlib
import asyncio
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from redis.asyncio import Redis
from loguru import logger

from models.book import Book
from models.pending_book import PendingBook, PendingBookStatus
from schemas.schema_search_engine import SearchEngineResult
from utils.llm_engine import LLMEngine
from schemas.cv import SearchLevelEnum
from crud.crud_book import get_book_by_title_exact, get_all_books_basic_info
from crud.crud_book import get_book_by_id 
from utils.levenshtein import OCRMatcher

class SearchEngine:
    """
    异步检索与决策中枢 (务实重构版)
    Level 1 (正式库): SQL 书名精确匹配
    Level 2 (正式库): Levenshtein 宽容模糊匹配
    Level 3 (待确认库): LLM 语义纠错与自动晋升
    """
    def __init__(self, db: Session, redis_client: Redis, app_state, llm_engine: Optional[LLMEngine] = None):
        self.db = db
        self.redis = redis_client
        self.app_state = app_state
        self.llm_engine = llm_engine

    async def triple_stage_search(self, ocr_text: str, device_id: str, track_id: str, ocr_conf: float, enable_llm: bool = True) -> SearchEngineResult:
        ocr_text = ocr_text.strip()
        if not ocr_text or len(ocr_text) < 2:
            return self._build_empty_result()

        cache_key = f"book:search:track:{track_id}"

        # Redis 高速缓存 (TTL=300s)
        try:
            cached_data = await self.redis.get(cache_key)
            if cached_data:
                cached_result = SearchEngineResult.model_validate_json(cached_data)
                # 计算缓存中的有效书名长度（如果缓存的是"未知书籍"，则认为其有效信息量为 0）
                cached_valid_len = 0 if cached_result.title == "未知书籍" else len(cached_result.title)
                # 如果新帧并未变得更清晰，且识别出的文字并没有变长，则沿用缓存
                if ocr_conf <= cached_result.cached_ocr_conf + 0.15 and len(ocr_text) <= cached_valid_len:
                    return cached_result
                else:
                    logger.info(f"[SearchEngine] Track {track_id} 画面质量或信息量提升，击穿旧缓存重试")
        except Exception as e:
            logger.warning(f"[SearchEngine] Redis 缓存读取异常: {e}")

        # 针对正式书库 (Book) 的 SQL 精确匹配 
        book = get_book_by_title_exact(self.db, ocr_text)
        
        if book:
            logger.info(f"[SearchEngine] Level-1 精确命中: {ocr_text}")
            result = self._to_result(book, 1.0, SearchLevelEnum.SQL.value)
            result.cached_ocr_conf = ocr_conf
            await self._cache_result(cache_key, result)
            return result

        #  针对正式书库 (Book) 的宽容模糊纠错 
        book, similarity = await self._fuzzy_match(ocr_text, threshold=0.6)
        if book:
            logger.info(f"[SearchEngine] Level-2 模糊命中: {ocr_text} -> {book.title}, 相似度: {similarity:.2f}")
            result = self._to_result(book, similarity, SearchLevelEnum.Levenshtein.value)
            result.cached_ocr_conf = ocr_conf
            await self._cache_result(cache_key, result)
            return result

        # 针对待确认书库 (PendingBook) 的 LLM 纠错与晋升
        if enable_llm and self.llm_engine:
            logger.info(f"[SearchEngine] Level-3 触发待确认库 LLM 纠错: {ocr_text}")
            llm_result = await self._llm_pending_match_and_record(ocr_text, device_id)
            if llm_result:
                llm_result.cached_ocr_conf = ocr_conf
                await self._cache_result(cache_key, llm_result)
                return llm_result
            
        # 即使没查到任何书，也要用更高的置信度更新缓存，防止每帧都击穿去查库
        empty_result = self._build_empty_result()
        empty_result.cached_ocr_conf = ocr_conf
        await self._cache_result(cache_key, empty_result)

        return empty_result

    async def _fuzzy_match(self, ocr_text: str, threshold: float) -> Tuple[Optional[Book], float]:
        # 直接从内存读取候选列表 
        candidates = self.app_state.book_candidates 
        # 将动态算出的距离传给 OCRMatcher
        match_result = await asyncio.to_thread(OCRMatcher.find_best_match, ocr_text, candidates, float('inf'))
    
        if match_result:
            matched_title, distance = match_result
            book = self.db.query(Book).filter(Book.title == matched_title).first()
            if book:
                # 将编辑距离再转回为外层需要的“相似度百分比”
                similarity = max(0.0, 1.0 - (distance / max(len(ocr_text), len(matched_title))))
                
                if similarity >= threshold:
                    return book, similarity
                    
        return None, 0.0

    async def _llm_pending_match_and_record(self, ocr_text: str, device_id: str) -> Optional[SearchEngineResult]:
        """
        利用大模型对错乱的 OCR 文本进行书名/作者/出版社提纯纠错。
        提取后直接介入 PendingBook (待确认库) 体系。
        """
        try:
            prompt = (
                f"这是一段从书脊上识别出来的粗糙OCR文本：'{ocr_text}'。请基于图书常识纠正错别字，提取出书名、作者和出版社。\n"
                "请严格遵循以下规则输出 JSON 格式（不要使用 Markdown 代码块）：\n"
                "1. title: 纠正后的书名\n"
                "2. author: 提取到的作者名。如果文本中没有作者信息，请严格填入 '未知'\n"
                "3. publisher: 提取到的出版社名。如果没有，请严格填入空字符串 ''\n"
                "JSON 示例: {\"title\": \"书名\", \"author\": \"未知\", \"publisher\": \"\"}"
            )
            try:
                response_json_str = await self.llm_engine.generate_json_response(prompt)
                llm_data = json.loads(response_json_str)
            except json.JSONDecodeError as e:
                logger.warning(f"[SearchEngine] 大模型返回 JSON 破损，降级处理。文本: {response_json_str}")
                # 发生解析错误时，将原 ocr 文本作为 title 强行降级，保证业务不中断
                llm_data = {"title": ocr_text, "author": "未知", "publisher": ""}

            clean_title = llm_data.get("title", ocr_text)
            
            # LLM 清洗后，先回到正式 Book 库查一次
            exist_in_book = self.db.query(Book).filter(Book.title == clean_title).first()
            if exist_in_book:
                logger.info(f"[SearchEngine] LLM 纠错结果已存在于正式库: '{ocr_text}' -> '{clean_title}'")
                # 因为大模型成功还原了正确的书名，我们赋一个中等偏上的置信度
                return self._to_result(exist_in_book, 0.85, SearchLevelEnum.LLM.value)

            # 正式库没查到，此时才去查待确认隔离区 (PendingBook)
            pending = self.db.query(PendingBook).filter(
                PendingBook.title == clean_title,
                PendingBook.status == PendingBookStatus.PENDING
            ).first()

            is_pending_flag = True

            if pending:
                # 触发 5 次扫描自动晋升机制
                pending.scan_count += 1
                logger.info(f"[SearchEngine] 待确认库频次累加: '{clean_title}', 进度: {pending.scan_count}/5")

                if pending.scan_count >= 5:
                    logger.info(f"[SearchEngine] '{clean_title}' 扫描达标，自动晋升为正式藏书")
                    
                    # 防止因多线程并发导致重复插入 Book
                    exist_in_book = self.db.query(Book).filter(Book.title == clean_title).first()
                    if not exist_in_book:
                        new_book = Book.from_pending(pending)
                        # 如果没有 ISBN，强制置为 None 
                        if not new_book.isbn or new_book.isbn.strip() == "":
                            new_book.isbn = None
                        self.db.add(new_book)
                        # 同步更新全局内存候选库
                        if hasattr(self.app_state, "book_candidates"):
                            self.app_state.book_candidates.append(clean_title)
                        
                    pending.status = PendingBookStatus.APPROVED
                    is_pending_flag = False 
            else:
                # 三级检索都在正式库没查到，且 pending 也没有，才新建
                logger.info(f"[SearchEngine] 捕获新生错漏书籍，落入待确认库: {clean_title}")
                new_pending = PendingBook(
                    title=clean_title,
                    author=llm_data.get("author", "未知"),
                    publisher=llm_data.get("publisher", ""),
                    search_keyword=ocr_text,
                    device_id=device_id,
                    status=PendingBookStatus.PENDING,
                    scan_count=1
                )
                self.db.add(new_pending)

            self.db.commit()

            return SearchEngineResult(
                matched_book_id=None, # Pending状态无正式Book ID
                title=clean_title,
                author=llm_data.get("author", "未知"),
                confidence=0.45,
                search_level=SearchLevelEnum.LLM.value,
                is_pending=is_pending_flag
            )

        except Exception as e:
            logger.error(f"[SearchEngine] LLM 纠错环节异常: {e}")
            self.db.rollback()
            return None

    async def _cache_result(self, key: str, result: SearchEngineResult):
        try:
            await self.redis.set(key, result.model_dump_json(), ex=300)
        except Exception as e:
            logger.warning(f"[SearchEngine] Redis 写入失败: {e}")

    def _to_result(self, book: Book, confidence: float, level: str) -> SearchEngineResult:
        return SearchEngineResult(
            matched_book_id=book.id,
            title=book.title,
            author=book.author,
            confidence=confidence,
            search_level=level,
            is_pending=False
        )

    def _build_empty_result(self) -> SearchEngineResult:
        return SearchEngineResult(
            matched_book_id=None,
            title="未知书籍",
            confidence=0.0,
            search_level=SearchLevelEnum.PRIMARY.value
        )