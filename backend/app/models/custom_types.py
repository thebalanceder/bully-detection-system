"""
自定义SQLAlchemy类型
"""
from sqlalchemy import TypeDecorator, JSON
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
import json


class SafeJSON(TypeDecorator):
    """安全的JSON类型，自动处理NULL和空字符串"""
    impl = JSON
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, str):
            if value.strip() == '':
                return None
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return None
        return value





