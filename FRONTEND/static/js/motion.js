/**
 * Purpose & Role: GPU-conscious visual direction & motion controller for Daily Brew.
 * Coordinates pinned Lenis smooth scroll, GSAP + ScrollTrigger choreography,
 * 6-strip sliced hero intro (once per session), 4-stage Bean-to-Bottle morph,
 * desktop card tilt, mobile snap carousel scaling, button ripples, and footer
 * radial spotlight (--mx / --my).
 */

const INTRO_SEEN_KEY = "db_intro_seen_v1";

function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function setupHeroVideoDataSaver() {
  const video = document.getElementById("heroVideo");
  if (!video) return;
  const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  if ((conn && conn.saveData) || prefersReducedMotion()) {
    video.pause();
    video.removeAttribute("autoplay");
  }
}

/**
 * 6-strip vertical sliced intro over the hero poster.
 * Slides strips away on the user's first scroll/wheel/touch (runs once per session).
 * Falls back to a simple fade on mobile (< 768px) or skips under reduced-motion.
 */
function setupSlicedIntro() {
  const overlay = document.getElementById("slicedIntro");
  if (!overlay) return;

  if (prefersReducedMotion() || sessionStorage.getItem(INTRO_SEEN_KEY) === "1") {
    overlay.classList.add("is-done");
    return;
  }

  let triggered = false;
  const isDesktop = window.innerWidth >= 768;

  const reveal = (e) => {
    // Intercept the initial wheel tick at y=0 so the user sees the revealed hero first
    if (e && e.cancelable && e.type === "wheel" && window.scrollY < 4) {
      e.preventDefault();
    }
    if (triggered) return;
    triggered = true;
    sessionStorage.setItem(INTRO_SEEN_KEY, "1");

    const cue = overlay.querySelector(".sliced-intro__cue");
    if (cue) cue.style.opacity = "0";

    if (window.gsap) {
      if (isDesktop) {
        window.gsap.to(overlay.querySelectorAll(".sliced-strip"), {
          yPercent: -104,
          duration: 0.72,
          stagger: 0.06,
          ease: "power3.inOut",
          onComplete: () => overlay.classList.add("is-done"),
        });
      } else {
        window.gsap.to(overlay, {
          yPercent: -16,
          opacity: 0,
          duration: 0.45,
          ease: "power2.out",
          onComplete: () => overlay.classList.add("is-done"),
        });
      }
    } else {
      overlay.classList.add("is-done");
    }
  };

  window.addEventListener("wheel", reveal, { once: true, passive: false });
  window.addEventListener("touchmove", reveal, { once: true, passive: true });
  overlay.addEventListener("click", reveal, { once: true });
}

function setupNavbarScrollState() {
  const nav = document.getElementById("siteNav");
  if (!nav) return;
  const sync = () => {
    nav.classList.toggle("site-nav--scrolled", window.scrollY > 36);
  };
  window.addEventListener("scroll", sync, { passive: true });
  sync();
}

/**
 * Tracks pointer position inside .footer-wordmark using rAF throttling to update
 * --mx and --my CSS custom properties for the radial gold-to-caramel spotlight.
 */
function setupFooterWordmarkSpotlight() {
  const wordmark = document.getElementById("footerWordmark");
  if (!wordmark || !window.matchMedia("(hover: hover)").matches) return;

  let rafPending = false;
  let lastX = 0;
  let lastY = 0;

  wordmark.addEventListener("pointermove", (e) => {
    const rect = wordmark.getBoundingClientRect();
    lastX = e.clientX - rect.left;
    lastY = e.clientY - rect.top;
    if (rafPending) return;
    rafPending = true;
    requestAnimationFrame(() => {
      wordmark.style.setProperty("--mx", `${lastX}px`);
      wordmark.style.setProperty("--my", `${lastY}px`);
      rafPending = false;
    });
  });
}

