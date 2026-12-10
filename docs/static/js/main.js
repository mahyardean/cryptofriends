// Crypto Friends — mobile menu, share
(function () {
  try { localStorage.removeItem('cf-theme'); } catch (e) {}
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
