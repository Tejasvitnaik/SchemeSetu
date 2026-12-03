/**
 * SchemeSetu Frontend Controller
 * Handles bilingual EN/KN toggle, Supabase-backed Auth & cloud persistence
 * (with localStorage fallback when running in offline JSON mode), family profiles,
 * bookmarks, document checklists, and Flask API integration.
 */
(function () {
  "use strict";

  const STORAGE_KEYS = {
    LANG: "schemesetu_lang",
    ACTIVE_ID: "schemesetu_active_profile_id",
    FAMILY: "schemesetu_family_profiles",
    BOOKMARKS: "schemesetu_bookmarks",
    CHECKLISTS: "schemesetu_checklists",
  };

  const KARNATAKA_DISTRICTS = [
    "Bagalkot", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru Urban",
    "Bidar", "Chamarajanagar", "Chikkaballapur", "Chikkamagaluru", "Chitradurga",
    "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag", "Hassan", "Haveri",
    "Kalaburagi", "Kodagu", "Kolar", "Koppal", "Mandya", "Mysuru", "Raichur",
    "Ramanagara", "Shivamogga", "Tumakuru", "Udupi", "Uttara Kannada",
    "Vijayanagara", "Vijayapura", "Yadgir"
  ];

  const DEMO_PRESETS = {
    farmer: {
      profile_name: "Ramesh Gowda (Demo Farmer)",
      relation: "Self",
      beneficiary_category: "Farmer",
      age: 44,
      gender: "Male",
      state: "Karnataka",
      district: "Mandya",
      annual_income: 120000,
      occupation: "Small & Marginal Farmer",
      education_level: "Class 10 / SSLC",
      social_category: "General",
      disability_percentage: 0,
      owns_land: true,
      land_acres: 2.5,
      grows_notified_crop: true,
      is_bpl: true,
      is_income_tax_payer: false,
      is_govt_employee: false,
    },
    student: {
      profile_name: "Ananya K (Demo Student)",
      relation: "Daughter",
      beneficiary_category: "Student",
      age: 19,
      gender: "Female",
      state: "Karnataka",
      district: "Dharwad",
      annual_income: 180000,
      occupation: "Full-time Student",
      education_level: "Undergraduate",
      social_category: "OBC / Cat-1 / 2A / 2B / 3A / 3B",
      disability_percentage: 0,
      above_80_percentile: true,
      has_govt_hostel_seat: false,
      unemployed_months: null,
    },
    senior: {
      profile_name: "Shivamma (Demo Senior Citizen)",
      relation: "Mother",
      beneficiary_category: "Senior Citizen",
      age: 72,
      gender: "Female",
      state: "Karnataka",
      district: "Mysuru",
      annual_income: 18000,
      occupation: "Retired / Unorganized Agricultural Worker",
      education_level: "No Formal Schooling",
      social_category: "General",
      disability_percentage: 0,
      is_bpl: true,
      receives_govt_pension: false,
      uses_cghs_echs: false,
      is_ration_card_head: true,
      is_income_tax_payer: false,
      is_govt_employee: false,
    },
    incomplete: {
      profile_name: "Incomplete Profile (Demo)",
      relation: "Other",
      beneficiary_category: "Farmer",
      age: null,
      gender: null,
      state: "Karnataka",
      district: "Bengaluru Rural",
      annual_income: null,
      owns_land: null,
    },
  };

  const cloudState = {
    hydrated: false,
    profiles: [],
    activeId: null,
    bookmarks: [],
    checklists: {},
  };

  const pendingBookmarkOps = new Set();

  function showTransientNotice(message, isError = false) {
    let box = document.getElementById("globalToastNotice");
    if (!box) {
      box = document.createElement("div");
      box.id = "globalToastNotice";
      box.style.position = "fixed";
      box.style.right = "1rem";
      box.style.bottom = "1rem";
      box.style.zIndex = "9999";
      box.style.maxWidth = "380px";
      box.style.boxShadow = "0 10px 25px rgba(0, 0, 0, 0.14)";
      document.body.appendChild(box);
    }
    box.className = `notice-banner ${isError ? "notice-error" : ""}`;
    box.textContent = message;
    box.classList.remove("hidden");
    window.clearTimeout(box._hideTimer);
    box._hideTimer = window.setTimeout(() => {
      box.classList.add("hidden");
    }, 4000);
  }

  function isCloudAuthed() {
    return Boolean(window.SCHEMESETU_AUTH && window.SCHEMESETU_AUTH.authenticated);
  }

  function safeParseJSON(raw, fallback) {
    try {
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function escapeHtml(text) {
    if (text === null || text === undefined) return "";
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function getLang() {
    const saved = localStorage.getItem(STORAGE_KEYS.LANG);
    return saved === "kn" ? "kn" : "en";
  }

  function setLang(lang) {
    localStorage.setItem(STORAGE_KEYS.LANG, lang === "kn" ? "kn" : "en");
    applyLanguage();
    document.dispatchEvent(new CustomEvent("schemesetu:langchange", { detail: { lang: getLang() } }));
  }

  function t(key) {
    const lang = getLang();
    const dict = window.SCHEMESETU_I18N || {};
    return (dict[lang] && dict[lang][key]) || (dict.en && dict.en[key]) || key;
  }

  function applyLanguage() {
    const lang = getLang();
    document.documentElement.lang = lang === "kn" ? "kn" : "en";

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      el.textContent = t(key);
    });

    document.querySelectorAll("[data-lang-en]").forEach((el) => {
      const val = lang === "kn" ? el.getAttribute("data-lang-kn") : el.getAttribute("data-lang-en");
      if (val !== null) el.textContent = val;
    });

    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === lang);
    });
  }

  /* ===========================================================
   * STATE ABSTRACTION (SUPABASE CLOUD vs LOCAL FALLBACK)
   * =========================================================== */
  async function hydrateCloudState() {
    if (!isCloudAuthed()) {
      cloudState.hydrated = true;
      return;
    }
    try {
      const stateRes = await fetch("/api/user-state");
      if (stateRes.status === 401) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return;
      }
      if (stateRes.ok) {
        const data = await stateRes.json();
        cloudState.profiles = data.profiles || [];
        cloudState.bookmarks = data.scheme_ids || [];
        cloudState.checklists = data.checklists || {};
      }
      const savedActive = localStorage.getItem(STORAGE_KEYS.ACTIVE_ID);
      if (savedActive && cloudState.profiles.some((p) => p.id === savedActive)) {
        cloudState.activeId = savedActive;
      } else if (cloudState.profiles.length > 0) {
        cloudState.activeId = cloudState.profiles[0].id;
        localStorage.setItem(STORAGE_KEYS.ACTIVE_ID, cloudState.activeId);
      }
    } catch (_) {
      // Retain empty fallback gracefully
    }
    cloudState.hydrated = true;
    updateActiveMemberBadge();
    syncBookmarkButtons();
  }

  function defaultLocalFamilyState() {
    const defaultId = "member-self";
    return {
      activeId: defaultId,
      members: {
        [defaultId]: {
          id: defaultId,
          profile_name: "Self (Primary)",
          relation: "Self",
          beneficiary_category: null,
          state: "Karnataka",
        },
      },
    };
  }

  function getFamilyState() {
    if (isCloudAuthed()) {
      const members = {};
      cloudState.profiles.forEach((p) => {
        members[p.id] = p;
      });
      if (!Object.keys(members).length) {
        const fallback = {
          id: null,
          profile_name: (window.SCHEMESETU_AUTH.user && window.SCHEMESETU_AUTH.user.profile_name) || "Self (Primary)",
          relation: "Self",
          beneficiary_category: null,
          state: "Karnataka",
        };
        return { activeId: null, members: {}, emptyFallback: fallback };
      }
      const activeId =
        cloudState.activeId && members[cloudState.activeId]
          ? cloudState.activeId
          : cloudState.profiles[0].id;
      return { activeId, members };
    }

    const state = safeParseJSON(localStorage.getItem(STORAGE_KEYS.FAMILY), null);
    if (!state || !state.members || !Object.keys(state.members).length) {
      const initial = defaultLocalFamilyState();
      localStorage.setItem(STORAGE_KEYS.FAMILY, JSON.stringify(initial));
      return initial;
    }
    if (!state.activeId || !state.members[state.activeId]) {
      state.activeId = Object.keys(state.members)[0];
    }
    return state;
  }

  function saveLocalFamilyState(state) {
    localStorage.setItem(STORAGE_KEYS.FAMILY, JSON.stringify(state));
    updateActiveMemberBadge();
  }

  function getActiveMember() {
    const state = getFamilyState();
    if (state.emptyFallback) return state.emptyFallback;
    return state.members[state.activeId];
  }

  function setActiveMember(memberId) {
    if (isCloudAuthed()) {
      if (cloudState.profiles.some((p) => p.id === memberId)) {
        cloudState.activeId = memberId;
        localStorage.setItem(STORAGE_KEYS.ACTIVE_ID, memberId);
        updateActiveMemberBadge();
      }
      return;
    }
    const state = getFamilyState();
    if (state.members[memberId]) {
      state.activeId = memberId;
      saveLocalFamilyState(state);
    }
  }

  function updateActiveMemberBadge() {
    const badge = document.getElementById("activeMemberName");
    if (!badge) return;
    const member = getActiveMember();
    badge.textContent = (member && member.profile_name) || "Self";
  }

  function getBookmarks() {
    if (isCloudAuthed()) return cloudState.bookmarks;
    return safeParseJSON(localStorage.getItem(STORAGE_KEYS.BOOKMARKS), []);
  }

  function isBookmarked(schemeId) {
    return getBookmarks().includes(schemeId);
  }

  async function toggleBookmark(schemeId) {
    if (!schemeId || pendingBookmarkOps.has(schemeId)) {
      return isBookmarked(schemeId);
    }
    pendingBookmarkOps.add(schemeId);
    const matchingBtns = Array.from(document.querySelectorAll("[data-bookmark-id]")).filter(
      (b) => b.getAttribute("data-bookmark-id") === schemeId
    );
    matchingBtns.forEach((b) => {
      b.disabled = true;
    });

    try {
      if (isCloudAuthed()) {
        const res = await fetch("/api/saved-schemes/toggle", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ scheme_id: schemeId }),
        });
        if (res.status === 401) {
          window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
          return isBookmarked(schemeId);
        }
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          showTransientNotice(data.error || "Unable to save scheme right now. Please try again.", true);
          return isBookmarked(schemeId);
        }
        cloudState.bookmarks = Array.isArray(data.scheme_ids) ? data.scheme_ids : [];
        syncBookmarkButtons();
        return Boolean(data.saved);
      }

      const list = getBookmarks();
      const idx = list.indexOf(schemeId);
      if (idx >= 0) {
        list.splice(idx, 1);
      } else {
        list.push(schemeId);
      }
      localStorage.setItem(STORAGE_KEYS.BOOKMARKS, JSON.stringify(list));
      syncBookmarkButtons();
      return idx < 0;
    } catch (_) {
      showTransientNotice("Network error while saving scheme. Please try again.", true);
      return isBookmarked(schemeId);
    } finally {
      pendingBookmarkOps.delete(schemeId);
      matchingBtns.forEach((b) => {
        b.disabled = false;
      });
    }
  }

  function syncBookmarkButtons() {
    const bookmarks = getBookmarks();
    document.querySelectorAll("[data-bookmark-id]").forEach((btn) => {
      const id = btn.getAttribute("data-bookmark-id");
      const saved = bookmarks.includes(id);
      btn.classList.toggle("btn-primary", saved);
      btn.classList.toggle("btn-outline", !saved);
      btn.textContent = saved ? `★ ${t("bookmark_saved")}` : `☆ ${t("bookmark_save")}`;
    });
  }

  function getSchemeDocMap(memberId, schemeId) {
    if (!memberId) return {};
    if (isCloudAuthed()) {
      return (cloudState.checklists[memberId] && cloudState.checklists[memberId][schemeId]) || {};
    }
    const store = safeParseJSON(localStorage.getItem(STORAGE_KEYS.CHECKLISTS), {});
    return (store[memberId] && store[memberId][schemeId]) || {};
  }

  async function setSchemeDocChecked(memberId, schemeId, docKey, checked) {
    if (isCloudAuthed() && memberId) {
      if (!cloudState.checklists[memberId]) cloudState.checklists[memberId] = {};
      if (!cloudState.checklists[memberId][schemeId]) cloudState.checklists[memberId][schemeId] = {};
      cloudState.checklists[memberId][schemeId][docKey] = Boolean(checked);
      await fetch("/api/checklists", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          family_profile_id: memberId,
          scheme_id: schemeId,
          doc_key: docKey,
          is_available: Boolean(checked),
        }),
      });
      return;
    }

    const store = safeParseJSON(localStorage.getItem(STORAGE_KEYS.CHECKLISTS), {});
    if (!store[memberId]) store[memberId] = {};
    if (!store[memberId][schemeId]) store[memberId][schemeId] = {};
    store[memberId][schemeId][docKey] = Boolean(checked);
    localStorage.setItem(STORAGE_KEYS.CHECKLISTS, JSON.stringify(store));
  }

  function statusCssClass(status) {
    return "status-" + String(status || "").toLowerCase().replace(/[^a-z0-9]+/g, "-");
  }

  function statusLabel(status) {
    const lang = getLang();
    if (lang !== "kn") return status;
    const map = {
      "Likely Eligible": "ಅರ್ಹರಾಗುವ ಸಾಧ್ಯತೆ",
      "Potential Match": "ದೃಢೀಕರಣ ಅಗತ್ಯ",
      "Insufficient Information": "ಮಾಹಿತಿ ಅಪೂರ್ಣ",
      "Not Eligible": "ಅರ್ಹರಲ್ಲ",
    };
    return map[status] || status;
  }

  function populateDistrictSelect(selectEl) {
    if (!selectEl) return;
    KARNATAKA_DISTRICTS.forEach((d) => {
      const opt = document.createElement("option");
      opt.value = d;
      opt.textContent = d;
      selectEl.appendChild(opt);
    });
  }

  function renderFamilyBar(containerId, onSwitchCallback) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const state = getFamilyState();
    const members = Object.values(state.members);

    const tabsHtml = members.length
      ? members
          .map((m) => {
            const active = m.id === state.activeId ? "active" : "";
            const cat = m.beneficiary_category ? ` (${m.beneficiary_category})` : "";
            return `<button type="button" class="family-tab ${active}" data-member-id="${escapeHtml(m.id)}">${escapeHtml(m.profile_name)}${escapeHtml(cat)}</button>`;
          })
          .join("")
      : `<span style="font-size:0.86rem; color:var(--text-muted);">No saved family profile yet — fill the form below to save.</span>`;

    container.innerHTML = `
      <div class="family-tabs">
        <strong style="font-size:0.9rem;" data-i18n="family_profiles_label">${escapeHtml(t("family_profiles_label"))}</strong>
        ${tabsHtml}
      </div>
      <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
        <button type="button" class="btn btn-secondary btn-sm" id="${containerId}-add">${escapeHtml(t("add_family_member"))}</button>
        ${members.length > 1 ? `<button type="button" class="btn btn-danger-outline btn-sm" id="${containerId}-del">Remove Active</button>` : ""}
      </div>
    `;

    container.querySelectorAll("[data-member-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        setActiveMember(btn.getAttribute("data-member-id"));
        renderFamilyBar(containerId, onSwitchCallback);
        if (onSwitchCallback) onSwitchCallback();
      });
    });

    const addBtn = document.getElementById(`${containerId}-add`);
    if (addBtn) {
      addBtn.addEventListener("click", async () => {
        const name = window.prompt("Enter family member name (e.g., Mother, Son, Spouse):");
        if (!name || !name.trim()) return;

        if (isCloudAuthed()) {
          const res = await fetch("/api/family-profiles", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              profile: {
                profile_name: name.trim(),
                relation: "Family Member",
                state: "Karnataka",
              },
            }),
          });
          if (res.ok) {
            const data = await res.json();
            cloudState.profiles.push(data.profile);
            setActiveMember(data.profile.id);
          }
        } else {
          const newId = "member-" + Date.now();
          const fresh = getFamilyState();
          fresh.members[newId] = {
            id: newId,
            profile_name: name.trim(),
            relation: "Family Member",
            beneficiary_category: null,
            state: "Karnataka",
          };
          fresh.activeId = newId;
          saveLocalFamilyState(fresh);
        }

        renderFamilyBar(containerId, onSwitchCallback);
        if (onSwitchCallback) onSwitchCallback();
      });
    }

    const delBtn = document.getElementById(`${containerId}-del`);
    if (delBtn) {
      delBtn.addEventListener("click", async () => {
        if (isCloudAuthed()) {
          if (cloudState.profiles.length <= 1 || !cloudState.activeId) return;
          const delId = cloudState.activeId;
          const res = await fetch(`/api/family-profiles/${encodeURIComponent(delId)}`, {
            method: "DELETE",
          });
          if (res.ok) {
            cloudState.profiles = cloudState.profiles.filter((p) => p.id !== delId);
            cloudState.activeId = cloudState.profiles[0] ? cloudState.profiles[0].id : null;
            localStorage.setItem(STORAGE_KEYS.ACTIVE_ID, cloudState.activeId || "");
            updateActiveMemberBadge();
          }
        } else {
          const cur = getFamilyState();
          const keys = Object.keys(cur.members);
          if (keys.length <= 1) return;
          delete cur.members[cur.activeId];
          cur.activeId = Object.keys(cur.members)[0];
          saveLocalFamilyState(cur);
        }

        renderFamilyBar(containerId, onSwitchCallback);
        if (onSwitchCallback) onSwitchCallback();
      });
    }
  }

  function renderSchemeCard(resultObj) {
    const lang = getLang();
    const s = resultObj.scheme;
    const name = lang === "kn" && s.name_kn ? s.name_kn : s.name;
    const tagline = lang === "kn" && s.short_tagline_kn ? s.short_tagline_kn : s.short_tagline;
    const why = lang === "kn" && resultObj.why_recommended_kn ? resultObj.why_recommended_kn : resultObj.why_recommended;
    const govClass = s.government_level === "Central" ? "badge-central" : "badge-karnataka";
    const govLabel = s.government_level === "Central" ? (lang === "kn" ? "ಕೇಂದ್ರ ಸರ್ಕಾರ" : "Central Govt") : (lang === "kn" ? "ಕರ್ನಾಟಕ ಸರ್ಕಾರ" : "Karnataka Govt");
    const saved = isBookmarked(s.id);
    const breakdown = resultObj.score_breakdown || {};

    return `
      <article class="card card-hover scheme-card">
        <div>
          <div class="scheme-card-top">
            <div class="badge-row">
              <span class="badge ${govClass}">${escapeHtml(govLabel)}</span>
              <span class="badge badge-category">${escapeHtml(s.beneficiary_category)}</span>
            </div>
            <span class="status-badge ${statusCssClass(resultObj.status)}">${escapeHtml(statusLabel(resultObj.status))}</span>
          </div>
          <h3>${escapeHtml(name)}</h3>
          <p class="scheme-tagline">${escapeHtml(tagline)}</p>
        </div>

        <div class="scheme-why">
          <strong>${lang === "kn" ? "ಮೌಲ್ಯಮಾಪನ ವಿವರ:" : "Eligibility Summary:"}</strong>
          <span>${escapeHtml(why)}</span>
        </div>

        <div class="score-row">
          <div class="score-bar-track" aria-label="Match score">
            <div class="score-bar-fill" style="width:${Number(resultObj.match_score || 0)}%;"></div>
          </div>
          <span class="score-value">${Number(resultObj.match_score || 0)}% (${breakdown.mandatory_satisfied || 0}/${breakdown.mandatory_total || 0})</span>
        </div>

        <div class="scheme-card-actions">
          <button type="button" class="btn ${saved ? "btn-primary" : "btn-outline"} btn-sm" data-bookmark-id="${escapeHtml(s.id)}">
            ${saved ? `★ ${escapeHtml(t("bookmark_saved"))}` : `☆ ${escapeHtml(t("bookmark_save"))}`}
          </button>
          <a class="btn btn-primary btn-sm" href="/schemes/${encodeURIComponent(s.id)}">${escapeHtml(t("view_details"))} →</a>
        </div>
      </article>
    `;
  }

  function attachBookmarkHandlers(rootEl, afterToggle) {
    rootEl.querySelectorAll("[data-bookmark-id]").forEach((btn) => {
      if (btn.dataset.bookmarkBound === "1") return;
      btn.dataset.bookmarkBound = "1";
      btn.addEventListener("click", async () => {
        if (window.SCHEMESETU_AUTH && window.SCHEMESETU_AUTH.supabaseEnabled && !isCloudAuthed()) {
          window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
          return;
        }
        await toggleBookmark(btn.getAttribute("data-bookmark-id"));
        if (afterToggle) afterToggle();
      });
    });
  }

  /* ===========================================================
   * AUTH PAGE (LOGIN & FULL MULTI-STEP REGISTRATION)
   * =========================================================== */
  function initAuthPage() {
    const root = document.getElementById("authPageRoot");
    if (!root) return;

    function clearAutofilledAuthInputs() {
      ["login_email", "login_password", "reg_email", "reg_password"].forEach((id) => {
        const input = document.getElementById(id);
        if (input && document.activeElement !== input) {
          input.value = "";
        }
      });
    }
    clearAutofilledAuthInputs();
    window.setTimeout(clearAutofilledAuthInputs, 80);
    window.addEventListener("pageshow", clearAutofilledAuthInputs);

    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");
    const tabLoginBtn = document.getElementById("tabLoginBtn");
    const tabRegisterBtn = document.getElementById("tabRegisterBtn");
    const alertBox = document.getElementById("authAlertBox");
    const successBox = document.getElementById("authSuccessBox");

    populateDistrictSelect(document.getElementById("reg_district"));

    function setAuthAlerts(errMsg, okMsg) {
      alertBox.classList.toggle("hidden", !errMsg);
      alertBox.textContent = errMsg || "";
      successBox.classList.toggle("hidden", !okMsg);
      successBox.textContent = okMsg || "";
    }

    function switchMode(mode) {
      setAuthAlerts("", "");
      const isLogin = mode === "login";
      tabLoginBtn.classList.toggle("active", isLogin);
      tabRegisterBtn.classList.toggle("active", !isLogin);
      loginForm.classList.toggle("hidden", !isLogin);
      registerForm.classList.toggle("hidden", isLogin);
    }

    tabLoginBtn.addEventListener("click", () => switchMode("login"));
    tabRegisterBtn.addEventListener("click", () => switchMode("register"));
    const switchBtn = document.getElementById("switchToRegisterBtn");
    if (switchBtn) switchBtn.addEventListener("click", () => switchMode("register"));

    // Multi-step Register wizard state
    let regStep = 1;
    const totalRegSteps = 3;

    function updateRegConditionalVisibility() {
      const cat = document.getElementById("reg_beneficiary_category").value;
      const stateVal = document.getElementById("reg_state").value;
      const ownsLand = document.getElementById("reg_owns_land").value;
      const hasDis = document.getElementById("reg_has_disability").value;

      document.getElementById("regDistrictWrap").classList.toggle("hidden", stateVal !== "Karnataka");
      document.getElementById("regDisabilityPctWrap").classList.toggle("hidden", hasDis !== "yes");
      document.getElementById("regLandAcresWrap").classList.toggle("hidden", ownsLand !== "true");
      document.getElementById("regEducationWrap").classList.toggle("hidden", cat === "Senior Citizen");

      document.getElementById("regCondFarmer").classList.toggle("hidden", cat !== "Farmer");
      document.getElementById("regCondStudent").classList.toggle("hidden", cat !== "Student");
      document.getElementById("regCondSenior").classList.toggle("hidden", cat !== "Senior Citizen");
      document.getElementById("regCondGeneral").classList.toggle("hidden", cat !== "General Citizen");
    }

    ["reg_beneficiary_category", "reg_state", "reg_owns_land", "reg_has_disability"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("change", updateRegConditionalVisibility);
    });

    function clearRegErrors() {
      registerForm.querySelectorAll(".form-error").forEach((el) => (el.textContent = ""));
      setAuthAlerts("", "");
    }

    function showRegError(field, msg) {
      const el = document.getElementById("err-" + field);
      if (el) el.textContent = msg;
    }

    function validateRegStep(step) {
      clearRegErrors();
      let ok = true;
      if (step === 1) {
        const email = document.getElementById("reg_email").value.trim();
        const pw = document.getElementById("reg_password").value;
        const name = document.getElementById("reg_profile_name").value.trim();
        const cat = document.getElementById("reg_beneficiary_category").value;
        const ageRaw = document.getElementById("reg_age").value.trim();
        const st = document.getElementById("reg_state").value;

        if (!email || !email.includes("@")) {
          showRegError("reg_email", "Enter a valid email address.");
          ok = false;
        }
        if (pw.length < 6) {
          showRegError("reg_password", "Password must be at least 6 characters.");
          ok = false;
        }
        if (!name) {
          showRegError("reg_profile_name", "Enter your full name.");
          ok = false;
        }
        if (!cat) {
          showRegError("reg_beneficiary_category", "Select your beneficiary category.");
          ok = false;
        }
        if (ageRaw === "" || Number(ageRaw) < 0 || Number(ageRaw) > 120) {
          showRegError("reg_age", "Enter a valid age (0–120).");
          ok = false;
        }
        if (!st) {
          showRegError("reg_state", "Select your state.");
          ok = false;
        }
      }
      if (step === 2) {
        const inc = document.getElementById("reg_annual_income").value.trim();
        if (inc !== "" && Number(inc) < 0) {
          showRegError("reg_annual_income", "Annual income cannot be negative.");
          ok = false;
        }
        if (document.getElementById("reg_has_disability").value === "yes") {
          const pct = Number(document.getElementById("reg_disability_percentage").value || -1);
          if (pct < 1 || pct > 100) {
            showRegError("reg_disability_percentage", "Enter disability percentage (1–100).");
            ok = false;
          }
        }
      }
      return ok;
    }

    function renderRegStep() {
      for (let i = 1; i <= totalRegSteps; i++) {
        document.getElementById(`regStep${i}`).classList.toggle("hidden", i !== regStep);
        const pill = document.getElementById(`regStepPill${i}`);
        pill.classList.toggle("active", i === regStep);
        pill.classList.toggle("completed", i < regStep);
      }
      document.getElementById("regPrevBtn").classList.toggle("hidden", regStep === 1);
      document.getElementById("regNextBtn").classList.toggle("hidden", regStep === totalRegSteps);
      document.getElementById("regSubmitBtn").classList.toggle("hidden", regStep !== totalRegSteps);
      updateRegConditionalVisibility();
    }

    document.getElementById("regNextBtn").addEventListener("click", () => {
      if (validateRegStep(regStep) && regStep < totalRegSteps) {
        regStep += 1;
        renderRegStep();
      }
    });

    document.getElementById("regPrevBtn").addEventListener("click", () => {
      if (regStep > 1) {
        regStep -= 1;
        renderRegStep();
      }
    });

    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      setAuthAlerts("", "");
      const email = document.getElementById("login_email").value.trim();
      const password = document.getElementById("login_password").value;
      const nextParam = new URLSearchParams(window.location.search).get("next") || "/";
      const btn = document.getElementById("loginSubmitBtn");
      btn.disabled = true;

      try {
        const res = await fetch("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password, next: nextParam }),
        });
        const data = await res.json();
        if (!res.ok) {
          setAuthAlerts(data.error || "Sign in failed.", "");
          btn.disabled = false;
          return;
        }
        window.location.href = data.redirect || "/";
      } catch (_) {
        setAuthAlerts("Network error while signing in.", "");
        btn.disabled = false;
      }
    });

    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!validateRegStep(1) || !validateRegStep(2)) return;

      const valOrNull = (id) => {
        const el = document.getElementById(id);
        if (!el) return null;
        const v = el.value.trim();
        return v === "" ? null : v;
      };
      const boolOrNull = (id) => {
        const v = valOrNull(id);
        if (v === "true") return true;
        if (v === "false") return false;
        return null;
      };
      const numOrNull = (id) => {
        const v = valOrNull(id);
        return v === null ? null : Number(v);
      };

      const hasDis = valOrNull("reg_has_disability");
      const btn = document.getElementById("regSubmitBtn");
      btn.disabled = true;

      const payload = {
        email: document.getElementById("reg_email").value.trim(),
        password: document.getElementById("reg_password").value,
        profile: {
          profile_name: valOrNull("reg_profile_name"),
          relation: "Self",
          beneficiary_category: valOrNull("reg_beneficiary_category"),
          age: numOrNull("reg_age"),
          gender: valOrNull("reg_gender"),
          state: valOrNull("reg_state"),
          district: valOrNull("reg_district"),
          annual_income: numOrNull("reg_annual_income"),
          occupation: valOrNull("reg_occupation"),
          education_level: valOrNull("reg_education_level"),
          social_category: valOrNull("reg_social_category"),
          disability_percentage: hasDis === "yes" ? numOrNull("reg_disability_percentage") : 0,
          owns_land: boolOrNull("reg_owns_land"),
          land_acres: numOrNull("reg_land_acres"),
          grows_notified_crop: boolOrNull("reg_grows_notified_crop"),
          is_bpl: boolOrNull("reg_is_bpl"),
          above_80_percentile: boolOrNull("reg_above_80_percentile"),
          has_govt_hostel_seat: boolOrNull("reg_has_govt_hostel_seat"),
          unemployed_months: numOrNull("reg_unemployed_months"),
          receives_govt_pension: boolOrNull("reg_receives_govt_pension"),
          uses_cghs_echs: boolOrNull("reg_uses_cghs_echs"),
          is_ration_card_head: boolOrNull("reg_is_ration_card_head"),
          is_income_tax_payer: boolOrNull("reg_is_income_tax_payer"),
          is_govt_employee: boolOrNull("reg_is_govt_employee"),
        },
      };

      try {
        const res = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          const msg = data.errors ? Object.values(data.errors).join(" ") : (data.error || "Registration failed.");
          setAuthAlerts(msg, "");
          btn.disabled = false;
          return;
        }
        if (data.authenticated) {
          window.location.href = data.redirect || "/";
          return;
        }
        switchMode("login");
        setAuthAlerts("", data.message || "Registration successful! Please sign in.");
        document.getElementById("login_email").value = payload.email;
      } catch (_) {
        setAuthAlerts("Network error during registration.", "");
      }
      btn.disabled = false;
    });

    updateRegConditionalVisibility();
    renderRegStep();
  }

  /* ===========================================================
   * PROFILE WIZARD PAGE
   * =========================================================== */
  function initProfilePage() {
    const form = document.getElementById("citizenProfileForm");
    if (!form) return;

    let currentStep = 1;
    const totalSteps = 3;

    populateDistrictSelect(document.getElementById("district"));

    const urlParams = new URLSearchParams(window.location.search);
    const preCategory = urlParams.get("category");
    if (preCategory && !isCloudAuthed()) {
      const state = getFamilyState();
      state.members[state.activeId].beneficiary_category = preCategory;
      saveLocalFamilyState(state);
    }

    function setFieldVal(id, val) {
      const el = document.getElementById(id);
      if (!el) return;
      if (val === null || val === undefined) {
        el.value = "";
      } else if (typeof val === "boolean") {
        el.value = val ? "true" : "false";
      } else {
        el.value = String(val);
      }
    }

    function getFormPayload() {
      const valOrNull = (id) => {
        const el = document.getElementById(id);
        if (!el) return null;
        const v = el.value.trim();
        return v === "" ? null : v;
      };
      const boolOrNull = (id) => {
        const v = valOrNull(id);
        if (v === "true") return true;
        if (v === "false") return false;
        return null;
      };
      const numOrNull = (id) => {
        const v = valOrNull(id);
        return v === null ? null : Number(v);
      };

      const category = valOrNull("beneficiary_category");
      const hasDisability = valOrNull("has_disability");

      return {
        profile_name: valOrNull("profile_name") || "Self",
        relation: valOrNull("relation") || "Self",
        beneficiary_category: category,
        age: numOrNull("age"),
        gender: valOrNull("gender"),
        state: valOrNull("state"),
        district: valOrNull("district"),
        annual_income: numOrNull("annual_income"),
        occupation: valOrNull("occupation"),
        education_level: valOrNull("education_level"),
        social_category: valOrNull("social_category"),
        disability_percentage: hasDisability === "yes" ? numOrNull("disability_percentage") : 0,
        owns_land: boolOrNull("owns_land"),
        land_acres: numOrNull("land_acres"),
        grows_notified_crop: boolOrNull("grows_notified_crop"),
        is_bpl: boolOrNull("is_bpl"),
        above_80_percentile: boolOrNull("above_80_percentile"),
        has_govt_hostel_seat: boolOrNull("has_govt_hostel_seat"),
        unemployed_months: numOrNull("unemployed_months"),
        receives_govt_pension: boolOrNull("receives_govt_pension"),
        uses_cghs_echs: boolOrNull("uses_cghs_echs"),
        is_ration_card_head: boolOrNull("is_ration_card_head"),
        is_income_tax_payer: boolOrNull("is_income_tax_payer"),
        is_govt_employee: boolOrNull("is_govt_employee"),
      };
    }

    function updateConditionalVisibility() {
      const category = document.getElementById("beneficiary_category").value;
      const stateVal = document.getElementById("state").value;
      const ownsLandVal = document.getElementById("owns_land").value;
      const hasDisVal = document.getElementById("has_disability").value;

      const districtWrap = document.getElementById("districtWrap");
      if (districtWrap) districtWrap.classList.toggle("hidden", stateVal !== "Karnataka");

      const disPctWrap = document.getElementById("disabilityPercentWrap");
      if (disPctWrap) disPctWrap.classList.toggle("hidden", hasDisVal !== "yes");

      const landAcresWrap = document.getElementById("landAcresWrap");
      if (landAcresWrap) landAcresWrap.classList.toggle("hidden", ownsLandVal !== "true");

      document.getElementById("condFarmer").classList.toggle("hidden", category !== "Farmer");
      document.getElementById("condStudent").classList.toggle("hidden", category !== "Student");
      document.getElementById("condSenior").classList.toggle("hidden", category !== "Senior Citizen");
      document.getElementById("condGeneral").classList.toggle("hidden", category !== "General Citizen");

      const eduWrap = document.getElementById("educationWrap");
      if (eduWrap) eduWrap.classList.toggle("hidden", category === "Senior Citizen");
    }

    function loadMemberIntoForm() {
      const member = getActiveMember();
      setFieldVal("profile_name", member.profile_name);
      setFieldVal("relation", member.relation);
      setFieldVal("beneficiary_category", preCategory || member.beneficiary_category);
      setFieldVal("age", member.age);
      setFieldVal("gender", member.gender);
      setFieldVal("state", member.state || "Karnataka");
      setFieldVal("district", member.district);
      setFieldVal("annual_income", member.annual_income);
      setFieldVal("occupation", member.occupation);
      setFieldVal("education_level", member.education_level);
      setFieldVal("social_category", member.social_category);
      setFieldVal("has_disability", member.disability_percentage && member.disability_percentage > 0 ? "yes" : "no");
      setFieldVal("disability_percentage", member.disability_percentage);
      setFieldVal("owns_land", member.owns_land);
      setFieldVal("land_acres", member.land_acres);
      setFieldVal("grows_notified_crop", member.grows_notified_crop);
      setFieldVal("is_bpl", member.is_bpl);
      setFieldVal("above_80_percentile", member.above_80_percentile);
      setFieldVal("has_govt_hostel_seat", member.has_govt_hostel_seat);
      setFieldVal("unemployed_months", member.unemployed_months);
      setFieldVal("receives_govt_pension", member.receives_govt_pension);
      setFieldVal("uses_cghs_echs", member.uses_cghs_echs);
      setFieldVal("is_ration_card_head", member.is_ration_card_head);
      setFieldVal("is_income_tax_payer", member.is_income_tax_payer);
      setFieldVal("is_govt_employee", member.is_govt_employee);
      updateConditionalVisibility();
    }

    function clearErrors() {
      document.querySelectorAll(".form-error").forEach((el) => (el.textContent = ""));
      const banner = document.getElementById("profileFormAlert");
      if (banner) banner.classList.add("hidden");
    }

    function showError(field, msg) {
      const errEl = document.getElementById("err-" + field);
      if (errEl) errEl.textContent = msg;
    }

    function validateStep(step) {
      clearErrors();
      let valid = true;
      if (step === 1) {
        const name = document.getElementById("profile_name").value.trim();
        const cat = document.getElementById("beneficiary_category").value;
        const ageRaw = document.getElementById("age").value.trim();
        const stateVal = document.getElementById("state").value;
        if (!name) {
          showError("profile_name", "Please enter a profile name.");
          valid = false;
        }
        if (!cat) {
          showError("beneficiary_category", "Please select a beneficiary category.");
          valid = false;
        }
        if (ageRaw !== "" && (Number(ageRaw) < 0 || Number(ageRaw) > 120)) {
          showError("age", "Age must be between 0 and 120.");
          valid = false;
        }
        if (!stateVal) {
          showError("state", "Please select your state.");
          valid = false;
        }
      }
      if (step === 2) {
        const incomeRaw = document.getElementById("annual_income").value.trim();
        if (incomeRaw !== "" && Number(incomeRaw) < 0) {
          showError("annual_income", "Annual income cannot be negative.");
          valid = false;
        }
        if (document.getElementById("has_disability").value === "yes") {
          const pct = Number(document.getElementById("disability_percentage").value || -1);
          if (pct < 1 || pct > 100) {
            showError("disability_percentage", "Enter disability percentage between 1 and 100.");
            valid = false;
          }
        }
      }
      return valid;
    }

    function renderStep() {
      for (let i = 1; i <= totalSteps; i++) {
        document.getElementById(`wizardStep${i}`).classList.toggle("hidden", i !== currentStep);
        const pill = document.getElementById(`stepPill${i}`);
        pill.classList.toggle("active", i === currentStep);
        pill.classList.toggle("completed", i < currentStep);
      }
      document.getElementById("prevStepBtn").classList.toggle("hidden", currentStep === 1);
      document.getElementById("nextStepBtn").classList.toggle("hidden", currentStep === totalSteps);
      document.getElementById("submitProfileBtn").classList.toggle("hidden", currentStep !== totalSteps);
      updateConditionalVisibility();
    }

    ["beneficiary_category", "state", "owns_land", "has_disability"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("change", updateConditionalVisibility);
    });

    document.getElementById("nextStepBtn").addEventListener("click", () => {
      if (validateStep(currentStep) && currentStep < totalSteps) {
        currentStep += 1;
        renderStep();
      }
    });

    document.getElementById("prevStepBtn").addEventListener("click", () => {
      if (currentStep > 1) {
        currentStep -= 1;
        renderStep();
      }
    });

    document.querySelectorAll("[data-demo-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const presetKey = btn.getAttribute("data-demo-preset");
        const preset = DEMO_PRESETS[presetKey];
        if (!preset) return;
        const active = getActiveMember();
        const merged = { ...preset, id: active.id };
        if (isCloudAuthed()) {
          const idx = cloudState.profiles.findIndex((p) => p.id === active.id);
          if (idx >= 0) cloudState.profiles[idx] = merged;
        } else {
          const state = getFamilyState();
          state.members[state.activeId] = merged;
          saveLocalFamilyState(state);
        }
        renderFamilyBar("profileFamilyBar", () => {
          currentStep = 1;
          loadMemberIntoForm();
          renderStep();
        });
        loadMemberIntoForm();
        renderStep();
      });
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!validateStep(1) || !validateStep(2)) return;
      const payload = getFormPayload();
      const alertBox = document.getElementById("profileFormAlert");

      try {
        if (isCloudAuthed()) {
          const active = getActiveMember();
          const url = active && active.id
            ? `/api/family-profiles/${encodeURIComponent(active.id)}`
            : "/api/family-profiles";
          const method = active && active.id ? "PUT" : "POST";
          const res = await fetch(url, {
            method,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ profile: payload }),
          });
          const data = await res.json();
          if (!res.ok) {
            alertBox.textContent = Object.values(data.errors || { e: data.error }).join(" ");
            alertBox.classList.remove("hidden");
            return;
          }
          if (method === "POST") {
            cloudState.profiles.push(data.profile);
          } else {
            const idx = cloudState.profiles.findIndex((p) => p.id === data.profile.id);
            if (idx >= 0) cloudState.profiles[idx] = data.profile;
          }
          setActiveMember(data.profile.id);
          window.location.href = "/results";
          return;
        }

        const res = await fetch("/api/profile", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile: payload, allow_partial: true }),
        });
        const data = await res.json();
        if (!res.ok) {
          alertBox.textContent = Object.values(data.errors || { e: data.error }).join(" ");
          alertBox.classList.remove("hidden");
          return;
        }
        const state = getFamilyState();
        state.members[state.activeId] = { ...data.profile, id: state.activeId };
        saveLocalFamilyState(state);
        window.location.href = "/results";
      } catch (_) {
        alertBox.textContent = "Unable to save profile right now. Please try again.";
        alertBox.classList.remove("hidden");
      }
    });

    renderFamilyBar("profileFamilyBar", () => {
      currentStep = 1;
      loadMemberIntoForm();
      renderStep();
    });
    loadMemberIntoForm();
    renderStep();
  }

  /* ===========================================================
   * RESULTS PAGE
   * =========================================================== */
  function initResultsPage() {
    const grid = document.getElementById("resultsGrid");
    if (!grid) return;

    const categoryFilter = document.getElementById("filterCategory");
    const govtFilter = document.getElementById("filterGovt");
    const statusFilter = document.getElementById("filterStatus");
    const searchInput = document.getElementById("filterSearch");
    const statusStrip = document.getElementById("statusSummaryStrip");
    const completenessBanner = document.getElementById("profileCompletenessBanner");

    const params = new URLSearchParams(window.location.search);
    if (params.get("category") && categoryFilter) {
      categoryFilter.value = params.get("category");
    }

    let lastResponse = null;

    async function runMatch() {
      const member = getActiveMember();
      grid.innerHTML = `<div class="card"><p>Evaluating eligibility rules...</p></div>`;

      try {
        const res = await fetch("/api/match", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            profile: member,
            filters: {
              category: categoryFilter.value,
              government_level: govtFilter.value,
              status: statusFilter.value,
            },
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          grid.innerHTML = `<div class="notice-banner notice-error">${escapeHtml(data.error || "Could not evaluate schemes.")}</div>`;
          return;
        }
        lastResponse = data;
        renderCompleteness(data.completeness, member);
        renderStatusStrip(data.status_counts || {});
        renderResultsCards();
      } catch (_) {
        grid.innerHTML = `<div class="notice-banner notice-error">Network error while communicating with matching engine.</div>`;
      }
    }

    function renderCompleteness(comp, member) {
      if (!completenessBanner) return;
      if (!member.beneficiary_category || comp.completeness_percent < 100) {
        completenessBanner.className = "notice-banner notice-warning";
        completenessBanner.innerHTML = `
          <div>
            <strong>Active Profile: ${escapeHtml(member.profile_name || "Self")} (${comp.completeness_percent}% core fields filled)</strong>
            <div style="font-size:0.86rem;">Missing fields are never counted as eligible. Complete missing details for accurate scheme discovery.</div>
          </div>
          <a href="/profile" class="btn btn-primary btn-sm">Complete Profile</a>
        `;
      } else {
        completenessBanner.className = "notice-banner";
        completenessBanner.innerHTML = `
          <div>
            <strong>Evaluating for: ${escapeHtml(member.profile_name)} (${escapeHtml(member.beneficiary_category)}, ${escapeHtml(member.state || "India")})</strong>
            <div style="font-size:0.85rem; color:var(--text-muted);">Core profile fields complete. Review confirmation criteria inside each scheme before applying.</div>
          </div>
          <a href="/profile" class="btn btn-outline btn-sm">Edit Profile</a>
        `;
      }
    }

    function renderStatusStrip(counts) {
      if (!statusStrip) return;
      const statuses = [
        "Likely Eligible",
        "Potential Match",
        "Insufficient Information",
        "Not Eligible",
      ];
      statusStrip.innerHTML = statuses
        .map((st) => {
          const active = statusFilter.value === st ? "active" : "";
          return `
            <button type="button" class="summary-tile ${active}" data-quick-status="${escapeHtml(st)}">
              <span class="count">${Number(counts[st] || 0)}</span>
              <span class="label">${escapeHtml(statusLabel(st))}</span>
            </button>
          `;
        })
        .join("");

      statusStrip.querySelectorAll("[data-quick-status]").forEach((tile) => {
        tile.addEventListener("click", () => {
          const clicked = tile.getAttribute("data-quick-status");
          statusFilter.value = statusFilter.value === clicked ? "All" : clicked;
          runMatch();
        });
      });
    }

    function renderResultsCards() {
      if (!lastResponse) return;
      const q = (searchInput.value || "").trim().toLowerCase();
      const filtered = (lastResponse.results || []).filter((item) => {
        if (!q) return true;
        const s = item.scheme;
        return (
          s.name.toLowerCase().includes(q) ||
          (s.name_kn && s.name_kn.toLowerCase().includes(q)) ||
          s.short_tagline.toLowerCase().includes(q)
        );
      });

      if (!filtered.length) {
        grid.innerHTML = `
          <div class="empty-state" style="grid-column:1 / -1;">
            <h3>No schemes match your selected filters</h3>
            <p>Try resetting filters to "All" or updating your citizen profile.</p>
            <button type="button" class="btn btn-secondary" id="resetFiltersBtn">Reset Filters</button>
          </div>
        `;
        const resetBtn = document.getElementById("resetFiltersBtn");
        if (resetBtn) {
          resetBtn.addEventListener("click", () => {
            categoryFilter.value = "All";
            govtFilter.value = "All";
            statusFilter.value = "All";
            searchInput.value = "";
            runMatch();
          });
        }
        return;
      }

      grid.innerHTML = filtered.map(renderSchemeCard).join("");
      attachBookmarkHandlers(grid);
    }

    [categoryFilter, govtFilter, statusFilter].forEach((el) => {
      if (el) el.addEventListener("change", runMatch);
    });
    if (searchInput) searchInput.addEventListener("input", renderResultsCards);

    renderFamilyBar("resultsFamilyBar", runMatch);
    document.addEventListener("schemesetu:langchange", () => {
      if (lastResponse) {
        renderStatusStrip(lastResponse.status_counts || {});
        renderResultsCards();
      }
    });
    runMatch();
  }

  /* ===========================================================
   * SCHEME DETAILS PAGE
   * =========================================================== */
  function initSchemeDetailsPage() {
    const root = document.getElementById("schemeDetailsRoot");
    if (!root) return;
    const schemeId = root.getAttribute("data-scheme-id");
    const schemeJsonEl = document.getElementById("schemeJsonPayload");
    const scheme = schemeJsonEl ? safeParseJSON(schemeJsonEl.textContent, null) : null;
    if (!scheme) return;

    async function refreshEvaluation() {
      const member = getActiveMember();
      const evalBox = document.getElementById("personalEvaluationBox");
      if (!evalBox) return;

      try {
        const res = await fetch("/api/match", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile: member, scheme_id: schemeId }),
        });
        const data = await res.json();
        const ev = data.evaluation;
        if (!ev) return;

        const lang = getLang();
        const why = lang === "kn" && ev.why_recommended_kn ? ev.why_recommended_kn : ev.why_recommended;

        const renderCond = (c, cssCls, badgeText) => {
          const lbl = lang === "kn" && c.label_kn ? c.label_kn : c.label;
          return `
            <li class="condition-item ${cssCls}">
              <span>${escapeHtml(lbl)}</span>
              <span class="badge">${escapeHtml(badgeText)}</span>
            </li>
          `;
        };

        const satisfiedHtml = ev.satisfied_conditions.length
          ? ev.satisfied_conditions.map((c) => renderCond(c, "satisfied", lang === "kn" ? "ಸರಿಹೊಂದಿದೆ" : "Satisfied")).join("")
          : `<li class="condition-item unknown"><span>${lang === "kn" ? "ಯಾವುದೇ ನಿಯಮ ದೃಢಪಟ್ಟಿಲ್ಲ" : "No conditions verified yet — update your profile."}</span></li>`;

        const attentionList = [...ev.failed_conditions, ...ev.unknown_conditions];
        const attentionHtml = attentionList.length
          ? attentionList
              .map((c) =>
                renderCond(
                  c,
                  c.outcome === "failed" ? "failed" : "unknown",
                  c.outcome === "failed"
                    ? lang === "kn" ? "ಅರ್ಹವಲ್ಲ" : "Not Satisfied"
                    : lang === "kn" ? "ದೃಢೀಕರಣ ಅಗತ್ಯ" : "Needs Confirmation"
                )
              )
              .join("")
          : `<li class="condition-item satisfied"><span>${lang === "kn" ? "ಎಲ್ಲಾ ನಿಯಮಗಳು ತೃಪ್ತಿಕರವಾಗಿವೆ" : "No unmet or unconfirmed conditions."}</span></li>`;

        evalBox.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.75rem; flex-wrap:wrap; margin-bottom:0.85rem;">
            <div>
              <span style="font-size:0.85rem; color:var(--text-muted);">Evaluated for <strong>${escapeHtml(member.profile_name)}</strong></span>
              <div style="margin-top:0.25rem;">
                <span class="status-badge ${statusCssClass(ev.status)}">${escapeHtml(statusLabel(ev.status))}</span>
                <strong style="margin-left:0.5rem; color:var(--primary);">${ev.match_score}% Match Score</strong>
              </div>
            </div>
            <a href="/profile" class="btn btn-outline btn-sm">Update Profile</a>
          </div>
          <p style="margin:0 0 1rem; font-size:0.93rem;">${escapeHtml(why)}</p>
          <div class="grid-2">
            <div>
              <h4 style="margin:0 0 0.5rem; color:var(--status-eligible-text);">Conditions Satisfied (${ev.satisfied_conditions.length})</h4>
              <ul class="condition-list">${satisfiedHtml}</ul>
            </div>
            <div>
              <h4 style="margin:0 0 0.5rem; color:var(--status-potential-text);">Not Satisfied or Needing Confirmation (${attentionList.length})</h4>
              <ul class="condition-list">${attentionHtml}</ul>
            </div>
          </div>
        `;
      } catch (_) {
        evalBox.innerHTML = `<p class="form-error">Could not load personalized evaluation.</p>`;
      }
    }

    function renderDocChecklist() {
      const box = document.getElementById("schemeDocChecklist");
      if (!box) return;
      const member = getActiveMember();
      const lang = getLang();
      const docs = lang === "kn" && scheme.required_documents_kn ? scheme.required_documents_kn : scheme.required_documents;
      const docMap = getSchemeDocMap(member.id, scheme.id);
      const checkedCount = scheme.required_documents.filter((_, i) => Boolean(docMap[`doc_${i}`])).length;
      const total = scheme.required_documents.length;
      const pct = total ? Math.round((checkedCount / total) * 100) : 0;

      box.innerHTML = `
        <div class="score-row" style="margin-bottom:0.85rem;">
          <div class="score-bar-track"><div class="score-bar-fill" style="width:${pct}%;"></div></div>
          <span class="score-value">${checkedCount}/${total} Ready (${pct}%)</span>
        </div>
        <ul class="doc-list">
          ${docs
            .map((docLabel, idx) => {
              const key = `doc_${idx}`;
              const checked = Boolean(docMap[key]);
              return `
                <li class="doc-item">
                  <label>
                    <input type="checkbox" data-doc-key="${key}" ${checked ? "checked" : ""} />
                    <span>${escapeHtml(docLabel)}</span>
                  </label>
                  <span class="doc-status-tag ${checked ? "ready" : "missing"}">${checked ? "Available" : "Needed"}</span>
                </li>
              `;
            })
            .join("")}
        </ul>
      `;

      box.querySelectorAll("[data-doc-key]").forEach((cb) => {
        cb.addEventListener("change", async () => {
          await setSchemeDocChecked(member.id, scheme.id, cb.getAttribute("data-doc-key"), cb.checked);
          renderDocChecklist();
        });
      });
    }

    renderFamilyBar("detailsFamilyBar", () => {
      refreshEvaluation();
      renderDocChecklist();
    });
    refreshEvaluation();
    renderDocChecklist();
    document.addEventListener("schemesetu:langchange", () => {
      refreshEvaluation();
      renderDocChecklist();
    });
  }

  /* ===========================================================
   * SAVED SCHEMES PAGE
   * =========================================================== */
  function initSavedPage() {
    const grid = document.getElementById("savedSchemesGrid");
    if (!grid) return;

    async function loadSaved() {
      if (isCloudAuthed()) {
        try {
          const savedRes = await fetch("/api/saved-schemes");
          if (savedRes.status === 401) {
            window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
            return;
          }
          if (savedRes.ok) {
            const savedData = await savedRes.json();
            cloudState.bookmarks = Array.isArray(savedData.scheme_ids) ? savedData.scheme_ids : [];
          }
        } catch (_) {
          // Use already-hydrated bookmarks if transient error
        }
      }

      const bookmarks = getBookmarks();
      if (!bookmarks.length) {
        grid.innerHTML = `
          <div class="empty-state" style="grid-column:1 / -1;">
            <h3>No saved schemes yet</h3>
            <p>Explore scheme recommendations and click "Save Scheme" to keep important schemes here for quick access.</p>
            <a href="/results" class="btn btn-primary">Find Schemes</a>
          </div>
        `;
        return;
      }

      const member = getActiveMember();
      try {
        let savedResults = [];
        const res = await fetch("/api/match", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile: member }),
        });
        if (res.ok) {
          const data = await res.json();
          savedResults = (data.results || []).filter((r) => bookmarks.includes(r.scheme_id));
        } else {
          const fallbackRes = await fetch("/api/schemes");
          if (fallbackRes.ok) {
            const fallbackData = await fallbackRes.json();
            savedResults = (fallbackData.schemes || [])
              .filter((s) => bookmarks.includes(s.id))
              .map((s) => ({
                scheme_id: s.id,
                scheme: s,
                status: "Insufficient Information",
                match_score: 0,
                why_recommended: "Open Scheme Details to evaluate against your profile.",
                score_breakdown: { mandatory_satisfied: 0, mandatory_total: 0 },
              }));
          }
        }
        if (!savedResults.length) {
          grid.innerHTML = `<div class="empty-state" style="grid-column:1 / -1;"><h3>Saved schemes not found</h3></div>`;
          return;
        }
        grid.innerHTML = savedResults.map(renderSchemeCard).join("");
        attachBookmarkHandlers(grid, loadSaved);
      } catch (_) {
        grid.innerHTML = `<div class="notice-banner notice-error">Failed to load saved schemes.</div>`;
      }
    }

    renderFamilyBar("savedFamilyBar", loadSaved);
    document.addEventListener("schemesetu:langchange", loadSaved);
    window.addEventListener("pageshow", loadSaved);
    loadSaved();
  }

  /* ===========================================================
   * CONSOLIDATED DOCUMENT CHECKLIST PAGE
   * =========================================================== */
  function initChecklistPage() {
    const container = document.getElementById("consolidatedChecklistContainer");
    if (!container) return;

    async function loadChecklist() {
      const member = getActiveMember();
      const bookmarks = getBookmarks();

      try {
        const res = await fetch("/api/schemes");
        const data = await res.json();
        let schemes = data.schemes || [];
        if (bookmarks.length) {
          schemes = schemes.filter((s) => bookmarks.includes(s.id));
        } else if (member.beneficiary_category) {
          schemes = schemes.filter((s) => s.beneficiary_category === member.beneficiary_category);
        } else {
          schemes = schemes.slice(0, 4);
        }

        const lang = getLang();
        let totalDocs = 0;
        let readyDocs = 0;

        const cardsHtml = schemes
          .map((s) => {
            const docMap = getSchemeDocMap(member.id, s.id);
            const docs = lang === "kn" && s.required_documents_kn ? s.required_documents_kn : s.required_documents;
            const sReady = s.required_documents.filter((_, i) => Boolean(docMap[`doc_${i}`])).length;
            totalDocs += s.required_documents.length;
            readyDocs += sReady;
            const sPct = s.required_documents.length ? Math.round((sReady / s.required_documents.length) * 100) : 0;

            return `
              <div class="card">
                <div style="display:flex; justify-content:space-between; align-items:center; gap:0.75rem; flex-wrap:wrap; margin-bottom:0.65rem;">
                  <div>
                    <span class="badge ${s.government_level === "Central" ? "badge-central" : "badge-karnataka"}">${escapeHtml(s.government_level)}</span>
                    <h3 style="margin:0.35rem 0 0;">${escapeHtml(lang === "kn" && s.name_kn ? s.name_kn : s.name)}</h3>
                  </div>
                  <a href="/schemes/${encodeURIComponent(s.id)}" class="btn btn-outline btn-sm">Scheme Details</a>
                </div>
                <div class="score-row" style="margin-bottom:0.75rem;">
                  <div class="score-bar-track"><div class="score-bar-fill" style="width:${sPct}%;"></div></div>
                  <span class="score-value">${sReady}/${s.required_documents.length} (${sPct}%)</span>
                </div>
                <ul class="doc-list">
                  ${docs
                    .map((docLabel, idx) => {
                      const key = `doc_${idx}`;
                      const checked = Boolean(docMap[key]);
                      return `
                        <li class="doc-item">
                          <label>
                            <input type="checkbox" data-cl-scheme="${escapeHtml(s.id)}" data-cl-doc="${key}" ${checked ? "checked" : ""} />
                            <span>${escapeHtml(docLabel)}</span>
                          </label>
                          <span class="doc-status-tag ${checked ? "ready" : "missing"}">${checked ? "Available" : "Missing"}</span>
                        </li>
                      `;
                    })
                    .join("")}
                </ul>
              </div>
            `;
          })
          .join("");

        const overallPct = totalDocs ? Math.round((readyDocs / totalDocs) * 100) : 0;
        const summaryBanner = `
          <div class="notice-banner">
            <div>
              <strong>${bookmarks.length ? "Showing your Saved Schemes" : "Showing schemes matching your active category (save schemes to customize this list)"}</strong>
              <div style="font-size:0.86rem; color:var(--text-muted);">Overall preparation for <strong>${escapeHtml(member.profile_name)}</strong>: ${readyDocs} of ${totalDocs} documents marked available (${overallPct}%).</div>
            </div>
            <a href="/results" class="btn btn-secondary btn-sm">Browse Schemes</a>
          </div>
        `;

        container.innerHTML = summaryBanner + `<div class="grid-2">${cardsHtml}</div>`;
        container.querySelectorAll("[data-cl-scheme]").forEach((cb) => {
          cb.addEventListener("change", async () => {
            await setSchemeDocChecked(
              member.id,
              cb.getAttribute("data-cl-scheme"),
              cb.getAttribute("data-cl-doc"),
              cb.checked
            );
            loadChecklist();
          });
        });
      } catch (_) {
        container.innerHTML = `<div class="notice-banner notice-error">Unable to load document checklist.</div>`;
      }
    }

    renderFamilyBar("checklistFamilyBar", loadChecklist);
    document.addEventListener("schemesetu:langchange", loadChecklist);
    loadChecklist();
  }

  /* ===========================================================
   * GLOBAL INIT
   * =========================================================== */
  document.addEventListener("DOMContentLoaded", async () => {
    applyLanguage();

    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => setLang(btn.getAttribute("data-lang")));
    });

    const navToggle = document.getElementById("navToggle");
    const mainNav = document.getElementById("mainNav");
    if (navToggle && mainNav) {
      navToggle.addEventListener("click", () => {
        mainNav.classList.toggle("open");
      });
    }

    initAuthPage();
    await hydrateCloudState();
    updateActiveMemberBadge();
    syncBookmarkButtons();
    attachBookmarkHandlers(document);

    initProfilePage();
    initResultsPage();
    initSchemeDetailsPage();
    initSavedPage();
    initChecklistPage();
  });
})();
