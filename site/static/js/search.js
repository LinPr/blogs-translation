(function () {
    var toggle = document.getElementById('search-toggle');
    var box = document.getElementById('search-box');
    var input = document.getElementById('search-input');
    var results = document.getElementById('search-results');
    if (!toggle || !box) return;

    var index = null;
    var loading = false;

    function esc(s) {
        return String(s).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
        });
    }

    toggle.addEventListener('click', function () {
        box.hidden = !box.hidden;
        if (!box.hidden) {
            input.focus();
            if (!index && !loading) load();
        }
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === '/' && document.activeElement !== input) {
            e.preventDefault();
            box.hidden = false;
            input.focus();
            if (!index && !loading) load();
        }
        if (e.key === 'Escape') box.hidden = true;
    });

    function load() {
        loading = true;
        fetch('/searchindex.json')
            .then(function (r) { return r.json(); })
            .then(function (d) { index = d; loading = false; if (input.value) search(); })
            .catch(function () { loading = false; });
    }

    var timer;
    input.addEventListener('input', function () {
        clearTimeout(timer);
        timer = setTimeout(search, 140);
    });

    function search() {
        var q = input.value.trim().toLowerCase();
        if (!q) { results.innerHTML = ''; return; }
        if (!index) return;
        var terms = q.split(/\s+/);
        var hits = [];
        for (var i = 0; i < index.length; i++) {
            var p = index[i];
            var hay = (p.t + ' ' + p.c).toLowerCase();
            var ok = true;
            for (var j = 0; j < terms.length; j++) {
                if (hay.indexOf(terms[j]) === -1) { ok = false; break; }
            }
            if (ok) {
                var score = p.t.toLowerCase().indexOf(q) >= 0 ? 0 : 1;
                hits.push({ p: p, s: score });
                if (hits.length > 400) break;
            }
        }
        hits.sort(function (a, b) { return a.s - b.s; });
        render(hits.slice(0, 40).map(function (h) { return h.p; }));
    }

    function render(items) {
        if (!items.length) {
            results.innerHTML = '<div class="sr-empty">没有匹配结果</div>';
            return;
        }
        var html = '';
        for (var i = 0; i < items.length; i++) {
            var p = items[i];
            html += '<a class="sr-item" href="' + p.u + '">' +
                '<div class="sr-title">' + esc(p.t) + '</div>' +
                '<div class="sr-meta">' + esc(p.s) + ' · ' + esc(p.d) + ' · #' + esc(p.n) + '</div>' +
                '</a>';
        }
        results.innerHTML = html;
    }
})();
