/** @odoo-module **/
/**
 * Examination System  Lockdown & Timer JS
 * Handles: Full-screen mode, timer countdown, question navigation, auto-submit
 */

(function () {
    'use strict';

    //  Only activate on exam pages 
    const examPage = document.getElementById('exam-lockdown-page');
    if (!examPage) return;

    //  Read exam config from data attributes 
    const config = examPage.dataset;
    const durationSeconds = parseInt(config.duration, 10) * 60;
    const examId = config.examId;
    const isAdmin = config.isAdmin === '1';
    const csrfToken = config.csrf;
    const submitUrl = `/exam/submit/${examId}`;

    let totalSeconds = durationSeconds;
    let timerInterval = null;
    let isSubmitting = false;

    //  Elements 
    const timerEl = document.getElementById('exam-timer');
    const progressBar = document.getElementById('exam-progress-bar');
    const fullscreenOverlay = document.getElementById('exam-fullscreen-overlay');
    const enterFullscreenBtn = document.getElementById('btn-enter-fullscreen');
    const adminExitBtn = document.getElementById('btn-admin-exit');
    const prevBtn = document.getElementById('btn-prev-question');
    const nextBtn = document.getElementById('btn-next-question');
    const submitBtn = document.getElementById('btn-submit-exam');
    const examForm = document.getElementById('exam-form');
    const timedOutField = document.getElementById('exam-timed-out-field');

    let currentQuestionIndex = 0;
    const questionCards = document.querySelectorAll('.exam-question-card');
    const navButtons = document.querySelectorAll('.exam-q-nav-btn');
    const totalQuestions = questionCards.length;

    //   Full-Screen Management 
    function requestFullscreen() {
        const el = document.documentElement;
        if (el.requestFullscreen) el.requestFullscreen();
        else if (el.webkitRequestFullscreen) el.webkitRequestFullscreen();
        else if (el.mozRequestFullScreen) el.mozRequestFullScreen();
    }

    function isFullscreen() {
        return !!(document.fullscreenElement || document.webkitFullscreenElement || document.mozFullScreenElement);
    }

    function showFullscreenOverlay(show) {
        if (!fullscreenOverlay) return;
        if (show) {
            fullscreenOverlay.classList.remove('hidden');
        } else {
            fullscreenOverlay.classList.add('hidden');
        }
    }

    // Don't enforce fullscreen for admins
    if (!isAdmin) {
        document.addEventListener('fullscreenchange', () => {
            if (!isFullscreen()) {
                showFullscreenOverlay(true);
            } else {
                showFullscreenOverlay(false);
            }
        });

        // Try to auto-enter fullscreen
        requestFullscreen();
        showFullscreenOverlay(false);
    } else {
        showFullscreenOverlay(false);
    }

    if (enterFullscreenBtn) {
        enterFullscreenBtn.addEventListener('click', () => {
            requestFullscreen();
            setTimeout(() => {
                if (isFullscreen()) showFullscreenOverlay(false);
            }, 300);
        });
    }

    //   Intercept exit keys 
    if (!isAdmin) {
        document.addEventListener('keydown', (e) => {
            // Block Escape, F5, F11, Ctrl+W, Ctrl+R, Alt+F4, Ctrl+Shift+I (devtools)
            const blocked = [
                e.key === 'Escape',
                e.key === 'F5',
                e.key === 'F11',
                (e.ctrlKey && e.key === 'w'),
                (e.ctrlKey && e.key === 'r'),
                (e.altKey && e.key === 'F4'),
                (e.ctrlKey && e.shiftKey && (e.key === 'I' || e.key === 'i')),
                (e.ctrlKey && e.shiftKey && (e.key === 'J' || e.key === 'j')),
                (e.ctrlKey && e.key === 'u'),
            ];
            if (blocked.some(Boolean)) {
                e.preventDefault();
                e.stopPropagation();
                return false;
            }
        }, { capture: true });

        // Block context menu
        document.addEventListener('contextmenu', (e) => e.preventDefault());

        // Warn on visibility change (tab switch)
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                // Could log a warning here in the future
            }
        });
    }

    //   Timer 
    function formatTime(seconds) {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        if (h > 0) {
            return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
        }
        return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    }

    function updateTimer() {
        if (totalSeconds <= 0) {
            clearInterval(timerInterval);
            autoSubmit(true);
            return;
        }
        totalSeconds--;
        if (timerEl) timerEl.textContent = formatTime(totalSeconds);

        // Style based on remaining time
        const ratio = totalSeconds / durationSeconds;
        if (timerEl) {
            timerEl.classList.remove('warning', 'critical');
            if (ratio <= 0.1) timerEl.classList.add('critical');
            else if (ratio <= 0.25) timerEl.classList.add('warning');
        }

        // Update progress bar
        if (progressBar) {
            const progressRatio = 1 - (totalSeconds / durationSeconds);
            progressBar.style.width = `${progressRatio * 100}%`;
        }
    }

    if (timerEl) {
        timerEl.textContent = formatTime(totalSeconds);
        timerInterval = setInterval(updateTimer, 1000);
    }

    //   Auto-submit 
    function autoSubmit(timedOut = false) {
        if (isSubmitting) return;
        isSubmitting = true;
        if (timedOutField) timedOutField.value = timedOut ? '1' : '0';
        if (examForm) examForm.submit();
    }

    //   Question Navigation 
    function showQuestion(index) {
        questionCards.forEach((card, i) => {
            card.style.display = i === index ? 'flex' : 'none';
        });
        navButtons.forEach((btn, i) => {
            btn.classList.toggle('active', i === index);
        });
        currentQuestionIndex = index;
        if (prevBtn) prevBtn.disabled = index === 0;
        if (nextBtn) nextBtn.disabled = index === totalQuestions - 1;

        // Show submit only on last question
        if (submitBtn) {
            submitBtn.style.display = index === totalQuestions - 1 ? 'flex' : 'none';
        }
        if (nextBtn) {
            nextBtn.style.display = index === totalQuestions - 1 ? 'none' : 'flex';
        }
    }

    if (prevBtn) prevBtn.addEventListener('click', () => showQuestion(currentQuestionIndex - 1));
    if (nextBtn) nextBtn.addEventListener('click', () => showQuestion(currentQuestionIndex + 1));

    navButtons.forEach((btn, i) => {
        btn.addEventListener('click', () => showQuestion(i));
    });

    //   Track answered questions 
    document.querySelectorAll('.exam-choice-label').forEach((label) => {
        label.addEventListener('click', () => {
            const radio = label.querySelector('input[type="radio"]');
            if (radio) {
                radio.checked = true;
                const questionCard = label.closest('.exam-question-card');
                if (questionCard) {
                    // Mark all siblings deselected
                    questionCard.querySelectorAll('.exam-choice-label').forEach(l => l.classList.remove('selected'));
                    label.classList.add('selected');

                    // Mark nav button as answered
                    const cardIndex = Array.from(questionCards).indexOf(questionCard);
                    if (navButtons[cardIndex]) {
                        navButtons[cardIndex].classList.add('answered');
                    }
                }
            }
        });
    });

    //   Submit button 
    if (submitBtn) {
        submitBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (isSubmitting) return;
            const answeredCount = document.querySelectorAll('.exam-q-nav-btn.answered').length;
            const unanswered = totalQuestions - answeredCount;
            if (unanswered > 0) {
                const msg = unanswered === 1
                    ? '1 question is unanswered. Are you sure you want to submit?'
                    : `${unanswered} questions are unanswered. Are you sure you want to submit?`;
                if (!window.confirm(msg)) return;
            }
            clearInterval(timerInterval);
            autoSubmit(false);
        });
    }

    //   Admin exit button 
    if (adminExitBtn) {
        adminExitBtn.addEventListener('click', () => {
            if (document.exitFullscreen) document.exitFullscreen();
            window.location.href = '/exams';
        });
    }

    //   Initialize 
    showQuestion(0);
})();
