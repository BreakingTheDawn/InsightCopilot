// ========================================
// Project Insight Copilot v0.2
// AIResponse 组件
// ========================================
// AI 回答结构化展示组件
// 功能：
// 1. 解析 Markdown 格式的 AI 回答
// 2. 分为 5 个固定部分展示：
//    - 结论摘要
//    - 已确认信息
//    - 合理推断
//    - 资料不足或不确定点
//    - 建议追问
// 3. 展示可信度和证据等级标签
// 4. 展示引用来源
// ========================================

"use client";

import { useState } from "react";
import { ChatMessage, CitationItem, ParsedAIResponse, ParsedInfoItem } from "@/types";
import { StatusBadges } from "./Badges";
import { CitationList } from "./CitationList";
import { FollowUpQuestions } from "./FollowUpQuestions";
import { FeedbackForm } from "./FeedbackForm";

interface AIResponseProps {
  message: ChatMessage;
  onSelectQuestion: (question: string) => void;
}

// ========================================
// 解析 AI 回答内容
// 从 Markdown 中提取 5 个固定部分
// ========================================
function parseAIResponse(content: string): ParsedAIResponse {
  const defaultResult: ParsedAIResponse = {
    conclusion_summary: "",
    confirmed_info: [],
    reasonable_inferences: [],
    insufficient_info: [],
    suggested_questions: [],
    raw_content: content,
    parse_success: false,
  };

  if (!content) {
    return defaultResult;
  }

  try {
    // 按标题分割内容
    const sections = splitByHeadings(content);

    return {
      conclusion_summary: sections.conclusion_summary || "",
      confirmed_info: parseInfoItems(sections.confirmed_info || ""),
      reasonable_inferences: parseInfoItems(sections.reasonable_inferences || ""),
      insufficient_info: parseListItems(sections.insufficient_info || ""),
      suggested_questions: parseListItems(sections.suggested_questions || ""),
      raw_content: content,
      parse_success: true,
    };
  } catch {
    // 解析失败时返回默认结构，但保留原始内容
    return {
      ...defaultResult,
      conclusion_summary: content,
    };
  }
}

// ========================================
// 按 Markdown 标题分割内容
// ========================================
function splitByHeadings(content: string): Record<string, string> {
  const sections: Record<string, string> = {};

  // 标题模式：支持 ## 标题
  const patterns: Record<string, RegExp> = {
    conclusion_summary: /^##\s*结论摘要\s*$/m,
    confirmed_info: /^##\s*已确认信息\s*$/m,
    reasonable_inferences: /^##\s*合理推断\s*$/m,
    insufficient_info: /^##\s*资料不足或不确定点\s*$/m,
    suggested_questions: /^##\s*建议追问\s*$/m,
  };

  const lines = content.split("\n");
  let currentSection: string | null = null;
  let sectionContent: string[] = [];

  for (const line of lines) {
    let matched = false;

    // 检查是否是新的标题
    for (const [section, pattern] of Object.entries(patterns)) {
      if (pattern.test(line)) {
        // 保存当前 section 的内容
        if (currentSection && sectionContent.length > 0) {
          sections[currentSection] = sectionContent.join("\n").trim();
        }
        currentSection = section;
        sectionContent = [];
        matched = true;
        break;
      }
    }

    // 如果不是标题，添加到当前 section
    if (!matched && currentSection) {
      sectionContent.push(line);
    } else if (!matched && !currentSection) {
      // 如果还没有匹配到标题，尝试查找是否是结论摘要的内容（有些回答可能没有 ## 结论摘要 标题）
      if (line.trim() && !sections.conclusion_summary) {
        sectionContent.push(line);
        currentSection = "conclusion_summary";
      }
    }
  }

  // 保存最后一个 section
  if (currentSection && sectionContent.length > 0) {
    sections[currentSection] = sectionContent.join("\n").trim();
  }

  return sections;
}

