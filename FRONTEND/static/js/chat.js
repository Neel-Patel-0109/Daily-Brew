/**
 * Purpose & Role: Bottom-left floating Brew Buddy AI chatbot widget present on
 * every Daily Brew storefront page. Supports responsive expand/collapse across phone,
 * tablet, and desktop, safe Markdown formatting (no raw ** markers), and shows
 * response time beneath bot replies.
 */

import { escapeHtml } from "./packs.js";

let currentMode = "improved";
let isSending = false;

function formatInlineMarkdown(escapedLine) {
  return escapedLine
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+?)`/g, "<code>$1</code>")
    .replace(/(^|\s)\*([^*]+?)\*(?=\s|[.,!?:;]|$)/g, "$1<em>$2</em>");
}

/**
 * Safely converts plain/Markdown LLM replies into structured HTML paragraphs and lists
 * after HTML-escaping all text to prevent XSS injection.
 */
function formatChatMarkdown(rawText) {
  const safe = escapeHtml(rawText || "").replace(/\r\n/g, "\n");
  const lines = safe.split("\n");
  const html = [];
  let listType = null; // "ul" | "ol" | null

  const closeList = () => {
    if (listType) {
      html.push(`</${listType}>`);
      listType = null;
    }
  };

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      closeList();
      continue;
    }

    const bulletMatch = trimmed.match(/^(?:[-*•])\s+(.+)$/);
    const numMatch = trimmed.match(/^\d+\.\s+(.+)$/);

    if (bulletMatch) {
      if (listType !== "ul") {
        closeList();
        listType = "ul";
        html.push("<ul>");
      }
      html.push(`<li>${formatInlineMarkdown(bulletMatch[1])}</li>`);
    } else if (numMatch) {
      if (listType !== "ol") {
        closeList();
        listType = "ol";
        html.push("<ol>");
      }
      html.push(`<li>${formatInlineMarkdown(numMatch[1])}</li>`);
    } else {
      closeList();
      const headingMatch = trimmed.match(/^#{1,4}\s+(.+)$/);
      if (headingMatch) {
        html.push(`<p><strong>${formatInlineMarkdown(headingMatch[1])}</strong></p>`);
      } else {
        html.push(`<p>${formatInlineMarkdown(trimmed)}</p>`);
      }
    }
  }
  closeList();
  return html.join("") || `<p>${safe}</p>`;
}

function appendMessage(container, { sender, text, debug }) {
  const bubble = document.createElement("div");
  bubble.className = `chat-msg ${sender === "user" ? "chat-msg--user" : "chat-msg--bot"}`;

  if (sender === "bot") {
    const rich = document.createElement("div");
    rich.className = "chat-rich-text";
    rich.innerHTML = formatChatMarkdown(text);
    bubble.appendChild(rich);

    if (debug && typeof debug.latency_s !== "undefined") {
      const strip = document.createElement("div");
      strip.className = "chat-debug-strip";
      strip.innerHTML = `<span>Response time: ${Number(debug.latency_s || 0).toFixed(2)}s</span>`;
      bubble.appendChild(strip);
    }
  } else {
    const textNode = document.createElement("div");
    textNode.textContent = text;
    bubble.appendChild(textNode);
  }

  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

function appendLoader(container) {
  const wrap = document.createElement("div");
  wrap.className = "chat-msg chat-msg--bot";
  wrap.innerHTML = `
    <div class="coffee-drip-loader" aria-label="Brew Buddy is thinking">
      <span></span><span></span><span></span>
      <em>Steeping answer...</em>
    </div>
  `;
  container.appendChild(wrap);
  container.scrollTop = container.scrollHeight;
  return wrap;
}

async function sendChatMessage(messageText) {
  const messagesBox = document.getElementById("chatMessages");
  const inputEl = document.getElementById("chatInput");
  if (!messagesBox || !messageText.trim() || isSending) return;

  const cleanMsg = messageText.trim();
  isSending = true;
  if (inputEl) inputEl.value = "";

  appendMessage(messagesBox, { sender: "user", text: cleanMsg });
  const loaderEl = appendLoader(messagesBox);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: cleanMsg,
        market: "in",
        mode: currentMode,
      }),
    });

    const data = await res.json();
    loaderEl.remove();

    if (!res.ok) {
      appendMessage(messagesBox, {
        sender: "bot",
        text: data.detail || "Brew Buddy could not reach the coffee bar right now. Please try again.",
      });
      return;
    }

    appendMessage(messagesBox, {
      sender: "bot",
      text: data.reply || "Sorry, I did not catch that.",
      debug: data,
    });
  } catch (err) {
    loaderEl.remove();
    appendMessage(messagesBox, {
      sender: "bot",
      text: "Network connection interrupted. Please make sure the server is running.",
    });
    console.error("Chat API error:", err);
  } finally {
    isSending = false;
  }
}

export function openChatWithPrompt(promptText) {
  const panel = document.getElementById("chatPanel");
  const fab = document.getElementById("chatFab");
  const inputEl = document.getElementById("chatInput");
  if (!panel) return;

  panel.classList.add("is-open");
  if (fab) fab.setAttribute("aria-expanded", "true");

  if (inputEl) {
    inputEl.value = promptText || "";
    inputEl.focus();
  }
}

const EXPAND_SVG = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>`;
const SHRINK_SVG = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M10 14l-7 7"/></svg>`;

export function initChat() {
  const fab = document.getElementById("chatFab");
  const panel = document.getElementById("chatPanel");
  const expandBtn = document.getElementById("chatExpandBtn");
  const closeBtn = document.getElementById("chatCloseBtn");
  const form = document.getElementById("chatForm");
  const inputEl = document.getElementById("chatInput");
  const modeBtns = document.querySelectorAll(".chat-mode-toggle button[data-mode]");
  const messagesBox = document.getElementById("chatMessages");

  if (!fab || !panel) return;

  const setOpen = (shouldOpen) => {
    panel.classList.toggle("is-open", shouldOpen);
    fab.setAttribute("aria-expanded", String(shouldOpen));
    if (shouldOpen && inputEl) {
      inputEl.focus();
    }
  };

  fab.addEventListener("click", () => {
    setOpen(!panel.classList.contains("is-open"));
  });

  if (expandBtn) {
    expandBtn.addEventListener("click", () => {
      const expanded = panel.classList.toggle("is-expanded");
      expandBtn.setAttribute("aria-pressed", String(expanded));
      expandBtn.setAttribute("aria-label", expanded ? "Minimize chat window" : "Expand chat window");
      expandBtn.innerHTML = expanded ? SHRINK_SVG : EXPAND_SVG;
    });
  }

  if (closeBtn) {
    closeBtn.addEventListener("click", () => setOpen(false));
  }

  modeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      currentMode = btn.getAttribute("data-mode") || "improved";
      modeBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-pressed", String(active));
      });
    });
  });

  if (form && inputEl) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      sendChatMessage(inputEl.value);
    });
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.classList.contains("is-open")) {
      setOpen(false);
    }
  });

  if (messagesBox && messagesBox.children.length === 0) {
    appendMessage(messagesBox, {
      sender: "bot",
      text: "Hi! I am **Brew Buddy**. Ask me about cold brew storage, caffeine levels, brew ratios, or order tracking — use the expand button above anytime for a larger view.",
    });
  }
}
