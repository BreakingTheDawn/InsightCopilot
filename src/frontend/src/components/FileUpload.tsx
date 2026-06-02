// ========================================
// Project Insight Copilot v0.2
// 文件上传组件
// ========================================
// 支持拖拽和点击上传，支持批量上传
// 允许上传文档与文本源码格式的文件
// ========================================

"use client";

import { useRef, useState, useCallback, useEffect } from "react";
import { getFileUploadPolicy, uploadFile, uploadFilesBatch } from "@/lib/api";
import { FileUploadPolicy, FileUploadResponse } from "@/types";

interface FileUploadProps {
  projectId: string;
  onUploadSuccess?: (files: FileUploadResponse[]) => void;
  onUploadError?: (error: Error) => void;
}

export function FileUpload({ projectId, onUploadSuccess, onUploadError }: FileUploadProps) {
  // 引用隐藏的 file input
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  // 拖拽状态
  const [isDragging, setIsDragging] = useState(false);
  
  // 上传状态
  const [isUploading, setIsUploading] = useState(false);
  
  // 错误信息
  const [error, setError] = useState<string | null>(null);
  
  // 选中的文件列表（待上传）
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  // 后端上传策略状态
  const [policy, setPolicy] = useState<FileUploadPolicy | null>(null);
  const [isPolicyLoading, setIsPolicyLoading] = useState(true);
  const [policyError, setPolicyError] = useState<string | null>(null);

  // ========================================
  // 加载运行时上传策略
  // ========================================
  useEffect(() => {
    let isCancelled = false;

    const loadUploadPolicy = async () => {
      try {
        const data = await getFileUploadPolicy();
        if (!isCancelled) {
          setPolicy(data);
        }
      } catch (err) {
        if (!isCancelled) {
          const errorMessage = err instanceof Error ? err.message : "未知错误";
          setPolicyError(`无法加载上传规则：${errorMessage}。请刷新页面后重试。`);
        }
      } finally {
        if (!isCancelled) {
          setIsPolicyLoading(false);
        }
      }
    };

    loadUploadPolicy();

    return () => {
      isCancelled = true;
    };
  }, []);

  // ========================================
  // 验证文件类型
  // ========================================
  const isAllowedFile = useCallback((file: File): boolean => {
    if (!policy) return false;

    // 以扩展名为准，与后端上传契约保持一致
    const ext = file.name.toLowerCase().substring(file.name.lastIndexOf("."));
    return policy.allowed_extensions.some((allowedExtension) => (
      allowedExtension.toLowerCase() === ext
    ));
  }, [policy]);

  // ========================================
  // 验证文件大小
  // ========================================
  const isWithinSizeLimit = useCallback((file: File): boolean => {
    if (!policy) return false;

    return file.size <= policy.max_file_size_mb * 1024 * 1024;
  }, [policy]);

  // ========================================
  // 过滤文件列表
  // ========================================
  const filterFiles = useCallback(
    (files: FileList | File[]): { valid: File[]; invalidTypes: File[]; oversized: File[] } => {
      const fileArray = Array.from(files);
      const valid: File[] = [];
      const invalidTypes: File[] = [];
      const oversized: File[] = [];
      
      fileArray.forEach((file) => {
        if (!isAllowedFile(file)) {
          invalidTypes.push(file);
          return;
        }

        if (!isWithinSizeLimit(file)) {
          oversized.push(file);
          return;
        }

        valid.push(file);
      });
      
      return { valid, invalidTypes, oversized };
    },
    [isAllowedFile, isWithinSizeLimit]
  );

  // ========================================
  // 处理文件选择
  // ========================================
  const handleFiles = useCallback(
    (files: FileList | File[]) => {
      if (!policy) {
        setError(policyError || "上传规则尚未加载完成，请稍后重试。");
        return;
      }

      const { valid, invalidTypes, oversized } = filterFiles(files);
      const validationErrors: string[] = [];
      
      // 汇总类型和大小错误，让批量选择中的每类问题都可见。
      if (invalidTypes.length > 0) {
        const invalidNames = invalidTypes.map((file) => file.name).join(", ");
        validationErrors.push(`不支持的文件类型: ${invalidNames}。仅支持: ${policy.allowed_extensions.join(", ")}`);
      }

      if (oversized.length > 0) {
        const oversizedNames = oversized.map((file) => file.name).join(", ");
        validationErrors.push(`文件大小超过限制: ${oversizedNames}。单个文件最大允许: ${policy.max_file_size_mb} MB`);
      }

      setError(validationErrors.length > 0 ? validationErrors.join("；") : null);
      
      // 添加有效文件到选中列表
      if (valid.length > 0) {
        setSelectedFiles((prev) => [...prev, ...valid]);
      }
    },
    [filterFiles, policy, policyError]
  );

  // ========================================
  // 点击上传区域
  // ========================================
  const handleClick = useCallback(() => {
    if (!policy || isUploading) return;

    fileInputRef.current?.click();
  }, [isUploading, policy]);

  // ========================================
  // 处理 file input 变化
  // ========================================
  const handleFileInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      if (e.target.files) {
        handleFiles(e.target.files);
      }
    },
    [handleFiles]
  );

  // ========================================
  // 拖拽事件处理
  // ========================================
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(Boolean(policy) && !isUploading);
  }, [isUploading, policy]);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      
      if (policy && !isUploading && e.dataTransfer.files) {
        handleFiles(e.dataTransfer.files);
      }
    },
    [handleFiles, isUploading, policy]
  );

  // ========================================
  // 移除选中的文件
  // ========================================
  const handleRemoveFile = useCallback((index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  // ========================================
  // 上传文件
  // ========================================
  const handleUpload = useCallback(async () => {
    if (!policy) {
      setError(policyError || "上传规则尚未加载完成，请稍后重试。");
      return;
    }

    if (selectedFiles.length === 0) {
      setError("请先选择要上传的文件");
      return;
    }
    
    setIsUploading(true);
    setError(null);
    
    try {
      let uploadedFiles: FileUploadResponse[];
      
      if (selectedFiles.length === 1) {
        // 单个文件上传
        const result = await uploadFile(projectId, selectedFiles[0]);
        uploadedFiles = [result];
      } else {
        // 批量上传
        uploadedFiles = await uploadFilesBatch(projectId, selectedFiles);
      }
      
      // 清空选中的文件
      setSelectedFiles([]);
      
      // 调用成功回调
      if (onUploadSuccess) {
        onUploadSuccess(uploadedFiles);
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "上传失败";
      setError(errorMessage);
      
      if (onUploadError && err instanceof Error) {
        onUploadError(err);
      }
    } finally {
      setIsUploading(false);
    }
  }, [selectedFiles, projectId, onUploadSuccess, onUploadError, policy, policyError]);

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

  return (
    <div className="w-full">
      {/* 上传区域 */}
      <div
        onClick={handleClick}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        className={`
          relative border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
          transition-all duration-200
          ${isDragging
            ? "border-blue-500 bg-blue-50"
            : "border-gray-300 hover:border-gray-400 hover:bg-gray-50"
          }
          ${isUploading || !policy ? "cursor-not-allowed opacity-60" : ""}
        `}
        aria-disabled={isUploading || !policy}
      >
        {/* 隐藏的 file input */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={policy?.allowed_extensions.join(",")}
          onChange={handleFileInputChange}
          disabled={isUploading || !policy}
          className="hidden"
        />
        
        {/* 上传图标 */}
        <div className="flex justify-center mb-4">
          <svg
            className={`w-12 h-12 ${isDragging ? "text-blue-500" : "text-gray-400"}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>
        </div>
        
        {/* 上传提示文字 */}
        <p className="text-lg font-medium text-gray-700 mb-2">
          {isDragging ? "释放文件到此处" : "拖拽文件到此处，或点击选择文件"}
        </p>
        <p className="text-sm text-gray-500">
          {isPolicyLoading && "正在加载上传规则..."}
          {!isPolicyLoading && policy && (
            <>
              支持格式: {policy.allowed_extensions.join(", ")}
              <br />
              单个文件大小上限: {policy.max_file_size_mb} MB
            </>
          )}
          {!isPolicyLoading && !policy && "上传规则不可用，请刷新页面后重试。"}
        </p>
        
        {/* 上传中遮罩 */}
        {isUploading && (
          <div className="absolute inset-0 flex items-center justify-center bg-white bg-opacity-75 rounded-lg">
            <div className="flex flex-col items-center">
              <svg
                className="animate-spin h-8 w-8 text-blue-500 mb-2"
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
              <span className="text-gray-600">上传中...</span>
            </div>
          </div>
        )}
      </div>

      {/* 错误信息 */}
      {(policyError || error) && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-600">{policyError || error}</p>
        </div>
      )}

      {/* 选中的文件列表 */}
      {selectedFiles.length > 0 && (
        <div className="mt-4">
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-sm font-medium text-gray-700">
              已选择 {selectedFiles.length} 个文件
            </h4>
            <button
              onClick={() => setSelectedFiles([])}
              className="text-sm text-gray-500 hover:text-gray-700"
            >
              清空全部
            </button>
          </div>
          
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {selectedFiles.map((file, index) => (
              <div
                key={`${file.name}-${index}`}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg border border-gray-200"
              >
                <div className="flex items-center space-x-3 min-w-0">
                  {/* 文件图标 */}
                  <div className="flex-shrink-0">
                    <svg
                      className="w-8 h-8 text-gray-400"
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
                  </div>
                  
                  {/* 文件信息 */}
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-gray-700 truncate">
                      {file.name}
                    </p>
                    <p className="text-xs text-gray-500">
                      {formatFileSize(file.size)}
                    </p>
                  </div>
                </div>
                
                {/* 删除按钮 */}
                <button
                  onClick={() => handleRemoveFile(index)}
                  className="flex-shrink-0 ml-2 p-1 text-gray-400 hover:text-red-500 transition-colors"
                  title="移除文件"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              </div>
            ))}
          </div>
          
          {/* 上传按钮 */}
          <div className="mt-4">
            <button
              onClick={handleUpload}
              disabled={isUploading || !policy}
              className={`
                w-full py-2 px-4 rounded-lg font-medium
                transition-all duration-200
                ${isUploading || !policy
                  ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                  : "bg-blue-600 text-white hover:bg-blue-700"
                }
              `}
            >
              {isUploading ? "上传中..." : `上传 ${selectedFiles.length} 个文件`}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
