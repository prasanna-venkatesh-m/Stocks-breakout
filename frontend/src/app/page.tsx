import MarketStatus from '@/components/dashboard/MarketStatus';
import SummaryCards from '@/components/dashboard/SummaryCards';
import RecentSignals from '@/components/dashboard/RecentSignals';
import DateWiseScanner from '@/components/dashboard/DateWiseScanner';

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">
          NSE Opening Range Breakout &amp; Breakdown Scanner
        </p>
      </div>

      <MarketStatus />

      <SummaryCards />

      <RecentSignals />

      <DateWiseScanner />
    </div>
  );
}
