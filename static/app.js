mermaid.initialize({
  startOnLoad: false,
  theme: "dark",
  themeVariables: {
    primaryColor: "#1e293b",
    primaryTextColor: "#f1f5f9",
    primaryBorderColor: "#3b82f6",
    lineColor: "#60a5fa",
    secondaryColor: "#312e81",
    tertiaryColor: "#0f172a",
  },
});

const lectureList = document.getElementById("lectureList");
const storeBadge = document.getElementById("storeBadge");
const exportBtn = document.getElementById("exportBtn");
const diffBadge = document.getElementById("diffBadge");
const durationBadge = document.getElementById("durationBadge");
const slideCounter = document.getElementById("slideCounter");
const lectureTitle = document.getElementById("lectureTitle");
const quizScoreEl = document.getElementById("quizScore");
const deckProgressFill = document.getElementById("deckProgressFill");

const slideKicker = document.getElementById("slideKicker");
const slidePages = document.getElementById("slidePages");
const slideTitle = document.getElementById("slideTitle");
const slideBullets = document.getElementById("slideBullets");
const diagramContainer = document.getElementById("diagramContainer");
const slideTakeaway = document.getElementById("slideTakeaway");
const scriptText = document.getElementById("scriptText");
const quizBox = document.getElementById("quizBox");

const prevBtn = document.getElementById("prevBtn");
const playBtn = document.getElementById("playBtn");
const nextBtn = document.getElementById("nextBtn");
const waveform = document.getElementById("waveform");
const narrationState = document.getElementById("narrationState");
const captionPreview = document.getElementById("captionPreview");
const voiceSelect = document.getElementById("voiceSelect");
const speedSelect = document.getElementById("speedSelect");
const autoAdvanceToggle = document.getElementById("autoAdvanceToggle");
const ttsAudio = document.getElementById("ttsAudio");

// Live Lip-Sync AI Professor Avatar refs
const professorAvatar = document.getElementById("professorAvatar");
const profStatusLabel = document.getElementById("profStatusLabel");
const profHead = document.getElementById("profHead");
const profEyes = document.getElementById("profEyes");
const mouthCavity = document.getElementById("mouthCavity");
const mouthTeeth = document.getElementById("mouthTeeth");
const mouthTongue = document.getElementById("mouthTongue");
const mouthUpperLip = document.getElementById("mouthUpperLip");
const mouthLowerLip = document.getElementById("mouthLowerLip");
const browL = document.getElementById("browL");
const browR = document.getElementById("browR");

const raiseHandTopBtn = document.getElementById("raiseHandTopBtn");
const pausedBanner = document.getElementById("pausedBanner");
const pausedSlideLabel = document.getElementById("pausedSlideLabel");
const resumeLectureBtn = document.getElementById("resumeLectureBtn");
const qaFeed = document.getElementById("qaFeed");
const qaInput = document.getElementById("qaInput");
const qaSendBtn = document.getElementById("qaSendBtn");
const micBtn = document.getElementById("micBtn");

// Modal refs
const createModal = document.getElementById("createModal");
const newLectureBtn = document.getElementById("newLectureBtn");
const closeModalBtn = document.getElementById("closeModalBtn");
const cancelModalBtn = document.getElementById("cancelModalBtn");
const generateBtn = document.getElementById("generateBtn");
const lectureFileInput = document.getElementById("lectureFileInput");
const selectedFileLabel = document.getElementById("selectedFileLabel");
const textTitleInput = document.getElementById("textTitleInput");
const textBodyInput = document.getElementById("textBodyInput");
const slideCountSelect = document.getElementById("slideCountSelect");
const depthSelect = document.getElementById("depthSelect");
const genStatus = document.getElementById("genStatus");

