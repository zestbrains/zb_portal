import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { Award } from 'lucide-react';

const ordinal = (n) => {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};

export const AnniversaryCard = ({ anniversaries, formatDate }) => (
  <Card className="border-slate-200 shadow-sm" data-testid="anniversaries-card">
    <CardHeader className="pb-3">
      <CardTitle className="flex items-center gap-2 text-sm font-semibold text-slate-700">
        <Award size={16} className="text-amber-500" /> Work Anniversaries
      </CardTitle>
    </CardHeader>
    <CardContent>
      {anniversaries.length > 0 ? (
        <div className="space-y-2 max-h-[260px] overflow-y-auto">
          {anniversaries.map((a) => (
            <div key={a.employee_id} className="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg" data-testid={`anniversary-row-${a.employee_id}`}>
              <div>
                <p className="font-medium text-sm text-slate-800">{a.name}</p>
                <p className="text-xs text-amber-600 font-medium">{ordinal(a.years)} year · joined {formatDate(a.joining_date)}</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-amber-600">{formatDate(a.upcoming_date)}</p>
                <p className="text-xs text-slate-400">{a.days_until === 0 ? 'Today!' : `in ${a.days_until} days`}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (<p className="text-slate-400 text-center py-4 text-sm" data-testid="no-anniversaries">No upcoming anniversaries</p>)}
    </CardContent>
  </Card>
);
