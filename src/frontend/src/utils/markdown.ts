// ========================================
// 轻量级 Markdown 渲染工具
// ========================================
// 安全的 Markdown 转 HTML 转换器
// 支持基本格式：粗体、斜体、代码、链接、列表、标题、换行
// 包含 XSS 防护
// ========================================

/**
 * HTML 转义，防止 XSS 攻击
 */
export function escapeHtml(text: string): string {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

/**
 * 将 Markdown 文本转换为安全的 HTML
 * 支持的语法：
 * - **粗体**
 * - *斜体*
 * - `行内代码`
 * - [链接文本](url)
 * - - 无序列表
 * - 1. 有序列表
 * - # 标题 (h1-h6)
 * - --- 分隔线
 * - 换行
 */
export function renderMarkdown(markdown: string): string {
  if (!markdown) return "";

  let html = escapeHtml(markdown);

  // 标题：# 文本
  html = html.replace(/^###### (.*$)/gim, "<h6>$1</h6>");
  html = html.replace(/^##### (.*$)/gim, "<h5>$1</h5>");
  html = html.replace(/^#### (.*$)/gim, "<h4>$1</h4>");
  html = html.replace(/^### (.*$)/gim, "<h3>$1</h3>");
  html = html.replace(/^## (.*$)/gim, "<h2>$1</h2>");
  html = html.replace(/^# (.*$)/gim, "<h1>$1</h1>");

  // 分隔线：---
  html = html.replace(/^---$/gim, "<hr />");

  // 粗体：**文本**
  html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

  // 斜体：*文本*
  html = html.replace(/\*(.*?)\*/g, "<em>$1</em>");

  // 行内代码：`代码`
  html = html.replace(/`(.*?)`/g, "<code>$1</code>");

  // 链接：[文本](url) - 只允许 http/https/mailto
  html = html.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+|mailto:[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
  );

  // 无序列表：- 项目
  html = html.replace(/^- (.*$)/gim, "<li>$1</li>");

  // 有序列表：1. 项目
  html = html.replace(/^\d+\. (.*$)/gim, "<li>$1</li>");

  // 换行：两个换行变成段落
  html = html.replace(/\n\n/g, "</p><p>");

  // 单个换行变成 <br />
  html = html.replace(/\n/g, "<br />");

  // 包裹在段落中
  html = `<p>${html}</p>`;

  // 清理空段落
  html = html.replace(/<p><\/p>/g, "");

  return html;
}

/**
 * 将 ProjectOverviewOutput 导出为 Markdown 格式
 */
import type { ProjectOverviewOutput, CitationItem } from "@/types";
import { EVIDENCE_LABELS } from "@/types";

export function exportToMarkdown(
  output: ProjectOverviewOutput,
  citations?: CitationItem[] | null
): string {
  const lines: string[] = [];

  // 标题
  lines.push("# 项目全景地图");
  lines.push("");

  // 可信度
  const confidenceLabels: Record<string, string> = {
    high: "高可信",
    medium: "中可信",
    low: "低可信",
  };
  lines.push(`**可信度**：${confidenceLabels[output.confidence_level] || "未知"}`);
  lines.push("");

  // 健康度警告
  if (output.health_warning) {
    lines.push(`> ⚠️ ${output.health_warning}`);
    lines.push("");
  }

  // 一句话摘要
  lines.push("## 一句话摘要");
  lines.push("");
  lines.push(output.one_sentence_summary);
  lines.push("");

  // 项目目标
  if (output.project_goals.length > 0) {
    lines.push("## 项目目标");
    lines.push("");
    output.project_goals.forEach((goal, index) => {
      const evidenceLabel = EVIDENCE_LABELS[goal.evidence_level as keyof typeof EVIDENCE_LABELS]?.label || "未知";
      const citation = goal.citation_index !== undefined ? ` [引用${goal.citation_index + 1}]` : "";
      lines.push(`${index + 1}. ${goal.content}（${evidenceLabel}）${citation}`);
    });
    lines.push("");
  }

  // 目标用户
  if (output.target_users.length > 0) {
    lines.push("## 目标用户");
    lines.push("");
    output.target_users.forEach((user) => {
      const evidenceLabel = EVIDENCE_LABELS[user.evidence_level as keyof typeof EVIDENCE_LABELS]?.label || "未知";
      const citation = user.citation_index !== undefined ? ` [引用${user.citation_index + 1}]` : "";
      lines.push(`- ${user.content}（${evidenceLabel}）${citation}`);
    });
    lines.push("");
  }

  // 核心模块
  if (output.core_modules.length > 0) {
    lines.push("## 核心模块");
    lines.push("");
    output.core_modules.forEach((module) => {
      const evidenceLabel = EVIDENCE_LABELS[module.evidence_level as keyof typeof EVIDENCE_LABELS]?.label || "未知";
      const citation = module.citation_index !== undefined ? ` [引用${module.citation_index + 1}]` : "";
      lines.push(`### ${module.name}（${evidenceLabel}）${citation}`);
      lines.push("");
      lines.push(module.responsibility);
      lines.push("");
    });
  }

  // 主流程
  if (output.main_workflow) {
    lines.push("## 主流程");
    lines.push("");
    lines.push(output.main_workflow);
    lines.push("");
  }

  // 关键文件
  if (output.key_files.length > 0) {
    lines.push("## 关键文件");
    lines.push("");
    output.key_files.forEach((file) => {
      const evidenceLabel = EVIDENCE_LABELS[file.evidence_level as keyof typeof EVIDENCE_LABELS]?.label || "未知";
      const citation = file.citation_index !== undefined ? ` [引用${file.citation_index + 1}]` : "";
      lines.push(`- \`${file.file_path}\`：${file.description}（${evidenceLabel}）${citation}`);
    });
    lines.push("");
  }

  // 不确定信息
  if (output.uncertain_information.length > 0) {
    lines.push("## 不确定信息");
    lines.push("");
    lines.push("> ⚠️ 以下信息当前资料无法确认，需要进一步验证或补充资料：");
    lines.push("");
    output.uncertain_information.forEach((info) => {
      lines.push(`- ${info}`);
    });
    lines.push("");
  }

  // 推荐追问
  if (output.recommended_questions.length > 0) {
    lines.push("## 推荐追问");
    lines.push("");
    output.recommended_questions.forEach((q, index) => {
      lines.push(`${index + 1}. **${q.question}**`);
      if (q.reason) {
        lines.push(`   - ${q.reason}`);
      }
    });
    lines.push("");
  }

  // 引用来源
  if (citations && citations.length > 0) {
    lines.push("## 引用来源");
    lines.push("");
    citations.forEach((citation, index) => {
      const location =
        citation.start_line !== undefined && citation.end_line !== undefined
          ? ` (行 ${citation.start_line}-${citation.end_line})`
          : "";
      const similarity =
        citation.similarity_score !== undefined
          ? ` - 相似度：${(citation.similarity_score * 100).toFixed(0)}%`
          : "";
      lines.push(
        `[${index + 1}] **${citation.file_name || citation.file_path || "未知文件"}**${location}${similarity}`
      );
      if (citation.content) {
        lines.push("");
        lines.push("```");
        lines.push(citation.content);
        lines.push("```");
      }
      lines.push("");
    });
  }

  // 页脚
  lines.push("---");
  lines.push("");
  lines.push("*本文档由 InsightCopilot AI 自动生成，仅供参考*");

  return lines.join("\n");
}

/**
 * 下载文本文件
 */
export function downloadTextFile(content: string, filename: string): void {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

/**
 * 复制文本到剪贴板
 */
export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (err) {
    // 降级方案
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.left = "-9999px";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      document.body.removeChild(textarea);
      return true;
    } catch (copyErr) {
      document.body.removeChild(textarea);
      console.error("复制失败:", copyErr);
      return false;
    }
  }
}