let currentLecture = null;
let currentSlideIdx = 0;
let isPlaying = false;
let wasPausedByHand = false;
let qaHistory = [];
let quizAnswered = {};
let activeModalMode = "pdf";
let audioCache = new Map();
let recognition = null;
let lipAudioCtx = null;
let lipAnalyser = null;
let lipSource = null;
let lipRafId = null;
let fallbackLipTimer = null;
let smoothOpen = 0;
let smoothSpread = 0;

function applyMouthPose(openAmt, spreadAmt, headTilt = 0, browLift = 0) {
  // Clamp normalized animation controls (0..1)
  const o = Math.max(0, Math.min(1, openAmt));
  const sp = Math.max(-0.3, Math.min(1, spreadAmt));

  const rx = 5.8 + sp * 2.2 - o * 0.7;
  const ry = 0.55 + o * 5.8;
  const cy = 70.1 + o * 1.4;

  mouthCavity.setAttribute("rx", rx.toFixed(2));
  mouthCavity.setAttribute("ry", ry.toFixed(2));
  mouthCavity.setAttribute("cy", cy.toFixed(2));

  // Upper teeth peek slightly when mouth opens
  const teethH = o > 0.18 ? Math.min(2.1, o * 2.4) : 0;
  mouthTeeth.setAttribute("x", (60 - rx * 0.78).toFixed(2));
  mouthTeeth.setAttribute("width", (rx * 1.56).toFixed(2));
  mouthTeeth.setAttribute("y", (cy - ry + 0.3).toFixed(2));
  mouthTeeth.setAttribute("height", teethH.toFixed(2));

  // Tongue rises gently on wider vowel openings
  const tongueRy = o > 0.42 ? (o - 0.35) * 3.1 : 0;
  mouthTongue.setAttribute("cy", (cy + ry * 0.48).toFixed(2));
  mouthTongue.setAttribute("rx", (rx * 0.56).toFixed(2));
  mouthTongue.setAttribute("ry", tongueRy.toFixed(2));

  const leftX = 60 - rx - 0.9;
  const rightX = 60 + rx + 0.9;
  const upperCtrlY = 68.3 - o * 0.7;
  const lowerCtrlY = 71.7 + o * 6.8;

  mouthUpperLip.setAttribute(
    "d",
    `M${leftX.toFixed(1)} 70.1 Q${(60 - rx * 0.45).toFixed(1)} ${upperCtrlY.toFixed(1)} 60 ${(69.2 - o * 0.35).toFixed(1)} Q${(60 + rx * 0.45).toFixed(1)} ${upperCtrlY.toFixed(1)} ${rightX.toFixed(1)} 70.1`
  );
  mouthLowerLip.setAttribute(
    "d",
    `M${(leftX + 0.6).toFixed(1)} ${(70.6 + o * 0.9).toFixed(1)} Q60 ${lowerCtrlY.toFixed(1)} ${(rightX - 0.6).toFixed(1)} ${(70.6 + o * 0.9).toFixed(1)}`
  );

  // Subtle expressive head movement & eyebrow lift
  if (profHead) {
    profHead.style.transform = `translateY(${(-o * 0.7).toFixed(2)}px) rotate(${headTilt.toFixed(2)}deg)`;
  }
  if (browL && browR) {
    const dy = -browLift * 2.0;
    browL.setAttribute("d", `M41 ${(46 + dy).toFixed(1)} Q47 ${(43 + dy).toFixed(1)} 53 ${(45.5 + dy).toFixed(1)}`);
    browR.setAttribute("d", `M67 ${(45.5 + dy).toFixed(1)} Q73 ${(43 + dy).toFixed(1)} 79 ${(46 + dy).toFixed(1)}`);
  }
}

function initLipAudioGraph() {
  if (lipAudioCtx) return;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    lipAudioCtx = new AudioCtx();
    lipAnalyser = lipAudioCtx.createAnalyser();
    lipAnalyser.fftSize = 256;
    lipAnalyser.smoothingTimeConstant = 0.55;
    lipSource = lipAudioCtx.createMediaElementSource(ttsAudio);
    lipSource.connect(lipAnalyser);
    lipAnalyser.connect(lipAudioCtx.destination);
  } catch {
    lipAudioCtx = null;
  }
}

