/* FreeTV 广告：ads.json 远程开关。
   adsterra.enabled=true 时顶部横幅(响应式728x90/320x50)+底部原生；
   Adsterra 对部分地域/无头环境直接返回 0 字节空脚本(无填充)，6 秒内
   没出 iframe 就回落直卖轮播，绝不留空框。改 ads.json 推上线即开关。
   monetag.enabled=true 时另加载 In-Page Push 浮层(zone 见 ads.json)，
   与 Adsterra 并行；不当广告出现改 monetag.enabled=false 推上线即关。 */
(function () {
  var KEY = 'ftv-ad-closed';
  try { if (sessionStorage.getItem(KEY)) return; } catch (e) {}
  var slots = document.querySelectorAll('.ftv-ad');
  if (!slots.length) return;

  var css = '.ftv-ad{position:relative;border:1px dashed var(--border,#334155);border-radius:12px;'
    + 'min-height:64px;display:flex;align-items:center;justify-content:center;text-align:center;'
    + 'padding:18px 36px 10px 14px;margin:18px 0;background:rgba(56,189,248,.04);font-size:.95rem;overflow:hidden}'
    + '.ftv-ad .ftv-ad-tag{position:absolute;top:6px;left:10px;font-size:.65rem;color:var(--muted,#94a3b8);letter-spacing:.1em;z-index:2}'
    + '.ftv-ad .ftv-ad-close{position:absolute;top:4px;right:8px;border:0;background:none;cursor:pointer;'
    + 'color:var(--muted,#94a3b8);font-size:1rem;line-height:1;padding:4px;z-index:2}'
    + '.ftv-ad a{font-weight:700;text-decoration:none}'
    + '.ftv-ad img{max-width:100%;height:auto;display:block;margin:0 auto}'
    + '.ftv-ad iframe{max-width:100%}';
  var st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  function chrome(slot) {
    slot.innerHTML = '<span class="ftv-ad-tag">广告</span>'
      + '<button class="ftv-ad-close" aria-label="关闭广告">×</button>';
    slot.querySelector('.ftv-ad-close').addEventListener('click', function () {
      try { sessionStorage.setItem(KEY, '1'); } catch (e) {}
      document.querySelectorAll('.ftv-ad').forEach(function (s) { s.style.display = 'none'; });
    });
  }

  function pick(ads, excludeId) {
    var pool = ads.filter(function (a) { return a.active && a.id !== excludeId; });
    if (!pool.length) pool = ads.filter(function (a) { return a.active; });
    if (!pool.length) return null;
    var total = pool.reduce(function (s, a) { return s + (a.weight || 1); }, 0);
    var r = Math.random() * total;
    for (var i = 0; i < pool.length; i++) {
      r -= (pool[i].weight || 1);
      if (r <= 0) return pool[i];
    }
    return pool[pool.length - 1];
  }

  function renderDirect(slot, ad) {
    if (!ad) { slot.style.display = 'none'; return; }
    chrome(slot);
    var span = document.createElement('span');
    if (ad.img) {
      span.innerHTML = '<a href="' + ad.url + '" rel="nofollow sponsored" target="_blank">'
        + '<img src="' + ad.img + '" alt="' + (ad.title || '') + '" loading="lazy"></a>';
    } else {
      span.innerHTML = '<span>' + (ad.desc || '') + '</span> · '
        + '<a href="' + ad.url + '" rel="nofollow sponsored" target="_blank">' + ad.title + '</a>';
    }
    slot.appendChild(span);
  }

  function loadScript(src, container) {
    var s = document.createElement('script');
    s.type = 'text/javascript';
    s.async = true;
    s.setAttribute('data-cfasync', 'false');
    s.src = src;
    container.appendChild(s);
    return s;
  }

  function filled(box) {
    /* invoke 出画会往容器里塞 iframe/img/a；只有 script 不算填充 */
    return !!box.querySelector('iframe,img,video,a[href]');
  }

  function watchFill(slot, box, fallbackAd, timeoutMs) {
    return new Promise(function (res) {
      var t0 = Date.now();
      var iv = setInterval(function () {
        if (filled(box)) { clearInterval(iv); res(true); return; }
        if (Date.now() - t0 >= timeoutMs) {
          clearInterval(iv);
          renderDirect(slot, fallbackAd); /* 无填充回落直卖，不留空框 */
          res(false);
        }
      }, 250);
    });
  }

  function renderBanner(slot, cfg, spec, fallbackAd) {
    /* 用后台原代码域名/路径：https://<bannerDomain>/22/<key>
       (旧猜的 highperformanceformat/<key>/invoke.js 返回空脚本) */
    chrome(slot);
    var box = document.createElement('div');
    box.style.cssText = 'width:' + spec.width + 'px;max-width:100%;min-height:' + spec.height + 'px;margin:0 auto';
    slot.appendChild(box);
    window.atOptions = {
      key: spec.key, format: 'iframe',
      height: spec.height, width: spec.width, params: {}
    };
    var sc = loadScript('https://' + cfg.bannerDomain + '/22/' + spec.key, box);
    sc.onerror = function () { renderDirect(slot, fallbackAd); };
    return watchFill(slot, box, fallbackAd, 6000);
  }

  function renderNative(slot, cfg, fallbackAd) {
    /* 后台原代码：https://<nativeDomain>/21/<hash> + container-<hash> */
    chrome(slot);
    var box = document.createElement('div');
    box.id = 'container-' + cfg.nativeId;
    box.style.cssText = 'width:100%;min-height:64px';
    slot.appendChild(box);
    var sc = loadScript('https://' + cfg.nativeDomain + '/21/' + cfg.nativeId, slot);
    sc.onerror = function () { renderDirect(slot, fallbackAd); };
    return watchFill(slot, box, fallbackAd, 6000);
  }

  var bust = Math.floor(Date.now() / 300000);
  fetch('ads.json?v=' + bust)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var mon = data.monetag;
      if (mon && mon.enabled && mon.zone && mon.src) {
        var ms = document.createElement('script');
        ms.dataset.zone = mon.zone;
        ms.src = mon.src;
        (document.documentElement || document.body).appendChild(ms);
      }
      var cfg = data.adsterra;
      if (cfg && cfg.enabled && cfg.bannerDomain) {
        /* 顶部横幅(atOptions 全局,只此一个)与底部原生并行；
           每槽预选一条直卖作无填充兜底，两槽不重样 */
        var usedFb = null;
        slots.forEach(function (slot) {
          var fb = pick(data.ads || [], usedFb);
          if (fb) usedFb = fb.id;
          if (slot.getAttribute('data-ad-slot') === 'footer') {
            if (cfg.nativeId && cfg.nativeId.length > 20) renderNative(slot, cfg, fb);
            else renderDirect(slot, fb);
            return;
          }
          var wide = Math.min(window.innerWidth || 0, slot.clientWidth || 0) >= 760;
          renderBanner(slot, cfg, wide ? cfg.banner728x90 : cfg.banner320x50, fb);
        });
        return;
      }
      var used = null;
      slots.forEach(function (slot) {
        var ad = pick(data.ads || [], used);
        if (ad) used = ad.id;
        renderDirect(slot, ad);
      });
    })
    .catch(function () { /* 拉取失败保留静态兜底 */ });
})();
