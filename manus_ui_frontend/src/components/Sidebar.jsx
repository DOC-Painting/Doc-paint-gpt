import { useState } from 'react';
import { 
  LayoutDashboard, 
  FileText, 
  Terminal, 
  Settings, 
  ChevronLeft, 
  ChevronRight,
  Play,
  CheckCircle,
  Clock,
  AlertCircle
} from 'lucide-react';

export default function Sidebar({ 
  onNewTask, 
  phase, 
  planSteps = [], 
  approvedDocuments = {}, 
  fileTree = [], 
  researchSpec, 
  editedSpec, 
  citationSnapshot, 
  onSubmitBuild 
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');

  const menuItems = [
    { id: 'dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { id: 'files', icon: FileText, label: 'Files' },
    { id: 'terminal', icon: Terminal, label: 'Terminal' },
    { id: 'settings', icon: Settings, label: 'Settings' }
  ];

  const getPhaseColor = (p) => {
    switch (p) {
      case 'researching': return 'text-blue-400';
      case 'reviewing': return 'text-purple-400';
      case 'building': return 'text-emerald-400';
      case 'completed': return 'text-green-400';
      default: return 'text-slate-400';
    }
  };

  const getPhaseLabel = (p) => {
    switch (p) {
      case 'researching': return 'Researching';
      case 'reviewing': return 'Reviewing';
      case 'building': return 'Building';
      case 'completed': return 'Completed';
      default: return 'Idle';
    }
  };

  return (
    <div className={`h-full flex flex-col bg-slate-900/50 backdrop-blur-xl border-r border-white/10 transition-all duration-300 ${collapsed ? 'w-16' : 'w-64'}`}>
      {/* Header */}
      <div className="p-4 flex items-center justify-between border-b border-white/10">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center text-white font-bold">
              M
            </div>
            <span className="font-bold text-white">Manus</span>
          </div>
        )}
        <button 
          onClick={() => setCollapsed(!collapsed)}
          className="p-1.5 rounded-lg hover:bg-white/10 text-slate-400 transition-colors"
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* New Task Button */}
      <div className="p-4">
        <button
          onClick={onNewTask}
          className={`w-full flex items-center justify-center gap-2 bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-400 hover:to-cyan-500 text-white rounded-xl p-3 transition-all shadow-lg shadow-teal-500/20 ${collapsed ? 'px-0' : ''}`}
        >
          <Play size={18} fill="currentColor" />
          {!collapsed && <span className="font-medium">New Task</span>}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 space-y-1 overflow-y-auto">
        {menuItems.map((item) => (
          <button
            key={item.id}
            onClick={() => setActiveTab(item.id)}
            className={`w-full flex items-center gap-3 p-3 rounded-xl transition-all ${
              activeTab === item.id 
                ? 'bg-white/10 text-white shadow-lg backdrop-blur-sm' 
                : 'text-slate-400 hover:bg-white/5 hover:text-white'
            }`}
          >
            <item.icon size={20} />
            {!collapsed && <span className="font-medium">{item.label}</span>}
          </button>
        ))}

        {/* Phase Status */}
        {!collapsed && (
          <div className="mt-8 px-4">
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-4">
              Current Phase
            </div>
            <div className="bg-slate-800/50 rounded-xl p-4 border border-white/5">
              <div className={`flex items-center gap-2 font-medium mb-2 ${getPhaseColor(phase)}`}>
                <div className="w-2 h-2 rounded-full bg-current animate-pulse" />
                {getPhaseLabel(phase)}
              </div>
              
              {/* Progress Steps */}
              <div className="space-y-3 mt-4">
                {planSteps.map((step, idx) => (
                  <div key={idx} className="flex items-start gap-3 text-sm">
                    {step.status === 'completed' ? (
                      <CheckCircle size={16} className="text-emerald-400 mt-0.5" />
                    ) : step.status === 'running' ? (
                      <Clock size={16} className="text-blue-400 mt-0.5 animate-spin-slow" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border-2 border-slate-600 mt-0.5" />
                    )}
                    <span className={step.status === 'completed' ? 'text-slate-400 line-through' : 'text-slate-200'}>
                      {step.title}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </nav>

      {/* User Profile */}
      <div className="p-4 border-t border-white/10">
        <div className={`flex items-center gap-3 ${collapsed ? 'justify-center' : ''}`}>
          <div className="w-8 h-8 rounded-full bg-gradient-to-r from-purple-500 to-pink-500" />
          {!collapsed && (
            <div className="flex-1 min-w-0">
              <div className="font-medium text-white truncate">User</div>
              <div className="text-xs text-slate-400 truncate">Pro Plan</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}