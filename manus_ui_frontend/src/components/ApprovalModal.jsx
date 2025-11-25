import { CheckCircle, XCircle, FileText, Sparkles, Award, Folder } from 'lucide-react';
import { useState } from 'react';

export default function ApprovalModal({ approval, onApprove, onReject, researchSpec, citationSnapshot, filePaths, workspaceDir }) {
  const [selectedFile, setSelectedFile] = useState(null);
  
  if (!approval && !researchSpec) return null;

  // If research spec is provided, use it as approval content
  const isResearchSpec = !!researchSpec && !approval;
  
  // Use actual Docker workspace path if provided, otherwise fallback
  const projectBasePath = workspaceDir || '/workspace/session_unknown';
  
  // Define the 6 spec files with metadata
  const specFiles = [
    { 
      key: 'constitution', 
      name: 'constitution.md',
      label: 'Constitution',
      icon: '📜',
      description: 'Project principles & guardrails',
      color: 'red'
    },
    { 
      key: 'spec', 
      name: 'spec.md',
      label: 'Specification',
      icon: '📋',
      description: 'Feature requirements & user stories',
      color: 'blue'
    },
    { 
      key: 'plan', 
      name: 'plan.md',
      label: 'Implementation Plan',
      icon: '🗺️',
      description: 'Technical approach & architecture',
      color: 'purple'
    },
    { 
      key: 'tasks', 
      name: 'tasks.md',
      label: 'Task Checklist',
      icon: '✅',
      description: 'Actionable implementation tasks',
      color: 'green'
    },
    {
      key: 'research',
      name: 'research.md',
      label: 'Research Findings',
      icon: '🔬',
      description: 'Evidence & technology decisions',
      color: 'cyan'
    },
    {
      key: 'requirements',
      name: 'requirements.txt',
      label: 'Dependencies',
      icon: '📦',
      description: 'Python package requirements',
      color: 'orange'
    }
  ];
  
  const stageNames = {
    prd: 'Product Requirements Document',
    architecture: 'System Architecture',
    ard: 'Architecture Requirements Document',
    research_spec: 'Research Specification'
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="glass-dark rounded-2xl border border-teal-500/50 shadow-2xl max-w-6xl w-full h-[80vh] p-6 flex gap-6">
        
        {/* Left Sidebar - Actions */}
        <div className="w-80 flex-shrink-0 flex flex-col">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center">
              {isResearchSpec ? (
                <Sparkles className="w-6 h-6 text-white" />
              ) : (
                <FileText className="w-6 h-6 text-white" />
              )}
            </div>
            <div>
              <h2 className="text-xl font-semibold text-slate-100">
                {isResearchSpec ? 'Research Complete' : 'Approval Required'}
              </h2>
              <p className="text-sm text-slate-400">
                {isResearchSpec ? stageNames.research_spec : (stageNames[approval.stage] || approval.stage)}
              </p>
            </div>
          </div>

          <div className="glass rounded-xl p-4 mb-4 border border-slate-700/50">
            <p className="text-slate-300 text-sm leading-relaxed">
              {isResearchSpec 
                ? 'Research has generated a comprehensive specification. Review the plan and approve to start building.'
                : approval.message}
            </p>
            {isResearchSpec && citationSnapshot ? (
              <div className="mt-3 space-y-2">
                <div className="flex items-center gap-2 text-xs">
                  <FileText className="w-4 h-4 text-cyan-400" />
                  <span className="text-slate-400">{citationSnapshot.totalEvidence} evidence items</span>
                </div>
                {citationSnapshot.highQualityEvidence > 0 && (
                  <div className="flex items-center gap-2 text-xs">
                    <Award className="w-4 h-4 text-emerald-400" />
                    <span className="text-slate-400">{citationSnapshot.highQualityEvidence} high quality sources</span>
                  </div>
                )}
                <div className="flex items-center gap-2 text-xs">
                  <Sparkles className="w-4 h-4 text-yellow-400" />
                  <span className="text-slate-400">{(citationSnapshot.coverageRatio * 100).toFixed(0)}% citation coverage</span>
                </div>
              </div>
            ) : !isResearchSpec && (
              <div className="mt-3 flex items-center gap-2 text-xs text-slate-400">
                <FileText className="w-4 h-4 text-teal-400" />
                <span className="text-teal-400 font-medium">{approval.document}</span>
              </div>
            )}
          </div>

          <div className="flex flex-col gap-3 mt-auto">
            <button
              onClick={onApprove}
              className="w-full px-4 py-3 bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 text-white rounded-xl flex items-center justify-center gap-2 transition-all shadow-lg teal-glow font-medium"
            >
              <CheckCircle className="w-5 h-5" />
              Approve & Continue
            </button>
            <button
              onClick={onReject}
              className="w-full px-4 py-3 bg-red-600/20 hover:bg-red-600/30 border border-red-500/50 text-red-200 rounded-xl flex items-center justify-center gap-2 transition-all font-medium"
            >
              <XCircle className="w-5 h-5" />
              Reject & Stop
            </button>
          </div>
        </div>

        {/* Right Content - Document Preview */}
        <div className="flex-1 glass rounded-xl border border-slate-700/50 overflow-hidden flex flex-col">
          <div className="bg-slate-800/50 border-b border-slate-700/50 px-4 py-3">
            <h3 className="text-sm font-semibold text-slate-200">
              {isResearchSpec ? 'Research Specification' : 'Document Preview'}
            </h3>
          </div>
          <div className="flex-1 overflow-y-auto p-6 bg-slate-900/50">
            {isResearchSpec && researchSpec ? (
              <div className="space-y-6 text-sm">
                {/* Research Goal */}
                {researchSpec.research_goal && (
                  <div>
                    <h4 className="text-teal-400 font-semibold mb-2">🎯 Research Goal</h4>
                    <p className="text-slate-300 leading-relaxed">{researchSpec.research_goal}</p>
                  </div>
                )}
                
                {/* Build Plan */}
                {researchSpec.build_plan && researchSpec.build_plan.length > 0 && (
                  <div>
                    <h4 className="text-teal-400 font-semibold mb-2">📋 Build Plan ({researchSpec.build_plan.length} steps)</h4>
                    <ol className="list-decimal list-inside space-y-1 text-slate-300">
                      {researchSpec.build_plan.map((step, idx) => (
                        <li key={idx} className="leading-relaxed">{step}</li>
                      ))}
                    </ol>
                  </div>
                )}
                
                {/* Technical Requirements */}
                {researchSpec.technical_requirements && (
                  <div>
                    <h4 className="text-teal-400 font-semibold mb-2">⚙️ Technical Requirements</h4>
                    <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap bg-black/30 p-3 rounded-lg">
                      {JSON.stringify(researchSpec.technical_requirements, null, 2)}
                    </pre>
                  </div>
                )}
                
                {/* 5 Spec Files - Individual Buttons */}
                {(researchSpec.constitution_md || researchSpec.spec_md) && (
                  <div>
                    <h4 className="text-teal-400 font-semibold mb-3 flex items-center gap-2">
                      <Folder className="w-4 h-4" />
                      Specification Files ({specFiles.length})
                    </h4>
                    
                    {/* Docker Workspace Path Indicator */}
                    <div className="mb-3 p-2 bg-blue-500/10 border border-blue-500/30 rounded-lg">
                      <div className="flex items-center gap-2 text-xs text-blue-300">
                        <Folder className="w-3 h-3" />
                        <span className="font-mono">
                          {projectBasePath}/
                        </span>
                      </div>
                      <p className="text-[10px] text-emerald-400 mt-1 ml-5">
                        ✅ Files written to Docker workspace
                      </p>
                    </div>
                    
                    {/* 5 Individual File Buttons */}
                    <div className="space-y-2">
                      {specFiles.map((file) => {
                        // Access flat structure: researchSpec.constitution_md, etc.
                        // Special handling for requirements.txt which uses _txt suffix
                        const content = file.key === 'requirements'
                          ? (researchSpec['requirements_txt'] || '')
                          : (researchSpec[`${file.key}_md`] || '');
                        
                        const filePath = filePaths?.[file.key] || `${projectBasePath}/${file.name}`;
                        const isSelected = selectedFile === file.key;
                        
                        return (
                          <button
                            key={file.key}
                            onClick={() => setSelectedFile(isSelected ? null : file.key)}
                            className={`w-full text-left p-3 rounded-lg transition-all ${
                              isSelected
                                ? `bg-${file.color}-500/20 border-2 border-${file.color}-400/50`
                                : 'bg-black/30 border border-slate-700/50 hover:bg-black/50 hover:border-cyan-500/30'
                            }`}
                          >
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <span className="text-lg">{file.icon}</span>
                                <div>
                                  <div className={`font-medium text-xs ${isSelected ? `text-${file.color}-300` : 'text-slate-300'}`}>
                                    {file.label}
                                  </div>
                                  <div className="text-[10px] text-slate-500">
                                    {file.description}
                                  </div>
                                </div>
                              </div>
                              <div className="text-right">
                                <span className="text-[10px] text-slate-500 block">
                                  {content.length.toLocaleString()} chars
                                </span>
                                <span className="text-[9px] text-slate-600 font-mono">
                                  {file.name}
                                </span>
                              </div>
                            </div>
                            
                            {/* Expandable Content */}
                            {isSelected && (
                              <div className="mt-3 pt-3 border-t border-cyan-500/30">
                                <div className="flex items-center justify-between mb-2">
                                  <span className="text-[10px] text-cyan-400 font-semibold uppercase tracking-wider">
                                    File Preview
                                  </span>
                                  <span className="text-[10px] text-slate-500 font-mono">
                                    {filePath}
                                  </span>
                                </div>
                                <pre className="text-[11px] text-slate-300 font-mono whitespace-pre-wrap max-h-64 overflow-y-auto bg-black/50 p-3 rounded border border-cyan-500/20">
                                  {content}
                                </pre>
                              </div>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            ) : !isResearchSpec && approval?.content ? (
              <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap leading-relaxed">
                {approval.content}
              </pre>
            ) : (
              <p className="text-slate-400 text-sm">Loading document...</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
