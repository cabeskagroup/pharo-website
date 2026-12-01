/* Lanka Auto Mart: interactions and GSAP motion.
   Every page is fully usable without this file; it only adds filtering,
   the leasing calculator, WhatsApp forms and animation. */
(() => {
  'use strict';

  try {
    init();
  } catch (err) {
    console.error('[Lanka Auto Mart]', err);
  }

  function init() {
    const $ = (sel, ctx = document) => ctx.querySelector(sel);
    const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
    const root = document.documentElement;

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const gsap = window.gsap;
    const motion = !!(gsap && window.ScrollTrigger) && !reduceMotion;
    if (motion) gsap.registerPlugin(...[window.ScrollTrigger, window.SplitText, window.Flip].filter(Boolean));

    const fmt = (n) => Math.round(n).toLocaleString('en-US');
    const digits = (s) => Number(String(s).replace(/[^\d]/g, '')) || 0;
    // WhatsApp links are built with the shop's number; reuse it for messages made here.
    const waBase = ($('.float-wa') || {}).href ? $('.float-wa').href.split('?')[0] : 'https://wa.me/';
    const waLink = (text) => `${waBase}?text=${encodeURIComponent(text)}`;
    const shop = 'Lanka Auto Mart';

    $$('[data-this-year]').forEach((el) => { el.textContent = new Date().getFullYear(); });

    /* ---------- Header: solid on scroll, tucks away when scrolling down ---------- */
    const header = $('.site-header');
    let lastY = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      header.classList.toggle('is-scrolled', y > 30);
      if (!root.classList.contains('nav-open')) header.classList.toggle('is-hidden', y > lastY && y > 500);
      lastY = y;
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });

    /* ---------- Mobile menu ---------- */
    const toggle = $('.nav-toggle');
    const setNav = (open) => {
      root.classList.toggle('nav-open', open);
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    };
    toggle.addEventListener('click', () => setNav(!root.classList.contains('nav-open')));
    $$('.nav a').forEach((a) => a.addEventListener('click', () => setNav(false)));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setNav(false); });
    document.addEventListener('click', (e) => {
      if (root.classList.contains('nav-open') && !e.target.closest('.nav, .nav-toggle')) setNav(false);
    });

    /* ---------- Floating WhatsApp steps aside at the footer ---------- */
    const floatWa = $('.float-wa');
    const footerBottom = $('.footer-bottom');
    if (floatWa && footerBottom && 'IntersectionObserver' in window) {
      new IntersectionObserver(([en]) => floatWa.classList.toggle('is-away', en.isIntersecting)).observe(footerBottom);
    }

    /* ---------- Range sliders show their fill ---------- */
    const paintRange = (r) => r.style.setProperty('--fill', `${((r.value - r.min) / (r.max - r.min)) * 100}%`);
    $$('input[type="range"]').forEach((r) => { paintRange(r); r.addEventListener('input', () => paintRange(r)); });

    /* ---------- Leasing calculator ---------- */
    $$('[data-lease]').forEach((box) => {
      const f = (name) => box.querySelector(`[name="${name}"]`);
      const out = (key) => box.querySelector(`[data-out="${key}"]`);
      const price = f('price');
      const down = f('down');
      const rate = f('rate');
      const ask = box.querySelector('[data-lease-wa]');
      const shown = { monthly: 0 };

      const calc = () => {
        const p = digits(price.value);
        const d = Number(down.value);
        const r = Number(rate.value);
        const m = Number(box.querySelector('[name="months"]:checked').value);
        const downAmt = p * d / 100;
        const financed = p - downAmt;
        const interest = financed * (r / 100) * (m / 12);
        const monthly = m ? (financed + interest) / m : 0;
        out('downPct').textContent = `${d}%`;
        out('ratePct').textContent = `${r}%`;
        out('downAmt').textContent = `Rs. ${fmt(downAmt)}`;
        out('financed').textContent = `Rs. ${fmt(financed)}`;
        out('interest').textContent = `Rs. ${fmt(interest)}`;
        out('total').textContent = `Rs. ${fmt(downAmt + financed + interest)}`;
        if (motion) {
          gsap.to(shown, { monthly, duration: 0.6, ease: 'power3.out', overwrite: true, onUpdate: () => { out('monthly').textContent = fmt(shown.monthly); } });
        } else {
          out('monthly').textContent = fmt(monthly);
        }
        if (ask) {
          ask.href = waLink(`Hello ${shop}, I'd like to ask about leasing.\nVehicle price: Rs. ${fmt(p)}\nDown payment: Rs. ${fmt(downAmt)} (${d}%)\nPeriod: ${m} months\nMy estimate: about Rs. ${fmt(monthly)} a month`);
        }
      };
      price.addEventListener('input', () => {
        const pos = price.value.length - price.selectionStart;
        const n = digits(price.value);
        price.value = n ? fmt(n) : '';
        price.setSelectionRange(price.value.length - pos, price.value.length - pos);
        calc();
      });
      box.addEventListener('input', (e) => { if (e.target !== price) calc(); });
      box.addEventListener('change', calc);
      calc();
    });

    /* ---------- Forms that send a WhatsApp message ---------- */
    $$('[data-wa-form]').forEach((form) => {
      const status = $('.form-status', form);
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        let bad = null;
        $$('[required]', form).forEach((el) => {
          const ok = el.value.trim() !== '';
          el.classList.toggle('is-invalid', !ok);
          el.setAttribute('aria-invalid', String(!ok));
          if (!ok && !bad) bad = el;
        });
        if (bad) {
          status.textContent = 'Please add your name and phone number.';
          status.className = 'form-status is-error';
          bad.focus();
          return;
        }
        const lines = [];
        $$('input, select, textarea', form).forEach((el) => {
          if (!el.name || (el.type === 'radio' && !el.checked)) return;
          const v = el.value.trim();
          if (v) lines.push(`${el.name}: ${v}`);
        });
        window.open(waLink(`Hello ${shop} (${form.dataset.waTitle || 'website'}),\n${lines.join('\n')}`), '_blank', 'noopener');
        status.textContent = 'Opening WhatsApp with your message…';
        status.className = 'form-status is-success';
      });
      form.addEventListener('input', (e) => {
        if (e.target.classList.contains('is-invalid') && e.target.value.trim()) {
          e.target.classList.remove('is-invalid');
          e.target.removeAttribute('aria-invalid');
        }
      });
    });

    /* ---------- Vehicle page: gallery + share ---------- */
    const mainImg = $('.g-main-img');
    $$('.g-thumb').forEach((t) => t.addEventListener('click', () => {
      $$('.g-thumb').forEach((o) => o.classList.toggle('is-active', o === t));
      if (mainImg) mainImg.src = t.dataset.src;
    }));
    $$('[data-share]').forEach((btn) => btn.addEventListener('click', async () => {
      const data = { title: document.title, url: window.location.href };
      try {
        if (navigator.share) { await navigator.share(data); return; }
        await navigator.clipboard.writeText(data.url);
        btn.setAttribute('aria-label', 'Link copied');
        btn.classList.add('is-copied');
        setTimeout(() => { btn.classList.remove('is-copied'); btn.setAttribute('aria-label', 'Share this three wheeler'); }, 2000);
      } catch (_) { /* share sheet closed */ }
    }));

    /* ---------- Stock page: filter, search and sort ---------- */
    const grid = $('[data-stock]');
    if (grid) {
      const form = $('[data-filters]');
      const cards = $$('.v-card', grid);
      const chips = $$('.chip', form);
      const countEl = $('[data-count]');
      const countLabel = $('[data-count-label]');
      const empty = $('[data-empty]');
      const clearBtns = $$('[data-clear]');
      const field = (n) => form.elements[n];
      const params = new URLSearchParams(window.location.search);

      // Start from the link's filters (the home page search sends brand / max / from)
      ['q', 'max', 'from', 'stroke', 'sort'].forEach((n) => { if (params.get(n) && field(n)) field(n).value = params.get(n); });
      if (params.get('sold')) field('sold').checked = true;
      let brand = params.get('brand') || '';
      const setBrand = (b) => {
        brand = b;
        chips.forEach((c) => { const on = c.dataset.brand === b; c.classList.toggle('is-active', on); c.setAttribute('aria-pressed', String(on)); });
      };
      setBrand(chips.some((c) => c.dataset.brand === brand) ? brand : '');

      const apply = (animate) => {
        const q = field('q').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
        const max = Number(field('max').value) || Infinity;
        const from = Number(field('from').value) || 0;
        const stroke = field('stroke').value;
        const sort = field('sort').value;
        const showSold = field('sold').checked;
        const state = animate && motion && window.Flip ? window.Flip.getState(cards) : null;

        let shown = 0;
        cards.forEach((c) => {
          const d = c.dataset;
          const ok = (!brand || d.brand === brand) && Number(d.price) <= max && Number(d.year) >= from &&
            (!stroke || d.stroke === stroke) && (showSold || d.status !== 'sold') && q.every((w) => d.search.includes(w));
          c.hidden = !ok;
          if (ok) shown += 1;
        });
        const sorted = cards.slice();
        const by = {
          'price-asc': (a, b) => a.dataset.price - b.dataset.price,
          'price-desc': (a, b) => b.dataset.price - a.dataset.price,
          'year-desc': (a, b) => b.dataset.year - a.dataset.year,
          'km-asc': (a, b) => a.dataset.km - b.dataset.km,
        }[sort];
        if (by) sorted.sort(by);
        sorted.forEach((c) => grid.appendChild(c));

        countEl.textContent = shown;
        countLabel.textContent = `three wheeler${shown === 1 ? '' : 's'}${showSold ? '' : ' available'}`;
        empty.hidden = shown > 0;
        const filtered = brand || q.length || field('max').value || field('from').value || stroke || showSold || sort;
        clearBtns.forEach((b) => { if (!b.closest('[data-empty]')) b.hidden = !filtered; });

        const url = new URLSearchParams();
        if (brand) url.set('brand', brand);
        ['q', 'max', 'from', 'stroke', 'sort'].forEach((n) => { if (field(n).value.trim()) url.set(n, field(n).value.trim()); });
        if (showSold) url.set('sold', '1');
        history.replaceState(null, '', `${window.location.pathname}${url.toString() ? `?${url}` : ''}`);

        if (state) {
          window.Flip.from(state, {
            duration: 0.5,
            ease: 'power2.inOut',
            absolute: true,
            onEnter: (els) => gsap.fromTo(els, { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.45 }),
            onLeave: (els) => gsap.to(els, { opacity: 0, scale: 0.94, duration: 0.3 }),
          });
        }
      };

      chips.forEach((c) => c.addEventListener('click', () => { setBrand(c.dataset.brand); apply(true); }));
      form.addEventListener('submit', (e) => { e.preventDefault(); apply(true); });
      form.addEventListener('change', (e) => { if (e.target.name !== 'q') apply(true); });
      let typing = 0;
      field('q').addEventListener('input', () => { clearTimeout(typing); typing = setTimeout(() => apply(true), 180); });
      clearBtns.forEach((b) => b.addEventListener('click', () => {
        form.reset();
        setBrand('');
        apply(true);
      }));
      apply(false);
    }

    /* ---------- Counters ---------- */
    const counters = $$('[data-count-to]');

    if (!motion) return;

    /* ==================================================================
       GSAP motion
       ================================================================== */
    const { ScrollTrigger, SplitText } = window;
    root.classList.add('gsap-on');

    // Home hero: the three wheeler drives in; wheels keep turning as the road rolls
    const heroTuk = $('.hero-tuk');
    if (heroTuk) {
      const tl = gsap.timeline({ defaults: { ease: 'expo.out' } });
      const title = $('[data-hero-title]');
      if (SplitText && title) {
        const split = SplitText.create(title, { type: 'words', mask: 'words' });
        tl.from(split.words, { yPercent: 110, duration: 1.1, stagger: 0.06 }, 0.1);
      }
      tl.from('.kicker', { opacity: 0, y: 20, duration: 0.9 }, 0)
        .from('.hero-ta, .hero-lead, .hero-cta', { opacity: 0, y: 24, duration: 1, stagger: 0.1 }, 0.45)
        .from('.hero-sun', { scale: 0.6, opacity: 0, transformOrigin: '50% 50%', duration: 1.8 }, 0.1)
        .from(heroTuk, { x: -620, duration: 2.2, ease: 'power3.out' }, 0.3)
        .from('.quick-search', { opacity: 0, y: 40, duration: 1.1 }, 0.9);
      gsap.to('.hero-wheel', { rotation: 360, transformOrigin: '50% 50%', duration: 0.7, ease: 'none', repeat: -1 });
      gsap.to(heroTuk, { y: -3, duration: 0.35, ease: 'sine.inOut', yoyo: true, repeat: -1, delay: 2.4 });
      gsap.to('.hero-scene', { yPercent: 10, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    }

    // Inner page titles
    const pageTitle = $('.page-title');
    if (pageTitle && SplitText) {
      const split = SplitText.create(pageTitle, { type: 'words', mask: 'words' });
      gsap.from(split.words, { yPercent: 110, duration: 1, ease: 'expo.out', stagger: 0.06, delay: 0.1 });
      gsap.from('.crumbs, .page-ta', { opacity: 0, y: 16, duration: 0.8, stagger: 0.1, delay: 0.2 });
    }

    // Highlighter sweep under the yellow words
    $$('.h2 em, .page-title em, .hero-title em').forEach((em) => {
      gsap.fromTo(em, { '--hl': 0 }, { '--hl': 1, duration: 0.9, ease: 'power3.out', delay: em.closest('.hero, .page-head') ? 0.8 : 0, scrollTrigger: { trigger: em, start: 'top 88%', once: true } });
    });

    // Fade-up reveals and card entrances (skip anything that's on the vehicle page's first screen)
    const reveal = $$('[data-reveal]:not(.quick-search), [data-cards] .v-card, .vd-info > *, .vd-gallery');
    gsap.set(reveal, { opacity: 0, y: 40 });
    ScrollTrigger.batch(reveal, {
      start: 'top 92%',
      once: true,
      onEnter: (batch) => gsap.to(batch, { opacity: 1, y: 0, duration: 0.9, ease: 'expo.out', stagger: 0.08, overwrite: true }),
    });
    const stockCards = $$('[data-stock] .v-card:not([hidden])');
    gsap.from(stockCards.slice(0, 8), { opacity: 0, y: 40, duration: 0.8, ease: 'expo.out', stagger: 0.06, delay: 0.2 });

    // Step numbers pop in
    $$('.step-n').forEach((n) => gsap.from(n, { scale: 0.4, rotate: -30, duration: 0.8, ease: 'back.out(2)', scrollTrigger: { trigger: n, start: 'top 90%', once: true } }));

    // Counters
    counters.forEach((el) => {
      const end = Number(el.dataset.countTo) || 0;
      const obj = { v: 0 };
      gsap.to(obj, { v: end, duration: 1.4, ease: 'power2.out', scrollTrigger: { trigger: el, start: 'top 95%', once: true }, onUpdate: () => { el.textContent = Math.round(obj.v); } });
    });

    // Sell band: the two three wheelers swap places on scroll
    if ($('.sell-art')) {
      gsap.timeline({ scrollTrigger: { trigger: '.sell-band', start: 'top 80%', end: 'bottom 40%', scrub: 1 } })
        .fromTo('.sell-tuk:not(.sell-tuk--back)', { x: 80 }, { x: 0, ease: 'none' }, 0)
        .fromTo('.sell-tuk--back', { x: -40 }, { x: 10, ease: 'none' }, 0)
        .fromTo('.sell-swap', { rotate: -180 }, { rotate: 0, ease: 'none' }, 0);
    }

    window.addEventListener('load', () => ScrollTrigger.refresh());
  }
})();
