
import asyncio
import streamlit as st

from agentscope.model import OllamaChatModel
from agentscope.credential import OllamaCredential
from agentscope.message import Msg

from agent import create_memo_agent

from memory import (
    get_active_memories,
    get_memory_proposals,
    get_memory_history,
    approve_memory_proposal,
    reject_memory_proposal,
)


# =========================
# 页面配置
# =========================

st.set_page_config(
    page_title="MemoPilot",
    page_icon="🧠",
    layout="wide",
)

st.title("🧠 MemoPilot")
st.caption("Long-term Memory Personal Assistant")
st.markdown("基于本地大模型的长期记忆个人助理")


# =========================
# 通用数据处理
# =========================

def to_dict(item):
    try:
        return dict(item)
    except (TypeError, ValueError):
        return vars(item)


def show_records(records):
    if not records:
        st.info("暂无数据")
        return

    st.dataframe(
        [to_dict(item) for item in records],
        use_container_width=True,
        hide_index=True,
    )


# =========================
# Agent 调用
# =========================

def ask_agent(user_input):

    async def run():
        model = OllamaChatModel(
            credential=OllamaCredential(
                host="http://localhost:11434"
            ),
            model="qwen3:4b",
            stream=False,
            context_size=4096,
        )

        agent = await create_memo_agent(model)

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

        texts = []

        for block in response.content:
            if getattr(block, "type", None) == "text":
                texts.append(block.text)

        return "\n".join(texts) or "模型没有返回文本内容。"

    return asyncio.run(run())


# =========================
# 聊天记录
# =========================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "notice" not in st.session_state:
    st.session_state.notice = None


# =========================
# 侧边栏
# =========================

with st.sidebar:
    st.header("MemoPilot")
    st.markdown("**本地 Agent 助手**")
    st.divider()

    st.markdown("**当前技术组件**")
    st.write("• AgentScope")
    st.write("• Qwen3:4B")
    st.write("• Ollama")
    st.write("• SQLite + FTS5")
    st.write("• Streamlit")

    st.divider()
    st.caption("当前版本：V1.0")


if st.session_state.notice:
    st.success(st.session_state.notice)
    st.session_state.notice = None


# =========================
# 功能标签页
# =========================

tab_chat, tab_memory, tab_proposals, tab_history = st.tabs(
    [
        " 智能对话",
        "🧠 长期记忆",
        " 待确认提案",
        " 版本历史",
    ]
)


# =========================
# 1. 智能对话
# =========================

with tab_chat:

    st.subheader("与 MemoPilot 对话")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input("输入消息，例如：请记住我正在学习 Agent 开发")

    if user_input:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": user_input,
            }
        )

        with st.spinner("MemoPilot 正在思考..."):

            try:
                answer = ask_agent(user_input)

            except Exception as e:
                answer = (
                    f"调用失败：{e}\n\n"
                    "请检查 Ollama 服务是否正在运行，"
                    "以及本地 Qwen3:4B 模型是否可用。"
                )

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
            }
        )

        st.rerun()


# =========================
# 2. 长期记忆
# =========================

with tab_memory:

    st.subheader("已确认的长期记忆")

    try:
        memories = get_active_memories(limit=100)

        if memories:
            show_records(memories)
        else:
            st.info("目前还没有正式保存的记忆。")

        if st.button("刷新记忆列表", key="refresh_memories"):
            st.rerun()

    except Exception as e:
        st.error(f"读取记忆失败：{e}")


# =========================
# 3. 待确认提案
# =========================

with tab_proposals:

    st.subheader("记忆审批中心")

    st.caption(
        "Agent 创建的记忆提案需要经过人工确认，"
        "才会写入正式记忆。"
    )

    try:
        proposals = get_memory_proposals()

        pending = [
            to_dict(item)
            for item in proposals
            if to_dict(item).get("status", "pending") == "pending"
        ]

        if not pending:
            st.success("目前没有待确认的提案。")

        for item in pending:

            proposal_id = item["id"]

            with st.container(border=True):

                st.markdown(f"**提案 ID：{proposal_id}**")

                st.write("内容：", item.get("content", ""))
                st.write("类别：", item.get("category", ""))
                st.write(
                    "目标旧记忆 ID：",
                    item.get("target_memory_id") or "新增记忆",
                )

                reason = item.get("decision_reason")
                if reason:
                    st.write("判断理由：", reason)

                col1, col2 = st.columns(2)

                with col1:
                    if st.button(
                        " 确认保存",
                        key=f"approve_{proposal_id}",
                        use_container_width=True,
                    ):
                        result = approve_memory_proposal(proposal_id)

                        if result:
                            st.session_state.notice = (
                                f"提案 {proposal_id} 已确认，"
                                f"正式记忆 ID：{result}"
                            )
                        else:
                            st.session_state.notice = (
                                f"提案 {proposal_id} 确认失败。"
                            )

                        st.rerun()

                with col2:
                    if st.button(
                        " 拒绝提案",
                        key=f"reject_{proposal_id}",
                        use_container_width=True,
                    ):
                        success = reject_memory_proposal(proposal_id)

                        if success:
                            st.session_state.notice = (
                                f"提案 {proposal_id} 已拒绝。"
                            )
                        else:
                            st.session_state.notice = (
                                f"提案 {proposal_id} 拒绝失败。"
                            )

                        st.rerun()

    except Exception as e:
        st.error(f"读取提案失败：{e}")


# =========================
# 4. 记忆版本历史
# =========================

with tab_history:

    st.subheader("记忆版本追踪")

    try:
        memories = get_active_memories(limit=100)

        if not memories:
            st.info("暂无可查看的记忆。")

        else:
            memory_map = {
                f"ID {to_dict(item)['id']} - "
                f"{to_dict(item).get('content', '')[:50]}":
                to_dict(item)["id"]
                for item in memories
            }

            selected_label = st.selectbox(
                "选择一条记忆",
                list(memory_map.keys()),
            )

            if selected_label:
                memory_id = memory_map[selected_label]

                history = get_memory_history(memory_id)

                st.markdown(f"**记忆 ID：{memory_id}**")

                show_records(history)

    except Exception as e:
        st.error(f"读取版本历史失败：{e}")
