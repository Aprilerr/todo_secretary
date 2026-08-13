from langbot_plugin.api.definition.components.common.event_listener import EventListener
from langbot_plugin.api.entities import events
from langbot_plugin.api.entities.context import EventContext

from apscheduler.schedulers.asyncio import AsyncIOScheduler
import datetime
from datetime import timezone, timedelta
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from todo_manager import TodoManager

CST = timezone(timedelta(hours=8))

class TodoEventListener(EventListener):
    def __init__(self):
        super().__init__()
        self.manager = TodoManager()
        
        # 在常驻的 EventListener 进程中启动 DB Polling 定时守护引擎
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_job(self._check_and_push_due_reminders, 'interval', seconds=3)
        self.scheduler.start()
        print("[Failproof DB Polling Engine] Active reminder engine started successfully!")

        @self.handler(events.GroupMessageReceived)
        async def on_group_msg(event_context: EventContext):
            self._update_route(event_context)

        @self.handler(events.PersonMessageReceived)
        async def on_person_msg(event_context: EventContext):
            self._update_route(event_context)

    def _update_route(self, event_context: EventContext):
        try:
            event = event_context.event
            sender_id = str(getattr(event.sender, "id", getattr(event, "launcher_id", "")))
            launcher_type = str(getattr(event, "launcher_type", "person"))
            
            if sender_id and "websocket" not in sender_id:
                self.manager.save_last_route(sender_id, launcher_type)
        except Exception as e:
            print(f"[Route Update Error] {e}")

    async def _check_and_push_due_reminders(self):
        try:
            due_todos = self.manager.get_due_reminders()
            for todo in due_todos:
                todo_id, user_id, platform, title, rem_time = todo
                
                print(f"[DB Polling Engine Firing] Item ID [{todo_id}] '{title}' target: {platform}:{user_id}")
                
                reminder_text = f"🔔 【AI 秘书定时提醒】\n时间到了！您预设的事项：【{title}】"
                
                if user_id and user_id != "user" and "websocket" not in user_id:
                    try:
                        await self.send_message(platform, user_id, reminder_text)
                        print(f"[DB Polling Push SUCCESS] Sent to {user_id}")
                    except Exception as e:
                        try:
                            await self.send_message("person", user_id, reminder_text)
                        except Exception as e2:
                            print(f"[DB Polling Push Failed] {e2}")
                else:
                    last_route = self.manager.get_last_route()
                    if last_route:
                        r_user, r_plat = last_route
                        try:
                            await self.send_message(r_plat, r_user, reminder_text)
                            print(f"[DB Polling Push via Last Route SUCCESS] Sent to {r_user}")
                        except Exception as e:
                            print(f"[DB Polling Push via Last Route Failed] {e}")
                            
                self.manager.clear_reminder(todo_id)
        except Exception as e:
            print(f"[DB Polling Engine Error] {e}")
