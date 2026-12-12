(function () {
  try {
    var r = "";
    try { r = new URL(document.referrer).hostname; } catch (e) {}
    var payload = JSON.stringify({ p: location.pathname, r: r });
    if (navigator.sendBeacon) {
      navigator.sendBeacon("https://img.freetv.us.ci/site-stats/ping", payload);
    } else {
      fetch("https://img.freetv.us.ci/site-stats/ping", { method: "POST", body: payload, keepalive: true }).catch(function () {});
    }
  } catch (e) {}
  var pv = document.getElementById("ftv-site-pv"), uv = document.getElementById("ftv-site-uv");
  if (pv && uv) {
    fetch("https://img.freetv.us.ci/site-stats/today.json").then(function (x) { return x.json(); }).then(function (d) {
      pv.textContent = d.pv_total;
      uv.textContent = d.uv_total;
    }).catch(function () {
      var line = document.getElementById("ftv-stats-line");
      if (line) line.style.display = "none";
    });
  }
})();
