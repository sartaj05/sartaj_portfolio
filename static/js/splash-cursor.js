/* A dependency-free Splash Cursor atmosphere inspired by React Bits. */
(() => {
    'use strict';

    const canvas = document.querySelector('[data-splash-cursor]');
    if (!canvas) return;

    const root = document.documentElement;
    const body = document.body;
    const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const context = canvas.getContext('2d', { alpha: true });
    if (!context) return;

    const ink = ['#39b9ed', '#67d8ff', '#9bc8ff', '#8db84d', '#c8f169'];
    const splashInk = ['#0e86c9', '#2d9cdb', '#39b9ed', '#67d8ff', '#93e9ff'];
    const trails = [];
    const bursts = [];
    const splashes = [];
    const history = [];
    let width = 0;
    let height = 0;
    let ratio = 1;
    let frame = 0;
    let active = false;
    let lastTime = 0;
    let lastPointer = null;
    let pointer = { x: -300, y: -300, targetX: -300, targetY: -300, vx: 0, vy: 0 };

    const canRun = () => finePointer.matches && !reducedMotion.matches && root.dataset.motion === 'full' && !document.hidden;

    const resize = () => {
        ratio = Math.min(window.devicePixelRatio || 1, 1.5);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
    };

    const color = () => ink[Math.floor(Math.random() * ink.length)];
    const splashColor = () => splashInk[Math.floor(Math.random() * splashInk.length)];

    const addTrail = (x, y, vx, vy, intensity = 1) => {
        const amount = Math.min(4, Math.max(1, Math.round(intensity * 2)));
        for (let index = 0; index < amount; index += 1) {
            trails.push({
                x: x + (Math.random() - .5) * 18,
                y: y + (Math.random() - .5) * 18,
                vx: vx * (.18 + Math.random() * .22) + (Math.random() - .5) * 1.8,
                vy: vy * (.18 + Math.random() * .22) + (Math.random() - .5) * 1.8,
                life: .48 + Math.random() * .5,
                maxLife: .7 + Math.random() * .65,
                size: 8 + Math.random() * 17 * Math.min(intensity, 2),
                color: color(),
                spin: (Math.random() - .5) * .04
            });
        }
        if (trails.length > 260) trails.splice(0, trails.length - 260);
    };

    const addBurst = (x, y, force = 1) => {
        const primary = splashColor();
        splashes.push({
            x,
            y,
            radius: 7,
            targetRadius: 54 + force * 20 + Math.random() * 16,
            life: .72,
            rotation: Math.random() * Math.PI * 2,
            phase: Math.random() * Math.PI * 2,
            color: primary,
            secondary: splashColor()
        });
        bursts.push({ x, y, radius: 2, life: .72, force: 20 + force * 14, color: primary });
        for (let index = 0; index < 14; index += 1) {
            const angle = (index / 14) * Math.PI * 2 + Math.random() * .28;
            const speed = (1.1 + Math.random() * 3.6) * force;
            trails.push({
                x, y,
                vx: Math.cos(angle) * speed,
                vy: Math.sin(angle) * speed,
                life: .5 + Math.random() * .45,
                maxLife: 1.05,
                size: 1.5 + Math.random() * 3.5,
                color: splashColor(),
                spin: 0
            });
        }
    };

    const paintTrail = (particle, delta) => {
        particle.life -= delta;
        particle.vx *= .968;
        particle.vy *= .968;
        particle.x += particle.vx * delta * 60;
        particle.y += particle.vy * delta * 60;
        if (particle.life <= 0) return false;

        const alpha = Math.min(1, particle.life / particle.maxLife) * .24;
        const radius = particle.size * (.55 + particle.life / particle.maxLife);
        const gradient = context.createRadialGradient(particle.x, particle.y, 0, particle.x, particle.y, radius);
        gradient.addColorStop(0, rgba(particle.color, alpha));
        gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');
        context.fillStyle = gradient;
        context.beginPath();
        context.arc(particle.x, particle.y, radius, 0, Math.PI * 2);
        context.fill();
        return true;
    };

    const rgba = (hex, alpha) => {
        const value = hex.replace('#', '');
        const number = Number.parseInt(value, 16);
        return `rgba(${number >> 16}, ${(number >> 8) & 255}, ${number & 255}, ${alpha})`;
    };

    const paintSplash = (splash, delta) => {
        splash.life -= delta * 1.4;
        if (splash.life <= 0) return false;

        const age = 1 - splash.life / .72;
        const growth = 1 - Math.pow(1 - Math.min(1, age / .3), 3);
        splash.radius += (splash.targetRadius * growth - splash.radius) * Math.min(1, delta * 18);
        splash.rotation += delta * (1.2 + age * 2.2);

        const fadeIn = Math.min(1, age / .08);
        const fadeOut = Math.min(1, splash.life / .2);
        const alpha = fadeIn * fadeOut;
        const points = 22;

        context.save();
        context.translate(splash.x, splash.y);
        context.rotate(splash.rotation);
        context.globalCompositeOperation = 'source-over';

        const drawBlob = (scale, opacity, offset) => {
            context.beginPath();
            for (let index = 0; index < points; index += 1) {
                const angle = (index / points) * Math.PI * 2;
                const wave = Math.sin(angle * 3 + splash.phase + offset) * .13
                    + Math.sin(angle * 5 - splash.phase * 1.4) * .08
                    + Math.cos(angle * 8 + offset * 2) * .035;
                const radius = splash.radius * scale * (1 + wave);
                const pointX = Math.cos(angle) * radius;
                const pointY = Math.sin(angle) * radius * .76;
                if (index === 0) context.moveTo(pointX, pointY);
                else context.lineTo(pointX, pointY);
            }
            context.closePath();
            return context;
        };

        context.filter = 'blur(10px)';
        context.shadowBlur = 18;
        context.shadowColor = splash.color;
        drawBlob(1.06, .28, 0);
        context.fillStyle = rgba(splash.color, alpha * .12);
        context.fill();
        context.filter = 'none';
        context.shadowBlur = 11;
        context.shadowColor = splash.secondary;

        const gradient = context.createRadialGradient(0, -splash.radius * .12, 0, 0, 0, splash.radius * 1.1);
        gradient.addColorStop(0, rgba('#d7f7ff', alpha * .34));
        gradient.addColorStop(.22, rgba(splash.secondary, alpha * .3));
        gradient.addColorStop(.68, rgba(splash.color, alpha * .2));
        gradient.addColorStop(1, rgba(splash.color, 0));
        drawBlob(.92, .7, 1.2);
        context.fillStyle = gradient;
        context.fill();

        context.shadowBlur = 9;
        context.strokeStyle = rgba('#bcefff', alpha * .32);
        context.lineWidth = 1 + fadeOut * .65;
        drawBlob(.84, .9, 2.1);
        context.stroke();
        context.restore();
        return true;
    };

    const paint = (time) => {
        const delta = lastTime ? Math.min((time - lastTime) / 1000, .04) : .016;
        lastTime = time;
        context.clearRect(0, 0, width, height);

        pointer.x += (pointer.targetX - pointer.x) * Math.min(1, delta * 14);
        pointer.y += (pointer.targetY - pointer.y) * Math.min(1, delta * 14);
        pointer.vx *= .82;
        pointer.vy *= .82;
        history.unshift({ x: pointer.x, y: pointer.y });
        if (history.length > 15) history.pop();

        if (history.length > 2) {
            context.save();
            context.lineCap = 'round';
            context.lineJoin = 'round';
            for (let index = 0; index < 3; index += 1) {
                context.beginPath();
                history.forEach((point, pointIndex) => {
                    const nextX = point.x + Math.sin(pointIndex * 1.8 + index) * (4 + index * 2);
                    const nextY = point.y + Math.cos(pointIndex * 1.5 + index) * (3 + index * 2);
                    if (pointIndex === 0) context.moveTo(nextX, nextY);
                    else context.lineTo(nextX, nextY);
                });
                context.strokeStyle = rgba(index === 2 ? '#c8f169' : '#55cfff', (.05 - index * .01) * (history.length / 15));
                context.lineWidth = 18 - index * 5;
                context.shadowBlur = 18;
                context.shadowColor = index === 2 ? '#c8f169' : '#55cfff';
                context.stroke();
            }
            context.restore();
        }

        if (pointer.x > -100) {
            const bloom = context.createRadialGradient(pointer.x, pointer.y, 0, pointer.x, pointer.y, 125);
            bloom.addColorStop(0, 'rgba(102, 217, 255, .15)');
            bloom.addColorStop(.42, 'rgba(102, 217, 255, .06)');
            bloom.addColorStop(1, 'rgba(102, 217, 255, 0)');
            context.fillStyle = bloom;
            context.beginPath();
            context.arc(pointer.x, pointer.y, 125, 0, Math.PI * 2);
            context.fill();
        }

        for (let index = splashes.length - 1; index >= 0; index -= 1) {
            if (!paintSplash(splashes[index], delta)) splashes.splice(index, 1);
        }

        for (let index = trails.length - 1; index >= 0; index -= 1) {
            if (!paintTrail(trails[index], delta)) trails.splice(index, 1);
        }
        for (let index = bursts.length - 1; index >= 0; index -= 1) {
            const burst = bursts[index];
            burst.life -= delta * 1.8;
            burst.radius += burst.force * delta;
            if (burst.life <= 0) {
                bursts.splice(index, 1);
                continue;
            }
            context.strokeStyle = rgba(burst.color, burst.life * .24);
            context.lineWidth = Math.max(.8, burst.life * 1.6);
            context.beginPath();
            context.arc(burst.x, burst.y, burst.radius, 0, Math.PI * 2);
            context.stroke();
        }

        frame = requestAnimationFrame(paint);
    };

    const start = () => {
        if (active || !canRun()) return;
        active = true;
        lastTime = 0;
        frame = requestAnimationFrame(paint);
    };
    const stop = () => {
        active = false;
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        context.clearRect(0, 0, width, height);
        body.classList.remove('splash-cursor-active');
    };
    const sync = () => canRun() ? start() : stop();

    window.addEventListener('pointermove', event => {
        if (!canRun() || event.pointerType === 'touch') return;
        const previous = lastPointer || { x: event.clientX, y: event.clientY };
        const vx = event.clientX - previous.x;
        const vy = event.clientY - previous.y;
        lastPointer = { x: event.clientX, y: event.clientY };
        pointer.targetX = event.clientX;
        pointer.targetY = event.clientY;
        pointer.vx = vx;
        pointer.vy = vy;
        root.style.setProperty('--surface-pointer-x', `${event.clientX}px`);
        root.style.setProperty('--surface-pointer-y', `${event.clientY}px`);
        root.style.setProperty('--splash-x', `${(event.clientX / Math.max(width, 1)) * 100}%`);
        root.style.setProperty('--splash-y', `${(event.clientY / Math.max(height, 1)) * 100}%`);
        const target = event.target instanceof Element ? event.target.closest('.surface, .project-card, .process-card, .blog-card, .capability-card, .lab-profile-card, .lab-experience, .lab-form-card, .architecture-node, .case-study-facts') : null;
        if (target) {
            const rect = target.getBoundingClientRect();
            target.style.setProperty('--surface-pointer-x', `${event.clientX - rect.left}px`);
            target.style.setProperty('--surface-pointer-y', `${event.clientY - rect.top}px`);
        }
        const speed = Math.min(2.4, Math.max(0.35, Math.hypot(vx, vy) / 12));
        addTrail(event.clientX, event.clientY, vx, vy, speed);
        body.classList.add('splash-cursor-active');
        start();
    }, { passive: true });
    window.addEventListener('pointerdown', event => {
        if (!canRun() || event.pointerType === 'touch') return;
        addBurst(event.clientX, event.clientY, Math.min(2, Math.max(.65, Math.hypot(pointer.vx, pointer.vy) / 12)));
    }, { passive: true });
    window.addEventListener('pointerleave', () => { body.classList.remove('splash-cursor-active'); pointer.targetX = -300; pointer.targetY = -300; });
    window.addEventListener('resize', resize, { passive: true });
    window.addEventListener('blur', stop);
    window.addEventListener('focus', sync);
    document.addEventListener('visibilitychange', sync);
    finePointer.addEventListener('change', sync);
    reducedMotion.addEventListener('change', sync);
    new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ['data-motion'] });

    resize();
    sync();
})();
