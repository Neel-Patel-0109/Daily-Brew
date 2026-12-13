/**
 * Purpose & Role: Controls Daily Brew's JSON-driven promotional offer banner.
 * Evaluates active window in India Standard Time (+05:30) and supports a
 * ?today=YYYY-MM-DD query override for instant QA/demo testing.
 */

const DISMISS_KEY = "db_offer_dismissed_v1";

function syncBannerOffsetVar(bannerEl) {
  const height = bannerEl && !bannerEl.hidden ? Math.ceil(bannerEl.getBoundingClientRect().height) : 0;
  document.documentElement.style.setProperty("--banner-h", `${height}px`);
}

function resolveEvaluationTimeMs(params) {
  const todayParam = params.get("today");
  if (todayParam && /^\d{4}-\d{2}-\d{2}$/.test(todayParam.trim())) {
    // Evaluate ?today= at noon IST (+05:30) so boundary dates behave consistently worldwide
    const parsed = Date.parse(`${todayParam.trim()}T12:00:00+05:30`);
    if (!Number.isNaN(parsed)) {
      return parsed;
    }
  }
  return Date.now();
}

export async function initOfferBanner() {
  const bannerEl = document.getElementById("offerBanner");
  if (!bannerEl) return;

  const params = new URLSearchParams(window.location.search);
  const hasTodayOverride = params.has("today");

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
    const nowMs = resolveEvaluationTimeMs(params);

    const isValidConfig =
      cfg &&
      cfg.enabled === true &&
      typeof cfg.text === "string" &&
      cfg.text.trim().length > 0 &&
      !Number.isNaN(startMs) &&
      !Number.isNaN(endMs);

    const isInWindow = isValidConfig && nowMs >= startMs && nowMs < endMs;
    const isDismissed =
      !hasTodayOverride && sessionStorage.getItem(DISMISS_KEY) === String(cfg.code || "active");

    if (!isInWindow || isDismissed) {
      bannerEl.hidden = true;
      syncBannerOffsetVar(bannerEl);
      return;
    }

    const textSlot = bannerEl.querySelector("[data-banner-text]");
    const codeSlot = bannerEl.querySelector("[data-banner-code]");
    const closeBtn = bannerEl.querySelector("[data-banner-close]");

    if (textSlot) textSlot.textContent = cfg.text;
    if (codeSlot) {
      if (cfg.code) {
        codeSlot.textContent = cfg.code;
        codeSlot.hidden = false;
      } else {
        codeSlot.hidden = true;
      }
    }

    bannerEl.hidden = false;
    syncBannerOffsetVar(bannerEl);

    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        sessionStorage.setItem(DISMISS_KEY, String(cfg.code || "active"));
        bannerEl.hidden = true;
        syncBannerOffsetVar(bannerEl);
      });
    }

    window.addEventListener("resize", () => syncBannerOffsetVar(bannerEl), { passive: true });
  } catch (err) {
    console.warn("Offer banner unavailable:", err);
    bannerEl.hidden = true;
    syncBannerOffsetVar(bannerEl);
  }
}