function startLipSyncFromAudio() {
  stopLipSync();
  initLipAudioGraph();
  if (lipAudioCtx && lipAudioCtx.state === "suspended") {
    lipAudioCtx.resume().catch(() => {});
  }
  professorAvatar.classList.add("speaking");
  profStatusLabel.textContent = "Live";

  if (!lipAnalyser) {
    startFallbackLipSync();
    return;
  }

  const bins = new Uint8Array(lipAnalyser.frequencyBinCount);
  let t = 0;
  const tick = () => {
    if (!isPlaying) return;
    lipAnalyser.getByteFrequencyData(bins);
    // Low-mid vocal formant (mouth openness) & upper-mid formant (width/spread)
    let lowSum = 0;
    for (let i = 2; i < 18; i++) lowSum += bins[i];
    let highSum = 0;
    for (let i = 18; i < 52; i++) highSum += bins[i];

    const targetOpen = Math.min(1, Math.max(0, (lowSum / 16 - 22) / 115));
    const targetSpread = Math.min(1, Math.max(-0.2, (highSum / 34 - 16) / 95));

    smoothOpen += (targetOpen - smoothOpen) * 0.42;
    smoothSpread += (targetSpread - smoothSpread) * 0.35;

    t += 0.04;
    const tilt = Math.sin(t * 0.9) * 1.4 + smoothOpen * 0.8;
    applyMouthPose(smoothOpen, smoothSpread, tilt, smoothOpen * 0.65);
    lipRafId = requestAnimationFrame(tick);
  };
  lipRafId = requestAnimationFrame(tick);
}

function startFallbackLipSync() {
  stopLipSync();
  professorAvatar.classList.add("speaking");
  profStatusLabel.textContent = "Live";
  let step = 0;
  fallbackLipTimer = setInterval(() => {
    if (!isPlaying) return;
    step += 1;
    const open = (Math.abs(Math.sin(step * 0.7)) * 0.65 + (Math.random() * 0.25));
    const spread = Math.cos(step * 0.45) * 0.45;
    applyMouthPose(open, spread, Math.sin(step * 0.15) * 1.3, open * 0.4);
  }, 85);
}

function stopLipSync() {
  if (lipRafId) cancelAnimationFrame(lipRafId);
  lipRafId = null;
  if (fallbackLipTimer) clearInterval(fallbackLipTimer);
  fallbackLipTimer = null;
  smoothOpen = 0;
  smoothSpread = 0;
  professorAvatar?.classList.remove("speaking");
  if (profStatusLabel) profStatusLabel.textContent = "AI Prof";
  applyMouthPose(0, 0, 0, 0);
}

// Natural idle eye blinking every few seconds
setInterval(() => {
  if (!profEyes) return;
  profEyes.style.transformOrigin = "60px 53px";
  profEyes.style.transform = "scaleY(0.1)";
  setTimeout(() => {
    if (profEyes) profEyes.style.transform = "scaleY(1)";
  }, 130);
}, 3800);

