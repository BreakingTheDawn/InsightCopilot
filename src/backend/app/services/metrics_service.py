# ========================================
# Project Insight Copilot v0.2
# Metrics Service
# ========================================
# 实现项目指标统计的业务逻辑
# 计算回答准确率、引用命中率、幻觉标记率等核心指标
# ========================================

from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from app.models.feedback import Feedback
from app.models.chat_message import ChatMessage
from app.models.agent_run import AgentRun
from app.models.material_health_report import MaterialHealthReport
from app.schemas.metrics import ProjectMetricsResponse, MetricItem


class MetricsService:
    """
    指标统计服务
    负责计算项目的各类基础指标
    """

    def __init__(self, db: AsyncSession):
        """
        初始化指标服务

        参数：
        - db: 异步数据库会话
        """
        self.db = db

    async def calculate_project_metrics(self, project_id: str) -> ProjectMetricsResponse:
        """
        计算项目的所有基础指标

        流程：
        1. 计算基于反馈的指标（准确率、命中率、幻觉率、采纳率）
        2. 计算基于 AI 回答的平均响应时延
        3. 计算基于 AgentRun 的平均 Agent 耗时
        4. 计算基于健康度报告的平均资料健康度
        5. 组装所有指标并返回

        参数：
        - project_id: 项目 ID

        返回：
        - ProjectMetricsResponse: 项目指标统计结果
        """
        # 1. 计算基于反馈的指标
        (
            answer_accuracy,
            citation_hit_rate,
            hallucination_rate,
            user_adoption_rate,
            total_feedback
        ) = await self._calculate_feedback_metrics(project_id)

        # 2. 计算平均响应时延
        avg_response_latency, total_answers = await self._calculate_avg_response_latency(project_id)

        # 3. 计算平均 Agent 耗时
        avg_agent_latency, total_agent_runs = await self._calculate_avg_agent_latency(project_id)

        # 4. 计算平均资料健康度
        avg_material_health, total_health_reports = await self._calculate_avg_material_health(project_id)

        # 5. 组装结果
        return ProjectMetricsResponse(
            project_id=project_id,
            answer_accuracy=MetricItem(
                value=answer_accuracy,
                description="回答准确率：准确性评分 ≥ 4 的回答数 / 总评分回答数",
                data_points=total_feedback
            ),
            citation_hit_rate=MetricItem(
                value=citation_hit_rate,
                description="引用命中率：引用评分 ≥ 4 的回答数 / 总评分回答数",
                data_points=total_feedback
            ),
            hallucination_rate=MetricItem(
                value=hallucination_rate,
                description="幻觉标记率：被标记为疑似幻觉的回答数 / 总评分回答数",
                data_points=total_feedback
            ),
            user_adoption_rate=MetricItem(
                value=user_adoption_rate,
                description="用户采纳率：点击有帮助的回答数 / 总反馈回答数",
                data_points=total_feedback
            ),
            avg_response_latency=MetricItem(
                value=avg_response_latency,
                description="平均响应时延：所有 AI 回答耗时总和 / 回答数量（单位：毫秒）",
                data_points=total_answers
            ),
            avg_agent_latency=MetricItem(
                value=avg_agent_latency,
                description="平均 Agent 耗时：所有 AgentRun 耗时总和 / AgentRun 数量（单位：毫秒）",
                data_points=total_agent_runs
            ),
            avg_material_health=MetricItem(
                value=avg_material_health,
                description="平均资料健康度：项目资料健康度评分均值（0-100）",
                data_points=total_health_reports
            ),
            summary={
                "total_feedback": total_feedback,
                "total_answers": total_answers,
                "total_agent_runs": total_agent_runs,
                "total_health_reports": total_health_reports
            }
        )

    async def _calculate_feedback_metrics(
        self,
        project_id: str
    ) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float], int]:
        """
        计算基于用户反馈的指标：
        - 回答准确率
        - 引用命中率
        - 幻觉标记率
        - 用户采纳率

        参数：
        - project_id: 项目 ID

        返回：
        - (accuracy, hit_rate, hallucination_rate, adoption_rate, total_count)
          无数据时对应值为 None
        """
        # 查询该项目下所有有评分的反馈
        # 需要关联 ChatMessage 来过滤 project_id
        query = (
            select(Feedback)
            .join(ChatMessage, Feedback.message_id == ChatMessage.id)
            .where(ChatMessage.project_id == project_id)
        )
        result = await self.db.execute(query)
        feedback_list = result.scalars().all()

        total_count = len(feedback_list)
        if total_count == 0:
            return None, None, None, None, 0

        # 统计各指标
        high_accuracy_count = 0  # 准确性评分 >= 4
        high_citation_count = 0  # 引用评分 >= 4
        hallucination_count = 0  # 被标记为疑似幻觉 (yes)
        helpful_count = 0        # 标记为有帮助

        for feedback in feedback_list:
            # 统计准确性评分 >= 4 的数量
            if feedback.accuracy_score is not None and feedback.accuracy_score >= 4:
                high_accuracy_count += 1

            # 统计引用评分 >= 4 的数量
            if feedback.citation_score is not None and feedback.citation_score >= 4:
                high_citation_count += 1

            # 统计被标记为疑似幻觉的数量
            if feedback.hallucination_flag == "yes":
                hallucination_count += 1

            # 统计标记为有帮助的数量
            if feedback.helpful:
                helpful_count += 1

        # 计算比率（防止除零错误）
        def safe_divide(numerator: int, denominator: int) -> Optional[float]:
            """安全除法，分母为 0 时返回 None"""
            if denominator == 0:
                return None
            return round(numerator / denominator, 4)

        accuracy = safe_divide(high_accuracy_count, total_count)
        hit_rate = safe_divide(high_citation_count, total_count)
        hallucination_rate = safe_divide(hallucination_count, total_count)
        adoption_rate = safe_divide(helpful_count, total_count)

        return accuracy, hit_rate, hallucination_rate, adoption_rate, total_count

    async def _calculate_avg_response_latency(
        self,
        project_id: str
    ) -> Tuple[Optional[float], int]:
        """
        计算平均响应时延

        统计该项目下所有 AI 回答（assistant 角色）的平均耗时

        参数：
        - project_id: 项目 ID

        返回：
        - (avg_latency, total_count) 无数据时 avg_latency 为 None
        """
        query = (
            select(func.sum(ChatMessage.latency_ms), func.count(ChatMessage.id))
            .where(
                and_(
                    ChatMessage.project_id == project_id,
                    ChatMessage.role == "assistant",
                    ChatMessage.latency_ms.isnot(None)
                )
            )
        )
        result = await self.db.execute(query)
        total_latency, total_count = result.one()

        if total_count == 0 or total_latency is None:
            return None, 0

        avg_latency = round(total_latency / total_count, 2)
        return avg_latency, total_count

    async def _calculate_avg_agent_latency(
        self,
        project_id: str
    ) -> Tuple[Optional[float], int]:
        """
        计算平均 Agent 耗时

        统计该项目下所有已完成 AgentRun 的平均耗时

        参数：
        - project_id: 项目 ID

        返回：
        - (avg_latency, total_count) 无数据时 avg_latency 为 None
        """
        query = (
            select(func.sum(AgentRun.latency_ms), func.count(AgentRun.id))
            .where(
                and_(
                    AgentRun.project_id == project_id,
                    AgentRun.latency_ms.isnot(None)
                )
            )
        )
        result = await self.db.execute(query)
        total_latency, total_count = result.one()

        if total_count == 0 or total_latency is None:
            return None, 0

        avg_latency = round(total_latency / total_count, 2)
        return avg_latency, total_count

    async def _calculate_avg_material_health(
        self,
        project_id: str
    ) -> Tuple[Optional[float], int]:
        """
        计算平均资料健康度

        统计该项目下所有健康度报告的平均评分

        参数：
        - project_id: 项目 ID

        返回：
        - (avg_health, total_count) 无数据时 avg_health 为 None
        """
        query = (
            select(func.sum(MaterialHealthReport.health_score), func.count(MaterialHealthReport.id))
            .where(MaterialHealthReport.project_id == project_id)
        )
        result = await self.db.execute(query)
        total_score, total_count = result.one()

        if total_count == 0 or total_score is None:
            return None, 0

        avg_health = round(total_score / total_count, 2)
        return avg_health, total_count