function setupCustomCursorAndMicroFX() {
  // Button click ripple across all .btn elements
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn");
    if (!btn || prefersReducedMotion()) return;
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const ripple = document.createElement("span");
    ripple.className = "btn-ripple";
    ripple.style.width = `${size}px`;
    ripple.style.height = `${size}px`;
    ripple.style.left = `${e.clientX - rect.left - size / 2}px`;
    ripple.style.top = `${e.clientY - rect.top - size / 2}px`;
    btn.appendChild(ripple);
    window.setTimeout(() => ripple.remove(), 600);
  });

  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches || prefersReducedMotion()) {
    return;
  }

  // Subtle custom cursor ring (desktop fine pointer only)
  const ring = document.getElementById("cursorRing");
  if (ring) {
    let rx = -100;
    let ry = -100;
    let cursorRaf = false;

    window.addEventListener(
      "pointermove",
      (e) => {
        rx = e.clientX - ring.offsetWidth / 2;
        ry = e.clientY - ring.offsetHeight / 2;
        if (cursorRaf) return;
        cursorRaf = true;
        requestAnimationFrame(() => {
          ring.style.transform = `translate3d(${rx}px, ${ry}px, 0)`;
          cursorRaf = false;
        });
      },
      { passive: true }
    );

    document.addEventListener("pointerover", (e) => {
      if (e.target.closest("a, button, summary, input, select")) {
        ring.classList.add("is-hover");
      }
    });
    document.addEventListener("pointerout", (e) => {
      if (e.target.closest("a, button, summary, input, select")) {
        ring.classList.remove("is-hover");
      }
    });
  }

  // Gentle magnetic nudge on hero/primary CTAs
  document.querySelectorAll("[data-magnetic]").forEach((el) => {
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      const dx = (e.clientX - r.left - r.width / 2) * 0.16;
      const dy = (e.clientY - r.top - r.height / 2) * 0.16;
      el.style.transform = `translate3d(${dx}px, ${dy}px, 0)`;
    });
    el.addEventListener("pointerleave", () => {
      el.style.transform = "";
    });
  });
}

function setupShopCardTiltAndCarousel() {
  const isHoverDesktop = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  if (isHoverDesktop && !prefersReducedMotion()) {
    document.querySelectorAll("[data-tilt-card]").forEach((card) => {
      const pack = card.querySelector(".pack-photo, .pack-svg");
      if (!pack) return;
      card.addEventListener("pointermove", (e) => {
        const r = card.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width - 0.5;
        const ny = (e.clientY - r.top) / r.height - 0.5;
        pack.style.transform = `perspective(700px) rotateY(${nx * 10}deg) rotateX(${-ny * 8}deg) scale(1.03)`;
      });
      card.addEventListener("pointerleave", () => {
        pack.style.transform = "";
      });
    });
  }

  // Mobile horizontal snap-carousel active card scaling (1.0 center vs 0.92 side)
  document.querySelectorAll(".shop-editorial-grid").forEach((carousel) => {
    const cards = Array.from(carousel.querySelectorAll(".shop-card"));
    if (!cards.length) return;

    const markCenteredCard = () => {
      if (window.innerWidth >= 768) {
        cards.forEach((c) => c.classList.add("is-snap-active"));
        return;
      }
      const mid = carousel.scrollLeft + carousel.clientWidth / 2;
      let bestCard = cards[0];
      let bestDist = Infinity;
      for (const c of cards) {
        const center = c.offsetLeft + c.offsetWidth / 2;
        const d = Math.abs(center - mid);
        if (d < bestDist) {
          bestDist = d;
          bestCard = c;
        }
      }
      cards.forEach((c) => c.classList.toggle("is-snap-active", c === bestCard));
    };

    carousel.addEventListener("scroll", () => requestAnimationFrame(markCenteredCard), { passive: true });
    window.addEventListener("resize", markCenteredCard, { passive: true });
    markCenteredCard();
  });
}

function setupCountUpNumbers() {
  document.querySelectorAll("[data-countup]").forEach((el) => {
    const raw = el.getAttribute("data-countup");
    const target = Number(raw);
    if (Number.isNaN(target) || prefersReducedMotion()) return;
    const isFloat = raw.includes(".");
    const start = performance.now();
    const duration = 650;

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const val = target * (1 - Math.pow(1 - t, 3));
      el.textContent = isFloat ? val.toFixed(1) : String(Math.round(val));
      if (t < 1) requestAnimationFrame(tick);
      else el.textContent = raw;
    };
    requestAnimationFrame(tick);
  });
}

