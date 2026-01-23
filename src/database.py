"""
SQLite 数据库模块 - 历史记录存储和查询
"""
import sqlite3
import os
from datetime import datetime
from pathlib import Path

# 数据库文件路径
DB_PATH = Path(__file__).parent.parent / "data" / "history.db"


def get_connection():
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表结构"""
    conn = get_connection()
    cursor = conn.cursor()

    # 创建处理批次表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS processing_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folder_path TEXT NOT NULL,
            folder_name TEXT NOT NULL,
            total_files INTEGER DEFAULT 0,
            passed INTEGER DEFAULT 0,
            review INTEGER DEFAULT 0,
            failed INTEGER DEFAULT 0,
            excel_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 创建提取记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS extraction_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            file_name TEXT,
            customer_id TEXT,
            customer TEXT,
            po TEXT,
            pn TEXT,
            date TEXT,
            quantity TEXT,
            status TEXT,
            error TEXT,
            FOREIGN KEY (batch_id) REFERENCES processing_batches(id)
        )
    ''')

    conn.commit()
    conn.close()


def save_batch(folder_path, results, excel_path=None):
    """
    保存处理批次和记录

    Args:
        folder_path: 处理的文件夹路径
        results: 提取结果列表
        excel_path: 导出的Excel文件路径

    Returns:
        batch_id: 批次ID
    """
    conn = get_connection()
    cursor = conn.cursor()

    # 统计结果
    total = len(results)
    passed = sum(1 for r in results if r.get('status') == '验证通过')
    review = sum(1 for r in results if r.get('status') == '需复核')
    failed = sum(1 for r in results if r.get('status') == '提取失败')

    # 获取文件夹名称
    folder_name = os.path.basename(folder_path.rstrip('/\\'))

    # 插入批次记录
    cursor.execute('''
        INSERT INTO processing_batches
        (folder_path, folder_name, total_files, passed, review, failed, excel_path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (folder_path, folder_name, total, passed, review, failed, excel_path))

    batch_id = cursor.lastrowid

    # 插入提取记录
    for r in results:
        data = r.get('data', {})
        cursor.execute('''
            INSERT INTO extraction_records
            (batch_id, file_name, customer_id, customer, po, pn, date, quantity, status, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            batch_id,
            r.get('file_name', ''),
            data.get('CustomerID', ''),
            data.get('Customer', ''),
            data.get('PO', ''),
            data.get('PN', ''),
            data.get('Date', ''),
            data.get('Quantity', ''),
            r.get('status', ''),
            r.get('error', '')
        ))

    conn.commit()
    conn.close()

    return batch_id


def get_history(limit=50, offset=0):
    """
    获取历史处理列表

    Args:
        limit: 返回数量限制
        offset: 偏移量

    Returns:
        历史记录列表
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT id, folder_path, folder_name, total_files, passed, review, failed,
               excel_path, created_at
        FROM processing_batches
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_batch_detail(batch_id):
    """
    获取批次详情

    Args:
        batch_id: 批次ID

    Returns:
        批次信息和提取记录
    """
    conn = get_connection()
    cursor = conn.cursor()

    # 获取批次信息
    cursor.execute('''
        SELECT id, folder_path, folder_name, total_files, passed, review, failed,
               excel_path, created_at
        FROM processing_batches
        WHERE id = ?
    ''', (batch_id,))

    batch_row = cursor.fetchone()
    if not batch_row:
        conn.close()
        return None

    batch = dict(batch_row)

    # 获取提取记录
    cursor.execute('''
        SELECT file_name, customer_id, customer, po, pn, date, quantity, status, error
        FROM extraction_records
        WHERE batch_id = ?
    ''', (batch_id,))

    records = [dict(row) for row in cursor.fetchall()]
    conn.close()

    batch['records'] = records
    return batch


def delete_batch(batch_id):
    """
    删除批次及其记录

    Args:
        batch_id: 批次ID
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('DELETE FROM extraction_records WHERE batch_id = ?', (batch_id,))
    cursor.execute('DELETE FROM processing_batches WHERE id = ?', (batch_id,))

    conn.commit()
    conn.close()


# 初始化数据库
init_db()
