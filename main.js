(() => {
    'use strict';

    function initNavigation() {
        const navbar = document.getElementById('navbar');
        const menu = document.getElementById('primary-nav');
        const toggle = document.getElementById('hamburger-menu');
        if (!navbar || !menu || !toggle) return;

        function setOpen(open) {
            menu.classList.toggle('active', open);
            toggle.classList.toggle('active', open);
            toggle.setAttribute('aria-expanded', String(open));
        }

        toggle.addEventListener('click', () => setOpen(!menu.classList.contains('active')));
        document.addEventListener('click', (event) => {
            if (menu.classList.contains('active') && !menu.contains(event.target)
                && !toggle.contains(event.target)) setOpen(false);
        });

        navbar.addEventListener('click', (event) => {
            const link = event.target.closest('a[href^="#"]');
            if (!link || !navbar.contains(link)) return;
            event.preventDefault();
            const id = link.getAttribute('href').slice(1);
            const target = document.getElementById(id);
            if (!id || link.classList.contains('home-link')) {
                window.scrollTo({ top: 0, behavior: 'smooth' });
            } else if (target) {
                const top = window.scrollY + target.getBoundingClientRect().top - navbar.offsetHeight - 10;
                window.scrollTo({ top, behavior: 'smooth' });
            }
            if (menu.classList.contains('active')) setOpen(false);
        });
    }

    function initTheme() {
        const toggle = document.getElementById('mode-toggle');
        if (!toggle) return;
        const preference = window.matchMedia('(prefers-color-scheme: dark)');
        const key = 'theme';
        let selected = null;
        try {
            selected = localStorage.getItem(key);
        } catch {
            // Storage can be disabled. Keep manual choices for this page.
        }

        function applyTheme() {
            const dark = selected ? selected === 'dark' : preference.matches;
            document.body.classList.toggle('dark-mode', dark);
            toggle.setAttribute('aria-pressed', String(dark));
        }

        applyTheme();
        preference.addEventListener?.('change', applyTheme);
        toggle.addEventListener('click', () => {
            selected = document.body.classList.contains('dark-mode') ? 'light' : 'dark';
            applyTheme();
            try {
                localStorage.setItem(key, selected);
            } catch {
                // The toggle still works without persistent storage.
            }
        });
    }

    function initNews() {
        const visibleCount = 5;
        const scroller = document.querySelector('#news .news-scroller');
        const list = scroller?.querySelector('.news-list');
        if (!list) return;
        const items = Array.from(list.querySelectorAll('.news-item'));
        if (items.length <= visibleCount) {
            scroller.style.maxHeight = 'none';
            scroller.style.overflowY = 'visible';
            return;
        }

        let pending = false;
        function measure() {
            pending = false;
            const first = items[0].getBoundingClientRect();
            const last = items[visibleCount - 1].getBoundingClientRect();
            const height = Math.ceil(last.bottom - first.top) + 'px';
            if (scroller.style.maxHeight !== height) scroller.style.maxHeight = height;
        }

        measure();
        window.addEventListener('load', measure);
        window.addEventListener('resize', () => {
            if (pending) return;
            pending = true;
            window.requestAnimationFrame(measure);
        });
    }

    function initEmail() {
        const link = document.getElementById('email-link');
        if (!link) return;
        const { u, d1, d2, d3 } = link.dataset;
        if (u && d1 && d2 && d3) link.setAttribute('href', `mailto:${u}@${d1}.${d2}.${d3}`);
    }

    initNavigation();
    initEmail();
    initTheme();
    initNews();
})();