function setupGSAPAndLenis() {
  if (prefersReducedMotion()) return;

  let lenis = null;
  if (window.Lenis) {
    // Crisp wheel smoothing without scroll-fighting (html native smooth scroll disabled)
    lenis = new window.Lenis({ lerp: 0.14, smoothWheel: true, wheelMultiplier: 1 });
    if (window.gsap && window.ScrollTrigger) {
      window.gsap.registerPlugin(window.ScrollTrigger);
      lenis.on("scroll", window.ScrollTrigger.update);
      window.gsap.ticker.add((time) => lenis.raf(time * 1000));
      window.gsap.ticker.lagSmoothing(0);
    } else {
      const raf = (time) => {
        lenis.raf(time);
        requestAnimationFrame(raf);
      };
      requestAnimationFrame(raf);
    }
  }

  if (!window.gsap) return;
  const gsap = window.gsap;

  // Hero line mask entrance
  const heroLines = document.querySelectorAll(".hero-line-mask > *");
  if (heroLines.length) {
    gsap.from(heroLines, {
      yPercent: 110,
      opacity: 0,
      duration: 0.72,
      stagger: 0.09,
      ease: "power3.out",
      clearProps: "transform",
    });
  }

  // Velocity-reactive marquee track
  const track = document.getElementById("marqueeTrack");
  if (track) {
    const marqueeTween = gsap.to(track, {
      xPercent: -50,
      repeat: -1,
      duration: 24,
      ease: "none",
    });
    if (lenis) {
      lenis.on("scroll", ({ velocity }) => {
        const boost = Math.min(3.2, 1 + Math.abs(velocity || 0) * 0.08);
        gsap.to(marqueeTween, { timeScale: boost, duration: 0.25, overwrite: true });
      });
    }
  }

  if (!window.ScrollTrigger) return;
  const ScrollTrigger = window.ScrollTrigger;

  // Parallax coffee beans (transform only)
  document.querySelectorAll(".parallax-bean[data-speed]").forEach((bean) => {
    const speed = Number(bean.getAttribute("data-speed") || 30);
    gsap.to(bean, {
      y: -speed,
      rotation: speed * 0.6,
      ease: "none",
      scrollTrigger: {
        trigger: ".hero-wrap",
        start: "top top",
        end: "bottom top",
        scrub: true,
      },
    });
  });

  // Scroll-reveal staggered sections
  gsap.utils.toArray("[data-reveal]").forEach((el) => {
    gsap.from(el, {
      y: 26,
      opacity: 0,
      duration: 0.55,
      ease: "power2.out",
      clearProps: "transform",
      scrollTrigger: { trigger: el, start: "top 88%", once: true },
    });
  });

  // CSS-sticky "From Bean to Bottle" 4-stage visual morph without hijacking page scroll
  const storyBand = document.getElementById("brewStoryBand");
  const morphSvg = document.getElementById("brewMorphSvg");
  const steps = Array.from(document.querySelectorAll(".brew-stage-step"));

  if (storyBand && morphSvg && steps.length) {
    const activateStage = (idx) => {
      steps.forEach((s, i) => s.classList.toggle("is-active", i === idx));
      morphSvg.querySelectorAll("[data-morph-stage]").forEach((g) => {
        const stageMatch = Number(g.getAttribute("data-morph-stage")) === idx;
        gsap.to(g, {
          opacity: stageMatch ? 1 : 0,
          scale: stageMatch ? 1 : 0.88,
          transformOrigin: "50% 50%",
          duration: 0.35,
          overwrite: true,
        });
      });
    };

    activateStage(0);

    steps.forEach((step, idx) => {
      ScrollTrigger.create({
        trigger: step,
        start: "top 64%",
        end: "bottom 36%",
        onEnter: () => activateStage(idx),
        onEnterBack: () => activateStage(idx),
      });
      // Allow tapping or clicking a step card to preview its stage directly
      step.addEventListener("click", () => activateStage(idx));
    });
  }
}

document.addEventListener("db:page-ready", () => {
  setupHeroVideoDataSaver();
  setupSlicedIntro();
  setupNavbarScrollState();
  setupFooterWordmarkSpotlight();
  setupCustomCursorAndMicroFX();
  setupShopCardTiltAndCarousel();
  setupCountUpNumbers();
  setupGSAPAndLenis();
});

document.addEventListener("db:shop-rendered", () => {
  setupShopCardTiltAndCarousel();
});
