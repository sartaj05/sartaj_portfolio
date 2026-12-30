/* Portfolio choreography. Native browser animations; no runtime dependency. */
(() => {
    'use strict';

    const root = document.documentElement;
    const systemMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
    const wideLayout = window.matchMedia('(min-width: 901px)');
    let userPaused = false;
    try { userPaused = localStorage.getItem('portfolio-motion') === 'paused'; } catch (_) { /* Storage may be blocked. */ }
    const allowed = () => !systemMotion.matches && !userPaused;
    root.dataset.motion = allowed() ? 'full' : 'reduced';

    document.addEventListener('DOMContentLoaded', () => {
        const toggle = document.getElementById('motionToggle');
        const activeAnimations = new Set();
        const entered = new WeakSet();
        const revealElements = new Set(document.querySelectorAll(
            '[data-reveal], .architecture-diagram, .project-grid-lab .project-card, .blog-related-section .blog-card, .site-footer'
        ));
        const wordElements = new Set(
            [...document.querySelectorAll('#main-content :is(h1, h2, h3, h4, p, .page-index-card > strong), .site-footer .footer-copy')]
                .filter(element => !element.closest('form, [aria-live], .terminal-window, .blog-article > p:first-of-type'))
        );
        const pointerSelector = '.tilt-card, .magnetic, [data-motion-tilt]';
        const heroCopy = document.querySelector('main h1')?.closest('[data-reveal]');
        const stage = document.querySelector('.hero-stage');
        const terminal = stage?.querySelector('[data-cursor-rotate-card]');
        const replay = terminal?.querySelector('[data-terminal-replay]');
        const diagrams = [...document.querySelectorAll('.architecture-diagram')];
        const timelines = [...document.querySelectorAll('.lab-timeline')];
        const filterCardSelector = '[data-project-tags], [data-blog-card]';
        const cards = new Set(document.querySelectorAll(filterCardSelector));
        const visibleCards = () => [...cards].filter(card => !card.hidden && card.style.display !== 'none');
        const motionSurfaces = new Set([...document.querySelectorAll('.hero-stage, .page-index-card, .project-card, .signal-strip, .lab-timeline, .lab-experience, .profile-card, .contact-terminal-card'), ...diagrams]);
        const ease = 'cubic-bezier(.16, 1, .3, 1)';
        let scrollFrame = 0;
        let pointerFrame = 0;
        let pointer = null;
        let hovered = null;
        let beforeFilter = new Map();
        let terminalSequence = [];
        let terminalBooted = false;

        // All content is visible without JS. Animations temporarily replace that resting state.
        const animate = (element, frames, options = {}) => {
            if (!element || !allowed() || document.hidden || typeof element.animate !== 'function') return;
            const animation = element.animate(frames, { duration: 800, easing: ease, fill: 'both', ...options });
            activeAnimations.add(animation);
            animation.addEventListener('finish', () => {
                activeAnimations.delete(animation);
                animation.cancel(); // Release compositing layers and leave the normal CSS state.
            }, { once: true });
            animation.addEventListener('cancel', () => activeAnimations.delete(animation), { once: true });
            return animation;
        };

        const enter = (element, delay = 0, distance = '0 24px', duration = 800) => animate(element, [
            { opacity: 0, translate: distance },
            { opacity: 1, translate: '0 0' }
        ], { delay, duration });

        const arrive = (element, { origin = 'bottom', delay = 100, distance = 30, duration = 1350, scale = .96 } = {}) => {
            if (!element || element.matches(':focus-within')) return;
            const offsets = {
                top: `0 -${distance}px`,
                bottom: `0 ${distance}px`,
                left: `-${distance}px 0`,
                right: `${distance}px 0`
            };
            const direction = !wideLayout.matches && (origin === 'left' || origin === 'right') ? 'bottom' : origin;
            const animation = animate(element, [
                { opacity: 0, translate: offsets[direction], scale },
                { opacity: 1, translate: '0 0', scale: 1 }
            ], { delay, duration, easing: 'cubic-bezier(.2, .68, .28, 1)' });
            if (!animation) return;
            const showOnFocus = () => animation.cancel();
            const detach = () => element.removeEventListener('focusin', showOnFocus);
            element.addEventListener('focusin', showOnFocus, { once: true });
            animation.finished.then(detach, detach);
        };

        const playTerminal = () => {
            if (!terminal || !allowed() || document.hidden) return;
            terminalBooted = true;
            terminalSequence.forEach(animation => animation?.cancel());
            terminalSequence = [
                animate(terminal.querySelector('.terminal-boot-sweep'), [
                    { opacity: 0, transform: 'translateY(-100%)' },
                    { opacity: .9, offset: .32 },
                    { opacity: 0, transform: 'translateY(450%)' }
                ], { duration: 950, easing: 'ease-in-out' }),
                ...[...terminal.querySelectorAll('.terminal-command, .terminal-output, .stack-node, .terminal-footer')]
                    .map((line, index) => enter(line, 80 + index * 92, '0 9px', 400)),
                animate(terminal.querySelector('.terminal-progress span'), [
                    { scale: '0 1' },
                    { scale: '1 1' }
                ], { duration: 700, delay: 380 })
            ];
        };
        replay?.addEventListener('click', () => playTerminal());

        // Wrap text in place so links, emphasis, and accessible names keep their original DOM.
        const revealLetters = element => {
            if (!allowed() || document.hidden || typeof element.animate !== 'function' || element.matches(':focus-within')) return;
            const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
            const runs = [];
            const letters = [];
            while (walker.nextNode()) {
                const source = walker.currentNode;
                if (!source.textContent.trim() || source.parentElement?.closest('[aria-hidden="true"], code, svg')) continue;
                const fragment = document.createDocumentFragment();
                const inserted = [];
                [...source.textContent].forEach(character => {
                    const node = /\s/.test(character) ? document.createTextNode(character) : document.createElement('span');
                    if (node.nodeType === Node.ELEMENT_NODE) {
                        node.className = 'motion-letter';
                        node.textContent = character;
                        letters.push(node);
                    }
                    inserted.push(node);
                    fragment.appendChild(node);
                });
                source.replaceWith(fragment);
                runs.push({ source, inserted });
            }
            if (!letters.length) return;

            const stagger = Math.min(34, 760 / Math.max(letters.length - 1, 1));
            const animations = letters.map((letter, index) => animate(letter, [
                { opacity: 0, translate: '0 .62em', rotate: '-4deg' },
                { opacity: 1, translate: '0 0', rotate: '0deg' }
            ], { duration: 520, delay: index * stagger })).filter(Boolean);

            const finishOnFocus = () => animations.forEach(animation => animation.cancel());
            element.addEventListener('focusin', finishOnFocus, { once: true });
            Promise.allSettled(animations.map(animation => animation.finished)).then(() => {
                element.removeEventListener('focusin', finishOnFocus);
                runs.forEach(({ source, inserted: [first, ...rest] }) => {
                    first?.replaceWith(source);
                    rest.forEach(node => node.remove());
                });
            });
        };

        const revealWords = element => {
            if (element.matches('[data-letter-reveal]')) {
                revealLetters(element);
                return;
            }
            if (!allowed() || document.hidden || typeof element.animate !== 'function' || element.matches(':focus-within')) return;
            const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
            const runs = [];
            let wordCount = 0;
            while (walker.nextNode()) {
                const source = walker.currentNode;
                if (!source.textContent.trim() || source.parentElement?.closest('[aria-hidden="true"], code, svg')) continue;
                const parts = source.textContent.split(/(\s+)/);
                wordCount += parts.filter(part => part.trim()).length;
                if (wordCount > 90) {
                    enter(element, 0, '0 7px', 420);
                    return;
                }
                runs.push({ source, parts, inserted: [] });
            }
            if (!wordCount) return;

            const words = [];
            runs.forEach(({ source, parts, inserted }) => {
                const fragment = document.createDocumentFragment();
                parts.forEach(part => {
                    if (!part) return;
                    const node = part.trim() ? document.createElement('span') : document.createTextNode(part);
                    if (node.nodeType === Node.ELEMENT_NODE) {
                        node.className = 'motion-word';
                        node.textContent = part;
                        words.push(node);
                    }
                    inserted.push(node);
                    fragment.appendChild(node);
                });
                source.replaceWith(fragment);
            });

            const headline = element.matches('h1, .section-heading h2, .cta-lab h2');
            const stagger = Math.min(headline ? 65 : 24, (headline ? 430 : 275) / Math.max(words.length - 1, 1));
            const animations = words.map((word, index) => animate(word, [
                { opacity: 0, translate: headline ? '0 .62em' : '0 .28em', rotate: headline ? '-3deg' : '0deg' },
                { opacity: 1, translate: '0 0', rotate: '0deg' }
            ], { duration: headline ? 680 : 410, delay: index * stagger })).filter(Boolean);

            const finishOnFocus = () => animations.forEach(animation => animation.cancel());
            element.addEventListener('focusin', finishOnFocus, { once: true });
            Promise.allSettled(animations.map(animation => animation.finished)).then(() => {
                element.removeEventListener('focusin', finishOnFocus);
                runs.forEach(({ source, inserted: [first, ...rest] }) => {
                    first.replaceWith(source);
                    rest.forEach(node => node.remove());
                });
            });
        };

        const reveal = (element) => {
            element.classList.add('is-visible');
            if (element === heroCopy) {
                arrive(element, { origin: 'top', distance: 52, duration: 1620, scale: 1 });
                return;
            }
            if (element === stage) {
                arrive(stage.querySelector('.stage-grid-label'), { origin: 'top', distance: 16 });
                arrive(terminal, { origin: 'top', delay: 180, distance: 46, duration: 1550, scale: .98 });
                if (!terminalBooted) playTerminal();
                return;
            }
            if (element.classList.contains('architecture-diagram')) {
                [...element.children].forEach((item, index) => {
                    arrive(item, { delay: Math.min(index * 55, 420), distance: 18, duration: 950 });
                });
                return;
            }
            if (element.classList.contains('case-study-overview')) {
                [...element.children].forEach((item, index) => arrive(item, { delay: index * 100 }));
                return;
            }
            const siblings = [...element.parentElement.children].filter(child => revealElements.has(child));
            const delay = 70 + Math.min(Math.max(0, siblings.indexOf(element)) * 85, 240);
            let origin = 'bottom';
            if (element.matches('.lab-profile-card, .contact-terminal-card, .lab-timeline-item')) origin = 'left';
            if (element.matches('.lab-copy, .lab-form-card')) origin = 'right';
            if (element.matches('.section-heading, .page-index-card')) origin = 'top';
            arrive(element, { origin, delay });
            element.querySelectorAll('[data-width]').forEach((meter, index) => {
                meter.style.width = meter.dataset.width;
                animate(meter, [{ scale: '0 1' }, { scale: '1 1' }], { duration: 1100, delay: index * 65 });
            });
        };

        if ('IntersectionObserver' in window) {
            const revealObserver = new IntersectionObserver(entries => {
                entries.forEach(entry => {
                    const { target, isIntersecting } = entry;
                    if (!isIntersecting || entered.has(target)) return;
                    entered.add(target);
                    reveal(target);
                });
            }, { rootMargin: '0px 0px -40px 0px' });
            revealElements.forEach(element => revealObserver.observe(element));
            const wordObserver = new IntersectionObserver(entries => {
                entries.forEach(entry => {
                    if (!entry.isIntersecting) return;
                    revealWords(entry.target);
                    wordObserver.unobserve(entry.target);
                });
            }, { rootMargin: '0px 0px -24px 0px' });
            wordElements.forEach(element => wordObserver.observe(element));
            const surfaceObserver = new IntersectionObserver(entries => {
                entries.forEach(({ target, isIntersecting }) => {
                    if (motionSurfaces.has(target)) target.classList.toggle('motion-in-view', isIntersecting);
                    // Reset only after leaving the wider area so the animation itself cannot reset its entry.
                    if (!isIntersecting) entered.delete(target);
                });
            }, { rootMargin: '100px' });
            new Set([...motionSurfaces, ...revealElements]).forEach(element => surfaceObserver.observe(element));
        } else {
            revealElements.forEach(element => {
                element.classList.add('is-visible');
                element.querySelectorAll('[data-width]').forEach(meter => { meter.style.width = meter.dataset.width; });
            });
            motionSurfaces.forEach(element => element.classList.add('motion-in-view'));
        }

        // Duplicate only the decorative marquee track, with a second copy hidden from AT.
        const track = document.querySelector('.signal-track');
        const group = track?.querySelector('.signal-group');
        if (group) {
            const clone = group.cloneNode(true);
            clone.setAttribute('aria-hidden', 'true');
            clone.classList.add('signal-group-copy');
            track.appendChild(clone);
        }

        const paintScroll = () => {
            scrollFrame = 0;
            if (document.hidden) return;
            if (stage) {
                const rect = stage.getBoundingClientRect();
                const travel = Math.max(-1, Math.min(1, (window.innerHeight / 2 - rect.top - rect.height / 2) / window.innerHeight));
                stage.style.setProperty('--stage-shift', allowed() && finePointer.matches ? `${travel * 30}px` : '0px');
            }
            timelines.forEach(timeline => {
                const rect = timeline.getBoundingClientRect();
                const progress = allowed() ? Math.max(0, Math.min(1, (window.innerHeight * .72 - rect.top) / rect.height)) : 1;
                timeline.style.setProperty('--timeline-progress', progress);
            });
        };
        const scheduleScroll = () => {
            if (!scrollFrame && !document.hidden) scrollFrame = requestAnimationFrame(paintScroll);
        };
        window.addEventListener('scroll', scheduleScroll, { passive: true });
        window.addEventListener('resize', scheduleScroll, { passive: true });
        scheduleScroll();

        const clearHover = () => {
            if (!hovered) return;
            const { element } = hovered;
            element.style.removeProperty('transform');
            element.style.removeProperty('--shine-x');
            element.style.removeProperty('--shine-y');
            element.classList.remove('motion-hover');
            hovered = null;
        };
        const resetPointer = () => {
            if (pointerFrame) cancelAnimationFrame(pointerFrame);
            pointerFrame = 0;
            pointer = null;
            clearHover();
        };
        const paintPointer = () => {
            pointerFrame = 0;
            if (!pointer || !allowed() || !finePointer.matches || document.hidden) return;
            root.style.setProperty('--pointer-x', `${pointer.x}px`);
            root.style.setProperty('--pointer-y', `${pointer.y}px`);
            if (!hovered) return;
            const { element, rect } = hovered;
            const x = Math.max(-.5, Math.min(.5, (pointer.x - rect.left) / rect.width - .5));
            const y = Math.max(-.5, Math.min(.5, (pointer.y - rect.top) / rect.height - .5));
            element.style.setProperty('--shine-x', `${(x + .5) * 100}%`);
            element.style.setProperty('--shine-y', `${(y + .5) * 100}%`);
            element.style.transform = element.classList.contains('magnetic')
                ? `translate(${x * 10}px, ${y * 8}px)`
                : element === terminal
                    ? `perspective(950px) rotateX(${y * -20}deg) rotateY(${x * 30}deg) rotateZ(1deg) translateY(-6px)`
                    : `perspective(1100px) rotateX(${y * -7}deg) rotateY(${x * 9}deg) translateY(-4px)`;
        };
        window.addEventListener('pointermove', event => {
            if (!allowed() || !finePointer.matches || event.pointerType === 'touch') return;
            const target = event.target instanceof Element ? event.target.closest(pointerSelector) : null;
            const element = target?.disabled ? null : target;
            if (element !== (hovered?.element ?? null)) {
                clearHover();
                if (element) {
                    hovered = { element, rect: element.getBoundingClientRect() };
                    element.classList.add('motion-hover');
                }
            }
            pointer = { x: event.clientX, y: event.clientY };
            if (!pointerFrame) pointerFrame = requestAnimationFrame(paintPointer);
        }, { passive: true });
        root.addEventListener('pointerleave', resetPointer);
        window.addEventListener('pointercancel', resetPointer);
        window.addEventListener('scroll', resetPointer, { passive: true });
        window.addEventListener('resize', resetPointer, { passive: true });
        window.addEventListener('blur', resetPointer);
        finePointer.addEventListener('change', resetPointer);

        // FLIP: preserve the old positions, then animate the new grid arrangement.
        document.addEventListener('portfolio:filter-start', () => {
            resetPointer();
            beforeFilter = allowed() && !document.hidden
                ? new Map(visibleCards().map(card => [card, card.getBoundingClientRect()]))
                : new Map();
            activeAnimations.forEach(animation => {
                const target = animation.effect?.target;
                if (cards.has(target) || target?.closest(filterCardSelector)) animation.cancel();
            });
        });
        document.addEventListener('portfolio:filter-end', () => {
            visibleCards().forEach((card, i) => {
                card.classList.add('is-visible');
                const rect = card.getBoundingClientRect();
                if (rect.bottom <= 0 || rect.top >= window.innerHeight) {
                    entered.delete(card);
                    return;
                }
                entered.add(card);
                if (!allowed() || document.hidden) return;
                const previous = beforeFilter.get(card);
                if (previous) {
                    const x = previous.left - rect.left;
                    const y = previous.top - rect.top;
                    if (Math.abs(x) + Math.abs(y) >= 1) {
                        animate(card, [{ translate: `${x}px ${y}px` }, { translate: '0 0' }], { duration: 550 });
                    }
                } else {
                    enter(card, Math.min(i * 40, 160), '0 18px');
                }
            });
            beforeFilter.clear();
            scheduleScroll();
        });

        const syncMotion = () => {
            root.dataset.motion = allowed() ? 'full' : 'reduced';
            resetPointer();
            if (replay) {
                replay.hidden = typeof terminal.animate !== 'function';
                replay.disabled = !allowed();
            }
            if (!allowed()) {
                activeAnimations.forEach(animation => animation.cancel());
                revealElements.forEach(element => {
                    element.classList.add('is-visible');
                    element.querySelectorAll('[data-width]').forEach(meter => { meter.style.width = meter.dataset.width; });
                });
            }
            if (toggle) {
                toggle.hidden = false;
                toggle.disabled = systemMotion.matches;
                toggle.setAttribute('aria-pressed', String(!allowed()));
                toggle.setAttribute('aria-label', systemMotion.matches
                    ? 'Animations paused by device preference'
                    : (allowed() ? 'Pause animations' : 'Resume animations'));
                toggle.querySelector('[data-motion-label]').textContent = allowed() ? 'Motion on' : 'Motion paused';
                toggle.title = systemMotion.matches ? 'Animations follow your device’s reduced motion setting' : 'Pause or resume decorative animations';
            }
            scheduleScroll();
        };
        toggle?.addEventListener('click', () => {
            userPaused = !userPaused;
            try { localStorage.setItem('portfolio-motion', userPaused ? 'paused' : 'full'); } catch (_) { /* Preference still applies this visit. */ }
            syncMotion();
        });
        systemMotion.addEventListener('change', syncMotion);
        document.addEventListener('visibilitychange', () => {
            root.classList.toggle('motion-background', document.hidden);
            if (document.hidden) {
                resetPointer();
                if (scrollFrame) cancelAnimationFrame(scrollFrame);
                scrollFrame = 0;
                activeAnimations.forEach(animation => animation.cancel());
            } else { scheduleScroll(); }
        });
        syncMotion();
    });
})();
