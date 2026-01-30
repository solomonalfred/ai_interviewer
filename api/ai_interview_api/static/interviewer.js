let TOKEN = null;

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
  document.getElementById("dashboard").style.display = "block";
}

async function createCandidate() {
  const username = document.getElementById("cand_u").value;
  const password = document.getElementById("cand_p").value;
  const r = await fetch("/api/interviewer/create_candidate", {
    method: "POST",
    headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
    body: JSON.stringify({username, password})
  });
  document.getElementById("cand_status").innerText = await r.text();
}

async function createInterview() {
  const payload = {
    candidate_user_id: parseInt(document.getElementById("cand_id").value),
    participant_name: document.getElementById("participant_name").value,
    position: document.getElementById("position").value,
    grade: document.getElementById("grade").value,
    experience: document.getElementById("experience").value,
    max_questions: parseInt(document.getElementById("max_questions").value || "10"),
    allow_code_questions: document.getElementById("allow_code").checked,
    provider: document.getElementById("provider").value || null
  };
  const r = await fetch("/api/interviewer/create_interview", {
    method: "POST",
    headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
    body: JSON.stringify(payload)
  });
  document.getElementById("interview_status").innerText = await r.text();
}

async function loadInterviews() {
  const r = await fetch("/api/interviewer/interviews", {
    headers: {"Authorization":"Bearer " + TOKEN}
  });
  const j = await r.json();
  document.getElementById("interviews").innerText = JSON.stringify(j, null, 2);
}
