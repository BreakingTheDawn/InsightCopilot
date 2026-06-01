// ========================================
// Project Insight Copilot v0.2
// 指标卡片组件
// ========================================
// 展示单个效果评估指标的卡片
// 包含指标名称、数值、数据点数量和说明
// ========================================

import { MetricItem } from "@/types";

// ========================================
// 指标配置类型
// ========================================

interface MetricConfig {
  /** 指标名称 */
  name: string;
  /** 指标图标（SVG path） */
  icon: string;
  /** 数值格式化函数 */
  formatValue: (value: number | null) => string;
  /** 指标颜色配置 */
  color: {
    /** 图标颜色 */
    icon: string;
    /** 图标背景色 */
    iconBg: string;
    /** 数值颜色 */
    value: string;
  };
}

// ========================================
// 指标卡片组件 Props
// ========================================

interface MetricsCardProps {
  /** 指标配置 */
  config: MetricConfig;
  /** 指标数据 */
  data: MetricItem;
}

// ========================================
// 指标卡片组件
// ========================================

export function MetricsCard({ config, data }: MetricsCardProps) {
  const hasData = data.value !== null && data.data_points > 0;

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6 hover:shadow-md transition-shadow">
      {/* 头部：图标和名称 */}
      <div className="flex items-center mb-4">
        {/* 图标 */}
        <div
          className={`w-10 h-10 rounded-lg flex items-center justify-center ${config.color.iconBg}`}
        >
          <svg
            className={`w-5 h-5 ${config.color.icon}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d={config.icon}
            />
          </svg>
        </div>
        {/* 指标名称 */}
        <h3 className="ml-3 text-sm font-medium text-gray-900">
          {config.name}
        </h3>
      </div>

      {/* 数值展示 */}
      <div className="mb-2">
        {hasData ? (
          <span className={`text-3xl font-bold ${config.color.value}`}>
            {config.formatValue(data.value)}
          </span>
        ) : (
          <span className="text-3xl font-bold text-gray-300">--</span>
        )}
      </div>

      {/* 数据点数量 */}
      <div className="text-xs text-gray-500 mb-3">
        {hasData ? (
          <span>基于 {data.data_points} 条数据</span>
        ) : (
          <span>暂无数据</span>
        )}
      </div>

      {/* 指标说明 */}
      <div className="pt-3 border-t border-gray-100">
        <p className="text-xs text-gray-400 leading-relaxed">
          {data.description}
        </p>
      </div>
    </div>
  );
}

// ========================================
// 指标配置常量
// ========================================

/** 回答准确率配置 */
export const ANSWER_ACCURACY_CONFIG: MetricConfig = {
  name: "回答准确率",
  icon: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
  formatValue: (value) => value !== null ? `${(value * 100).toFixed(1)}%` : "--",
  color: {
    icon: "text-green-600",
    iconBg: "bg-green-100",
    value: "text-green-600",
  },
};

/** 引用命中率配置 */
export const CITATION_HIT_RATE_CONFIG: MetricConfig = {
  name: "引用命中率",
  icon: "M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01",
  formatValue: (value) => value !== null ? `${(value * 100).toFixed(1)}%` : "--",
  color: {
    icon: "text-blue-600",
    iconBg: "bg-blue-100",
    value: "text-blue-600",
  },
};

/** 幻觉标记率配置 */
export const HALLUCINATION_RATE_CONFIG: MetricConfig = {
  name: "幻觉标记率",
  icon: "M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z",
  formatValue: (value) => value !== null ? `${(value * 100).toFixed(1)}%` : "--",
  color: {
    icon: "text-red-600",
    iconBg: "bg-red-100",
    value: "text-red-600",
  },
};

/** 用户采纳率配置 */
export const USER_ADOPTION_RATE_CONFIG: MetricConfig = {
  name: "用户采纳率",
  icon: "M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5",
  formatValue: (value) => value !== null ? `${(value * 100).toFixed(1)}%` : "--",
  color: {
    icon: "text-purple-600",
    iconBg: "bg-purple-100",
    value: "text-purple-600",
  },
};

/** 平均响应时延配置 */
export const AVG_RESPONSE_LATENCY_CONFIG: MetricConfig = {
  name: "平均响应时延",
  icon: "M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z",
  formatValue: (value) => {
    if (value === null) return "--";
    if (value >= 1000) {
      return `${(value / 1000).toFixed(2)} 秒`;
    }
    return `${value.toFixed(0)} 毫秒`;
  },
  color: {
    icon: "text-yellow-600",
    iconBg: "bg-yellow-100",
    value: "text-yellow-600",
  },
};

/** 平均 Agent 耗时配置 */
export const AVG_AGENT_LATENCY_CONFIG: MetricConfig = {
  name: "平均 Agent 耗时",
  icon: "M13 10V3L4 14h7v7l9-11h-7z",
  formatValue: (value) => {
    if (value === null) return "--";
    if (value >= 60000) {
      return `${(value / 60000).toFixed(2)} 分钟`;
    }
    if (value >= 1000) {
      return `${(value / 1000).toFixed(1)} 秒`;
    }
    return `${value.toFixed(0)} 毫秒`;
  },
  color: {
    icon: "text-orange-600",
    iconBg: "bg-orange-100",
    value: "text-orange-600",
  },
};

/** 平均资料健康度配置 */
export const AVG_MATERIAL_HEALTH_CONFIG: MetricConfig = {
  name: "平均资料健康度",
  icon: "M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z",
  formatValue: (value) => value !== null ? `${value.toFixed(1)} 分` : "--",
  color: {
    icon: "text-teal-600",
    iconBg: "bg-teal-100",
    value: "text-teal-600",
  },
};
