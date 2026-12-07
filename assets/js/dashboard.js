/* Dashboard charts (Lab 20). Data comes from window.DASHBOARD set in dashboard.html. */
(function () {
  if (typeof Chart === "undefined" || !window.DASHBOARD) return;
  const d = window.DASHBOARD;
  const C = { present: "#2e8b2e", late: "#e0a800", absent: "#cc2222", excused: "#3355bb", brand: "#000000" };
  Chart.defaults.font.family = "Verdana, Geneva, sans-serif";
  Chart.defaults.font.size = 12;
  Chart.defaults.color = "#000000";
  Chart.defaults.borderColor = "#cccccc";
  Chart.defaults.maintainAspectRatio = false;

  function emptyNote(id, text) {
    const canvas = document.getElementById(id);
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = text;
    canvas.parentNode.replaceChild(p, canvas);
  }

  if (d.pie.some(v => v > 0)) {
    new Chart(document.getElementById("pieChart"), {
      type: "doughnut",
      data: { labels: ["Present", "Late", "Absent (unexcused)", "Excused"],
              datasets: [{ data: d.pie, backgroundColor: [C.present, C.late, C.absent, C.excused], borderColor: "#ffffff", borderWidth: 2 }] },
      options: { plugins: { legend: { position: "bottom" } } }
    });
  } else emptyNote("pieChart", "No attendance data yet.");

  if (d.trendLabels.length) {
    new Chart(document.getElementById("trendChart"), {
      data: { labels: d.trendLabels, datasets: [
        { type: "line", label: "Attendance rate (%)", data: d.trendRates, borderColor: C.brand, backgroundColor: C.brand, yAxisID: "y", tension: .25 },
        { type: "bar", label: "Absences", data: d.trendAbsences, backgroundColor: "rgba(184,53,42,.35)", yAxisID: "y1" }
      ] },
      options: { scales: { y: { min: 0, max: 100, title: { display: true, text: "%" } },
                           y1: { position: "right", beginAtZero: true, grid: { drawOnChartArea: false } } } }
    });
  } else emptyNote("trendChart", "No attendance data yet.");

  if (d.classLabels.length) {
    new Chart(document.getElementById("classChart"), {
      type: "bar",
      data: { labels: d.classLabels, datasets: [{ label: "Absences", data: d.classAbsences, backgroundColor: C.absent }] },
      options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });
  } else emptyNote("classChart", "No attendance data yet.");

  if (d.gradeLabels.length) {
    new Chart(document.getElementById("gradeChart"), {
      type: "bar",
      data: { labels: d.gradeLabels, datasets: [{ label: "Attendance rate (%)", data: d.gradeRates, backgroundColor: C.present }] },
      options: { plugins: { legend: { display: false } }, scales: { y: { min: 0, max: 100 } } }
    });
  } else emptyNote("gradeChart", "No attendance data yet.");
})();
