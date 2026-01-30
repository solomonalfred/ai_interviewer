let TOKEN = null;
let CURRENT = null;

function setLoading(on, text="Загрузка...") {
  const el = document.getElementById("loading");
  const t = document.getElementById("loading_text");
  if (!el) return;
  if (t) t.innerText = text;
  el.className = on ? "loading" : "loading hidden";
}

function renderMyList(items) {
  const box = document.getElementById("my_list");
  if (!box) return;
  box.innerHTML = "";
  if (!items || items.length === 0) {
    box.innerText = "Интервью не найдены.";
    return;
  }
  const ul = document.createElement("ul");
  for (const it of items) {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.innerText = "Открыть";
    btn.onclick = () => {
      document.getElementById("iid").value = it.id;
      openInterview();
    };
    li.innerText = `ID=${it.id} | status=${it.status} | ${it.profile?.position || ""} | ${it.profile?.grade_target || ""}`;
    li.appendChild(document.createTextNode(" "));
    li.appendChild(btn);
    ul.appendChild(li);
  }
  box.appendChild(ul);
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
    document.getElementById("main").style.display = "block";
  } finally {
    setLoading(false);
  }
}

async function loadMy() {
  setLoading(true, "Загрузка интервью...");
  try {
    const r = await fetch("/api/candidate/interviews", {
      headers: {"Authorization":"Bearer " + TOKEN}
    });
    const j = await r.json();
    document.getElementById("my").innerText = JSON.stringify(j, null, 2);
    renderMyList(j.items || []);
  } finally {
    setLoading(false);
  }
}

async function openInterview() {
  const iid = parseInt(document.getElementById("iid").value);
  if (!iid) return;

  setLoading(true, "Открытие интервью...");
  try {
    const r = await fetch("/api/candidate/interviews/" + iid, {
      headers: {"Authorization":"Bearer " + TOKEN}
    });
    if (!r.ok) {
      document.getElementById("qbox").innerText = "Ошибка открытия интервью.";
      return;
    }
    const j = await r.json();
    CURRENT = iid;

    const st = j.state || {};
    if (j.status !== "active") {
      const report = st.final_feedback_text || "";
      const improv = st.what_to_improve || [];
      const res = st.recommended_resources || [];
      document.getElementById("qbox").innerText = "Интервью уже завершено.";
      document.getElementById("feed").innerText =
        "ENDED: " + (st.end_reason || "already_finished") + "\n\n" +
        report + "\n\n" +
        "Что подтянуть:\n- " + (improv.length ? improv.join("\n- ") : "(нет данных)") + "\n\n" +
        "Рекомендуемые темы/материалы:\n- " + (res.length ? res.join("\n- ") : "(нет данных)");
      return;
    }

    const q = st.agent_visible_message || "(вопрос не найден)";
    document.getElementById("qbox").innerText = "Вопрос: " + q;
    document.getElementById("feed").innerText = "";
  } finally {
    setLoading(false);
  }
}

async function sendAnswer() {
  if (!CURRENT) return;
  const message = document.getElementById("answer").value;

  setLoading(true, "Оценка ответа и подбор следующего вопроса...");
  try {
    const r = await fetch("/api/candidate/interviews/" + CURRENT + "/answer", {
      method:"POST",
      headers: {"Content-Type":"application/json", "Authorization":"Bearer " + TOKEN},
      body: JSON.stringify({message})
    });
    const j = await r.json();

    if (j.ended) {
      const improv = j.what_to_improve || [];
      const res = j.recommended_resources || [];
      document.getElementById("feed").innerText =
        "ENDED: " + (j.end_reason || "ended") + "\n\n" +
        (j.final_report || "") + "\n\n" +
        "Что подтянуть:\n- " + (improv.length ? improv.join("\n- ") : "(нет данных)") + "\n\n" +
        "Рекомендуемые темы/материалы:\n- " + (res.length ? res.join("\n- ") : "(нет данных)");
      document.getElementById("qbox").innerText = "Интервью завершено.";
    } else {
      document.getElementById("qbox").innerText = "Вопрос: " + (j.next_question || "");
    }
    document.getElementById("answer").value = "";
  } finally {
    setLoading(false);
  }
}

async function stop() {
  if (!CURRENT) return;
  setLoading(true, "Остановка...");
  try {
    await fetch("/api/candidate/interviews/" + CURRENT + "/stop", {
      method:"POST",
      headers: {"Authorization":"Bearer " + TOKEN}
    });
    document.getElementById("feed").innerText = "Остановлено.";
  } finally {
    setLoading(false);
  }
}
