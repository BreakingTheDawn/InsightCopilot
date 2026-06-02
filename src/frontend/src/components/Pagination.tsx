// ========================================
// Project Insight Copilot v0.2
// 分页组件
// ========================================
// 提供通用的分页控制功能
// ========================================

"use client";

import { useCallback } from "react";

// ========================================
// 组件 Props
// ========================================

interface PaginationProps {
  /** 当前页码（从 0 开始） */
  currentPage: number;
  /** 每页数量 */
  pageSize: number;
  /** 总记录数 */
  total: number;
  /** 页码变化回调 */
  onPageChange: (page: number) => void;
}

// ========================================
// 组件
// ========================================

export function Pagination({
  currentPage,
  pageSize,
  total,
  onPageChange,
}: PaginationProps) {
  // 计算总页数
  const totalPages = Math.ceil(total / pageSize);
  
  // 计算显示的页码范围
  const getVisiblePages = useCallback(() => {
    const pages: number[] = [];
    const maxVisible = 5;
    
    if (totalPages <= maxVisible) {
      // 页数少，全部显示
      for (let i = 0; i < totalPages; i++) {
        pages.push(i);
      }
    } else {
      // 页数多，显示当前页附近的页码
      let start = Math.max(0, currentPage - 2);
      let end = Math.min(totalPages - 1, currentPage + 2);
      
      // 确保显示足够的页码
      if (end - start + 1 < maxVisible) {
        if (start === 0) {
          end = Math.min(totalPages - 1, maxVisible - 1);
        } else {
          start = Math.max(0, totalPages - maxVisible);
        }
      }
      
      for (let i = start; i <= end; i++) {
        pages.push(i);
      }
    }
    
    return pages;
  }, [currentPage, totalPages]);

  // 在所有 Hook 调用完成后隐藏不需要的分页控件
  if (total === 0 || totalPages <= 1) {
    return null;
  }

  const visiblePages = getVisiblePages();
  const isFirstPage = currentPage === 0;
  const isLastPage = currentPage >= totalPages - 1;

  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200">
      {/* 页码信息 */}
      <div className="flex items-center text-sm text-gray-700">
        <span>
          第 {currentPage * pageSize + 1} - {Math.min((currentPage + 1) * pageSize, total)} 条，
          共 {total} 条
        </span>
      </div>

      {/* 分页按钮 */}
      <div className="flex items-center space-x-1">
        {/* 上一页 */}
        <button
          onClick={() => onPageChange(currentPage - 1)}
          disabled={isFirstPage}
          className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
            isFirstPage
              ? "text-gray-300 bg-gray-50 cursor-not-allowed"
              : "text-gray-700 bg-white hover:bg-gray-50 border border-gray-300"
          }`}
        >
          上一页
        </button>

        {/* 第一页 */}
        {visiblePages[0] > 0 && (
          <>
            <button
              onClick={() => onPageChange(0)}
              className="px-3 py-1.5 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 border border-gray-300 transition-colors"
            >
              1
            </button>
            {visiblePages[0] > 1 && (
              <span className="px-2 text-gray-500">...</span>
            )}
          </>
        )}

        {/* 中间页码 */}
        {visiblePages.map((page) => (
          <button
            key={page}
            onClick={() => onPageChange(page)}
            className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              page === currentPage
                ? "bg-blue-600 text-white border border-blue-600"
                : "text-gray-700 bg-white hover:bg-gray-50 border border-gray-300"
            }`}
          >
            {page + 1}
          </button>
        ))}

        {/* 最后一页 */}
        {visiblePages[visiblePages.length - 1] < totalPages - 1 && (
          <>
            {visiblePages[visiblePages.length - 1] < totalPages - 2 && (
              <span className="px-2 text-gray-500">...</span>
            )}
            <button
              onClick={() => onPageChange(totalPages - 1)}
              className="px-3 py-1.5 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 border border-gray-300 transition-colors"
            >
              {totalPages}
            </button>
          </>
        )}

        {/* 下一页 */}
        <button
          onClick={() => onPageChange(currentPage + 1)}
          disabled={isLastPage}
          className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
            isLastPage
              ? "text-gray-300 bg-gray-50 cursor-not-allowed"
              : "text-gray-700 bg-white hover:bg-gray-50 border border-gray-300"
          }`}
        >
          下一页
        </button>
      </div>
    </div>
  );
}
