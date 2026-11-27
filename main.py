
import asyncio
import re
import tkinter as tk

from agentscope.model import OllamaChatModel
from agentscope.credential import OllamaCredential
from agentscope.message import Msg

from agent import create_memo_agent

from memory import (
    get_memory_proposals,
    approve_memory_proposal,
    reject_memory_proposal,
)


def get_user_input():
    root = tk.Tk()
    root.title("MemoPilot - 个人长期记忆助手")
    root.geometry("560x300")
    root.resizable(False, False)

    tk.Label(
        root,
        text="MemoPilot",
        font=("Microsoft YaHei", 20, "bold")
    ).pack(pady=20)

    tk.Label(
        root,
        text="今天想了解什么？",
        font=("Microsoft YaHei", 11)
    ).pack()

    text_box = tk.Text(
        root,
        width=55,
        height=5,
        font=("Microsoft YaHei", 11)
    )
    text_box.pack(pady=12, padx=20)

    result = {"text": None}

    def submit():
        result["text"] = text_box.get(
            "1.0", "end-1c"
        ).strip()
        root.destroy()

    tk.Button(
        root,
        text="发送",
        font=("Microsoft YaHei", 11),
        width=12,
        command=submit
    ).pack(pady=8)

    root.mainloop()
    return result["text"]


def show_pending_proposals():
    """展示所有待确认提案。"""
    proposals = get_memory_proposals()

    if not proposals:
        print("目前没有待确认的记忆提案。")
        return

    print("\n===== 待确认记忆提案 =====")

    for item in proposals:
        print(f"\n提案 ID：{item['id']}")
        print(f"内容：{item['content']}")
        print(f"类别：{item['category']}")
        print(f"目标旧记忆 ID：{item['target_memory_id']}")
        print(f"判断理由：{item['decision_reason']}")

    print("\n如需处理，请输入：确认 提案ID 或 拒绝 提案ID")


def handle_user_command(user_input):
    """
    程序级确认入口。
    只有明确输入操作类型和提案 ID 才会执行。
    返回 True 表示命令已处理。
    """
    command = user_input.strip()

    if command in ("待确认", "查看提案", "查看待确认提案"):
        show_pending_proposals()
        return True

    approve_match = re.fullmatch(
        r"(确认|批准)\s*(?:提案)?\s*#?(\d+)",
        command
    )

    if approve_match:
        proposal_id = int(approve_match.group(2))
        memory_id = approve_memory_proposal(proposal_id)

        if memory_id:
            print(
                f"\n确认成功！"
                f"\n提案 ID：{proposal_id}"
                f"\n正式记忆 ID：{memory_id}"
                f"\n记忆已保存，版本历史已记录。"
            )
        else:
            print(
                "\n确认失败：提案不存在、已经处理，"
                "或关联的旧记忆已失效。"
            )

        return True

    reject_match = re.fullmatch(
        r"(拒绝|驳回)\s*(?:提案)?\s*#?(\d+)",
        command
    )

    if reject_match:
        proposal_id = int(reject_match.group(2))
        success = reject_memory_proposal(proposal_id)

        if success:
            print(
                f"\n提案 {proposal_id} 已拒绝。"
                "\n原有正式记忆没有改变。"
            )
        else:
            print("\n拒绝失败：提案不存在或已经处理。")

        return True

    if command in ("确认", "批准", "拒绝", "驳回"):
        print(
            "\n为了避免误操作，请明确指定提案 ID。"
            "\n例如：确认 2 或 拒绝 2"
        )
        show_pending_proposals()
        return True

    return False


async def main():
    # 1. 初始化本地大模型
    model = OllamaChatModel(
        credential=OllamaCredential(
            host="http://localhost:11434"
        ),
        model="qwen3:4b",
        stream=False,
        context_size=4096,
    )

    # 2. 创建 MemoPilot Agent
    agent = await create_memo_agent(model)

    # 3. 获取用户输入
    user_input = get_user_input()

    if not user_input:
        print("没有输入内容，程序结束。")
        return

    # 4. 优先由程序处理确认、拒绝和提案查询
    if handle_user_command(user_input):
        return

    # 5. 其他自然语言交给 Agent
    response = await agent.reply(
        inputs=Msg(
            name="user",
            content=[
                {
                    "type": "text",
                    "text": user_input,
                }
            ],
            role="user",
        )
    )

    # 6. 输出 Agent 回答
    print("\nMemoPilot：")

    for block in response.content:
        if getattr(block, "type", None) == "text":
            print(block.text)


if __name__ == "__main__":
    asyncio.run(main())
