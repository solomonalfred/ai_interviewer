let TOKEN = null;

function setLoading(on, text="Загрузка...") {
  const el = document.getElementById("loading");
  const t = document.getElementById("loading_text");
  if (!el) return;
  if (t) t.innerText = text;
  el.className = on ? "loading" : "loading hidden";
}

async function login() {
  setLoading(true, "Вход...");
  try {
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
  } finally {
    setLoading(false);
  }
}

async function createCandidate() {
  setLoading(true, "Создание пользователя...");
  try {
    const username = document.getElementById("cand_u").value;
    const password = document.getElementById("cand_p").value;
    const r = await fetch("/api/admin/users", {
      method: "POST",
      headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
      body: JSON.stringify({username, password, role: "candidate"})
    });
    document.getElementById("cand_status").innerText = await r.text();
  } finally {
    setLoading(false);
  }
}

async function showDefaultModels() {
  setLoading(true, "Загрузка моделей...");
  try {
    const r = await fetch("/api/admin/models", {
      headers: {"Authorization":"Bearer " + TOKEN}
    });
    const j = await r.json();
    document.getElementById("models_default").innerText = JSON.stringify(j, null, 2);
  } finally {
    setLoading(false);
  }
}

async function createInterview() {
  setLoading(true, "Создание интервью...");
  try {
    const models = {
      interviewer: document.getElementById("model_interviewer").value,
      observer: document.getElementById("model_observer").value,
      evaluator: document.getElementById("model_evaluator").value,
    };

    const payload = {
      candidate_user_id: parseInt(document.getElementById("cand_id").value),
      participant_name: document.getElementById("participant_name").value,
      position: document.getElementById("position").value,
      grade: document.getElementById("grade").value,
      experience: document.getElementById("experience").value,
      max_questions: parseInt(document.getElementById("max_questions").value || "10"),
      allow_code_questions: document.getElementById("allow_code").checked,
      provider: document.getElementById("provider").value || null,
      models: models
    };

    const r = await fetch("/api/admin/interviews", {
      method: "POST",
      headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
      body: JSON.stringify(payload)
    });
    document.getElementById("interview_status").innerText = await r.text();
  } finally {
    setLoading(false);
  }
}

async function loadInterviews() {
  setLoading(true, "Загрузка интервью...");
  try {
    const r = await fetch("/api/admin/interviews", {
      headers: {"Authorization":"Bearer " + TOKEN}
    });
    const j = await r.json();
    document.getElementById("interviews").innerText = JSON.stringify(j, null, 2);
  } finally {
    setLoading(false);
  }
}
