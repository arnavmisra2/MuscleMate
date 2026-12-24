(function () {
  const body = document.body;
  const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const hero = document.querySelector(".hero");
  const heroLayers = Array.from(document.querySelectorAll(".hero-layer[data-depth]"));
  const journeyRunway = document.querySelector("[data-journey-runway]");
  const journeyPin = document.querySelector(".journey-pin");
  const journeyLegs = Array.from(document.querySelectorAll(".route-leg"));
  const journeySteps = Array.from(document.querySelectorAll("[data-journey-step]"));
  const journeyMarker = document.getElementById("journey-marker");
  const journeyProgress = document.getElementById("journey-progress");
  const reelRunway = document.querySelector("[data-reel-runway]");
  const reelPin = document.querySelector(".reel-pin");
  const reelWindow = document.querySelector(".reel-window");
  const reelTrack = document.querySelector("[data-reel-track]");
  const reelTiles = reelTrack ? Array.from(reelTrack.querySelectorAll(".tile")) : [];
  const reelCurrent = document.getElementById("reel-current");
  const reelProgress = document.querySelector(".reel-progress");
  const reelProgressFill = document.getElementById("reel-progress-fill");
  const countdown = document.querySelector("[data-countdown-target]");

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const pad = (value, width) => String(value).padStart(width, "0");
  let lastSecond = -1;

  function updateMotionMode() {
    body.classList.toggle("landing-enhanced", !motionQuery.matches);
    if (motionQuery.matches) {
      heroLayers.forEach((layer) => { layer.style.transform = ""; });
      if (hero) {
        hero.style.setProperty("--dust-clear", "1");
        hero.style.setProperty("--dust-opacity", "0");
        hero.style.setProperty("--cue-opacity", "0");
      }
      journeyLegs.forEach((path) => { path.style.strokeDashoffset = "0"; });
      if (journeyMarker) journeyMarker.setAttribute("transform", "translate(930 90)");
      journeySteps.forEach((step) => {
        step.classList.remove("is-active");
        step.removeAttribute("aria-current");
      });
      if (journeyProgress) journeyProgress.textContent = "100";
      if (reelTrack) {
        reelTrack.style.transform = "";
        reelTrack.dataset.translateX = "0";
      }
      reelTiles.forEach((tile) => {
        tile.style.opacity = "";
        tile.style.filter = "";
        tile.style.transform = "";
        const slot = tile.querySelector(".slot");
        if (slot) slot.style.removeProperty("--frame-drift");
      });
      if (reelCurrent) reelCurrent.textContent = "01";
      if (reelProgress) reelProgress.setAttribute("aria-valuenow", "0");
      if (reelProgressFill) reelProgressFill.style.transform = "scaleX(0)";
    }
  }

  function sectionProgress(runway, pin) {
    if (!runway || !pin) return 0;
    const rect = runway.getBoundingClientRect();
    const span = Math.max(1, runway.offsetHeight - pin.offsetHeight);
    return clamp(-rect.top / span, 0, 1);
  }

  function updateHero() {
    if (!hero || motionQuery.matches) return;
    const top = window.scrollY;
    const height = Math.max(1, hero.offsetHeight * 0.55);
    const reveal = clamp(top / height, 0, 1);
    const dustClear = clamp(reveal / 0.42, 0, 1);
    const sceneReveal = clamp((reveal - 0.42) / 0.58, 0, 1);
    hero.style.setProperty("--dust-clear", String(dustClear));
    hero.style.setProperty("--dust-opacity", String(0.48 * (1 - dustClear)));
    hero.style.setProperty("--cue-opacity", String(1 - dustClear));
    heroLayers.forEach((layer) => {
      const depth = Number(layer.dataset.depth || 0);
      layer.style.transform = `translate3d(0, ${depth * (1 - sceneReveal)}px, 0)`;
    });
  }

  function updateJourney() {
    if (!journeyRunway || !journeyPin || motionQuery.matches) return;
    const progress = sectionProgress(journeyRunway, journeyPin);
    const legPosition = progress * journeyLegs.length;
    const activeLeg = Math.min(journeyLegs.length - 1, Math.floor(legPosition));

    journeyLegs.forEach((path, index) => {
      const local = clamp(legPosition - index, 0, 1);
      const eased = 1 - Math.pow(1 - local, 3);
      path.style.strokeDashoffset = String(1 - eased);
      if (index === activeLeg && journeyMarker) {
        const point = path.getPointAtLength(path.getTotalLength() * eased);
        journeyMarker.setAttribute("transform", `translate(${point.x} ${point.y})`);
      }
    });

    journeySteps.forEach((step, index) => {
      const active = index === activeLeg;
      step.classList.toggle("is-active", active);
      if (active) step.setAttribute("aria-current", "step");
      else step.removeAttribute("aria-current");
    });
    if (journeyProgress) journeyProgress.textContent = pad(Math.round(progress * 100), 2);
  }

  function updateReel() {
    if (!reelRunway || !reelPin || !reelWindow || !reelTrack || motionQuery.matches || !reelTiles.length) return;
    const progress = sectionProgress(reelRunway, reelPin);
    const first = reelTiles[0];
    const last = reelTiles[reelTiles.length - 1];
    const width = reelWindow.clientWidth;
    const currentX = Number(reelTrack.dataset.translateX || 0);
    const viewportCentre = reelWindow.getBoundingClientRect().left + width / 2;
    const firstRect = first.getBoundingClientRect();
    const lastRect = last.getBoundingClientRect();
    const startX = viewportCentre - (firstRect.left + firstRect.width / 2 - currentX);
    const endX = viewportCentre - (lastRect.left + lastRect.width / 2 - currentX);
    const eased = progress * progress * (3 - 2 * progress);
    const nextX = startX + (endX - startX) * eased;
    reelTrack.style.transform = `translate3d(${nextX}px, 0, 0)`;
    reelTrack.dataset.translateX = String(nextX);

    const centre = viewportCentre;
    let nearestIndex = 0;
    let nearestDistance = Infinity;
    reelTiles.forEach((tile, index) => {
      const rect = tile.getBoundingClientRect();
      const distance = Math.abs(rect.left + rect.width / 2 - centre) / Math.max(width, 1);
      if (distance < nearestDistance) {
        nearestDistance = distance;
        nearestIndex = index;
      }
      const focus = clamp(1 - distance * 1.7, 0, 1);
      tile.style.opacity = String(0.25 + focus * 0.75);
      tile.style.filter = `blur(${(1 - focus) * 3}px)`;
      tile.style.transform = `translateY(${(1 - focus) * 18}px)`;
      const slot = tile.querySelector(".slot");
      if (slot) slot.style.setProperty("--frame-drift", `${(rect.left + rect.width / 2 - centre) / Math.max(width, 1) * 16}px`);
    });

    if (reelCurrent) reelCurrent.textContent = pad(nearestIndex + 1, 2);
    if (reelProgress) reelProgress.setAttribute("aria-valuenow", String(Math.round(progress * 100)));
    if (reelProgressFill) reelProgressFill.style.transform = `scaleX(${progress})`;
  }

  function updateTimers(now) {
    const second = Math.floor(now / 1000);
    if (second === lastSecond) return;
    lastSecond = second;

    if (countdown) {
      const target = new Date(countdown.dataset.countdownTarget).getTime();
      const remaining = Math.max(0, target - Date.now());
      const totalSeconds = Math.floor(remaining / 1000);
      const values = {
        days: Math.floor(totalSeconds / 86400),
        hours: Math.floor((totalSeconds % 86400) / 3600),
        minutes: Math.floor((totalSeconds % 3600) / 60),
        seconds: totalSeconds % 60,
      };
      Object.entries(values).forEach(([unit, value]) => {
        const element = countdown.querySelector(`[data-countdown="${unit}"]`);
        if (element) element.textContent = unit === "days" ? pad(value, 3) : pad(value, 2);
      });
    }
  }

  function frame(now) {
    updateHero();
    updateJourney();
    updateReel();
    updateTimers(now);
    window.requestAnimationFrame(frame);
  }

  updateMotionMode();
  if (motionQuery.addEventListener) motionQuery.addEventListener("change", updateMotionMode);
  else motionQuery.addListener(updateMotionMode);
  updateHero();
  updateJourney();
  updateReel();
  updateTimers(performance.now());
  window.requestAnimationFrame(frame);
})();
