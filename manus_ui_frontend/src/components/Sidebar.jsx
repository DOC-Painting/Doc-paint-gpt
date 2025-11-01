import { Plus, Sparkles, CheckCircle2, Loader2, Circle, FileText, Folder, File } from 'lucide-react';

export default function Sidebar({ onNewTask, phase, planSteps, approvedDocuments, fileTree }) {
  // Determine status of each pipeline stage
  const getStageStatus = (stage) => {
    if (stage === 'design') {
      if (phase === 'design') return 'in_progress';
      if (phase === 'build' || phase === 'done') return 'completed';
      return 'pending';
    }
    if (stage === 'ard') {
      if (phase === 'build') return 'completed';
      if (phase === 'design') return 'in_progress';
      return 'pending';
    }
    if (stage === 'build') {
      if (phase === 'done') return 'completed';
      if (phase === 'build') return 'in_progress';
      return 'pending';
    }
    return 'pending';
  };

  const StatusIcon = ({ status }) => {
    if (status === 'completed') return <CheckCircle2 className="w-4 h-4 text-emerald-400" />;
    if (status === 'in_progress') return <Loader2 className="w-4 h-4 text-teal-400 animate-spin" />;
    return <Circle className="w-4 h-4 text-slate-600" />;
  };

  const designStatus = getStageStatus('design');
  const ardStatus = getStageStatus('ard');
  const buildStatus = getStageStatus('build');

  return (
    <div className="h-full flex flex-col p-4">
      <button
        onClick={onNewTask}
        className="w-full px-4 py-3 bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 text-white rounded-xl flex items-center justify-center gap-2 transition-all shadow-lg teal-glow font-medium"
      >
        <Plus className="w-5 h-5" />
        New Task
      </button>
      
      <div className="flex-1 mt-6">
        <div className="flex items-center gap-2 text-xs text-slate-400 uppercase tracking-wider mb-3 font-medium">
          <Sparkles className="w-3.5 h-3.5 text-teal-400" />
          Pipeline Status
        </div>
        <div className="space-y-2.5">
          {/* Stage 1: MetaGPT Design */}
          <div className={`p-3 rounded-xl border transition-all ${
            designStatus === 'in_progress' 
              ? 'border-teal-500/50 bg-teal-500/10' 
              : designStatus === 'completed'
              ? 'border-emerald-500/30 bg-emerald-500/5'
              : 'border-slate-700/50 glass-hover'
          }`}>
            <div className="font-medium text-slate-200 flex items-center gap-2 text-sm">
              <span className="w-5 h-5 rounded-lg bg-blue-500/20 flex items-center justify-center text-xs text-blue-400">1</span>
              MetaGPT Design
              <StatusIcon status={designStatus} />
            </div>
            <div className="text-xs text-slate-400 mt-1.5 ml-7">
              {designStatus === 'in_progress' ? 'Designing architecture...' : 'PM → Architect → Engineer'}
            </div>
            {/* Approved Documents */}
            {approvedDocuments?.prd && (
              <div className="mt-2 ml-7 flex items-center gap-1.5 text-xs text-emerald-400">
                <FileText className="w-3 h-3" />
                <span>{approvedDocuments.prd.filename}</span>
                <CheckCircle2 className="w-3 h-3" />
              </div>
            )}
          </div>

          {/* Stage 2: ARD Generation */}
          <div className={`p-3 rounded-xl border transition-all ${
            ardStatus === 'in_progress' 
              ? 'border-teal-500/50 bg-teal-500/10' 
              : ardStatus === 'completed'
              ? 'border-emerald-500/30 bg-emerald-500/5'
              : 'border-slate-700/50 glass-hover'
          }`}>
            <div className="font-medium text-slate-200 flex items-center gap-2 text-sm">
              <span className="w-5 h-5 rounded-lg bg-purple-500/20 flex items-center justify-center text-xs text-purple-400">2</span>
              ARD Generation
              <StatusIcon status={ardStatus} />
            </div>
            <div className="text-xs text-slate-400 mt-1.5 ml-7">
              {ardStatus === 'in_progress' ? 'Creating requirements...' : 'Architecture Requirements'}
            </div>
            {/* Approved Documents */}
            {approvedDocuments?.ard && (
              <div className="mt-2 ml-7 flex items-center gap-1.5 text-xs text-emerald-400">
                <FileText className="w-3 h-3" />
                <span>{approvedDocuments.ard.filename}</span>
                <CheckCircle2 className="w-3 h-3" />
              </div>
            )}
          </div>

          {/* Stage 3: OpenManus Build */}
          <div className={`p-3 rounded-xl border transition-all ${
            buildStatus === 'in_progress' 
              ? 'border-teal-500/50 bg-teal-500/10' 
              : buildStatus === 'completed'
              ? 'border-emerald-500/30 bg-emerald-500/5'
              : 'border-slate-700/50 glass-hover'
          }`}>
            <div className="font-medium text-slate-200 flex items-center gap-2 text-sm">
              <span className="w-5 h-5 rounded-lg bg-emerald-500/20 flex items-center justify-center text-xs text-emerald-400">3</span>
              OpenManus Build
              <StatusIcon status={buildStatus} />
            </div>
            <div className="text-xs text-slate-400 mt-1.5 ml-7">
              {buildStatus === 'in_progress' 
                ? `Building... (${planSteps?.filter(s => s.status === 'completed').length || 0}/${planSteps?.length || 0} steps)` 
                : 'Live code execution'}
            </div>
          </div>
        </div>

        {/* File Tree Section */}
        {fileTree && fileTree.length > 0 && (
          <div className="mt-4">
            <div className="flex items-center gap-2 mb-3">
              <Folder className="w-4 h-4 text-teal-400" />
              <h3 className="text-sm font-semibold text-slate-200">Project Files</h3>
              <span className="text-xs text-slate-500">({fileTree.length})</span>
            </div>
            
            <div className="space-y-0.5 max-h-64 overflow-y-auto font-mono text-[11px]">
              {fileTree.map((file, idx) => {
                if (!file || !file.path) return null;
                const parts = file.path.split('/');
                const fileName = parts[parts.length - 1];
                const depth = parts.length - 1;
                const isLast = idx === fileTree.length - 1;
                
                const getFileIcon = (type) => {
                  const icons = {
                    'md': '📄', 'json': '⚙️', 'html': '🌐', 'css': '🎨',
                    'js': '📜', 'jsx': '⚛️', 'py': '🐍', 'go': '🔷'
                  };
                  return icons[type] || '📄';
                };
                
                return (
                  <div 
                    key={idx}
                    className="flex items-center gap-1 px-2 py-1 hover:bg-slate-700/30 rounded"
                    style={{ paddingLeft: `${depth * 12 + 8}px` }}
                  >
                    <span className="text-slate-600">{isLast ? '└─' : '├─'}</span>
                    <span>{getFileIcon(file.type)}</span>
                    <span className="text-slate-300 truncate flex-1">{fileName}</span>
                    <span className="text-slate-600 text-[9px]">
                      {file.size ? `${(file.size / 1024).toFixed(1)}kb` : ''}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
