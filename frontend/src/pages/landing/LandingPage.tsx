import React, { useRef } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Phone, ArrowUpRight, MessageSquare, ChevronDown } from 'lucide-react';
import { ThemeToggle } from '@/components/layout/ThemeToggle';

const NATIVE_LANGUAGES = [
  { label: 'हिन्दी', sub: 'Hindi' },
  { label: 'தமிழ்', sub: 'Tamil' },
  { label: 'తెలుగు', sub: 'Telugu' },
  { label: 'বাংলা', sub: 'Bengali' },
  { label: 'ગુજરાતી', sub: 'Gujarati' },
  { label: 'ಕನ್ನಡ', sub: 'Kannada' },
  { label: 'മലയാളം', sub: 'Malayalam' },
  { label: 'मराठी', sub: 'Marathi' },
  { label: 'ਪੰਜਾਬੀ', sub: 'Punjabi' },
  { label: 'ଓଡ଼ିଆ', sub: 'Odia' },
  { label: 'English', sub: 'English' },
  { label: 'Hinglish', sub: 'Hinglish' },
];

export const LandingPage: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);

  const waveformHeights = [
    14, 28, 42, 20, 36, 50, 24, 16, 32, 48, 28, 44, 52, 38, 22, 14, 30, 46,
    50, 34, 18, 26, 42, 36, 48, 30, 20, 38, 52, 28, 18, 32, 22, 14,
  ];

  return (
    <div className="relative min-h-screen bg-background [background:radial-gradient(125%_125%_at_50%_-50%,#c7d2fe_40%,transparent_100%)] dark:[background:radial-gradient(125%_125%_at_50%_-50%,#6366f136_40%,transparent_100%)] text-[#111315] dark:text-[#ECECEC] p-3 md:p-3.5 transition-colors duration-250 selection:bg-neutral-900 selection:text-white">
      {/* Ambient background overlay */}
      <div
        aria-hidden="true"
        className="fixed inset-0 h-full w-full pointer-events-none [background:radial-gradient(125%_125%_at_50%_-50%,#c7d2fe_40%,transparent_100%)] dark:[background:radial-gradient(125%_125%_at_50%_-50%,#6366f136_40%,transparent_100%)] -z-10"
      />

      {/* 1. HERO FRAME */}
      <section
        ref={containerRef}
        className="relative rounded-[40px] bg-[#EBF1F6]/90 dark:bg-[#1A1D24]/90 backdrop-blur-sm border border-white/70 dark:border-neutral-800/80 p-6 md:p-10 lg:p-12 overflow-hidden flex flex-col justify-between shadow-[0_2px_24px_-6px_rgba(15,23,42,0.06)]"
      >
        {/* Soft radial gradient inside the hero frame */}
        <div
          aria-hidden="true"
          className="absolute inset-0 h-full w-full pointer-events-none [background:radial-gradient(125%_125%_at_50%_-50%,#c7d2fe_40%,transparent_100%)] dark:[background:radial-gradient(125%_125%_at_50%_-50%,#6366f136_40%,transparent_100%)] opacity-70"
        />

        {/* Soft blurred ambient shapes behind */}
        <div
          aria-hidden="true"
          className="absolute -top-[12%] right-[15%] w-[580px] h-[580px] rounded-full bg-[#D4E3F2]/65 dark:bg-[#253040]/30 blur-[120px] pointer-events-none"
        />
        <div
          aria-hidden="true"
          className="absolute top-[32%] left-[28%] w-[520px] h-[520px] rounded-full bg-[#E2ECF7]/80 dark:bg-[#202733]/30 blur-[130px] pointer-events-none"
        />
        <div
          aria-hidden="true"
          className="absolute -bottom-[8%] right-[5%] w-[460px] h-[460px] rounded-full bg-[#CBE0F3]/60 dark:bg-[#1E2530]/40 blur-[100px] pointer-events-none"
        />

        {/* Top row */}
        <header className="relative z-10 flex items-center justify-between gap-4">
          {/* Logo left */}
          <Link to="/" className="flex items-center gap-2.5 group">
            <svg
              className="w-8 h-8 text-[#0D192B] dark:text-white transition-transform group-hover:scale-105"
              viewBox="0 0 32 32"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
            >
              <path
                d="M7 16c0-3.3 2.7-6 6-6 4 0 6 12 10 12 3.3 0 6-2.7 6-6s-2.7-6-6-6c-4 0-6 12-10 12-3.3 0-6-2.7-6-6z"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span className="font-semibold text-xl tracking-tight text-[#0D192B] dark:text-white">
              sva.ai
            </span>
          </Link>

          {/* Centre nav pill */}
          <nav className="hidden md:flex items-center gap-7 bg-white/85 dark:bg-[#252830]/85 backdrop-blur-md px-7 py-2.5 rounded-full border border-white/80 dark:border-neutral-700/60 shadow-sm text-sm font-medium text-neutral-700 dark:text-neutral-200">
            <a
              href="#how"
              className="hover:text-neutral-950 dark:hover:text-white transition-colors"
            >
              How it works
            </a>
            <a
              href="#languages"
              className="hover:text-neutral-950 dark:hover:text-white transition-colors"
            >
              Languages
            </a>
            <a
              href="tel:18001234567"
              className="hover:text-neutral-950 dark:hover:text-white transition-colors"
            >
              Contact
            </a>
          </nav>

          {/* Right actions */}
          <div className="flex items-center gap-3">
            <ThemeToggle />
            <a
              href="tel:18001234567"
              className="group inline-flex items-center gap-3 bg-[#0D192B] dark:bg-white text-white dark:text-[#0D192B] px-5 py-2.5 rounded-full text-sm font-medium hover:opacity-95 shadow-sm transition-all"
            >
              <span>Call 1800 123 4567</span>
              <span className="w-6 h-6 rounded-full bg-white dark:bg-[#0D192B] text-[#0D192B] dark:text-white flex items-center justify-center transition-transform group-hover:scale-110">
                <ArrowUpRight className="w-3.5 h-3.5" />
              </span>
            </a>
          </div>
        </header>

        {/* Hero Body */}
        <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-end mt-12 md:mt-16 lg:mt-20">
          {/* Left-bottom stack: joined intro card + headline block */}
          <div className="lg:col-span-8 flex flex-col items-start w-full">
            <div className="relative w-full max-w-[660px]">
              {/* Flex wrapper joining intro card and fillet */}
              <div className="flex items-end">
                {/* Intro card (top narrower card: radius 28 28 0 0) */}
                <motion.div
                  initial={{ opacity: 0, y: 15 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, ease: 'easeOut' }}
                  className="w-full sm:w-[410px] bg-white dark:bg-[#252830] rounded-t-[28px] rounded-b-none p-7 pb-6 shadow-[0_4px_24px_-4px_rgba(15,23,42,0.04)] border-t border-l border-r border-white/80 dark:border-neutral-700/60 shrink-0"
                >
                  <p className="text-[15px] leading-relaxed text-neutral-600 dark:text-neutral-300">
                    <strong className="font-semibold text-neutral-950 dark:text-white">
                      sva.ai
                    </strong>{' '}
                    helps your family find the right care at home. Call, WhatsApp or
                    use the app. Speak in{' '}
                    <strong className="font-semibold text-neutral-950 dark:text-white">
                      your own language
                    </strong>{' '}
                    and we will find a nearby nurse or paramedic.
                  </p>
                </motion.div>

                {/* Concave fillet SVG glued directly to intro card right edge */}
                <svg
                  aria-hidden="true"
                  className="w-8 h-8 text-white dark:text-[#252830] fill-current shrink-0 hidden sm:block -ml-[0.5px] -mb-[0.5px]"
                  viewBox="0 0 32 32"
                >
                  <path d="M0 32V0C0 17.673 14.327 32 32 32H0Z" />
                </svg>
              </div>

              {/* Headline block (bottom wider card: radius 0 36 36 36) */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.1, ease: 'easeOut' }}
                className="w-full bg-white dark:bg-[#252830] rounded-tl-none rounded-tr-[36px] rounded-br-[36px] rounded-bl-[36px] p-8 md:p-10 pt-7 shadow-[0_8px_32px_-6px_rgba(15,23,42,0.06)] border border-white/80 dark:border-neutral-700/60"
              >
                {/* Top row of headline block: tags + avatars */}
                <div className="flex items-center justify-between gap-4">
                  <div className="flex items-center gap-2.5">
                    <span className="border border-neutral-300 dark:border-neutral-700 text-xs px-3.5 py-1 rounded-full text-neutral-700 dark:text-neutral-300 font-medium">
                      Home care
                    </span>
                    <span className="border border-neutral-300 dark:border-neutral-700 text-xs px-3.5 py-1 rounded-full text-neutral-700 dark:text-neutral-300 font-medium">
                      Voice first
                    </span>
                  </div>

                  <div className="flex items-center -space-x-2">
                    <div
                      title="Nurse Sunita Sharma"
                      className="w-7 h-7 rounded-full bg-neutral-200 dark:bg-neutral-700 text-neutral-800 dark:text-neutral-200 border-2 border-white dark:border-[#252830] flex items-center justify-center text-[10px] font-semibold"
                    >
                      SS
                    </div>
                    <div
                      title="Paramedic Rajesh Kumar"
                      className="w-7 h-7 rounded-full bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 border-2 border-white dark:border-[#252830] flex items-center justify-center text-[10px] font-semibold"
                    >
                      RK
                    </div>
                  </div>
                </div>

                {/* Main Headline */}
                <h1 className="mt-7">
                  <span className="block text-4xl sm:text-5xl md:text-6xl font-semibold tracking-[-0.03em] text-neutral-950 dark:text-white">
                    Care at home,
                  </span>
                  <span className="block font-serif italic text-4xl sm:text-5xl md:text-6xl text-neutral-950 dark:text-white mt-1">
                    in your own language.
                  </span>
                </h1>
              </motion.div>
            </div>
          </div>

          {/* Right-bottom: Call Card */}
          <div className="lg:col-span-4 flex justify-end w-full">
            <motion.div
              initial={{ opacity: 0, y: 25 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.2, ease: 'easeOut' }}
              className="relative w-full max-w-[390px] bg-white dark:bg-[#252830] rounded-[32px] p-6 shadow-[0_12px_40px_-8px_rgba(15,23,42,0.08)] border border-white/80 dark:border-neutral-700/60"
            >
              {/* Floating chip above card */}
              <div className="absolute -top-3.5 right-6 bg-white/95 dark:bg-neutral-800/95 backdrop-blur-sm border border-neutral-200/80 dark:border-neutral-700 px-3.5 py-1 rounded-full text-xs font-medium text-neutral-600 dark:text-neutral-300 shadow-sm flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-neutral-800 dark:bg-neutral-200 animate-pulse" />
                works in 11 languages
              </div>

              {/* Soft blue preview screen */}
              <div className="bg-[#EEF4FA] dark:bg-[#1C2028] rounded-[22px] p-4.5 space-y-3.5 border border-[#E2ECF6]/60 dark:border-neutral-800">
                {/* User chat bubble */}
                <div className="bg-white dark:bg-[#29303D] rounded-2xl rounded-tl-sm p-3 max-w-[85%] text-xs sm:text-sm text-neutral-900 dark:text-neutral-100 shadow-sm leading-snug">
                  "Papa ko do din se bukhar hai."
                </div>

                {/* Engine response bubble */}
                <div className="ml-auto bg-[#0D192B] dark:bg-white text-white dark:text-[#0D192B] rounded-2xl rounded-tr-sm p-3 max-w-[88%] text-xs sm:text-sm shadow-sm leading-snug">
                  <span className="block text-[10px] text-neutral-300 dark:text-neutral-600 uppercase tracking-wider mb-0.5 font-medium">
                    Hindi detected
                  </span>
                  Is there any cough?
                </div>

                {/* Animated waveform of 34 bars */}
                <div className="pt-2 flex items-center justify-between gap-[3px] h-14 px-1">
                  {waveformHeights.map((h, i) => (
                    <span
                      key={i}
                      className="w-[3px] bg-[#0D192B]/85 dark:bg-white/85 rounded-full"
                      style={{
                        height: `${h}px`,
                        animation: `wave 1.4s ease-in-out infinite`,
                        animationDelay: `${(i * 0.04).toFixed(2)}s`,
                      }}
                    />
                  ))}
                </div>
              </div>

              {/* Card Footer details */}
              <div className="mt-5 space-y-1">
                <h2 className="font-serif italic text-2xl text-neutral-950 dark:text-white font-normal">
                  Just call. No app needed.
                </h2>
                <p className="text-[11px] font-semibold uppercase tracking-widest text-neutral-400 dark:text-neutral-400 pt-1">
                  Toll free
                </p>
                <div className="text-3xl font-bold tracking-tight text-neutral-950 dark:text-white">
                  1800 123 4567
                </div>

                {/* Actions */}
                <div className="pt-4 flex items-center gap-2.5">
                  <a
                    href="tel:18001234567"
                    className="flex-1 bg-[#0D192B] dark:bg-white text-white dark:text-[#0D192B] py-2.5 px-4 rounded-full text-sm font-medium inline-flex items-center justify-center gap-2 hover:opacity-95 transition-opacity shadow-sm"
                  >
                    <Phone className="w-3.5 h-3.5 fill-current" /> Call now
                  </a>
                  <a
                    href="https://wa.me/9118001234567"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1 border border-neutral-300 dark:border-neutral-600 text-neutral-800 dark:text-neutral-200 py-2.5 px-4 rounded-full text-sm font-medium inline-flex items-center justify-center gap-2 hover:bg-neutral-50 dark:hover:bg-neutral-800 transition-colors"
                  >
                    <MessageSquare className="w-3.5 h-3.5" /> WhatsApp
                  </a>
                </div>
              </div>
            </motion.div>
          </div>
        </div>

        {/* Bottom-centre CTA */}
        <div className="relative z-10 flex justify-center mt-10 md:mt-14 mb-2">
          <a
            href="#how"
            className="inline-flex items-center gap-2 bg-[#0D192B] dark:bg-neutral-800 text-white px-6 py-2.5 rounded-full text-sm font-medium hover:bg-neutral-800 dark:hover:bg-neutral-700 transition-all shadow-sm"
          >
            <span>See how it works</span>
            <ChevronDown className="w-4 h-4" />
          </a>
        </div>
      </section>

      {/* 2. SECTION #how */}
      <section
        id="how"
        className="rounded-[40px] bg-[#F2F5F8]/90 dark:bg-[#1A1D24]/90 backdrop-blur-sm border border-white/70 dark:border-neutral-800/80 p-8 sm:p-12 md:p-16 mt-4 shadow-[0_2px_24px_-6px_rgba(15,23,42,0.04)]"
      >
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl sm:text-4xl md:text-5xl font-semibold text-neutral-950 dark:text-white tracking-tight">
            One call,{' '}
            <span className="font-serif italic font-normal">
              and help is on the way.
            </span>
          </h2>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 md:gap-14 items-center mt-12 md:mt-16">
            {/* Left col */}
            <div className="lg:col-span-5 space-y-6">
              <p className="text-xl sm:text-2xl text-neutral-600 dark:text-neutral-300 leading-relaxed font-normal">
                No forms. No English needed. Most families are matched in under
                a minute.
              </p>

              <div className="pt-2">
                <a
                  href="tel:18001234567"
                  className="group inline-flex items-center gap-3 bg-[#0D192B] dark:bg-white text-white dark:text-[#0D192B] px-6 py-3 rounded-full text-sm font-medium hover:opacity-95 shadow-sm transition-all"
                >
                  <span>Call 1800 123 4567</span>
                  <span className="w-6 h-6 rounded-full bg-white dark:bg-[#0D192B] text-[#0D192B] dark:text-white flex items-center justify-center transition-transform group-hover:scale-110">
                    <ArrowUpRight className="w-3.5 h-3.5" />
                  </span>
                </a>
              </div>
            </div>

            {/* Right col: single white card with 3 rows separated by hairlines */}
            <div className="lg:col-span-7">
              <div className="bg-white dark:bg-[#252830] rounded-[32px] p-8 md:p-10 shadow-sm border border-neutral-100 dark:border-neutral-700/60 divide-y divide-neutral-200/80 dark:divide-neutral-700/60">
                {/* Row 1 */}
                <div className="pb-7 flex items-start gap-6">
                  <span className="font-serif italic text-4xl text-neutral-400 dark:text-neutral-500 w-8 shrink-0 leading-none pt-1">
                    1
                  </span>
                  <div>
                    <h3 className="font-semibold text-neutral-950 dark:text-white text-lg">
                      Tell us
                    </h3>
                    <p className="text-neutral-600 dark:text-neutral-300 text-sm sm:text-base mt-1.5 leading-relaxed">
                      Say what is wrong, in Hindi, Tamil, Hinglish or any language
                      you like.
                    </p>
                  </div>
                </div>

                {/* Row 2 */}
                <div className="py-7 flex items-start gap-6">
                  <span className="font-serif italic text-4xl text-neutral-400 dark:text-neutral-500 w-8 shrink-0 leading-none pt-1">
                    2
                  </span>
                  <div>
                    <h3 className="font-semibold text-neutral-950 dark:text-white text-lg">
                      We check
                    </h3>
                    <p className="text-neutral-600 dark:text-neutral-300 text-sm sm:text-base mt-1.5 leading-relaxed">
                      We ask only what matters and tell you how urgent it is.
                    </p>
                  </div>
                </div>

                {/* Row 3 */}
                <div className="pt-7 flex items-start gap-6">
                  <span className="font-serif italic text-4xl text-neutral-400 dark:text-neutral-500 w-8 shrink-0 leading-none pt-1">
                    3
                  </span>
                  <div>
                    <h3 className="font-semibold text-neutral-950 dark:text-white text-lg">
                      Caregiver comes
                    </h3>
                    <p className="text-neutral-600 dark:text-neutral-300 text-sm sm:text-base mt-1.5 leading-relaxed">
                      A nearby nurse who speaks your language is booked for you.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. SECTION #languages */}
      <section
        id="languages"
        className="rounded-[40px] bg-[#EEF3F8]/90 dark:bg-[#181A22]/90 backdrop-blur-sm border border-white/70 dark:border-neutral-800/80 py-16 px-4 md:px-8 mt-4 overflow-hidden shadow-[0_2px_24px_-6px_rgba(15,23,42,0.04)]"
      >
        <div className="max-w-6xl mx-auto text-center">
          <p className="text-xs sm:text-sm font-semibold uppercase tracking-widest text-neutral-500 dark:text-neutral-400">
            Speak the way you speak at home
          </p>
        </div>

        {/* Infinite horizontal marquee */}
        <div className="relative mt-10 overflow-hidden w-full select-none py-2">
          {/* Gradient edge masks */}
          <div className="absolute left-0 top-0 bottom-0 w-16 md:w-24 bg-gradient-to-r from-[#EEF3F8] dark:from-[#181A22] to-transparent z-10 pointer-events-none" />
          <div className="absolute right-0 top-0 bottom-0 w-16 md:w-24 bg-gradient-to-l from-[#EEF3F8] dark:from-[#181A22] to-transparent z-10 pointer-events-none" />

          <div className="flex w-max animate-marquee gap-3.5">
            {[...NATIVE_LANGUAGES, ...NATIVE_LANGUAGES].map((item, index) => (
              <div
                key={index}
                className="bg-white dark:bg-[#252830] px-7 py-3.5 rounded-full text-base md:text-lg font-medium text-neutral-800 dark:text-neutral-100 shadow-sm border border-neutral-200/60 dark:border-neutral-700/60 flex items-center gap-3 shrink-0 hover:scale-105 transition-transform"
              >
                <span>{item.label}</span>
                <span className="text-xs text-neutral-400 dark:text-neutral-500 font-normal">
                  {item.sub}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 4. FOOTER */}
      <footer className="rounded-[40px] bg-white dark:bg-[#1A1D24] border border-white/70 dark:border-neutral-800/80 p-8 md:p-12 mt-4 text-sm text-neutral-500 dark:text-neutral-400 flex flex-col md:flex-row items-center justify-between gap-6 shadow-sm">
        <div className="flex items-center gap-3">
          <svg
            className="w-6 h-6 text-[#0D192B] dark:text-white"
            viewBox="0 0 32 32"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
          >
            <path
              d="M7 16c0-3.3 2.7-6 6-6 4 0 6 12 10 12 3.3 0 6-2.7 6-6s-2.7-6-6-6c-4 0-6 12-10 12-3.3 0-6-2.7-6-6z"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <span className="font-semibold text-neutral-900 dark:text-white tracking-tight">
            sva.ai
          </span>
          <span className="text-xs text-neutral-400">
            • 24/7 care intake for families across India
          </span>
        </div>

        <div className="flex items-center gap-6 text-xs sm:text-sm">
          <a
            href="tel:18001234567"
            className="hover:text-neutral-950 dark:hover:text-white transition-colors"
          >
            1800 123 4567
          </a>
          <a
            href="https://wa.me/9118001234567"
            className="hover:text-neutral-950 dark:hover:text-white transition-colors"
          >
            WhatsApp
          </a>
          <Link
            to="/dashboard"
            className="text-neutral-900 dark:text-white font-medium hover:underline transition-colors"
          >
            Caregiver Portal →
          </Link>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
