(() => {
  const time = document.getElementById("topbar-time");
  const date = document.getElementById("topbar-date");
  if (!time || !date) return;
  const tf = new Intl.DateTimeFormat("id-ID", { hour: "2-digit", minute: "2-digit", hour12: false });
  const df = new Intl.DateTimeFormat("id-ID", { weekday: "long", day: "numeric", month: "short" });
  const tick = () => {
    const now = new Date();
    time.textContent = tf.format(now).replace(".", ":");
    date.textContent = df.format(now);
  };
  tick();
  setInterval(tick, 15000);
})();
