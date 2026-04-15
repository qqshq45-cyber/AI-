import { Button } from '@/components/ui/button';
import {
  Star, Hash, Loader2,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface Feature {
  key: string;
  label: string;
  icon: React.ReactNode;
  requiresResult: boolean;
  requiresCloth: boolean;
}

const FEATURES: Feature[] = [
  { key: 'rating', label: '效果评分', icon: <Star className="w-3.5 h-3.5" />, requiresResult: false, requiresCloth: false },
  { key: 'share', label: '分享标签', icon: <Hash className="w-3.5 h-3.5" />, requiresResult: false, requiresCloth: false },
];

interface FeatureButtonBarProps {
  hasResult: boolean;
  hasCloth: boolean;
  loading: boolean;
  onFeatureClick: (featureKey: string) => void;
}

export function FeatureButtonBar({ hasResult, hasCloth, loading, onFeatureClick }: FeatureButtonBarProps) {
  return (
    <div className="flex gap-2 overflow-x-auto pb-1 px-1">
      {FEATURES.map(f => {
        const disabled =
          loading ||
          (f.requiresResult && !hasResult) ||
          (f.requiresCloth && !hasCloth);

        return (
          <Button
            key={f.key}
            variant="outline"
            size="sm"
            className={cn(
              'shrink-0 gap-1.5 text-xs h-8 rounded-full px-3',
              !disabled && 'hover:border-primary/50 hover:text-primary'
            )}
            disabled={disabled}
            onClick={() => onFeatureClick(f.key)}
          >
            {loading ? <Loader2 className="w-3 h-3 animate-spin" /> : f.icon}
            {f.label}
          </Button>
        );
      })}
    </div>
  );
}
