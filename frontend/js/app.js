(() => {
  "use strict";

  const API_BASE = (document.querySelector('meta[name="studytask-api-base"]')?.content || "")
    .trim()
    .replace(/\/+$/, "");
  const API = `${API_BASE}/api`;
  const TOKEN_KEY = "studytask-token";
  const ROUTES = {
    dashboard: { title: "Dashboard", page: "Dashboard" },
    tugas: { title: "Tugas", page: "Tugas" },
    rekap: { title: "Rekap", page: "Rekap" },
    mahasiswa: { title: "Mahasiswa", page: "Mahasiswa" },
    "mata-kuliah": { title: "Mata kuliah", page: "Mata kuliah" },
    login: { title: "Masuk", page: "Masuk", auth: true },
    register: { title: "Daftar", page: "Daftar", auth: true },
  };
  const GROUP_ORDER = ["Lewat tenggat", "Hari ini", "Minggu ini", "Nanti", "Selesai"];
  const DATE_FORMAT = new Intl.DateTimeFormat("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

  const state = {
    account: null,
    token: "",
    mahasiswa: [],
    mataKuliah: [],
    tugas: [],
    rekap: null,
    filters: { q: "", idMataKuliah: "", status: "" },
    studentQuery: "",
    courseQuery: "",
    demo: false,
    ready: false,
  };

  const el = {};
  let taskRequest = 0;
  let allRequest = 0;
  let filterTimer = 0;
  let confirmResolver = null;

  function make(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function value(form, name) {
    const field = form.elements.namedItem(name);
    return field ? String(field.value).trim() : "";
  }

  function parseIso(iso) {
    const [year, month, day] = iso.split("-").map(Number);
    return new Date(year, month - 1, day);
  }

  function startOfToday() {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), now.getDate());
  }

  function todayIso() {
    const now = new Date();
    const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 10);
  }

  function addDaysIso(days) {
    const date = startOfToday();
    date.setDate(date.getDate() + days);
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 10);
  }

  function daysUntil(iso) {
    return Math.round((parseIso(iso) - startOfToday()) / 86400000);
  }

  function formatDate(iso) {
    return DATE_FORMAT.format(parseIso(iso));
  }

  function deadlineText(iso) {
    const diff = daysUntil(iso);
    if (diff < 0) return `${formatDate(iso)} · ${Math.abs(diff)} hari lewat`;
    if (diff === 0) return `${formatDate(iso)} · hari ini`;
    if (diff === 1) return `${formatDate(iso)} · besok`;
    if (diff <= 7) return `${formatDate(iso)} · ${diff} hari lagi`;
    return formatDate(iso);
  }

  function taskGroup(task) {
    if (task.status === "selesai") return "Selesai";
    const diff = daysUntil(task.deadline);
    if (diff < 0) return "Lewat tenggat";
    if (diff === 0) return "Hari ini";
    if (diff <= 7) return "Minggu ini";
    return "Nanti";
  }

  function progressText(item) {
    return item.total ? `${item.selesai}/${item.total}` : "Belum ada tugas";
  }

  function readToken() {
    try {
      return localStorage.getItem(TOKEN_KEY) || "";
    } catch (error) {
      return "";
    }
  }

  function writeToken(token) {
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token);
      else localStorage.removeItem(TOKEN_KEY);
    } catch (error) {
      /* localStorage can be unavailable in private mode. */
    }
  }

  async function api(path, options = {}) {
    const method = options.method || "GET";
    if (state.demo && method !== "GET") {
      const failure = new Error("Mode demo statis: perubahan data dinonaktifkan.");
      failure.status = 0;
      throw failure;
    }
    const init = { method, headers: {} };
    if (state.token) init.headers.Authorization = `Bearer ${state.token}`;
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    const response = await fetch(API + path, init);
    const raw = await response.text();
    let data = null;
    if (raw) {
      try {
        data = JSON.parse(raw);
      } catch (error) {
        data = null;
      }
    }
    if (response.ok && raw && data === null) {
      const failure = new Error("Respons server bukan JSON.");
      failure.status = response.status;
      throw failure;
    }
    if (!response.ok) {
      const failure = new Error(data?.error || `Permintaan gagal (${response.status}).`);
      failure.status = response.status;
      failure.fields = data?.fields || null;
      throw failure;
    }
    return data;
  }

  function showToast(message, type = "success") {
    const toast = make("div", `toast toast-${type}`, message);
    toast.setAttribute("role", type === "error" ? "alert" : "status");
    el.toastRegion.append(toast);
    window.setTimeout(() => toast.remove(), 5000);
  }

  function cacheElements() {
    el.appShell = document.getElementById("app-shell");
    el.authScreen = document.getElementById("auth-screen");
    el.formLogin = document.getElementById("form-login");
    el.formRegister = document.getElementById("form-register");
    el.loginError = document.getElementById("login-error");
    el.registerError = document.getElementById("register-error");
    el.logoutButton = document.getElementById("logout-button");
    el.accountName = document.getElementById("account-name");
    el.accountRole = document.getElementById("account-role");
    el.sidebarAccount = document.getElementById("sidebar-account");
    el.dashboardState = document.getElementById("dashboard-state");
    el.dashboardContent = document.getElementById("dashboard-content");
    el.dashboardSummary = document.getElementById("dashboard-summary");
    el.dashboardDeadlines = document.getElementById("dashboard-deadlines");
    el.dashboardProgress = document.getElementById("dashboard-progress");
    el.dashboardGreeting = document.getElementById("dashboard-greeting");
    el.demoBanner = document.getElementById("demo-banner");
    el.workspace = document.getElementById("workspace");
    el.sidebar = document.getElementById("sidebar");
    el.scrim = document.getElementById("sidebar-scrim");
    el.menuButton = document.getElementById("menu-button");
    el.themeToggle = document.getElementById("theme-toggle");
    el.themeLabel = document.getElementById("theme-label");
    el.themeIcon = document.getElementById("theme-icon");
    el.topbarPage = document.getElementById("topbar-page");
    el.main = document.getElementById("main");
    el.views = {
      dashboard: document.getElementById("view-dashboard"),
      tugas: document.getElementById("view-tugas"),
      rekap: document.getElementById("view-rekap"),
      mahasiswa: document.getElementById("view-mahasiswa"),
      "mata-kuliah": document.getElementById("view-mata-kuliah"),
    };
    el.taskList = document.getElementById("task-list");
    el.focusCard = document.getElementById("focus-card");
    el.focusTitle = document.getElementById("focus-title");
    el.focusMeta = document.getElementById("focus-meta");
    el.focusDeadline = document.getElementById("focus-deadline");
    el.focusComplete = document.getElementById("focus-complete");
    el.filterForm = document.getElementById("filter-form");
    el.filterQ = document.getElementById("filter-q");
    el.filterCourse = document.getElementById("filter-course");
    el.filterStatus = document.getElementById("filter-status");
    el.clearFilters = document.getElementById("clear-filters");
    el.studentSearch = document.getElementById("student-search");
    el.studentRows = document.getElementById("student-rows");
    el.studentState = document.getElementById("student-state");
    el.studentTableWrap = document.getElementById("student-table-wrap");
    el.courseSearch = document.getElementById("course-search");
    el.courseRows = document.getElementById("course-rows");
    el.courseState = document.getElementById("course-state");
    el.courseTableWrap = document.getElementById("course-table-wrap");
    el.rekapContent = document.getElementById("rekap-content");
    el.rekapState = document.getElementById("rekap-state");
    el.rekapSummary = document.getElementById("rekap-summary");
    el.rekapHead = document.getElementById("rekap-head");
    el.rekapRows = document.getElementById("rekap-rows");
    el.rekapCourses = document.getElementById("rekap-courses");
    el.courseProgress = document.getElementById("course-progress");
    el.dialogTugas = document.getElementById("dialog-tugas");
    el.formTugas = document.getElementById("form-tugas");
    el.tugasError = document.getElementById("tugas-error");
    el.dialogMahasiswa = document.getElementById("dialog-mahasiswa");
    el.formMahasiswa = document.getElementById("form-mahasiswa");
    el.mahasiswaError = document.getElementById("mahasiswa-error");
    el.dialogMataKuliah = document.getElementById("dialog-mata-kuliah");
    el.formMataKuliah = document.getElementById("form-mata-kuliah");
    el.mataKuliahError = document.getElementById("mata-kuliah-error");
    el.confirmDialog = document.getElementById("dialog-confirm");
    el.confirmTitle = document.getElementById("confirm-title");
    el.confirmMessage = document.getElementById("confirm-message");
    el.confirmOk = document.getElementById("confirm-ok");
    el.toastRegion = document.getElementById("toast-region");
    el.tplTask = document.getElementById("tpl-task-row");
    el.tplStudent = document.getElementById("tpl-student-row");
    el.tplCourse = document.getElementById("tpl-course-row");
  }

  function applyTheme(theme, persist = true) {
    const next = theme === "dark" ? "dark" : "light";
    const isDark = next === "dark";
    document.documentElement.dataset.theme = next;
    el.themeLabel.textContent = isDark ? "Mode terang" : "Mode gelap";
    el.themeToggle.setAttribute("aria-label", isDark ? "Mode terang" : "Mode gelap");
    el.themeIcon.setAttribute("href", isDark ? "#icon-sun" : "#icon-moon");
    if (persist) {
      try {
        localStorage.setItem("studytask-theme", next);
      } catch (error) {
        /* localStorage can be unavailable in private mode. */
      }
    }
  }

  function renderRoute({ focus = true } = {}) {
    const raw = window.location.hash.replace(/^#\/?/, "");
    if (ROUTES[raw]?.auth) {
      showAuthScreen();
      return;
    }
    if (!state.account) {
      showAuthScreen();
      return;
    }
    const name = Object.prototype.hasOwnProperty.call(ROUTES, raw) ? raw : "dashboard";
    for (const [key, section] of Object.entries(el.views)) {
      section.hidden = key !== name;
    }
    document.querySelectorAll("[data-route]").forEach((link) => {
      if (link.dataset.route === name) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    el.topbarPage.textContent = ROUTES[name].page;
    document.title = `${ROUTES[name].title} · StudyTask`;
    closeSidebar();
    if (focus) {
      el.views[name].querySelector("h2")?.focus();
    }
  }

  function authRoute() {
    const raw = window.location.hash.replace(/^#\/?/, "");
    return raw === "register" ? "register" : "login";
  }

  function renderAuthRoute() {
    const name = authRoute();
    el.formLogin.hidden = name !== "login";
    el.formRegister.hidden = name !== "register";
    document.title = `${ROUTES[name].title} · StudyTask`;
    const first = el.authScreen.querySelector(
      name === "login" ? "#login-email" : "#register-name"
    );
    first?.focus();
  }

  function setAccountUI(account) {
    state.account = account;
    el.sidebarAccount.hidden = !account;
    el.accountName.textContent = account ? account.nama : "";
    el.accountRole.textContent = account ? `${account.peran} · ${account.email}` : "";
    el.dashboardGreeting.textContent = account
      ? `Selamat datang, ${account.nama.split(" ")[0]}`
      : "Ringkasan kelas";
  }

  function showAuthScreen() {
    el.authScreen.hidden = false;
    el.appShell.hidden = true;
    renderAuthRoute();
  }

  function showApp() {
    el.authScreen.hidden = true;
    el.appShell.hidden = false;
    const raw = window.location.hash.replace(/^#\/?/, "");
    if (!raw || ROUTES[raw]?.auth) {
      window.location.hash = "#/dashboard";
    }
    renderRoute({ focus: false });
  }

  function resetData() {
    state.mahasiswa = [];
    state.mataKuliah = [];
    state.tugas = [];
    state.rekap = null;
    state.ready = false;
    state.filters = { q: "", idMataKuliah: "", status: "" };
    state.studentQuery = "";
    state.courseQuery = "";
  }

  async function signOut({ notify = true } = {}) {
    const token = state.token;
    state.token = "";
    writeToken("");
    resetData();
    setAccountUI(null);
    if (token) {
      try {
        await api("/auth/logout", { method: "POST" });
      } catch (error) {
        /* Server may already be gone; the local session is cleared either way. */
      }
    }
    showAuthScreen();
    if (notify) showToast("Sesi berakhir. Silakan masuk kembali.", "error");
  }

  async function submitLogin(event) {
    event.preventDefault();
    const form = el.formLogin;
    clearFormError(form, el.loginError);
    if (
      !validateForm(form, el.loginError, [
        { name: "email", label: "Email", required: true, type: "email" },
        { name: "password", label: "Kata sandi", required: true },
      ])
    ) {
      return;
    }
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      const result = await api("/auth/login", {
        method: "POST",
        body: { email: value(form, "email"), password: value(form, "password") },
      });
      form.reset();
      state.token = result.token;
      writeToken(result.token);
      setAccountUI(result.account);
      showApp();
      await loadAll();
    } catch (error) {
      if (error.status === 401) showFormError(form, el.loginError, error);
      else showFormError(form, el.loginError, error);
    } finally {
      submit.disabled = false;
    }
  }

  async function submitRegister(event) {
    event.preventDefault();
    const form = el.formRegister;
    clearFormError(form, el.registerError);
    if (
      !validateForm(form, el.registerError, [
        { name: "nama", label: "Nama lengkap", required: true },
        { name: "email", label: "Email", required: true, type: "email" },
        { name: "password", label: "Kata sandi", required: true },
        { name: "konfirmasi", label: "Ulangi kata sandi", required: true },
      ])
    ) {
      return;
    }
    if (value(form, "password") !== value(form, "konfirmasi")) {
      const box = el.registerError;
      box.textContent = "Kata sandi dan ulangannya tidak sama.";
      box.hidden = false;
      form.elements.namedItem("konfirmasi").setAttribute("aria-invalid", "true");
      form.elements.namedItem("konfirmasi").focus();
      return;
    }
    if (value(form, "password").length < 8) {
      const box = el.registerError;
      box.textContent = "Kata sandi minimal 8 karakter.";
      box.hidden = false;
      form.elements.namedItem("password").setAttribute("aria-invalid", "true");
      form.elements.namedItem("password").focus();
      return;
    }
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      const result = await api("/auth/register", {
        method: "POST",
        body: {
          nama: value(form, "nama"),
          email: value(form, "email"),
          password: value(form, "password"),
        },
      });
      form.reset();
      state.token = result.token;
      writeToken(result.token);
      setAccountUI(result.account);
      showApp();
      await loadAll();
      showToast("Akun dibuat. Selamat bekerja.");
    } catch (error) {
      showFormError(form, el.registerError, error);
    } finally {
      submit.disabled = false;
    }
  }

  function openSidebar() {
    el.sidebar.classList.add("is-open");
    el.scrim.hidden = false;
    el.menuButton.setAttribute("aria-expanded", "true");
    el.workspace.inert = true;
    el.sidebar.querySelector("a")?.focus();
  }

  function closeSidebar({ restoreFocus = false } = {}) {
    el.sidebar.classList.remove("is-open");
    el.scrim.hidden = true;
    el.menuButton.setAttribute("aria-expanded", "false");
    el.workspace.inert = false;
    if (restoreFocus && window.matchMedia("(max-width: 860px)").matches) {
      el.menuButton.focus();
    }
  }

  function stateBlock(kind, title, message, actionLabel, action) {
    const box = make("div", `state state-${kind}`);
    if (kind === "loading") {
      box.setAttribute("role", "status");
      box.append(make("div", "state-mark"));
    }
    box.append(make("h3", "", title));
    box.append(make("p", "", message));
    if (actionLabel && action) {
      const actions = make("div", "actions");
      const button = make("button", "secondary-button", actionLabel);
      button.type = "button";
      button.addEventListener("click", () => action());
      actions.append(button);
      box.append(actions);
    }
    return box;
  }

  function setStudentState(kind, title, message, actionLabel, action) {
    el.studentTableWrap.hidden = true;
    el.studentState.replaceChildren(stateBlock(kind, title, message, actionLabel, action));
  }

  function setCourseState(kind, title, message, actionLabel, action) {
    el.courseTableWrap.hidden = true;
    el.courseState.replaceChildren(stateBlock(kind, title, message, actionLabel, action));
  }

  function setRekapState(kind, title, message, actionLabel, action) {
    el.rekapContent.hidden = true;
    el.rekapState.replaceChildren(stateBlock(kind, title, message, actionLabel, action));
  }

  function showStudentTable() {
    el.studentState.replaceChildren();
    el.studentTableWrap.hidden = false;
  }

  function showCourseTable() {
    el.courseState.replaceChildren();
    el.courseTableWrap.hidden = false;
  }

  function renderTaskState(kind, message, actionLabel, action) {
    el.taskList.replaceChildren();
    el.taskList.setAttribute("aria-busy", kind === "loading" ? "true" : "false");
    if (kind === "loading") {
      el.taskList.append(
        stateBlock("loading", "Memuat tugas", "Menyiapkan daftar tugas terbaru.")
      );
      return;
    }
    if (kind === "error") {
      el.taskList.append(
        stateBlock(
          "error",
          "Tugas gagal dimuat",
          message || "Server StudyTask tidak merespons.",
          actionLabel || "Coba lagi",
          action
        )
      );
      return;
    }
    const filtered = Boolean(state.filters.q || state.filters.idMataKuliah || state.filters.status);
    if (filtered) {
      el.taskList.append(
        stateBlock(
          "empty",
          "Tidak ada tugas yang cocok",
          "Ubah kata kunci atau bersihkan filter untuk melihat semua tugas.",
          "Bersihkan filter",
          clearFilters
        )
      );
    } else {
      el.taskList.append(
        stateBlock(
          "empty",
          "Belum ada tugas",
          "Tambahkan tugas pertama untuk kelas ini.",
          "Tugas baru",
          () => openTugasDialog()
        )
      );
    }
  }

  function renderFocus() {
    if (!state.tugas.length) {
      el.focusCard.hidden = true;
      return;
    }
    el.focusCard.hidden = false;
    el.focusCard.classList.remove("is-done");
    const active = state.tugas
      .filter((task) => task.status !== "selesai")
      .sort((a, b) => a.deadline.localeCompare(b.deadline) || a.id - b.id);

    if (!active.length) {
      el.focusTitle.textContent = "Semua tugas sudah selesai.";
      el.focusMeta.textContent = "Tidak ada tugas yang menunggu.";
      el.focusDeadline.textContent = "";
      el.focusDeadline.classList.remove("is-overdue");
      el.focusComplete.hidden = true;
      el.focusCard.classList.add("is-done");
      return;
    }

    const task = active[0];
    el.focusComplete.hidden = false;
    el.focusComplete.dataset.id = String(task.id);
    el.focusTitle.textContent = task.judul;
    el.focusMeta.textContent = `${task.mahasiswa_nama} · ${task.mata_kuliah_kode} ${task.mata_kuliah_nama}`;
    el.focusDeadline.textContent = deadlineText(task.deadline);
    el.focusDeadline.classList.toggle("is-overdue", daysUntil(task.deadline) < 0);
  }

  function renderCourseProgress(container, rekap) {
    container.replaceChildren();
    if (!rekap || !rekap.mata_kuliah.length) {
      container.append(make("p", "progress-empty", "Belum ada mata kuliah."));
      return;
    }
    for (const course of rekap.mata_kuliah) {
      const row = make("div", "progress-row");
      const head = make("div", "progress-head");
      head.append(make("span", "progress-name", `${course.kode} ${course.nama}`));
      head.append(make("span", "progress-count", progressText(course)));
      const track = make("div", "progress-track");
      const fill = make("span", "progress-fill");
      fill.style.width = `${course.total ? Math.round((course.selesai / course.total) * 100) : 0}%`;
      track.append(fill);
      row.append(head, track);
      container.append(row);
    }
  }

  function taskRow(task) {
    const row = el.tplTask.content.firstElementChild.cloneNode(true);
    row.dataset.id = String(task.id);
    const statusField = row.querySelector(".status-field");
    statusField.dataset.status = task.status;
    row.querySelector(".status-label").textContent = `Status untuk ${task.judul}`;
    const select = row.querySelector(".status-select");
    select.value = task.status;
    select.dataset.id = String(task.id);
    select.dataset.previous = task.status;
    row.querySelector(".task-title").textContent = task.judul;
    row.querySelector(".task-meta").textContent =
      `${task.mahasiswa_nama} · ${task.mata_kuliah_kode} ${task.mata_kuliah_nama}`;
    const deadline = row.querySelector(".task-deadline");
    const time = document.createElement("time");
    time.dateTime = task.deadline;
    time.textContent = deadlineText(task.deadline);
    deadline.replaceChildren(time);
    if (task.status !== "selesai" && daysUntil(task.deadline) < 0) {
      deadline.classList.add("is-overdue");
    }
    const edit = row.querySelector('[data-action="edit-task"]');
    edit.dataset.id = String(task.id);
    edit.setAttribute("aria-label", `Ubah ${task.judul}`);
    const remove = row.querySelector('[data-action="delete-task"]');
    remove.dataset.id = String(task.id);
    remove.setAttribute("aria-label", `Hapus ${task.judul}`);
    return row;
  }

  function renderTaskList(tasks) {
    el.taskList.replaceChildren();
    el.taskList.setAttribute("aria-busy", "false");
    if (!tasks.length) {
      renderTaskState("empty");
      return;
    }
    const groups = new Map(GROUP_ORDER.map((label) => [label, []]));
    for (const task of tasks) {
      groups.get(taskGroup(task)).push(task);
    }
    for (const label of GROUP_ORDER) {
      const items = groups.get(label);
      if (!items.length) continue;
      const section = make("section", "task-group");
      section.append(make("h3", "", label));
      const list = make("ul", "task-rows");
      for (const task of items) list.append(taskRow(task));
      section.append(list);
      el.taskList.append(section);
    }
  }

  function taskCountText(id) {
    const items = state.tugas.filter((task) => task.id_mahasiswa === id);
    if (!items.length) return "Belum ada tugas";
    return `${items.length} tugas · ${items.filter((task) => task.status === "selesai").length} selesai`;
  }

  function courseCountText(id) {
    const items = state.tugas.filter((task) => task.id_mata_kuliah === id);
    if (!items.length) return "Belum ada tugas";
    return `${items.length} tugas · ${items.filter((task) => task.status === "selesai").length} selesai`;
  }

  function renderStudents() {
    const query = state.studentQuery.toLocaleLowerCase("id-ID");
    const rows = state.mahasiswa.filter(
      (student) =>
        !query ||
        student.nama.toLocaleLowerCase("id-ID").includes(query) ||
        student.nim.includes(query)
    );
    if (!state.mahasiswa.length) {
      setStudentState(
        "empty",
        "Belum ada mahasiswa",
        "Tambahkan mahasiswa pertama untuk mulai mencatat tugas.",
        "Mahasiswa baru",
        () => openStudentDialog()
      );
      return;
    }
    if (!rows.length) {
      setStudentState(
        "empty",
        "Tidak ada mahasiswa yang cocok",
        "Coba kata kunci lain atau bersihkan pencarian.",
        "Bersihkan pencarian",
        () => {
          state.studentQuery = "";
          el.studentSearch.value = "";
          renderStudents();
          el.studentSearch.focus();
        }
      );
      return;
    }
    showStudentTable();
    el.studentRows.replaceChildren();
    for (const student of rows) {
      const row = el.tplStudent.content.firstElementChild.cloneNode(true);
      row.dataset.id = String(student.id);
      row.querySelector(".cell-name").textContent = student.nama;
      row.querySelector(".cell-mono").textContent = student.nim;
      row.querySelector(".cell-muted").textContent = student.program_studi;
      row.querySelector(".cell-count").textContent = taskCountText(student.id);
      const edit = row.querySelector('[data-action="edit-student"]');
      edit.dataset.id = String(student.id);
      edit.setAttribute("aria-label", `Ubah ${student.nama}`);
      const remove = row.querySelector('[data-action="delete-student"]');
      remove.dataset.id = String(student.id);
      remove.setAttribute("aria-label", `Hapus ${student.nama}`);
      el.studentRows.append(row);
    }
  }

  function renderCourses() {
    const query = state.courseQuery.toLocaleLowerCase("id-ID");
    const rows = state.mataKuliah.filter(
      (course) =>
        !query ||
        course.kode.toLocaleLowerCase("id-ID").includes(query) ||
        course.nama.toLocaleLowerCase("id-ID").includes(query)
    );
    if (!state.mataKuliah.length) {
      setCourseState(
        "empty",
        "Belum ada mata kuliah",
        "Tambahkan mata kuliah pertama agar tugas punya tempat.",
        "Mata kuliah baru",
        () => openCourseDialog()
      );
      return;
    }
    if (!rows.length) {
      setCourseState(
        "empty",
        "Tidak ada mata kuliah yang cocok",
        "Coba kata kunci lain atau bersihkan pencarian.",
        "Bersihkan pencarian",
        () => {
          state.courseQuery = "";
          el.courseSearch.value = "";
          renderCourses();
          el.courseSearch.focus();
        }
      );
      return;
    }
    showCourseTable();
    el.courseRows.replaceChildren();
    for (const course of rows) {
      const row = el.tplCourse.content.firstElementChild.cloneNode(true);
      row.dataset.id = String(course.id);
      row.querySelector(".cell-mono").textContent = course.kode;
      row.querySelector(".cell-name").textContent = course.nama;
      row.querySelector(".cell-number").textContent = String(course.sks);
      row.querySelector(".cell-muted").textContent = course.dosen;
      row.querySelector(".cell-count").textContent = courseCountText(course.id);
      const edit = row.querySelector('[data-action="edit-course"]');
      edit.dataset.id = String(course.id);
      edit.setAttribute("aria-label", `Ubah ${course.nama}`);
      const remove = row.querySelector('[data-action="delete-course"]');
      remove.dataset.id = String(course.id);
      remove.setAttribute("aria-label", `Hapus ${course.nama}`);
      el.courseRows.append(row);
    }
  }

  function setDashboardState(kind, title, message, actionLabel, action) {
    el.dashboardContent.hidden = true;
    el.dashboardState.replaceChildren(stateBlock(kind, title, message, actionLabel, action));
  }

  function renderDashboard() {
    if (!state.rekap) return;
    el.dashboardState.replaceChildren();
    el.dashboardContent.hidden = false;
    renderSummary(el.dashboardSummary);
    renderCourseProgress(el.dashboardProgress, state.rekap);
    renderDeadlines();
  }

  function renderDeadlines() {
    el.dashboardDeadlines.replaceChildren();
    const active = state.tugas
      .filter((task) => task.status !== "selesai")
      .sort((a, b) => a.deadline.localeCompare(b.deadline) || a.id - b.id)
      .slice(0, 5);
    if (!active.length) {
      el.dashboardDeadlines.append(
        make("li", "dashboard-empty", "Tidak ada tugas yang menunggu.")
      );
      return;
    }
    for (const task of active) {
      const row = make("li", "deadline-row");
      if (daysUntil(task.deadline) < 0) row.classList.add("is-overdue");
      const copy = make("div");
      copy.append(make("p", "deadline-title", task.judul));
      copy.append(
        make("p", "deadline-meta", `${task.mahasiswa_nama} · ${task.mata_kuliah_kode} ${task.mata_kuliah_nama}`)
      );
      const when = make("p", "deadline-when", deadlineText(task.deadline));
      row.append(copy, when);
      el.dashboardDeadlines.append(row);
    }
  }

  function renderSummary(container = el.rekapSummary) {
    const rekap = state.rekap;
    const summary = document.createElement("dl");
    summary.className = "summary-strip";
    const items = [
      ["Total tugas", rekap.total_tugas, false],
      ["Selesai", rekap.selesai, false],
      ["Dikerjakan", rekap.dikerjakan, false],
      ["Lewat tenggat", rekap.lewat_tenggat, true],
    ];
    for (const [label, count, alert] of items) {
      const group = make("div");
      group.append(make("dt", "", label));
      const number = make("dd", "", String(count));
      if (alert && count > 0) number.classList.add("is-alert");
      group.append(number);
      summary.append(group);
    }
    container.replaceChildren(summary);
  }

  function renderMatrix() {
    const rekap = state.rekap;
    el.rekapHead.replaceChildren();
    const headRow = document.createElement("tr");
    const studentHead = document.createElement("th");
    studentHead.scope = "col";
    studentHead.textContent = "Mahasiswa";
    headRow.append(studentHead);
    for (const course of rekap.mata_kuliah) {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = course.kode;
      th.title = course.nama;
      headRow.append(th);
    }
    el.rekapHead.append(headRow);

    el.rekapRows.replaceChildren();
    for (const student of rekap.mahasiswa) {
      const row = document.createElement("tr");
      const name = document.createElement("th");
      name.scope = "row";
      name.className = "cell-name";
      name.textContent = student.nama;
      row.append(name);
      for (const course of rekap.mata_kuliah) {
        const item = student.per_mata_kuliah.find(
          (entry) => entry.id_mata_kuliah === course.id
        );
        const cell = document.createElement("td");
        if (!item || !item.total) {
          cell.textContent = "–";
          cell.className = "matrix-zero";
          cell.setAttribute("aria-label", `${student.nama}, ${course.nama}: belum ada tugas`);
        } else {
          cell.textContent = `${item.selesai}/${item.total}`;
          cell.className = "matrix-value";
          cell.setAttribute(
            "aria-label",
            `${student.nama}, ${course.nama}: ${item.selesai} dari ${item.total} tugas selesai`
          );
        }
        row.append(cell);
      }
      el.rekapRows.append(row);
    }
  }

  function renderRekapEmpty() {
    el.rekapContent.hidden = true;
    const box = make("div", "state state-empty");
    box.append(make("h3", "", "Rekap belum bisa dihitung"));
    box.append(
      make("p", "", "Tambahkan mahasiswa dan mata kuliah lebih dulu, lalu catat tugas.")
    );
    const actions = make("div", "actions");
    const studentLink = make("a", "secondary-button", "Buka mahasiswa");
    studentLink.href = "#/mahasiswa";
    const courseLink = make("a", "secondary-button", "Buka mata kuliah");
    courseLink.href = "#/mata-kuliah";
    actions.append(studentLink, courseLink);
    box.append(actions);
    el.rekapState.replaceChildren(box);
  }

  function renderRekap() {
    if (!state.rekap) return;
    if (!state.rekap.mahasiswa.length || !state.rekap.mata_kuliah.length) {
      renderRekapEmpty();
      return;
    }
    el.rekapState.replaceChildren();
    el.rekapContent.hidden = false;
    renderSummary();
    renderMatrix();
    renderCourseProgress(el.rekapCourses, state.rekap);
  }

  function fillFilterCourses() {
    const selected = state.filters.idMataKuliah;
    el.filterCourse.replaceChildren(new Option("Semua mata kuliah", ""));
    for (const course of state.mataKuliah) {
      el.filterCourse.add(new Option(`${course.kode} · ${course.nama}`, String(course.id)));
    }
    el.filterCourse.value = selected;
    if (el.filterCourse.value !== selected) {
      state.filters.idMataKuliah = "";
    }
  }

  function updateClearButton() {
    el.clearFilters.hidden = !(
      state.filters.q ||
      state.filters.idMataKuliah ||
      state.filters.status
    );
  }

  function clearFilters() {
    state.filters = { q: "", idMataKuliah: "", status: "" };
    el.filterQ.value = "";
    el.filterCourse.value = "";
    el.filterStatus.value = "";
    updateClearButton();
    refreshTasks({ loading: true });
    el.filterQ.focus();
  }

  async function refreshTasks({ loading = true } = {}) {
    const request = ++taskRequest;
    if (loading) renderTaskState("loading");
    const params = new URLSearchParams();
    if (state.filters.q) params.set("q", state.filters.q);
    if (state.filters.idMataKuliah) params.set("id_mata_kuliah", state.filters.idMataKuliah);
    if (state.filters.status) params.set("status", state.filters.status);
    const query = params.toString();
    try {
      const tasks = await api(`/tugas${query ? `?${query}` : ""}`);
      if (request !== taskRequest) return;
      renderTaskList(tasks);
    } catch (error) {
      if (request !== taskRequest) return;
      renderTaskState("error", error.message, "Coba lagi", () =>
        refreshTasks({ loading: true })
      );
    }
  }

  async function loadAll({ silent = false } = {}) {
    const request = ++allRequest;
    if (!silent) {
      renderTaskState("loading");
      setDashboardState("loading", "Memuat dashboard", "Menyiapkan ringkasan kelas.");
      setStudentState("loading", "Memuat mahasiswa", "Menyiapkan data kelas.");
      setCourseState("loading", "Memuat mata kuliah", "Menyiapkan data kelas.");
      setRekapState("loading", "Memuat rekap", "Menghitung progres kelas.");
    }
    try {
      const [mahasiswa, mataKuliah, tugas, rekap] = await Promise.all([
        api("/mahasiswa"),
        api("/mata-kuliah"),
        api("/tugas"),
        api("/rekap"),
      ]);
      if (request !== allRequest) return;
      state.mahasiswa = mahasiswa;
      state.mataKuliah = mataKuliah;
      state.tugas = tugas;
      state.rekap = rekap;
      state.ready = true;
      fillFilterCourses();
      renderFocus();
      renderCourseProgress(el.courseProgress, state.rekap);
      renderStudents();
      renderCourses();
      renderDashboard();
      renderRekap();
      if (state.filters.q || state.filters.idMataKuliah || state.filters.status) {
        await refreshTasks({ loading: !silent });
      } else {
        renderTaskList(state.tugas);
      }
    } catch (error) {
      if (request !== allRequest) return;
      state.ready = false;
      if (error.status === 401) {
        await signOut();
        return;
      }
      if (!silent) {
        setDashboardState("error", "Dashboard gagal dimuat", error.message, "Coba lagi", () =>
          loadAll()
        );
        renderTaskState("error", error.message, "Coba lagi", () => loadAll());
        setStudentState("error", "Data mahasiswa gagal dimuat", error.message, "Coba lagi", () =>
          loadAll()
        );
        setCourseState("error", "Data mata kuliah gagal dimuat", error.message, "Coba lagi", () =>
          loadAll()
        );
        setRekapState("error", "Rekap gagal dimuat", error.message, "Coba lagi", () =>
          loadAll()
        );
      }
      showToast("Data gagal dimuat. Periksa server lalu coba lagi.", "error");
    }
  }

  function focusRowAction(container, id, action, fallback) {
    window.requestAnimationFrame(() => {
      const button = container.querySelector(
        `button[data-action="${action}"][data-id="${id}"]`
      );
      if (button) button.focus();
      else fallback?.focus();
    });
  }

  function fillTaskSelects(task) {
    const studentSelect = el.formTugas.elements.namedItem("id_mahasiswa");
    const courseSelect = el.formTugas.elements.namedItem("id_mata_kuliah");
    studentSelect.replaceChildren();
    for (const student of state.mahasiswa) {
      studentSelect.add(new Option(`${student.nama} · ${student.nim}`, String(student.id)));
    }
    courseSelect.replaceChildren();
    for (const course of state.mataKuliah) {
      courseSelect.add(new Option(`${course.kode} · ${course.nama}`, String(course.id)));
    }
    if (task) {
      studentSelect.value = String(task.id_mahasiswa);
      courseSelect.value = String(task.id_mata_kuliah);
    }
  }

  function clearFormError(form, box) {
    box.hidden = true;
    box.textContent = "";
    form.querySelectorAll("[aria-invalid]").forEach((field) => field.removeAttribute("aria-invalid"));
  }

  function showFormError(form, box, error) {
    box.textContent = error.message;
    box.hidden = false;
    box.setAttribute("tabindex", "-1");
    let first = null;
    if (error.fields) {
      for (const name of Object.keys(error.fields)) {
        const field = form.elements.namedItem(name);
        if (field && field.setAttribute) {
          field.setAttribute("aria-invalid", "true");
          if (!first) first = field;
        }
      }
    }
    (first || box).focus();
  }

  function validateForm(form, box, rules) {
    let first = null;
    let message = "";
    for (const rule of rules) {
      const field = form.elements.namedItem(rule.name);
      if (!field) continue;
      const raw = String(field.value).trim();
      let problem = "";
      if (rule.required && !raw) {
        problem = `${rule.label} wajib diisi.`;
      } else if (rule.type === "email" && raw && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(raw)) {
        problem = "Format email tidak valid.";
      } else if (rule.type === "number" && raw) {
        const number = Number(raw);
        if (!Number.isFinite(number) || number < rule.min || number > rule.max) {
          problem = `${rule.label} harus bernilai ${rule.min} sampai ${rule.max}.`;
        }
      }
      if (!problem) continue;
      field.setAttribute("aria-invalid", "true");
      if (!first) {
        first = field;
        message = problem;
      }
    }
    if (!first) return true;
    box.textContent = message;
    box.hidden = false;
    box.setAttribute("tabindex", "-1");
    first.focus();
    return false;
  }

  function openTugasDialog(task = null) {
    if (!state.mahasiswa.length || !state.mataKuliah.length) {
      showToast("Tambahkan mahasiswa dan mata kuliah lebih dulu.", "error");
      return;
    }
    const form = el.formTugas;
    form.reset();
    clearFormError(form, el.tugasError);
    fillTaskSelects(task);
    el.dialogTugas.dataset.id = task ? String(task.id) : "";
    el.dialogTugas.querySelector("h2").textContent = task ? "Ubah tugas" : "Tugas baru";
    form.querySelector('button[type="submit"]').textContent = task
      ? "Simpan perubahan"
      : "Simpan tugas";
    if (task) {
      form.elements.namedItem("judul").value = task.judul;
      form.elements.namedItem("deskripsi").value = task.deskripsi;
      form.elements.namedItem("deadline").value = task.deadline;
      const status = form.querySelector(`input[name="status"][value="${task.status}"]`);
      if (status) status.checked = true;
    } else {
      form.elements.namedItem("deadline").value = addDaysIso(7);
    }
    el.dialogTugas.showModal();
    form.elements.namedItem("judul").focus();
  }

  function openStudentDialog(student = null) {
    const form = el.formMahasiswa;
    form.reset();
    clearFormError(form, el.mahasiswaError);
    el.dialogMahasiswa.dataset.id = student ? String(student.id) : "";
    el.dialogMahasiswa.querySelector("h2").textContent = student
      ? "Ubah mahasiswa"
      : "Mahasiswa baru";
    form.querySelector('button[type="submit"]').textContent = student
      ? "Simpan perubahan"
      : "Simpan mahasiswa";
    if (student) {
      form.elements.namedItem("nama").value = student.nama;
      form.elements.namedItem("nim").value = student.nim;
      form.elements.namedItem("email").value = student.email;
      form.elements.namedItem("program_studi").value = student.program_studi;
    }
    el.dialogMahasiswa.showModal();
    form.elements.namedItem("nama").focus();
  }

  function openCourseDialog(course = null) {
    const form = el.formMataKuliah;
    form.reset();
    clearFormError(form, el.mataKuliahError);
    el.dialogMataKuliah.dataset.id = course ? String(course.id) : "";
    el.dialogMataKuliah.querySelector("h2").textContent = course
      ? "Ubah mata kuliah"
      : "Mata kuliah baru";
    form.querySelector('button[type="submit"]').textContent = course
      ? "Simpan perubahan"
      : "Simpan mata kuliah";
    if (course) {
      form.elements.namedItem("kode").value = course.kode;
      form.elements.namedItem("nama").value = course.nama;
      form.elements.namedItem("sks").value = String(course.sks);
      form.elements.namedItem("dosen").value = course.dosen;
    } else {
      form.elements.namedItem("sks").value = "3";
    }
    el.dialogMataKuliah.showModal();
    form.elements.namedItem("kode").focus();
  }

  function confirmAction({ title, message, confirmLabel }) {
    return new Promise((resolve) => {
      confirmResolver = resolve;
      el.confirmTitle.textContent = title;
      el.confirmMessage.textContent = message;
      el.confirmOk.textContent = confirmLabel;
      el.confirmDialog.showModal();
      el.confirmDialog.querySelector('[data-confirm="cancel"]').focus();
    });
  }

  function settleConfirm(result) {
    if (!confirmResolver) return;
    const resolve = confirmResolver;
    confirmResolver = null;
    el.confirmDialog.close();
    resolve(result);
  }

  async function submitTugas(event) {
    event.preventDefault();
    const form = el.formTugas;
    clearFormError(form, el.tugasError);
    if (
      !validateForm(form, el.tugasError, [
        { name: "judul", label: "Judul tugas", required: true },
        { name: "id_mahasiswa", label: "Mahasiswa", required: true },
        { name: "id_mata_kuliah", label: "Mata kuliah", required: true },
        { name: "deadline", label: "Tenggat", required: true },
      ])
    ) {
      return;
    }
    const id = el.dialogTugas.dataset.id;
    const payload = {
      id_mahasiswa: Number(value(form, "id_mahasiswa")),
      id_mata_kuliah: Number(value(form, "id_mata_kuliah")),
      judul: value(form, "judul"),
      deskripsi: value(form, "deskripsi"),
      deadline: value(form, "deadline"),
      status: form.querySelector('input[name="status"]:checked')?.value || "belum",
    };
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.setAttribute("aria-busy", "true");
    try {
      const saved = id
        ? await api(`/tugas/${id}`, { method: "PUT", body: payload })
        : await api("/tugas", { method: "POST", body: payload });
      el.dialogTugas.close();
      showToast(id ? "Perubahan tugas disimpan." : "Tugas baru disimpan.");
      await loadAll({ silent: true });
      focusRowAction(
        el.taskList,
        saved.id,
        "edit-task",
        el.views.tugas.querySelector("h2")
      );
    } catch (error) {
      showFormError(form, el.tugasError, error);
    } finally {
      submit.disabled = false;
      submit.removeAttribute("aria-busy");
    }
  }

  async function submitStudent(event) {
    event.preventDefault();
    const form = el.formMahasiswa;
    clearFormError(form, el.mahasiswaError);
    if (
      !validateForm(form, el.mahasiswaError, [
        { name: "nama", label: "Nama lengkap", required: true },
        { name: "nim", label: "NIM", required: true },
        { name: "email", label: "Email", required: true, type: "email" },
        { name: "program_studi", label: "Program studi", required: true },
      ])
    ) {
      return;
    }
    const id = el.dialogMahasiswa.dataset.id;
    const payload = {
      nama: value(form, "nama"),
      nim: value(form, "nim"),
      email: value(form, "email"),
      program_studi: value(form, "program_studi"),
    };
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.setAttribute("aria-busy", "true");
    try {
      const saved = id
        ? await api(`/mahasiswa/${id}`, { method: "PUT", body: payload })
        : await api("/mahasiswa", { method: "POST", body: payload });
      el.dialogMahasiswa.close();
      showToast(id ? "Perubahan mahasiswa disimpan." : "Mahasiswa baru disimpan.");
      await loadAll({ silent: true });
      focusRowAction(
        el.studentRows,
        saved.id,
        "edit-student",
        el.views.mahasiswa.querySelector("h2")
      );
    } catch (error) {
      showFormError(form, el.mahasiswaError, error);
    } finally {
      submit.disabled = false;
      submit.removeAttribute("aria-busy");
    }
  }

  async function submitCourse(event) {
    event.preventDefault();
    const form = el.formMataKuliah;
    clearFormError(form, el.mataKuliahError);
    if (
      !validateForm(form, el.mataKuliahError, [
        { name: "kode", label: "Kode", required: true },
        { name: "nama", label: "Nama mata kuliah", required: true },
        { name: "sks", label: "SKS", required: true, type: "number", min: 1, max: 6 },
        { name: "dosen", label: "Dosen", required: true },
      ])
    ) {
      return;
    }
    const id = el.dialogMataKuliah.dataset.id;
    const payload = {
      kode: value(form, "kode"),
      nama: value(form, "nama"),
      sks: Number(value(form, "sks")),
      dosen: value(form, "dosen"),
    };
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.setAttribute("aria-busy", "true");
    try {
      const saved = id
        ? await api(`/mata-kuliah/${id}`, { method: "PUT", body: payload })
        : await api("/mata-kuliah", { method: "POST", body: payload });
      el.dialogMataKuliah.close();
      showToast(id ? "Perubahan mata kuliah disimpan." : "Mata kuliah baru disimpan.");
      await loadAll({ silent: true });
      focusRowAction(
        el.courseRows,
        saved.id,
        "edit-course",
        el.views["mata-kuliah"].querySelector("h2")
      );
    } catch (error) {
      showFormError(form, el.mataKuliahError, error);
    } finally {
      submit.disabled = false;
      submit.removeAttribute("aria-busy");
    }
  }

  async function updateStatus(select) {
    const id = Number(select.dataset.id);
    const next = select.value;
    const previous = select.dataset.previous;
    const field = select.closest(".status-field");
    select.disabled = true;
    try {
      await api(`/tugas/${id}`, { method: "PUT", body: { status: next } });
      field.dataset.status = next;
      select.dataset.previous = next;
      showToast("Status tugas diperbarui.");
      await loadAll({ silent: true });
      const updated = el.taskList.querySelector(`.status-select[data-id="${id}"]`);
      if (updated) updated.focus();
      else el.filterStatus.focus();
    } catch (error) {
      select.value = previous;
      showToast(error.message, "error");
    } finally {
      select.disabled = false;
    }
  }

  async function completeFocusTask() {
    const id = Number(el.focusComplete.dataset.id);
    if (!id) return;
    el.focusComplete.disabled = true;
    try {
      await api(`/tugas/${id}`, { method: "PUT", body: { status: "selesai" } });
      showToast("Tugas ditandai selesai.");
      await loadAll({ silent: true });
      if (el.focusComplete.hidden) el.views.tugas.querySelector("h2").focus();
    } catch (error) {
      showToast(error.message, "error");
    } finally {
      el.focusComplete.disabled = false;
    }
  }

  async function deleteTask(task) {
    const ok = await confirmAction({
      title: "Hapus tugas?",
      message: `"${task.judul}" akan dihapus. Tindakan ini tidak bisa dibatalkan.`,
      confirmLabel: "Hapus tugas",
    });
    if (!ok) return;
    try {
      await api(`/tugas/${task.id}`, { method: "DELETE" });
      showToast("Tugas dihapus.");
      await loadAll({ silent: true });
      el.views.tugas.querySelector("h2").focus();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function deleteStudent(student) {
    const related = state.tugas.filter((task) => task.id_mahasiswa === student.id);
    if (related.length) {
      showToast(
        `${student.nama} masih memiliki ${related.length} tugas. Hapus tugasnya lebih dulu.`,
        "error"
      );
      return;
    }
    const ok = await confirmAction({
      title: "Hapus mahasiswa?",
      message: `${student.nama} akan dihapus. Tindakan ini tidak bisa dibatalkan.`,
      confirmLabel: "Hapus mahasiswa",
    });
    if (!ok) return;
    try {
      await api(`/mahasiswa/${student.id}`, { method: "DELETE" });
      showToast("Mahasiswa dihapus.");
      await loadAll({ silent: true });
      el.views.mahasiswa.querySelector("h2").focus();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function deleteCourse(course) {
    const related = state.tugas.filter((task) => task.id_mata_kuliah === course.id);
    if (related.length) {
      showToast(
        `${course.nama} masih memiliki ${related.length} tugas. Hapus tugasnya lebih dulu.`,
        "error"
      );
      return;
    }
    const ok = await confirmAction({
      title: "Hapus mata kuliah?",
      message: `${course.nama} akan dihapus. Tindakan ini tidak bisa dibatalkan.`,
      confirmLabel: "Hapus mata kuliah",
    });
    if (!ok) return;
    try {
      await api(`/mata-kuliah/${course.id}`, { method: "DELETE" });
      showToast("Mata kuliah dihapus.");
      await loadAll({ silent: true });
      el.views["mata-kuliah"].querySelector("h2").focus();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  function bindEvents() {
    window.addEventListener("hashchange", () => renderRoute());
    window.addEventListener("resize", () => {
      if (window.innerWidth > 860) closeSidebar();
    });

    el.menuButton.addEventListener("click", () => {
      if (el.sidebar.classList.contains("is-open")) closeSidebar({ restoreFocus: true });
      else openSidebar();
    });
    el.scrim.addEventListener("click", () => closeSidebar({ restoreFocus: true }));
    el.themeToggle.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      if (document.querySelector("dialog[open]")) return;
      if (el.sidebar.classList.contains("is-open")) {
        closeSidebar({ restoreFocus: true });
      }
    });

    document.addEventListener("click", (event) => {
      const close = event.target.closest("[data-close]");
      if (!close) return;
      close.closest("dialog")?.close();
    });

    document.querySelectorAll('[data-action="new-tugas"]').forEach((button) => {
      button.addEventListener("click", () => openTugasDialog());
    });
    el.logoutButton.onclick = () => signOut({ notify: false });
    el.formLogin.addEventListener("submit", submitLogin);
    el.formRegister.addEventListener("submit", submitRegister);
    for (const [form, box] of [
      [el.formLogin, el.loginError],
      [el.formRegister, el.registerError],
    ]) {
      form.addEventListener("input", (event) => {
        if (event.target.matches("[aria-invalid='true']")) {
          event.target.removeAttribute("aria-invalid");
        }
      });
    }
    document.querySelector('[data-action="new-mahasiswa"]').addEventListener("click", () => {
      openStudentDialog();
    });
    document
      .querySelector('[data-action="new-mata-kuliah"]')
      .addEventListener("click", () => openCourseDialog());

    el.filterForm.addEventListener("submit", (event) => event.preventDefault());
    el.filterQ.addEventListener("input", () => {
      state.filters.q = el.filterQ.value.trim();
      updateClearButton();
      window.clearTimeout(filterTimer);
      filterTimer = window.setTimeout(() => refreshTasks({ loading: true }), 250);
    });
    el.filterCourse.addEventListener("change", () => {
      state.filters.idMataKuliah = el.filterCourse.value;
      updateClearButton();
      refreshTasks({ loading: true });
    });
    el.filterStatus.addEventListener("change", () => {
      state.filters.status = el.filterStatus.value;
      updateClearButton();
      refreshTasks({ loading: true });
    });
    el.clearFilters.addEventListener("click", clearFilters);

    el.focusComplete.addEventListener("click", completeFocusTask);

    el.taskList.addEventListener("change", (event) => {
      if (event.target.matches(".status-select")) updateStatus(event.target);
    });
    el.taskList.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      const task = state.tugas.find((item) => item.id === Number(button.dataset.id));
      if (!task) return;
      if (button.dataset.action === "edit-task") openTugasDialog(task);
      if (button.dataset.action === "delete-task") deleteTask(task);
    });

    el.studentSearch.addEventListener("input", () => {
      state.studentQuery = el.studentSearch.value.trim();
      renderStudents();
    });
    el.courseSearch.addEventListener("input", () => {
      state.courseQuery = el.courseSearch.value.trim();
      renderCourses();
    });

    el.studentRows.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      const student = state.mahasiswa.find(
        (item) => item.id === Number(button.dataset.id)
      );
      if (!student) return;
      if (button.dataset.action === "edit-student") openStudentDialog(student);
      if (button.dataset.action === "delete-student") deleteStudent(student);
    });
    el.courseRows.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      const course = state.mataKuliah.find(
        (item) => item.id === Number(button.dataset.id)
      );
      if (!course) return;
      if (button.dataset.action === "edit-course") openCourseDialog(course);
      if (button.dataset.action === "delete-course") deleteCourse(course);
    });

    el.formTugas.addEventListener("submit", submitTugas);
    el.formMahasiswa.addEventListener("submit", submitStudent);
    el.formMataKuliah.addEventListener("submit", submitCourse);

    for (const form of [el.formTugas, el.formMahasiswa, el.formMataKuliah]) {
      form.addEventListener("input", (event) => {
        if (event.target.matches("[aria-invalid='true']")) {
          event.target.removeAttribute("aria-invalid");
        }
      });
    }

    for (const [dialog, form, box] of [
      [el.dialogTugas, el.formTugas, el.tugasError],
      [el.dialogMahasiswa, el.formMahasiswa, el.mahasiswaError],
      [el.dialogMataKuliah, el.formMataKuliah, el.mataKuliahError],
    ]) {
      dialog.addEventListener("close", () => clearFormError(form, box));
    }

    el.confirmDialog.addEventListener("click", (event) => {
      const action = event.target.closest("[data-confirm]")?.dataset.confirm;
      if (action === "ok") settleConfirm(true);
      if (action === "cancel") settleConfirm(false);
    });
    el.confirmDialog.addEventListener("close", () => {
      if (!confirmResolver) return;
      const resolve = confirmResolver;
      confirmResolver = null;
      resolve(false);
    });
  }

  async function loadDemo() {
    document.body.classList.add("is-demo");
    el.demoBanner.hidden = false;
    setAccountUI({ nama: "Ayayo Team", email: "", peran: "Mode demo · data contoh read-only" });
    el.logoutButton.textContent = "Muat ulang";
    el.logoutButton.onclick = () => window.location.reload();
    showApp();
    setDashboardState("loading", "Memuat dashboard", "Membaca data contoh.");
    try {
      const response = await fetch("/data/demo.json", { cache: "no-store" });
      if (!response.ok) throw new Error(`Data contoh tidak ditemukan (${response.status}).`);
      const snapshot = await response.json();
      state.mahasiswa = snapshot.mahasiswa;
      state.mataKuliah = snapshot.mata_kuliah;
      state.tugas = snapshot.tugas;
      state.rekap = snapshot.rekap;
      state.ready = true;
      fillFilterCourses();
      renderFocus();
      renderCourseProgress(el.courseProgress, state.rekap);
      renderStudents();
      renderCourses();
      renderDashboard();
      renderRekap();
      renderTaskList(state.tugas);
    } catch (error) {
      setDashboardState("error", "Data contoh gagal dimuat", error.message, "Muat ulang", () =>
        loadDemo()
      );
      showToast(error.message, "error");
    }
  }

  async function wantsDemoMode() {
    const forced = new URLSearchParams(window.location.search).get("demo");
    if (forced === "0") return false;
    if (forced === "1") return true;
    const meta = document.querySelector('meta[name="studytask-demo"]')?.content.trim();
    if (meta === "1") return true;
    try {
      await api("/meta");
      return false;
    } catch (error) {
      return true;
    }
  }

  async function restoreSession() {
    state.demo = await wantsDemoMode();
    if (state.demo) {
      await loadDemo();
      return;
    }
    state.token = readToken();
    if (!state.token) {
      showAuthScreen();
      return;
    }
    try {
      const account = await api("/auth/me");
      setAccountUI(account);
      showApp();
      await loadAll();
    } catch (error) {
      await signOut({ notify: error.status !== 401 });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    cacheElements();
    bindEvents();
    applyTheme(document.documentElement.dataset.theme || "light", false);
    updateClearButton();
    restoreSession();
  });
})();
