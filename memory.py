






from database import get_connection


def save_memory(content, category="general", source="user"):
    """保存一条新记忆"""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO memories (content, category, source)
            VALUES (?, ?, ?)
            """,
            (content, category, source)
        )

        memory_id = cursor.lastrowid

        conn.execute(
            """
            INSERT INTO memory_versions
            (memory_id, content, change_reason)
            VALUES (?, ?, ?)
            """,
            (memory_id, content, "Initial creation")
        )

        return memory_id


def search_memories(keyword, limit=10):
    """使用 SQLite FTS5 搜索有效记忆"""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.content, m.category, m.status
            FROM memories_fts f
            JOIN memories m ON f.rowid = m.id
            WHERE memories_fts MATCH ?
              AND m.status = 'active'
            ORDER BY rank
            LIMIT ?
            """,
            (keyword, limit)
        ).fetchall()

        return [dict(row) for row in rows]


def get_active_memories(category=None, limit=100):
    """获取有效记忆，供冲突检测使用"""
    with get_connection() as conn:
        if category:
            rows = conn.execute(
                """
                SELECT id, content, category, source, updated_at
                FROM memories
                WHERE status = 'active' AND category = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (category, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, content, category, source, updated_at
                FROM memories
                WHERE status = 'active'
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [dict(row) for row in rows]
    
def update_memory(memory_id, new_content, reason="User confirmed update"):
    """更新记忆，并保留历史版本"""
    with get_connection() as conn:
        old = conn.execute(
            "SELECT content FROM memories WHERE id = ?",
            (memory_id,)
        ).fetchone()

        if old is None:
            return False

        conn.execute(
            """
            INSERT INTO memory_versions
            (memory_id, content, change_reason)
            VALUES (?, ?, ?)
            """,
            (memory_id, old["content"], "Previous version")
        )

        conn.execute(
            """
            UPDATE memories
            SET content = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_content, memory_id)
        )

        conn.execute(
            """
            INSERT INTO memory_versions
            (memory_id, content, change_reason)
            VALUES (?, ?, ?)
            """,
            (memory_id, new_content, reason)
        )

        return True


def get_memory_history(memory_id):
    """获取一条记忆的完整版本历史"""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT content, change_reason, created_at
            FROM memory_versions
            WHERE memory_id = ?
            ORDER BY id
            """,
            (memory_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def propose_memory(content, category="general", source="user"):
    """创建待用户确认的记忆候选"""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO memories (content, category, source, status)
            VALUES (?, ?, ?, 'pending')
            """,
            (content, category, source)
        )

        return cursor.lastrowid


def get_pending_memories():
    """获取所有待确认记忆"""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, content, category, created_at
            FROM memories
            WHERE status = 'pending'
            ORDER BY id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def confirm_memory(memory_id):
    """用户确认后，正式激活记忆并记录初始版本"""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT content FROM memories
            WHERE id = ? AND status = 'pending'
            """,
            (memory_id,)
        ).fetchone()

        if row is None:
            return False

        conn.execute(
            """
            UPDATE memories
            SET status = 'active', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (memory_id,)
        )

        conn.execute(
            """
            INSERT INTO memory_versions
            (memory_id, content, change_reason)
            VALUES (?, ?, ?)
            """,
            (memory_id, row["content"], "User confirmed")
        )

        return True


def reject_memory(memory_id):
    """用户拒绝后，将候选标记为 rejected"""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE memories
            SET status = 'rejected'
            WHERE id = ? AND status = 'pending'
            """,
            (memory_id,)
        )

        return cursor.rowcount > 0
def create_memory_proposal(
    content,
    category="general",
    source="user",
    target_memory_id=None,
    decision_reason=None
):
    """创建等待用户确认的记忆提案"""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO memory_proposals
            (content, category, source, target_memory_id, decision_reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                content,
                category,
                source,
                target_memory_id,
                decision_reason
            )
        )

        return cursor.lastrowid



def get_memory_proposals():
    """获取所有等待确认的记忆提案"""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, content, category, target_memory_id,
                   decision_reason, created_at
            FROM memory_proposals
            WHERE status = 'pending'
            ORDER BY id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def approve_memory_proposal(proposal_id):
    """确认提案：新增记忆或更新旧记忆，并保留历史"""
    with get_connection() as conn:
        proposal = conn.execute(
            """
            SELECT * FROM memory_proposals
            WHERE id = ? AND status = 'pending'
            """,
            (proposal_id,)
        ).fetchone()

        if proposal is None:
            return False

        target_id = proposal["target_memory_id"]

        if target_id is not None:
            old = conn.execute(
                """
                SELECT content FROM memories
                WHERE id = ? AND status = 'active'
                """,
                (target_id,)
            ).fetchone()

            if old is None:
                return False

            conn.execute(
                """
                INSERT INTO memory_versions
                (memory_id, content, change_reason)
                VALUES (?, ?, ?)
                """,
                (target_id, old["content"], "Previous version")
            )

            conn.execute(
                """
                UPDATE memories
                SET content = ?, category = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (proposal["content"], proposal["category"], target_id)
            )

            conn.execute(
                """
                INSERT INTO memory_versions
                (memory_id, content, change_reason)
                VALUES (?, ?, ?)
                """,
                (
                    target_id,
                    proposal["content"],
                    "Approved memory proposal"
                )
            )

            memory_id = target_id

        else:
            cursor = conn.execute(
                """
                INSERT INTO memories (content, category, source, status)
                VALUES (?, ?, ?, 'active')
                """,
                (
                    proposal["content"],
                    proposal["category"],
                    proposal["source"]
                )
            )

            memory_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO memory_versions
                (memory_id, content, change_reason)
                VALUES (?, ?, ?)
                """,
                (memory_id, proposal["content"], "Approved new memory")
            )

        conn.execute(
            """
            UPDATE memory_proposals
            SET status = 'approved',
                decided_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (proposal_id,)
        )

        return memory_id


def reject_memory_proposal(proposal_id):
    """拒绝提案，不修改原有记忆"""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE memory_proposals
            SET status = 'rejected',
                decided_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'pending'
            """,
            (proposal_id,)
        )

        return cursor.rowcount > 0
