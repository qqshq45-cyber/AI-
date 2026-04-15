import { useToasts } from '@/hooks/useToast';
import { CheckCircle, XCircle, Info, X } from 'lucide-react';
import { cn } from '@/lib/utils';

export function Toaster() {
  const toasts = useToasts();

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-3">
      {toasts.map(t => (
        <div
          key={t.id}
          className={cn(
            'flex items-center gap-3 px-4 py-3 rounded-lg shadow-lg animate-fade-in min-w-[280px]',
            'glass-card',
            t.type === 'success' && 'border-l-4 border-l-green-500',
            t.type === 'error' && 'border-l-4 border-l-red-500',
            t.type === 'info' && 'border-l-4 border-l-primary',
          )}
        >
          {t.type === 'success' && <CheckCircle className="w-4 h-4 text-green-500 shrink-0" />}
          {t.type === 'error' && <XCircle className="w-4 h-4 text-red-500 shrink-0" />}
          {t.type === 'info' && <Info className="w-4 h-4 text-primary shrink-0" />}
          <span className="text-sm text-foreground flex-1">{t.message}</span>
        </div>
      ))}
    </div>
  );
}
