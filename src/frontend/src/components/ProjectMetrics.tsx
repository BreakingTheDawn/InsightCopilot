// ========================================
// Project Insight Copilot v0.2
// 项目指标统计组件
// ========================================
// 展示项目的效果指标统计和低质量回答列表
// 包含：指标卡片网格、低质量回答列表、疑似幻觉回答列表、低引用评分回答列表
// 支持：分页、数据刷新、跳转到对应对话
// ========================================

"use client";

import Link from "next/link";
import { useState, useEffect, useCallback, useEffectEvent } from "react";
import {
  getProjectMetrics,
  getLowQualityAnswers,
  getHallucinationAnswers,
  getLowCitationAnswers,
} from "@/lib/api";
import {
  ProjectMetricsResponse,
  LowQualityAnswerItem,
  HallucinationAnswerItem,
  LowCitationAnswerItem,
} from "@/types";
import {
  MetricsCard,
  ANSWER_ACCURACY_CONFIG,
  CITATION_HIT_RATE_CONFIG,
  HALLUCINATION_RATE_CONFIG,
  USER_ADOPTION_RATE_CONFIG,
  AVG_RESPONSE_LATENCY_CONFIG,
  AVG_AGENT_LATENCY_CONFIG,
  AVG_MATERIAL_HEALTH_CONFIG,
} from "@/components/MetricsCard";
import { Pagination } from "@/components/Pagination";

// ========================================
// 组件 Props
// ========================================

interface ProjectMetricsProps {
  /** 项目 ID */
  projectId: string;
}

// 分页常量
const PAGE_SIZE = 10;

// ========================================
// 组件
// ========================================

