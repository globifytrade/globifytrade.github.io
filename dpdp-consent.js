/*
 * GlobifyTrade consent manager — Google Analytics 4 Basic Consent Mode.
 * IMPORTANT: remove all existing direct GA4 / gtag.js snippets from every page
 * before installing this file. Do not load GA from another plugin or tag manager.
 */
(function () {
  'use strict';

  const CONFIG = {
    gaMeasurementId: 'G-1PT9DVVF7E', // Verify this is the active GA4 ID before publishing.
    privacyPolicyUrl: '/privacy-policy.html',
    privacyNoticeUrl: '/dpdp-notice.html',
    storageKey: 'gt_privacy_choice_v1',
    consentVersion: 1
  };

  const STORAGE_OK = (function () {
    try {
      const key = '__gt_test__';
      window.localStorage.setItem(key, '1');
      window.localStorage.removeItem(key);
      return true;
    } catch (_) { return false; }
  })();

  // Queue a denied default before any Google tag can run.
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag('consent', 'default', {
    analytics_storage: 'denied',
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    functionality_storage: 'granted',
    security_storage: 'granted'
  });

  let current = readChoice();
  let gaLoaded = false;

  function readChoice() {
    if (!STORAGE_OK) return null;
    try {
      const value = JSON.parse(localStorage.getItem(CONFIG.storageKey) || 'null');
      if (!value || value.version !== CONFIG.consentVersion || typeof value.analytics !== 'boolean') return null;
      return value;
    } catch (_) { return null; }
  }

  function saveChoice(analytics) {
    current = { version: CONFIG.consentVersion, analytics: !!analytics, updatedAt: new Date().toISOString() };
    if (STORAGE_OK) {
      try { localStorage.setItem(CONFIG.storageKey, JSON.stringify(current)); } catch (_) { /* preference lasts for this page only */ }
    }
    applyChoice();
    const banner = document.getElementById('gt-privacy-banner');
    if (banner) banner.hidden = true;
  }

  function applyChoice() {
    const granted = !!(current && current.analytics);
    window.gtag('consent', 'update', {
      analytics_storage: granted ? 'granted' : 'denied',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });
    if (granted) loadGoogleAnalytics();
    else if (gaLoaded) removeAnalyticsCookies();
  }

  function loadGoogleAnalytics() {
    if (gaLoaded || !/^G-[A-Z0-9]+$/.test(CONFIG.gaMeasurementId)) return;
    gaLoaded = true;
    window.gtag('js', new Date());
    window.gtag('config', CONFIG.gaMeasurementId, { send_page_view: true });
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(CONFIG.gaMeasurementId);
    script.dataset.gtConsentAnalytics = 'true';
    document.head.appendChild(script);
  }

  function removeAnalyticsCookies() {
    // Prevent further analytics storage after withdrawal. A reload also applies
    // the denied state on the next page view. Previously transmitted data cannot be recalled.
    const host = location.hostname;
    const parts = host.split('.');
    const domains = [host, '.' + host];
    if (parts.length > 2) domains.push('.' + parts.slice(-2).join('.'));
    document.cookie.split(';').forEach(function (cookie) {
      const name = cookie.split('=')[0].trim();
      if (name === '_ga' || name.indexOf('_ga_') === 0 || name === '_gid' || name === '_gat') {
        domains.forEach(function (domain) {
          document.cookie = name + '=; Max-Age=0; path=/; domain=' + domain + '; SameSite=Lax';
        });
        document.cookie = name + '=; Max-Age=0; path=/; SameSite=Lax';
      }
    });
  }

  function addStylesAndMarkup() {
    if (document.getElementById('gt-privacy-banner')) return;
    const banner = document.createElement('section');
    banner.id = 'gt-privacy-banner';
    banner.setAttribute('role', 'region');
    banner.setAttribute('aria-label', 'Privacy choices');
    banner.hidden = true;
    banner.innerHTML = `
      <h2>Your privacy choices</h2>
      <p>We use essential browser storage to remember your choice. With your permission, Google Analytics helps us understand how visitors use this website. You can accept or reject optional analytics, and change your choice later. Read our <a href="${CONFIG.privacyNoticeUrl}">Privacy Notice</a> and <a href="${CONFIG.privacyPolicyUrl}">Privacy Policy</a>.</p>
      <div class="gt-privacy-actions">
        <button type="button" class="gt-privacy-btn primary" data-gt-action="accept">Accept analytics</button>
        <button type="button" class="gt-privacy-btn" data-gt-action="reject">Reject optional</button>
        <button type="button" class="gt-privacy-btn" data-gt-action="settings">Customize</button>
      </div>`;
    document.body.appendChild(banner);

    const dialog = document.createElement('div');
    dialog.id = 'gt-privacy-dialog';
    dialog.hidden = true;
    dialog.innerHTML = `
      <div class="gt-dialog-card" role="dialog" aria-modal="true" aria-labelledby="gt-dialog-title">
        <h2 id="gt-dialog-title">Privacy preferences</h2>
        <p>Choose whether to allow optional Google Analytics measurement. Essential storage used to remember this choice is always active.</p>
        <div class="gt-privacy-option"><div><strong>Essential</strong><span class="gt-privacy-muted">Required for basic site functions and to remember your privacy choice. Always active.</span></div></div>
        <label class="gt-privacy-option"><input type="checkbox" id="gt-analytics-toggle"><span><strong>Analytics</strong><span class="gt-privacy-muted">Allows Google Analytics to collect usage information such as pages viewed and general device/browser information.</span></span></label>
        <div class="gt-privacy-actions">
          <button type="button" class="gt-privacy-btn primary" data-gt-action="save">Save choices</button>
          <button type="button" class="gt-privacy-btn" data-gt-action="close">Cancel</button>
        </div>
      </div>`;
    document.body.appendChild(dialog);

    banner.addEventListener('click', function (event) {
      const action = event.target && event.target.dataset ? event.target.dataset.gtAction : '';
      if (action === 'accept') saveChoice(true);
      if (action === 'reject') saveChoice(false);
      if (action === 'settings') openDialog();
    });
    dialog.addEventListener('click', function (event) {
      if (event.target === dialog) closeDialog();
      const action = event.target && event.target.dataset ? event.target.dataset.gtAction : '';
      if (action === 'save') {
        const toggle = document.getElementById('gt-analytics-toggle');
        saveChoice(!!(toggle && toggle.checked));
        closeDialog();
      }
      if (action === 'close') closeDialog();
    });
  }

  function openDialog() {
    const dialog = document.getElementById('gt-privacy-dialog');
    const toggle = document.getElementById('gt-analytics-toggle');
    if (toggle) toggle.checked = !!(current && current.analytics);
    if (dialog) dialog.hidden = false;
  }
  function closeDialog() {
    const dialog = document.getElementById('gt-privacy-dialog');
    if (dialog) dialog.hidden = true;
  }
  function showBanner() {
    const banner = document.getElementById('gt-privacy-banner');
    if (banner) banner.hidden = false;
  }

  // Public API for a persistent footer link: <button onclick="GTPrivacy.openPreferences()">
  window.GTPrivacy = {
    openPreferences: openDialog,
    withdrawAnalytics: function () { saveChoice(false); },
    getChoice: function () { return current ? Object.assign({}, current) : null; }
  };

  function init() {
    addStylesAndMarkup();
    if (current) applyChoice();
    else showBanner();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
