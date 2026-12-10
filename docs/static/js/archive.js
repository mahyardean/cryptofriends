// Crypto Friends — archive search & filters (client-side, reads search-index.json)
(function () {
  var box = document.getElementById('archive-results');
  if (!box) return;
  var q = document.getElementById('f-q'), cat = document.getElementById('f-cat'),
      from = document.getElementById('f-from'), to = document.getElementById('f-to'),
      count = document.getElementById('archive-count');
  var base = box.getAttribute('data-base') || '';
  var data = [];

  function norm(s) {
    return (s || '').toLowerCase()
      .replace(/[يى]/g, 'ی').replace(/ك/g, 'ک').replace(/\u200c/g, ' ');
  }
  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  function render() {
    var term = norm(q.value.trim()), c = cat.value, f = from.value, t = to.value;
    var list = data.filter(function (n) {
      if (c && n.category !== c) return false;
      if (f && n.date < f) return false;
      if (t && n.date > t) return false;
      if (term && norm(n.title + ' ' + n.summary + ' ' + n.tags.join(' ')).indexOf(term) === -1) return false;
      return true;
    });
    count.textContent = list.length + ' مورد';
    if (!list.length) { box.innerHTML = '<div class="empty">موردی با این فیلترها پیدا نشد.</div>'; return; }
    box.innerHTML = list.map(function (n) {
      return '<article class="row"><a class="card-media" href="' + base + n.url + '"><img src="' + base + n.image +
        '" alt="" loading="lazy" width="400" height="250"></a><div class="card-body"><div class="meta"><span class="cat" style="--c:' +
        n.color + '"><span class="dot"></span>' + esc(n.category_name) + '</span><span>' + esc(n.type_name) +
        '</span></div><h3><a href="' + base + n.url + '">' + esc(n.title) + '</a></h3><p>' + esc(n.summary) +
        '</p><div class="meta"><time datetime="' + n.date + '">' + esc(n.date_fa) + '</time></div></div></article>';
    }).join('');
  }

  var params = new URLSearchParams(location.search);
  if (params.get('q')) q.value = params.get('q');
  if (params.get('cat')) cat.value = params.get('cat');

  fetch(base + 'search-index.json').then(function (r) { return r.json(); }).then(function (j) {
    data = j; render();
  });
  [q, cat, from, to].forEach(function (el) { el.addEventListener('input', render); });
})();