function escapeHtml(s) {
  return String(s).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab-content").forEach((c) => c.classList.toggle("active", c.id === `tab-${name}`));
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

async function loadLibrary(openLectureId = null) {
  const [hRes, lRes] = await Promise.all([fetch("/health"), fetch("/api/lectures")]);
  const health = await hRes.json();
  const data = await lRes.json();

  storeBadge.textContent = health.store === "pgvector_postgres" ? "Cloud: Synced" : "DB: Local";

  const lectures = data.lectures || [];
  lectureList.innerHTML = "";
  for (const l of lectures) {
    const div = document.createElement("div");
    div.className = "lecture-item" + (currentLecture && currentLecture.id === l.id ? " active" : "");
    const delBtnHtml = l.is_demo
      ? ""
      : `<button class="lecture-del-btn" title="Delete lecture" data-del-id="${l.id}">×</button>`;
    div.innerHTML = `
      <div class="lecture-item-top">
        <div class="lecture-item-title">${escapeHtml(l.title)}</div>
        ${delBtnHtml}
      </div>
      <div class="lecture-item-meta">
        <span>${l.slide_count} slides · ${l.difficulty}</span>
        ${l.is_demo ? '<span class="demo-tag">DEMO</span>' : ""}
      </div>
    `;
    div.onclick = (e) => {
      if (e.target.closest(".lecture-del-btn")) return;
      openLecture(l.id);
    };
    const delBtn = div.querySelector(".lecture-del-btn");
    if (delBtn) {
      delBtn.onclick = async (e) => {
        e.stopPropagation();
        if (!confirm(`Delete lecture "${l.title}"?`)) return;
        const delRes = await fetch(`/api/lectures/${l.id}`, { method: "DELETE" });
        if (delRes.ok) {
          if (currentLecture && currentLecture.id === l.id) {
            currentLecture = null;
          }
          await loadLibrary();
        }
      };
    }
    lectureList.appendChild(div);
  }

  const targetId = openLectureId || (currentLecture ? currentLecture.id : lectures[0]?.id);
  if (targetId && (!currentLecture || openLectureId)) {
    await openLecture(targetId);
  }
}

async function openLecture(id) {
  stopNarration();
  const res = await fetch(`/api/lectures/${id}`);
  if (!res.ok) return;
  currentLecture = await res.json();
  currentSlideIdx = 0;
  qaHistory = [];
  quizAnswered = {};
  audioCache.clear();
  pausedBanner.style.display = "none";
  qaFeed.innerHTML = '<div class="empty-note">Interrupt anytime mid-lecture! Ask a question about this slide or source document, then resume right where you paused.</div>';

  lectureTitle.textContent = currentLecture.title;
  diffBadge.textContent = currentLecture.difficulty || "Intermediate";
  durationBadge.textContent = `${currentLecture.estimated_minutes || currentLecture.slides.length} min`;
  exportBtn.href = `/api/lectures/${currentLecture.id}/export`;

  document.querySelectorAll(".lecture-item").forEach((el, idx) => {
    el.classList.toggle("active", el.querySelector(".lecture-item-title")?.textContent === currentLecture.title);
  });

  updateQuizScore();
  await renderSlide(0);
}

async function renderDiagram(mermaidCode, slideNum) {
  if (!mermaidCode) {
    diagramContainer.innerHTML = '<span style="color:#64748b;font-size:0.8rem;">Concept summary</span>';
    return;
  }
  // Render wide 4+ node chains vertically on narrow diagram cards for crisp legibility
  let code = mermaidCode;
  if (slideNum === 1 && code.includes("flowchart LR") && code.includes("Caller Audio")) {
    code = code.replace("flowchart LR", "flowchart TD");
  }
  try {
    const { svg } = await mermaid.render(`mmd-${currentLecture.id}-${slideNum}-${Date.now()}`, code);
    diagramContainer.innerHTML = svg;
  } catch {
    diagramContainer.innerHTML = `<pre style="font-size:0.72rem;color:#93c5fd;margin:0;white-space:pre-wrap;">${escapeHtml(mermaidCode)}</pre>`;
  }
}

function renderQuiz(slide) {
  const q = slide.quiz;
  if (!q || !q.options) {
    quizBox.innerHTML = '<div class="empty-note">No quiz question for this slide.</div>';
    return;
  }
  const chosen = quizAnswered[slide.slide_number];
  quizBox.innerHTML = `<div class="quiz-q">${escapeHtml(q.question)}</div>`;
  q.options.forEach((opt, idx) => {
    const btn = document.createElement("button");
    btn.className = "quiz-opt";
    btn.textContent = opt;
    if (chosen !== undefined) {
      btn.disabled = true;
      if (idx === q.correct_index) btn.classList.add("correct");
      else if (idx === chosen) btn.classList.add("wrong");
    }
    btn.onclick = () => {
      quizAnswered[slide.slide_number] = idx;
      updateQuizScore();
      renderQuiz(slide);
    };
    quizBox.appendChild(btn);
  });
  if (chosen !== undefined && q.explanation) {
    const exp = document.createElement("div");
    exp.className = "quiz-exp";
    exp.textContent = q.explanation;
    quizBox.appendChild(exp);
  }
}

function updateQuizScore() {
  if (!currentLecture) return;
  const total = Object.keys(quizAnswered).length;
  const correct = Object.entries(quizAnswered).filter(([snum, idx]) => {
    const slide = currentLecture.slides.find((s) => String(s.slide_number) === snum);
    return slide?.quiz && slide.quiz.correct_index === idx;
  }).length;
  quizScoreEl.textContent = `${correct} / ${total}`;
}

async function renderSlide(index) {
  if (!currentLecture || !currentLecture.slides.length) return;
  currentSlideIdx = Math.max(0, Math.min(index, currentLecture.slides.length - 1));
  const slide = currentLecture.slides[currentSlideIdx];
  const total = currentLecture.slides.length;

  slideCounter.textContent = `Slide ${currentSlideIdx + 1} / ${total}`;
  deckProgressFill.style.width = `${((currentSlideIdx + 1) / total) * 100}%`;
  slideKicker.textContent = slide.kicker || `SECTION ${currentSlideIdx + 1}`;
  slidePages.textContent = `Source: p.${(slide.source_pages || [1]).join(", ")}`;
  slideTitle.textContent = slide.title;
  slideTakeaway.textContent = slide.key_takeaway || "";
  scriptText.textContent = slide.narration_script || "";
  captionPreview.textContent = (slide.narration_script || "").slice(0, 90) + "...";

  slideBullets.innerHTML = "";
  (slide.bullets || []).forEach((b) => {
    const li = document.createElement("li");
    li.textContent = b;
    slideBullets.appendChild(li);
  });

  renderQuiz(slide);
  await renderDiagram(slide.mermaid_diagram, slide.slide_number);
}

function setPlayingUI(playing, label = null) {
  isPlaying = playing;
  playBtn.textContent = playing ? "⏸" : "▶";
  waveform.classList.toggle("playing", playing);
  narrationState.textContent = label || (playing ? "Narrating live..." : "Paused");
  if (!playing) {
    stopLipSync();
  }
}

function stopNarration() {
  ttsAudio.pause();
  ttsAudio.currentTime = 0;
  window.speechSynthesis?.cancel();
  setPlayingUI(false, "Ready to play");
}

async function getSlideAudioUrl(text, cacheKey) {
  const voice = voiceSelect ? voiceSelect.value : "coral";
  const key = `${cacheKey}-${voice}`;
  if (audioCache.has(key)) return audioCache.get(key);
  const res = await fetch("/api/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, voice }),
  });
  if (!res.ok) throw new Error("TTS unavailable");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  audioCache.set(key, url);
  return url;
}

