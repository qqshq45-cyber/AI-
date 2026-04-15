import { Star, Lightbulb, AlertTriangle } from 'lucide-react';
import type { RatingData } from '@/lib/api';

function getScoreColor(score: number): { text: string; bg: string; bar: string } {
  if (score >= 8) return { text: 'text-green-400', bg: 'bg-green-500/20', bar: 'bg-green-400' };
  if (score >= 5) return { text: 'text-yellow-400', bg: 'bg-yellow-500/20', bar: 'bg-yellow-400' };
  return { text: 'text-red-400', bg: 'bg-red-500/20', bar: 'bg-red-400' };
}

interface RatingCardProps {
  data: RatingData;
}

export function RatingCard({ data }: RatingCardProps) {
  const overallColor = getScoreColor(data.overall_score);

  return (
    <div className="glass-card rounded-xl p-4 space-y-4 min-w-[260px]">
      {/* Header */}
      <div className="flex items-center gap-2">
        <Star className="w-4 h-4 text-primary" />
        <span className="text-sm font-semibold">效果评分</span>
      </div>

      {/* Overall Score */}
      <div className={`flex items-center gap-3 ${overallColor.bg} rounded-lg p-3`}>
        <span className={`text-3xl font-bold ${overallColor.text}`}>
          {data.overall_score}
        </span>
        <span className="text-xs text-muted-foreground">/10</span>
      </div>

      {/* Dimension Bars */}
      <div className="space-y-2.5">
        {Object.entries(data.dimensions).map(([name, dim]) => {
          const color = getScoreColor(dim.score);
          const width = Math.max(5, (dim.score / 10) * 100);
          return (
            <div key={name} className="space-y-1">
              <div className="flex justify-between items-center">
                <span className="text-xs text-muted-foreground">{name}</span>
                <span className={`text-xs font-medium ${color.text}`}>{dim.score}/10</span>
              </div>
              <div className="h-1.5 rounded-full bg-surface-raised overflow-hidden">
                <div
                  className={`h-full rounded-full ${color.bar} transition-all duration-500`}
                  style={{ width: `${width}%` }}
                />
              </div>
              {dim.reason && (
                <p className="text-[11px] text-muted-foreground/70 leading-relaxed">{dim.reason}</p>
              )}
            </div>
          );
        })}
      </div>

      {/* Suggestions */}
      {data.suggestions.length > 0 && (
        <div className="space-y-1.5 pt-1 border-t border-border">
          <div className="flex items-center gap-1.5">
            <Lightbulb className="w-3.5 h-3.5 text-primary" />
            <span className="text-xs font-semibold">优化建议</span>
          </div>
          <ul className="space-y-1">
            {data.suggestions.map((s, i) => (
              <li key={i} className="text-xs text-muted-foreground leading-relaxed pl-1">
                {i + 1}. {s}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Disclaimer */}
      <div className="flex items-start gap-1.5 pt-1 border-t border-border">
        <AlertTriangle className="w-3 h-3 text-muted-foreground/50 shrink-0 mt-0.5" />
        <p className="text-[10px] text-muted-foreground/50 leading-relaxed">
          {data.disclaimer}
        </p>
      </div>
    </div>
  );
}
