import { CheckCircle2, Circle, Loader2 } from 'lucide-react';

export default function LivePlan({ steps }) {
  if (!steps || steps.length === 0) return null;
  
  return (
    <div className="neo-raised rounded-2xl p-5 my-4 backdrop-blur-sm">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center shadow-lg">
          <Loader2 className="w-5 h-5 animate-spin text-white" />
        </div>
        <span className="text-high-contrast font-semibold text-base">Building your project</span>
      </div>
      
      <div className="space-y-2">
        {steps.map((step, idx) => (
          <div key={idx} className="flex items-center gap-3 p-3 rounded-xl neo-pressed hover:bg-white/5 transition-all">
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
