// ========================================
// Project Insight Copilot v0.2
// 知识库检索测试组件
// ========================================
// 功能：
// 1. 构建知识库按钮
// 2. 构建中/成功/失败状态展示
// 3. 检索测试输入框
// 4. 展示召回片段列表
// 5. 展示引用 metadata
// 6. 检索无结果时展示资料不足提示
// ========================================

"use client";

import { useState, useCallback } from "react";
import { indexProject, search } from "@/lib/api";
import {
  ProjectIndexResponse,
  SearchResponse,
  SearchResultItem,
  FailedFileInfo,
} from "@/types";

interface KnowledgeBaseTestProps {
  projectId: string;
}

// 索引状态类型
type IndexStatus = "idle" | "indexing" | "success" | "failed";

// 检索状态类型
type SearchStatus = "idle" | "searching" | "success" | "failed" | "no_result";

export function KnowledgeBaseTest({ projectId }: KnowledgeBaseTestProps) {
  // ========================================
  // 索引相关状态
  // ========================================
  const [indexStatus, setIndexStatus] = useState<IndexStatus>("idle");
  const [indexResult, setIndexResult] = useState<ProjectIndexResponse | null>(null);
  const [indexError, setIndexError] = useState<string | null>(null);

  // ========================================
  // 检索相关状态
  // ========================================
  const [searchQuery, setSearchQuery] = useState("");
  const [searchStatus, setSearchStatus] = useState<SearchStatus>("idle");
  const [searchResult, setSearchResult] = useState<SearchResponse | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);

  // ========================================
  // 展开的结果项（用于查看完整内容）
  // ========================================
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set());

  // ========================================
  // 构建知识库
  // ========================================
  const handleIndexProject = useCallback(async () => {
    if (indexStatus === "indexing") return;

    setIndexStatus("indexing");
    setIndexError(null);
    setIndexResult(null);

    try {
      const result = await indexProject(projectId);
      setIndexResult(result);

      if (result.failed_count > 0) {
        setIndexStatus("failed");
      } else {
        setIndexStatus("success");
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "索引构建失败";
      setIndexError(errorMessage);
      setIndexStatus("failed");
    }
  }, [projectId, indexStatus]);

  // ========================================
  // 执行检索
  // ========================================
  const handleSearch = useCallback(async () => {
    if (!searchQuery.trim() || searchStatus === "searching") return;

    setSearchStatus("searching");
    setSearchError(null);
    setSearchResult(null);

    try {
      const result = await search(projectId, searchQuery.trim(), 5, 0.6);
      setSearchResult(result);

      if (!result.sufficient || result.total === 0) {
        setSearchStatus("no_result");
      } else {
        setSearchStatus("success");
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "检索失败";
      setSearchError(errorMessage);
      setSearchStatus("failed");
    }
  }, [projectId, searchQuery, searchStatus]);

  // ========================================
  // 回车搜索
  // ========================================
  const handleKeyPress = useCallback(
    (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSearch();
      }
    },
    [handleSearch]
  );

  // ========================================
  // 切换结果项展开状态
  // ========================================
  const toggleExpand = useCallback((chunkId: string) => {
    setExpandedItems((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(chunkId)) {
        newSet.delete(chunkId);
      } else {
        newSet.add(chunkId);
      }
      return newSet;
    });
  }, []);

  // ========================================
  // 获取索引状态显示文本
  // ========================================
  const getIndexStatusLabel = (status: IndexStatus): string => {
    switch (status) {
      case "idle":
        return "未开始";
      case "indexing":
        return "构建中...";
      case "success":
        return "构建成功";
      case "failed":
        return "构建失败";
    }
  };

  // ========================================
  // 获取索引状态样式
  // ========================================
  const getIndexStatusStyle = (status: IndexStatus): string => {
    switch (status) {
      case "idle":
        return "bg-gray-100 text-gray-600";
      case "indexing":
        return "bg-yellow-100 text-yellow-800";
      case "success":
        return "bg-green-100 text-green-800";
      case "failed":
        return "bg-red-100 text-red-800";
    }
  };

  // ========================================
  // 格式化相似度分数
  // ========================================
  const formatScore = (score: number): string => {
    return (score * 100).toFixed(1) + "%";
  };

  return (
    <div className="w-full">
      {/* ======================================== */}
      {/* 知识库索引区域 */}
      {/* ======================================== */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-medium text-gray-900">知识库索引</h3>
          <span
            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getIndexStatusStyle(
              indexStatus
            )}`}
          >
            {indexStatus === "indexing" && (
              <svg
                className="w-3 h-3 mr-1.5 animate-spin"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                ></circle>
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                ></path>
              </svg>
            )}
            {getIndexStatusLabel(indexStatus)}
          </span>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4">
            <button
              onClick={handleIndexProject}
              disabled={indexStatus === "indexing"}
              className={`
                inline-flex items-center px-4 py-2 text-sm font-medium rounded-lg transition-colors
                ${indexStatus === "indexing"
                  ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                  : "bg-purple-600 text-white hover:bg-purple-700"
                }
              `}
            >
              {indexStatus === "indexing" ? (
                <>
                  <svg
                    className="w-4 h-4 mr-2 animate-spin"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                  正在构建知识库...
                </>
              ) : (
                <>
                  <svg
                    className="w-4 h-4 mr-2"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4"
                    />
                  </svg>
                  构建知识库
                </>
              )}
            </button>

            <p className="text-sm text-gray-500">
              将项目下所有已解析的文件进行向量化索引，存入向量数据库
            </p>
          </div>

          {/* 索引结果展示 */}
          {indexResult && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <div className="flex flex-wrap gap-4 text-sm">
                <div className="flex items-center">
                  <span className="text-gray-500 mr-2">成功索引:</span>
                  <span className="font-medium text-green-600">
                    {indexResult.indexed_count} 个文件
                  </span>
                </div>
                {indexResult.failed_count > 0 && (
                  <div className="flex items-center">
                    <span className="text-gray-500 mr-2">失败:</span>
                    <span className="font-medium text-red-600">
                      {indexResult.failed_count} 个文件
                    </span>
                  </div>
                )}
              </div>

              {/* 失败文件列表 */}
              {indexResult.failed_files &&
                indexResult.failed_files.length > 0 && (
                  <div className="mt-3">
                    <p className="text-xs font-medium text-red-600 mb-2">
                      失败文件详情:
                    </p>
                    <ul className="space-y-1">
                      {indexResult.failed_files.map((file: FailedFileInfo) => (
                        <li
                          key={file.file_id}
                          className="text-xs text-red-500 bg-red-50 px-2 py-1 rounded"
                        >
                          <span className="font-medium">{file.file_name}</span>:{" "}
                          {file.error}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
            </div>
          )}

          {/* 索引错误 */}
          {indexError && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
                <p className="text-sm text-red-600">{indexError}</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ======================================== */}
      {/* 检索测试区域 */}
      {/* ======================================== */}
      <div>
        <h3 className="text-lg font-medium text-gray-900 mb-4">检索测试</h3>

        <div className="bg-white rounded-lg border border-gray-200 p-4">
          {/* 检索输入框 */}
          <div className="flex flex-col sm:flex-row gap-3 mb-4">
            <div className="flex-1">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="输入检索查询，例如：项目的整体架构是什么？"
                disabled={searchStatus === "searching"}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg 
                  focus:ring-2 focus:ring-blue-500 focus:border-blue-500
                  disabled:bg-gray-100 disabled:cursor-not-allowed
                  placeholder-gray-400 text-sm"
              />
            </div>
            <button
              onClick={handleSearch}
              disabled={searchStatus === "searching" || !searchQuery.trim()}
              className={`
                inline-flex items-center px-6 py-2 text-sm font-medium rounded-lg transition-colors
                ${searchStatus === "searching" || !searchQuery.trim()
                  ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                  : "bg-blue-600 text-white hover:bg-blue-700"
                }
              `}
            >
              {searchStatus === "searching" ? (
                <>
                  <svg
                    className="w-4 h-4 mr-2 animate-spin"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                  检索中...
                </>
              ) : (
                <>
                  <svg
                    className="w-4 h-4 mr-2"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                    />
                  </svg>
                  检索
                </>
              )}
            </button>
          </div>

          {/* 检索错误 */}
          {searchStatus === "failed" && searchError && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-600">{searchError}</p>
            </div>
          )}

          {/* 资料不足提示 */}
          {searchStatus === "no_result" && searchResult && (
            <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
              <div className="flex items-start">
                <svg
                  className="w-5 h-5 text-amber-500 mr-3 mt-0.5 flex-shrink-0"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                  />
                </svg>
                <div>
                  <h4 className="text-sm font-medium text-amber-800">
                    资料不足
                  </h4>
                  <p className="mt-1 text-sm text-amber-700">
                    {searchResult.message ||
                      "当前资料不足以回答该问题，请补充相关文档。"}
                  </p>
                  {searchResult.reason && (
                    <p className="mt-1 text-xs text-amber-600">
                      原因:{" "}
                      {searchResult.reason === "no_matching_chunks"
                        ? "向量库中没有匹配的结果"
                        : "匹配结果相似度低于阈值"}
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* 检索结果列表 */}
          {searchStatus === "success" && searchResult && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <p className="text-sm text-gray-500">
                  共找到{" "}
                  <span className="font-medium text-gray-900">
                    {searchResult.total}
                  </span>{" "}
                  个相关片段
                </p>
              </div>

              <div className="space-y-3">
                {searchResult.results.map((item: SearchResultItem) => {
                  const isExpanded = expandedItems.has(item.chunk_id);

                  return (
                    <div
                      key={item.chunk_id}
                      className="border border-gray-200 rounded-lg overflow-hidden"
                    >
                      {/* 结果头部：文件名和相似度 */}
                      <div
                        className="flex items-center justify-between px-4 py-3 bg-gray-50 cursor-pointer hover:bg-gray-100 transition-colors"
                        onClick={() => toggleExpand(item.chunk_id)}
                      >
                        <div className="flex items-center min-w-0">
                          <svg
                            className={`w-4 h-4 mr-2 text-gray-400 transition-transform ${
                              isExpanded ? "rotate-90" : ""
                            }`}
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={2}
                              d="M9 5l7 7-7 7"
                            />
                          </svg>
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-gray-900 truncate">
                              {item.file_name || "未知文件"}
                            </p>
                            {item.section_title && (
                              <p className="text-xs text-gray-500 truncate">
                                章节: {item.section_title}
                              </p>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-3 ml-4 flex-shrink-0">
                          <span
                            className={`
                              inline-flex items-center px-2 py-0.5 rounded text-xs font-medium
                              ${
                                item.similarity_score >= 0.8
                                  ? "bg-green-100 text-green-800"
                                  : item.similarity_score >= 0.7
                                  ? "bg-blue-100 text-blue-800"
                                  : "bg-gray-100 text-gray-600"
                              }
                            `}
                          >
                            相似度: {formatScore(item.similarity_score)}
                          </span>
                        </div>
                      </div>

                      {/* 内容预览（始终显示） */}
                      <div className="px-4 py-3">
                        <p className="text-sm text-gray-700 leading-relaxed">
                          {item.snippet ||
                            (item.content.length > 200
                              ? item.content.substring(0, 200) + "..."
                              : item.content)}
                        </p>
                      </div>

                      {/* 展开的详细内容和 metadata */}
                      {isExpanded && (
                        <div className="border-t border-gray-200 px-4 py-3">
                          {/* 完整内容 */}
                          {(item.snippet && item.content.length > 200) && (
                            <div className="mb-4">
                              <h5 className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">
                                完整内容
                              </h5>
                              <div className="p-3 bg-gray-50 rounded-lg">
                                <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono">
                                  {item.content}
                                </pre>
                              </div>
                            </div>
                          )}

                          {/* Metadata */}
                          <div>
                            <h5 className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">
                              引用信息 (Metadata)
                            </h5>
                            <div className="grid grid-cols-2 gap-3 text-sm">
                              {item.chunk_index !== undefined && (
                                <div>
                                  <span className="text-gray-500">切片序号:</span>
                                  <span className="ml-2 font-medium text-gray-900">
                                    {item.chunk_index}
                                  </span>
                                </div>
                              )}
                              {item.start_line !== undefined && (
                                <div>
                                  <span className="text-gray-500">行号:</span>
                                  <span className="ml-2 font-medium text-gray-900">
                                    {item.start_line}
                                    {item.end_line !== undefined &&
                                      item.end_line !== item.start_line &&
                                      ` - ${item.end_line}`}
                                  </span>
                                </div>
                              )}
                              {item.page_number && (
                                <div>
                                  <span className="text-gray-500">页码:</span>
                                  <span className="ml-2 font-medium text-gray-900">
                                    {item.page_number}
                                  </span>
                                </div>
                              )}
                              {item.file_path && (
                                <div className="col-span-2">
                                  <span className="text-gray-500">文件路径:</span>
                                  <span className="ml-2 font-medium text-gray-900 text-xs break-all">
                                    {item.file_path}
                                  </span>
                                </div>
                              )}
                              <div className="col-span-2">
                                <span className="text-gray-500">切片ID:</span>
                                <span className="ml-2 font-mono text-xs text-gray-600">
                                  {item.chunk_id}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* 提示信息 */}
          {searchStatus === "idle" && (
            <div className="text-center py-8 text-gray-500">
              <svg
                className="w-12 h-12 mx-auto text-gray-300 mb-3"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                />
              </svg>
              <p className="text-sm">输入查询以测试知识库检索功能</p>
              <p className="text-xs text-gray-400 mt-1">
                提示：按回车键快速检索
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
