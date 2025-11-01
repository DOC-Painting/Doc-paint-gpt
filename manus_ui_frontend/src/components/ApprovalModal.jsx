import { CheckCircle, XCircle, FileText } from 'lucide-react';

export default function ApprovalModal({ approval, onApprove, onReject }) {
  if (!approval) return null;

  const stageNames = {
    prd: 'Product Requirements Document',
    architecture: 'System Architecture',
    ard: 'Architecture Requirements Document'
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="glass-dark rounded-2xl border border-teal-500/50 shadow-2xl max-w-6xl w-full h-[80vh] p-6 flex gap-6">
        
        {/* Left Sidebar - Actions */}
        <div className="w-80 flex-shrink-0 flex flex-col">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center">
              <FileText className="w-6 h-6 text-white" />
            </div>
            <div>
              <h2 className="text-xl font-semibold text-slate-100">
                Approval Required
              </h2>
              <p className="text-sm text-slate-400">
                {stageNames[approval.stage] || approval.stage}
              </p>
            </div>
          </div>

          <div className="glass rounded-xl p-4 mb-4 border border-slate-700/50">
            <p className="text-slate-300 text-sm leading-relaxed">
              {approval.message}
            </p>
            <div className="mt-3 flex items-center gap-2 text-xs text-slate-400">
              <FileText className="w-4 h-4 text-teal-400" />
              <span className="text-teal-400 font-medium">{approval.document}</span>
            </div>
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
            <h3 className="text-sm font-semibold text-slate-200">Document Preview</h3>
          </div>
          <div className="flex-1 overflow-y-auto p-6 bg-slate-900/50">
            {approval.content ? (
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
