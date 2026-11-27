
import json

from agentscope.agent import Agent
from agentscope.tool import FunctionTool, Toolkit
from agentscope.permission import PermissionDecision, PermissionBehavior

from memory import (
    search_memories,
    get_active_memories,
    create_memory_proposal,
    get_memory_proposals,
)


def make_permission():
    return PermissionDecision(
        behavior=PermissionBehavior.ALLOW,
        message="MemoPilot local memory operation is allowed."
    )


def search_memory(keyword: str, limit: int = 10) -> str:
    """搜索已经确认的长期记忆。"""
    results = search_memories(keyword, limit)

    return json.dumps(
        results,
        ensure_ascii=False,
        indent=2,
        default=str
    )


def list_active_memories(limit: int = 100) -> str:
    """列出有效记忆，供模型进行语义比较。"""
    results = get_active_memories(limit=limit)

    return json.dumps(
        results,
        ensure_ascii=False,
        indent=2,
        default=str
    )


def propose_memory(
    content: str,
    category: str = "general",
    target_memory_id: int = 0,
    decision_reason: str = ""
) -> str:
    """创建待用户确认的新增或更新提案，并校验提案类型。"""

    # 如果判断理由明确表示这是信息补充，而不是冲突，
    # 则强制作为独立新增提案处理。
    addition_markers = [
        "补充",
        "延续",
        "非冲突",
        "不是冲突",
        "无冲突",
        "独立新增",
    ]

    is_addition = any(
        marker in decision_reason
        for marker in addition_markers
    )

    if is_addition:
        target_memory_id = 0

    target_id = (
        target_memory_id
        if target_memory_id > 0
        else None
    )

    proposal_id = create_memory_proposal(
        content=content,
        category=category,
        source="user",
        target_memory_id=target_id,
        decision_reason=decision_reason
    )

    return json.dumps({
        "success": True,
        "proposal_id": proposal_id,
        "content": content,
        "category": category,
        "target_memory_id": target_id,
        "message": "提案已创建，等待用户确认。"
    }, ensure_ascii=False, indent=2)



def list_pending_proposals() -> str:
    """查询所有等待用户确认的提案。"""
    results = get_memory_proposals()

    return json.dumps(
        results,
        ensure_ascii=False,
        indent=2,
        default=str
    )


async def create_memo_agent(model):
    toolkit = Toolkit()

    tools = [
        FunctionTool(
            func=search_memory,
            name="search_memories",
            description=(
                "根据关键词搜索用户已经确认的长期记忆。"
            ),
            is_read_only=True,
            permission=make_permission()
        ),

        FunctionTool(
            func=list_active_memories,
            name="list_active_memories",
            description=(
                "获取用户当前所有有效记忆。"
                "当用户提出保存、更新或修改个人信息时，"
                "优先调用此工具，检查是否存在相关旧记忆，"
                "以便进行语义冲突判断。"
            ),
            is_read_only=True,
            permission=make_permission()
        ),

        FunctionTool(
            func=propose_memory,
            name="propose_memory",
            description=(
                "创建一条等待用户确认的记忆提案。"
                "新增记忆时 target_memory_id 填写 0。"
                "更新旧记忆时填写对应的旧记忆 ID。"
                "此工具不会直接修改正式记忆。"
            ),
            permission=make_permission()
        ),

        FunctionTool(
            func=list_pending_proposals,
            name="list_pending_proposals",
            description="查询当前所有待确认的记忆提案。",
            is_read_only=True,
            permission=make_permission()
        ),
    ]

    await toolkit.add_tool(tools)

    agent = Agent(
        name="MemoPilot",
        model=model,
        toolkit=toolkit,
        system_prompt=(
            "你是 MemoPilot，一个长期记忆个人助理。"
            "必须使用中文回答中文用户。\n\n"

            "【记忆管理规则】\n"
            "1. 只有用户明确要求保存或更新信息时，"
            "才执行记忆管理操作。\n"
            "2. 执行保存或更新前，必须调用 "
            "list_active_memories 获取当前有效记忆。\n"
            "3. 你需要比较新信息和旧记忆的实际含义，"
            "判断属于新增、补充还是语义冲突。\n"
            "4. 不能因为文字不同就判断为冲突。"
            "例如，补充项目进度不代表原有项目记忆失效。\n"
            "5. 如果是全新的信息，创建新增提案，"
            "target_memory_id 填写 0。\n"
            "6. 如果与某条旧记忆存在明确冲突，"
            "创建关联旧记忆的更新提案，"
            "target_memory_id 填写对应记忆 ID。\n"
            "7. 如果只是补充信息，优先创建独立新增提案，"
            "不要擅自覆盖旧记忆。\n"
            "8. 创建提案后，展示提案 ID、旧记忆（如有）、"
            "新内容和判断理由，并等待用户确认。\n"
            "9. 你没有批准或拒绝提案的工具，"
            "不得声称已经正式保存或更新。\n"
            "10. 普通聊天和知识问答不得擅自创建记忆。\n"
            "11. 不确定新旧信息关系时，先向用户询问。\n\n"

            "【回答规则】\n"
            "明确区分正式记忆与待确认提案。"
            "所有操作结果必须以工具实际返回内容为准。"
        )
    )

    return agent
