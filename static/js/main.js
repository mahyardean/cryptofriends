// Crypto Friends — theme toggle, mobile menu, share
(function () {
  var root = document.documentElement;
  var btn = document.querySelector('.theme-toggle');
  if (btn) {
    btn.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('cf-theme', next); } catch (e) {}
      btn.setAttribute('aria-pressed', next === 'dark');
    });
  }
  var menu = document.querySelector('.menu-btn');
  var nav = document.querySelector('.nav');
  if (menu && nav) {
    menu.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      menu.setAttribute('aria-expanded', open);
    });
  }
  var copy = document.querySelector('[data-copy-link]');
  if (copy) {
    copy.addEventListener('click', function () {
      navigator.clipboard && navigator.clipboard.writeText(location.href).then(function () {
        copy.textContent = 'کپی شد ✓';
        setTimeout(function () { copy.textContent = 'کپی لینک'; }, 1800);
      });
    });
  }
})();
