/**
 * Purpose & Role: Product visual renderer for Daily Brew.
 * Uses crisp natural studio WebP product photographs (/assets/products/*.webp)
 * when available, with an inline SVG packaging fallback.
 */

export function renderPackSVG(product, extraClass = "") {
  if (product && product.image) {
    return `<img class="pack-photo ${escapeHtml(extraClass)}" src="${escapeHtml(product.image)}" alt="${escapeHtml(product.name)}" loading="lazy" />`;
  }

  const colors = product.packColors || {};
  const body = colors.body || "#3E2723";
  const label = colors.label || "#FAF4EB";
  const cap = colors.cap || "#2B1B17";
  const accent = colors.accent || product.accent || "#C8793A";
  const shortTitle = escapeHtml(product.shortName || product.name || "Coffee");
  const sub = escapeHtml(product.subtitle || "");

  return `
    <svg class="pack-svg ${escapeHtml(extraClass)}" viewBox="0 0 220 280" role="img" aria-label="${escapeHtml(product.name)} pack illustration">
      <rect x="92" y="20" width="36" height="18" rx="4" fill="${cap}"/>
      <path d="M94 38 L126 38 L132 68 Q162 84 162 114 L162 238 Q162 254 144 254 L76 254 Q58 254 58 238 L58 114 Q58 84 88 68 Z" fill="${body}"/>
      <rect x="64" y="114" width="92" height="108" rx="8" fill="${label}"/>
      <rect x="64" y="160" width="92" height="7" fill="${accent}"/>
      <text x="110" y="140" text-anchor="middle" font-family="Cormorant Garamond, Georgia, serif" font-weight="700" font-size="13.5" letter-spacing="0.8" fill="#2B1B17">DAILY BREW</text>
      <text x="110" y="155" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-weight="700" font-size="8" fill="#3E2723">${shortTitle}</text>
      <text x="110" y="196" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="7.5" fill="#66564C">${sub}</text>
    </svg>
  `;
}

export function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