// ========================================
// 解析列表项（已确认信息、合理推断）
// ========================================
function parseInfoItems(content: string): ParsedInfoItem[] {
  if (!content.trim()) {
    return [];
  }

  const items: ParsedInfoItem[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();

    // 匹配列表项：- 内容 或 * 内容 或 1. 内容
    const listMatch = line.match(/^[-*]\s+(.+)$/) || line.match(/^\d+\.\s+(.+)$/);

    if (listMatch) {
      const itemContent = listMatch[1].trim();

      // 检查是否包含引用标记，如 [1] 或 [2]
      const citationMatch = itemContent.match(/\[(\d+)\]$/);

      if (citationMatch) {
        items.push({
          content: itemContent.replace(/\[\d+\]$/, "").trim(),
          citation_index: parseInt(citationMatch[1]) - 1,
          citation_marker: citationMatch[0],
        });
      } else {
        items.push({
          content: itemContent,
        });
      }
    } else if (line && items.length > 0) {
      // 多行内容，追加到最后一个 item
      const lastItem = items[items.length - 1];
      lastItem.content = (lastItem.content + " " + line).trim();
    }
  }

  return items;
}

// ========================================
// 解析简单列表项（资料不足、建议追问）
// ========================================
function parseListItems(content: string): string[] {
  if (!content.trim()) {
    return [];
  }

  const items: string[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();

    // 匹配列表项：- 内容 或 * 内容 或 1. 内容
    const listMatch = line.match(/^[-*]\s+(.+)$/) || line.match(/^\d+\.\s+(.+)$/);

    if (listMatch) {
      const itemContent = listMatch[1].trim();
      // 跳过 "暂无" 等无内容项
      if (itemContent !== "暂无" && itemContent !== "无") {
        items.push(itemContent);
      }
    } else if (line && items.length > 0) {
      // 多行内容，追加到最后一个 item
      items[items.length - 1] = (items[items.length - 1] + " " + line).trim();
    }
  }

  return items;
}

