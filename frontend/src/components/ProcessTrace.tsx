"use client";

import { TraceStep, RetrievedDoc } from "@/api/client";

interface ProcessTraceProps {
  originalQuery?: string;
  traceSteps: TraceStep[];
  retrievedDocs: RetrievedDoc[];
  contextReconstruction?: string;
}

export default function ProcessTrace({
  originalQuery,
  traceSteps,
  retrievedDocs,
  contextReconstruction,
}: ProcessTraceProps) {
  const getStepIcon = (stepName: string) => {
    switch (stepName) {
      case "router":
        return "🔍";
      case "retrieval":
        return "📚";
      case "clarification":
        return "❓";
      case "summarization":
        return "✨";
      default:
        return "⚡";
    }
  };

  const getStepColor = (stepName: string) => {
    switch (stepName) {
      case "router":
        return "from-blue-500 to-blue-600";
      case "retrieval":
        return "from-green-500 to-green-600";
      case "clarification":
        return "from-yellow-500 to-yellow-600";
      case "summarization":
        return "from-purple-500 to-purple-600";
      default:
        return "from-gray-500 to-gray-600";
    }
  };

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 h-full flex flex-col">
      <div className="px-6 py-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600 flex items-center justify-center">
            <svg
              className="w-4 h-4 text-white"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
              />
            </svg>
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-800">流程跟踪</h2>
            <p className="text-xs text-slate-500">查看 Agent 处理过程</p>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* 原始问题 */}
        {originalQuery && (
          <section>
          <h3 className="text-sm font-medium text-slate-700 mb-3 flex items-center gap-2">
            <span className="w-5 h-5 rounded bg-blue-100 text-blue-600 flex items-center justify-center text-xs">
              Q
            </span>
            用户问题
          </h3>
          <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
            <p className="text-sm text-slate-700">{originalQuery}</p>
          </div>
        </section>
        )}

        {/* 流程步骤 */}
        {traceSteps.length > 0 && (
          <section>
            <h3 className="text-sm font-medium text-slate-700 mb-3 flex items-center gap-2">
              <span className="w-5 h-5 rounded bg-green-100 text-green-600 flex items-center justify-center text-xs">
                🔄
              </span>
              处理步骤
            </h3>
            <div className="relative">
              <div className="absolute left-3 top-0 bottom-0 w-0.5 bg-gradient-to-b from-blue-500 via-green-500 to-purple-500"></div>
              <div className="space-y-4">
                {traceSteps.map((step, index) => (
                  <div key={index} className="relative pl-8">
                    <div
                      className={`absolute left-0 top-1 w-6 h-6 rounded-full bg-gradient-to-br ${getStepColor(
                        step.step_name
                      )} flex items-center justify-center text-white text-xs font-bold shadow-md`}
                    >
                      {getStepIcon(step.step_name)}
                    </div>
                    <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-sm">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-slate-800">
                          {step.step_name}
                        </span>
                        <span className="text-xs text-slate-500">
                          {step.duration_ms.toFixed(0)}ms
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 mb-2">{step.description}</p>
                      {step.input_data && (
                        <details className="mt-2">
                          <summary className="text-xs text-blue-600 cursor-pointer hover:text-blue-700">
                            查看输入数据
                          </summary>
                          <pre className="mt-2 p-2 bg-slate-50 rounded text-xs text-slate-600 overflow-x-auto max-h-40">
                            {JSON.stringify(step.input_data, null, 2)}
                          </pre>
                        </details>
                      )}
                      {step.output_data && (
                        <details className="mt-2">
                          <summary className="text-xs text-green-600 cursor-pointer hover:text-green-700">
                            查看输出数据
                          </summary>
                          <pre className="mt-2 p-2 bg-slate-50 rounded text-xs text-slate-600 overflow-x-auto max-h-40">
                            {JSON.stringify(step.output_data, null, 2)}
                          </pre>
                        </details>
                      )}
                      {step.prompt && (
                        <details className="mt-2">
                          <summary className="text-xs text-purple-600 cursor-pointer hover:text-purple-700">
                            查看完整 Prompt
                          </summary>
                          <pre className="mt-2 p-3 bg-gradient-to-br from-purple-50 to-indigo-50 rounded-lg text-xs text-slate-700 overflow-x-auto max-h-60 border border-purple-100">
                            {step.prompt}
                          </pre>
                        </details>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        {/* 检索文档 */}
        {retrievedDocs.length > 0 && (
          <section>
            <h3 className="text-sm font-medium text-slate-700 mb-3 flex items-center gap-2">
              <span className="w-5 h-5 rounded bg-amber-100 text-amber-600 flex items-center justify-center text-xs">
                📄
              </span>
              检索到的文档
            </h3>
            <div className="space-y-2">
              {retrievedDocs.map((doc, index) => (
                <div
                  key={index} className="bg-slate-50 rounded-xl p-4 border border-slate-200">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-slate-800">
                      {doc.source || `文档 ${index + 1}`}
                    </span>
                    {doc.score && (
                      <span className="text-xs text-slate-500">
                        相似度: {(doc.score * 100).toFixed(1)}%
                      </span>
                    )}
                  </div>
                  {doc.content && (
                    <p className="text-xs text-slate-600 line-clamp-3">
                      {doc.content}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 上下文重组 */}
        {contextReconstruction && (
          <section>
            <h3 className="text-sm font-medium text-slate-700 mb-3 flex items-center gap-2">
              <span className="w-5 h-5 rounded bg-purple-100 text-purple-600 flex items-center justify-center text-xs">
                🔗
              </span>
              上下文重组
            </h3>
            <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
              <pre className="text-xs text-slate-600 whitespace-pre-wrap overflow-x-auto">
                {contextReconstruction}
              </pre>
            </div>
          </section>
        )}

        {traceSteps.length === 0 &&
          retrievedDocs.length === 0 &&
          !originalQuery &&
          !contextReconstruction && (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center mb-4">
                <svg
                  className="w-8 h-8 text-slate-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.5}
                    d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                  />
                </svg>
              </div>
              <p className="text-sm text-slate-500">
                发送问题后，这里会显示处理流程
              </p>
            </div>
          )}
      </div>
    </div>
  );
}
