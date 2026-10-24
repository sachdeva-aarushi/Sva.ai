import React, { useState, useRef, useEffect } from 'react';
import { useEmergencyStore } from '@/stores/emergencyStore';
import { PhoneCall, Navigation, Users, AlertTriangle, X } from 'lucide-react';

export const UrgentAlert: React.FC = () => {
  const { isActive, data, dismissUrgentAlert } = useEmergencyStore();
  const [holdProgress, setHoldProgress] = useState(0);
  const [isHolding, setIsHolding] = useState(false);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (isHolding) {
      const interval = setInterval(() => {
        setHoldProgress((prev) => {
          if (prev >= 100) {
            clearInterval(interval);
            dismissUrgentAlert();
            return 0;
          }
          return prev + 5;
        });
      }, 50);
      timerRef.current = interval;
    } else {
      setHoldProgress(0);
      if (timerRef.current) clearInterval(timerRef.current);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isHolding, dismissUrgentAlert]);

  if (!isActive || !data) return null;

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-label="Critical clinical emergency takeover"
      className="fixed inset-0 z-[9999] bg-[#DC2626] text-white flex flex-col justify-between p-6 sm:p-12 overflow-y-auto antialiased"
    >
      <div className="flex items-center justify-between pb-6 border-b border-white/20">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-white text-[#DC2626] flex items-center justify-center font-bold">
            <AlertTriangle className="w-6 h-6 stroke-[2.5]" />
          </div>
          <div>
            <span className="text-[12px] font-mono tracking-widest uppercase font-semibold text-white/90">
              Immediate Clinical Emergency • Protocol 108
            </span>
            <h2 className="text-xl sm:text-2xl font-serif italic font-bold">
              Immediate Hospital Transfer Required
            </h2>
          </div>
        </div>

        <div className="flex flex-col items-end">
          <button
            onMouseDown={() => setIsHolding(true)}
            onMouseUp={() => setIsHolding(false)}
            onMouseLeave={() => setIsHolding(false)}
            onTouchStart={() => setIsHolding(true)}
            onTouchEnd={() => setIsHolding(false)}
            className="relative px-5 py-2.5 rounded-full border-2 border-white/40 bg-black/30 hover:bg-black/50 text-white text-[12px] font-medium tracking-wide uppercase overflow-hidden select-none"
          >
            <div
              style={{ width: `${holdProgress}%` }}
              className="absolute left-0 top-0 bottom-0 bg-white/40 transition-all pointer-events-none"
            />
            <span className="relative z-10 flex items-center gap-1.5">
              <X className="w-4 h-4" />
              Hold to dismiss ({Math.min(100, holdProgress)}%)
            </span>
          </button>
          <span className="text-[10px] text-white/70 mt-1 font-mono">
            Safety protocol lock
          </span>
        </div>
      </div>

      <div className="my-auto py-8 text-center max-w-4xl mx-auto w-full space-y-8">
        <div className="space-y-2">
          <p className="text-white/90 text-[14px] uppercase tracking-wider font-mono">
            Emergency Ambulance Dispatch
          </p>
          <a
            href="tel:108"
            className="inline-flex items-center justify-center gap-4 w-full sm:w-auto px-10 py-6 rounded-full bg-white text-[#DC2626] hover:bg-neutral-100 transition-transform active:scale-95 shadow-2xl"
          >
            <PhoneCall className="w-10 h-10 stroke-[2.5]" />
            <span className="font-serif italic font-black text-5xl sm:text-7xl tracking-tight">
              Call 108
            </span>
          </a>
          <p className="text-white/80 text-[13px] pt-1">
            Free State Emergency Ambulance Service (Pan-India)
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-left pt-4">
          <div className="bg-black/25 backdrop-blur-none p-6 rounded-[24px] border border-white/20">
            <span className="text-[11px] font-mono text-white/70 uppercase">
              Patient
            </span>
            <div className="text-xl font-bold mt-1">{data.patientName}</div>
            <div className="text-sm font-mono text-white/90">{data.patientPhone}</div>
            <div className="text-xs text-white/70 mt-1">{data.address}, {data.city}</div>
          </div>

          <div className="bg-black/25 backdrop-blur-none p-6 rounded-[24px] border border-white/20">
            <span className="text-[11px] font-mono text-white/70 uppercase">
              Triggered Red Flags
            </span>
            <ul className="mt-2 space-y-1.5 text-sm font-semibold">
              {data.redFlags.map((flag, idx) => (
                <li key={idx} className="flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-white shrink-0" />
                  <span>{flag}</span>
                </li>
              ))}
            </ul>
            <p className="text-xs text-white/80 mt-2 font-normal italic">
              {data.reason}
            </p>
          </div>

          <div className="bg-black/25 backdrop-blur-none p-6 rounded-[24px] border border-white/20 flex flex-col justify-between">
            <div>
              <span className="text-[11px] font-mono text-white/70 uppercase">
                Nearest Hospital
              </span>
              <div className="font-bold text-base mt-1">
                {data.nearestHospital.name}
              </div>
              <div className="text-xs text-white/80 font-mono mt-0.5">
                {data.nearestHospital.distanceKm} km away
              </div>
            </div>

            <div className="pt-3 border-t border-white/20 mt-3 flex items-center justify-between">
              <a
                href={data.nearestHospital.mapUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white/20 hover:bg-white/30 text-[12px] font-medium"
              >
                <Navigation className="w-3.5 h-3.5" />
                Navigate
              </a>
              <a
                href={`tel:${data.familyContact.phone}`}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white/20 hover:bg-white/30 text-[12px] font-medium"
              >
                <Users className="w-3.5 h-3.5" />
                {data.familyContact.relation}
              </a>
            </div>
          </div>
        </div>
      </div>

      <div className="pt-4 border-t border-white/20 text-center text-xs text-white/70 font-mono">
        Caregiver Urgent Safety Dispatch • Non-interruptible broadcast
      </div>
    </div>
  );
};
