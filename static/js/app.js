const root = document.documentElement;
const savedTheme = localStorage.getItem("sc-theme");
if (savedTheme) root.dataset.theme = savedTheme;
document.getElementById("theme-toggle")?.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("sc-theme", root.dataset.theme);
});
function updateClock() {
  const el = document.getElementById("live-clock");
  if (el) el.textContent = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short"
  }).format(new Date()) + " IST";
}
updateClock(); setInterval(updateClock, 30000);
document.querySelectorAll(".flash").forEach(el => {
  setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateY(-8px)"; }, 4200);
});

const intro = document.getElementById("intro-screen");

if (intro) {
  if (sessionStorage.getItem("scIntroSeen")) {
    intro.remove();
  } else {
    sessionStorage.setItem("scIntroSeen", "yes");

    setTimeout(() => {
      intro.remove();
    }, 4000);
  }
}

