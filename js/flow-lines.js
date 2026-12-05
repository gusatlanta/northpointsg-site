// FLOW_LINES_v1 / FLOW_WHITE_ONLY_v1: same treatment as stafffinancial.com js/main.js.
// FLOW_LINES_v1 (Gus 11-29, sharing a picture of thin wavy lines on deep navy: "lets add some character to our
// websites - dont copy this - but ad someting similar", then "stafffinancial.com"; then "can we hav the lines going
// up ant to the right in line with our arrow" / "or play off our arrow in our logo"): thin lines that play off the
// arrow in our logo (img/sfg-mark.png). They sweep in low from the left and curl upward like the arrow's gray fold,
// bunch together, then launch up and to the right at the arrow's angle (about 55 degrees). Dark blue at the start
// into light teal toward the top right, like the arrow; the three lines on the fold's side are the logo's gray.
// FLOW_WHITE_ONLY_v1 (Gus 11-29: "JUST THE WHITE LINES THAT ARE MOVING"): only the moving white light shows now.
// The blue, teal and gray lines are gone; the white light still runs up the same two arrow-shaped paths and sways.
// Any band with a data-flow-lines attribute gets it (the home page's top band for now). Calm for visitors who ask
// for less motion (home page styles in index.html).
(function () {
  var hosts = document.querySelectorAll('[data-flow-lines]');
  if (!hosts.length) return;
  function f(v) { return v.toFixed(1); }
  var GLOW = '#eafcff', n = 26;
  hosts.forEach(function (host, k) {
    var id = 'fl' + k, lines = '';
    [9, 19].forEach(function (i) {
      var t = i / (n - 1);
      // low from the left, curl up through the middle, then a straight launch toward the top right
      var d = 'M-60 ' + f(470 + t * 200) + 'C' + f(300 + t * 60) + ' ' + f(520 + t * 120) + ' ' + f(560 + t * 40) + ' ' + f(470 + t * 60) +
              ' ' + f(650 + t * 50) + ' ' + f(330 + t * 30) + 'C' + f(740 + t * 60) + ' 190 ' + f(900 + t * 140) + ' -40 ' +
              f(1010 + t * 180) + ' -170';
      var delay = 'animation-delay:-' + (i * 0.42).toFixed(2) + 's;';
      lines += '<path class="fl-l fl-gl" style="' + delay + 'stroke:url(#' + id + '-gl)" d="' + d + '"/>';
    });
    host.insertAdjacentHTML('afterbegin',
      '<svg class="fl" viewBox="0 0 1440 600" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs>' +
      // the light: a short bright band that slides up and to the right along the paths
      '<linearGradient id="' + id + '-gl" gradientUnits="userSpaceOnUse" x1="-660" y1="1080" x2="-420" y2="760">' +
      '<stop offset="0" stop-color="' + GLOW + '" stop-opacity="0"/><stop offset=".8" stop-color="' + GLOW + '" stop-opacity=".95"/>' +
      '<stop offset="1" stop-color="' + GLOW + '" stop-opacity="0"/>' +
      '<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1056 -1408" dur="6s" repeatCount="indefinite"/>' +
      '</linearGradient></defs>' + lines + '</svg>');
  });
})();
