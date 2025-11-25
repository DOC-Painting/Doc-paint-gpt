              import { useState, useMemo } from 'react';
              import SequentialThinking from './SequentialThinking';

export default function BrowserEventsSidebar({
  events,
  researchProgress = [],
  evidenceTimeline = [],
  citationSnapshot = {},
  strategyPrompt,
  researchWarnings = [],
  sequentialThinkingSteps = []
}) {
  const [isExpanded, setIsExpanded] = useState(true);
  const [activeTab, setActiveTab] = useState('actions');

  const formattedCitation = useMemo(() => {
    const total = citationSnapshot.totalEvidence ?? 0;
    const cited = citationSnapshot.highQualityEvidence ?? 0;
    const count = citationSnapshot.citationCount ?? 0;
    const coverage = citationSnapshot.coverageRatio ?? 0;

    return {
      total,
      cited,
      count,
      coveragePercent: Math.round((coverage || 0) * 100)
    };
  }, [citationSnapshot]);

  // Utility helpers
  const getEventIcon = (event) => {
    const action = event.action?.toLowerCase() || '';
    const tool = event.tool?.toLowerCase() || '';

    if (event.type === 'sequential_thinking') return '💭';
    if (event.type === 'thought_rejected') return '⏭️';
    if (event.type === 'evidence_collected') {
      const evidenceType = (event.evidence_type || '').toLowerCase();
      if (evidenceType === 'performance_report') return '🚀';
      if (evidenceType === 'security_report') return '🛡️';
      return '📚';
    }
    if (event.type === 'research_progress') return '📊';
    
    if (action.includes('scroll') || tool.includes('scroll')) return '🔄';
    if (action.includes('click') || tool.includes('click')) return '👆';
    if (action.includes('navigate') || action.includes('goto')) return '🌐';
    if (action.includes('search') || tool.includes('search')) return '🔍';
    if (action.includes('extract') || tool.includes('extract')) return '📄';
    if (action.includes('serp') || tool.includes('serp')) return '📊';
    if (action.includes('dom') || tool.includes('dom')) return '📋';
    if (action.includes('youtube') || tool.includes('youtube')) return '🎥';
    if (action.includes('browser')) return '🌐';
    if (tool.includes('terminal')) return '💻';
    if (tool.includes('file')) return '📁';

    return '⚙️';
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  const getEventDescription = (event) => {
    if (event.type === 'sequential_thinking') {
      return `Thought ${event.thought_number || ''}: ${event.content?.substring(0, 50) || 'Thinking...'}`;
    }
    if (event.type === 'tool_execution') {
      return `${event.tool || 'tool'}${event.command ? ` → ${event.command}` : ''}`;
    }
    if (event.type === 'browser_action') {
      return `${event.action || 'action'}${event.url ? ` → ${event.url}` : ''}`;
    }
    if (event.type === 'tool_result') {
      return `Result: ${event.message || 'Completed'}`;
    }
    if (event.type === 'evidence_collected') {
      const evidenceType = (event.evidence_type || '').toLowerCase();
      if (evidenceType === 'performance_report') {
        const summary = event.summary || 'Performance audit captured';
        return `Performance report (${event.domain || 'unknown'}) · ${summary}`;
      }
      if (evidenceType === 'security_report') {
        const summary = event.summary || 'Security audit captured';
        return `Security report (${event.domain || 'unknown'}) · ${summary}`;
      }
      return `${event.evidence_type || 'Evidence'} collected (${event.domain || 'unknown'})`;
    }
    if (event.type === 'thought_rejected') {
      const reasonMap = {
        'duplicate': 'Skipped (duplicate)',
        'semantic_duplicate': 'Skipped (similar)',
        'not_actionable': 'Skipped (not actionable)'
      };
      return reasonMap[event.reason] || 'Skipped thought';
    }
    if (event.type === 'research_progress') {
      return `Research: ${event.message || event.description || 'Progress update'}`;
    }
    return event.type || 'Event';
  };

  const getStatusColor = (event) => {
    if (event.type === 'error') return 'text-red-400';
    if (event.type === 'sequential_thinking') return 'text-purple-300';
    if (event.type === 'tool_result' && event.status === 'success') return 'text-emerald-400';
    if (event.type === 'tool_result') return 'text-amber-400';
    if (event.type === 'evidence_collected') return 'text-cyan-300';
    if (event.type === 'research_progress') return 'text-blue-300';
    if (event.type === 'thought_rejected') {
      const colorMap = {
        'duplicate': 'text-amber-400',
        'semantic_duplicate': 'text-amber-300',
        'not_actionable': 'text-slate-400'
      };
      return colorMap[event.reason] || 'text-slate-400';
    }
    return 'text-slate-400';
  };

  const renderActionsTab = () => (
    <div className="flex-1 overflow-y-auto">
      {/* Sequential Thinking Component */}
      {sequentialThinkingSteps && sequentialThinkingSteps.length > 0 && (
        <div className="mb-2">
          <SequentialThinking thinkingSteps={sequentialThinkingSteps} />
        </div>
      )}

      {events.length === 0 ? (
        <div className="p-4 text-center">
          <div className="text-slate-500 text-sm">No browser events yet</div>
          <div className="text-slate-600 text-xs mt-1">Tools and actions will appear here</div>
        </div>
      ) : (
        <div className="p-2 space-y-1">
          {events.map((event, index) => (
            <div
              key={index}
              className={`p-2 rounded-lg border text-xs transition-all ${
                event.type === 'error'
                  ? 'bg-red-500/10 border-red-500/20'
                  : event.type === 'tool_result' && event.status === 'success'
                  ? 'bg-emerald-500/10 border-emerald-500/20'
                  : event.type === 'thought_rejected'
                  ? 'bg-amber-500/10 border-amber-500/20'
                  : 'bg-slate-700/30 border-slate-600/30 hover:bg-slate-700/50'
              }`}
            >
              <div className="flex items-start gap-2">
                <div className="flex-shrink-0 mt-0.5">
                  <span className="text-sm">{getEventIcon(event)}</span>
                </div>
                <div className="flex-1 min-w-0">
                  <div className={`font-medium ${getStatusColor(event)}`}>
                    {getEventDescription(event)}
                  </div>
                  {event.url && (
                    <div className="text-slate-400 truncate mt-0.5" title={event.url}>
                      {event.url}
                    </div>
                  )}
                  {event.type === 'thought_rejected' && event.thought_preview && (
                    <div className="text-slate-500 mt-0.5 text-xs italic">
                      "{event.thought_preview}"
                    </div>
                  )}
                  {event.type === 'thought_rejected' && event.rejection_details && (
                    <div className="text-amber-400 mt-0.5 text-xs">
                      {event.rejection_details}
                    </div>
                  )}
                  {event.type === 'thought_rejected' && event.similarity_score && (
                    <div className="text-slate-400 mt-0.5 text-xs">
                      Similarity: {event.similarity_score.toFixed(3)}
                    </div>
                  )}
                  {event.type === 'sequential_thinking' && event.content && (
                    <div className="text-purple-200 mt-1 text-xs leading-relaxed">
                      {event.content}
                    </div>
                  )}
                  {event.type === 'tool_result' && event.rango_hints && (
                    <div className="text-cyan-200 mt-1 text-xs">
                      Rango hints: {event.rango_hints}
                    </div>
                  )}
                  {event.type === 'tool_result' && event.screenshot_path && (
                    <div className="text-blue-300 mt-1 text-xs">
                      📸 Screenshot available
                    </div>
                  )}
                  {event.type === 'evidence_collected' && event.quality_score && (
                    <div className="text-cyan-300 mt-1 text-xs">
                      Quality: {(event.quality_score * 100).toFixed(0)}%
                    </div>
                  )}
                  {event.type === 'evidence_collected' && (event.evidence_type || '').toLowerCase() === 'performance_report' && event.metrics_overview && (
                    <div className="text-emerald-300 mt-1 text-xs space-y-0.5">
                      {event.metrics_overview.load_event_ms != null && (
                        <div>Load event: {Math.round(event.metrics_overview.load_event_ms)}ms</div>
                      )}
                      {event.metrics_overview.dom_content_loaded_ms != null && (
                        <div>DOM ready: {Math.round(event.metrics_overview.dom_content_loaded_ms)}ms</div>
                      )}
                      {event.metrics_overview.largest_paint_ms != null && (
                        <div>LCP: {Math.round(event.metrics_overview.largest_paint_ms)}ms</div>
                      )}
                      {event.metrics_overview.transfer_bytes != null && (
                        <div>Transfer: {Intl.NumberFormat().format(event.metrics_overview.transfer_bytes)} bytes</div>
                      )}
                      {event.metrics_overview.resource_count != null && (
                        <div>Resources: {event.metrics_overview.resource_count}</div>
                      )}
                    </div>
                  )}
                  {event.type === 'evidence_collected' && (event.evidence_type || '').toLowerCase() === 'security_report' && event.security_summary && (
                    <div className="text-amber-300 mt-1 text-xs space-y-0.5">
                      {event.security_summary.security_state && (
                        <div>State: {event.security_summary.security_state}</div>
                      )}
                      {typeof event.security_summary.is_secure === 'boolean' && (
                        <div>{event.security_summary.is_secure ? 'Site secure' : 'Site insecure'}</div>
                      )}
                      {event.security_summary.severity_counts && Object.keys(event.security_summary.severity_counts).length > 0 && (
                        <div>
                          Issues: {Object.entries(event.security_summary.severity_counts)
                            .map(([level, count]) => `${level}: ${count}`)
                            .join(', ')}
                        </div>
                      )}
                      {Array.isArray(event.security_summary.top_issues) && event.security_summary.top_issues.length > 0 && (
                        <ul className="list-disc list-inside space-y-0.5">
                          {event.security_summary.top_issues.slice(0, 3).map((issue, idx) => (
                            <li key={idx}>{issue}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  )}
                  {event.type === 'research_progress' && event.synthesis_status && (
                    <div className="text-blue-200 mt-1 text-xs">
                      Synthesis: {event.synthesis_status}
                    </div>
                  )}
                  {event.content && event.content.length < 100 && !event.type === 'sequential_thinking' && (
                    <div className="text-slate-500 mt-0.5 truncate">
                      {event.content}
                    </div>
                  )}
                  <div className="flex items-center justify-between mt-1">
                    <span className="text-slate-500">
                      {formatTime(event.timestamp)}
                    </span>
                    {event.duration_ms && (
                      <span className="text-slate-500">{event.duration_ms}ms</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  const renderProgressTab = () => (
    <div className="flex-1 overflow-y-auto p-3 space-y-3">
      {strategyPrompt && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-200">
          <div className="font-semibold text-emerald-300 text-sm mb-1">Synthesis Strategy</div>
          <p className="leading-relaxed text-emerald-100/90 whitespace-pre-wrap">{strategyPrompt}</p>
        </div>
      )}

      {researchWarnings.length > 0 && (
        <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-100">
          <div className="font-semibold text-amber-300 text-sm mb-1">Research Warnings</div>
          <ul className="space-y-1 list-disc list-inside">
            {researchWarnings.slice(-5).map((warning, idx) => (
              <li key={idx}>{warning.message}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="space-y-2">
        <div className="text-xs text-slate-400 uppercase tracking-wide">Recent Phase Updates</div>
        {researchProgress.length === 0 ? (
          <div className="text-xs text-slate-500">No research updates yet.</div>
        ) : (
          researchProgress.slice(-8).reverse().map((progress, index) => (
            <div
              key={index}
              className="p-2.5 rounded-lg bg-slate-700/30 border border-slate-600/30 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-slate-200 font-medium">{progress.phase || 'Progress'}</span>
                <span className="text-slate-500">{formatTime(progress.timestamp)}</span>
              </div>
              <div className="text-slate-300 mt-1 leading-snug">{progress.description}</div>
              {progress.missing_requirements?.length > 0 && (
                <div className="text-amber-300 mt-1">
                  Missing: {progress.missing_requirements.join(', ')}
                </div>
              )}
              {progress.recommendations?.length > 0 && (
                <div className="text-cyan-200 mt-1">
                  Next: {progress.recommendations.join(', ')}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <div className="space-y-2">
        <div className="text-xs text-slate-400 uppercase tracking-wide">Evidence Timeline</div>
        {evidenceTimeline.length === 0 ? (
          <div className="text-xs text-slate-500">No evidence collected yet.</div>
        ) : (
          evidenceTimeline.slice(-6).reverse().map((item, index) => (
            <div
              key={index}
              className="p-2.5 rounded-lg bg-slate-700/20 border border-slate-600/20 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-medium text-slate-200">
                  {item.evidence_type === 'performance_report'
                    ? 'Performance Report'
                    : item.evidence_type === 'security_report'
                      ? 'Security Report'
                      : item.evidence_type || 'Evidence'}
                </span>
                <span className="text-slate-500">{formatTime(item.timestamp)}</span>
              </div>
              <div className="text-slate-300 mt-1">
                {item.domain || 'Unknown domain'}
              </div>
              {item.evidence_type === 'performance_report' && item.metrics_overview && (
                <div className="text-emerald-300 mt-1 text-xs space-y-0.5">
                  {item.metrics_overview.load_event_ms != null && (
                    <div>Load event: {Math.round(item.metrics_overview.load_event_ms)}ms</div>
                  )}
                  {item.metrics_overview.dom_content_loaded_ms != null && (
                    <div>DOM ready: {Math.round(item.metrics_overview.dom_content_loaded_ms)}ms</div>
                  )}
                  {item.metrics_overview.largest_paint_ms != null && (
                    <div>LCP: {Math.round(item.metrics_overview.largest_paint_ms)}ms</div>
                  )}
                  {item.metrics_overview.transfer_bytes != null && (
                    <div>Transfer: {Intl.NumberFormat().format(item.metrics_overview.transfer_bytes)} bytes</div>
                  )}
                  {item.metrics_overview.resource_count != null && (
                    <div>Resources: {item.metrics_overview.resource_count}</div>
                  )}
                </div>
              )}
              {item.evidence_type === 'security_report' && item.security_summary && (
                <div className="text-amber-300 mt-1 text-xs space-y-0.5">
                  {item.security_summary.security_state && (
                    <div>State: {item.security_summary.security_state}</div>
                  )}
                  {typeof item.security_summary.is_secure === 'boolean' && (
                    <div>{item.security_summary.is_secure ? 'Site secure' : 'Site insecure'}</div>
                  )}
                  {item.security_summary.severity_counts && Object.keys(item.security_summary.severity_counts).length > 0 && (
                    <div>
                      Issues: {Object.entries(item.security_summary.severity_counts)
                        .map(([level, count]) => `${level}: ${count}`)
                        .join(', ')}
                    </div>
                  )}
                  {Array.isArray(item.security_summary.top_issues) && item.security_summary.top_issues.length > 0 && (
                    <ul className="list-disc list-inside space-y-0.5">
                      {item.security_summary.top_issues.slice(0, 3).map((issue, idx) => (
                        <li key={idx}>{issue}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
              {typeof item.quality_score === 'number' && (
                <div className="text-slate-400 mt-1">
                  Quality: {(item.quality_score * 100).toFixed(0)}%
                </div>
              )}
              {item.citation_key && (
                <div className="text-cyan-300 mt-1">Citation: {item.citation_key}</div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );

  const renderCitationsTab = () => (
    <div className="flex-1 overflow-y-auto p-3 space-y-3 text-xs text-slate-200">
      <div className="rounded-xl bg-slate-700/30 border border-slate-600/40 p-3">
        <div className="text-sm font-semibold text-white">Citation Coverage</div>
        <div className="mt-2 space-y-1.5">
          <div className="flex justify-between">
            <span className="text-slate-400">Total evidence</span>
            <span className="font-medium text-slate-200">{formattedCitation.total}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">High-quality / cited</span>
            <span className="font-medium text-slate-200">{formattedCitation.cited}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Citation count</span>
            <span className="font-medium text-slate-200">{formattedCitation.count}</span>
          </div>
        </div>
        <div className="mt-3">
          <div className="flex justify-between text-slate-400">
            <span>Coverage</span>
            <span>{formattedCitation.coveragePercent}%</span>
          </div>
          <div className="w-full h-2 rounded-full bg-slate-800 mt-1 overflow-hidden">
            <div
              className="h-full bg-emerald-400 transition-all duration-300"
              style={{ width: `${Math.min(Math.max(formattedCitation.coveragePercent, 0), 100)}%` }}
            />
          </div>
        </div>
      </div>

      <div className="rounded-xl bg-slate-700/20 border border-slate-600/30 p-3 space-y-2">
        <div className="text-sm font-semibold text-white">Reminders</div>
        <ul className="space-y-1 list-disc list-inside text-slate-300">
          <li>Ensure each key insight references a citation.</li>
          <li>Blend DOM evidence with transcripts for balanced synthesis.</li>
          <li>Hit ≥2 distinct domains before final answer.</li>
        </ul>
      </div>
    </div>
  );

  return (
    <div className={`h-full flex flex-col border-l border-slate-700/50 ${isExpanded ? 'w-96' : 'w-12'}`}>
      <div className="flex items-center justify-between p-3 border-b border-slate-700/50 bg-slate-800/50">
        {isExpanded && (
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-cyan-500/20 flex items-center justify-center">
              <span className="text-cyan-400 text-xs">🌐</span>
            </div>
            <div>
              <h3 className="text-sm font-semibold text-white">Research Console</h3>
              <p className="text-xs text-slate-400">Live tools, evidence & guardrails</p>
            </div>
          </div>
        )}
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="p-1.5 rounded-lg hover:bg-slate-700/50 transition text-slate-400 hover:text-white"
          title={isExpanded ? 'Collapse sidebar' : 'Expand sidebar'}
        >
          {isExpanded ? '◀' : '▶'}
        </button>
      </div>

      {isExpanded && (
        <div className="px-3 pt-2 pb-1 flex items-center gap-1 text-xs">
          {[
            { id: 'actions', label: 'Actions', icon: '⚙️' },
            { id: 'progress', label: 'Progress', icon: '📈' },
            { id: 'citations', label: 'Citations', icon: '📚' }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition font-medium ${
                activeTab === tab.id
                  ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-500/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700/40'
              }`}
            >
              <span>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>
      )}

      {isExpanded ? (
        <>
          {activeTab === 'actions' && renderActionsTab()}
          {activeTab === 'progress' && renderProgressTab()}
          {activeTab === 'citations' && renderCitationsTab()}
        </>
      ) : (
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {events.slice(-8).map((event, index) => (
            <div
              key={index}
              className="p-1.5 rounded-lg bg-slate-700/30 border border-slate-600/30 hover:bg-slate-700/50 transition"
              title={getEventDescription(event)}
            >
              <span className="text-sm">{getEventIcon(event)}</span>
            </div>
          ))}
        </div>
      )}

      {isExpanded && (
        <div className="p-2 border-t border-slate-700/50 bg-slate-800/30 text-xs text-slate-500 text-center">
          {events.length} actions · {formattedCitation.count} citations · {formattedCitation.total} evidence items
        </div>
      )}
    </div>
  );
}