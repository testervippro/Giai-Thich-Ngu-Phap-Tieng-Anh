/* Từ vựng TOEIC kiểu YouGlish: nút ▶ cạnh mỗi từ trong toeic-vocabulary-index.md, bấm là phát liên tiếp
   10 đoạn video (10 bài hát khác nhau) đúng câu hát có từ đó. Dữ liệu: assets/toeic-yg.json
   (tools/toeic_youglish.py). Plugin docsify — phải nạp sau window.$docsify, trước docsify. */
(function () {
  var PAGE = /toeic-vocabulary-index/;
  var WANT = 10;
  var data = null, loading = null;
  var player = null, apiReady = null;
  var st = { n: null, clips: [], i: 0, played: 0, word: '', timer: null };

  function load() {
    if (data) return Promise.resolve(data);
    if (!loading) loading = fetch('assets/toeic-yg.json').then(function (r) { return r.json(); })
      .then(function (d) { data = d; return d; });
    return loading;
  }

  function api() {
    if (apiReady) return apiReady;
    apiReady = new Promise(function (res) {
      if (window.YT && window.YT.Player) return res();
      var prev = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = function () { if (prev) prev(); res(); };
      var s = document.createElement('script');
      s.src = 'https://www.youtube.com/iframe_api';
      document.head.appendChild(s);
    });
    return apiReady;
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }

  function css() {
    if (document.getElementById('yg-css')) return;
    var s = document.createElement('style');
    s.id = 'yg-css';
    s.textContent =
      '.yg-btn{margin-left:6px;border:1px solid #d6d3d1;background:#fff;color:#b91c1c;border-radius:999px;padding:0 7px;' +
      'font-size:12px;line-height:20px;cursor:pointer;white-space:nowrap;vertical-align:middle}' +
      '.yg-btn:hover,.yg-btn.on{border-color:#b91c1c;background:#fef2f2}' +
      '#yg-box{position:fixed;right:16px;bottom:16px;width:400px;max-width:calc(100vw - 32px);z-index:9999;background:#fff;' +
      'border:1px solid #e7e5e4;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.18);overflow:hidden;font-size:14px}' +
      '#yg-box .yg-v{position:relative;padding-top:56.25%;background:#000}' +
      '#yg-box .yg-v>*{position:absolute;inset:0;width:100%;height:100%}' +
      '#yg-box .yg-b{padding:8px 12px 10px}' +
      '#yg-box .yg-h{display:flex;align-items:center;gap:6px;font-weight:600}' +
      '#yg-box .yg-h .yg-w{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
      '#yg-box button.yg-c{border:1px solid #e7e5e4;background:#fafaf9;border-radius:8px;padding:2px 8px;cursor:pointer;font-size:14px}' +
      '#yg-box button.yg-c:hover{border-color:#b91c1c}' +
      '#yg-box .yg-l{margin:6px 0 2px;line-height:1.45}' +
      '#yg-box .yg-l b{background:#fef08a;padding:0 2px;border-radius:3px}' +
      '#yg-box .yg-s{color:#78716c;font-size:12px}' +
      '#yg-box .yg-s a{color:inherit}' +
      '#yg-box .yg-dots{display:flex;gap:3px;margin-top:6px}' +
      '#yg-box .yg-dots i{flex:1;height:4px;border-radius:2px;background:#e7e5e4}' +
      '#yg-box .yg-dots i.done{background:#fca5a5}#yg-box .yg-dots i.cur{background:#b91c1c}' +
      '@media (prefers-color-scheme: dark){#yg-box{background:#1c1917;border-color:#44403c;color:#e7e5e4}' +
      '#yg-box button.yg-c{background:#292524;border-color:#44403c;color:#e7e5e4}.yg-btn{background:transparent}}';
    document.head.appendChild(s);
  }

  function box() {
    var b = document.getElementById('yg-box');
    if (b) return b;
    b = document.createElement('div');
    b.id = 'yg-box';
    b.innerHTML = '<div class="yg-v"><div id="yg-player"></div></div><div class="yg-b">' +
      '<div class="yg-h"><span class="yg-w"></span>' +
      '<button class="yg-c" data-a="prev" title="Đoạn trước">⏮</button>' +
      '<button class="yg-c" data-a="again" title="Nghe lại đoạn này">🔁</button>' +
      '<button class="yg-c" data-a="next" title="Đoạn sau">⏭</button>' +
      '<button class="yg-c" data-a="close" title="Đóng">✕</button></div>' +
      '<div class="yg-l"></div><div class="yg-s"></div><div class="yg-dots"></div></div>';
    document.body.appendChild(b);
    b.addEventListener('click', function (e) {
      var a = e.target.closest('button') && e.target.closest('button').getAttribute('data-a');
      if (a === 'close') stop();
      else if (a === 'next') go(st.i + 1);
      else if (a === 'prev') go(Math.max(0, st.i - 1));
      else if (a === 'again') go(st.i);
    });
    return b;
  }

  function stop() {
    clearInterval(st.timer);
    if (player && player.stopVideo) player.stopVideo();
    var b = document.getElementById('yg-box');
    if (b) b.remove();
    player = null;
    document.querySelectorAll('.yg-btn.on').forEach(function (x) { x.classList.remove('on'); });
  }

  function total() { return Math.min(WANT, st.clips.length); }

  function show() {
    var b = box(), c = st.clips[st.i], song = data.s[c[0]];
    var line = c[3], s = c[4], e = c[5];
    b.querySelector('.yg-w').textContent = '🎵 ' + st.word + ' · ' + (st.i + 1) + '/' + total();
    b.querySelector('.yg-l').innerHTML = '“' + esc(line.slice(0, s)) + '<b>' + esc(line.slice(s, e)) + '</b>' + esc(line.slice(e)) + '”';
    var t = Math.floor(c[1]);
    b.querySelector('.yg-s').innerHTML = esc(song[1]) + ' — ' + esc(song[2]) + ' · <a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v=' +
      song[0] + '&t=' + t + 's">mở YouTube ↗</a>';
    var d = '';
    for (var k = 0; k < total(); k++) d += '<i class="' + (k < st.i ? 'done' : k === st.i ? 'cur' : '') + '"></i>';
    b.querySelector('.yg-dots').innerHTML = d;
  }

  function go(i) {
    if (!st.clips.length) { stop(); return; }
    if (i >= total()) {                              // nghe xong 10 đoạn: dừng, giữ khung để nghe lại
      clearInterval(st.timer);
      if (player && player.pauseVideo) player.pauseVideo();
      box().querySelector('.yg-w').textContent = '✓ ' + st.word + ' · đã nghe ' + total() + ' đoạn';
      st.i = total() - 1;
      return;
    }
    st.i = i;
    var c = st.clips[i];
    show();
    player.loadVideoById({ videoId: data.s[c[0]][0], startSeconds: c[1], endSeconds: c[2] });
    clearInterval(st.timer);
    st.timer = setInterval(function () {            // dự phòng khi YouTube không báo ENDED
      try { if (player.getCurrentTime && player.getCurrentTime() > c[2] + 0.6) go(st.i + 1); } catch (e) { /* */ }
    }, 300);
  }

  function start(n, word, btn) {
    st.n = n; st.word = word; st.clips = data.w[n] || []; st.i = 0; st.skipped = 0;
    if (!st.clips.length) return;
    document.querySelectorAll('.yg-btn.on').forEach(function (x) { x.classList.remove('on'); });
    btn.classList.add('on');
    css(); box();
    api().then(function () {
      if (player) { go(0); return; }
      player = new YT.Player('yg-player', {
        width: '100%', height: '100%',
        playerVars: { autoplay: 1, playsinline: 1, rel: 0, modestbranding: 1 },
        events: {
          onReady: function () { go(0); },
          onStateChange: function (e) { if (e.data === 0) go(st.i + 1); },
          onError: function () {                     // video bị chặn nhúng / bị xoá → dùng đoạn dự phòng
            st.clips.splice(st.i, 1);
            go(st.i);
          }
        }
      });
    });
  }

  function decorate() {
    if (!PAGE.test(location.hash)) return;
    load().then(function (d) {
      css();
      document.querySelectorAll('.markdown-section table tbody tr').forEach(function (tr) {
        var td = tr.children;
        if (td.length < 2 || tr.querySelector('.yg-btn')) return;
        var n = td[0].textContent.trim(), clips = d.w[n];
        if (!clips) return;
        var b = document.createElement('button');
        b.className = 'yg-btn';
        b.title = 'Nghe từ này trong ' + Math.min(WANT, clips.length) + ' bài hát (YouTube)';
        b.textContent = '▶ ' + Math.min(WANT, clips.length);
        b.setAttribute('data-n', n);
        td[1].appendChild(b);
      });
    });
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.yg-btn');
    if (!b) return;
    e.preventDefault();
    var word = b.parentNode.firstChild.textContent.trim();
    load().then(function () { start(b.getAttribute('data-n'), word, b); });
  });

  window.$docsify = window.$docsify || {};
  window.$docsify.plugins = [].concat(window.$docsify.plugins || [], function (hook) {
    hook.doneEach(decorate);
    hook.beforeEach(function (md) { if (!PAGE.test(location.hash)) stop(); return md; });
  });
})();
