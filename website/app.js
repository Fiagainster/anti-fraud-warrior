/* 反诈战士 · 净网行动 — 渐进增强交互。没有框架、没有外部请求。 */
(function () {
  'use strict';

  var doc = document;
  var body = doc.body;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------------------- header -- */
  var header = doc.getElementById('siteHeader');
  if (header) {
    var onScroll = function () {
      header.classList.toggle('is-scrolled', window.scrollY > 12);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* -------------------------------------------------------- mobile menu -- */
  var menuToggle = doc.getElementById('menuToggle');
  var primaryNav = doc.getElementById('primaryNav');
  if (menuToggle && primaryNav && header) {
    var setMenu = function (open) {
      header.classList.toggle('nav-open', open);
      menuToggle.setAttribute('aria-expanded', String(open));
      menuToggle.setAttribute('aria-label', open ? '关闭导航菜单' : '打开导航菜单');
      body.classList.toggle('nav-locked', open);
    };
    menuToggle.addEventListener('click', function () {
      setMenu(menuToggle.getAttribute('aria-expanded') !== 'true');
    });
    primaryNav.addEventListener('click', function (event) {
      if (event.target.closest('a')) setMenu(false);
    });
    doc.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && header.classList.contains('nav-open')) {
        setMenu(false);
        menuToggle.focus();
      }
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1040 && header.classList.contains('nav-open')) setMenu(false);
    });
  }

  /* -------------------------------------------------- reveal on scrolling -- */
  var revealEls = Array.prototype.slice.call(doc.querySelectorAll('[data-reveal]'));
  if (reduceMotion || !('IntersectionObserver' in window)) {
    revealEls.forEach(function (el) { el.classList.add('is-visible'); });
  } else {
    var revealObserver = new IntersectionObserver(function (entries, observer) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -6% 0px' });
    revealEls.forEach(function (el) { revealObserver.observe(el); });
  }

  /* --------------------------------------------- interactive terminal -- */
  var terminalOptions = doc.getElementById('terminalOptions');
  var terminalResult = doc.getElementById('terminalResult');
  var terminalReset = doc.getElementById('terminalReset');
  if (terminalOptions && terminalResult && terminalReset) {
    var choiceDefs = {
      refuse: {
        correct: true,
        text: '拒绝垫付，举报该群',
        kicker: '判断正确 / SHIELD UP',
        title: '防骗盾 +10，蓝卡到手。',
        explain: '刷单返利都是诈骗。先给甜头，再让你垫付，垫出去的钱就是他的本金。',
        stats: ['防骗盾 +10', '蓝卡 ×1']
      },
      pay: {
        correct: false,
        text: '垫付 299，抢下大单',
        kicker: '判断失误 / AMBUSH',
        title: '警惕值 −15，伏击已触发。',
        explain: '垫付 299 就是主动把本金交给对方。看起来马上能提现的数字，只是下一笔垫付的诱饵。',
        stats: ['警惕值 −15', '刷手伏兵 ×2']
      },
      small: {
        correct: false,
        text: '先垫 29 元试试水',
        kicker: '判断失误 / AMBUSH',
        title: '警惕值 −15，伏击已触发。',
        explain: '只做小额单也会被继续引导垫付，没有安全的小单。退出并举报，才是止损。',
        stats: ['警惕值 −15', '刷手伏兵 ×2']
      }
    };

    var answered = false;
    var shuffle = function (list) {
      var copy = list.slice();
      for (var i = copy.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = copy[i];
        copy[i] = copy[j];
        copy[j] = tmp;
      }
      return copy;
    };

    var choose = function (id, chosenButton) {
      if (answered) return;
      answered = true;
      var def = choiceDefs[id];
      var buttons = Array.prototype.slice.call(terminalOptions.querySelectorAll('.choice'));

      buttons.forEach(function (button) {
        var item = choiceDefs[button.dataset.choice];
        button.disabled = true;
        if (item.correct) button.classList.add('is-correct');
        if (button !== chosenButton) {
          if (!item.correct) button.classList.add('is-dim');
          button.removeAttribute('aria-pressed');
        } else {
          button.classList.add('is-picked');
          button.classList.add(item.correct ? 'is-correct' : 'is-wrong');
          button.setAttribute('aria-pressed', 'true');
        }
      });

      terminalResult.classList.remove('is-correct', 'is-wrong');
      terminalResult.classList.add(def.correct ? 'is-correct' : 'is-wrong');
      terminalResult.querySelector('.result-kicker').textContent = def.kicker;
      terminalResult.querySelector('.result-title').textContent = def.title;
      terminalResult.querySelector('.result-explain').textContent = def.explain;
      var stats = terminalResult.querySelector('.result-stats');
      stats.textContent = '';
      def.stats.forEach(function (text) {
        var span = doc.createElement('span');
        span.textContent = text;
        stats.appendChild(span);
      });
      terminalResult.hidden = false;
      terminalReset.hidden = false;
      terminalResult.focus({ preventScroll: true });
    };

    var renderChoices = function () {
      var order = shuffle(Object.keys(choiceDefs));
      terminalOptions.textContent = '';
      order.forEach(function (id, index) {
        var def = choiceDefs[id];
        var button = doc.createElement('button');
        button.type = 'button';
        button.className = 'choice';
        button.dataset.choice = id;
        var key = doc.createElement('span');
        key.className = 'choice-key';
        key.setAttribute('aria-hidden', 'true');
        key.textContent = 'ABC'.charAt(index);
        var label = doc.createElement('span');
        label.textContent = def.text;
        button.appendChild(key);
        button.appendChild(label);
        button.addEventListener('click', function () { choose(id, button); });
        terminalOptions.appendChild(button);
      });
    };

    terminalReset.addEventListener('click', function () {
      answered = false;
      terminalResult.hidden = true;
      terminalResult.className = 'terminal-result';
      terminalReset.hidden = true;
      renderChoices();
      var first = terminalOptions.querySelector('.choice');
      if (first) first.focus({ preventScroll: true });
    });

    renderChoices();
  }

  /* ----------------------------------------------------- weapon viewer -- */
  var weaponPanel = doc.getElementById('weaponPanel');
  var weaponName = doc.getElementById('weaponName');
  var weaponDesc = doc.getElementById('weaponDesc');
  var weaponSlot = doc.getElementById('weaponSlot');
  var weaponTags = doc.getElementById('weaponTags');
  var arsenalImage = doc.getElementById('arsenalImage');
  var arsenalCaption = doc.getElementById('arsenalCaption');
  var arsenalSlot = doc.getElementById('arsenalSlot');
  if (weaponPanel && weaponName && weaponDesc && weaponSlot && weaponTags && arsenalImage && arsenalCaption && arsenalSlot) {
    var tabs = Array.prototype.slice.call(doc.querySelectorAll('.weapon-tab'));
    var tablist = tabs.length ? tabs[0].parentElement : null;
    var stageImage = arsenalImage.parentElement;
    var switchToken = 0;

    tabs.forEach(function (tab) {
      var preload = new Image();
      preload.src = tab.dataset.image;
    });

    var selectTab = function (tab, moveFocus) {
      tabs.forEach(function (item) {
        var active = item === tab;
        item.setAttribute('aria-selected', String(active));
        item.tabIndex = active ? 0 : -1;
      });
      if (moveFocus) tab.focus();

      weaponName.textContent = tab.dataset.name;
      weaponDesc.textContent = tab.dataset.desc;
      weaponSlot.textContent = tab.dataset.slot;
      arsenalSlot.textContent = tab.dataset.slot;
      arsenalCaption.textContent = tab.dataset.caption;
      weaponPanel.setAttribute('aria-labelledby', tab.id);

      weaponTags.textContent = '';
      tab.dataset.tags.split('|').forEach(function (text) {
        var li = doc.createElement('li');
        li.textContent = text;
        weaponTags.appendChild(li);
      });

      if (arsenalImage.getAttribute('src') !== tab.dataset.image) {
        var token = ++switchToken;
        stageImage.classList.add('is-switching');
        arsenalImage.alt = tab.dataset.alt;
        var done = function () {
          if (token === switchToken) stageImage.classList.remove('is-switching');
        };
        arsenalImage.addEventListener('load', done, { once: true });
        arsenalImage.addEventListener('error', done, { once: true });
        arsenalImage.src = tab.dataset.image;
        window.setTimeout(done, 700);
      }
    };

    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () { selectTab(tab, false); });
    });

    if (tablist) {
      tablist.addEventListener('keydown', function (event) {
        var index = tabs.indexOf(doc.activeElement);
        if (index < 0) return;
        var next = null;
        if (event.key === 'ArrowDown' || event.key === 'ArrowRight') next = (index + 1) % tabs.length;
        else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') next = (index - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') next = 0;
        else if (event.key === 'End') next = tabs.length - 1;
        if (next !== null) {
          event.preventDefault();
          selectTab(tabs[next], true);
        }
      });
    }
  }

  /* ----------------------------------------------------- cast selector -- */
  var castDetail = doc.getElementById('castDetail');
  var castCards = Array.prototype.slice.call(doc.querySelectorAll('.cast-card'));
  if (castDetail && castCards.length) {
    var castImage = doc.getElementById('castImage');
    var castArt = castImage.parentElement;
    var castIndex = doc.getElementById('castIndex');
    var castName = doc.getElementById('castName');
    var castReal = doc.getElementById('castReal');
    var castTactic = doc.getElementById('castTactic');
    var castCode = castArt.querySelector('.cast-art-code');
    var castToken = 0;

    castCards.forEach(function (card) {
      var preload = new Image();
      preload.src = card.dataset.image;
    });

    var selectCast = function (card) {
      castCards.forEach(function (item) {
        var active = item === card;
        item.classList.toggle('is-active', active);
        item.setAttribute('aria-pressed', String(active));
      });

      var data = card.dataset;
      castIndex.textContent = data.index + ' / 11';
      castName.textContent = data.name;
      castReal.textContent = data.real;
      castTactic.textContent = data.tactic;
      castDetail.style.setProperty('--cast-accent', data.accent);
      if (castCode) castCode.textContent = 'FZ-' + data.index;

      if (castImage.getAttribute('src') !== data.image) {
        var token = ++castToken;
        castArt.classList.add('is-switching');
        var preload = new Image();
        var show = function () {
          if (token !== castToken) return;
          castImage.src = data.image;
          castImage.alt = data.alt;
          castImage.width = preload.naturalWidth;
          castImage.height = preload.naturalHeight;
          castArt.classList.remove('is-switching');
        };
        preload.addEventListener('load', show, { once: true });
        preload.addEventListener('error', function () {
          if (token === castToken) castArt.classList.remove('is-switching');
        }, { once: true });
        preload.src = data.image;
        if (preload.complete && preload.naturalWidth) show();
      }
    };

    castCards.forEach(function (card) {
      card.addEventListener('click', function () { selectCast(card); });
    });
  }

  /* -------------------------------------------------------- lightbox -- */
  var shots = Array.prototype.slice.call(doc.querySelectorAll('.shot'));
  var lightbox = doc.getElementById('lightbox');
  if (shots.length && lightbox && typeof lightbox.showModal === 'function') {
    var lbImage = doc.getElementById('lightboxImage');
    var lbCaption = doc.getElementById('lightboxCaption');
    var lbCount = doc.getElementById('lightboxCount');
    var lbPrev = doc.getElementById('lightboxPrev');
    var lbNext = doc.getElementById('lightboxNext');
    var lbClose = doc.getElementById('lightboxClose');
    var currentShot = 0;

    var renderLightbox = function (index) {
      currentShot = Math.max(0, Math.min(shots.length - 1, index));
      var shot = shots[currentShot];
      var sourceImg = shot.querySelector('img');
      lbImage.src = shot.dataset.full;
      lbImage.alt = sourceImg ? sourceImg.alt : '';
      lbCaption.textContent = shot.dataset.caption || '';
      lbCount.textContent = String(currentShot + 1).padStart(2, '0') + ' / ' + String(shots.length).padStart(2, '0');
      lbPrev.disabled = currentShot === 0;
      lbNext.disabled = currentShot === shots.length - 1;
    };

    shots.forEach(function (shot, index) {
      shot.addEventListener('click', function () {
        renderLightbox(index);
        lightbox.showModal();
        body.classList.add('modal-open');
      });
    });

    lbClose.addEventListener('click', function () { lightbox.close(); });
    lbPrev.addEventListener('click', function () { renderLightbox(currentShot - 1); });
    lbNext.addEventListener('click', function () { renderLightbox(currentShot + 1); });

    lightbox.addEventListener('keydown', function (event) {
      if (event.key === 'ArrowLeft' && currentShot > 0) {
        event.preventDefault();
        renderLightbox(currentShot - 1);
      } else if (event.key === 'ArrowRight' && currentShot < shots.length - 1) {
        event.preventDefault();
        renderLightbox(currentShot + 1);
      }
    });

    lightbox.addEventListener('click', function (event) {
      if (event.target === lightbox) lightbox.close();
    });

    var closeLightbox = function () {
      body.classList.remove('modal-open');
    };
    lightbox.addEventListener('close', closeLightbox);
    lightbox.addEventListener('cancel', closeLightbox);
  } else if (shots.length) {
    // Very old browsers: no modal dialog. Links remain useful, but inline
    // lightbox is skipped rather than pretending it opened.
    shots.forEach(function (shot) { shot.style.cursor = 'default'; });
  }

  /* --------------------------------------------------- soundtrack button -- */
  var tuneAudio = doc.getElementById('tuneAudio');
  var tuneToggle = doc.getElementById('tuneToggle');
  if (tuneAudio && tuneToggle) {
    var tuneCard = tuneToggle.closest('.tune-card');
    var tuneStrong = tuneToggle.querySelector('.tune-toggle-copy strong');
    tuneAudio.volume = 0.72;

    var setTuneState = function (playing) {
      tuneToggle.setAttribute('aria-pressed', String(playing));
      tuneToggle.setAttribute('aria-label', playing ? '暂停主题曲《净网追缉》' : '播放主题曲《净网追缉》');
      if (tuneStrong) tuneStrong.textContent = playing ? '正在播放' : '试听主题曲';
      if (tuneCard) tuneCard.classList.toggle('is-playing', playing);
    };

    tuneToggle.addEventListener('click', function () {
      if (tuneAudio.paused) {
        var playPromise = tuneAudio.play();
        if (playPromise && typeof playPromise.catch === 'function') {
          playPromise.catch(function () {
            if (tuneStrong) tuneStrong.textContent = '主题曲暂时无法播放';
            setTuneState(false);
          });
        }
      } else {
        tuneAudio.pause();
      }
    });
    tuneAudio.addEventListener('play', function () { setTuneState(true); });
    tuneAudio.addEventListener('pause', function () { setTuneState(false); });
    tuneAudio.addEventListener('ended', function () { setTuneState(false); });
  }

  /* ------------------------------------------------------ checksum copy -- */
  var copyBtn = doc.getElementById('copyChecksum');
  var checksumText = doc.getElementById('checksumText');
  if (copyBtn && checksumText) {
    var hash = checksumText.textContent.trim();
    var resetCopyLabel = function () {
      copyBtn.textContent = '复制';
      copyBtn.setAttribute('aria-label', '复制 SHA-256 校验值');
    };
    copyBtn.addEventListener('click', function () {
      var finish = function (ok) {
        copyBtn.textContent = ok ? '已复制' : '请手动复制';
        copyBtn.setAttribute('aria-label', ok ? 'SHA-256 校验值已复制' : '复制失败，请手动选择校验值');
        window.setTimeout(resetCopyLabel, 1800);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(hash).then(function () { finish(true); }, function () { fallbackCopy(); });
      } else {
        fallbackCopy();
      }
      function fallbackCopy() {
        var area = doc.createElement('textarea');
        area.value = hash;
        area.setAttribute('readonly', '');
        area.style.position = 'fixed';
        area.style.top = '-1000px';
        area.style.opacity = '0';
        doc.body.appendChild(area);
        area.select();
        var ok = false;
        try { ok = doc.execCommand('copy'); } catch (error) { ok = false; }
        area.remove();
        finish(ok);
      }
    });
  }
})();
