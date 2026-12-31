document.addEventListener('DOMContentLoaded', () => {
    const header = document.getElementById('siteHeader');
    const progress = document.getElementById('scrollProgress');
    const backToTop = document.getElementById('backToTop');
    const menuToggle = document.querySelector('.menu-toggle');
    const siteNav = document.getElementById('siteNav');
    const blogArticle = document.getElementById('blogArticle');
    const blogReadingProgress = document.querySelector('[data-blog-reading-progress] span');
    const blogReadingLabel = document.querySelector('[data-blog-reading-label]');

    const updateScrollUI = () => {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        const percent = max > 0 ? (window.scrollY / max) * 100 : 0;
        if (progress) progress.style.width = `${percent}%`;
        if (header) header.classList.toggle('scrolled', window.scrollY > 24);
        if (backToTop) backToTop.classList.toggle('visible', window.scrollY > 450);
        if (blogArticle && blogReadingProgress) {
            const articleRect = blogArticle.getBoundingClientRect();
            const start = articleRect.top + window.scrollY - window.innerHeight * .2;
            const end = articleRect.bottom + window.scrollY - window.innerHeight * .65;
            const readingPercent = end > start ? Math.max(0, Math.min(1, (window.scrollY - start) / (end - start))) : 0;
            blogReadingProgress.style.width = `${readingPercent * 100}%`;
            if (blogReadingLabel) blogReadingLabel.textContent = `READING / ${String(Math.round(readingPercent * 100)).padStart(2, '0')}%`;
        }
    };
    window.addEventListener('scroll', updateScrollUI, { passive: true });
    updateScrollUI();

    if (menuToggle && siteNav) {
        menuToggle.addEventListener('click', () => {
            const open = siteNav.classList.toggle('open');
            menuToggle.setAttribute('aria-expanded', open);
        });
        siteNav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => siteNav.classList.remove('open')));
        window.addEventListener('resize', () => {
            if (window.innerWidth > 680) {
                siteNav.classList.remove('open');
                menuToggle.setAttribute('aria-expanded', 'false');
            }
        }, { passive: true });
    }

    const scrollBehavior = () => document.documentElement.dataset.motion === 'full' ? 'smooth' : 'auto';
    if (backToTop) backToTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: scrollBehavior() }));

    document.querySelectorAll('a[href^="#"]').forEach(anchor => anchor.addEventListener('click', event => {
        const target = document.getElementById(anchor.hash.slice(1));
        if (!target) return;
        event.preventDefault();
        target.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
        if (anchor.classList.contains('skip-link')) {
            target.setAttribute('tabindex', '-1');
            target.focus({ preventScroll: true });
        }
    }));

    const filterButtons = document.querySelectorAll('.filter-btn');
    const projectCards = document.querySelectorAll('[data-project-tags]');
    const emptyFilter = document.querySelector('.empty-filter');
    const projectResults = document.querySelector('[data-project-results]');
    const projectSearch = document.querySelector('[data-project-search]');
    let activeProjectFilter = 'all';
    const normalizeProjectSearch = value => (value || '').toLowerCase().trim();
    const projectFilterMatchers = {
        react: /react|vite|expo|typescript/,
        django: /django|drf/,
        ai: /(^|[\s,/])ai([\s,/]|$)|openai|ollama|groq|gemini|faiss|rag|streamlit/,
        postgresql: /postgresql|postgres|sqlalchemy|\bsql\b/,
        api: /api|rest|fastapi|flask/
    };
    const projectMatchesFilter = (card, filter, query = '') => {
        const tags = card.dataset.projectTags || '';
        const matchesCategory = filter === 'all' || projectFilterMatchers[filter]?.test(tags) || tags.includes(filter);
        const searchableText = `${card.textContent || ''} ${tags}`.toLowerCase();
        return matchesCategory && searchableText.includes(query);
    };
    const filterProjectCards = filter => {
        const query = normalizeProjectSearch(projectSearch?.value);
        let visible = 0;
        projectCards.forEach(card => {
            const show = projectMatchesFilter(card, filter, query);
            card.style.display = show ? '' : 'none';
            if (show) visible += 1;
        });
        const activeButton = [...filterButtons].find(button => button.dataset.filter === filter);
        const category = activeButton?.textContent.replace(/\s+\d+\s*$/, '').trim() || 'projects';
        filterButtons.forEach(button => {
            const count = [...projectCards].filter(card => projectMatchesFilter(card, button.dataset.filter, query)).length;
            const countLabel = button.querySelector('[data-filter-count]');
            if (countLabel) countLabel.textContent = String(count).padStart(2, '0');
        });
        if (projectResults) {
            if (query && filter === 'all') {
                projectResults.textContent = `Showing ${visible} of ${projectCards.length} projects for “${query}”`;
            } else if (query) {
                projectResults.textContent = `Showing ${visible} ${visible === 1 ? 'project' : 'projects'} in ${category} for “${query}”`;
            } else {
                projectResults.textContent = filter === 'all'
                    ? `Showing all ${visible} projects`
                    : `Showing ${visible} ${visible === 1 ? 'project' : 'projects'} in ${category}`;
            }
        }
        if (emptyFilter) {
            emptyFilter.textContent = query
                ? `No projects matched “${query}”. Try a different search.`
                : 'No projects in this category yet - more are on the way.';
            emptyFilter.hidden = visible !== 0;
        }
    };
    filterProjectCards(activeProjectFilter);
    filterButtons.forEach(button => button.addEventListener('click', () => {
        // Capture positions before the grid changes so the motion layer can animate reflow.
        document.dispatchEvent(new CustomEvent('portfolio:filter-start'));
        activeProjectFilter = button.dataset.filter;
        filterButtons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
        filterButtons.forEach(item => item.classList.toggle('active', item === button));
        filterProjectCards(activeProjectFilter);
        document.dispatchEvent(new CustomEvent('portfolio:filter-end'));
    }));
    projectSearch?.addEventListener('input', () => {
        document.dispatchEvent(new CustomEvent('portfolio:filter-start'));
        filterProjectCards(activeProjectFilter);
        document.dispatchEvent(new CustomEvent('portfolio:filter-end'));
    });
    filterButtons.forEach(item => item.setAttribute('aria-pressed', String(item.classList.contains('active'))));

    const blogCards = [...document.querySelectorAll('[data-blog-card]')];
    const blogSearch = document.querySelector('[data-blog-search]');
    const blogFilterButtons = [...document.querySelectorAll('[data-blog-filter]')];
    const blogResults = document.querySelector('[data-blog-results]');
    const blogEmpty = document.querySelector('[data-blog-empty]');
    let activeBlogCategory = 'all';
    const normalizeBlogText = value => (value || '').toLowerCase().trim();
    const filterBlogCards = () => {
        if (!blogCards.length) return;
        const query = normalizeBlogText(blogSearch?.value);
        const matches = blogCards.filter(card => {
            const category = normalizeBlogText(card.dataset.blogCategory);
            const content = normalizeBlogText(card.textContent);
            const matchesCategory = activeBlogCategory === 'all' || category === activeBlogCategory;
            return matchesCategory && content.includes(query);
        });
        const visible = matches.length;
        const matchingCards = new Set(matches);
        if (blogCards.some(card => card.hidden === matchingCards.has(card))) {
            document.dispatchEvent(new CustomEvent('portfolio:filter-start'));
            blogCards.forEach(card => { card.hidden = !matchingCards.has(card); });
            document.dispatchEvent(new CustomEvent('portfolio:filter-end'));
        }
        if (blogResults) blogResults.textContent = `Showing ${visible} of ${blogCards.length} notes`;
        if (blogEmpty) blogEmpty.hidden = visible !== 0;
    };
    blogFilterButtons.forEach(button => button.addEventListener('click', () => {
        activeBlogCategory = normalizeBlogText(button.dataset.blogFilter);
        blogFilterButtons.forEach(item => {
            const active = item === button;
            item.classList.toggle('is-active', active);
            item.setAttribute('aria-pressed', String(active));
        });
        filterBlogCards();
    }));
    blogSearch?.addEventListener('input', filterBlogCards);
    filterBlogCards();

    const aiDemo = document.querySelector('[data-ai-demo]');
    if (aiDemo) {
        const scenarios = {
            summarize: {
                input: 'Exam report / 12 pages',
                check: 'Sources attached / schema ok',
                output: 'Summary queued / citations preserved',
                status: 'READY',
            },
            validate: {
                input: 'Model response / JSON',
                check: 'Schema check / 14 fields',
                output: 'Safe result / fallback not needed',
                status: 'PASS',
            },
            recover: {
                input: 'Provider timeout / 8s',
                check: 'Retry budget / exhausted',
                output: 'Fallback route / deterministic response',
                status: 'FALLBACK',
            },
        };
        const buttons = [...aiDemo.querySelectorAll('[data-ai-demo-trigger]')];
        const panel = aiDemo.querySelector('[role="tabpanel"]');
        const status = aiDemo.querySelector('[data-ai-demo-status]');
        const input = aiDemo.querySelector('[data-ai-demo-input]');
        const check = aiDemo.querySelector('[data-ai-demo-check]');
        const output = aiDemo.querySelector('[data-ai-demo-output]');
        const renderAiDemo = key => {
            const scenario = scenarios[key] || scenarios.summarize;
            if (input) input.textContent = scenario.input;
            if (check) check.textContent = scenario.check;
            if (output) output.textContent = scenario.output;
            if (status) status.textContent = scenario.status;
            buttons.forEach(button => {
                const active = button.dataset.aiDemoTrigger === key;
                button.classList.toggle('is-active', active);
                button.setAttribute('aria-selected', String(active));
                button.setAttribute('tabindex', active ? '0' : '-1');
                if (active) panel?.setAttribute('aria-labelledby', button.id);
            });
        };
        buttons.forEach((button, index) => {
            button.addEventListener('click', () => renderAiDemo(button.dataset.aiDemoTrigger));
            button.addEventListener('keydown', event => {
                const direction = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
                if (event.key !== 'Home' && event.key !== 'End' && !direction) return;
                event.preventDefault();
                const nextIndex = event.key === 'Home'
                    ? 0
                    : event.key === 'End'
                        ? buttons.length - 1
                        : (index + direction + buttons.length) % buttons.length;
                buttons[nextIndex].focus();
                renderAiDemo(buttons[nextIndex].dataset.aiDemoTrigger);
            });
        });
        renderAiDemo('summarize');
    }

    // Optional Plausible custom event: see which project links attract clicks.
    document.querySelectorAll('.project-links a').forEach(link => link.addEventListener('click', () => {
        if (typeof window.plausible !== 'function') return;
        const project = link.closest('.project-card')?.querySelector('h3')?.textContent?.trim() || 'Unknown project';
        window.plausible('Project link click', { props: { project } });
    }));

    const form = document.getElementById('contactForm');
    if (form) {
        const inquiryType = document.getElementById('inquiryType');
        const projectFields = document.getElementById('projectInquiryFields');
        const subjectLabel = document.getElementById('subjectLabel');
        const subjectInput = document.getElementById('subject');
        const messageLabel = document.getElementById('messageLabel');
        const messageInput = document.getElementById('message');
        const briefType = document.querySelector('[data-brief-type]');
        const briefBudget = document.querySelector('[data-brief-budget]');
        const briefTimeline = document.querySelector('[data-brief-timeline]');
        const briefLabel = document.querySelector('[data-brief-label]');
        const contactFlowSteps = [...form.querySelectorAll('[data-contact-step]')];
        const contactFlowStatus = form.querySelector('[data-contact-flow-status]');
        const updateContactFlow = isProjectInquiry => {
            const projectType = document.getElementById('projectType')?.value || '';
            const timeline = document.getElementById('timeline')?.value || '';
            const messageReady = Boolean(messageInput?.value.trim());
            const contextReady = isProjectInquiry ? Boolean(projectType && timeline && messageReady) : messageReady;
            const activeStep = contextReady ? 'review' : 'context';
            const status = isProjectInquiry
                ? (contextReady ? 'Brief ready to review' : 'Complete the project details below')
                : (messageReady ? 'Message ready to review' : 'Add a short message to continue');
            contactFlowSteps.forEach(step => {
                const key = step.dataset.contactStep;
                const isComplete = key === 'scope' || (key === 'context' && contextReady);
                const isCurrent = key === activeStep;
                step.classList.toggle('is-complete', isComplete);
                step.classList.toggle('is-current', isCurrent);
                if (isCurrent) step.setAttribute('aria-current', 'step');
                else step.removeAttribute('aria-current');
            });
            if (contactFlowStatus) contactFlowStatus.textContent = status;
        };
        const updateProjectBrief = () => {
            const projectType = document.getElementById('projectType');
            const budgetRange = document.getElementById('budgetRange');
            const timeline = document.getElementById('timeline');
            const isProjectInquiry = inquiryType?.value === 'project';
            if (briefLabel) briefLabel.textContent = isProjectInquiry ? 'YOUR PROJECT BRIEF' : 'YOUR MESSAGE BRIEF';
            if (briefType) briefType.textContent = isProjectInquiry ? (projectType?.value || 'Choose a project type') : 'General question or opportunity';
            if (briefBudget) briefBudget.textContent = isProjectInquiry ? (budgetRange?.value || 'Budget range not selected') : 'Reply by email';
            if (briefTimeline) briefTimeline.textContent = isProjectInquiry ? (timeline?.value || 'Timeline not selected') : 'No project timeline needed';
            updateContactFlow(isProjectInquiry);
        };
        const updateInquiryFields = () => {
            const isProjectInquiry = inquiryType?.value === 'project';
            if (projectFields) {
                projectFields.hidden = !isProjectInquiry;
                projectFields.disabled = !isProjectInquiry;
            }
            if (subjectLabel) subjectLabel.textContent = isProjectInquiry ? 'Project name or short title' : 'Subject';
            if (subjectInput) subjectInput.placeholder = isProjectInquiry ? 'e.g. Customer booking platform' : 'What would you like to ask?';
            if (messageLabel) messageLabel.textContent = isProjectInquiry ? 'What do you need built?' : 'Your message';
            if (messageInput) messageInput.placeholder = isProjectInquiry
                ? 'Describe the goal, main features, and any important requirements...'
                : 'Tell me what you would like to discuss...';
            updateProjectBrief();
        };
        inquiryType?.addEventListener('change', updateInquiryFields);
        ['projectType', 'budgetRange', 'timeline'].forEach(id => document.getElementById(id)?.addEventListener('change', updateProjectBrief));
        messageInput?.addEventListener('input', updateProjectBrief);
        updateInquiryFields();

        form.addEventListener('submit', async event => {
            event.preventDefault();
            const button = document.getElementById('submitBtn');
            const alertBox = document.getElementById('formAlert');
            const original = button.innerHTML;
            button.disabled = true;
            button.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Sending...';
            try {
                const formData = new FormData(form);
                if (formData.get('website')) throw new Error('Your message could not be sent. Please email me directly.');

                const accessKey = form.dataset.web3formsAccessKey;
                let response;
                if (accessKey) {
                    const payload = Object.fromEntries(formData.entries());
                    delete payload.csrfmiddlewaretoken;
                    delete payload.form_started;
                    delete payload.website;
                    payload.access_key = accessKey;
                    payload.from_name = 'Sartaj Ahamad Portfolio';
                    payload.replyto = String(formData.get('email') || '').trim();
                    payload.botcheck = '';
                    response = await fetch('https://api.web3forms.com/submit', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                } else {
                    response = await fetch(form.action, {
                        method: 'POST',
                        body: formData,
                        headers: { 'X-Requested-With': 'XMLHttpRequest' }
                    });
                }
                const contentType = response.headers.get('content-type') || '';
                if (!contentType.includes('application/json')) {
                    await response.text();
                    throw new Error('The message could not be sent from the website. You can open a prefilled email draft instead.');
                }
                const data = await response.json();
                if (!response.ok || !data.success) throw new Error(data.message || 'Please try again.');
                const success = document.createElement('div');
                success.className = 'alert alert-success';
                success.setAttribute('role', 'status');
                success.textContent = data.message || 'Your message was sent.';
                alertBox.replaceChildren(success);
                form.reset();
                updateInquiryFields();
            } catch (error) {
                const warning = document.createElement('div');
                warning.className = 'alert alert-warning';
                warning.setAttribute('role', 'alert');
                warning.textContent = error.message || 'Something went wrong. Please email me directly.';
                const draftLink = document.createElement('a');
                const formData = new FormData(form);
                const senderName = String(formData.get('name') || '').trim();
                const senderEmail = String(formData.get('email') || '').trim();
                const subject = String(formData.get('subject') || 'Portfolio contact').trim();
                const message = String(formData.get('message') || '').trim();
                const details = [
                    ['Inquiry type', formData.get('inquiry_type')],
                    ['Project type', formData.get('project_type')],
                    ['Estimated budget', formData.get('budget_range')],
                    ['Preferred timeline', formData.get('timeline')],
                ].filter(([, value]) => value).map(([label, value]) => `${label}: ${value}`);
                const body = [
                    `Name: ${senderName}`,
                    `Email: ${senderEmail}`,
                    ...details,
                    '',
                    message,
                ].join('\n');
                draftLink.href = `mailto:sartaj.ahamad0502@gmail.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
                draftLink.className = 'contact-email-fallback';
                draftLink.textContent = 'Open a prefilled email draft';
                warning.append(document.createElement('br'), draftLink);
                alertBox.replaceChildren(warning);
            } finally {
                button.disabled = false;
                button.innerHTML = original;
            }
        });
    }

    const caseShareButton = document.querySelector('[data-share-page]');
    const caseCopyButton = document.querySelector('[data-copy-page]');
    const caseShareStatus = document.querySelector('[data-share-status]');
    const copyCaseStudyUrl = async () => {
        let copied = false;
        try {
            if (navigator.clipboard?.writeText) {
                await navigator.clipboard.writeText(window.location.href);
                copied = true;
            } else {
                const field = document.createElement('textarea');
                field.value = window.location.href;
                field.setAttribute('readonly', '');
                field.style.position = 'fixed';
                field.style.opacity = '0';
                document.body.append(field);
                field.select();
                copied = document.execCommand('copy');
                field.remove();
            }
        } catch (_) {
            copied = false;
        }
        if (caseShareStatus) caseShareStatus.textContent = copied ? 'Link copied. Share it anywhere.' : 'Copy failed. Select the page address to share it.';
        return copied;
    };
    caseShareButton?.addEventListener('click', async () => {
        if (!navigator.share) {
            await copyCaseStudyUrl();
            return;
        }
        try {
            await navigator.share({ title: document.title, url: window.location.href });
            if (caseShareStatus) caseShareStatus.textContent = 'Share sheet opened.';
        } catch (error) {
            if (error?.name === 'AbortError') return;
            await copyCaseStudyUrl();
        }
    });
    caseCopyButton?.addEventListener('click', copyCaseStudyUrl);

    const caseSections = document.querySelectorAll('.case-study-main :is(.case-study-block, .case-study-decision, .case-study-verification)[id]');
    const caseNavLinks = [...document.querySelectorAll('[data-case-study-nav] a')];
    const caseStudyMain = document.querySelector('.case-study-main');
    const caseReadingProgress = document.querySelector('[data-case-reading-progress]');
    const caseReadingFill = document.querySelector('[data-case-reading-fill]');
    const caseReadingLabel = document.querySelector('[data-case-reading-label]');
    if (caseStudyMain && caseReadingProgress && caseReadingFill && caseReadingLabel) {
        let progressFrame = 0;
        const updateCaseReadingProgress = () => {
            progressFrame = 0;
            const rect = caseStudyMain.getBoundingClientRect();
            const start = rect.top + window.scrollY;
            const end = rect.bottom + window.scrollY - window.innerHeight;
            const percent = end > start ? Math.round(Math.max(0, Math.min(1, (window.scrollY - start) / (end - start))) * 100) : 100;
            caseReadingFill.style.transform = `scaleX(${percent / 100})`;
            caseReadingLabel.textContent = `${String(percent).padStart(2, '0')}%`;
            caseReadingProgress.setAttribute('aria-valuenow', String(percent));
        };
        const scheduleCaseProgress = () => {
            if (progressFrame) return;
            progressFrame = window.requestAnimationFrame(updateCaseReadingProgress);
        };
        window.addEventListener('scroll', scheduleCaseProgress, { passive: true });
        window.addEventListener('resize', scheduleCaseProgress, { passive: true });
        updateCaseReadingProgress();
    }
    if (caseSections.length && caseNavLinks.length && 'IntersectionObserver' in window) {
        const caseSectionObserver = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (!entry.isIntersecting) return;
                caseNavLinks.forEach(link => link.classList.toggle('is-current', link.getAttribute('href') === `#${entry.target.id}`));
            });
        }, { rootMargin: '-25% 0px -60% 0px', threshold: 0 });
        caseSections.forEach(section => caseSectionObserver.observe(section));
    }

    const lightbox = document.getElementById('projectLightbox');
    const lightboxImage = document.getElementById('projectLightboxImage');
    const lightboxCaption = document.getElementById('projectLightboxCaption');
    const lightboxPanel = lightbox?.querySelector('.project-lightbox-panel');
    const lightboxFigures = [...document.querySelectorAll('.case-study-screenshot-grid figure')];
    if (lightbox && lightboxImage && lightboxCaption && lightboxFigures.length) {
        let previousFocus = null;
        const closeLightbox = () => {
            lightbox.hidden = true;
            document.body.classList.remove('project-lightbox-open');
            lightboxImage.removeAttribute('src');
            previousFocus?.focus();
        };
        const openLightbox = figure => {
            const image = figure.querySelector('img');
            if (!image) return;
            previousFocus = figure;
            lightboxImage.src = image.currentSrc || image.src;
            lightboxImage.alt = image.alt;
            lightboxCaption.textContent = figure.querySelector('figcaption')?.textContent?.trim() || image.alt;
            lightbox.hidden = false;
            document.body.classList.add('project-lightbox-open');
            lightboxPanel?.focus();
        };
        lightboxFigures.forEach(figure => {
            const image = figure.querySelector('img');
            figure.tabIndex = 0;
            figure.setAttribute('role', 'button');
            figure.setAttribute('aria-label', `Open ${image?.alt || 'project screenshot'} in a larger preview`);
            figure.addEventListener('click', () => openLightbox(figure));
            figure.addEventListener('keydown', event => {
                if (event.key !== 'Enter' && event.key !== ' ') return;
                event.preventDefault();
                openLightbox(figure);
            });
        });
        lightbox.querySelectorAll('[data-lightbox-close]').forEach(control => control.addEventListener('click', closeLightbox));
        document.addEventListener('keydown', event => {
            if (event.key === 'Escape' && !lightbox.hidden) closeLightbox();
        });
    }
});
