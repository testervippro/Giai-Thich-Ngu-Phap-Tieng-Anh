(function () {
  var $ = function (s) { return document.querySelector(s); };
  var EVENT = new Date('2026-12-05T16:30:00+07:00');

  // trái tim bay
  var hearts = $('#hearts');
  for (var i = 0; i < 14; i++) {
    var h = document.createElement('span');
    h.textContent = '♥';
    h.style.left = Math.random() * 100 + '%';
    h.style.fontSize = 12 + Math.random() * 22 + 'px';
    h.style.animationDuration = 7 + Math.random() * 9 + 's';
    h.style.animationDelay = Math.random() * 8 + 's';
    hearts.appendChild(h);
  }

  // mở thiệp + nhạc
  var audio = $('#audio'), musicBtn = $('#music');
  function setMusic(on) {
    musicBtn.classList.toggle('on', on);
    musicBtn.classList.toggle('off', !on);
  }
  $('#open').addEventListener('click', function () {
    $('#intro').classList.add('gone');
    document.body.classList.remove('locked');
    musicBtn.hidden = false;
    audio.currentTime = 28; // đoạn bắt đầu bài hát
    audio.play().then(function () { setMusic(true); }).catch(function () { setMusic(false); });
    window.scrollTo(0, 0);
  });
  musicBtn.addEventListener('click', function () {
    if (audio.paused) { audio.play(); setMusic(true); } else { audio.pause(); setMusic(false); }
  });

  // hiện dần khi cuộn
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.15 }) : null;
  document.querySelectorAll('.reveal').forEach(function (el) { io ? io.observe(el) : el.classList.add('in'); });

  // đếm ngược
  function tick() {
    var d = Math.max(0, EVENT - new Date()), s = Math.floor(d / 1000);
    $('#cd-d').textContent = Math.floor(s / 86400);
    $('#cd-h').textContent = Math.floor(s % 86400 / 3600);
    $('#cd-m').textContent = Math.floor(s % 3600 / 60);
    $('#cd-s').textContent = s % 60;
  }
  tick(); setInterval(tick, 1000);

  // lịch tháng 12/2026 (1/12/2026 là thứ Ba)
  var cal = $('#cal'), html = '<div class="cap">Tháng 12 / 2026</div>';
  ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].forEach(function (t) { html += '<div class="h">' + t + '</div>'; });
  var first = (new Date(2026, 11, 1).getDay() + 6) % 7;
  for (var k = 0; k < first; k++) html += '<div></div>';
  for (var d = 1; d <= 31; d++) html += '<div class="d' + (d === 5 || d === 6 ? ' on' : '') + '">' + d + '</div>';
  cal.innerHTML = html;

  // file .ics
  var nm = document.body.dataset.names || 'Minh Vương & Diệu Linh', loc = (document.body.dataset.loc || '').replace(/,/g, '\\,');
  function ev(uid, s, e, sum) {
    return ['BEGIN:VEVENT', 'UID:' + uid + '@thiep', 'DTSTAMP:20261128T000000Z', 'DTSTART:' + s, 'DTEND:' + e,
      'SUMMARY:' + sum + ' ' + nm, 'LOCATION:' + loc, 'END:VEVENT'];
  }
  function ev2(uid, s, e, sum) { var l = document.body.dataset.leLoc; var r = ev(uid, s, e, sum); if (l) r[6] = 'LOCATION:' + l.replace(/,/g, '\\,'); return r; }
  var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Thiep cuoi//VI']
    .concat(ev('chungvui-20261205', document.body.dataset.cvS || '20261205T093000Z', '20261205T133000Z', document.body.dataset.cv || 'Tiệc mừng chung vui'))
    .concat(ev2('thanhhon-20261206', document.body.dataset.leS || '20261206T090000Z', document.body.dataset.leE || '20261206T130000Z', document.body.dataset.le || 'Lễ thành hôn'))
    .concat(['END:VCALENDAR']).join('\r\n');
  $('#ics').href = 'data:text/calendar;charset=utf-8,' + encodeURIComponent(ics);

  // hộp quà
  $('#gift').addEventListener('click', function () {
    var b = $('#giftBody'); b.hidden = !b.hidden;
    this.setAttribute('aria-expanded', String(!b.hidden));
    this.querySelector('.gift-label').textContent = b.hidden ? 'Nhấn để mở' : 'Nhấn để đóng';
  });

  // lightbox
  var imgs = Array.prototype.map.call(document.querySelectorAll('#gallery button'), function (b) { return b.dataset.full; });
  var cur = 0, lb = $('#lb');
  function show(n) { cur = (n + imgs.length) % imgs.length; $('#lb-img').src = imgs[cur]; $('#lb-n').textContent = (cur + 1) + ' / ' + imgs.length; }
  document.querySelectorAll('#gallery button').forEach(function (b) {
    b.addEventListener('click', function () { show(+b.dataset.i); lb.hidden = false; });
  });
  $('.lb-x').onclick = function () { lb.hidden = true; };
  $('.lb-nav.prev').onclick = function () { show(cur - 1); };
  $('.lb-nav.next').onclick = function () { show(cur + 1); };
  lb.addEventListener('click', function (e) { if (e.target === lb) lb.hidden = true; });
  document.addEventListener('keydown', function (e) {
    if (lb.hidden) return;
    if (e.key === 'Escape') lb.hidden = true;
    if (e.key === 'ArrowLeft') show(cur - 1);
    if (e.key === 'ArrowRight') show(cur + 1);
  });
})();
