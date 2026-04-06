(function () {
  const state = {
    meta: null,
    history: [],
    files: [],
    lastResult: null,
    activeTableId: null,
    dingtalk: { webhook: "", secret: "" },
  };

  const elements = {
    answerOutput: document.getElementById("answer-output"),
    askButton: document.getElementById("ask-button"),
    dataTable: document.getElementById("data-table"),
    datasetStats: document.getElementById("dataset-stats"),
    dingtalkButton: document.getElementById("dingtalk-button"),
    dingtalkConfigForm: document.getElementById("dingtalk-config-form"),
    dingtalkDialog: document.getElementById("dingtalk-dialog"),
    dingtalkResult: document.getElementById("dingtalk-result"),
    dingtalkSecret: document.getElementById("dingtalk-secret"),
    dingtalkWebhook: document.getElementById("dingtalk-webhook"),
    filesList: document.getElementById("files-list"),
    healthOutput: document.getElementById("health-output"),
    historyDialog: document.getElementById("history-dialog"),
    historyDropdown: document.getElementById("history-dropdown"),
    historyList: document.getElementById("history-list"),
    historyToggle: document.getElementById("history-toggle"),
    hitList: document.getElementById("hit-list"),
    hitsDialog: document.getElementById("hits-dialog"),
    previewButton: document.getElementById("preview-button"),
    previewDialog: document.getElementById("preview-dialog"),
    questionInput: document.getElementById("question-input"),
    quickQuestionList: document.getElementById("quick-question-list"),
    resetButton: document.getElementById("reset-button"),
    sendLatestToDingtalk: document.getElementById("send-latest-to-dingtalk"),
    showHitsButton: document.getElementById("show-hits-button"),
    showTraceButton: document.getElementById("show-trace-button"),
    statusBadge: document.getElementById("backend-status"),
    tableTabs: document.getElementById("table-tabs"),
    tablesButton: document.getElementById("tables-button"),
    tablesDialog: document.getElementById("tables-dialog"),
    traceDialog: document.getElementById("trace-dialog"),
    traceList: document.getElementById("trace-list"),
    uploadButton: document.getElementById("upload-button"),
    uploadDialog: document.getElementById("upload-dialog"),
    uploadFiles: document.getElementById("upload-files"),
    uploadForm: document.getElementById("upload-form"),
    uploadResult: document.getElementById("upload-result"),
  };

  init();

  async function init() {
    bindEvents();
    renderIdleState();
    await Promise.allSettled([
      loadHealth(),
      loadMeta(),
      loadHistory(),
      loadFiles(),
      loadDingtalkConfig(),
    ]);
  }

  function bindEvents() {
    elements.askButton.addEventListener("click", handleAsk);
    elements.resetButton.addEventListener("click", resetComposer);
    elements.previewButton.addEventListener("click", function () {
      openDialog(elements.previewDialog);
    });
    elements.tablesButton.addEventListener("click", function () {
      openDialog(elements.tablesDialog);
    });
    elements.uploadButton.addEventListener("click", function () {
      openDialog(elements.uploadDialog);
    });
    elements.dingtalkButton.addEventListener("click", function () {
      openDialog(elements.dingtalkDialog);
    });
    elements.showTraceButton.addEventListener("click", function () {
      openDialog(elements.traceDialog);
    });
    elements.showHitsButton.addEventListener("click", function () {
      openDialog(elements.hitsDialog);
    });
    elements.historyToggle.addEventListener("click", toggleHistoryDropdown);
    elements.questionInput.addEventListener("keydown", function (event) {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        handleAsk();
      }
    });
    elements.uploadForm.addEventListener("submit", handleUpload);
    elements.dingtalkConfigForm.addEventListener("submit", saveDingtalkConfig);
    elements.sendLatestToDingtalk.addEventListener("click", sendLatestAnswerToDingtalk);

    document.querySelectorAll("[data-close]").forEach(function (button) {
      button.addEventListener("click", function () {
        const dialog = document.getElementById(button.getAttribute("data-close"));
        if (dialog) {
          dialog.close();
        }
      });
    });

    document.querySelectorAll("dialog").forEach(function (dialog) {
      dialog.addEventListener("click", function (event) {
        const rect = dialog.getBoundingClientRect();
        const inside =
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width;
        if (!inside) {
          dialog.close();
        }
      });
    });

    document.addEventListener("click", function (event) {
      if (!elements.historyToggle.contains(event.target) && !elements.historyDropdown.contains(event.target)) {
        elements.historyDropdown.classList.add("hidden");
      }
    });
  }

  async function loadHealth() {
    try {
      const response = await fetch("/api/health");
      if (!response.ok) {
        throw new Error("health request failed");
      }
      const payload = await response.json();
      elements.statusBadge.textContent = "????";
      elements.statusBadge.className = "status-pill status-good";
      elements.healthOutput.textContent =
        "SheetCodeRAG ??????OCR / ?? / ?? / ?????????? " +
        payload.status.documents +
        "???? " +
        payload.status.chunks +
        "?";
    } catch (error) {
      elements.statusBadge.textContent = "????";
      elements.statusBadge.className = "status-pill status-bad";
      elements.healthOutput.textContent = "??????????????? serve-demo.cmd ? python server.py?";
    }
  }

  async function loadMeta() {
    const response = await fetch("/api/rag/meta");
    if (!response.ok) {
      throw new Error("meta request failed");
    }
    state.meta = await response.json();
    state.activeTableId = state.meta.tables[0] ? state.meta.tables[0].id : null;
    document.title = state.meta.appName || "SheetCodeRAG";
    renderMeta();
  }

  async function loadHistory() {
    try {
      const response = await fetch("/api/history");
      if (!response.ok) {
        throw new Error("history request failed");
      }
      const payload = await response.json();
      state.history = Array.isArray(payload.items) ? payload.items : [];
      renderHistoryDropdown();
      renderHistoryDialog();
    } catch (error) {
      state.history = [];
      renderHistoryDropdown();
      renderHistoryDialog();
    }
  }

  async function loadFiles() {
    try {
      const response = await fetch("/api/files");
      if (!response.ok) {
        throw new Error("files request failed");
      }
      const payload = await response.json();
      state.files = Array.isArray(payload.items) ? payload.items : [];
      renderFiles();
    } catch (error) {
      state.files = [];
      renderFiles();
    }
  }

  async function loadDingtalkConfig() {
    try {
      const response = await fetch("/api/dingtalk/config");
      if (!response.ok) {
        throw new Error("dingtalk config request failed");
      }
      state.dingtalk = await response.json();
      elements.dingtalkWebhook.value = state.dingtalk.webhook || "";
      elements.dingtalkSecret.value = state.dingtalk.secret || "";
    } catch (error) {
      state.dingtalk = { webhook: "", secret: "" };
    }
  }

  function renderMeta() {
    if (!state.meta) {
      return;
    }

    const rowCount = state.meta.tables.reduce(function (sum, table) {
      return sum + table.rows.length;
    }, 0);

    elements.datasetStats.textContent =
      "???? " +
      state.meta.tables.length +
      " ?????" +
      rowCount +
      " ???????? OCR + LangChain ?? + BM25 ?? + TF-IDF ???";

    renderQuickQuestions();
    renderTableTabs();
    renderTable();
  }

  function renderQuickQuestions() {
    elements.quickQuestionList.innerHTML = "";

    if (!state.meta || !state.meta.quickQuestions.length) {
      elements.quickQuestionList.innerHTML = '<span class="inline-muted">??????</span>';
      return;
    }

    state.meta.quickQuestions.forEach(function (question) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip";
      chip.textContent = question;
      chip.addEventListener("click", function () {
        elements.questionInput.value = question;
        handleAsk();
      });
      elements.quickQuestionList.appendChild(chip);
    });
  }

  function renderTableTabs() {
    elements.tableTabs.innerHTML = "";
    if (!state.meta) {
      return;
    }

    state.meta.tables.forEach(function (table) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "table-tab" + (table.id === state.activeTableId ? " is-active" : "");
      button.textContent = table.title;
      button.addEventListener("click", function () {
        state.activeTableId = table.id;
        renderTableTabs();
        renderTable();
      });
      elements.tableTabs.appendChild(button);
    });
  }

  function renderTable() {
    if (!state.meta) {
      return;
    }

    const table = state.meta.tables.find(function (item) {
      return item.id === state.activeTableId;
    });

    if (!table) {
      elements.dataTable.innerHTML = "";
      return;
    }

    const thead =
      "<thead><tr>" +
      table.columns
        .map(function (column) {
          return '<th scope="col">' + escapeHtml(column) + "</th>";
        })
        .join("") +
      "</tr></thead>";

    const tbody =
      "<tbody>" +
      table.rows
        .map(function (row) {
          return "<tr>" + row.map(function (cell) {
            return "<td>" + escapeHtml(cell) + "</td>";
          }).join("") + "</tr>";
        })
        .join("") +
      "</tbody>";

    elements.dataTable.innerHTML = thead + tbody;
  }

  function renderHistoryDropdown() {
    elements.historyDropdown.innerHTML = "";

    if (!state.history.length) {
      elements.historyDropdown.innerHTML = '<div class="history-empty">???????</div>';
      return;
    }

    state.history.slice(0, 5).forEach(function (item) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-item";
      button.innerHTML =
        '<span class="history-question">' +
        escapeHtml(item.question) +
        "</span>" +
        '<span class="history-time">' +
        formatTimestamp(item.timestamp) +
        "</span>";
      button.addEventListener("click", function () {
        elements.questionInput.value = item.question;
        elements.answerOutput.textContent = item.answer;
        elements.historyDropdown.classList.add("hidden");
      });
      elements.historyDropdown.appendChild(button);
    });

    const moreButton = document.createElement("button");
    moreButton.type = "button";
    moreButton.className = "history-more";
    moreButton.textContent = "??????";
    moreButton.addEventListener("click", function () {
      elements.historyDropdown.classList.add("hidden");
      openDialog(elements.historyDialog);
    });
    elements.historyDropdown.appendChild(moreButton);
  }

  function renderHistoryDialog() {
    if (!state.history.length) {
      elements.historyList.innerHTML = '<div class="empty-box">???????????????????????</div>';
      return;
    }

    elements.historyList.innerHTML = state.history.map(function (item, index) {
      return (
        '<article class="history-card">' +
        '<div class="history-card-top">' +
        '<strong>Q' + (state.history.length - index) + '</strong>' +
        '<span>' + formatTimestamp(item.timestamp) + '</span>' +
        '</div>' +
        '<div class="history-card-question">' + escapeHtml(item.question) + '</div>' +
        '<div class="history-card-answer">' + escapeHtml(item.answer) + '</div>' +
        '</article>'
      );
    }).join("");
  }

  function renderFiles() {
    if (!state.files.length) {
      elements.filesList.innerHTML = '<div class="empty-box">??????????????????Excel?CSV?TXT ???????</div>';
      return;
    }

    elements.filesList.innerHTML = state.files.map(function (file) {
      return (
        '<div class="file-item">' +
        '<strong>' + escapeHtml(file.name) + '</strong>' +
        '<span>' + formatFileSize(file.size) + ' ? ' + formatTimestamp(file.updatedAt) + '</span>' +
        '</div>'
      );
    }).join("");
  }

  async function handleAsk() {
    const question = elements.questionInput.value.trim();
    if (!question) {
      elements.answerOutput.textContent = "???????";
      return;
    }

    elements.answerOutput.textContent = "????????????...";
    elements.hitList.innerHTML = '<li class="empty-line">?????????????</li>';
    elements.traceList.innerHTML = '<li class="empty-line">???????????</li>';

    try {
      const response = await fetch("/api/rag/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question, topK: 4 }),
      });

      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }

      const payload = await response.json();
      state.lastResult = payload;
      renderResult(payload);
      await loadHistory();
    } catch (error) {
      elements.answerOutput.textContent = "?????" + error.message + "???????????????";
      elements.hitList.innerHTML = '<li class="empty-line">?????????</li>';
      elements.traceList.innerHTML = '<li class="empty-line">??????????????</li>';
    }
  }

  function renderResult(payload) {
    elements.answerOutput.textContent = payload.answer || "???????";

    elements.hitList.innerHTML = payload.hits && payload.hits.length
      ? payload.hits.map(function (hit) {
          return (
            '<li class="result-item">' +
            '<strong>' + escapeHtml(hit.title) + '</strong>' +
            '<div class="result-snippet">' + escapeHtml(hit.snippet) + '</div>' +
            '<div class="result-score">score: ' + escapeHtml(hit.score) + '</div>' +
            '</li>'
          );
        }).join("")
      : '<li class="empty-line">???????</li>';

    elements.traceList.innerHTML = payload.trace && payload.trace.length
      ? payload.trace.map(function (line) {
          return '<li class="result-item compact">' + escapeHtml(line) + '</li>';
        }).join("")
      : '<li class="empty-line">?????????</li>';
  }

  async function handleUpload(event) {
    event.preventDefault();

    if (!elements.uploadFiles.files || !elements.uploadFiles.files.length) {
      elements.uploadResult.textContent = "???????????";
      return;
    }

    const formData = new FormData();
    Array.from(elements.uploadFiles.files).forEach(function (file) {
      formData.append("files", file);
    });

    elements.uploadResult.textContent = "?????????...";

    try {
      const response = await fetch("/api/upload", {
        method: "POST",
        body: formData,
      });
      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }

      const payload = await response.json();
      const names = payload.saved.map(function (item) {
        return item.name;
      });
      elements.uploadResult.textContent =
        "?????" + names.join("?") + "????????????? " + payload.status.chunks + "?";
      elements.uploadForm.reset();
      await Promise.allSettled([loadFiles(), loadMeta(), loadHealth()]);
    } catch (error) {
      elements.uploadResult.textContent = "?????" + error.message;
    }
  }

  async function saveDingtalkConfig(event) {
    event.preventDefault();

    const webhook = elements.dingtalkWebhook.value.trim();
    const secret = elements.dingtalkSecret.value.trim();

    try {
      const response = await fetch("/api/dingtalk/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ webhook: webhook, secret: secret }),
      });
      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }

      await response.json();
      state.dingtalk = { webhook: webhook, secret: secret };
      elements.dingtalkResult.textContent = webhook
        ? "???????????????????????????"
        : "????????";
    } catch (error) {
      elements.dingtalkResult.textContent = "?????" + error.message;
    }
  }

  async function sendLatestAnswerToDingtalk() {
    const question = elements.questionInput.value.trim();
    if (!question) {
      elements.dingtalkResult.textContent = "?????????????????????";
      return;
    }

    elements.dingtalkResult.textContent = "???????????????...";

    try {
      const response = await fetch("/api/dingtalk/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: question,
          webhook: elements.dingtalkWebhook.value.trim(),
          secret: elements.dingtalkSecret.value.trim(),
          title: "SheetCodeRAG ????",
        }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || "request failed");
      }

      if (payload.sent) {
        elements.dingtalkResult.textContent = "??????????";
      } else {
        elements.dingtalkResult.textContent = "??????" + (payload.reason || "?? webhook") + "?";
      }
    } catch (error) {
      elements.dingtalkResult.textContent = "?????" + error.message;
    }
  }

  function resetComposer() {
    elements.questionInput.value = "";
    state.lastResult = null;
    renderIdleState();
  }

  function renderIdleState() {
    elements.answerOutput.textContent = "??????????? Excel ?????????????????????????? RAG ?????";
    elements.hitList.innerHTML = '<li class="empty-line">?????????????</li>';
    elements.traceList.innerHTML = '<li class="empty-line">??????? Retrieval ??????</li>';
  }

  function toggleHistoryDropdown() {
    const willShow = elements.historyDropdown.classList.contains("hidden");
    renderHistoryDropdown();
    elements.historyDropdown.classList.toggle("hidden", !willShow);
  }

  function openDialog(dialog) {
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    }
  }

  function formatTimestamp(timestamp) {
    if (!timestamp) {
      return "--";
    }
    const date = new Date(timestamp * 1000);
    return date.toLocaleString("zh-CN", { hour12: false });
  }

  function formatFileSize(size) {
    if (size < 1024) {
      return size + " B";
    }
    if (size < 1024 * 1024) {
      return (size / 1024).toFixed(1) + " KB";
    }
    return (size / (1024 * 1024)).toFixed(2) + " MB";
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }
})();
