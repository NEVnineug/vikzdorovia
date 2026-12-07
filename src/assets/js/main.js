/* Вік здоров'я — site scripts (vanilla, no dependencies) */
(function () {
  'use strict';
  var d = document, html = d.documentElement;
  var ROOT = html.getAttribute('data-root') || '';
  var CFG = window.VZ_CONFIG || {};
  var $ = function (s, c) { return (c || d).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* --- local preview: make folder links open index.html when browsing from disk */
  if (location.protocol === 'file:') {
    $$('a[href]').forEach(function (a) {
      var h = a.getAttribute('href');
      if (!/^(https?:|mailto:|tel:|#|javascript:)/.test(h)) {
        var parts = h.split('#');
        if (/\/$/.test(parts[0]) || parts[0] === '' && parts.length === 1) parts[0] = (parts[0] || './') + 'index.html';
        a.setAttribute('href', parts.join('#'));
      }
    });
  }

  /* --- scroll lock helpers */
  var locks = 0;
  function lock() { if (locks++ === 0) d.body.classList.add('is-locked'); }
  function unlock() { if (--locks <= 0) { locks = 0; d.body.classList.remove('is-locked'); } }

  /* --- header state, mobile CTA, back-to-top */
  var header = $('.header'), mcta = $('.mobile-cta'), toTop = $('.to-top');
  var ticking = false;
  function onScroll() {
    var y = window.scrollY;
    if (header) header.classList.toggle('is-scrolled', y > 8);
    if (mcta) mcta.classList.toggle('is-visible', y > 420);
    if (toTop) toTop.classList.toggle('is-visible', y > 1400);
    ticking = false;
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' }); });

  /* --- desktop navigation dropdowns */
  var items = $$('.nav__item[data-dropdown]');
  var closeTimer;
  function closeAll(except) {
    items.forEach(function (it) {
      if (it !== except) { it.classList.remove('is-open'); var b = $('.nav__link', it); if (b) b.setAttribute('aria-expanded', 'false'); }
    });
  }
  items.forEach(function (it) {
    var btn = $('.nav__link', it);
    function open() { clearTimeout(closeTimer); closeAll(it); it.classList.add('is-open'); btn.setAttribute('aria-expanded', 'true'); }
    function close() { it.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }
    it.addEventListener('mouseenter', function () { if (window.matchMedia('(hover: hover)').matches) open(); });
    it.addEventListener('mouseleave', function () { closeTimer = setTimeout(close, 160); });
    btn.addEventListener('click', function (e) { e.preventDefault(); it.classList.contains('is-open') ? close() : open(); });
    it.addEventListener('focusout', function (e) { if (!it.contains(e.relatedTarget)) close(); });
  });
  d.addEventListener('click', function (e) { if (!e.target.closest('.nav__item')) closeAll(); });

  /* --- mobile drawer */
  var drawer = $('.drawer');
  function openDrawer() { if (!drawer) return; drawer.classList.add('is-open'); drawer.setAttribute('aria-hidden', 'false'); lock(); var f = $('.drawer__head button', drawer); f && f.focus(); }
  function closeDrawer() { if (!drawer || !drawer.classList.contains('is-open')) return; drawer.classList.remove('is-open'); drawer.setAttribute('aria-hidden', 'true'); unlock(); var b = $('.burger'); b && b.focus(); }
  $$('[data-drawer-open]').forEach(function (b) { b.addEventListener('click', openDrawer); });
  $$('[data-drawer-close]').forEach(function (b) { b.addEventListener('click', closeDrawer); });

  /* --- booking modal */
  var modal = $('#book-modal'), lastFocus;
  function openBook(opts) {
    if (!modal) return;
    opts = opts || {};
    closeDrawer();
    var wrap = $('.book-wrap', modal); wrap && wrap.classList.remove('is-sent');
    var sel = $('select[name="posluga"]', modal);
    if (sel && opts.service) {
      var found = false;
      $$('option', sel).forEach(function (o) { if (o.value === opts.service) { found = true; } });
      if (!found) { var o = d.createElement('option'); o.value = o.textContent = opts.service; sel.appendChild(o); }
      sel.value = opts.service;
    }
    var com = $('textarea[name="comment"]', modal);
    if (com && opts.doctor) com.value = 'Бажаю записатися до лікаря: ' + opts.doctor;
    var title = $('#book-modal-title', modal);
    if (title) title.textContent = opts.title || title.getAttribute('data-default');
    lastFocus = d.activeElement;
    modal.classList.add('is-open'); modal.setAttribute('aria-hidden', 'false'); lock();
    setTimeout(function () { var i = $('input[name="name"]', modal); i && i.focus(); }, 60);
  }
  function closeBook() { if (!modal || !modal.classList.contains('is-open')) return; modal.classList.remove('is-open'); modal.setAttribute('aria-hidden', 'true'); unlock(); lastFocus && lastFocus.focus && lastFocus.focus(); }
  d.addEventListener('click', function (e) {
    var t = e.target.closest('[data-book], a[href="#book"], .link-book');
    if (t) {
      e.preventDefault();
      openBook({ service: t.getAttribute('data-service') || (d.body.getAttribute('data-service') || ''), doctor: t.getAttribute('data-doctor') || '', title: t.getAttribute('data-title') || '' });
    }
  });
  if (modal) {
    $$('[data-modal-close]', modal).forEach(function (b) { b.addEventListener('click', closeBook); });
    modal.addEventListener('mousedown', function (e) { if (e.target === modal) closeBook(); });
    // focus trap
    modal.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var f = $$('a[href], button:not([disabled]), input, select, textarea', modal).filter(function (x) { return x.offsetParent !== null; });
      if (!f.length) return;
      if (e.shiftKey && d.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && d.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
    });
  }
  if (location.hash === '#book') setTimeout(function () { openBook({}); }, 300);

  /* --- forms: phone mask, validation, submit */
  function formatPhone(v) {
    var digits = v.replace(/\D/g, '');
    if (/^\s*\+?380/.test(v)) digits = digits.slice(3);            // our fixed +380 prefix (or a pasted full number)
    if (digits.length >= 10 && digits.indexOf('380') === 0) digits = digits.slice(3); // full number typed after the prefix
    else if (digits.length >= 3 && digits.indexOf('80') === 0) digits = digits.slice(2);       // old 8-0XX… dialling format
    while (digits.charAt(0) === '0') digits = digits.slice(1);     // local format 0XX… — 0 is the trunk prefix
    digits = digits.slice(0, 9);
    var out = '+380';
    if (digits.length) out += ' (' + digits.slice(0, 2);
    if (digits.length >= 2) out += ')';
    if (digits.length > 2) out += ' ' + digits.slice(2, 5);
    if (digits.length > 5) out += '-' + digits.slice(5, 7);
    if (digits.length > 7) out += '-' + digits.slice(7, 9);
    return out;
  }
  $$('input[type="tel"]').forEach(function (i) {
    i.addEventListener('focus', function () { if (!i.value) i.value = '+380 ('; });
    i.addEventListener('blur', function () { if (i.value.replace(/\D/g, '').length <= 3) i.value = ''; });
    i.addEventListener('input', function () {
      var atEnd = i.selectionStart === i.value.length;
      i.value = formatPhone(i.value);
      if (atEnd) i.setSelectionRange(i.value.length, i.value.length);
    });
  });
  function setInvalid(field, bad) { var f = field.closest('.field'); if (f) f.classList.toggle('is-invalid', bad); field.setAttribute('aria-invalid', bad ? 'true' : 'false'); }
  $$('form[data-ajax]').forEach(function (form) {
    form.setAttribute('novalidate', '');
    var status = $('.form__status', form);
    form.addEventListener('input', function (e) { if (e.target.closest('.is-invalid')) validate(e.target); });
    function validate(el) {
      var bad = false;
      if (el.name === 'name') bad = el.value.trim().length < 2;
      if (el.name === 'phone') bad = el.value.replace(/\D/g, '').length !== 12;
      if (el.name === 'email' && el.value) bad = !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value);
      setInvalid(el, bad); return !bad;
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var ok = true, first;
      $$('input[name="name"], input[name="phone"], input[name="email"]', form).forEach(function (el) { if (!validate(el)) { ok = false; first = first || el; } });
      if (!ok) { first.focus(); return; }
      var btn = $('button[type="submit"]', form), label = btn.innerHTML;
      btn.disabled = true; btn.innerHTML = 'Надсилаємо…';
      if (status) { status.className = 'form__status'; status.textContent = ''; }
      var body = new URLSearchParams();
      body.append('action', 'ajax_order');
      ['name', 'phone', 'posluga', 'comment', 'email'].forEach(function (n) { var f = form.elements[n]; body.append(n, f ? f.value : ''); });
      var src = form.getAttribute('data-source'); if (src) body.set('comment', '[' + src + '] ' + body.get('comment'));
      fetch(CFG.endpoint || '/wp-admin/admin-ajax.php', { method: 'POST', body: body, headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' } })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (t) {
          if (!t || t === '0' || t === 'false') throw new Error('empty');
          var wrap = form.closest('.book-wrap');
          form.reset();
          if (wrap) wrap.classList.add('is-sent');
          else if (status) { status.className = 'form__status is-ok'; status.textContent = 'Дякуємо! Ми передзвонимо вам найближчим часом.'; }
        })
        .catch(function () {
          if (status) { status.className = 'form__status is-err'; status.innerHTML = 'Повідомлення не відправлено. Спробуйте пізніше або зателефонуйте: <a href="tel:+380953327814">(095) 332-78-14</a>.'; }
        })
        .then(function () { btn.disabled = false; btn.innerHTML = label; });
    });
  });

  /* --- search (lazy index) */
  var index = null, loading = null;
  function loadIndex() {
    if (index) return Promise.resolve(index);
    if (loading) return loading;
    loading = new Promise(function (res) {
      var s = d.createElement('script'); s.src = ROOT + 'assets/js/search-index.js?v=' + (CFG.v || '1'); s.async = true;
      s.onload = s.onerror = function () { res(window.VZ_INDEX || []); };
      d.head.appendChild(s);
    }).then(function (j) {
      index = j.map(function (x) { x.n = norm(x.t); x.ns = norm(x.s || ''); return x; }); return index;
    });
    return loading;
  }
  function norm(s) { return (s || '').toLowerCase().replace(/[’'ʼ`"«»“”]/g, '').replace(/ё/g, 'е').replace(/\s+/g, ' ').trim(); }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function search(q) {
    var n = norm(q); if (!n) return [];
    var words = n.split(' ');
    var res = [];
    index.forEach(function (x) {
      var score = 0;
      if (x.n.indexOf(n) === 0) score = 100;
      else if ((' ' + x.n).indexOf(' ' + n) >= 0) score = 80;
      else if (x.n.indexOf(n) >= 0) score = 60;
      else if (words.every(function (w) { return x.n.indexOf(w) >= 0 || x.ns.indexOf(w) >= 0; })) score = 40;
      else if (n.length > 3 && x.ns.indexOf(n) >= 0) score = 20;
      if (score) res.push({ x: x, s: score + (x.w || 0) - x.t.length / 100 });
    });
    res.sort(function (a, b) { return b.s - a.s; });
    return res.slice(0, 12).map(function (r) { return r.x; });
  }
  function highlight(t, q) {
    var n = norm(q), i = norm(t).indexOf(n);
    if (!n || i < 0 || norm(t).length !== t.length) return esc(t);
    return esc(t.slice(0, i)) + '<mark>' + esc(t.slice(i, i + n.length)) + '</mark>' + esc(t.slice(i + n.length));
  }
  $$('.search[data-search]').forEach(function (box) {
    var input = $('.search__input', box), list = $('.search__results', box), active = -1, results = [];
    var inPalette = !!box.closest('.palette');
    function render(q) {
      results = search(q); active = results.length ? 0 : -1;
      if (!q.trim()) { box.classList.toggle('is-open', inPalette); list.innerHTML = inPalette ? defaultList() : ''; input.setAttribute('aria-expanded', inPalette ? 'true' : 'false'); return; }
      if (!results.length) {
        list.innerHTML = '<div class="search__empty">Нічого не знайдено за запитом «' + esc(q) + '». Перегляньте <a href="' + ROOT + 'services/">усі послуги</a> або <a href="#book" data-book>залиште заявку</a> — адміністратор підкаже.</div>';
      } else {
        list.innerHTML = results.map(function (x, i) {
          return '<a class="search__opt" role="option" id="' + box.id + '-o' + i + '" aria-selected="' + (i === 0) + '" href="' + ROOT + x.u + '"><span>' + highlight(x.t, q) + '</span><small>' + esc(x.k) + '</small></a>';
        }).join('');
      }
      box.classList.add('is-open'); input.setAttribute('aria-expanded', 'true');
    }
    function defaultList() {
      var pop = (index || []).filter(function (x) { return x.pop; }).slice(0, 8);
      if (!pop.length) return '';
      return '<div class="search__hint">Популярні напрямки</div>' + pop.map(function (x) { return '<a class="search__opt" role="option" href="' + ROOT + x.u + '"><span>' + esc(x.t) + '</span><small>' + esc(x.k) + '</small></a>'; }).join('');
    }
    function move(dir) {
      var opts = $$('.search__opt', list); if (!opts.length) return;
      active = (active + dir + opts.length) % opts.length;
      opts.forEach(function (o, i) { o.setAttribute('aria-selected', i === active); });
      opts[active].scrollIntoView({ block: 'nearest' });
      input.setAttribute('aria-activedescendant', opts[active].id || '');
    }
    input.addEventListener('focus', function () { loadIndex().then(function () { render(input.value); }); });
    input.addEventListener('input', function () { loadIndex().then(function () { render(input.value); }); });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); move(1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
      else if (e.key === 'Enter') {
        e.preventDefault();
        var opts = $$('.search__opt', list);
        if (opts[active]) location.href = opts[active].href;
      } else if (e.key === 'Escape' && !inPalette) { box.classList.remove('is-open'); input.blur(); }
    });
    d.addEventListener('click', function (e) { if (!inPalette && !box.contains(e.target)) { box.classList.remove('is-open'); input.setAttribute('aria-expanded', 'false'); } });
    $$('[data-fill]', box.parentNode).forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); input.value = a.getAttribute('data-fill'); input.focus(); loadIndex().then(function () { render(input.value); }); });
    });
  });
  var palette = $('.palette');
  function openPalette() { if (!palette) return; palette.classList.add('is-open'); lock(); var i = $('.search__input', palette); i.value = ''; i.focus(); }
  function closePalette() { if (!palette || !palette.classList.contains('is-open')) return; palette.classList.remove('is-open'); unlock(); }
  $$('[data-palette]').forEach(function (b) { b.addEventListener('click', function () { closeDrawer(); openPalette(); }); });
  if (palette) palette.addEventListener('mousedown', function (e) { if (e.target === palette) closePalette(); });

  /* --- global keys */
  d.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { closeBook(); closeDrawer(); closePalette(); closeAll(); closeLightbox(); }
    if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(d.activeElement.tagName))) { e.preventDefault(); openPalette(); }
  });

  /* --- tabs */
  $$('[data-tabs]').forEach(function (wrap) {
    var tabs = $$('[role="tab"]', wrap);
    function select(t) {
      tabs.forEach(function (x) {
        var on = x === t; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1;
        var p = d.getElementById(x.getAttribute('aria-controls')); if (p) p.hidden = !on;
      });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        var k = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
        if (k) { e.preventDefault(); var n = tabs[(i + k + tabs.length) % tabs.length]; n.focus(); select(n); }
      });
    });
  });

  /* --- carousel */
  $$('[data-carousel]').forEach(function (c) {
    var track = $('.carousel__track', c), prev = $('[data-prev]', c), next = $('[data-next]', c);
    function upd() { if (!prev) return; prev.disabled = track.scrollLeft < 4; next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4; }
    function go(dir) { var card = track.firstElementChild; var w = card ? card.getBoundingClientRect().width + 18 : 300; track.scrollBy({ left: dir * w * Math.max(1, Math.floor(track.clientWidth / w)), behavior: reduce ? 'auto' : 'smooth' }); }
    prev && prev.addEventListener('click', function () { go(-1); });
    next && next.addEventListener('click', function () { go(1); });
    track.addEventListener('scroll', function () { requestAnimationFrame(upd); }, { passive: true });
    window.addEventListener('resize', upd); upd();
  });

  /* --- filterable lists (doctors, articles) */
  $$('[data-filter-list]').forEach(function (wrap) {
    var list = $(wrap.getAttribute('data-filter-list'));
    var chips = $$('[data-filter]', wrap), q = $('input[data-filter-q]', wrap), empty = $('.no-results', list.parentNode);
    var counter = $('[data-count]', wrap);
    var cur = '*';
    function apply() {
      var n = q ? norm(q.value) : '', shown = 0;
      $$('[data-tags]', list).forEach(function (el) {
        var okTag = cur === '*' || (' ' + el.getAttribute('data-tags') + ' ').indexOf(' ' + cur + ' ') >= 0;
        var okQ = !n || norm(el.getAttribute('data-name') || el.textContent).indexOf(n) >= 0;
        var on = okTag && okQ; el.hidden = !on; if (on) shown++;
      });
      if (empty) empty.classList.toggle('is-visible', !shown);
      if (counter) counter.textContent = shown;
    }
    chips.forEach(function (c) {
      c.addEventListener('click', function () { cur = c.getAttribute('data-filter'); chips.forEach(function (x) { x.setAttribute('aria-pressed', x === c); }); apply(); });
    });
    q && q.addEventListener('input', apply);
    var p = new URLSearchParams(location.search).get('dir');
    if (p) { var c = chips.filter(function (x) { return x.getAttribute('data-filter') === p; })[0]; if (c) c.click(); }
  });

  /* --- price tables */
  $$('.ptable[data-limit]').forEach(function (t) {
    var lim = +t.getAttribute('data-limit'), rows = $$('tr', t);
    if (rows.length <= lim + 2) return;
    rows.forEach(function (r, i) { if (i >= lim) r.classList.add('is-more'); });
    var b = d.createElement('button'); b.type = 'button'; b.className = 'btn btn--ghost btn--sm ptable-more';
    var txt = 'Показати всі ' + rows.length + ' позицій';
    b.textContent = txt;
    b.addEventListener('click', function () { var on = t.classList.toggle('is-expanded'); b.textContent = on ? 'Згорнути' : txt; if (!on) t.scrollIntoView({ block: 'start' }); });
    t.after(b);
  });
  var pq = $('[data-price-q]');
  if (pq) {
    var groups = $$('.price-group'), none = $('.no-results');
    pq.addEventListener('input', function () {
      var n = norm(pq.value), any = false;
      groups.forEach(function (g) {
        var t = $('.ptable', g), hit = 0;
        if (n) t.classList.add('is-expanded'); else t.classList.remove('is-expanded');
        $$('tr', t).forEach(function (r) {
          var cell = r.cells[1]; if (!cell.hasAttribute('data-raw')) cell.setAttribute('data-raw', cell.textContent);
          var raw = cell.getAttribute('data-raw'), i = norm(raw).indexOf(n);
          var ok = !n || i >= 0 || norm(g.getAttribute('data-title')).indexOf(n) >= 0;
          r.classList.toggle('is-hidden', !ok);
          cell.innerHTML = n && i >= 0 && norm(raw).length === raw.length ? esc(raw.slice(0, i)) + '<mark>' + esc(raw.slice(i, i + n.length)) + '</mark>' + esc(raw.slice(i + n.length)) : esc(raw);
          if (ok) hit++;
        });
        g.hidden = !hit; if (hit) any = true;
        var more = g.querySelector('.ptable-more'); if (more) more.hidden = !!n;
      });
      if (none) none.classList.toggle('is-visible', !any);
    });
  }

  /* --- TOC highlight */
  var toc = $$('.toc a[href^="#"]');
  if (toc.length && 'IntersectionObserver' in window) {
    var map = {};
    toc.forEach(function (a) { var s = d.getElementById(a.getAttribute('href').slice(1)); if (s) map[s.id] = a; });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { toc.forEach(function (a) { a.classList.remove('is-active'); }); map[e.target.id] && map[e.target.id].classList.add('is-active'); } });
    }, { rootMargin: '-30% 0px -60% 0px' });
    Object.keys(map).forEach(function (id) { io.observe(d.getElementById(id)); });
  }

  /* --- YouTube lite */
  $$('.yt[data-yt]').forEach(function (el) {
    var id = el.getAttribute('data-yt');
    el.style.backgroundImage = 'url(https://i.ytimg.com/vi/' + id + '/hqdefault.jpg)';
    el.setAttribute('role', 'button'); el.setAttribute('tabindex', '0');
    if (!el.getAttribute('aria-label')) el.setAttribute('aria-label', 'Відтворити відео');
    el.innerHTML = '<span class="yt__play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg></span>';
    function play() {
      if (el.classList.contains('is-playing')) return;
      el.classList.add('is-playing');
      el.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0" title="' + (el.getAttribute('aria-label') || 'Відео') + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';
    }
    el.addEventListener('click', play);
    el.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); play(); } });
  });

  /* --- lazy map */
  $$('[data-map]').forEach(function (m) {
    function load() { if (m.querySelector('iframe')) return; var f = d.createElement('iframe'); f.src = m.getAttribute('data-map'); f.title = 'Карта: м. Львів, вул. Погулянка, 6'; f.loading = 'lazy'; f.referrerPolicy = 'no-referrer-when-downgrade'; m.appendChild(f); var p = $('.map__placeholder', m); if (p) p.remove(); }
    var b = $('[data-map-load]', m); b && b.addEventListener('click', load);
    if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { load(); io.disconnect(); } }, { rootMargin: '200px' }); io.observe(m); }
  });

  /* --- lightbox */
  var lb, lbImgs = [], lbI = 0;
  function closeLightbox() { if (lb && lb.classList.contains('is-open')) { lb.classList.remove('is-open'); unlock(); } }
  function showLb() { var img = $('img', lb); img.src = lbImgs[lbI].href; img.alt = lbImgs[lbI].getAttribute('data-alt') || ''; $('.lightbox__count', lb).textContent = (lbI + 1) + ' / ' + lbImgs.length; }
  d.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-lightbox]'); if (!a) return;
    e.preventDefault();
    if (!lb) {
      lb = d.createElement('div'); lb.className = 'lightbox'; lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-modal', 'true'); lb.setAttribute('aria-label', 'Перегляд зображення');
      var ic = function (p) { return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>'; };
      lb.innerHTML = '<img alt=""><button class="lightbox__btn lightbox__close" aria-label="Закрити">' + ic('<path d="M18 6 6 18M6 6l12 12"/>') + '</button><button class="lightbox__btn lightbox__prev" aria-label="Попереднє">' + ic('<path d="m15 18-6-6 6-6"/>') + '</button><button class="lightbox__btn lightbox__next" aria-label="Наступне">' + ic('<path d="m9 18 6-6-6-6"/>') + '</button><div class="lightbox__count"></div>';
      d.body.appendChild(lb);
      $('.lightbox__close', lb).onclick = closeLightbox;
      $('.lightbox__prev', lb).onclick = function () { lbI = (lbI - 1 + lbImgs.length) % lbImgs.length; showLb(); };
      $('.lightbox__next', lb).onclick = function () { lbI = (lbI + 1) % lbImgs.length; showLb(); };
      lb.addEventListener('click', function (ev) { if (ev.target === lb) closeLightbox(); });
      d.addEventListener('keydown', function (ev) { if (!lb.classList.contains('is-open')) return; if (ev.key === 'ArrowLeft') $('.lightbox__prev', lb).click(); if (ev.key === 'ArrowRight') $('.lightbox__next', lb).click(); });
    }
    lbImgs = $$('a[data-lightbox="' + a.getAttribute('data-lightbox') + '"]'); lbI = lbImgs.indexOf(a);
    var many = lbImgs.length > 1; $('.lightbox__prev', lb).hidden = $('.lightbox__next', lb).hidden = !many;
    showLb(); lb.classList.add('is-open'); lock(); $('.lightbox__close', lb).focus();
  });

  /* --- opening hours (Europe/Kyiv) */
  $$('[data-open-state]').forEach(function (el) {
    try {
      var now = new Date(new Date().toLocaleString('en-US', { timeZone: 'Europe/Kyiv' }));
      var day = now.getDay(), h = now.getHours() + now.getMinutes() / 60;
      var open = (day >= 1 && day <= 5 && h >= 9 && h < 19) || (day === 6 && h >= 9 && h < 16);
      el.textContent = open ? 'Зараз відчинено' : 'Зараз зачинено';
      el.classList.toggle('is-closed', !open);
      var rows = $$('.hours li'); var idx = day === 0 ? 2 : day === 6 ? 1 : 0; rows[idx] && rows[idx].classList.add('is-today');
    } catch (e) { el.remove(); }
  });

  /* --- reveal on scroll */
  if (!reduce && 'IntersectionObserver' in window) {
    var rio = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('is-in'); rio.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
    $$('.reveal').forEach(function (el) { rio.observe(el); });
  } else { $$('.reveal').forEach(function (el) { el.classList.add('is-in'); }); }
})();