async function speakText(text, cacheKey = null, onEnded = null) {
  setPlayingUI(true, "Synthesizing voice...");
  try {
    const url = cacheKey ? await getSlideAudioUrl(text, cacheKey) : await getSlideAudioUrl(text, `tmp-${Date.now()}`);
    ttsAudio.src = url;
    ttsAudio.playbackRate = parseFloat(speedSelect.value || "1");
    ttsAudio.onended = () => {
      setPlayingUI(false, "Slide complete");
      if (onEnded) onEnded();
    };
    setPlayingUI(true, "Narrating live...");
    await ttsAudio.play();
    startLipSyncFromAudio();
  } catch {
    // Graceful browser Web Speech API fallback
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utt = new SpeechSynthesisUtterance(text);
      utt.rate = parseFloat(speedSelect.value || "1");
      utt.onend = () => {
        setPlayingUI(false, "Slide complete");
        if (onEnded) onEnded();
      };
      setPlayingUI(true, "Narrating (browser voice)...");
      startFallbackLipSync();
      window.speechSynthesis.speak(utt);
    } else {
      setPlayingUI(false, "Audio unavailable");
    }
  }
}

async function playCurrentSlide() {
  if (!currentLecture) return;
  const slide = currentLecture.slides[currentSlideIdx];
  pausedBanner.style.display = "none";
  wasPausedByHand = false;
  captionPreview.textContent = slide.narration_script;
  await speakText(slide.narration_script, `${currentLecture.id}-s${slide.slide_number}`, async () => {
    if (autoAdvanceToggle.checked && currentSlideIdx < currentLecture.slides.length - 1) {
      await renderSlide(currentSlideIdx + 1);
      await playCurrentSlide();
    }
  });
}

