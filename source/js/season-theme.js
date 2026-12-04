(function () {
  'use strict';

  var root = document.documentElement;
  var SEASONS = ['spring', 'summer', 'autumn', 'winter'];

  function seasonForMonth(month) {
    if (month >= 3 && month <= 5) return 'spring';
    if (month >= 6 && month <= 8) return 'summer';
    if (month >= 9 && month <= 11) return 'autumn';
    return 'winter';
  }

  // 可用 ?season=spring 預覽指定季節；不帶參數時依瀏覽器當下月份自動判定。
  function seasonFromQuery() {
    try {
      var value = new URLSearchParams(window.location.search).get('season');
      return SEASONS.indexOf(value) !== -1 ? value : null;
    } catch (err) {
      return null;
    }
  }

  var override = seasonFromQuery();

  function updateSeason() {
    var season = override || seasonForMonth(new Date().getMonth() + 1);
    if (root.getAttribute('data-season') !== season) {
      root.setAttribute('data-season', season);
    }
  }

  function updateBrowserThemeColor() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (!meta) return;
    var background = getComputedStyle(root).getPropertyValue('--global-bg').trim();
    if (background) meta.setAttribute('content', background);
  }

  updateSeason();
  updateBrowserThemeColor();

  new MutationObserver(updateBrowserThemeColor).observe(root, {
    attributes: true,
    attributeFilter: ['data-theme', 'data-season']
  });

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) return;
    updateSeason();
    updateBrowserThemeColor();
  });
})();
