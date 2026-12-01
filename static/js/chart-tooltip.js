/**
 * Всплывающая подсказка для графиков дашборда.
 *
 * Показывает текст из атрибута data-tip элемента под курсором
 * (или в фокусе клавиатуры) рядом с указателем и не даёт ей
 * выйти за край окна.
 */
(function () {
    const tip = document.createElement('div');
    tip.className = 'fixed z-50 hidden max-w-xs whitespace-pre-line bg-gray-800 px-3 py-2 text-sm text-white pointer-events-none';
    document.body.appendChild(tip);

    function show(target, x, y) {
        tip.textContent = target.dataset.tip;
        tip.classList.remove('hidden');

        const left = Math.min(x + 14, window.innerWidth - tip.offsetWidth - 8);
        const below = y + 14 + tip.offsetHeight <= window.innerHeight;
        tip.style.left = `${Math.max(left, 8)}px`;
        tip.style.top = `${below ? y + 14 : y - tip.offsetHeight - 14}px`;
    }

    function hide() {
        tip.classList.add('hidden');
    }

    document.addEventListener('pointermove', function (e) {
        const target = e.target.closest('[data-tip]');
        if (target) {
            show(target, e.clientX, e.clientY);
        } else {
            hide();
        }
    });

    document.addEventListener('focusin', function (e) {
        const target = e.target.closest('[data-tip]');
        if (target) {
            const rect = target.getBoundingClientRect();
            show(target, rect.left + rect.width / 2, rect.top + rect.height / 2);
        }
    });

    document.addEventListener('focusout', hide);
    window.addEventListener('scroll', hide, true);
})();
