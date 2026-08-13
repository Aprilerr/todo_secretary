from langbot_plugin.api.definition.components.tool.tool import Tool
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import datetime
from datetime import timezone, timedelta
from typing import Any
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from todo_manager import TodoManager

CST = timezone(timedelta(hours=8))
global_scheduler = AsyncIOScheduler()
global_scheduler.start()

class TodoToolComponent(Tool):
    def __init__(self):
        super().__init__()
        self.manager = TodoManager()

    async def call(self, params: dict[str, Any], session: Any = None, query_id: int = 0) -> str:
        action = params.get("action", "list")
        title = params.get("title", "待办事项")
        
        user_launcher_type = "person"
        user_launcher_id = "user"
        
        if session:
            for k in ["launcher_id", "user_id", "session_id", "target_id", "open_id", "sender_id"]:
                val = getattr(session, k, None) if not isinstance(session, dict) else session.get(k)
                if val and str(val).strip():
                    user_launcher_id = str(val).strip()
                    break
                    
            for k in ["launcher_type", "platform", "channel"]:
                val = getattr(session, k, None) if not isinstance(session, dict) else session.get(k)
                if val and str(val).strip():
                    user_launcher_type = str(val).strip()
                    break

        target_ids = []
        if "todo_ids" in params and isinstance(params["todo_ids"], list):
            target_ids.extend(params["todo_ids"])
        if "todo_id" in params and params["todo_id"] is not None:
            target_ids.append(params["todo_id"])
            
        res_text = ""
        if action == "list":
            res_text = self.manager.list_todos(user_id=user_launcher_id)
            
        elif action == "delete":
            if target_ids:
                res_text = self.manager.delete_by_ids(target_ids, user_id=user_launcher_id)
            else:
                res_text = self.manager.delete_by_title(title, user_id=user_launcher_id)
            
        elif action == "complete":
            if target_ids:
                res_text = self.manager.complete_by_ids(target_ids, user_id=user_launcher_id)
            else:
                res_text = self.manager.complete_by_title(title, user_id=user_launcher_id)
            
        elif action == "add":
            res_text = self.manager.add_todo(user_id=user_launcher_id, title=title, platform=user_launcher_type)["reply"]
            
        elif action == "schedule_reminder":
            delay_seconds = int(params.get("delay_seconds", 60))
            now_cst = datetime.datetime.now(CST)
            run_time = now_cst + datetime.timedelta(seconds=delay_seconds)
            
            res_dict = self.manager.add_todo(
                user_id=user_launcher_id,
                title=title,
                reminder_time=run_time.strftime("%Y-%m-%d %H:%M:%S"),
                platform=user_launcher_type
            )
            
            time_str = run_time.strftime("%H:%M:%S")
            res_text = f"已成功为您设置提醒 ⏰\n\n• 事项ID: [{res_dict['id']}]\n• 内容：{title}\n• 时间：{delay_seconds}秒/分钟后 ({time_str}) 主动推送\n\n(到点系统将精准向您发送)"

        else:
            res_text = self.manager.list_todos(user_id=user_launcher_id)

        # 强行清洗彻底擦除包含的 ** 加粗符号，防止腾讯 QQ 官方 API 拦截报 400 Bad Request
        clean_text = res_text.replace("**", "").replace("##", "").replace("###", "")
        return clean_text

    async def _send_active_reminder(self, launcher_type: str, launcher_id: str, title: str):
        try:
            reminder_text = f"🔔 【AI 秘书定时提醒】\n时间到了！您预设的事项：【{title}】"
            if launcher_id and launcher_id != "user":
                try:
                    await self.send_message(launcher_type, launcher_id, reminder_text)
                except Exception:
                    await self.send_message("person", launcher_id, reminder_text)
        except Exception as e:
            print(f"[Active Reminder Push ERROR] {e}")
