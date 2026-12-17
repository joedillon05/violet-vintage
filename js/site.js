/* Violet Vintage: motion and behaviour. No build step, no dependencies beyond Lenis (optional). */
(function () {
  'use strict';

  var root = document.documentElement;
  var calm = root.classList.contains('calm');
  var EASE = 'cubic-bezier(.22,1,.36,1)';
  var TRAVEL = 'cubic-bezier(.65,0,.2,1)';
  root.classList.add('ready');

  function $(s, c) { return (c || document).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); }
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

  /* ── Headings split into words, each behind its own mask. Screen readers get the whole line. ── */
  $$('[data-split]').forEach(function (el) {
    var n = 0;
    el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());
    (function walk(node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 1) { walk(child); return; }
        if (child.nodeType !== 3) return;
        var frag = document.createDocumentFragment();
        child.textContent.split(/(\s+)/).forEach(function (part) {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(' ')); return; }
          var w = document.createElement('span'); w.className = 'w'; w.setAttribute('aria-hidden', 'true');
          var i = document.createElement('span'); i.className = 'wi'; i.style.setProperty('--w', n++);
          i.textContent = part; w.appendChild(i); frag.appendChild(w);
        });
        node.replaceChild(frag, child);
      });
    })(el);
  });

  /* ── Reveals: a class when the thing scrolls into view, once ── */
  var revealTargets = $$('[data-reveal], [data-split]:not(.hero-title)');
  var revealsOn = false;
  function startReveals() {
    if (revealsOn) return; revealsOn = true;
    if (calm || !('IntersectionObserver' in window)) {
      revealTargets.forEach(function (el) { el.classList.add('in'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add('in'); io.unobserve(en.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    revealTargets.forEach(function (el) { io.observe(el); });
  }

  /* ── Smooth scroll. Native scrolling stays if Lenis is missing, on touch, or with reduced motion. ── */
  var lenis = null;
  var finePointer = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (!calm && finePointer && typeof window.Lenis === 'function') {
    try { lenis = new window.Lenis({ lerp: 0.115, autoRaf: true }); } catch (e) { lenis = null; }
  }

  var nav = $('#nav');
  function goTo(target, instant) {
    var offset = (nav ? nav.offsetHeight : 0) + 16;
    var top = target.id === 'top' ? 0 : target.getBoundingClientRect().top + window.scrollY - offset;
    if (lenis) lenis.scrollTo(top, { immediate: !!instant, duration: 1.3 });
    else window.scrollTo({ top: top, behavior: instant || calm ? 'auto' : 'smooth' });
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var id = a.getAttribute('href').slice(1);
    var target = id ? document.getElementById(id) : null;
    if (!target) return;
    e.preventDefault();
    if (menu && !menu.hidden) closeMenu(true);
    goTo(target);
    if (history.replaceState) history.replaceState(null, '', id === 'top' ? location.pathname + location.search : '#' + id);
    if (id !== 'top') {
      if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
      target.focus({ preventScroll: true });
    }
  });

  /* ── Things that follow the scroll: nav line, the violet, the seal, the brush stroke, the footer word ── */
  var progressEl = $('.nav-progress');
  var turn = $('.flower-turn');
  var hero = $('.hero');
  var petals = $$('.petal');
  var scrubs = $$('[data-scrub]');
  var steps = $$('.step');
  var stepsWrap = $('.steps-wrap');
  var ticking = false;
  var pointer = { x: 0, y: 0 };

  function update() {
    ticking = false;
    var y = window.scrollY || 0, vh = window.innerHeight;
    var max = document.documentElement.scrollHeight - vh;
    if (nav) nav.classList.toggle('is-stuck', y > 4);
    if (progressEl) progressEl.style.setProperty('--progress', max > 0 ? clamp(y / max).toFixed(4) : '0');

    if (turn && hero && !calm) {
      var hr = hero.getBoundingClientRect();
      if (hr.bottom > -80) {
        var away = clamp(-hr.top / Math.max(hr.height, 1));
        turn.style.setProperty('--rot', (away * 22 + pointer.x * 2.5).toFixed(2) + 'deg');
        turn.style.setProperty('--tx', (pointer.x * 10).toFixed(1) + 'px');
        turn.style.setProperty('--ty', (pointer.y * 8).toFixed(1) + 'px');
        petals.forEach(function (p) { p.style.setProperty('--close', away.toFixed(3)); });
      }
    }

    scrubs.forEach(function (el) {
      var r = el.getBoundingClientRect(), kind = el.getAttribute('data-scrub'), p;
      if (r.bottom < -200 || r.top > vh + 200) return;
      if (kind === 'seal') p = clamp((vh - r.top) / (vh + r.height));
      else if (kind === 'steps') p = clamp((vh * 0.88 - r.top) / (vh * 0.5));
      else p = clamp((vh - r.top) / Math.max(r.height, 1));
      el.style.setProperty('--p', calm ? '1' : p.toFixed(4));
    });

    if (stepsWrap && revealsOn) {
      var wide = window.innerWidth > 900;
      var sp = parseFloat(stepsWrap.style.getPropertyValue('--p')) || 0;
      steps.forEach(function (s) {
        if (s.classList.contains('on')) return;
        var at = parseFloat(s.style.getPropertyValue('--at')) || 0;
        var hit = calm || (wide ? sp >= at + 0.04 : s.getBoundingClientRect().top < vh * 0.86);
        if (hit) s.classList.add('on');
      });
    }
  }
  function requestUpdate() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  window.addEventListener('scroll', requestUpdate, { passive: true });
  window.addEventListener('resize', requestUpdate);

  /* the violet leans a little toward the pointer while it is over the hero */
  if (hero && finePointer && !calm) {
    hero.addEventListener('pointermove', function (e) {
      var r = hero.getBoundingClientRect();
      pointer.x = (e.clientX - r.left) / r.width * 2 - 1;
      pointer.y = (e.clientY - r.top) / r.height * 2 - 1;
      requestUpdate();
    });
    hero.addEventListener('pointerleave', function () { pointer.x = 0; pointer.y = 0; requestUpdate(); });
  }

  /* ── Nav: the dab sits under the section you are in ── */
  var navLinks = {};
  var dab = $('.nav-dab');
  var current = null;
  $$('.nav-links a[href^="#"]').forEach(function (a) { navLinks[a.getAttribute('href').slice(1)] = a; });
  function placeDab() {
    if (!dab) return;
    var a = current && navLinks[current];
    if (!a || !a.offsetParent) { dab.classList.remove('on'); return; }
    var li = a.parentNode;
    dab.style.setProperty('--x', (li.offsetLeft + li.offsetWidth / 2 - 2) + 'px');
    dab.classList.add('on');
  }
  function setCurrent(id) {
    if (id === current) return;
    current = id;
    Object.keys(navLinks).forEach(function (k) {
      if (k === id) navLinks[k].setAttribute('aria-current', 'true'); else navLinks[k].removeAttribute('aria-current');
    });
    placeDab();
  }
  if ('IntersectionObserver' in window) {
    var visible = {};
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting; });
      var ids = Object.keys(navLinks).filter(function (k) { return visible[k]; });
      setCurrent(ids.length ? ids[ids.length - 1] : null);
    }, { rootMargin: '-40% 0px -55% 0px' });
    Object.keys(navLinks).forEach(function (id) { var s = document.getElementById(id); if (s) spy.observe(s); });
  }
  window.addEventListener('resize', placeDab);

  /* ── Pieces on the rail swing a little when you point at them ── */
  if (!calm) {
    $$('.piece a').forEach(function (a) {
      var img = $('img', a);
      if (!img) return;
      a.addEventListener('pointerenter', function (e) {
        if (e.pointerType === 'touch') return;
        var li = a.parentNode;
        if (!li.classList.contains('in') || img.classList.contains('sway') || !li.hasAttribute('data-settled')) return;
        img.classList.add('sway');
      });
      img.addEventListener('animationend', function (e) {
        if (e.animationName === 'hang') a.parentNode.setAttribute('data-settled', '');
        if (e.animationName === 'sway') img.classList.remove('sway');
      });
    });
  }

  /* ── Menu on small screens ── */
  var menu = $('#menu');
  var menuBtn = $('.nav-menu');
  var menuClose = $('.menu-close');
  function openMenu() {
    if (!menu) return;
    menu.hidden = false; menu.classList.add('is-open');
    menuBtn.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
    if (lenis) lenis.stop();
    menuClose.focus();
  }
  function closeMenu(silent) {
    if (!menu || menu.hidden) return;
    menu.hidden = true; menu.classList.remove('is-open');
    menuBtn.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
    if (lenis) lenis.start();
    if (!silent) menuBtn.focus();
  }
  if (menu && menuBtn && menuClose) {
    menuBtn.addEventListener('click', openMenu);
    menuClose.addEventListener('click', function () { closeMenu(); });
    document.addEventListener('keydown', function (e) {
      if (menu.hidden) return;
      if (e.key === 'Escape') { closeMenu(); return; }
      if (e.key !== 'Tab') return;
      var f = $$('a[href], button', menu);
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    window.addEventListener('resize', function () { if (window.innerWidth > 900) closeMenu(true); });
  }

  /* ── The list ── */
  var form = $('#signup-form');
  if (form) {
    var input = $('#email'), note = $('#email-note'), thanks = $('#thanks');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!input.value.trim() || !input.checkValidity()) {
        note.hidden = false; input.setAttribute('aria-invalid', 'true'); input.focus();
        return;
      }
      form.hidden = true; thanks.hidden = false; thanks.focus();
    });
    input.addEventListener('input', function () {
      if (!note.hidden && input.checkValidity()) { note.hidden = true; input.removeAttribute('aria-invalid'); }
    });
  }

  /* ── The opening, and the hand-off to the page ── */
  var flower = $('#flower');
  var core = $('.petal-core');
  var ring = $('.flower-ring');
  var heroTitle = $('.hero-title');

  function heroIn() {
    root.classList.add('hero-in');
    if (heroTitle) heroTitle.classList.add('in');
    startReveals();
    requestUpdate();
  }

  function bloom(delay, dur) {
    if (!flower || !flower.animate) return [];
    var anims = petals.map(function (p, n) {
      return p.animate([{ transform: 'rotate(-75deg) scale(.12)', opacity: 0 }, { opacity: 1, offset: 0.35 }, { transform: 'rotate(0deg) scale(1)', opacity: 1 }],
        { duration: dur, delay: delay + n * 110, easing: EASE, fill: 'backwards' });
    });
    if (core) anims.push(core.animate([{ transform: 'scale(0) rotate(-120deg)', opacity: 0 }, { transform: 'scale(1) rotate(0deg)', opacity: 1 }],
      { duration: dur * 0.8, delay: delay + 380, easing: EASE, fill: 'backwards' }));
    return anims;
  }

  function opening() {
    var wants = root.classList.contains('opening');
    if (!wants || !flower || !flower.animate || window.scrollY > 4) {
      root.classList.remove('opening');
      if (!calm) bloom(80, 900);
      heroIn();
      return;
    }
    try { sessionStorage.setItem('vv-opened', '1'); } catch (e) {}

    var r = flower.getBoundingClientRect();
    var vw = root.clientWidth, vh = window.innerHeight;
    var s = Math.min(vh * 0.36, vw * 0.5) / r.width;
    var dx = vw / 2 - (r.left + r.width * 0.4748);
    var dy = vh * 0.48 - (r.top + r.height * 0.4025);
    var HOLD = 1900, FLY = 1200;
    var anims = bloom(150, 1100);
    var base = 'translate(-50%,-50%) ';
    if (ring) anims.push(ring.animate([
      { opacity: 0, transform: base + 'rotate(55deg)' },
      { opacity: 1, transform: base + 'rotate(4deg)', offset: 0.5, easing: 'linear' },
      { opacity: 1, transform: base + 'rotate(-6deg)', offset: 0.82, easing: 'linear' },
      { opacity: 0, transform: base + 'rotate(-12deg)' }
    ], { duration: 1750, delay: 420, easing: EASE, fill: 'backwards' }));
    anims.push(flower.animate([
      { transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + s + ')' },
      { transform: 'translate(0,0) scale(1)' }
    ], { duration: FLY, delay: HOLD, easing: TRAVEL, fill: 'backwards' }));
    root.classList.add('opening-go');

    var done = false, timers = [];
    var events = ['pointerdown', 'keydown', 'wheel', 'touchmove'];
    function finish() {
      if (done) return; done = true;
      timers.forEach(clearTimeout);
      events.forEach(function (t) { window.removeEventListener(t, skip, true); });
      root.classList.remove('opening', 'opening-go', 'opening-out');
    }
    function skip(e) {
      if (done) return;
      if (e && e.type === 'keydown' && (e.metaKey || e.ctrlKey || e.altKey)) return;
      anims.forEach(function (a) { try { a.finish(); } catch (err) {} });
      root.classList.add('opening-out');
      heroIn();
      timers.forEach(clearTimeout);
      timers = [setTimeout(finish, 500)];
    }
    events.forEach(function (t) { window.addEventListener(t, skip, { capture: true, passive: true }); });
    timers.push(setTimeout(function () { root.classList.add('opening-out'); }, HOLD + 80));
    timers.push(setTimeout(heroIn, HOLD + 380));
    timers.push(setTimeout(finish, HOLD + FLY + 120));
  }

  function start() {
    placeDab();
    update();
    opening();
  }
  /* wait for the type so the words split and measure against the real letters, but never for long */
  var started = false;
  function once() { if (started) return; started = true; start(); }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(once);
  setTimeout(once, 700);
})();
