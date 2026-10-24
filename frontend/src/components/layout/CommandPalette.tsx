import React, { useState, useEffect } from 'react';
import { useUiStore } from '@/stores/uiStore';
import { useNavigate } from 'react-router-dom';
import { Search, FileText, CalendarCheck, X, ArrowRight } from 'lucide-react';
import { SEED_NEW_REQUESTS, SEED_TODAYS_VISITS } from '@/mocks/seedData';

export const CommandPalette: React.FC = () => {
  const { commandPaletteOpen, setCommandPaletteOpen } = useUiStore();
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      }
      if (e.key === 'Escape') {
        setCommandPaletteOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  if (!commandPaletteOpen) return null;

  const filteredRequests = SEED_NEW_REQUESTS.filter(
    (c) =>
      c.patientName.toLowerCase().includes(query.toLowerCase()) ||
      c.triage.careType.toLowerCase().includes(query.toLowerCase()) ||
      c.area.toLowerCase().includes(query.toLowerCase())
  );

  const filteredVisits = SEED_TODAYS_VISITS.filter(
    (v) =>
      v.patientName.toLowerCase().includes(query.toLowerCase()) ||
      v.careType.toLowerCase().includes(query.toLowerCase()) ||
      v.area.toLowerCase().includes(query.toLowerCase())
  );

  const handleSelect = (path: string) => {
    setCommandPaletteOpen(false);
    navigate(path);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      className="fixed inset-0 z-50 bg-black/40 backdrop-blur-none flex items-start justify-center pt-20 px-4"
    >
      <div className="w-full max-w-xl bg-white dark:bg-[#2B2C30] rounded-[28px] border border-neutral-300 dark:border-[#38393E] shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="flex items-center gap-3 px-6 py-4 border-b border-neutral-200 dark:border-[#38393E]">
          <Search className="w-5 h-5 text-neutral-400 shrink-0" />
          <input
            autoFocus
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search cases or visits..."
            className="w-full bg-transparent text-[14px] text-neutral-900 dark:text-[#ECECEC] placeholder:text-neutral-400 focus:outline-none"
          />
          <button
            onClick={() => setCommandPaletteOpen(false)}
            className="p-1 rounded-full text-neutral-400 hover:text-neutral-700 dark:hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-[360px] overflow-y-auto p-4 space-y-4 custom-scrollbar">
          {filteredRequests.length > 0 && (
            <div>
              <span className="text-[11px] font-mono uppercase tracking-wider text-neutral-400 px-3">
                Matched Requests
              </span>
              <div className="mt-1 space-y-1">
                {filteredRequests.map((item) => (
                  <button
                    key={item.id}
                    onClick={() => handleSelect(`/cases/${item.id}`)}
                    className="w-full flex items-center justify-between px-3 py-2.5 rounded-2xl hover:bg-neutral-100 dark:hover:bg-[#38393E] text-left transition-colors group"
                  >
                    <div className="flex items-center gap-3">
                      <FileText className="w-4 h-4 text-neutral-500" />
                      <div>
                        <span className="text-[13px] font-medium text-neutral-900 dark:text-[#ECECEC]">
                          {item.patientName}
                        </span>
                        <span className="text-[11px] font-mono text-neutral-400 ml-2">
                          {item.triage.careType} • {item.distanceKm} km
                        </span>
                      </div>
                    </div>
                    <span className="text-[11px] text-neutral-400 font-medium group-hover:text-neutral-900 dark:group-hover:text-white flex items-center gap-1">
                      View <ArrowRight className="w-3 h-3" />
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {filteredVisits.length > 0 && (
            <div>
              <span className="text-[11px] font-mono uppercase tracking-wider text-neutral-400 px-3">
                Today's Visits
              </span>
              <div className="mt-1 space-y-1">
                {filteredVisits.map((v) => (
                  <button
                    key={v.id}
                    onClick={() => handleSelect(`/visits`)}
                    className="w-full flex items-center justify-between px-3 py-2.5 rounded-2xl hover:bg-neutral-100 dark:hover:bg-[#38393E] text-left transition-colors group"
                  >
                    <div className="flex items-center gap-3">
                      <CalendarCheck className="w-4 h-4 text-neutral-500" />
                      <div>
                        <span className="text-[13px] font-medium text-neutral-900 dark:text-[#ECECEC]">
                          {v.patientName}
                        </span>
                        <span className="text-[11px] font-mono text-neutral-400 ml-2">
                          {v.scheduledTime} • {v.area}
                        </span>
                      </div>
                    </div>
                    <span className="text-[11px] text-neutral-400 font-medium group-hover:text-neutral-900 dark:group-hover:text-white flex items-center gap-1">
                      Details <ArrowRight className="w-3 h-3" />
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
