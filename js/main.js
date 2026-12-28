(function () {
  "use strict";

  /* ---------- Buy buttons ---------- */
  var cfg = window.UPRIGHT_CONFIG || {};
  var url = (cfg.BUY_URL || "").trim();
  var ready = /^https:\/\/\S+$/.test(url);

  document.querySelectorAll(".buy").forEach(function (el) {
    if (ready) {
      el.href = url;
      el.removeAttribute("aria-disabled");
      el.textContent = cfg.PRICE ? "Buy for " + cfg.PRICE : "Buy now";
    } else {
      el.removeAttribute("href");
      el.setAttribute("aria-disabled", "true");
      el.textContent = "Coming soon";
    }
  });

  /* ---------- Audio players ---------- */
  var players = [];
  var audioOn = cfg.SHOW_AUDIO !== false;
  if (!audioOn) document.documentElement.classList.add("no-audio");

  function fmt(s) {
    if (!isFinite(s) || s < 0) s = 0;
    var m = Math.floor(s / 60);
    var r = Math.floor(s % 60);
    return m + ":" + (r < 10 ? "0" : "") + r;
  }

  function setupPlayer(root) {
    var btn = root.querySelector(".player__btn");
    var wave = root.querySelector(".player__wave");
    var time = root.querySelector(".player__time");
    var label = btn.getAttribute("aria-label").replace(/^Play: /, "");
    var src = (root.getAttribute("data-src") || "").trim();
    if (!src || !audioOn) { root.hidden = true; return; }  // no file yet, or audio switched off
    var peaks = (root.getAttribute("data-peaks") || "").split(",").filter(Boolean).map(Number);
    var audio = new Audio();
    audio.preload = "metadata";
    audio.src = src;

    var bars = [];
    function drawBars(list) {
      wave.textContent = "";
      bars = list.map(function (p) {
        var b = document.createElement("span");
        b.style.height = Math.max(6, Math.round(Math.sqrt(p) * 100)) + "%";
        wave.appendChild(b);
        return b;
      });
    }
    if (peaks.length) {
      drawBars(peaks);
    } else {
      // No data-peaks: draw flat bars now, then the real waveform once decoded.
      drawBars(new Array(100).fill(0.15));
      var AC = window.AudioContext || window.webkitAudioContext;
      if (AC && window.fetch) {
        fetch(src).then(function (r) { return r.arrayBuffer(); }).then(function (buf) {
          var ctx = new AC();
          return new Promise(function (ok, bad) { ctx.decodeAudioData(buf, ok, bad); })
            .then(function (decoded) { if (ctx.close) ctx.close(); return decoded; });
        }).then(function (decoded) {
          var data = decoded.getChannelData(0), n = 100, step = Math.floor(data.length / n), out = [], max = 0;
          for (var i = 0; i < n; i++) {
            var m = 0;
            for (var j = i * step; j < (i + 1) * step; j++) { var v = Math.abs(data[j]); if (v > m) m = v; }
            out.push(m); if (m > max) max = m;
          }
          drawBars(out.map(function (v) { return max ? v / max : 0; }));
          paint();
        }).catch(function () {});
      }
    }

    function paint() {
      var d = audio.duration;
      var frac = d ? audio.currentTime / d : 0;
      var n = Math.round(frac * bars.length);
      for (var i = 0; i < bars.length; i++) bars[i].classList.toggle("on", i < n);
      wave.setAttribute("aria-valuenow", Math.round(frac * 100));
      wave.setAttribute("aria-valuetext", fmt(audio.currentTime) + " of " + fmt(d));
      time.textContent = (audio.currentTime > 0 ? fmt(audio.currentTime) + " / " : "") + fmt(d);
    }

    function setPlaying(on) {
      root.classList.toggle("is-playing", on);
      btn.setAttribute("aria-label", (on ? "Pause: " : "Play: ") + label);
    }

    audio.addEventListener("loadedmetadata", paint);
    audio.addEventListener("timeupdate", paint);
    audio.addEventListener("play", function () { setPlaying(true); });
    audio.addEventListener("pause", function () { setPlaying(false); });
    audio.addEventListener("waiting", function () { root.classList.add("is-loading"); });
    audio.addEventListener("playing", function () { root.classList.remove("is-loading"); });
    audio.addEventListener("ended", function () { audio.currentTime = 0; paint(); });
    audio.addEventListener("error", function () {
      root.classList.add("is-error");
      time.textContent = "Couldn't load";
    });

    function stopOthers() {
      players.forEach(function (a) { if (a !== audio) a.pause(); });
    }

    btn.addEventListener("click", function () {
      if (audio.paused) {
        stopOthers();
        var p = audio.play();
        if (p && p.catch) p.catch(function () {});
      } else {
        audio.pause();
      }
    });

    function seekTo(clientX) {
      var r = wave.getBoundingClientRect();
      var frac = Math.min(1, Math.max(0, (clientX - r.left) / r.width));
      if (audio.duration) {
        audio.currentTime = frac * audio.duration;
        paint();
      }
    }

    var dragging = false;
    wave.addEventListener("pointerdown", function (e) {
      dragging = true;
      if (wave.setPointerCapture) wave.setPointerCapture(e.pointerId);
      seekTo(e.clientX);
      if (audio.paused) { stopOthers(); var p = audio.play(); if (p && p.catch) p.catch(function () {}); }
    });
    wave.addEventListener("pointermove", function (e) { if (dragging) seekTo(e.clientX); });
    wave.addEventListener("pointerup", function () { dragging = false; });
    wave.addEventListener("pointercancel", function () { dragging = false; });

    wave.addEventListener("keydown", function (e) {
      if (!audio.duration) return;
      var step = 0;
      if (e.key === "ArrowRight" || e.key === "ArrowUp") step = 2;
      else if (e.key === "ArrowLeft" || e.key === "ArrowDown") step = -2;
      else if (e.key === "Home") { audio.currentTime = 0; paint(); e.preventDefault(); return; }
      else if (e.key === " " || e.key === "Enter") { btn.click(); e.preventDefault(); return; }
      if (step) {
        audio.currentTime = Math.min(audio.duration, Math.max(0, audio.currentTime + step));
        paint();
        e.preventDefault();
      }
    });

    players.push(audio);
  }

  document.querySelectorAll(".player").forEach(setupPlayer);

  /* ---------- Example MIDI cards ----------
     A card gets a play button only once its data-src names an audio render,
     e.g. data-src="assets/audio/midi/bossa-nova-in-c.mp3". Empty = download only. */
  function setupGroove(root) {
    var src = (root.getAttribute("data-src") || "").trim();
    if (!src || !audioOn) return;
    var name = root.querySelector(".groove__title").textContent;
    var audio = new Audio();
    audio.preload = "none";
    audio.src = src;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "groove__play";
    btn.setAttribute("aria-label", "Play: " + name);
    btn.innerHTML = '<span class="icon-play" aria-hidden="true"></span>';
    root.insertBefore(btn, root.firstChild);
    root.classList.add("has-audio");

    function setPlaying(on) {
      root.classList.toggle("is-playing", on);
      btn.setAttribute("aria-label", (on ? "Pause: " : "Play: ") + name);
    }
    audio.addEventListener("play", function () { setPlaying(true); });
    audio.addEventListener("pause", function () { setPlaying(false); });
    audio.addEventListener("ended", function () { audio.currentTime = 0; });
    audio.addEventListener("error", function () { btn.remove(); root.classList.remove("has-audio"); });

    btn.addEventListener("click", function () {
      if (audio.paused) {
        players.forEach(function (a) { if (a !== audio) a.pause(); });
        var p = audio.play();
        if (p && p.catch) p.catch(function () {});
      } else {
        audio.pause();
      }
    });
    players.push(audio);
  }

  document.querySelectorAll(".groove").forEach(setupGroove);
})();

// The demo video is mixed a little louder than the audio demos (about -14 vs -17.5 LUFS).
document.querySelectorAll(".video video").forEach(function (v) { v.volume = 0.67; });
