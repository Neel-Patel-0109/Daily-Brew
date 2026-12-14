/**
 * Purpose & Role: Controls Daily Brew's JSON-driven promotional offer banner.
 * Evaluates active window in India Standard Time (+05:30), renders a live
 * countdown timer (days, hours, minutes, seconds) synced to endDate across page
 * refreshes, automatically hides before startDate or once the countdown reaches 0,
 * and supports ?today=YYYY-MM-DD (or ?now=ISO) query overrides for QA testing.
 */

let countdownTimerId = null;

function syncBannerOffsetVar(bannerEl) {
  const height = bannerEl && !bannerEl.hidden ? Math.ceil(bannerEl.getBoundingClientRect().height) : 0;
  document.documentElement.style.setProperty("--banner-h", `${height}px`);
}

function resolveEvaluationTimeMs(params) {
  const nowParam = params.get("now");
  if (nowParam) {
    const parsedNow = Date.parse(nowParam.trim());
    if (!Number.isNaN(parsedNow)) {
      return { baseMs: parsedNow, hasOverride: true };
    }
  }

  const todayParam = params.get("today");
  if (todayParam && /^\d{4}-\d{2}-\d{2}$/.test(todayParam.trim())) {
    // Evaluate ?today= at noon IST (+05:30) so boundary dates behave consistently worldwide
    const parsed = Date.parse(`${todayParam.trim()}T12:00:00+05:30`);
    if (!Number.isNaN(parsed)) {
      return { baseMs: parsed, hasOverride: true };
    }
  }

  return { baseMs: Date.now(), hasOverride: false };
}

function formatCountdown(remainingMs) {
  const totalSeconds = Math.max(0, Math.floor(remainingMs / 1000));
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return `Ends in ${days}d ${pad(hours)}h ${pad(minutes)}m ${pad(seconds)}s`;
}

export async function initOfferBanner() {
  const bannerEl = document.getElementById("offerBanner");
  if (!bannerEl) return;

  if (countdownTimerId !== null) {
    window.clearInterval(countdownTimerId);
    countdownTimerId = null;
  }

  const params = new URLSearchParams(window.location.search);

  try {
    const res = await fetch("/data/config/offer.json", { cache: "no-store" });
    if (!res.ok) {
      bannerEl.hidden = true;
      syncBannerOffsetVar(bannerEl);
      return;
    }

    const cfg = await res.json();
    const startMs = Date.parse(cfg.startDate);
    const endMs = Date.parse(cfg.endDate);
    const { baseMs, hasOverride } = resolveEvaluationTimeMs(params);
    const anchorRealMs = Date.now();

    const getEvalNowMs = () => (hasOverride ? baseMs + (Date.now() - anchorRealMs) : Date.now());

    const isValidConfig =
      cfg &&
      cfg.enabled === true &&
      typeof cfg.text === "string" &&
      cfg.text.trim().length > 0 &&
      !Number.isNaN(startMs) &&
      !Number.isNaN(endMs) &&
      endMs > startMs;

    const initialNowMs = getEvalNowMs();
    if (!isValidConfig || initialNowMs < startMs || initialNowMs >= endMs) {
      bannerEl.hidden = true;
      syncBannerOffsetVar(bannerEl);
      return;
    }

    const textSlot = bannerEl.querySelector("[data-banner-text]");
    const codeSlot = bannerEl.querySelector("[data-banner-code]");
    const timerSlot = bannerEl.querySelector("[data-banner-timer]");

    if (textSlot) textSlot.textContent = cfg.text;
    if (codeSlot) {
      if (cfg.code) {
        codeSlot.textContent = cfg.code;
        codeSlot.hidden = false;
      } else {
        codeSlot.hidden = true;
      }
    }

    const updateTimer = () => {
      const remainingMs = endMs - getEvalNowMs();
      if (remainingMs <= 0) {
        if (countdownTimerId !== null) {
          window.clearInterval(countdownTimerId);
          countdownTimerId = null;
        }
        bannerEl.hidden = true;
        syncBannerOffsetVar(bannerEl);
        return false;
      }
      if (timerSlot) {
        timerSlot.textContent = formatCountdown(remainingMs);
      }
      return true;
    };

    bannerEl.hidden = false;
    if (updateTimer()) {
      syncBannerOffsetVar(bannerEl);
      countdownTimerId = window.setInterval(updateTimer, 1000);
    }

    window.addEventListener("resize", () => syncBannerOffsetVar(bannerEl), { passive: true });
  } catch (err) {
    console.warn("Offer banner unavailable:", err);
    bannerEl.hidden = true;
    syncBannerOffsetVar(bannerEl);
  }
}
