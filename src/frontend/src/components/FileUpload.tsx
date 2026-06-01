// ========================================
// Project Insight Copilot v0.2
// 文件上传组件
// ========================================
// 支持拖拽和点击上传，支持批量上传
// 只允许上传 .md, .txt, .pdf, .docx 格式的文件
// ========================================

"use client";

import { useRef, useState, useCallback } from "react";
import { uploadFile, uploadFilesBatch } from "@/lib/api";
import { FileUploadResponse } from "@/types";

interface FileUploadProps {
  projectId: string;
  onUploadSuccess?: (files: FileUploadResponse[]) => void;
  onUploadError?: (error: Error) => void;
}

// 允许的文件类型
const ALLOWED_EXTENSIONS = [".md", ".txt", ".pdf", ".docx"];
const ALLOWED_TYPES = [
  "text/markdown",
  "text/plain",
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
];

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

  // ========================================
  // 验证文件类型
  // ========================================
  const isAllowedFile = useCallback((file: File): boolean => {
    // 检查文件扩展名
    const ext = file.name.toLowerCase().substring(file.name.lastIndexOf("."));
    if (ALLOWED_EXTENSIONS.includes(ext)) {
      return true;
    }
    
    // 检查 MIME 类型
    if (ALLOWED_TYPES.includes(file.type)) {
      return true;
    }
    
    return false;
  }, []);

  // ========================================
  // 过滤文件列表
  // ========================================
  const filterFiles = useCallback(
    (files: FileList | File[]): { valid: File[]; invalid: File[] } => {
      const fileArray = Array.from(files);
      const valid: File[] = [];
      const invalid: File[] = [];
      
      fileArray.forEach((file) => {
        if (isAllowedFile(file)) {
          valid.push(file);
        } else {
          invalid.push(file);
        }
      });
      
      return { valid, invalid };
    },
    [isAllowedFile]
  );

  // ========================================
  // 处理文件选择
  // ========================================
  const handleFiles = useCallback(
    (files: FileList | File[]) => {
      const { valid, invalid } = filterFiles(files);
      
      // 如果有无效文件，显示错误
      if (invalid.length > 0) {
        const invalidNames = invalid.map((f) => f.name).join(", ");
        setError(`不支持的文件类型: ${invalidNames}。仅支持: ${ALLOWED_EXTENSIONS.join(", ")}`);
      } else {
        setError(null);
      }
      
      // 添加有效文件到选中列表
      if (valid.length > 0) {
        setSelectedFiles((prev) => [...prev, ...valid]);
      }
    },
    [filterFiles]
  );

  // ========================================
  // 点击上传区域
  // ========================================
  const handleClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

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
    setIsDragging(true);
  }, []);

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
      
      if (e.dataTransfer.files) {
        handleFiles(e.dataTransfer.files);
      }
    },
    [handleFiles]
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
  }, [selectedFiles, projectId, onUploadSuccess, onUploadError]);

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
          ${isUploading ? "pointer-events-none opacity-60" : ""}
        `}
      >
        {/* 隐藏的 file input */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".md,.txt,.pdf,.docx"
          onChange={handleFileInputChange}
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
          支持: {ALLOWED_EXTENSIONS.join(", ")}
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
      {error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-600">{error}</p>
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
              disabled={isUploading}
              className={`
                w-full py-2 px-4 rounded-lg font-medium
                transition-all duration-200
                ${isUploading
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
