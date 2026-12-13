/**
 * Purpose & Role: Demo-only localStorage customer session management and sliding
 * Sign In / Sign Up card behavior. Never stores raw passwords or real security state.
 */

const SESSION_KEY = "db_demo_session_v1";
const REGISTRY_KEY = "db_demo_accounts_v1";

export function getCurrentUser() {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function normalizePhone(raw) {
  return String(raw || "").replace(/\D/g, "");
}

function setCurrentUser(userObj) {
  localStorage.setItem(
    SESSION_KEY,
    JSON.stringify({
      name: userObj.name,
      email: userObj.email,
      phone: userObj.phone || "",
      signedInAt: new Date().toISOString(),
    })
  );
  syncAccountLinkLabel();
}

export function logoutUser() {
  localStorage.removeItem(SESSION_KEY);
  syncAccountLinkLabel();
}

function getDemoAccounts() {
  try {
    const raw = localStorage.getItem(REGISTRY_KEY);
    const list = raw ? JSON.parse(raw) : [];
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

export function syncAccountLinkLabel() {
  const link = document.getElementById("navAccountLink");
  if (!link) return;
  const user = getCurrentUser();
  link.setAttribute("title", user ? `Signed in as ${user.name}` : "Sign in or Sign up");
}

function safeRedirectTarget() {
  const params = new URLSearchParams(window.location.search);
  const raw = params.get("redirect") || "/shop";
  // Restrict redirect strictly to same-origin relative paths to avoid open redirects
  if (raw.startsWith("/") && !raw.startsWith("//")) return raw;
  return "/shop";
}

export function initAuthPage() {
  const splitCard = document.getElementById("authSplitCard");
  if (!splitCard) return;

  const sliderViewport = document.getElementById("authSliderViewport");
  const signedInState = document.getElementById("signedInCard");
  const switchToSignup = document.getElementById("switchToSignupBtn");
  const switchToSignin = document.getElementById("switchToSigninBtn");
  const signInForm = document.getElementById("signInForm");
  const signUpForm = document.getElementById("signUpForm");
  const signInMsg = document.getElementById("signInError");
  const signUpMsg = document.getElementById("signUpError");
  const visualEyebrow = document.getElementById("authVisualTag");
  const visualTitle = document.getElementById("authVisualTitle");

  function renderSignedInView() {
    const user = getCurrentUser();
    if (!user || !signedInState) return;
    signedInState.hidden = false;
    if (sliderViewport) sliderViewport.hidden = true;
    const nameSlot = signedInState.querySelector("[data-auth-name]");
    const emailSlot = signedInState.querySelector("[data-auth-email]");
    const phoneSlot = signedInState.querySelector("[data-auth-phone]");
    if (nameSlot) nameSlot.textContent = user.name;
    if (emailSlot) emailSlot.textContent = user.email;
    if (phoneSlot) phoneSlot.textContent = user.phone || "No mobile saved";
  }

  function showMode(mode) {
    const isSignup = mode === "signup";
    if (sliderViewport) sliderViewport.hidden = false;
    if (signedInState) signedInState.hidden = true;
    splitCard.classList.toggle("is-signup", isSignup);
    if (signInForm) signInForm.setAttribute("aria-hidden", String(isSignup));
    if (signUpForm) signUpForm.setAttribute("aria-hidden", String(!isSignup));
    if (visualEyebrow) {
      visualEyebrow.textContent = isSignup ? "Join Daily Brew" : "Welcome Back";
    }
    if (visualTitle) {
      visualTitle.textContent = isSignup
        ? "Create your Daily Brew account for faster checkout."
        : "Your next chilled bottle is two clicks away.";
    }
  }

  // Ensure both forms render completely blank until the customer types
  signInForm?.reset();
  signUpForm?.reset();

  if (getCurrentUser()) {
    renderSignedInView();
  } else {
    showMode("signin");
  }

  function clearFormErrors(form, msgEl) {
    if (msgEl) msgEl.textContent = "";
    form?.querySelectorAll(".has-error").forEach((el) => el.classList.remove("has-error"));
  }

  function flagFieldError(inputEl, msgEl, text) {
    if (inputEl) {
      inputEl.closest(".auth-field, .float-field")?.classList.add("has-error");
      inputEl.focus();
    }
    if (msgEl) msgEl.textContent = text;
  }

  [signInForm, signUpForm].forEach((form) => {
    form?.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("input", () => {
        inp.closest(".auth-field, .float-field")?.classList.remove("has-error");
        const err = form.querySelector(".auth-error-msg");
        if (err) err.textContent = "";
      });
    });
  });

  if (switchToSignup) {
    switchToSignup.addEventListener("click", () => {
      clearFormErrors(signInForm, signInMsg);
      showMode("signup");
    });
  }
  if (switchToSignin) {
    switchToSignin.addEventListener("click", () => {
      clearFormErrors(signUpForm, signUpMsg);
      showMode("signin");
    });
  }

  const signOutBtn = document.getElementById("demoSignOutBtn");
  if (signOutBtn) {
    signOutBtn.addEventListener("click", () => {
      logoutUser();
      if (signedInState) signedInState.hidden = true;
      showMode("signin");
    });
  }

  if (signInForm) {
    signInForm.addEventListener("submit", (e) => {
      e.preventDefault();
      clearFormErrors(signInForm, signInMsg);
      const email = signInForm.email.value.trim().toLowerCase();
      const phoneDigits = normalizePhone(signInForm.phone?.value);
      const pass = signInForm.password.value;

      if (!email || !email.includes("@")) {
        flagFieldError(signInForm.email, signInMsg, "Please enter a valid email address.");
        return;
      }
      if (phoneDigits.length < 10 || phoneDigits.length > 13) {
        flagFieldError(signInForm.phone, signInMsg, "Please enter a valid 10-digit mobile number.");
        return;
      }
      if (pass.length < 6) {
        flagFieldError(signInForm.password, signInMsg, "Password must be at least 6 characters (demo rule).");
        return;
      }

      const accounts = getDemoAccounts();
      const found = accounts.find((a) => a.email === email || (a.phone && a.phone === phoneDigits));
      const displayName = found ? found.name : email.split("@")[0];
      setCurrentUser({ name: displayName, email, phone: phoneDigits });
      window.location.href = safeRedirectTarget();
    });
  }

  if (signUpForm) {
    signUpForm.addEventListener("submit", (e) => {
      e.preventDefault();
      clearFormErrors(signUpForm, signUpMsg);
      const name = signUpForm.fullName.value.trim();
      const phoneDigits = normalizePhone(signUpForm.phone?.value);
      const email = signUpForm.email.value.trim().toLowerCase();
      const pass = signUpForm.password.value;

      if (name.length < 2) {
        flagFieldError(signUpForm.fullName, signUpMsg, "Please enter your full name (min 2 letters).");
        return;
      }
      if (phoneDigits.length < 10 || phoneDigits.length > 13) {
        flagFieldError(signUpForm.phone, signUpMsg, "Please enter a valid 10-digit mobile number.");
        return;
      }
      if (!email || !email.includes("@")) {
        flagFieldError(signUpForm.email, signUpMsg, "Please enter a valid email address.");
        return;
      }
      if (pass.length < 6) {
        flagFieldError(signUpForm.password, signUpMsg, "Choose a demo password of at least 6 characters.");
        return;
      }

      // Demo-only profile registry: never store plaintext password in localStorage
      const accounts = getDemoAccounts().filter((a) => a.email !== email);
      accounts.push({ name, email, phone: phoneDigits });
      localStorage.setItem(REGISTRY_KEY, JSON.stringify(accounts));

      setCurrentUser({ name, email, phone: phoneDigits });
      window.location.href = safeRedirectTarget();
    });
  }
}
