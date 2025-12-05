from psycopg2 import pool
from contextlib import contextmanager
from config import DB_CONFIG
import atexit

import traceback
import logging

# 初始化全域連線池
connection_pool = pool.ThreadedConnectionPool(
    minconn=1,
    maxconn=20,
    **DB_CONFIG
)


@contextmanager
def get_db_conn():
    """
    從連線池取得一條連線，確保用完後歸還。
    搭配 with 使用：
    with get_db_conn() as conn:
        ...
    """
    conn = connection_pool.getconn()    # 1. 從連線池取得連線
    try:
        yield conn                      # 2. 提供連線給 with 區塊使用
    except Exception as e:
        conn.rollback()                 # 3. 發生錯誤時回滾
        traceback.print_exc()
        logging.error(f"Database error: {e}")
        raise
    else:
        conn.commit()                   # 4. 沒有錯誤時提交
    finally:
        connection_pool.putconn(conn)   # 5. 歸還連線到連線池
            
@atexit.register
def close_pool():
    if connection_pool:
        connection_pool.closeall()
        logging.info("PostgreSQL connection pool closed.")
        