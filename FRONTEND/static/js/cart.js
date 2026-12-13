/**
 * Purpose & Role: Client-side Cart state (localStorage), slide-over Cart Drawer,
 * ₹499 free-delivery progress bar, navbar badge bounce, and GPU fly-to-cart
 * thumbnail animation.
 */

import { renderPackSVG, escapeHtml } from "./packs.js";

const CART_STORAGE_KEY = "db_cart_v1";
export const FREE_DELIVERY_THRESHOLD = 499;
export const STANDARD_DELIVERY_FEE = 49;

let productLookup = new Map();

export function readCart() {
  try {
    const raw = localStorage.getItem(CART_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed)
      ? parsed.filter((item) => item && typeof item.id === "string" && Number(item.qty) > 0)
      : [];
  } catch {
    return [];
  }
}

export function writeCart(items) {
  localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(items));
  updateCartUI();
}

export function clearCart() {
  localStorage.removeItem(CART_STORAGE_KEY);
  updateCartUI();
}

export function getCartDetails(lookup = productLookup) {
  const raw = readCart();
  const detailed = [];
  let subtotal = 0;
  let totalCount = 0;

  for (const entry of raw) {
    const prod = lookup.get(entry.id);
    if (!prod) continue;
    const qty = Math.max(1, Math.min(20, Number(entry.qty) || 1));
    const lineTotal = prod.price * qty;
    subtotal += lineTotal;
    totalCount += qty;
    detailed.push({ product: prod, qty, lineTotal });
  }

  const deliveryFee =
    subtotal === 0 || subtotal >= FREE_DELIVERY_THRESHOLD ? 0 : STANDARD_DELIVERY_FEE;
  const remainingForFree = Math.max(0, FREE_DELIVERY_THRESHOLD - subtotal);
  const progressPct =
    subtotal >= FREE_DELIVERY_THRESHOLD
      ? 100
      : Math.min(100, Math.round((subtotal / FREE_DELIVERY_THRESHOLD) * 100));

  return {
    items: detailed,
    totalCount,
    subtotal,
    deliveryFee,
    total: subtotal + deliveryFee,
    remainingForFree,
    progressPct,
  };
}

function triggerBadgeBounce() {
  const badge = document.getElementById("cartCountBadge");
  if (!badge) return;
  badge.classList.remove("is-bump");
  // Force reflow so rapid consecutive adds still replay the keyframe bounce
  void badge.offsetWidth;
  badge.classList.add("is-bump");
}

/**
 * Animates a miniature SVG pack from the clicked card/button to the top-right
 * cart icon using a fixed-position clone (transform + opacity only for 60fps).
 */
function flyToCartAnimation(sourceEl, product) {
  const cartBtn = document.getElementById("openCartBtn");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!sourceEl || !cartBtn || reduced || !product) return;

  const startRect = sourceEl.getBoundingClientRect();
  const targetRect = cartBtn.getBoundingClientRect();
  if (startRect.width === 0 || targetRect.width === 0) return;

  const clone = document.createElement("div");
  clone.className = "fly-clone";
  clone.style.left = `${startRect.left + startRect.width / 2 - 28}px`;
  clone.style.top = `${startRect.top + startRect.height / 2 - 34}px`;
  clone.style.width = "56px";
  clone.style.height = "68px";
  clone.innerHTML = renderPackSVG(product);
  document.body.appendChild(clone);

  const dx = targetRect.left + targetRect.width / 2 - (startRect.left + startRect.width / 2);
  const dy = targetRect.top + targetRect.height / 2 - (startRect.top + startRect.height / 2);

  requestAnimationFrame(() => {
    clone.style.transform = `translate3d(${dx}px, ${dy}px, 0) scale(0.28) rotate(10deg)`;
    clone.style.opacity = "0.15";
  });

  window.setTimeout(() => clone.remove(), 650);
}

export function addToCart(productId, qty = 1, sourceEl = null) {
  const items = readCart();
  const existing = items.find((i) => i.id === productId);
  if (existing) {
    existing.qty = Math.min(20, existing.qty + qty);
  } else {
    items.push({ id: productId, qty: Math.min(20, Math.max(1, qty)) });
  }
  writeCart(items);
  triggerBadgeBounce();
  flyToCartAnimation(sourceEl, productLookup.get(productId));
}

export function updateCartQty(productId, delta) {
  const items = readCart();
  const next = [];
  for (const item of items) {
    if (item.id === productId) {
      const updated = item.qty + delta;
      if (updated > 0) next.push({ id: item.id, qty: Math.min(20, updated) });
    } else {
      next.push(item);
    }
  }
  writeCart(next);
}

export function removeFromCart(productId) {
  const next = readCart().filter((i) => i.id !== productId);
  writeCart(next);
}

