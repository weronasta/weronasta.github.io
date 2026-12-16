// Google Analytics 4. Off until you paste your own Measurement ID below
// (Google Analytics > Admin > Data streams > your web stream, "G-XXXXXXXXXX").
// While it is empty, this file does nothing and loads nothing else.
(function () {
  var id = '';
  if (!id) return;
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  gtag('js', new Date());
  gtag('config', id);
})();
