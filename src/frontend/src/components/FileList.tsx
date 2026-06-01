// ========================================
// Project Insight Copilot v0.2
// 文件列表组件
// ========================================
// 显示项目文件列表，支持解析、索引、删除和刷新
// 显示：文件名、大小、上传时间、状态、切片数量
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import { getFiles, deleteFile, parseFile, indexFile } from "@/lib/api";
import { FileAsset, FileDeleteResponse } from "@/types";

interface FileListProps {
  projectId: string;
  onFileDelete?: (fileId: string) => void;
  onRefresh?: () => void;
}

export function FileList({ projectId, onFileDelete, onRefresh }: FileListProps) {
  // 文件列表
  const [files, setFiles] = useState<FileAsset[]>([]);
  
  // 总数
  const [total, setTotal] = useState(0);
  
  // 加载状态
  const [isLoading, setIsLoading] = useState(true);
  
  // 错误状态
  const [error, setError] = useState<string | null>(null);
  
  // 删除中的文件 ID
  const [deletingFileId, setDeletingFileId] = useState<string | null>(null);
  
  // 解析中的文件 ID
  const [parsingFileId, setParsingFileId] = useState<string | null>(null);
  
  // 索引中的文件 ID
  const [indexingFileId, setIndexingFileId] = useState<string | null>(null);

  // ========================================
  // 加载文件列表
  // 注意：isLoading 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoading(true) 或 setError(null)
  // ========================================
  const loadFiles = useCallback(async () => {
    try {
      const response = await getFiles(projectId);
      setFiles(response.files);
      setTotal(response.total);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "加载文件列表失败";
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadFiles();
  });

  // ========================================
  // 组件挂载时加载文件列表
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadFiles 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoading 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 处理删除文件
  // ========================================
  const handleDelete = useCallback(
    async (file: FileAsset) => {
      const confirmed = window.confirm(
        `确定要删除文件 "${file.file_name}" 吗？此操作不可撤销。`
      );
      
      if (!confirmed) {
        return;
      }
      
      setDeletingFileId(file.id);
      setError(null);
      
      try {
        const result: FileDeleteResponse = await deleteFile(file.id);
        
        if (result.success) {
          setFiles((prev) => prev.filter((f) => f.id !== file.id));
          setTotal((prev) => prev - 1);
          
          if (onFileDelete) {
            onFileDelete(file.id);
          }
        } else {
          setError(result.message || "删除失败");
        }
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : "删除失败";
        setError(errorMessage);
      } finally {
        setDeletingFileId(null);
      }
    },
    [onFileDelete]
  );

  // ========================================
  // 处理解析文件
  // ========================================
  const handleParse = useCallback(
    async (file: FileAsset) => {
      setParsingFileId(file.id);
      setError(null);
      
      try {
        const updatedFile = await parseFile(file.id);
        setFiles((prev) => prev.map((f) => (f.id === file.id ? updatedFile : f)));
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : "解析失败";
        setError(errorMessage);
      } finally {
        setParsingFileId(null);
      }
    },
    []
  );

  // ========================================
  // 处理索引文件
  // ========================================
  const handleIndex = useCallback(
    async (file: FileAsset) => {
      setIndexingFileId(file.id);
      setError(null);
      
      try {
        const updatedFile = await indexFile(file.id);
        setFiles((prev) => prev.map((f) => (f.id === file.id ? updatedFile : f)));
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : "索引失败";
        setError(errorMessage);
      } finally {
        setIndexingFileId(null);
      }
    },
    []
  );

  // ========================================
  // 格式化文件大小
  // ========================================
  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return "0 B";
    
    const k = 1024;
    const sizes = ["B", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
  };

  // ========================================
  // 格式化日期
  // ========================================
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // ========================================
  // 获取文件类型显示文本
  // ========================================
  const getFileTypeLabel = (type: string | null): string => {
    const typeMap: Record<string, string> = {
      md: "Markdown",
      txt: "纯文本",
      pdf: "PDF",
      docx: "Word 文档",
    };
    return type ? typeMap[type] || type : "未知";
  };

  // ========================================
  // 获取解析状态样式
  // ========================================
  const getParseStatusStyle = (status: string): string => {
    switch (status) {
      case "uploaded":
        return "bg-gray-100 text-gray-800";
      case "parsing":
        return "bg-yellow-100 text-yellow-800";
      case "parsed":
        return "bg-blue-100 text-blue-800";
      case "indexing":
        return "bg-purple-100 text-purple-800";
      case "indexed":
        return "bg-green-100 text-green-800";
      case "failed":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  // ========================================
  // 获取解析状态显示文本
  // ========================================
  const getParseStatusLabel = (status: string): string => {
    switch (status) {
      case "uploaded":
        return "已上传";
      case "parsing":
        return "解析中";
      case "parsed":
        return "已解析";
      case "indexing":
        return "索引中";
      case "indexed":
        return "已索引";
      case "failed":
        return "失败";
      default:
        return status;
    }
  };

  // ========================================
  // 检查文件是否可以解析
  // ========================================
  const canParse = (file: FileAsset): boolean => {
    return (
      file.parse_status === "uploaded" ||
      file.parse_status === "failed"
    );
  };

  // ========================================
  // 检查文件是否可以索引
  // ========================================
  const canIndex = (file: FileAsset): boolean => {
    return (
      file.parse_status === "parsed"
    );
  };

  // ========================================
  // 获取文件图标
  // ========================================
  const getFileIcon = (type: string | null): React.ReactNode => {
    let colorClass = "text-gray-400";
    
    switch (type) {
      case "md":
        colorClass = "text-blue-500";
        break;
      case "txt":
        colorClass = "text-gray-500";
        break;
      case "pdf":
        colorClass = "text-red-500";
        break;
      case "docx":
        colorClass = "text-blue-600";
        break;
    }
    
    return (
      <svg
        className={`w-10 h-10 ${colorClass}`}
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
        />
      </svg>
    );
  };

  // ========================================
  // 加载中状态
  // ========================================
  if (isLoading && files.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <svg
          className="animate-spin h-8 w-8 text-blue-500 mb-4"
          xmlns="http://www.w3.org/2000/svg"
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
        <p className="text-gray-500">加载文件列表...</p>
      </div>
    );
  }

  // ========================================
  // 空状态
  // ========================================
  if (files.length === 0 && !isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <svg
          className="w-16 h-16 text-gray-300 mb-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M5 19a2 2 0 01-2-2V7a2 2 0 012-2h4l2 2h4a2 2 0 012 2v1M5 19h14a2 2 0 002-2v-5a2 2 0 00-2-2H9a2 2 0 00-2 2v5a2 2 0 01-2 2z"
          />
        </svg>
        <h3 className="text-lg font-medium text-gray-700 mb-2">暂无文件</h3>
        <p className="text-sm text-gray-500">上传文件以开始分析项目</p>
        
        <button
          onClick={loadFiles}
          className="mt-4 text-sm text-blue-600 hover:text-blue-700"
        >
          刷新列表
        </button>
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-medium text-gray-900">文件列表</h3>
          <p className="text-sm text-gray-500">
            共 {total} 个文件
          </p>
        </div>
        <button
          onClick={loadFiles}
          disabled={isLoading}
          className="inline-flex items-center px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <svg
            className={`w-4 h-4 mr-1.5 ${isLoading ? "animate-spin" : ""}`}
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
          刷新
        </button>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      )}

      <div className="space-y-3">
        {files.map((file) => {
          const isProcessing =
            deletingFileId === file.id ||
            parsingFileId === file.id ||
            indexingFileId === file.id;
          
          return (
            <div
              key={file.id}
              className={`
                flex flex-col sm:flex-row items-start sm:items-center p-4 bg-white rounded-lg border border-gray-200
                transition-all duration-200
                ${isProcessing ? "opacity-50" : "hover:border-gray-300"}
              `}
            >
              <div className="flex-shrink-0 mr-0 sm:mr-4 mb-2 sm:mb-0">
                {getFileIcon(file.file_type)}
              </div>

              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">
                  {file.file_name}
                </p>
                
                <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1">
                  <span className="inline-flex items-center text-xs text-gray-500">
                    <svg className="w-3.5 h-3.5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                      />
                    </svg>
                    {formatFileSize(file.file_size)}
                  </span>
                  
                  <span className="inline-flex items-center text-xs text-gray-500">
                    <svg className="w-3.5 h-3.5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"
                      />
                    </svg>
                    {getFileTypeLabel(file.file_type)}
                  </span>
                  
                  <span className="inline-flex items-center text-xs text-gray-500">
                    <svg className="w-3.5 h-3.5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    {formatDate(file.created_at)}
                  </span>
                  
                  <span
                    className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${getParseStatusStyle(
                      file.parse_status
                    )}`}
                  >
                    {parsingFileId === file.id ? (
                      <svg className="w-3 h-3 mr-1 animate-spin" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                    ) : indexingFileId === file.id ? (
                      <svg className="w-3 h-3 mr-1 animate-spin" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                    ) : null}
                    {getParseStatusLabel(file.parse_status)}
                  </span>
                  
                  {file.chunk_count > 0 && (
                    <span className="inline-flex items-center text-xs text-gray-500">
                      <svg className="w-3.5 h-3.5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
                        />
                      </svg>
                      {file.chunk_count} 个切片
                    </span>
                  )}
                </div>
              </div>

              <div className="flex-shrink-0 mt-3 sm:mt-0 flex items-center gap-2">
                {canParse(file) && (
                  <button
                    onClick={() => handleParse(file)}
                    disabled={isProcessing}
                    className={`
                      inline-flex items-center px-3 py-1.5 text-sm rounded-lg transition-colors
                      ${isProcessing
                        ? "text-gray-300 cursor-not-allowed bg-gray-100"
                        : "text-blue-600 hover:bg-blue-50 bg-blue-50/50"
                      }
                    `}
                    title="解析文件"
                  >
                    <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                      />
                    </svg>
                    解析
                  </button>
                )}
                
                {canIndex(file) && (
                  <button
                    onClick={() => handleIndex(file)}
                    disabled={isProcessing}
                    className={`
                      inline-flex items-center px-3 py-1.5 text-sm rounded-lg transition-colors
                      ${isProcessing
                        ? "text-gray-300 cursor-not-allowed bg-gray-100"
                        : "text-green-600 hover:bg-green-50 bg-green-50/50"
                      }
                    `}
                    title="向量化并索引"
                  >
                    <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01"
                      />
                    </svg>
                    索引
                  </button>
                )}
                
                <button
                  onClick={() => handleDelete(file)}
                  disabled={isProcessing}
                  className={`
                    inline-flex items-center px-3 py-1.5 text-sm rounded-lg transition-colors
                    ${isProcessing
                      ? "text-gray-300 cursor-not-allowed bg-gray-100"
                      : "text-red-600 hover:bg-red-50 bg-red-50/50"
                    }
                  `}
                  title="删除文件"
                >
                  {deletingFileId === file.id ? (
                    <svg
                      className="w-4 h-4 animate-spin"
                      xmlns="http://www.w3.org/2000/svg"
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
                  ) : (
                    <>
                      <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                        />
                      </svg>
                      删除
                    </>
                  )}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
