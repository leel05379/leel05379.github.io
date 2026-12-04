'use strict';

/*
 * Butterfly 會把 theme_color 設定的顏色直接編譯成靜態色碼。
 * 這裡在路由產生後、寫入 public 前，把主題色替換成季節 CSS 變數，
 * 讓 accent、連結、按鈕、選取色等都能跟著季節切換。
 */
const COLOR_REPLACEMENTS = [
  [/#6366f1/gi, 'var(--season-accent)'],
  [/#8b5cf6/gi, 'var(--season-accent-2)'],
  [/#f43f5e/gi, 'var(--season-accent-strong)'],
  [/#4f46e5/gi, 'var(--season-link)'],
  [/#c7d2fe/gi, 'var(--season-soft-strong)'],
  [/#6b7280/gi, 'var(--season-meta)'],
  [/#e11d48/gi, 'var(--season-code)'],
  [/#eef2ff/gi, 'var(--season-soft)'],
  // Butterfly 由主色自動衍生的淺色（導覽底線、文章排序線、時間軸底色）
  [/#9294f5/gi, 'var(--season-accent)'],
  [/#c1c2f9/gi, 'var(--season-soft-strong)'],
  [/#e8e8fd/gi, 'var(--season-soft)'],
  [/rgba\(99,\s*102,\s*241,\s*0?\.06\)/gi, 'var(--season-code-bg)'],
  [/rgba\(99,\s*102,\s*241,\s*0?\.7\)/gi, 'var(--season-hover-bg)'],
  [/rgba\(99,\s*102,\s*241,\s*/gi, 'rgba(var(--season-accent-rgb), '],
  [/rgba\(244,\s*63,\s*94,\s*/gi, 'rgba(var(--season-accent-strong-rgb), ']
];

function readStream(stream) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    stream.on('data', (chunk) => chunks.push(chunk));
    stream.once('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    stream.once('error', reject);
  });
}

hexo.extend.filter.register('after_generate', async function () {
  const routes = hexo.route
    .list()
    .filter((route) => route.endsWith('.css') && route !== 'css/season.css');

  let changed = 0;

  for (const route of routes) {
    const stream = hexo.route.get(route);
    if (!stream) continue;

    const original = await readStream(stream);
    let css = original;

    for (const [pattern, replacement] of COLOR_REPLACEMENTS) {
      css = css.replace(pattern, replacement);
    }

    if (css !== original) {
      hexo.route.set(route, css);
      changed += 1;
    }
  }

  hexo.log.debug('Season theme: updated %d CSS route(s).', changed);
});
