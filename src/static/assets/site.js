/* PawsomePlan site script: no third-party code, no tracking. */
(function () {
  "use strict";

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function store(key, value) {
    try {
      if (value === undefined) return JSON.parse(localStorage.getItem(key) || "null");
      localStorage.setItem(key, JSON.stringify(value));
    } catch (e) { return null; }
  }

  /* ---------- Dog age calculator ----------
     Method 1 (AVMA guideline, size-adjusted): year 1 = 15, year 2 = +9,
     then about 4 / 5 / 6 / 7 human years per dog year for small / medium / large / giant dogs.
     Method 2 (Wang et al., Cell Systems 2020): human age = 16 * ln(dog age) + 31. */
  var PER_YEAR = { small: 4, medium: 5, large: 6, giant: 7 };
  var SENIOR_AT = { small: 7, medium: 7, large: 6, giant: 5 };

  function avmaAge(years, size) {
    if (years <= 0) return 0;
    if (years <= 1) return 15 * years;
    if (years <= 2) return 15 + 9 * (years - 1);
    return 24 + PER_YEAR[size] * (years - 2);
  }
  function epigeneticAge(years) {
    if (years < 0.25) return null;
    return 16 * Math.log(years) + 31;
  }
  function stage(years, size) {
    if (years < 1) return "a puppy";
    if (years < 2) return "a young adult";
    if (years >= SENIOR_AT[size]) return "a senior";
    return "an adult";
  }

  $all("[data-age-calc]").forEach(function (form) {
    var out = $("[data-age-result]", form.parentNode);
    function run() {
      var y = parseFloat(form.years.value) || 0;
      var m = parseFloat(form.months.value) || 0;
      var sizeInput = $("input[name=size]:checked", form);
      var size = sizeInput ? sizeInput.value : "medium";
      var years = y + m / 12;
      if (years <= 0 || years > 30) {
        out.innerHTML = "<p>Enter your dog's age in years and months to see the result.</p>";
        return;
      }
      var a = Math.round(avmaAge(years, size));
      var e = epigeneticAge(years);
      var html = '<span class="big" aria-live="polite">' + a + '</span><span class="unit">human years</span>' +
        "<p>Your " + size + " dog is " + stage(years, size) + ". ";
      if (e !== null) html += "The DNA-based formula from UC San Diego puts it closer to <strong>" + Math.round(e) + "</strong>, because dogs age fastest in their first years.";
      html += "</p>";
      out.innerHTML = html;
    }
    form.addEventListener("input", run);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); run(); });
    run();
  });

  /* ---------- Puppy food calculator ----------
     RER = 70 x (kg ^ 0.75). Growth factor 3.0 under 4 months, 2.0 from 4 months
     (AAHA 2021 Nutrition and Weight Management Guidelines, Box 1). */
  $all("[data-food-calc]").forEach(function (form) {
    var out = $("[data-food-result]", form.parentNode);
    function run() {
      var w = parseFloat(form.weight.value);
      var isKg = form.unit && form.unit.value === "kg";
      var months = parseFloat(form.age.value);
      var kcalCup = parseFloat(form.kcal.value);
      if (!(w > 0) || !(months > 0)) {
        out.innerHTML = "<p>Enter your puppy's current weight and age.</p>";
        return;
      }
      var kg = isKg ? w : w * 0.453592;
      var rer = 70 * Math.pow(kg, 0.75);
      var factor = months < 4 ? 3 : 2;
      var kcal = Math.round(rer * factor / 5) * 5;
      var html = '<span class="big" aria-live="polite">' + kcal + '</span><span class="unit">kcal per day</span>';
      if (kcalCup > 0) {
        var cups = kcal / kcalCup;
        html += "<p>That is about <strong>" + (Math.round(cups * 4) / 4) + " cups</strong> a day of a food with " + kcalCup + " kcal per cup, split into the meals your vet recommends.</p>";
      } else {
        html += "<p>Add the kcal per cup from your food bag to convert this into cups.</p>";
      }
      html += "<p>Starting point only. Weigh your puppy every week and adjust with your vet if your puppy gets too thin or too round.</p>";
      out.innerHTML = html;
    }
    form.addEventListener("input", run);
    form.addEventListener("change", run);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); run(); });
    run();
  });

  /* ---------- Socialization checklist (saved in this browser only) ---------- */
  $all("[data-checklist]").forEach(function (list) {
    var key = "pp-checklist-" + list.getAttribute("data-checklist");
    var saved = store(key) || {};
    var boxes = $all("input[type=checkbox]", list);
    var label = $("[data-progress-label]");
    var bar = $("[data-progress-bar]");
    function update() {
      var done = boxes.filter(function (b) { return b.checked; }).length;
      if (label) label.textContent = done + " of " + boxes.length + " experiences done";
      if (bar) bar.style.width = (100 * done / boxes.length) + "%";
    }
    boxes.forEach(function (b) {
      b.checked = !!saved[b.id];
      b.addEventListener("change", function () { saved[b.id] = b.checked; store(key, saved); update(); });
    });
    var reset = $("[data-reset]");
    if (reset) reset.addEventListener("click", function () { boxes.forEach(function (b) { b.checked = false; }); saved = {}; store(key, saved); update(); });
    var print = $("[data-print]");
    if (print) print.addEventListener("click", function () { window.print(); });
    update();
  });

  /* ---------- Click-to-load YouTube (no cookies until the visitor presses play) ---------- */
  $all("[data-yt]").forEach(function (box) {
    var btn = $("button", box);
    btn.addEventListener("click", function () {
      var id = box.getAttribute("data-yt");
      var f = document.createElement("iframe");
      f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + "?autoplay=1&rel=0";
      f.title = box.getAttribute("data-title") || "Video";
      f.allow = "accelerometer; autoplay; encrypted-media; picture-in-picture";
      f.allowFullscreen = true;
      f.referrerPolicy = "strict-origin-when-cross-origin";
      box.innerHTML = "";
      box.appendChild(f);
    });
  });
})();