// ========================================
// 信息项列表组件
// ========================================
function InfoItemList({
  title,
  items,
  citations,
  icon,
  bgClass,
  borderClass,
}: {
  title: string;
  items: ParsedInfoItem[];
  citations: CitationItem[] | null | undefined;
  icon: React.ReactNode;
  bgClass: string;
  borderClass: string;
}) {
  if (items.length === 0) {
    return (
      <div className={`p-3 ${bgClass} rounded-lg border ${borderClass}`}>
        <div className="flex items-center gap-2">
          {icon}
          <span className="text-sm font-medium text-gray-700">{title}</span>
          <span className="text-sm text-gray-400">（暂无）</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`p-3 ${bgClass} rounded-lg border ${borderClass}`}>
      <div className="flex items-center gap-2 mb-2">
        {icon}
        <span className="text-sm font-medium text-gray-700">{title}</span>
        <span className="text-xs text-gray-400">({items.length} 项)</span>
      </div>
      
      <ul className="space-y-2">
        {items.map((item, index) => (
          <li key={index} className="flex items-start gap-2">
            {/* 项目符号 */}
            <span className="flex-shrink-0 w-1.5 h-1.5 mt-2 rounded-full bg-gray-400" />
            
            {/* 内容 */}
            <div className="flex-1">
              <p className="text-sm text-gray-600">{item.content}</p>
              
              {/* 引用标记 */}
              {item.citation_marker && citations && citations[item.citation_index || 0] && (
                <span className="inline-flex items-center mt-1 text-xs text-blue-600 bg-blue-50 px-1.5 py-0.5 rounded">
                  <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                    />
                  </svg>
                  引自: {citations[item.citation_index || 0].file_name || "未知文件"}
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ========================================
// 简单列表组件（用于资料不足）
// ========================================
function SimpleList({
  title,
  items,
  icon,
  bgClass,
  borderClass,
}: {
  title: string;
  items: string[];
  icon: React.ReactNode;
  bgClass: string;
  borderClass: string;
}) {
  if (items.length === 0) {
    return (
      <div className={`p-3 ${bgClass} rounded-lg border ${borderClass}`}>
        <div className="flex items-center gap-2">
          {icon}
          <span className="text-sm font-medium text-gray-700">{title}</span>
          <span className="text-sm text-gray-400">（暂无）</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`p-3 ${bgClass} rounded-lg border ${borderClass}`}>
      <div className="flex items-center gap-2 mb-2">
        {icon}
        <span className="text-sm font-medium text-gray-700">{title}</span>
        <span className="text-xs text-gray-400">({items.length} 项)</span>
      </div>
      
      <ul className="space-y-2">
        {items.map((item, index) => (
          <li key={index} className="flex items-start gap-2">
            <span className="flex-shrink-0 w-1.5 h-1.5 mt-2 rounded-full bg-red-400" />
            <p className="text-sm text-gray-600">{item}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ========================================
// 主组件
// ========================================
export function AIResponse({ message, onSelectQuestion }: AIResponseProps) {
  const [showRawContent, setShowRawContent] = useState(false);

  // 解析 AI 回答
  const parsed = parseAIResponse(message.content);

  // 检查是否有资料不足的内容（需要重点显示）
  const hasInsufficientInfo = parsed.insufficient_info.length > 0;

  return (
    <div className="space-y-4">
      {/* 头部：标签和状态 */}
      <div className="flex items-center justify-between">
        <StatusBadges
          confidenceLevel={message.confidence_level}
          evidenceLevel={message.evidence_level}
        />
        
        {/* 显示原始内容按钮 */}
        <button
          onClick={() => setShowRawContent(!showRawContent)}
          className="text-xs text-gray-400 hover:text-gray-600 transition-colors"
        >
          {showRawContent ? "隐藏原始内容" : "显示原始内容"}
        </button>
      </div>

      {/* 原始内容（可选） */}
      {showRawContent && (
        <div className="p-3 bg-gray-50 rounded-lg border border-gray-200">
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">
            原始内容
          </p>
          <pre className="text-xs text-gray-600 whitespace-pre-wrap bg-white p-2 rounded border">
            {message.content}
          </pre>
        </div>
      )}

      {/* 结论摘要 - 始终显示 */}
      {parsed.conclusion_summary && (
        <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
          <div className="flex items-center gap-2 mb-2">
            <svg
              className="w-5 h-5 text-blue-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
              />
            </svg>
            <span className="text-sm font-semibold text-blue-800">结论摘要</span>
          </div>
          <p className="text-sm text-blue-700 leading-relaxed">
            {parsed.conclusion_summary}
          </p>
        </div>
      )}

      {/* 已确认信息 */}
      <InfoItemList
        title="已确认信息"
        items={parsed.confirmed_info}
        citations={message.citations}
        icon={
          <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        }
        bgClass="bg-green-50"
        borderClass="border-green-200"
      />

      {/* 合理推断 */}
      <InfoItemList
        title="合理推断"
        items={parsed.reasonable_inferences}
        citations={message.citations}
        icon={
          <svg className="w-5 h-5 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
            />
          </svg>
        }
        bgClass="bg-yellow-50"
        borderClass="border-yellow-200"
      />

      {/* 资料不足或不确定点 - 重点显示，带警告样式 */}
      {hasInsufficientInfo && (
        <SimpleList
          title="资料不足或不确定点"
          items={parsed.insufficient_info}
          icon={
            <svg className="w-5 h-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
          }
          bgClass="bg-red-50"
          borderClass="border-red-300"
        />
      )}

      {/* 引用来源 */}
      {message.citations && message.citations.length > 0 && (
        <CitationList citations={message.citations} />
      )}

      {/* 建议追问 */}
      {parsed.suggested_questions.length > 0 && (
        <FollowUpQuestions
          questions={parsed.suggested_questions}
          onSelectQuestion={onSelectQuestion}
        />
      )}

      {/* 用户反馈表单 */}
      <FeedbackForm messageId={message.id} hasFeedback={message.has_feedback} />
    </div>
  );
}
