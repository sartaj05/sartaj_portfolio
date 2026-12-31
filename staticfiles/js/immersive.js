/* Small, dependency-free interactions for the local portfolio preview. */
(() => {
    'use strict';

    document.addEventListener('DOMContentLoaded', () => {
        initializeProofCounters();
        initializeParticleAssembly();
        initializeProfileOrbit();
        initializeTerminalOrbit();
        initializeAiLabOrbit();
        initializeProjectSpotlight();
        initializeExperienceInspector();
    });

    function initializeProofCounters() {
        const counters = [...document.querySelectorAll('[data-proof-counter]')];
        if (!counters.length) return;
        const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const animateCounter = counter => {
            const target = Number(counter.dataset.target);
            const suffix = counter.dataset.suffix || '';
            if (!Number.isFinite(target)) return;
            if (reducedMotion) {
                counter.textContent = `${target}${suffix}`;
                return;
            }
            const startedAt = performance.now();
            const duration = 850;
            const frame = now => {
                const progress = Math.min(1, (now - startedAt) / duration);
                const eased = 1 - Math.pow(1 - progress, 3);
                counter.textContent = `${Math.round(target * eased)}${suffix}`;
                if (progress < 1) window.requestAnimationFrame(frame);
            };
            window.requestAnimationFrame(frame);
        };
        if (!('IntersectionObserver' in window)) {
            counters.forEach(animateCounter);
            return;
        }
        const observer = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (!entry.isIntersecting) return;
                observer.unobserve(entry.target);
                animateCounter(entry.target);
            });
        }, { threshold: .6 });
        counters.forEach(counter => observer.observe(counter));
    }

    function initializeParticleAssembly() {
        const canvas = document.querySelector('[data-assembly-canvas]');
        const button = document.querySelector('[data-assembly-toggle]');
        if (!canvas || !button) return;

        const context = canvas.getContext('2d', { alpha: true });
        if (!context) return;
        const stage = canvas.closest('.hero-stage');
        const label = button.querySelector('[data-assembly-label]');
        const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        const particles = [];
        let width = 0;
        let height = 0;
        let ratio = 1;
        let frame = 0;
        let lastTime = 0;
        let progress = 0;
        let replaying = true;
        let visible = true;
        let seed = Math.random() * 1000;

        const resetParticles = () => {
            particles.length = 0;
            const amount = Math.min(140, Math.max(72, Math.round(width * height / 2100)));
            for (let index = 0; index < amount; index += 1) {
                const ring = index % 3;
                const angle = (index / amount) * Math.PI * 2 * 3 + ring * .42;
                const radius = Math.min(width, height) * (.31 + ring * .055);
                particles.push({
                    x: Math.random() * width,
                    y: Math.random() * height,
                    originX: Math.random() * width,
                    originY: Math.random() * height,
                    ring,
                    angle,
                    radius,
                    size: 1 + Math.random() * 1.8,
                    phase: Math.random() * Math.PI * 2,
                    color: index % 7 === 0 ? '#c8f169' : (index % 4 === 0 ? '#48b8ed' : '#93e9ff')
                });
            }
        };

        const resize = () => {
            const rect = stage.getBoundingClientRect();
            width = rect.width;
            height = rect.height;
            ratio = Math.min(window.devicePixelRatio || 1, 1.7);
            canvas.width = Math.round(width * ratio);
            canvas.height = Math.round(height * ratio);
            canvas.style.width = `${width}px`;
            canvas.style.height = `${height}px`;
            context.setTransform(ratio, 0, 0, ratio, 0, 0);
            resetParticles();
            progress = reducedMotion.matches ? 1 : 0;
            paint(0);
        };

        const paint = time => {
            if (!width || !height) return;
            context.clearRect(0, 0, width, height);
            const centerX = width * .5;
            const centerY = height * .49;
            const elapsed = time || performance.now();
            const ease = progress * progress * (3 - 2 * progress);
            const positions = particles.map(particle => {
                const orbit = particle.angle + elapsed * .00012 * (particle.ring % 2 ? 1 : -1) + seed * .002;
                const wobble = Math.sin(elapsed * .0007 + particle.phase) * 3;
                const targetX = centerX + Math.cos(orbit) * (particle.radius + wobble);
                const targetY = centerY + Math.sin(orbit) * (particle.radius * .72 + wobble);
                const scatterX = particle.originX + Math.sin(elapsed * .0002 + particle.phase) * 8;
                const scatterY = particle.originY + Math.cos(elapsed * .0002 + particle.phase) * 8;
                return {
                    x: scatterX + (targetX - scatterX) * ease,
                    y: scatterY + (targetY - scatterY) * ease,
                    particle
                };
            });

            context.save();
            context.translate(centerX, centerY);
            context.rotate(Math.sin(elapsed * .00015) * .08);
            context.strokeStyle = `rgba(75, 196, 241, ${.08 + ease * .12})`;
            context.lineWidth = 1;
            context.beginPath();
            context.ellipse(0, 0, Math.min(width, height) * .33, Math.min(width, height) * .23, .2, 0, Math.PI * 2);
            context.stroke();
            context.restore();

            if (ease > .18) {
                context.lineWidth = .65;
                for (let index = 0; index < positions.length; index += 1) {
                    const current = positions[index];
                    const next = positions[(index + 1) % positions.length];
                    if (current.particle.ring !== next.particle.ring) continue;
                    context.strokeStyle = `rgba(83, 199, 243, ${(ease - .18) * .19})`;
                    context.beginPath();
                    context.moveTo(current.x, current.y);
                    context.lineTo(next.x, next.y);
                    context.stroke();
                }
            }

            positions.forEach(({ x, y, particle }) => {
                const pulse = .78 + (Math.sin(elapsed * .0015 + particle.phase) + 1) * .23;
                context.globalAlpha = .3 + ease * .7;
                context.fillStyle = particle.color;
                context.shadowBlur = 11 * pulse * ease;
                context.shadowColor = particle.color;
                context.beginPath();
                context.arc(x, y, particle.size * pulse, 0, Math.PI * 2);
                context.fill();
            });
            context.globalAlpha = 1;
            context.shadowBlur = 0;
        };

        const stop = () => {
            if (frame) cancelAnimationFrame(frame);
            frame = 0;
        };
        const tick = time => {
            frame = 0;
            if (document.hidden || !visible || document.documentElement.dataset.motion !== 'full' || reducedMotion.matches) return;
            const delta = lastTime ? Math.min(time - lastTime, 40) : 16;
            lastTime = time;
            if (replaying) {
                progress = Math.min(1, progress + delta / 1450);
                if (progress === 1) replaying = false;
            }
            paint(time);
            frame = requestAnimationFrame(tick);
        };
        const start = () => {
            if (!frame && !document.hidden && visible && document.documentElement.dataset.motion === 'full' && !reducedMotion.matches) {
                lastTime = 0;
                frame = requestAnimationFrame(tick);
            } else if (reducedMotion.matches || document.documentElement.dataset.motion !== 'full') {
                progress = 1;
                paint(performance.now());
            }
        };

        button.addEventListener('click', () => {
            particles.forEach(particle => {
                particle.originX = Math.random() * width;
                particle.originY = Math.random() * height;
            });
            seed = Math.random() * 1000;
            progress = 0;
            replaying = true;
            start();
            if (label) label.textContent = 'Assembly sequence running';
            window.setTimeout(() => { if (label) label.textContent = 'Replay particle assembly'; }, 1800);
        });

        const resizeObserver = new ResizeObserver(resize);
        resizeObserver.observe(stage);
        if ('IntersectionObserver' in window) {
            new IntersectionObserver(([entry]) => {
                visible = entry.isIntersecting;
                if (visible) start(); else stop();
            }, { rootMargin: '120px' }).observe(stage);
        }
        new MutationObserver(start).observe(document.documentElement, { attributes: true, attributeFilter: ['data-motion'] });
        document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
        reducedMotion.addEventListener('change', () => reducedMotion.matches ? stop() : start());
        resize();
        start();
    }

    function initializeProfileOrbit() {
        const orbit = document.querySelector('[data-profile-rotator]');
        const card = orbit?.querySelector('[data-profile-card]');
        const resetButton = document.querySelector('[data-profile-reset]');
        if (!orbit || !card) return;

        let yaw = -18;
        let pitch = -5;
        let zoom = 1;
        let drag = null;
        const render = (animate = false) => {
            if (animate) card.classList.add('profile-card-settling');
            else card.classList.remove('profile-card-settling');
            card.style.transform = `perspective(1000px) rotateX(${pitch}deg) rotateY(${yaw}deg) scale(${zoom})`;
            window.setTimeout(() => card.classList.remove('profile-card-settling'), 430);
        };
        const reset = () => { yaw = -18; pitch = -5; zoom = 1; render(true); };

        orbit.addEventListener('pointerdown', event => {
            if (event.button !== 0 && event.pointerType === 'mouse') return;
            drag = { x: event.clientX, y: event.clientY, yaw, pitch };
            orbit.setPointerCapture(event.pointerId);
            orbit.classList.add('is-dragging');
        });
        orbit.addEventListener('pointermove', event => {
            if (drag) {
                yaw = drag.yaw + (event.clientX - drag.x) * .58;
                pitch = Math.max(-70, Math.min(70, drag.pitch - (event.clientY - drag.y) * .42));
                render();
                return;
            }
            if (event.pointerType === 'touch') return;
            const rect = orbit.getBoundingClientRect();
            const horizontal = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
            const vertical = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height));
            yaw = (horizontal - .5) * 360;
            pitch = (.5 - vertical) * 115;
            render();
        });
        const release = event => {
            if (!drag) return;
            drag = null;
            orbit.classList.remove('is-dragging');
            if (orbit.hasPointerCapture(event.pointerId)) orbit.releasePointerCapture(event.pointerId);
        };
        orbit.addEventListener('pointerup', release);
        orbit.addEventListener('pointercancel', release);
        orbit.addEventListener('wheel', event => {
            event.preventDefault();
            zoom = Math.max(.78, Math.min(1.28, zoom + (event.deltaY < 0 ? .045 : -.045)));
            render();
        }, { passive: false });
        orbit.addEventListener('keydown', event => {
            const keyMoves = { ArrowLeft: [-14, 0], ArrowRight: [14, 0], ArrowUp: [0, -10], ArrowDown: [0, 10] };
            if (keyMoves[event.key]) {
                event.preventDefault();
                yaw += keyMoves[event.key][0];
                pitch = Math.max(-70, Math.min(70, pitch + keyMoves[event.key][1]));
                render(true);
            } else if (event.key === '+' || event.key === '=') {
                event.preventDefault(); zoom = Math.min(1.28, zoom + .08); render(true);
            } else if (event.key === '-') {
                event.preventDefault(); zoom = Math.max(.78, zoom - .08); render(true);
            } else if (event.key === 'Home') {
                event.preventDefault(); reset();
            }
        });
        resetButton?.addEventListener('click', reset);
        render();
    }

    function initializeTerminalOrbit() {
        const terminal = document.querySelector('[data-terminal-rotator]');
        const resetButton = document.querySelector('[data-terminal-reset]');
        if (!terminal) return;

        let yaw = -5;
        let pitch = -3;
        let zoom = 1;
        let drag = null;
        const render = (animate = false) => {
            if (animate) terminal.classList.add('terminal-card-settling');
            else terminal.classList.remove('terminal-card-settling');
            terminal.style.transform = `perspective(1100px) rotateX(${pitch}deg) rotateY(${yaw}deg) rotateZ(1deg) scale(${zoom})`;
            if (animate) window.setTimeout(() => terminal.classList.remove('terminal-card-settling'), 430);
        };
        const reset = () => { yaw = -5; pitch = -3; zoom = 1; render(true); };
        const onControl = target => target instanceof Element && Boolean(target.closest('button, a, input, select, textarea'));

        terminal.addEventListener('pointermove', event => {
            if (drag) {
                yaw = Math.max(-50, Math.min(50, drag.yaw + (event.clientX - drag.x) * .35));
                pitch = Math.max(-34, Math.min(34, drag.pitch - (event.clientY - drag.y) * .22));
                render();
                return;
            }
            if (event.pointerType === 'touch' || onControl(event.target)) return;
            const rect = terminal.getBoundingClientRect();
            const horizontal = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
            const vertical = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height));
            yaw = (horizontal - .5) * 42;
            pitch = (.5 - vertical) * 26;
            render();
        });
        terminal.addEventListener('pointerdown', event => {
            if (onControl(event.target) || (event.button !== 0 && event.pointerType === 'mouse')) return;
            drag = { x: event.clientX, y: event.clientY, yaw, pitch };
            terminal.setPointerCapture(event.pointerId);
            terminal.classList.add('is-orbit-dragging');
        });
        const release = event => {
            if (!drag) return;
            drag = null;
            terminal.classList.remove('is-orbit-dragging');
            if (terminal.hasPointerCapture(event.pointerId)) terminal.releasePointerCapture(event.pointerId);
        };
        terminal.addEventListener('pointerup', release);
        terminal.addEventListener('pointercancel', release);
        terminal.addEventListener('wheel', event => {
            event.preventDefault();
            zoom = Math.max(.78, Math.min(1.24, zoom + (event.deltaY < 0 ? .045 : -.045)));
            render();
        }, { passive: false });
        terminal.addEventListener('keydown', event => {
            const moves = { ArrowLeft: [-18, 0], ArrowRight: [18, 0], ArrowUp: [0, -10], ArrowDown: [0, 10] };
            if (moves[event.key]) {
                event.preventDefault();
                yaw = Math.max(-50, Math.min(50, yaw + moves[event.key][0]));
                pitch = Math.max(-34, Math.min(34, pitch + moves[event.key][1]));
                render(true);
            } else if (event.key === '+' || event.key === '=') {
                event.preventDefault(); zoom = Math.min(1.24, zoom + .08); render(true);
            } else if (event.key === '-') {
                event.preventDefault(); zoom = Math.max(.78, zoom - .08); render(true);
            } else if (event.key === 'Home') {
                event.preventDefault(); reset();
            }
        });
        resetButton?.addEventListener('click', reset);
        render();
    }

    function initializeAiLabOrbit() {
        const visual = document.querySelector('[data-ai-lab-visual]');
        const object = visual?.querySelector('[data-ai-lab-object]');
        if (!visual || !object) return;

        const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        let pointerFrame = 0;
        let visible = true;

        const setValue = (name, value) => object.style.setProperty(name, value);
        const resetPointer = () => {
            setValue('--ai-tilt-x', '0deg');
            setValue('--ai-tilt-y', '0deg');
        };
        const paint = () => {
            pointerFrame = 0;
            if (!visible || document.hidden || reducedMotion.matches || document.documentElement.dataset.motion !== 'full') {
                resetPointer();
                setValue('--ai-scroll-depth', '0px');
                return;
            }
            const rect = visual.getBoundingClientRect();
            const travel = Math.max(-1, Math.min(1, (window.innerHeight / 2 - (rect.top + rect.height / 2)) / window.innerHeight));
            setValue('--ai-scroll-depth', `${travel * 18}px`);
        };
        const schedule = () => {
            if (!pointerFrame && !document.hidden) pointerFrame = requestAnimationFrame(paint);
        };

        visual.addEventListener('pointermove', event => {
            if (event.pointerType === 'touch' || reducedMotion.matches || document.documentElement.dataset.motion !== 'full') return;
            const rect = visual.getBoundingClientRect();
            const horizontal = Math.max(-.5, Math.min(.5, (event.clientX - rect.left) / rect.width - .5));
            const vertical = Math.max(-.5, Math.min(.5, (event.clientY - rect.top) / rect.height - .5));
            setValue('--ai-tilt-y', `${horizontal * 9}deg`);
            setValue('--ai-tilt-x', `${vertical * -7}deg`);
            schedule();
        }, { passive: true });
        visual.addEventListener('pointerleave', () => { resetPointer(); schedule(); });
        visual.addEventListener('pointercancel', () => { resetPointer(); schedule(); });
        window.addEventListener('scroll', schedule, { passive: true });
        window.addEventListener('resize', schedule, { passive: true });
        window.addEventListener('blur', () => { resetPointer(); schedule(); });
        reducedMotion.addEventListener('change', () => { resetPointer(); schedule(); });
        new MutationObserver(schedule).observe(document.documentElement, { attributes: true, attributeFilter: ['data-motion'] });
        if ('IntersectionObserver' in window) {
            new IntersectionObserver(([entry]) => {
                visible = entry.isIntersecting;
                if (!visible) resetPointer();
                schedule();
            }, { rootMargin: '120px' }).observe(visual);
        }
        schedule();
    }

    function initializeExperienceInspector() {
        const dialog = document.querySelector('[data-experience-dialog]');
        if (!dialog || typeof dialog.showModal !== 'function') return;
        const role = dialog.querySelector('[data-inspector-role]');
        const company = dialog.querySelector('[data-inspector-company]');
        const duration = dialog.querySelector('[data-inspector-duration]');
        const location = dialog.querySelector('[data-inspector-location]');
        const description = dialog.querySelector('[data-inspector-description]');
        const tech = dialog.querySelector('[data-inspector-tech]');

        document.querySelectorAll('[data-experience-open]').forEach(button => {
            button.hidden = false;
            button.addEventListener('click', () => {
                const card = button.closest('.experience-inspect-card');
                if (!card) return;
                role.textContent = card.querySelector('h2')?.textContent.trim() || 'Experience';
                company.textContent = card.querySelector('h3')?.textContent.trim() || '';
                duration.textContent = card.querySelector('.timeline-meta span:first-child')?.textContent.trim() || '';
                location.textContent = card.querySelector('.timeline-meta span:last-child')?.textContent.trim() || '';
                description.textContent = card.querySelector(':scope > p')?.textContent.trim() || '';
                tech.replaceChildren(...[...card.querySelectorAll('.tag-row .tag')].map(source => {
                    const tag = document.createElement('span');
                    tag.className = 'tag';
                    tag.textContent = source.textContent.trim();
                    return tag;
                }));
                dialog.showModal();
            });
        });
        dialog.querySelector('[data-experience-close]')?.addEventListener('click', () => dialog.close());
        dialog.addEventListener('click', event => {
            if (event.target === dialog) dialog.close();
        });
    }

    function initializeProjectSpotlight() {
        document.querySelectorAll('.project-card[data-preview-image]').forEach(card => {
            const visual = card.querySelector('.project-visual');
            const preview = card.dataset.previewImage;
            if (!visual || !preview || visual.querySelector('.project-card-screenshot, .project-card-preview-image')) return;
            const image = document.createElement('img');
            image.className = 'project-card-preview-image';
            image.src = preview;
            image.alt = '';
            image.setAttribute('aria-hidden', 'true');
            image.loading = 'lazy';
            image.decoding = 'async';
            visual.classList.add('has-preview');
            visual.prepend(image);
        });

        const dialog = document.querySelector('[data-project-spotlight]');
        if (!dialog || typeof dialog.showModal !== 'function') return;

        const fields = {
            index: dialog.querySelector('[data-spotlight-index]'),
            image: dialog.querySelector('[data-spotlight-image]'),
            title: dialog.querySelector('[data-spotlight-title]'),
            description: dialog.querySelector('[data-spotlight-description]'),
            role: dialog.querySelector('[data-spotlight-role]'),
            built: dialog.querySelector('[data-spotlight-built]'),
            result: dialog.querySelector('[data-spotlight-result]'),
            tech: dialog.querySelector('[data-spotlight-tech]'),
            caseStudy: dialog.querySelector('[data-spotlight-case-study]'),
            code: dialog.querySelector('[data-spotlight-code]'),
            frontend: dialog.querySelector('[data-spotlight-frontend]'),
            live: dialog.querySelector('[data-spotlight-live]'),
            count: dialog.querySelector('[data-spotlight-count]'),
            screenshotControls: dialog.querySelector('[data-spotlight-screenshot-controls]'),
            screenshotCount: dialog.querySelector('[data-spotlight-image-count]'),
            screenshotCaption: dialog.querySelector('[data-spotlight-image-caption]'),
            screenshotPrevious: dialog.querySelector('[data-spotlight-image-previous]'),
            screenshotNext: dialog.querySelector('[data-spotlight-image-next]')
        };
        let currentCards = [];
        let currentIndex = 0;
        let currentScreenshots = [];
        let currentScreenshotIndex = 0;
        let screenshotTouchStart = null;

        const showScreenshot = () => {
            const screenshot = currentScreenshots[currentScreenshotIndex];
            if (!screenshot) return;
            fields.image.src = screenshot.src;
            fields.image.alt = screenshot.alt || 'Project interface screenshot';
            fields.screenshotControls.hidden = currentScreenshots.length < 2;
            fields.screenshotCaption.hidden = !screenshot.caption;
            fields.screenshotCaption.textContent = screenshot.caption || '';
            fields.screenshotCount.textContent = `SCREEN / ${String(currentScreenshotIndex + 1).padStart(2, '0')} OF ${String(currentScreenshots.length).padStart(2, '0')}`;
        };

        const showProject = () => {
            const card = currentCards[currentIndex];
            if (!card) return;
            const title = card.querySelector('.project-content h2')?.textContent.trim() || 'Selected project';
            const facts = [...card.querySelectorAll('.case-study-details > div')];
            const getFact = label => facts.find(fact => fact.querySelector('strong')?.textContent.trim().toLowerCase() === label)?.querySelector('p')?.textContent.trim() || '';
            const caseStudy = card.querySelector('[data-project-link="case-study"]');
            const code = card.querySelector('[data-project-link="code"]');
            const frontend = card.querySelector('[data-project-link="frontend"]');
            const live = card.querySelector('[data-project-link="live"]');

            fields.index.textContent = card.querySelector('.project-card-top > span')?.textContent.trim() || 'PROJECT / SELECTED';
            fields.title.textContent = title;
            fields.description.textContent = card.querySelector('.project-content > p')?.textContent.trim() || '';
            fields.role.textContent = getFact('role');
            fields.built.textContent = getFact('built');
            fields.result.textContent = getFact('result');
            currentScreenshots = [...card.querySelectorAll('[data-preview-src]')].map(item => ({
                src: item.dataset.previewSrc,
                alt: item.dataset.previewAlt,
                caption: item.dataset.previewCaption
            }));
            if (!currentScreenshots.length) currentScreenshots = [{ src: card.dataset.previewImage || '', alt: `${title} project preview`, caption: '' }];
            currentScreenshotIndex = 0;
            showScreenshot();
            fields.caseStudy.href = caseStudy?.href || '#';
            [[fields.code, code], [fields.frontend, frontend], [fields.live, live]].forEach(([target, source]) => {
                target.hidden = !source;
                if (source) target.href = source.href;
            });
            fields.tech.replaceChildren(...[...card.querySelectorAll('.project-content .tag-row .tag')].map(source => {
                const tag = document.createElement('span');
                tag.className = 'tag';
                tag.textContent = source.textContent.trim();
                return tag;
            }));
            fields.count.textContent = `PROJECT / ${String(currentIndex + 1).padStart(2, '0')} OF ${String(currentCards.length).padStart(2, '0')}`;
        };
        const moveProject = step => {
            if (currentCards.length < 2) return;
            currentIndex = (currentIndex + step + currentCards.length) % currentCards.length;
            showProject();
        };

        document.querySelectorAll('[data-project-focus]').forEach(button => {
            button.hidden = false;
            button.addEventListener('click', () => {
                const card = button.closest('.project-spotlight-card');
                if (!card) return;
                currentCards = [...document.querySelectorAll('.project-spotlight-card')].filter(item => !item.hidden && item.style.display !== 'none');
                currentIndex = Math.max(0, currentCards.indexOf(card));
                showProject();
                dialog.showModal();
            });
        });

        dialog.querySelector('[data-spotlight-previous]')?.addEventListener('click', () => moveProject(-1));
        dialog.querySelector('[data-spotlight-next]')?.addEventListener('click', () => moveProject(1));
        fields.screenshotPrevious?.addEventListener('click', () => {
            currentScreenshotIndex = (currentScreenshotIndex - 1 + currentScreenshots.length) % currentScreenshots.length;
            showScreenshot();
        });
        fields.screenshotNext?.addEventListener('click', () => {
            currentScreenshotIndex = (currentScreenshotIndex + 1) % currentScreenshots.length;
            showScreenshot();
        });
        fields.image?.addEventListener('pointerdown', event => {
            if (event.pointerType === 'mouse' || currentScreenshots.length < 2) return;
            screenshotTouchStart = { x: event.clientX, y: event.clientY };
        });
        fields.image?.addEventListener('pointerup', event => {
            if (!screenshotTouchStart) return;
            const deltaX = event.clientX - screenshotTouchStart.x;
            const deltaY = event.clientY - screenshotTouchStart.y;
            screenshotTouchStart = null;
            if (Math.abs(deltaX) < 48 || Math.abs(deltaX) < Math.abs(deltaY)) return;
            currentScreenshotIndex = (currentScreenshotIndex + (deltaX < 0 ? 1 : -1) + currentScreenshots.length) % currentScreenshots.length;
            showScreenshot();
        });
        fields.image?.addEventListener('pointercancel', () => { screenshotTouchStart = null; });
        fields.image?.addEventListener('keydown', event => {
            if ((event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') || currentScreenshots.length < 2) return;
            event.preventDefault();
            event.stopPropagation();
            currentScreenshotIndex = (currentScreenshotIndex + (event.key === 'ArrowRight' ? 1 : -1) + currentScreenshots.length) % currentScreenshots.length;
            showScreenshot();
        });
        dialog.addEventListener('keydown', event => {
            if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
            event.preventDefault();
            moveProject(event.key === 'ArrowRight' ? 1 : -1);
        });
        dialog.querySelector('[data-spotlight-close]')?.addEventListener('click', () => dialog.close());
        dialog.addEventListener('click', event => {
            if (event.target === dialog) dialog.close();
        });
    }
})();
