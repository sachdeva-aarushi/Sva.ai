import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

if (typeof window !== 'undefined') {
  gsap.registerPlugin(ScrollTrigger);
}

export const isReducedMotion = (): boolean => {
  if (typeof window === 'undefined') return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
};

// 1. GSAP Presets & Helpers
export const gsapPresets = {
  duration: 0.5,
  ease: 'power2.out',

  // Stagger entrance for bento grids
  staggerBentoCards: (targets: string | Element | Element[]) => {
    if (isReducedMotion()) {
      gsap.set(targets, { opacity: 1, y: 0 });
      return;
    }
    gsap.fromTo(
      targets,
      { opacity: 0, y: 14 },
      {
        opacity: 1,
        y: 0,
        duration: 0.45,
        stagger: 0.06,
        ease: 'power2.out',
        clearProps: 'transform',
      }
    );
  },

  // KPI count-up number animation
  animateCountUp: (
    target: { value: number },
    endValue: number,
    onUpdate: (current: number) => void,
    decimals = 0
  ) => {
    if (isReducedMotion()) {
      onUpdate(endValue);
      return;
    }
    gsap.to(target, {
      value: endValue,
      duration: 0.7,
      ease: 'power1.out',
      onUpdate: () => onUpdate(Number(target.value.toFixed(decimals))),
    });
  },

  // Magnetic button hover effect
  initMagneticButton: (el: HTMLElement) => {
    if (isReducedMotion() || !el) return () => {};

    const handleMouseMove = (e: MouseEvent) => {
      const rect = el.getBoundingClientRect();
      const x = (e.clientX - rect.left - rect.width / 2) * 0.25;
      const y = (e.clientY - rect.top - rect.height / 2) * 0.25;
      gsap.to(el, { x, y, duration: 0.3, ease: 'power2.out' });
    };

    const handleMouseLeave = () => {
      gsap.to(el, { x: 0, y: 0, duration: 0.4, ease: 'power2.out' });
    };

    el.addEventListener('mousemove', handleMouseMove);
    el.addEventListener('mouseleave', handleMouseLeave);

    return () => {
      el.removeEventListener('mousemove', handleMouseMove);
      el.removeEventListener('mouseleave', handleMouseLeave);
    };
  },
};

// 2. Framer Motion Variants & Transitions
export const framerPresets = {
  // Page / Route crossfade
  routeFade: {
    initial: { opacity: isReducedMotion() ? 1 : 0, y: isReducedMotion() ? 0 : 6 },
    animate: { opacity: 1, y: 0, transition: { duration: 0.3, ease: [0.16, 1, 0.3, 1] } },
    exit: { opacity: isReducedMotion() ? 1 : 0, y: isReducedMotion() ? 0 : -6, transition: { duration: 0.2 } },
  },

  // Modal / Drawer enter and exit
  modalDrawer: {
    initial: { opacity: isReducedMotion() ? 1 : 0, scale: isReducedMotion() ? 1 : 0.98 },
    animate: { opacity: 1, scale: 1, transition: { duration: 0.25, ease: [0.16, 1, 0.3, 1] } },
    exit: { opacity: 0, scale: 0.98, transition: { duration: 0.2 } },
  },

  // Hover and tap for pill buttons
  pillTap: {
    hover: isReducedMotion() ? {} : { scale: 1.02 },
    tap: isReducedMotion() ? {} : { scale: 0.98 },
  },

  // Theme icon swap
  themeIcon: {
    initial: { rotate: -30, opacity: 0 },
    animate: { rotate: 0, opacity: 1, transition: { duration: 0.25 } },
    exit: { rotate: 30, opacity: 0, transition: { duration: 0.2 } },
  },
};
