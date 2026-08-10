const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");
const classNameInput = document.getElementById("class-name");
const statusBadge = document.getElementById("session-status");

const statFaces = document.getElementById("stat-faces");
const statEngaged = document.getElementById("stat-engaged");
const statPct = document.getElementById("stat-pct");

async function pollStatus() {
    try {
        const res = await fetch("/api/status");
        const data = await res.json();

        statFaces.textContent = data.num_faces;
        statEngaged.textContent = data.num_engaged;
        statPct.textContent = data.engagement_pct + "%";

        if (data.is_running) {
            statusBadge.textContent = `Recording: ${data.class_name}`;
            statusBadge.className = "status-badge running";
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } else {
            statusBadge.textContent = "No active session";
            statusBadge.className = "status-badge idle";
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    } catch (err) {
        console.error("Status poll failed:", err);
    }
}

startBtn.addEventListener("click", async () => {
    const className = classNameInput.value.trim() || "Untitled Class";
    await fetch("/api/session/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ class_name: className }),
    });
    pollStatus();
});

stopBtn.addEventListener("click", async () => {
    const res = await fetch("/api/session/stop", { method: "POST" });
    const data = await res.json();
    if (data.avg_engagement !== undefined) {
        alert(`Session ended. Average engagement: ${data.avg_engagement.toFixed(1)}%`);
    }
    pollStatus();
});

setInterval(pollStatus, 1000);
pollStatus();
