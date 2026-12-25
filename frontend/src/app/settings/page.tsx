import FyersAuth from '@/components/settings/FyersAuth';
import TelegramSetup from '@/components/settings/TelegramSetup';
import DriveSetup from '@/components/settings/DriveSetup';
import NotificationToggles from '@/components/settings/NotificationToggles';

interface SectionProps {
  title: string;
  description: string;
  children: React.ReactNode;
}

function Section({ title, description, children }: SectionProps) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <div className="mb-5 pb-4 border-b border-gray-800">
        <h2 className="text-base font-semibold text-white">{title}</h2>
        <p className="text-sm text-gray-500 mt-0.5">{description}</p>
      </div>
      {children}
    </div>
  );
}

export default function SettingsPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-sm text-gray-500 mt-1">
          Configure integrations and notification preferences.
        </p>
      </div>

      <Section
        title="Fyers API Setup"
        description="Connect your Fyers account to fetch live NSE market data."
      >
        <FyersAuth />
      </Section>

      <Section
        title="Telegram Setup"
        description="Receive BUY and SELL signal alerts via a Telegram bot."
      >
        <TelegramSetup />
      </Section>

      <Section
        title="Google Drive"
        description="Automatically save today's scanner results to your Google Drive."
      >
        <DriveSetup />
      </Section>

      <Section
        title="Notification Settings"
        description="Control which signals trigger alerts and set breakout conditions."
      >
        <NotificationToggles />
      </Section>
    </div>
  );
}
