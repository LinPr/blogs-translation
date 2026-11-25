/* 边栏开关：
   - 宽屏（>=1001px）强制展开，且禁止折叠
   - 窄屏保持用户选择（默认收起）
   纯原生，无依赖。 */
(function () {
    var shell = document.getElementById('side-shell');
    if (!shell) return;
    var mq = window.matchMedia('(min-width: 1001px)');

    function apply() {
        if (mq.matches) {
            shell.setAttribute('open', '');
            var s = shell.querySelector('.side-toggle');
            if (s) s.style.display = 'none';
        } else {
            var s2 = shell.querySelector('.side-toggle');
            if (s2) s2.style.display = '';
        }
    }

    apply();
    if (mq.addEventListener) {
        mq.addEventListener('change', apply);
    } else if (mq.addListener) {
        mq.addListener(apply);
    }
})();
