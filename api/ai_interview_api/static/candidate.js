let TOKEN = null;
let CURRENT = null;

async function login() {
  const username = document.getElementById("u").value;
  const password = document.getElementById("p").value;
  const r = await fetch("/api/login", {
    method: "POST",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify({username, password})
  });
  if (!r.ok) {
    document.getElementById("login_status").innerText = "Ошибка логина";
    return;
  }
  const j = await r.json();
  TOKEN = j.token;
  document.getElementById("login_status").innerText = "OK. role=" + j.role;
  document.getElementById("main").style.display = "block";
}

async function loadMy() {
  const r = await fetch("/api/candidate/my_interviews", {
    headers: {"Authorization":"Bearer " + TOKEN}
  });
  const j = await r.json();
  document.getElementById("my").innerText = JSON.stringify(j, null, 2);
}

async function openInterview() {
  const iid = parseInt(document.getElementById("iid").value);
  const r = await fetch("/api/interview/" + iid, {
    headers: {"Authorization":"Bearer " + TOKEN}
  });
  const j = await r.json();
  CURRENT = iid;
  const state = j.state || {};
  const q = state.agent_visible_message || "(вопрос не найден)";
  document.getElementById("qbox").innerText = "Вопрос: " + q;
  document.getElementById("feed").innerText = "";
}

async function sendAnswer() {
  if (!CURRENT) return;
  const message = document.getElementById("answer").value;
  const r = await fetch("/api/interview/" + CURRENT + "/answer", {
    method:"POST",
    headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
    body: JSON.stringify({message})
  });
  const j = await r.json();
  if (j.ended) {
    document.getElementById("feed").innerText = "ENDED: " + j.end_reason + "\n\n" + (j.feedback || "");
  } else {
    document.getElementById("qbox").innerText = "Вопрос: " + (j.next_question || "");
  }
  document.getElementById("answer").value = "";
}

async function stop() {
  if (!CURRENT) return;
  await fetch("/api/interview/" + CURRENT + "/stop", {
    method:"POST",
    headers: {"Authorization":"Bearer " + TOKEN}
  });
  document.getElementById("feed").innerText = "Остановлено.";
}
