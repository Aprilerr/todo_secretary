import sqlite3
import os
import datetime
from datetime import timezone, timedelta

CST = timezone(timedelta(hours=8))

class TodoManager:
    def __init__(self, db_path=None):
        self.mysql_host = os.environ.get("MYSQL_HOST", "langbot_mysql")
        self.mysql_port = int(os.environ.get("MYSQL_PORT", 3306))
        self.mysql_user = os.environ.get("MYSQL_USER", "root")
        self.mysql_password = os.environ.get("MYSQL_PASSWORD", "root")
        self.mysql_db = os.environ.get("MYSQL_DATABASE", "langbot_todo")
        
        self.is_mysql = True

        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), "todo_secretary.db")
        self.db_path = db_path

        self._init_db()

    def _get_conn(self):
        if self.is_mysql:
            import pymysql
            return pymysql.connect(
                host=self.mysql_host,
                port=self.mysql_port,
                user=self.mysql_user,
                password=self.mysql_password,
                database=self.mysql_db,
                charset='utf8mb4',
                autocommit=True
            )
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        try:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS todos (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id VARCHAR(255) NOT NULL,
                        platform VARCHAR(64) DEFAULT 'person',
                        title TEXT NOT NULL,
                        status VARCHAR(32) DEFAULT 'pending',
                        reminder_time VARCHAR(64),
                        parent_id INT,
                        created_at VARCHAR(64),
                        completed_at VARCHAR(64)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS last_route (
                        id INT PRIMARY KEY,
                        user_id VARCHAR(255),
                        platform VARCHAR(64)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
            conn.close()
        except Exception as e:
            self.is_mysql = False
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS todos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        platform TEXT DEFAULT 'person',
                        title TEXT NOT NULL,
                        status TEXT DEFAULT 'pending',
                        reminder_time TEXT,
                        parent_id INTEGER,
                        created_at TEXT,
                        completed_at TEXT
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS last_route (
                        id INTEGER PRIMARY KEY,
                        user_id TEXT,
                        platform TEXT
                    )
                """)
                conn.commit()

    def save_last_route(self, user_id, platform):
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute("REPLACE INTO last_route (id, user_id, platform) VALUES (1, %s, %s)", (user_id, platform))
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("REPLACE INTO last_route (id, user_id, platform) VALUES (1, ?, ?)", (user_id, platform))
                conn.commit()

    def get_last_route(self):
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute("SELECT user_id, platform FROM last_route WHERE id=1")
                row = cursor.fetchone()
            conn.close()
            return row
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT user_id, platform FROM last_route WHERE id=1")
                row = cursor.fetchone()
            return row

    def get_due_reminders(self):
        now_str = datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute("SELECT id, user_id, platform, title, reminder_time FROM todos WHERE status='pending' AND reminder_time IS NOT NULL AND reminder_time <= %s", (now_str,))
                rows = cursor.fetchall()
            conn.close()
            return rows
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, user_id, platform, title, reminder_time FROM todos WHERE status='pending' AND reminder_time IS NOT NULL AND reminder_time <= ?", (now_str,))
                rows = cursor.fetchall()
            return rows

    def clear_reminder(self, todo_id):
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute("UPDATE todos SET reminder_time = NULL WHERE id = %s", (todo_id,))
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE todos SET reminder_time = NULL WHERE id = ?", (todo_id,))
                conn.commit()

    def add_todo(self, user_id, title, reminder_time=None, parent_id=None, platform='person'):
        now_str = datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO todos (user_id, platform, title, status, reminder_time, parent_id, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (user_id, platform, title, 'pending', reminder_time, parent_id, now_str)
                )
                todo_id = cursor.lastrowid
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO todos (user_id, platform, title, status, reminder_time, parent_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user_id, platform, title, 'pending', reminder_time, parent_id, now_str)
                )
                todo_id = cursor.lastrowid
                conn.commit()
                
        return {"id": todo_id, "reply": f"已成功添加待办事项：[{todo_id}] {title}"}

    def delete_by_ids(self, todo_ids, user_id=None):
        if not todo_ids:
            return "未指定要删除的待办事项"
        if isinstance(todo_ids, (int, str)):
            todo_ids = [todo_ids]
        
        cleaned_ids = []
        for item in todo_ids:
            try:
                cleaned_ids.append(int(item))
            except ValueError:
                pass
                
        if not cleaned_ids:
            return self.delete_by_title(str(todo_ids), user_id=user_id)

        placeholders = ','.join(['%s' if self.is_mysql else '?'] * len(cleaned_ids))
        
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute(f"SELECT id, title FROM todos WHERE id IN ({placeholders})", cleaned_ids)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到可删除的待办事项"
                cursor.execute(f"DELETE FROM todos WHERE id IN ({placeholders})", cleaned_ids)
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT id, title FROM todos WHERE id IN ({placeholders})", cleaned_ids)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到可删除的待办事项"
                cursor.execute(f"DELETE FROM todos WHERE id IN ({placeholders})", cleaned_ids)
                conn.commit()

        deleted_desc = ", ".join([f"[{r[0]}] {r[1]}" for r in rows])
        return f"已成功删除事项：{deleted_desc} ✅"

    def delete_by_title(self, title_kw, user_id=None):
        ph = '%s' if self.is_mysql else '?'
        params = [f"%{title_kw}%"]

        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute(f"SELECT id, title FROM todos WHERE title LIKE {ph} AND status='pending'", params)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到包含「{title_kw}」的待办事项"
                ids = [r[0] for r in rows]
                placeholders = ','.join(['%s'] * len(ids))
                cursor.execute(f"DELETE FROM todos WHERE id IN ({placeholders})", ids)
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT id, title FROM todos WHERE title LIKE {ph} AND status='pending'", params)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到包含「{title_kw}」的待办事项"
                ids = [r[0] for r in rows]
                placeholders = ','.join(['?'] * len(ids))
                cursor.execute(f"DELETE FROM todos WHERE id IN ({placeholders})", ids)
                conn.commit()
                
        deleted_desc = ", ".join([f"[{r[0]}] {r[1]}" for r in rows])
        return f"已成功删除事项：{deleted_desc} ✅"

    def complete_by_ids(self, todo_ids, user_id=None):
        if not todo_ids:
            return "未指定要标记完成的待办事项"
        if isinstance(todo_ids, (int, str)):
            todo_ids = [todo_ids]
            
        cleaned_ids = []
        for item in todo_ids:
            try:
                cleaned_ids.append(int(item))
            except ValueError:
                pass

        if not cleaned_ids:
            return self.complete_by_title(str(todo_ids), user_id=user_id)

        now_str = datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        placeholders = ','.join(['%s' if self.is_mysql else '?'] * len(cleaned_ids))
        
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                cursor.execute(f"SELECT id, title FROM todos WHERE id IN ({placeholders})", cleaned_ids)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到待办事项"
                cursor.execute(f"UPDATE todos SET status='completed', completed_at=%s WHERE id IN ({placeholders})", (now_str, *cleaned_ids))
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT id, title FROM todos WHERE id IN ({placeholders})", cleaned_ids)
                rows = cursor.fetchall()
                if not rows:
                    return f"未找到待办事项"
                cursor.execute(f"UPDATE todos SET status='completed', completed_at=? WHERE id IN ({placeholders})", (now_str, *cleaned_ids))
                conn.commit()

        desc = ", ".join([f"[{r[0]}] {r[1]}" for r in rows])
        return f"已成功标记完成：{desc} 🎉"

    def list_todos(self, user_id=None):
        # 兼容匹配 user_id 或公共 user_id='ALL'
        if self.is_mysql:
            conn = self._get_conn()
            with conn.cursor() as cursor:
                if user_id and user_id not in ['ALL', 'user']:
                    cursor.execute("SELECT id, title, reminder_time FROM todos WHERE status='pending' AND (user_id = %s OR user_id = 'ALL') ORDER BY id ASC", (user_id,))
                else:
                    cursor.execute("SELECT id, title, reminder_time FROM todos WHERE status='pending' ORDER BY id ASC")
                rows = cursor.fetchall()
            conn.close()
        else:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if user_id and user_id not in ['ALL', 'user']:
                    cursor.execute("SELECT id, title, reminder_time FROM todos WHERE status='pending' AND (user_id = ? OR user_id = 'ALL') ORDER BY id ASC", (user_id,))
                else:
                    cursor.execute("SELECT id, title, reminder_time FROM todos WHERE status='pending' ORDER BY id ASC")
                rows = cursor.fetchall()

        if not rows:
            return "当前没有未完成的待办事项！🎉"

        res = f"📋 当前共有 {len(rows)} 项待办事项：\n\n"
        for r in rows:
            rem_info = f" (⏰提醒:{r[2]})" if r[2] else ""
            res += f"[{r[0]}] {r[1]}{rem_info}\n"
        return res
