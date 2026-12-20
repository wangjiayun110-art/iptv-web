/* FreeTV 广告：ads.json 远程开关。
   adsterra.enabled=true 时顶部横幅(响应式728x90/320x50)+底部原生(失败兜底300x250)；
   关闭或拉取失败时回落直卖轮播。改 ads.json 推上线即开关，不用改页面。 */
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

  function renderBanner(slot, cfg, spec) {
    /* invoke.js 用 document.write 写 iframe,动态 append 会失效;
       放进 srcdoc iframe 内同步解析才出画,也避免 atOptions 全局串位 */
    chrome(slot);
    var f = document.createElement('iframe');
    f.width = spec.width; f.height = spec.height;
    f.style.cssText = 'border:0;max-width:100%;display:block;margin:0 auto;overflow:hidden';
    f.setAttribute('scrolling', 'no');
    f.setAttribute('title', '广告');
    f.srcdoc = '<!doctype html><html><head><meta charset="utf-8">'
      + '<style>body{margin:0;overflow:hidden}</style></head><body>'
      + '<script>atOptions={key:"' + spec.key + '",format:"iframe",height:'
      + spec.height + ',width:' + spec.width + ',params:{}};<\/script>'
      + '<script src="//' + cfg.bannerDomain + '/' + spec.key + '/invoke.js"><\/script>'
      + '</body></html>';
    slot.appendChild(f);
    return Promise.resolve();
  }

  function renderNative(slot, cfg) {
    chrome(slot);
    var box = document.createElement('div');
    box.id = 'container-' + cfg.nativeId;
    box.style.cssText = 'width:100%;min-height:90px';
    slot.appendChild(box);
    loadScript('//' + cfg.nativeDomain + '/' + cfg.nativeId + '/invoke.js', slot);
    /* 原生 6 秒无内容则兜底 300x250 */
    setTimeout(function () {
      if (!box.children.length && !box.textContent.trim()) {
        renderBanner(slot, cfg, cfg.banner300x250);
      }
    }, 6000);
  }

  var bust = Math.floor(Date.now() / 3600000);
  fetch('ads.json?v=' + bust)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var cfg = data.adsterra;
      if (cfg && cfg.enabled && cfg.bannerDomain) {
        /* atOptions 是全局变量,多横幅必须串行加载防串位 */
        var chain = Promise.resolve();
        slots.forEach(function (slot) {
          chain = chain.then(function () {
            if (slot.getAttribute('data-ad-slot') === 'footer') {
              if (cfg.nativeId && cfg.nativeId.length > 20) { renderNative(slot, cfg); return null; }
              return renderBanner(slot, cfg, cfg.banner300x250);
            }
            var wide = Math.min(window.innerWidth || 0, slot.clientWidth || 0) >= 760;
            return renderBanner(slot, cfg, wide ? cfg.banner728x90 : cfg.banner320x50);
          });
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
