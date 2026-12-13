/* Trang Word Families: ô chọn "⭐ Ưu tiên từ có nghĩa ít người biết".
   Bật → đẩy các từ có dòng "Nghĩa ít người biết" lên đầu trang (giữ nguyên thứ tự A–Z trong từng nhóm).
   Tắt → trả về thứ tự gốc. Nhớ lựa chọn trong localStorage. */
(function () {
  var PAGE = /#\/WordFamilies(\?|$)/;
  var KEY = 'wf-rare-first';
  var RARE = 'Nghĩa ít người biết';

  function saved() { try { return localStorage.getItem(KEY) === '1'; } catch (e) { return false; } }
  function save(v) { try { localStorage.setItem(KEY, v ? '1' : '0'); } catch (e) {} }

  function setup() {
    if (!PAGE.test(location.hash)) return;
    var root = document.querySelector('.markdown-section');
    if (!root || root.getAttribute('data-wf')) return;
    root.setAttribute('data-wf', '1');

    // gom thành các nhóm: mỗi <h2> + các phần tử đi sau nó đến <h2> kế tiếp
    var kids = [].slice.call(root.children), head = [], groups = [], cur = null;
    kids.forEach(function (el) {
      if (el.tagName === 'H2') { cur = { nodes: [el], rare: false, i: groups.length }; groups.push(cur); }
      else if (cur) { cur.nodes.push(el); }
      else { head.push(el); }
    });
    groups.forEach(function (g) {
      g.rare = g.nodes.some(function (n) { return n.textContent.indexOf(RARE) >= 0; });
    });
    var nRare = groups.filter(function (g) { return g.rare; }).length;

    var bar = document.createElement('div');
    bar.style.cssText = 'margin:12px 0;padding:10px 14px;border:1px solid #e4e4e0;border-radius:10px;background:#fffbeb;position:sticky;top:0;z-index:5';
    bar.innerHTML = '<label style="cursor:pointer"><input type="checkbox" id="wf-rare"> ⭐ <b>Ưu tiên từ có nghĩa ít người biết</b></label>' +
      ' <span style="color:#78716c;font-size:.85rem" id="wf-note"></span>';
    var anchor = head.filter(function (n) { return n.tagName === 'BLOCKQUOTE'; })[0] || head[head.length - 1];
    if (anchor && anchor.nextSibling) root.insertBefore(bar, anchor.nextSibling);
    else root.insertBefore(bar, groups.length ? groups[0].nodes[0] : null);

    var box = bar.querySelector('#wf-rare'), note = bar.querySelector('#wf-note');

    function render(rareFirst) {
      var order = groups.slice();
      if (rareFirst) {
        order = groups.filter(function (g) { return g.rare; }).concat(groups.filter(function (g) { return !g.rare; }));
      }
      var frag = document.createDocumentFragment();
      order.forEach(function (g) { g.nodes.forEach(function (n) { frag.appendChild(n); }); });
      root.appendChild(frag);
      note.textContent = rareFirst
        ? '(' + nRare.toLocaleString('vi-VN') + ' từ có nghĩa ít gặp đang ở đầu trang, tiếp theo là các từ còn lại)'
        : '(' + nRare.toLocaleString('vi-VN') + ' từ có nghĩa ít gặp, tắt = thứ tự A–Z gốc)';
      save(rareFirst);
    }

    box.checked = saved();
    box.addEventListener('change', function () { render(box.checked); window.scrollTo(0, 0); });
    render(box.checked);
  }

  window.$docsify = window.$docsify || {};
  window.$docsify.plugins = [].concat(window.$docsify.plugins || [], function (hook) {
    hook.doneEach(setup);
  });
})();