export function ProjectMetrics({ projectId }: ProjectMetricsProps) {
  // 指标数据
  const [metrics, setMetrics] = useState<ProjectMetricsResponse | null>(null);
  
  // 低质量回答列表
  const [lowQualityAnswers, setLowQualityAnswers] = useState<LowQualityAnswerItem[]>([]);
  const [lowQualityTotal, setLowQualityTotal] = useState(0);
  const [lowQualityPage, setLowQualityPage] = useState(0);
  
  // 疑似幻觉回答列表
  const [hallucinationAnswers, setHallucinationAnswers] = useState<HallucinationAnswerItem[]>([]);
  const [hallucinationTotal, setHallucinationTotal] = useState(0);
  const [hallucinationPage, setHallucinationPage] = useState(0);
  
  // 低引用评分回答列表
  const [lowCitationAnswers, setLowCitationAnswers] = useState<LowCitationAnswerItem[]>([]);
  const [lowCitationTotal, setLowCitationTotal] = useState(0);
  const [lowCitationPage, setLowCitationPage] = useState(0);
  
  // 加载状态
  const [isLoading, setIsLoading] = useState(true);
  
  // 刷新状态
  const [isRefreshing, setIsRefreshing] = useState(false);
  
  // 错误状态
  const [error, setError] = useState<string | null>(null);

  // ========================================
  // 加载所有数据
  // ========================================
  const loadData = useCallback(async (showLoading: boolean = true) => {
    if (!projectId) return;
    
    if (showLoading) {
      setIsLoading(true);
    } else {
      setIsRefreshing(true);
    }
    setError(null);
    
    try {
      // 并行加载所有数据
      const [
        metricsData,
        lowQualityData,
        hallucinationData,
        lowCitationData,
      ] = await Promise.all([
        getProjectMetrics(projectId),
        getLowQualityAnswers(projectId, lowQualityPage * PAGE_SIZE, PAGE_SIZE),
        getHallucinationAnswers(projectId, hallucinationPage * PAGE_SIZE, PAGE_SIZE),
        getLowCitationAnswers(projectId, lowCitationPage * PAGE_SIZE, PAGE_SIZE),
      ]);
      
      setMetrics(metricsData);
      setLowQualityAnswers(lowQualityData.items);
      setLowQualityTotal(lowQualityData.total);
      setHallucinationAnswers(hallucinationData.items);
      setHallucinationTotal(hallucinationData.total);
      setLowCitationAnswers(lowCitationData.items);
      setLowCitationTotal(lowCitationData.total);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "加载数据失败";
      setError(errorMessage);
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [projectId, lowQualityPage, hallucinationPage, lowCitationPage]);

  // ========================================
  // 刷新数据（保持当前分页）
  // ========================================
  const handleRefresh = useCallback(() => {
    loadData(false);
  }, [loadData]);

  // ========================================
  // 低质量回答分页变化
  // ========================================
  const handleLowQualityPageChange = useCallback((page: number) => {
    setLowQualityPage(page);
  }, []);

  // ========================================
  // 疑似幻觉回答分页变化
  // ========================================
  const handleHallucinationPageChange = useCallback((page: number) => {
    setHallucinationPage(page);
  }, []);

  // ========================================
  // 低引用评分回答分页变化
  // ========================================
  const handleLowCitationPageChange = useCallback((page: number) => {
    setLowCitationPage(page);
  }, []);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadData();
  });

  // ========================================
  // 在渲染完成后触发分页刷新，避免在 effect 内同步更新状态
  // ========================================
  const onPaginationChange = useEffectEvent(() => {
    if (!isLoading && !isRefreshing && metrics) {
      loadData(false);
    }
  });

  // ========================================
  // 组件挂载时加载数据
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 分页变化时重新加载数据
  // ========================================
  useEffect(() => {
    queueMicrotask(() => {
      onPaginationChange();
    });
  }, [lowQualityPage, hallucinationPage, lowCitationPage]);

  // ========================================
  // 格式化日期
  // ========================================
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // ========================================
  // 生成跳转到对话的链接
  // ========================================
  const getChatLink = (sessionId: string, messageId: string): string => {
    return `/projects/${projectId}/chat?session=${sessionId}#${messageId}`;
  };

  // ========================================
  // 加载中状态
  // ========================================
  if (isLoading) {
    return (
      <div>
        {/* 骨架屏：指标卡片网格 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 mb-8">
          {Array.from({ length: 7 }).map((_, index) => (
            <div key={index} className="h-40 bg-gray-200 rounded-lg animate-pulse"></div>
          ))}
        </div>

        {/* 骨架屏：列表区域 */}
        <div className="space-y-6">
          {Array.from({ length: 3 }).map((_, index) => (
            <div key={index} className="h-64 bg-gray-200 rounded-lg animate-pulse"></div>
          ))}
        </div>
      </div>
    );
  }

  // ========================================
  // 错误状态
  // ========================================
  if (error) {
    return (
      <div className="bg-white rounded-lg border border-gray-200 p-8 text-center">
        <svg
          className="mx-auto h-12 w-12 text-red-400"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
          />
        </svg>
        <h3 className="mt-4 text-lg font-medium text-gray-900">加载数据失败</h3>
        <p className="mt-2 text-sm text-gray-500">{error}</p>
        <button
          onClick={handleRefresh}
          className="mt-6 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        >
          重试
        </button>
      </div>
    );
  }

  return (
    <div>
      {/* ========================================
          刷新按钮
          ======================================== */}
      <div className="flex justify-end mb-4">
        <button
          onClick={handleRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <svg
            className={`w-4 h-4 mr-2 ${isRefreshing ? "animate-spin" : ""}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          {isRefreshing ? "刷新中..." : "刷新数据"}
        </button>
      </div>

      {/* ========================================
          指标卡片网格
          ======================================== */}
      {metrics && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 mb-8">
          <MetricsCard
            config={ANSWER_ACCURACY_CONFIG}
            data={metrics.answer_accuracy}
          />
          <MetricsCard
            config={CITATION_HIT_RATE_CONFIG}
            data={metrics.citation_hit_rate}
          />
          <MetricsCard
            config={HALLUCINATION_RATE_CONFIG}
            data={metrics.hallucination_rate}
          />
          <MetricsCard
            config={USER_ADOPTION_RATE_CONFIG}
            data={metrics.user_adoption_rate}
          />
          <MetricsCard
            config={AVG_RESPONSE_LATENCY_CONFIG}
            data={metrics.avg_response_latency}
          />
          <MetricsCard
            config={AVG_AGENT_LATENCY_CONFIG}
            data={metrics.avg_agent_latency}
          />
          <MetricsCard
            config={AVG_MATERIAL_HEALTH_CONFIG}
            data={metrics.avg_material_health}
          />
        </div>
      )}

      {/* ========================================
          数据统计概览
          ======================================== */}
      {metrics && metrics.summary && (
        <div className="bg-white rounded-lg border border-gray-200 p-6 mb-8">
          <h3 className="text-lg font-medium text-gray-900 mb-4">数据统计概览</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">
                {metrics.summary.total_feedback}
              </div>
              <div className="text-sm text-gray-500 mt-1">总反馈数</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">
                {metrics.summary.total_answers}
              </div>
              <div className="text-sm text-gray-500 mt-1">总回答数</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">
                {metrics.summary.total_agent_runs}
              </div>
              <div className="text-sm text-gray-500 mt-1">Agent 执行次数</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">
                {metrics.summary.total_health_reports}
              </div>
              <div className="text-sm text-gray-500 mt-1">健康报告数</div>
            </div>
          </div>
        </div>
      )}

      {/* ========================================
          低质量回答列表
          ======================================== */}
      <div className="bg-white rounded-lg border border-gray-200 mb-6 overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">低质量回答</h3>
          <span className="text-sm text-gray-500">
            准确性评分 ＜ 4 分
          </span>
        </div>

        {lowQualityAnswers.length > 0 ? (
          <>
            <div className="divide-y divide-gray-100">
              {lowQualityAnswers.map((item) => (
                <Link
                  key={item.message_id}
                  href={getChatLink(item.session_id, item.message_id)}
                  className="block p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 mb-1 truncate">
                        {item.question}
                      </p>
                      <p className="text-xs text-gray-500 line-clamp-2">
                        {item.answer_summary}
                      </p>
                    </div>
                    <div className="ml-4 flex-shrink-0">
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-red-100 text-red-800">
                        {item.accuracy_score} 分
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="text-xs text-gray-400">
                      {formatDate(item.created_at)}
                    </div>
                    <div className="text-xs text-blue-600 flex items-center">
                      查看对话
                      <svg className="w-3 h-3 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
            <Pagination
              currentPage={lowQualityPage}
              pageSize={PAGE_SIZE}
              total={lowQualityTotal}
              onPageChange={handleLowQualityPageChange}
            />
          </>
        ) : (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-gray-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <p className="mt-4 text-sm text-gray-500">暂无低质量回答</p>
            <p className="mt-1 text-xs text-gray-400">
              当有用户对回答准确性评分低于 4 分时，会显示在这里
            </p>
          </div>
        )}
      </div>

      {/* ========================================
          疑似幻觉回答列表
          ======================================== */}
      <div className="bg-white rounded-lg border border-gray-200 mb-6 overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">疑似幻觉回答</h3>
          <span className="text-sm text-gray-500">
            被标记为疑似幻觉
          </span>
        </div>

        {hallucinationAnswers.length > 0 ? (
          <>
            <div className="divide-y divide-gray-100">
              {hallucinationAnswers.map((item) => (
                <Link
                  key={item.message_id}
                  href={getChatLink(item.session_id, item.message_id)}
                  className="block p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 mb-1 truncate">
                        {item.question}
                      </p>
                      <p className="text-xs text-gray-500 line-clamp-2">
                        {item.answer_summary}
                      </p>
                      {item.comment && (
                        <p className="text-xs text-orange-600 mt-2 bg-orange-50 p-2 rounded">
                          用户备注：{item.comment}
                        </p>
                      )}
                    </div>
                    <div className="ml-4 flex-shrink-0">
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-orange-100 text-orange-800">
                        疑似幻觉
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="text-xs text-gray-400">
                      {formatDate(item.created_at)}
                    </div>
                    <div className="text-xs text-blue-600 flex items-center">
                      查看对话
                      <svg className="w-3 h-3 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
            <Pagination
              currentPage={hallucinationPage}
              pageSize={PAGE_SIZE}
              total={hallucinationTotal}
              onPageChange={handleHallucinationPageChange}
            />
          </>
        ) : (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-gray-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <p className="mt-4 text-sm text-gray-500">暂无疑似幻觉回答</p>
            <p className="mt-1 text-xs text-gray-400">
              当用户标记回答为疑似幻觉时，会显示在这里
            </p>
          </div>
        )}
      </div>

      {/* ========================================
          低引用评分回答列表
          ======================================== */}
      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">低引用评分回答</h3>
          <span className="text-sm text-gray-500">
            引用评分 ＜ 4 分
          </span>
        </div>

        {lowCitationAnswers.length > 0 ? (
          <>
            <div className="divide-y divide-gray-100">
              {lowCitationAnswers.map((item) => (
                <Link
                  key={item.message_id}
                  href={getChatLink(item.session_id, item.message_id)}
                  className="block p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 mb-1 truncate">
                        {item.question}
                      </p>
                      <p className="text-xs text-gray-500 line-clamp-2">
                        {item.answer_summary}
                      </p>
                    </div>
                    <div className="ml-4 flex-shrink-0">
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-yellow-100 text-yellow-800">
                        {item.citation_score} 分
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="text-xs text-gray-400">
                      {formatDate(item.created_at)}
                    </div>
                    <div className="text-xs text-blue-600 flex items-center">
                      查看对话
                      <svg className="w-3 h-3 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
            <Pagination
              currentPage={lowCitationPage}
              pageSize={PAGE_SIZE}
              total={lowCitationTotal}
              onPageChange={handleLowCitationPageChange}
            />
          </>
        ) : (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-gray-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <p className="mt-4 text-sm text-gray-500">暂无低引用评分回答</p>
            <p className="mt-1 text-xs text-gray-400">
              当有用户对回答引用质量评分低于 4 分时，会显示在这里
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