playBtn.addEventListener("click", () => {
  if (isPlaying) {
    ttsAudio.pause();
    window.speechSynthesis?.cancel();
    setPlayingUI(false, "Paused");
  } else if (ttsAudio.src && ttsAudio.currentTime > 0 && !ttsAudio.ended) {
    ttsAudio.playbackRate = parseFloat(speedSelect.value || "1");
    ttsAudio.play();
    setPlayingUI(true, "Narrating live...");
    startLipSyncFromAudio();
  } else {
    playCurrentSlide();
  }
});

speedSelect.addEventListener("change", () => {
  ttsAudio.playbackRate = parseFloat(speedSelect.value || "1");
});

voiceSelect?.addEventListener("change", () => {
  if (isPlaying) {
    stopNarration();
    playCurrentSlide();
  }
});

prevBtn.addEventListener("click", async () => {
  stopNarration();
  await renderSlide(currentSlideIdx - 1);
});

nextBtn.addEventListener("click", async () => {
  stopNarration();
  await renderSlide(currentSlideIdx + 1);
});

// RAISE HAND INTERRUPTION
function triggerRaiseHand() {
  if (isPlaying) {
    ttsAudio.pause();
    window.speechSynthesis?.cancel();
    setPlayingUI(false, "Paused for Q&A");
    wasPausedByHand = true;
  }
  pausedSlideLabel.textContent = `Slide ${currentSlideIdx + 1}`;
  pausedBanner.style.display = "flex";
  switchTab("qa");
  qaInput.focus();
}

raiseHandTopBtn.addEventListener("click", triggerRaiseHand);
resumeLectureBtn.addEventListener("click", () => {
  pausedBanner.style.display = "none";
  if (wasPausedByHand && ttsAudio.src && ttsAudio.currentTime > 0 && !ttsAudio.ended) {
    ttsAudio.play();
    setPlayingUI(true, "Narrating live...");
    startLipSyncFromAudio();
  } else {
    playCurrentSlide();
  }
});

function appendQa(role, label, html) {
  const empty = qaFeed.querySelector(".empty-note");
  if (empty) empty.remove();
  const div = document.createElement("div");
  div.className = `qa-msg ${role}`;
  div.innerHTML = `<div class="label">${label}</div><div>${html}</div>`;
  qaFeed.appendChild(div);
  qaFeed.scrollTop = qaFeed.scrollHeight;
  return div;
}

