/* FreeTV 直卖广告轮播：读取 ads.json，按权重随机选一条渲染到 .ftv-ad 容器。
   无外部依赖；容器预留固定高度防布局抖动；关闭后本会话不再显示。 */
(function () {
  var KEY = 'ftv-ad-closed';
  try { if (sessionStorage.getItem(KEY)) return; } catch (e) {}
  var slots = document.querySelectorAll('.ftv-ad');
  if (!slots.length) return;

  var css = '.ftv-ad{position:relative;border:1px dashed var(--border,#334155);border-radius:12px;'
    + 'min-height:64px;display:flex;align-items:center;justify-content:center;text-align:center;'
    + 'padding:14px 36px 14px 14px;margin:18px 0;background:rgba(56,189,248,.04);font-size:.95rem}'
    + '.ftv-ad .ftv-ad-tag{position:absolute;top:6px;left:10px;font-size:.65rem;color:var(--muted,#94a3b8);letter-spacing:.1em}'
    + '.ftv-ad .ftv-ad-close{position:absolute;top:4px;right:8px;border:0;background:none;cursor:pointer;'
    + 'color:var(--muted,#94a3b8);font-size:1rem;line-height:1;padding:4px}'
    + '.ftv-ad a{font-weight:700;text-decoration:none}'
    + '.ftv-ad img{max-width:100%;height:auto;display:block;margin:0 auto}';
  var st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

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

  function render(slot, ad) {
    if (!ad) { slot.style.display = 'none'; return; }
    var inner = '';
    if (ad.img) {
      inner = '<a href="' + ad.url + '" rel="nofollow sponsored" target="_blank">'
        + '<img src="' + ad.img + '" alt="' + (ad.title || '') + '" loading="lazy"></a>';
    } else {
      inner = '<span>' + (ad.desc || '') + '</span> · '
        + '<a href="' + ad.url + '" rel="nofollow sponsored" target="_blank">' + ad.title + '</a>';
    }
    slot.innerHTML = '<span class="ftv-ad-tag">广告</span>' + inner
      + '<button class="ftv-ad-close" aria-label="关闭广告">×</button>';
    slot.querySelector('.ftv-ad-close').addEventListener('click', function () {
      try { sessionStorage.setItem(KEY, '1'); } catch (e) {}
      document.querySelectorAll('.ftv-ad').forEach(function (s) { s.style.display = 'none'; });
    });
  }

  var bust = Math.floor(Date.now() / 3600000);
  fetch('ads.json?v=' + bust)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var used = null;
      slots.forEach(function (slot) {
        var ad = pick(data.ads || [], used);
        if (ad) used = ad.id;
        render(slot, ad);
      });
    })
    .catch(function () { /* 拉取失败时保留容器内静态兜底内容 */ });
})();
