# ========================================
# Project Insight Copilot v0.2
# Agent 服务层
# ========================================
# 实现 AgentRun 的创建、状态管理、异步执行和任务恢复
# ========================================

import logging
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.models.agent_run import (
    AgentRun,
    AgentRunStatus,
    AgentType,
)
from app.models.project import Project

# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 进度消息定义
# ========================================
PROGRESS_MESSAGES = {
    AgentRunStatus.PENDING: "任务已创建，等待执行...",
    AgentRunStatus.RUNNING: "任务正在执行...",
    AgentRunStatus.RETRIEVING: "正在检索相关资料...",
    AgentRunStatus.GENERATING: "正在生成分析结果...",
    AgentRunStatus.CHECKING: "正在执行 Guardrail 检查...",
    AgentRunStatus.COMPLETED: "任务已完成。",
    AgentRunStatus.FAILED: "任务执行失败。",
}


# ========================================
# Agent 执行器工厂
# ========================================
class AgentExecutorFactory:
    """
    Agent 执行器工厂
    
    根据 agent_type 创建对应的执行器：
    - PROJECT_OVERVIEW: 使用 OverviewAgentService
    - 其他类型: 使用默认的 AgentExecutor（模拟实现）
    """
    
    @staticmethod
    async def execute_agent(
        agent_type: str,
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        db: AsyncSession,
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行 Agent 任务
        
        参数：
        - agent_type: Agent 类型
        - project_id: 项目 ID
        - input_data: 输入参数
        - db: 数据库会话
        - status_callback: 状态更新回调函数
        
        返回：
        - (output, citations, token_usage): 输出、引用列表、Token 消耗
        """
        logger.info(
            f"[AgentExecutorFactory] 执行 Agent: "
            f"类型={agent_type}, 项目={project_id}"
        )
        
        # 根据 Agent 类型选择执行器
        if agent_type == AgentType.PROJECT_OVERVIEW:
            return await AgentExecutorFactory._execute_overview_agent(
                project_id=project_id,
                input_data=input_data,
                db=db,
                status_callback=status_callback
            )
        elif agent_type == AgentType.QUESTION_ROADMAP:
            return await AgentExecutorFactory._execute_question_roadmap_agent(
                project_id=project_id,
                input_data=input_data,
                db=db,
                status_callback=status_callback
            )
        elif agent_type == AgentType.RISK_HANDOVER_CHECK:
            return await AgentExecutorFactory._execute_risk_handover_agent(
                project_id=project_id,
                input_data=input_data,
                db=db,
                status_callback=status_callback
            )
        elif agent_type == AgentType.CALL_CHAIN_ANALYSIS:
            return await AgentExecutorFactory._execute_call_chain_agent(
                project_id=project_id,
                input_data=input_data,
                db=db,
                status_callback=status_callback
            )
        else:
            # 其他类型使用默认执行器（模拟实现）
            return await AgentExecutorFactory._execute_default_agent(
                agent_type=agent_type,
                project_id=project_id,
                input_data=input_data,
                status_callback=status_callback
            )
    
    @staticmethod
    async def _execute_overview_agent(
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        db: AsyncSession,
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行项目全景地图 Agent
        
        使用 OverviewAgentService 实现完整的全景地图生成流程：
        1. 检查资料健康度
        2. 异步检索项目资料
        3. 生成项目全景地图
        4. 绑定 citations
        5. 低资料健康度时降低置信度
        """
        logger.info(
            f"[AgentExecutorFactory] 执行项目全景地图 Agent, "
            f"项目 ID: {project_id}"
        )
        
        # 延迟导入避免循环依赖
        from app.services.overview_agent_service import (
            OverviewAgentService,
            execute_overview_agent
        )
        
        try:
            # 创建 OverviewAgentService 并执行
            service = OverviewAgentService(db, project_id)
            
            if status_callback:
                service.set_status_callback(status_callback)
            
            # 执行完整流程
            output, citations, token_usage = await service.execute()
            
            logger.info(
                f"[AgentExecutorFactory] 项目全景地图 Agent 执行完成: "
                f"token_usage={token_usage}, "
                f"citations={len(citations)}"
            )
            
            return output, citations, token_usage
            
        except Exception as e:
            logger.error(
                f"[AgentExecutorFactory] 项目全景地图 Agent 执行失败: {e}",
                exc_info=True
            )
            # 重新抛出异常，让上层处理
            raise
    
    @staticmethod
    async def _execute_question_roadmap_agent(
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        db: AsyncSession,
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行追问路线 Agent

        使用 QuestionRoadmapAgentService 实现完整的追问路线生成流程：
        1. 检查资料健康度
        2. 异步检索项目资料
        3. 生成 5 个阶段的追问路线
        4. 绑定 citations
        5. 低资料健康度时降低置信度
        """
        logger.info(
            f"[AgentExecutorFactory] 执行追问路线 Agent, "
            f"项目 ID: {project_id}"
        )

        # 延迟导入避免循环依赖
        from app.services.question_roadmap_agent_service import (
            QuestionRoadmapAgentService,
            execute_question_roadmap_agent
        )

        try:
            # 创建 QuestionRoadmapAgentService 并执行
            service = QuestionRoadmapAgentService(db, project_id)

            if status_callback:
                service.set_status_callback(status_callback)

            # 执行完整流程
            output, citations, token_usage = await service.execute()

            logger.info(
                f"[AgentExecutorFactory] 追问路线 Agent 执行完成: "
                f"token_usage={token_usage}, "
                f"citations={len(citations)}"
            )

            return output, citations, token_usage

        except Exception as e:
            logger.error(
                f"[AgentExecutorFactory] 追问路线 Agent 执行失败: {e}",
                exc_info=True
            )
            # 重新抛出异常，让上层处理
            raise

    @staticmethod
    async def _execute_risk_handover_agent(
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        db: AsyncSession,
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行风险与交接检查 Agent

        使用 RiskHandoverAgentService 实现完整的风险分析流程：
        1. 检查资料健康度
        2. 异步检索风险相关资料
        3. 生成风险提示、待验证问题、交接检查清单
        4. 绑定 citations
        5. 执行 Guardrail 检查（高风险必须有证据）
        6. 低资料健康度时降低置信度
        """
        logger.info(
            f"[AgentExecutorFactory] 执行风险与交接检查 Agent, "
            f"项目 ID: {project_id}"
        )

        # 延迟导入避免循环依赖
        from app.services.risk_handover_agent_service import (
            RiskHandoverAgentService,
            execute_risk_handover_agent
        )

        try:
            # 创建 RiskHandoverAgentService 并执行
            service = RiskHandoverAgentService(db, project_id)

            if status_callback:
                service.set_status_callback(status_callback)

            # 执行完整流程
            output, citations, token_usage = await service.execute()

            logger.info(
                f"[AgentExecutorFactory] 风险与交接检查 Agent 执行完成: "
                f"token_usage={token_usage}, "
                f"citations={len(citations)}"
            )

            return output, citations, token_usage

        except Exception as e:
            logger.error(
                f"[AgentExecutorFactory] 风险与交接检查 Agent 执行失败: {e}",
                exc_info=True
            )
            # 重新抛出异常，让上层处理
            raise

    @staticmethod
    async def _execute_call_chain_agent(
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        db: AsyncSession,
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行调用链分析 Agent

        使用 CallChainAgentService 实现调用链分析流程：
        1. 识别用户问题是否为调用链类问题
        2. 非调用链问题返回明确提示
        3. 调用链问题返回 MVP 框架性结果
        4. 检查资料健康度，低健康度时给出警告
        """
        logger.info(
            f"[AgentExecutorFactory] 执行调用链分析 Agent, "
            f"项目 ID: {project_id}"
        )

        # 延迟导入避免循环依赖
        from app.services.call_chain_agent_service import (
            CallChainAgentService,
            execute_call_chain_agent,
        )

        try:
            # 创建 CallChainAgentService 并执行
            service = CallChainAgentService(db, project_id)

            if status_callback:
                service.set_status_callback(status_callback)

            # 从 input_data 中提取用户问题
            question = None
            if input_data:
                question = input_data.get("question")

            # 执行完整流程
            output, citations, token_usage = await service.execute(question)

            logger.info(
                f"[AgentExecutorFactory] 调用链分析 Agent 执行完成: "
                f"token_usage={token_usage}, "
                f"citations={len(citations)}"
            )

            return output, citations, token_usage

        except Exception as e:
            logger.error(
                f"[AgentExecutorFactory] 调用链分析 Agent 执行失败: {e}",
                exc_info=True
            )
            # 重新抛出异常，让上层处理
            raise

    @staticmethod
    async def _execute_default_agent(
        agent_type: str,
        project_id: str,
        input_data: Optional[Dict[str, Any]],
        status_callback: callable = None
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行默认 Agent（模拟实现）
        
        用于其他未实现的 Agent 类型，只模拟状态流转。
        """
        logger.info(
            f"[AgentExecutorFactory] 执行默认 Agent（模拟）: "
            f"类型={agent_type}, 项目={project_id}"
        )
        
        # 状态流转：running → retrieving → generating → checking
        
        # 1. retrieving 状态
        if status_callback:
            await status_callback(
                AgentRunStatus.RETRIEVING,
                PROGRESS_MESSAGES[AgentRunStatus.RETRIEVING]
            )
        
        # 模拟检索延迟
        await asyncio.sleep(0.5)
        
        # 2. generating 状态
        if status_callback:
            await status_callback(
                AgentRunStatus.GENERATING,
                PROGRESS_MESSAGES[AgentRunStatus.GENERATING]
            )
        
        # 模拟生成延迟
        await asyncio.sleep(0.5)
        
        # 3. checking 状态
        if status_callback:
            await status_callback(
                AgentRunStatus.CHECKING,
                PROGRESS_MESSAGES[AgentRunStatus.CHECKING]
            )
        
        # 模拟检查延迟
        await asyncio.sleep(0.3)
        
        logger.info(
            f"[AgentExecutorFactory] 默认 Agent 执行完成，项目: {project_id}"
        )
        
        # 返回模拟输出
        output = {
            "agent_type": agent_type,
            "project_id": project_id,
            "execution_time": datetime.utcnow().isoformat(),
            "note": "本阶段为框架实现，不包含具体 Agent 输出"
        }
        
        # 模拟无引用和 Token 消耗
        citations: List[Dict[str, Any]] = []
        token_usage = 0
        
        return output, citations, token_usage


# ========================================
# Agent 服务类
# ========================================
class AgentService:
    """
    Agent 服务类
    
    核心功能：
    1. 创建 AgentRun
    2. 更新任务状态
    3. 异步执行任务（BackgroundTasks）
    4. 任务恢复（服务启动时）
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ========================================
    # 基本 CRUD 操作
    # ========================================
    
    async def create_agent_run(
        self,
        project_id: str,
        agent_type: str,
        input_data: Optional[Dict[str, Any]] = None,
    ) -> AgentRun:
        """
        创建新的 AgentRun
        
        参数：
        - project_id: 项目 ID
        - agent_type: Agent 类型
        - input_data: 输入参数
        
        返回：
        - AgentRun 实例（状态为 pending）
        """
        logger.info(f"[AgentService] 创建 AgentRun，类型: {agent_type}, 项目: {project_id}")
        
        # 验证 agent_type 有效性
        if agent_type not in AgentType.ALL_TYPES:
            raise ValueError(f"无效的 Agent 类型: {agent_type}")
        
        # 创建 AgentRun 记录
        agent_run = AgentRun(
            project_id=project_id,
            agent_type=agent_type,
            status=AgentRunStatus.PENDING,
            progress_message=PROGRESS_MESSAGES[AgentRunStatus.PENDING],
            input=input_data,
        )
        
        self.db.add(agent_run)
        await self.db.commit()
        await self.db.refresh(agent_run)
        
        logger.info(f"[AgentService] AgentRun 创建成功，ID: {agent_run.id}")
        
        return agent_run
    
    async def get_agent_run(self, run_id: str) -> Optional[AgentRun]:
        """
        根据 ID 获取 AgentRun
        
        参数：
        - run_id: 任务 ID
        
        返回：
        - AgentRun 实例，如果不存在则返回 None
        """
        query = select(AgentRun).where(AgentRun.id == run_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_active_runs(self, project_id: Optional[str] = None) -> List[AgentRun]:
        """
        获取活跃状态的任务列表
        
        参数：
        - project_id: 可选，项目 ID 过滤
        
        返回：
        - 活跃状态的 AgentRun 列表
        """
        query = select(AgentRun).where(
            AgentRun.status.in_(AgentRunStatus.ACTIVE_STATUSES)
        )
        
        if project_id:
            query = query.where(AgentRun.project_id == project_id)
        
        query = query.order_by(AgentRun.created_at.asc())
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    # ========================================
    # 状态更新操作
    # ========================================
    
    async def update_status(
        self,
        run_id: str,
        new_status: str,
        progress_message: Optional[str] = None,
    ) -> Optional[AgentRun]:
        """
        更新任务状态
        
        参数：
        - run_id: 任务 ID
        - new_status: 新状态
        - progress_message: 可选，进度消息
        
        返回：
        - 更新后的 AgentRun 实例
        """
        # 验证状态有效性
        if new_status not in AgentRunStatus.ALL_STATUSES:
            raise ValueError(f"无效的状态: {new_status}")
        
        # 获取当前任务
        agent_run = await self.get_agent_run(run_id)
        if not agent_run:
            logger.warning(f"[AgentService] 更新状态失败，任务不存在: {run_id}")
            return None
        
        # 更新状态
        agent_run.status = new_status
        
        # 更新进度消息
        if progress_message:
            agent_run.progress_message = progress_message
        else:
            # 使用默认进度消息
            agent_run.progress_message = PROGRESS_MESSAGES.get(new_status)
        
        # 如果是终态，记录完成时间和时延
        if new_status in AgentRunStatus.TERMINAL_STATUSES:
            agent_run.completed_at = datetime.utcnow()
            
            # 计算时延（毫秒）
            if agent_run.created_at and agent_run.completed_at:
                delta = agent_run.completed_at - agent_run.created_at
                agent_run.latency_ms = int(delta.total_seconds() * 1000)
        
        await self.db.commit()
        await self.db.refresh(agent_run)
        
        logger.debug(
            f"[AgentService] 任务状态更新: {run_id}, "
            f"{agent_run.status} -> {new_status}"
        )
        
        return agent_run
    
    async def mark_completed(
        self,
        run_id: str,
        output: Optional[Dict[str, Any]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        token_usage: Optional[int] = None,
    ) -> Optional[AgentRun]:
        """
        标记任务为完成状态
        
        参数：
        - run_id: 任务 ID
        - output: 输出结果
        - citations: 引用来源
        - token_usage: Token 消耗
        
        返回：
        - 更新后的 AgentRun 实例
        """
        agent_run = await self.get_agent_run(run_id)
        if not agent_run:
            return None
        
        # 更新字段
        agent_run.status = AgentRunStatus.COMPLETED
        agent_run.progress_message = PROGRESS_MESSAGES[AgentRunStatus.COMPLETED]
        agent_run.output = output
        agent_run.citations = citations
        agent_run.token_usage = token_usage
        
        # 记录完成时间和时延
        agent_run.completed_at = datetime.utcnow()
        if agent_run.created_at and agent_run.completed_at:
            delta = agent_run.completed_at - agent_run.created_at
            agent_run.latency_ms = int(delta.total_seconds() * 1000)
        
        await self.db.commit()
        await self.db.refresh(agent_run)
        
        logger.info(f"[AgentService] 任务完成: {run_id}，耗时: {agent_run.latency_ms}ms")
        
        return agent_run
    
    async def mark_failed(
        self,
        run_id: str,
        error_message: str,
    ) -> Optional[AgentRun]:
        """
        标记任务为失败状态
        
        参数：
        - run_id: 任务 ID
        - error_message: 错误信息
        
        返回：
        - 更新后的 AgentRun 实例
        """
        agent_run = await self.get_agent_run(run_id)
        if not agent_run:
            return None
        
        # 更新字段
        agent_run.status = AgentRunStatus.FAILED
        agent_run.progress_message = PROGRESS_MESSAGES[AgentRunStatus.FAILED]
        agent_run.error_message = error_message
        
        # 记录完成时间和时延
        agent_run.completed_at = datetime.utcnow()
        if agent_run.created_at and agent_run.completed_at:
            delta = agent_run.completed_at - agent_run.created_at
            agent_run.latency_ms = int(delta.total_seconds() * 1000)
        
        await self.db.commit()
        await self.db.refresh(agent_run)
        
        logger.error(
            f"[AgentService] 任务失败: {run_id}, "
            f"错误: {error_message}, 耗时: {agent_run.latency_ms}ms"
        )
        
        return agent_run
    
    # ========================================
    # 异步执行逻辑
    # ========================================
    
    async def execute_agent_task(self, run_id: str) -> None:
        """
        执行 Agent 任务（在 BackgroundTask 中调用）
        
        状态流转：
        pending → running → retrieving → generating → checking → completed/failed
        
        参数：
        - run_id: 任务 ID
        """
        logger.info(f"[AgentService] 开始执行任务: {run_id}")
        
        try:
            # 获取任务
            agent_run = await self.get_agent_run(run_id)
            if not agent_run:
                logger.error(f"[AgentService] 任务不存在: {run_id}")
                return
            
            # 1. 更新状态为 running
            await self.update_status(
                run_id,
                AgentRunStatus.RUNNING,
                PROGRESS_MESSAGES[AgentRunStatus.RUNNING]
            )
            
            # 定义状态更新回调
            async def status_callback(status: str, message: str):
                await self.update_status(run_id, status, message)
            
            # 2. 使用 AgentExecutorFactory 执行
            try:
                output, citations, token_usage = await AgentExecutorFactory.execute_agent(
                    agent_type=agent_run.agent_type,
                    project_id=agent_run.project_id,
                    input_data=agent_run.input,
                    db=self.db,
                    status_callback=status_callback
                )
                
                # 3. 标记任务完成
                await self.mark_completed(
                    run_id=run_id,
                    output=output,
                    citations=citations,
                    token_usage=token_usage
                )
                
                logger.info(
                    f"[AgentService] 任务执行成功: {run_id}, "
                    f"token_usage={token_usage}, "
                    f"citations={len(citations)}"
                )
                
            except Exception as e:
                # 执行过程中的异常
                error_msg = f"Agent 执行异常: {str(e)}"
                logger.error(f"[AgentService] {error_msg}", exc_info=True)
                await self.mark_failed(run_id, error_msg)
                
        except Exception as e:
            # 全局异常处理
            error_msg = f"任务执行框架异常: {str(e)}"
            logger.error(f"[AgentService] {error_msg}", exc_info=True)
            
            # 尝试标记失败（如果任务存在）
            try:
                await self.mark_failed(run_id, error_msg)
            except:
                pass


# ========================================
# 便捷函数
# ========================================
async def create_agent_run(
    db: AsyncSession,
    project_id: str,
    agent_type: str,
    input_data: Optional[Dict[str, Any]] = None,
) -> AgentRun:
    """
    创建 AgentRun 的便捷函数
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - agent_type: Agent 类型
    - input_data: 输入参数
    
    返回：
    - AgentRun 实例
    """
    service = AgentService(db)
    return await service.create_agent_run(project_id, agent_type, input_data)


async def get_agent_run(
    db: AsyncSession,
    run_id: str,
) -> Optional[AgentRun]:
    """
    获取 AgentRun 的便捷函数
    """
    service = AgentService(db)
    return await service.get_agent_run(run_id)


async def execute_agent_task_background(
    db: AsyncSession,
    run_id: str,
) -> None:
    """
    在后台执行 Agent 任务的便捷函数
    
    注意：此函数设计为在 FastAPI BackgroundTasks 中运行。
    由于 BackgroundTasks 在请求结束后执行，而数据库会话可能已关闭，
    实际使用时需要创建新的数据库会话。
    """
    service = AgentService(db)
    await service.execute_agent_task(run_id)


# ========================================
# 任务恢复功能
# ========================================
async def recover_agent_runs(
    db: AsyncSession,
    execute_task_callback: callable,
) -> int:
    """
    恢复未完成的 AgentRun 任务
    
    服务启动时调用，查找所有活跃状态的任务并重新执行。
    
    本阶段恢复策略：从头重新执行。
    
    参数：
    - db: 数据库会话
    - execute_task_callback: 执行任务的回调函数，签名: async def callback(run_id: str)
    
    返回：
    - 恢复的任务数量
    """
    logger.info("[AgentService] 开始恢复未完成的 AgentRun 任务...")
    
    service = AgentService(db)
    
    # 获取所有活跃状态的任务
    active_runs = await service.get_active_runs()
    
    if not active_runs:
        logger.info("[AgentService] 没有需要恢复的任务")
        return 0
    
    logger.info(f"[AgentService] 发现 {len(active_runs)} 个需要恢复的任务")
    
    recovered_count = 0
    
    for run in active_runs:
        try:
            logger.info(
                f"[AgentService] 恢复任务: {run.id}, "
                f"类型: {run.agent_type}, 当前状态: {run.status}"
            )
            
            # 重置状态为 pending（从头执行）
            await service.update_status(
                run.id,
                AgentRunStatus.PENDING,
                "服务重启，任务已恢复，等待重新执行..."
            )
            
            # 提交任务到执行队列
            await execute_task_callback(run.id)
            
            recovered_count += 1
            
        except Exception as e:
            logger.error(
                f"[AgentService] 恢复任务失败: {run.id}, 错误: {str(e)}",
                exc_info=True
            )
    
    logger.info(f"[AgentService] 任务恢复完成，共恢复 {recovered_count} 个任务")
    
    return recovered_count