async function sendRaiseHandQuestion() {
  const q = qaInput.value.trim();
  if (!q || !currentLecture) return;
  qaInput.value = "";
  triggerRaiseHand();

  appendQa("user", "You (Raised Hand)", escapeHtml(q));
  const pending = appendQa("prof", "AI Professor", "Thinking from source PDF...");
  qaSendBtn.disabled = true;

  try {
    const res = await fetch(`/api/lectures/${currentLecture.id}/raise-hand`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: q,
        current_slide_index: currentSlideIdx,
        current_sentence: captionPreview.textContent,
        history: qaHistory.slice(-4),
      }),
    });
    const data = await res.json();
    qaHistory.push({ role: "user", content: q });
    qaHistory.push({ role: "assistant", content: data.answer });

    const formatted = escapeHtml(data.answer).replace(/\[p\.(\d+)\]/g, '<span class="cite-pill">p.$1</span>');
    pending.innerHTML = `<div class="label">AI Professor (${data.latency_ms} ms)</div><div>${formatted}</div>`;

    // Speak the professor's answer aloud!
    await speakText(data.answer.replace(/\[p\.\d+\]/g, ""), null);
  } catch (err) {
    pending.innerHTML = `<div class="label">Error</div><div>${escapeHtml(err.message)}</div>`;
  } finally {
    qaSendBtn.disabled = false;
  }
}

qaSendBtn.addEventListener("click", sendRaiseHandQuestion);
qaInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendRaiseHandQuestion();
});

// Free Browser Mic Input for Raise Hand
micBtn.addEventListener("click", () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    alert("Speech recognition is not supported in this browser. Try Chrome.");
    return;
  }
  if (recognition) {
    recognition.stop();
    recognition = null;
    micBtn.classList.remove("recording");
    return;
  }
  triggerRaiseHand();
  recognition = new SR();
  recognition.lang = "en-US";
  recognition.onresult = (e) => {
    qaInput.value = e.results[0][0].transcript;
    sendRaiseHandQuestion();
  };
  recognition.onend = () => {
    micBtn.classList.remove("recording");
    recognition = null;
  };
  micBtn.classList.add("recording");
  recognition.start();
});

// CREATE LECTURE MODAL
newLectureBtn.addEventListener("click", () => {
  createModal.style.display = "flex";
  genStatus.textContent = "";
});
[closeModalBtn, cancelModalBtn].forEach((b) =>
  b.addEventListener("click", () => (createModal.style.display = "none"))
);
document.querySelectorAll(".m-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeModalMode = btn.dataset.mtab;
    document.querySelectorAll(".m-tab").forEach((x) => x.classList.toggle("active", x === btn));
    document.querySelectorAll(".m-content").forEach((c) => c.classList.toggle("active", c.id === `mtab-${activeModalMode}`));
  });
});
lectureFileInput.addEventListener("change", () => {
  selectedFileLabel.textContent = lectureFileInput.files[0]?.name || "Choose PDF or TXT file (max 8 MB)";
});

generateBtn.addEventListener("click", async () => {
  generateBtn.disabled = true;
  genStatus.textContent = "Parsing source, designing slides, Mermaid diagrams & quizzes...";
  try {
    let res;
    if (activeModalMode === "pdf") {
      const file = lectureFileInput.files[0];
      if (!file) throw new Error("Please select a PDF or TXT file.");
      const form = new FormData();
      form.append("file", file);
      form.append("slide_count", slideCountSelect.value);
      form.append("depth", depthSelect.value);
      res = await fetch("/api/lectures/generate-pdf", { method: "POST", body: form });
    } else {
      const title = textTitleInput.value.trim();
      const content = textBodyInput.value.trim();
      if (!title || content.length < 40) throw new Error("Enter a title and at least 40 characters of notes.");
      res = await fetch("/api/lectures/generate-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          content,
          slide_count: parseInt(slideCountSelect.value, 10),
          depth: depthSelect.value,
        }),
      });
    }
    if (!res.ok) throw new Error(await res.text());
    const saved = await res.json();
    createModal.style.display = "none";
    lectureFileInput.value = "";
    selectedFileLabel.textContent = "Choose PDF or TXT file (max 8 MB)";
    await loadLibrary(saved.id);
  } catch (err) {
    genStatus.textContent = `Error: ${err.message}`;
  } finally {
    generateBtn.disabled = false;
  }
});

loadLibrary();
