import { CheckCircle2, Circle, Loader2 } from 'lucide-react';

export default function LivePlan({ steps }) {
  if (!steps || steps.length === 0) return null;
  
  return (
    <div className="glass-dark rounded-xl p-4 my-4 border border-slate-700/50 shadow-lg">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center shadow-lg">
          <Loader2 className="w-4 h-4 animate-spin text-white" />
        </div>
        <span className="text-slate-100 font-semibold">Manus is working</span>
      </div>
      
      <div className="space-y-2">
        {steps.map((step, idx) => (
          <div key={idx} className="flex items-center gap-3 p-2.5 rounded-lg hover:bg-slate-800/50 transition-colors">
            {step.icon && <span className="text-lg">{step.icon}</span>}
            
            {step.status === 'completed' && (
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            )}
            {step.status === 'in_progress' && (
              <Loader2 className="w-4 h-4 animate-spin text-teal-400" />
            )}
            {step.status === 'pending' && (
              <Circle className="w-4 h-4 text-slate-600" />
            )}
            
            <span className={`text-sm ${
              step.status === 'completed' ? 'text-slate-500 line-through' :
              step.status === 'in_progress' ? 'text-slate-100 font-medium' :
              'text-slate-400'
            }`}>
              {step.text}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
