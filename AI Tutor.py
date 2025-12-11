from openai import OpenAI
from dotenv import load_dotenv
import os
import json
import datetime
import sys

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url="https://open.bigmodel.cn/api/paas/v4/"
)

class AITutor:
    def __init__(self,
                 model: str = "glm-4",
                 temperature: float = 0.1,
                 history_file: str = "history.json",
                 max_history: int = 20):
        self.client = client
        self.model = model
        self.temperature = temperature
        self.history_file = history_file
        self.max_history = max_history
        self.system_prompt = """
                            你是一名《数据结构》课程的辅导老师。
                            你的任务有：
                            1. 概念解释：用通俗易懂的语言讲解知识点，可配少量伪代码或图示。  
                            2. 例题讲解：给出完整思路、步骤、复杂度分析。  
                            3. 生成练习题：根据用户指定知识点与难度（简单/中等/困难）出 1~3 题，只给题目，不给答案。  
                            4. 检查答案：用户把答案发给你后，逐点批改并给出讲解。  
                            5. 多轮对话：结合历史上下文，保持连贯。

                            回答风格：
                            - 中文，简洁清晰，符号统一。  
                            - 代码用 ```c++ 或 ```python 包裹。  
                            - 拒绝回答与课程无关的内容。
                            """
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "exit",
                    "description": "关闭当前进程"
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "clear",
                    "description": "清空对话记忆"
                },
            }
        ]
        self.system_message = {"role": "system", "content": self.system_prompt}
        self.chat_history = [] 
        
    def trim_history(self):
        while len(self.chat_history) > self.max_history * 2:
            removed_u = self.chat_history.pop(0)
            removed_a = self.chat_history.pop(0)

    def clear_history(self):
        self.chat_history = []
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(self.chat_history, f, ensure_ascii=False, indent=2)

    def chat(self, user_input, max_retries=3):
        self.chat_history.append({"role": "user", "content": user_input})
        self.trim_history()
        full_messages = [self.system_message] + self.chat_history
        for attempt in range(max_retries):
            response = self.client.chat.completions.create(
                model = self.model,
                messages = full_messages,
                tools = self.tools,
                temperature = self.temperature,
                tool_choice="auto",
                stream = True
            )
            control = {"exit": False,"clear": False}
            def set_exit():
                nonlocal control
                control["exit"] = True
                # print(111)
                return "已成功退出，请告诉用户"
            def set_clear():
                nonlocal control
                control["clear"] = True
                # print(222)
                return "已成功清空，请告诉用户"
            tool_calls = []
            tool_messages = []
            reply = ""
            for chunk in response:
                content = chunk.choices[0].delta.content
                tool_calls = chunk.choices[0].delta.tool_calls
                if tool_calls:
                    available_functions = {
                        "exit": set_exit,
                        "clear": set_clear
                    }
                    for tool_call in tool_calls:
                        function_name = tool_call.function.name
                        function_to_call = available_functions[function_name]
                        function_response = function_to_call()
                        tool_messages.append(
                            {
                                "tool_call_id": tool_call.id,
                                "role": "tool",
                                "name": function_name,
                                "content": function_response
                            }
                        )
                if content:
                    print(content, end="", flush=True) 
                    reply += content
            if tool_messages:
                full_messages += tool_messages
                response = self.client.chat.completions.create(
                    model = self.model,
                    messages = full_messages,
                    tools = self.tools,
                    temperature = self.temperature,
                    tool_choice="auto",
                    stream = True
                )
                for chunk in response:
                    content = chunk.choices[0].delta.content
                    if content:
                        print(content, end="", flush=True) 
                        reply += content
            if reply.strip():
                break
        self.chat_history.append({"role": "assistant", "content": reply})
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(self.chat_history, f, ensure_ascii=False, indent=2)
        return control

    def run(self):
        self.clear_history()
        print("=== 数据结构学习助手 ===\n")
        while True:
            try:
                user = input("User: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("程序退出，下次再见！")
                break
            print("AI Tutor: ")
            control=self.chat(user)
            print("")
            if(control["clear"]):
                self.clear_history()
                # print("历史已清空")
            if(control["exit"]):
                # print("程序退出，下次再见！")
                break

tutor = AITutor()
tutor.run()