export function openCartDrawer() {
  const backdrop = document.getElementById("cartBackdrop");
  if (!backdrop) return;
  backdrop.classList.add("is-open");
  backdrop.setAttribute("aria-hidden", "false");
  const closeBtn = backdrop.querySelector("[data-cart-close]");
  if (closeBtn) closeBtn.focus();
}

export function closeCartDrawer() {
  const backdrop = document.getElementById("cartBackdrop");
  if (!backdrop) return;
  backdrop.classList.remove("is-open");
  backdrop.setAttribute("aria-hidden", "true");
}

export function updateCartUI() {
  const summary = getCartDetails();

  const badge = document.getElementById("cartCountBadge");
  if (badge) {
    badge.textContent = String(summary.totalCount);
  }

  const progressText = document.getElementById("cartProgressText");
  const progressFill = document.getElementById("cartProgressFill");
  if (progressText && progressFill) {
    progressFill.style.width = `${summary.progressPct}%`;
    progressText.textContent =
      summary.subtotal === 0
        ? `Add ₹${FREE_DELIVERY_THRESHOLD} of coffee for free delivery.`
        : summary.remainingForFree === 0
          ? "Free delivery unlocked on this order."
          : `Add ₹${summary.remainingForFree} more to unlock free delivery.`;
  }

  const itemsHost = document.getElementById("cartDrawerItems");
  const subtotalEl = document.getElementById("cartDrawerSubtotal");
  const checkoutLink = document.getElementById("cartDrawerCheckout");

  if (subtotalEl) {
    subtotalEl.textContent = `₹${summary.subtotal}`;
  }
  if (checkoutLink) {
    checkoutLink.style.display = summary.items.length ? "inline-flex" : "none";
  }

  if (itemsHost) {
    if (!summary.items.length) {
      itemsHost.innerHTML = `
        <div style="text-align:center; padding: 36px 12px; color: var(--muted-mocha);">
          <p style="font-weight:600; color: var(--text-roast); margin-bottom:6px;">Your brew bag is empty</p>
          <p style="font-size: var(--text-sm); margin-bottom:16px;">Pick a slow-steeped cold brew, roast tin, or instant jar to begin.</p>
          <a href="/shop" class="btn btn-primary">Explore Coffees</a>
        </div>
      `;
    } else {
      itemsHost.innerHTML = summary.items
        .map(
          ({ product, qty, lineTotal }) => `
        <div class="cart-row">
          <div class="cart-row__thumb">${renderPackSVG(product)}</div>
          <div>
            <a href="/product?product=${encodeURIComponent(product.id)}" style="font-weight:600; font-size:0.9rem; display:block;">
              ${escapeHtml(product.name)}
            </a>
            <div style="font-size:0.8rem; color: var(--muted-mocha);">₹${product.price} each</div>
            <div class="qty-box" aria-label="Quantity for ${escapeHtml(product.shortName || product.name)}">
              <button type="button" data-cart-dec="${escapeHtml(product.id)}" aria-label="Decrease quantity">-</button>
              <span>${qty}</span>
              <button type="button" data-cart-inc="${escapeHtml(product.id)}" aria-label="Increase quantity">+</button>
            </div>
          </div>
          <div style="text-align:right; display:flex; flex-direction:column; align-items:flex-end; gap:8px;">
            <strong style="font-family:var(--font-mono); font-size:0.88rem;">₹${lineTotal}</strong>
            <button type="button" data-cart-del="${escapeHtml(product.id)}" style="border:0; background:transparent; color:var(--sale-red); font-size:0.75rem; font-weight:600; min-height:32px;">Remove</button>
          </div>
        </div>
      `
        )
        .join("");
    }
  }

  document.dispatchEvent(new CustomEvent("db:cart-updated", { detail: summary }));
}

export function initCart(products) {
  productLookup = new Map(products.map((p) => [p.id, p]));

  const openBtn = document.getElementById("openCartBtn");
  const backdrop = document.getElementById("cartBackdrop");

  if (openBtn) {
    openBtn.addEventListener("click", openCartDrawer);
  }

  if (backdrop) {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop || e.target.closest("[data-cart-close]")) {
        closeCartDrawer();
        return;
      }
      const dec = e.target.closest("[data-cart-dec]");
      if (dec) {
        updateCartQty(dec.getAttribute("data-cart-dec"), -1);
        return;
      }
      const inc = e.target.closest("[data-cart-inc]");
      if (inc) {
        updateCartQty(inc.getAttribute("data-cart-inc"), 1);
        return;
      }
      const del = e.target.closest("[data-cart-del]");
      if (del) {
        removeFromCart(del.getAttribute("data-cart-del"));
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && backdrop.classList.contains("is-open")) {
        closeCartDrawer();
      }
    });
  }

  updateCartUI();
}
