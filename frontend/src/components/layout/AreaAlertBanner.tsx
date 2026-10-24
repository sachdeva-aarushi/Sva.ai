import React, { useState } from 'react';
import { AreaAlert } from '@/types';
import { ShieldAlert, Check } from 'lucide-react';
import { api } from '@/lib/api/client';

interface AreaAlertBannerProps {
  alert: AreaAlert;
  onAcknowledge?: () => void;
}

export const AreaAlertBanner: React.FC<AreaAlertBannerProps> = ({ alert, onAcknowledge }) => {
  const [acknowledged, setAcknowledged] = useState(alert.acknowledged);

  const handleAck = async () => {
    setAcknowledged(true);
    await api.acknowledgeAlert(alert.id);
    if (onAcknowledge) onAcknowledge();
  };

  if (acknowledged) return null;

  return (
    <div className="w-full bg-[#111315] dark:bg-[#1E1F22] text-white rounded-[24px] p-4 sm:p-5 mb-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-sm border border-neutral-800 dark:border-[#38393E]">
      <div className="flex items-start sm:items-center gap-3.5">
        <div className="w-9 h-9 rounded-full bg-white/10 dark:bg-white/5 flex items-center justify-center shrink-0 mt-0.5 sm:mt-0 text-white">
          <ShieldAlert className="w-5 h-5 stroke-[1.75]" />
        </div>
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-[13px] tracking-tight">
              {alert.title}
            </span>
            <span className="px-2 py-0.5 text-[10px] font-mono rounded-full bg-white text-black font-semibold uppercase">
              +{alert.caseVolumeIncreasePct}% local volume
            </span>
            <span className="text-[11px] text-neutral-400">
              • {alert.district} ({alert.activeSince})
            </span>
          </div>
          <p className="text-[12px] text-neutral-300 font-normal">
            <strong className="text-white font-medium">Caregiver Protocol:</strong> {alert.advice}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0 w-full sm:w-auto justify-end">
        <button
          onClick={handleAck}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white dark:bg-[#ECECEC] text-[#111315] hover:opacity-90 text-[12px] font-medium transition-colors"
        >
          <Check className="w-3.5 h-3.5 stroke-[2]" />
          Acknowledge
        </button>
      </div>
    </div>
  );
};
